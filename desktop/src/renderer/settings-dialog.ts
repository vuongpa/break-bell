import type { BellApi, Settings } from '../shared/contract.js';
import { byId, fileName } from './dom.js';

export class SettingsDialog {
  private readonly dialog = byId<HTMLDialogElement>('settings');
  private readonly serverUrl = byId<HTMLInputElement>('server-url');
  private readonly deviceToken = byId<HTMLInputElement>('device-token');
  private readonly bellName = byId<HTMLSpanElement>('bell-name');
  private readonly volume = byId<HTMLInputElement>('volume');
  private readonly launch = byId<HTMLInputElement>('launch-at-login');
  private readonly statusLine = byId<HTMLParagraphElement>('settings-status');
  private bellFile: string | null = null;

  constructor(
    private readonly api: BellApi,
    private readonly onSaved: (settings: Settings) => void,
  ) {
    byId('open-settings').addEventListener('click', () => void this.open());
    byId('cancel-settings').addEventListener('click', () => this.dialog.close());
    byId('pick-bell').addEventListener('click', async () => {
      const file = await this.api.pickBellFile();
      if (file) this.setBell(file);
    });
    byId('reset-bell').addEventListener('click', () => this.setBell(null));
    byId('settings-form').addEventListener('submit', (event) => {
      event.preventDefault();
      void this.save();
    });
  }

  async open(): Promise<void> {
    const settings = await this.api.loadSettings();
    this.serverUrl.value = settings.serverUrl;
    this.deviceToken.value = settings.deviceToken;
    this.setBell(settings.bellFile);
    this.volume.value = String(settings.volume);
    this.launch.checked = settings.launchAtLogin;
    this.statusLine.textContent = '';
    if (!this.dialog.open) this.dialog.showModal();
  }

  private setBell(file: string | null): void {
    this.bellFile = file;
    this.bellName.textContent = file ? fileName(file) : 'Chuông mặc định';
    this.bellName.title = file ?? '';
  }

  private async save(): Promise<void> {
    this.statusLine.textContent = 'Đang kết nối thử…';
    const saved = await this.api.saveSettings({
      serverUrl: this.serverUrl.value,
      deviceToken: this.deviceToken.value,
      bellFile: this.bellFile,
      volume: Number(this.volume.value),
      launchAtLogin: this.launch.checked,
    });
    const status = await this.api.status();
    if (status.sync.state === 'failed') {
      this.statusLine.textContent = `Đã lưu nhưng chưa kết nối được: ${status.sync.reason}`;
      return;
    }
    this.dialog.close();
    this.onSaved(saved);
  }
}
