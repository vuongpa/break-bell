import { BrowserWindow, nativeImage } from 'electron';
import { join } from 'node:path';
import { Channel } from '../shared/channels';
import type { BreakProgram, StatusView, UpdateState } from '../shared/contract';
import type { PlayerOutput } from './break-coordinator';

export class BellWindow implements PlayerOutput {
  private window: BrowserWindow | null = null;
  private quitting = false;

  constructor(
    private readonly distDir: string,
    private readonly iconPath: string,
  ) {}

  open(visible: boolean): void {
    if (this.window) return;
    this.window = new BrowserWindow({
      width: 1080,
      height: 720,
      minWidth: 860,
      minHeight: 560,
      show: false,
      title: 'Break Bell',
      icon: nativeImage.createFromPath(this.iconPath),
      backgroundColor: '#fbfaf6',
      autoHideMenuBar: true,
      webPreferences: {
        preload: join(this.distDir, 'preload', 'preload.js'),
        contextIsolation: true,
        sandbox: true,
        nodeIntegration: false,
        backgroundThrottling: false,
        autoplayPolicy: 'no-user-gesture-required',
      },
    });
    this.window.on('close', (event) => {
      if (this.quitting) return;
      event.preventDefault();
      this.window?.hide();
    });
    this.window.once('ready-to-show', () => {
      if (visible) this.window?.show();
    });
    this.window.webContents.setWindowOpenHandler(() => ({ action: 'deny' }));
    void this.window.loadFile(join(this.distDir, 'renderer', 'index.html'));
  }

  reveal(): void {
    if (!this.window) return;
    if (this.window.isMinimized()) this.window.restore();
    this.window.show();
    this.window.focus();
  }

  prepareToQuit(): void {
    this.quitting = true;
  }

  play(program: BreakProgram): void {
    this.window?.webContents.send(Channel.PlayerPlay, program);
  }

  stop(): void {
    this.window?.webContents.send(Channel.PlayerStop);
  }

  warn(message: string): void {
    this.window?.webContents.send(Channel.Warning, message);
  }

  update(state: UpdateState): void {
    this.window?.webContents.send(Channel.UpdateChanged, state);
  }

  status(view: StatusView): void {
    this.window?.webContents.send(Channel.StatusChanged, view);
  }
}
