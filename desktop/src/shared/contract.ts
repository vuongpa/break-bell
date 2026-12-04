export type Weekday = 0 | 1 | 2 | 3 | 4 | 5 | 6;

export interface BreakSchedule {
  id: string;
  label: string;
  time: string;
  weekdays: Weekday[];
  enabled: boolean;
  message: string;
  musicMinutes: number;
}

export interface SongRequest {
  id: string;
  videoId: string;
  title: string;
  requester: string;
  dedication: string;
}

export interface Program {
  schedules: BreakSchedule[];
  queue: SongRequest[];
}

export interface Settings {
  serverUrl: string;
  deviceToken: string;
  bellFile: string | null;
  volume: number;
  launchAtLogin: boolean;
}

export type TrackKind = 'bell' | 'message' | 'song';

export interface Track {
  kind: TrackKind;
  title: string;
  url: string;
  requestId?: string;
}

export interface BreakProgram {
  label: string;
  tracks: Track[];
  musicMinutes: number;
  volume: number;
  embedOrigin: string;
}

export interface PlayerState {
  playing: boolean;
  label: string;
  title: string;
  kind: TrackKind | null;
}

export type SyncState =
  | { state: 'unconfigured' }
  | { state: 'ok'; at: string }
  | { state: 'failed'; at: string; reason: string; lastOkAt: string | null };

export interface StatusView {
  next: { id: string; label: string; at: string } | null;
  queue: SongRequest[];
  sync: SyncState;
  messageReady: boolean | null;
}

export interface BellApi {
  loadSettings(): Promise<Settings>;
  saveSettings(settings: Settings): Promise<Settings>;
  status(): Promise<StatusView>;
  syncNow(): Promise<StatusView>;
  pickBellFile(): Promise<string | null>;
  rehearse(): Promise<void>;
  stop(): Promise<void>;
  reportPlayer(state: PlayerState): void;
  reportSongStarted(requestId: string): void;
  onPlay(listener: (program: BreakProgram) => void): void;
  onStop(listener: () => void): void;
  onWarning(listener: (message: string) => void): void;
  onStatus(listener: (status: StatusView) => void): void;
}
