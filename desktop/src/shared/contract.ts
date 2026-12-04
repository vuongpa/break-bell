export type Weekday = 0 | 1 | 2 | 3 | 4 | 5 | 6;

export interface BreakSchedule {
  id: string;
  label: string;
  time: string;
  weekdays: Weekday[];
  enabled: boolean;
  message: string;
  durationMinutes: number;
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
  holidays: string[];
  queue: SongRequest[];
  volume: number;
  voice: string;
  bell: ServerBell | null;
}

export interface ServerBell {
  id: string;
  name: string;
}

export interface Settings {
  serverUrl: string;
  deviceToken: string;
  deviceName: string;
  bellFile: string | null;
  launchAtLogin: boolean;
}

export type TrackKind = 'bell' | 'message' | 'note' | 'song';

export interface Track {
  kind: TrackKind;
  title: string;
  url: string;
  requestId?: string;
}

export interface BreakProgram {
  label: string;
  tracks: Track[];
  stopAfterMs: number | null;
  volume: number;
}

export interface PlayerState {
  playing: boolean;
  label: string;
  title: string;
  kind: TrackKind | null;
}

export type SyncState =
  | { state: 'unpaired' }
  | { state: 'ok'; at: string }
  | { state: 'failed'; at: string; reason: string; lastOkAt: string | null };

export interface StatusView {
  deviceName: string;
  next: { id: string; label: string; at: string } | null;
  onNow: { label: string; until: string } | null;
  queue: SongRequest[];
  sync: SyncState;
  messageReady: boolean | null;
  rehearsalMessage: string;
  clockOffsetMs: number;
}

export interface LocalPreferences {
  bellFile: string | null;
  launchAtLogin: boolean;
}

export interface PreferencesView extends LocalPreferences {
  serverBellName: string | null;
  version: string;
}

export interface BellApi {
  status(): Promise<StatusView>;
  pair(serverUrl: string, code: string): Promise<StatusView>;
  unpair(): Promise<StatusView>;
  preferences(): Promise<PreferencesView>;
  savePreferences(preferences: LocalPreferences): Promise<PreferencesView>;
  pickBellFile(): Promise<string | null>;
  syncNow(): Promise<StatusView>;
  rehearse(): Promise<void>;
  stop(): Promise<void>;
  reportPlayer(state: PlayerState): void;
  reportSongStarted(requestId: string): void;
  onPlay(listener: (program: BreakProgram) => void): void;
  onStop(listener: () => void): void;
  onWarning(listener: (message: string) => void): void;
  onStatus(listener: (status: StatusView) => void): void;
}
