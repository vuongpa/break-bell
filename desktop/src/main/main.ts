import { app, Menu, nativeImage, Notification, powerSaveBlocker, Tray } from 'electron';
import { existsSync } from 'node:fs';
import { join } from 'node:path';
import { BellScheduler, breakInProgress, nextBreak, type Timetable } from '../domain/bell-timing';
import { BreakProgramComposer, dedicationLine } from '../domain/break-program';
import { normalizeServerUrl } from '../domain/parsing';
import type { LocalPreferences, PlayerState, PreferencesView, StatusView, UpdateState } from '../shared/contract';
import { AppUpdater } from './app-updater';
import { BellServerGateway } from './bell-server-gateway';
import { BellSoundLibrary } from './bell-sound-library';
import { BellWindow } from './bell-window';
import { BreakCoordinator } from './break-coordinator';
import { type PlayerController, registerIpcHandlers } from './ipc-handlers';
import { createLoginLauncher } from './platform/login-launcher';
import { PlayedReporter } from './played-reporter';
import { ProgramSync } from './program-sync';
import { SettingsStore } from './settings-store';
import { SpeechLibrary } from './speech/speech-library';

const distDir = join(__dirname, '..');
const assetsDir = join(distDir, 'assets');
const HEARTBEAT_MS = 30_000;

class BreakBellApp implements PlayerController {
  private readonly dataDir = app.getPath('userData');
  private readonly store = new SettingsStore(join(this.dataDir, 'settings.json'));
  private readonly launcher = createLoginLauncher();
  private readonly window = new BellWindow(distDir, join(assetsDir, 'icon.png'));
  private readonly server = new BellServerGateway(() => this.store.settings);
  private readonly sync = new ProgramSync(this.server, join(this.dataDir, 'program.json'), () => this.unpair());
  private readonly speech = new SpeechLibrary(join(this.dataDir, 'speech'), this.server, () => `${this.store.settings.serverUrl}\u0000${this.sync.program.voice}`);
  private readonly bells = new BellSoundLibrary(join(this.dataDir, 'bells'), this.server);
  private readonly reporter = new PlayedReporter(this.server, (id) => this.sync.forget([id]));
  private readonly coordinator = new BreakCoordinator(
    new BreakProgramComposer(join(assetsDir, 'bell.wav'), this.speech, existsSync),
    () => ({
      queue: this.waitingSongs(),
      volume: this.sync.program.volume,
      serverUrl: this.store.settings.serverUrl,
      bellFile: this.store.settings.bellFile,
      serverBell: this.bells.ready(this.sync.program.bell),
    }),
    () => this.sync.now(),
    this.window,
    { announce: (title, body) => new Notification({ title, body, silent: true }).show() },
    this.reporter,
  );
  private readonly scheduler = new BellScheduler(
    () => this.timetable(),
    (due) => void this.coordinator.ring(due),
    () => this.sync.now(),
  );
  private readonly updater = new AppUpdater({
    busy: () => this.editingSettings || this.player.playing || breakInProgress(this.timetable(), this.sync.now()) !== null || this.nextBreakSoon(),
    changed: (state) => this.window.update(state),
  });
  private editingSettings = false;
  private tray: Tray | null = null;
  private bellWarned = '';
  private heartbeat: NodeJS.Timeout | null = null;
  private player: PlayerState = { playing: false, label: '', title: '', kind: null };

  start(): void {
    registerIpcHandlers(this);
    this.window.open(!this.launcher.launchedHidden() || !this.server.paired());
    this.createTray();
    this.launcher.apply(this.store.settings.launchAtLogin);
    this.sync.subscribe(() => {
      void this.reporter.flush();
      this.prepareAnnouncements();
      this.fetchServerBell();
      this.publish();
    });
    this.sync.start();
    this.scheduler.start();
    this.heartbeat = setInterval(() => void this.beat(), HEARTBEAT_MS);
    void this.beat();
    powerSaveBlocker.start('prevent-app-suspension');
    this.updater.start();
  }

  status(): StatusView {
    const now = this.sync.now();
    const next = nextBreak(this.timetable(), now);
    const onNow = breakInProgress(this.timetable(), now);
    return {
      deviceName: this.store.settings.deviceName,
      next: next ? { id: next.schedule.id, label: next.schedule.label, at: next.startsAt.toISOString(), music: next.schedule.music } : null,
      onNow: onNow ? { label: onNow.schedule.label, until: onNow.endsAt.toISOString() } : null,
      queue: this.waitingSongs(),
      sync: this.sync.state,
      messageReady: next?.schedule.message ? this.speech.has(next.schedule.message) : null,
      rehearsalMessage: this.rehearsalSource()?.message ?? '',
      clockOffsetMs: this.sync.clockOffsetMs,
    };
  }

  async pair(serverUrl: string, code: string): Promise<StatusView> {
    const url = normalizeServerUrl(serverUrl);
    const { token, name } = await this.server.pair(url, code.trim().toUpperCase());
    this.store.save({ ...this.store.settings, serverUrl: url, deviceToken: token, deviceName: name });
    await this.sync.refresh();
    void this.beat();
    return this.status();
  }

