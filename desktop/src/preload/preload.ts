import { contextBridge, ipcRenderer } from 'electron';
import { Channel } from '../shared/channels';
import type { BellApi, BreakProgram, StatusView, UpdateState } from '../shared/contract';

const api: BellApi = {
  status: () => ipcRenderer.invoke(Channel.Status),
  pair: (serverUrl, code) => ipcRenderer.invoke(Channel.Pair, serverUrl, code),
  unpair: () => ipcRenderer.invoke(Channel.Unpair),
  preferences: () => ipcRenderer.invoke(Channel.Preferences),
  savePreferences: (preferences) => ipcRenderer.invoke(Channel.SavePreferences, preferences),
  pickBellFile: () => ipcRenderer.invoke(Channel.PickBell),
  syncNow: () => ipcRenderer.invoke(Channel.SyncNow),
  checkUpdate: () => ipcRenderer.invoke(Channel.CheckUpdate),
  installUpdate: () => ipcRenderer.invoke(Channel.InstallUpdate),
  reportSettingsOpen: (open) => ipcRenderer.send(Channel.SettingsOpen, open),
  rehearse: () => ipcRenderer.invoke(Channel.Rehearse),
  stop: () => ipcRenderer.invoke(Channel.Stop),
  reportPlayer: (state) => ipcRenderer.send(Channel.PlayerState, state),
  reportSongStarted: (requestId) => ipcRenderer.send(Channel.SongStarted, requestId),
  onPlay: (listener) => {
    ipcRenderer.on(Channel.PlayerPlay, (_event, program: BreakProgram) => listener(program));
  },
  onStop: (listener) => {
    ipcRenderer.on(Channel.PlayerStop, () => listener());
  },
  onWarning: (listener) => {
    ipcRenderer.on(Channel.Warning, (_event, message: string) => listener(message));
  },
  onUpdate: (listener) => {
    ipcRenderer.on(Channel.UpdateChanged, (_event, state: UpdateState) => listener(state));
  },
  onStatus: (listener) => {
    ipcRenderer.on(Channel.StatusChanged, (_event, status: StatusView) => listener(status));
  },
};

contextBridge.exposeInMainWorld('bell', api);
