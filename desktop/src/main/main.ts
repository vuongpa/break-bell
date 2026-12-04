import { app, Menu, nativeImage, Notification, powerSaveBlocker, Tray } from 'electron';
import { existsSync } from 'node:fs';
import { join } from 'node:path';
import { BellScheduler, nextBell } from '../domain/bell-timing';
import { BreakProgramComposer } from '../domain/break-program';
import type { BreakSchedule, PlayerState, Settings, StatusView } from '../shared/contract';
import { BellServerGateway } from './bell-server-gateway';
import { BellWindow } from './bell-window';
import { BreakCoordinator } from './break-coordinator';
import { type BellController, registerIpcHandlers } from './ipc-handlers';
import { createLoginLauncher } from './platform/login-launcher';
import { PlayedReporter } from './played-reporter';
import { ProgramSync } from './program-sync';
import { SettingsStore } from './settings-store';
import { SpeechLibrary } from './speech/speech-library';

const distDir = join(__dirname, '..');
const assetsDir = join(distDir, 'assets');

class SchoolBellApp implements BellController {
  private readonly dataDir = app.getPath('userData');
  private readonly store = new SettingsStore(join(this.dataDir, 'settings.json'));
  private readonly launcher = createLoginLauncher();
  private readonly window = new BellWindow(distDir, join(assetsDir, 'icon.png'));
  private readonly server = new BellServerGateway(() => this.store.settings);
  private readonly sync = new ProgramSync(this.server, join(this.dataDir, 'program.json'));
  private readonly speech = new SpeechLibrary(join(this.dataDir, 'speech'), this.server, () => this.store.settings.serverUrl);
  private readonly reporter = new PlayedReporter(this.server, (ids) => this.sync.forget(ids));
  private readonly coordinator = new BreakCoordinator(
    new BreakProgramComposer(join(assetsDir, 'bell.wav'), this.speech, existsSync),
    () => this.store.settings,
    () => this.sync.program.queue.filter((song) => !this.reporter.pending().includes(song.id)),
    this.window,
    { announce: (title, body) => new Notification({ title, body, silent: true }).show() },
    this.reporter,
  );
  private readonly scheduler = new BellScheduler(
    () => this.sync.program.schedules,
    (schedule) => void this.coordinator.ring(schedule, { rehearsal: false }),
  );
  private tray: Tray | null = null;
  private player: PlayerState = { playing: false, label: '', title: '', kind: null };

  start(): void {
    registerIpcHandlers(this);
    this.window.open(!this.launcher.launchedHidden() || !this.server.configured());
    this.createTray();
    this.launcher.apply(this.store.settings.launchAtLogin);
    this.sync.subscribe(() => {
      void this.reporter.flush();
      this.prepareMessages();
      this.window.status(this.status());
      this.refreshTray();
    });
    this.sync.start();
    this.scheduler.start();
    powerSaveBlocker.start('prevent-app-suspension');
  }

  settings(): Settings {
    return this.store.settings;
  }

  async saveSettings(value: unknown): Promise<Settings> {
    const saved = this.store.save(value);
    this.launcher.apply(saved.launchAtLogin);
    await this.sync.refresh();
    return saved;
  }

  status(): StatusView {
    const { schedules, queue } = this.sync.program;
    const next = nextBell(schedules, new Date());
    const upcoming = next ? schedules.find((s) => s.id === next.id) : undefined;
    return {
      next,
      queue: queue.filter((song) => !this.reporter.pending().includes(song.id)),
      sync: this.sync.state,
      messageReady: upcoming?.message ? this.speech.has(upcoming.message) : null,
    };
  }

  async syncNow(): Promise<StatusView> {
    await this.sync.refresh();
    return this.status();
  }

  async rehearse(): Promise<void> {
    const schedules = this.sync.program.schedules;
    const next = nextBell(schedules, new Date());
    const schedule: BreakSchedule = schedules.find((s) => s.id === next?.id) ??
      schedules[0] ?? { id: 'rehearsal', label: 'Rung thử', time: '00:00', weekdays: [], enabled: true, message: '', musicMinutes: 1 };
    await this.coordinator.ring(schedule, { rehearsal: true });
  }

  stop(): void {
    this.coordinator.stop();
  }

  playerChanged(state: PlayerState): void {
    this.player = state;
    this.refreshTray();
  }

  songStarted(requestId: string): void {
    this.coordinator.songStarted(requestId);
  }

  reveal(): void {
    this.window.reveal();
  }

  prepareToQuit(): void {
    this.scheduler.stop();
    this.sync.stop();
    this.window.prepareToQuit();
  }

  private prepareMessages(): void {
    for (const schedule of this.sync.program.schedules) {
      if (schedule.enabled && schedule.message) {
        this.speech
          .audioFor(schedule.message)
          .then(() => this.window.status(this.status()))
          .catch(() => undefined);
      }
    }
  }

  private createTray(): void {
    const icon = process.platform === 'darwin' ? 'trayTemplate.png' : 'tray.png';
    this.tray = new Tray(nativeImage.createFromPath(join(assetsDir, icon)));
    this.tray.setToolTip('Chuông Ra Chơi');
    this.tray.on('click', () => this.window.reveal());
    this.refreshTray();
  }

  private refreshTray(): void {
    if (!this.tray) return;
    const next = nextBell(this.sync.program.schedules, new Date());
    const waiting = next
      ? `Chuông tới: ${new Date(next.at).toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit', hour12: false })} · ${next.label}`
      : 'Chưa có giờ chuông';
    this.tray.setContextMenu(
      Menu.buildFromTemplate([
        { label: this.player.playing ? `Đang phát: ${this.player.title}` : waiting, enabled: false },
        { type: 'separator' },
        { label: 'Mở Chuông Ra Chơi', click: () => this.window.reveal() },
        { label: 'Dừng phát', enabled: this.player.playing, click: () => this.coordinator.stop() },
        { type: 'separator' },
        { label: 'Thoát', click: () => app.quit() },
      ]),
    );
  }
}

if (!app.requestSingleInstanceLock()) {
  app.quit();
} else {
  app.setAppUserModelId('vn.school-bell.app');
  let bellApp: SchoolBellApp | null = null;
  app.on('second-instance', () => bellApp?.reveal());
  app.on('activate', () => bellApp?.reveal());
  app.on('before-quit', () => bellApp?.prepareToQuit());
  app.on('window-all-closed', () => undefined);
  void app.whenReady().then(() => {
    bellApp = new SchoolBellApp();
    bellApp.start();
  });
}