  unpair(): StatusView {
    this.coordinator.stop();
    this.store.save({ ...this.store.settings, deviceToken: '', deviceName: '' });
    this.sync.reset();
    this.window.reveal();
    return this.status();
  }

  preferences(): PreferencesView {
    const { bellFile, launchAtLogin } = this.store.settings;
    return { bellFile, launchAtLogin, serverBellName: this.sync.program.bell?.name ?? null, version: app.getVersion(), update: this.updater.state };
  }

  savePreferences(value: LocalPreferences): PreferencesView {
    const saved = this.store.save({ ...this.store.settings, bellFile: value.bellFile, launchAtLogin: value.launchAtLogin });
    this.launcher.apply(saved.launchAtLogin);
    return this.preferences();
  }

  checkUpdate(): Promise<UpdateState> {
    return this.updater.check();
  }

  settingsOpen(open: boolean): void {
    this.editingSettings = open;
  }

  installUpdate(): void {
    this.updater.installNow();
  }

  async syncNow(): Promise<StatusView> {
    await this.sync.refresh();
    return this.status();
  }

  async rehearse(): Promise<void> {
    const source = this.rehearsalSource();
    await this.coordinator.rehearse(source?.label ?? 'Break', source?.message ?? '');
  }

  private rehearsalSource() {
    const next = nextBreak(this.timetable(), this.sync.now())?.schedule;
    if (next?.message) return next;
    return this.sync.program.schedules.find((s) => s.enabled && s.message) ?? next;
  }

  stop(): void {
    this.coordinator.stop();
  }

  playerChanged(state: PlayerState): void {
    this.player = state;
    this.refreshTray();
    void this.beat();
  }

  songStarted(requestId: string): void {
    this.coordinator.songStarted(requestId);
  }

  reveal(): void {
    this.window.reveal();
  }

  prepareToQuit(): void {
    this.updater.stop();
    this.scheduler.stop();
    this.sync.stop();
    if (this.heartbeat) clearInterval(this.heartbeat);
    this.window.prepareToQuit();
  }

  private nextBreakSoon(): boolean {
    const next = nextBreak(this.timetable(), this.sync.now());
    return next !== null && next.startsAt.getTime() - this.sync.now().getTime() < 10 * 60 * 1000;
  }

  private timetable(): Timetable {
    return this.sync.program;
  }

  private waitingSongs() {
    const pending = this.reporter.pending();
    return this.sync.program.queue.filter((song) => !pending.includes(song.id));
  }

  private async beat(): Promise<void> {
    if (!this.server.paired()) return;
    const nowPlaying = this.player.playing && this.player.kind === 'song' ? this.player.title : '';
    await this.server.heartbeat(nowPlaying, app.getVersion()).catch(() => undefined);
  }

  private publish(): void {
    this.window.status(this.status());
    this.refreshTray();
  }

  private fetchServerBell(): void {
    const bell = this.sync.program.bell;
    this.bells.fetch(bell).catch((error: Error) => {
      if (!bell || this.bellWarned === bell.id) return;
      this.bellWarned = bell.id;
      this.window.warn(`Couldn't download the bell "${bell.name}", using the built-in one: ${error.message}`);
    });
  }

  private prepareAnnouncements(): void {
    for (const line of this.waitingSongs().map(dedicationLine).filter(Boolean)) {
      this.speech.audioFor(line).catch(() => undefined);
    }
    for (const schedule of this.sync.program.schedules) {
      if (schedule.enabled && schedule.message) {
        this.speech
          .audioFor(schedule.message)
          .then(() => this.publish())
          .catch(() => undefined);
      }
    }
  }

  private createTray(): void {
    const icon = process.platform === 'darwin' ? 'trayTemplate.png' : 'tray.png';
    this.tray = new Tray(nativeImage.createFromPath(join(assetsDir, icon)));
    this.tray.setToolTip('Break Bell');
    this.tray.on('click', () => this.window.reveal());
    this.refreshTray();
  }

  private refreshTray(): void {
    if (!this.tray) return;
    const next = nextBreak(this.timetable(), this.sync.now());
    const waiting = next ? `Next break ${next.startsAt.toTimeString().slice(0, 5)} · ${next.schedule.label}` : 'No breaks scheduled';
    this.tray.setContextMenu(
      Menu.buildFromTemplate([
        { label: this.player.playing ? `Playing: ${this.player.title}` : waiting, enabled: false },
        { type: 'separator' },
        { label: 'Open Break Bell', click: () => this.window.reveal() },
        { label: 'Stop playing', enabled: this.player.playing, click: () => this.coordinator.stop() },
        { type: 'separator' },
        { label: 'Quit', click: () => app.quit() },
      ]),
    );
  }
}

if (!app.requestSingleInstanceLock()) {
  app.quit();
} else {
  app.setName('Break Bell');
  app.setAppUserModelId('vn.break-bell.app');
  let bellApp: BreakBellApp | null = null;
  app.on('second-instance', () => bellApp?.reveal());
  app.on('activate', () => bellApp?.reveal());
  app.on('before-quit', () => bellApp?.prepareToQuit());
  app.on('window-all-closed', () => undefined);
  void app.whenReady().then(() => {
    bellApp = new BreakBellApp();
    bellApp.start();
  });
}
