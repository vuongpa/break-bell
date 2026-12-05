import { ipcMain } from 'electron';
import { Channel } from '../shared/channels';
import type { LocalPreferences, PlayerState, PreferencesView, StatusView, UpdateState } from '../shared/contract';


export interface PlayerController {
  status(): StatusView;
  pair(serverUrl: string, code: string): Promise<StatusView>;
  unpair(): StatusView;
  preferences(): PreferencesView;
  savePreferences(value: LocalPreferences): PreferencesView;
  syncNow(): Promise<StatusView>;
  checkUpdate(): Promise<UpdateState>;
  installUpdate(): void;
  settingsOpen(open: boolean): void;
  rehearse(): Promise<void>;
  stop(): void;
  playerChanged(state: PlayerState): void;
  songStarted(requestId: string): void;
}

export function registerIpcHandlers(controller: PlayerController): void {
  ipcMain.handle(Channel.Status, () => controller.status());
  ipcMain.handle(Channel.Pair, (_event, serverUrl: string, code: string) => controller.pair(String(serverUrl), String(code)));
  ipcMain.handle(Channel.Unpair, () => controller.unpair());
  ipcMain.handle(Channel.Preferences, () => controller.preferences());
  ipcMain.handle(Channel.SavePreferences, (_event, value: LocalPreferences) => controller.savePreferences(value));
  ipcMain.handle(Channel.SyncNow, () => controller.syncNow());
  ipcMain.handle(Channel.CheckUpdate, () => controller.checkUpdate());
  ipcMain.handle(Channel.InstallUpdate, () => controller.installUpdate());
  ipcMain.handle(Channel.Rehearse, () => controller.rehearse());
  ipcMain.handle(Channel.Stop, () => controller.stop());

  ipcMain.on(Channel.SettingsOpen, (_event, open: unknown) => controller.settingsOpen(open === true));
  ipcMain.on(Channel.PlayerState, (_event, state: PlayerState) => controller.playerChanged(state));
  ipcMain.on(Channel.SongStarted, (_event, requestId: unknown) => {
    if (typeof requestId === 'string') controller.songStarted(requestId);
  });
}
