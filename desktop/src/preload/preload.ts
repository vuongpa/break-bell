import { contextBridge, ipcRenderer } from 'electron';
import { Channel } from '../shared/channels';
import type { BellApi, BreakProgram, StatusView } from '../shared/contract';

const api: BellApi = {
  loadSettings: () => ipcRenderer.invoke(Channel.LoadSettings),
  saveSettings: (settings) => ipcRenderer.invoke(Channel.SaveSettings, settings),
  status: () => ipcRenderer.invoke(Channel.Status),
  syncNow: () => ipcRenderer.invoke(Channel.SyncNow),
  pickBellFile: () => ipcRenderer.invoke(Channel.PickBell),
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
  onStatus: (listener) => {
    ipcRenderer.on(Channel.StatusChanged, (_event, status: StatusView) => listener(status));
  },
};

contextBridge.exposeInMainWorld('bell', api);
