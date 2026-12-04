import { app } from 'electron';
import { autoUpdater } from 'electron-updater';
import type { UpdateState } from '../shared/contract';

const CHECK_EVERY_MS = 60 * 60 * 1000;
const RETRY_INSTALL_MS = 5 * 60 * 1000;

export interface UpdateHost {
  busy(): boolean;
  changed(state: UpdateState): void;
}

export class AppUpdater {
  private timer: NodeJS.Timeout | null = null;
  private current: UpdateState = AppUpdater.supported() ? { state: 'idle' } : { state: 'unsupported' };

  constructor(private readonly host: UpdateHost) {}

  private static supported(): boolean {
    return app.isPackaged && process.platform !== 'darwin';
  }

  get state(): UpdateState {
    return this.current;
  }

  start(): void {
    if (!AppUpdater.supported()) return;
    autoUpdater.autoDownload = true;
    autoUpdater.autoInstallOnAppQuit = true;
    autoUpdater.on('checking-for-update', () => this.set({ state: 'checking' }));
    autoUpdater.on('update-not-available', () => this.set({ state: 'latest' }));
    autoUpdater.on('update-available', (info) => this.set({ state: 'downloading', version: info.version, percent: 0 }));
    autoUpdater.on('download-progress', (progress) => {
      if (this.current.state === 'downloading') this.set({ ...this.current, percent: Math.round(progress.percent) });
    });
    autoUpdater.on('update-downloaded', (info) => {
      this.set({ state: 'ready', version: info.version });
      this.installWhenIdle();
    });
    autoUpdater.on('error', (error) => this.set({ state: 'failed', reason: error.message }));
    void this.check();
    this.timer = setInterval(() => (this.current.state === 'ready' ? this.installWhenIdle() : void this.check()), CHECK_EVERY_MS);
  }

  stop(): void {
    if (this.timer) clearInterval(this.timer);
  }

  async check(): Promise<UpdateState> {
    if (!AppUpdater.supported() || this.current.state === 'downloading' || this.current.state === 'ready') return this.current;
    await autoUpdater.checkForUpdates().catch((error: Error) => this.set({ state: 'failed', reason: error.message }));
    return this.current;
  }

  installNow(): void {
    if (this.current.state === 'ready') autoUpdater.quitAndInstall(true, true);
  }

  private set(state: UpdateState): void {
    this.current = state;
    this.host.changed(state);
  }

  private installWhenIdle(): void {
    if (this.host.busy()) {
      setTimeout(() => this.installWhenIdle(), RETRY_INSTALL_MS);
      return;
    }
    this.installNow();
  }
}
