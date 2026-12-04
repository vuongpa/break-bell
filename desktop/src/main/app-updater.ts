import { app } from 'electron';
import { autoUpdater } from 'electron-updater';

const CHECK_EVERY_MS = 60 * 60 * 1000;
const RETRY_INSTALL_MS = 5 * 60 * 1000;

export interface UpdateHost {
  busy(): boolean;
}

export class AppUpdater {
  private timer: NodeJS.Timeout | null = null;
  private ready = false;

  constructor(private readonly host: UpdateHost) {}

  start(): void {
    if (!app.isPackaged || process.platform === 'darwin') return;
    autoUpdater.autoDownload = true;
    autoUpdater.autoInstallOnAppQuit = true;
    autoUpdater.on('update-downloaded', () => {
      this.ready = true;
      this.installWhenIdle();
    });
    autoUpdater.on('error', (error) => console.warn('Update check failed', error));
    void this.check();
    this.timer = setInterval(() => (this.ready ? this.installWhenIdle() : void this.check()), CHECK_EVERY_MS);
  }

  stop(): void {
    if (this.timer) clearInterval(this.timer);
  }

  private async check(): Promise<void> {
    await autoUpdater.checkForUpdates().catch(() => undefined);
  }

  private installWhenIdle(): void {
    if (this.host.busy()) {
      setTimeout(() => this.installWhenIdle(), RETRY_INSTALL_MS);
      return;
    }
    autoUpdater.quitAndInstall(true, true);
  }
}
