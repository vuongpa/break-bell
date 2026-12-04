import { BrowserWindow, dialog, ipcMain } from 'electron';
import { Channel } from '../shared/channels';
import type { PlayerState, Settings, StatusView } from '../shared/contract';

const AUDIO_EXTENSIONS = ['mp3', 'wav', 'ogg', 'oga', 'm4a', 'aac', 'flac', 'opus', 'webm'];

export interface BellController {
  settings(): Settings;
  saveSettings(value: unknown): Promise<Settings>;
  status(): StatusView;
  syncNow(): Promise<StatusView>;
  rehearse(): Promise<void>;
  stop(): void;
  playerChanged(state: PlayerState): void;
  songStarted(requestId: string): void;
}

export function registerIpcHandlers(controller: BellController): void {
  ipcMain.handle(Channel.LoadSettings, () => controller.settings());
  ipcMain.handle(Channel.SaveSettings, (_event, value: unknown) => controller.saveSettings(value));
  ipcMain.handle(Channel.Status, () => controller.status());
  ipcMain.handle(Channel.SyncNow, () => controller.syncNow());
  ipcMain.handle(Channel.Rehearse, () => controller.rehearse());
  ipcMain.handle(Channel.Stop, () => controller.stop());

  ipcMain.handle(Channel.PickBell, async (event) => {
    const owner = BrowserWindow.fromWebContents(event.sender);
    const options: Electron.OpenDialogOptions = {
      title: 'Chọn âm thanh chuông',
      properties: ['openFile'],
      filters: [{ name: 'Âm thanh', extensions: AUDIO_EXTENSIONS }],
    };
    const result = owner ? await dialog.showOpenDialog(owner, options) : await dialog.showOpenDialog(options);
    return result.canceled ? null : (result.filePaths[0] ?? null);
  });

  ipcMain.on(Channel.PlayerState, (_event, state: PlayerState) => controller.playerChanged(state));
  ipcMain.on(Channel.SongStarted, (_event, requestId: unknown) => {
    if (typeof requestId === 'string') controller.songStarted(requestId);
  });
}
