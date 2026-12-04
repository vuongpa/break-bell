import type { BreakSchedule, Program, Settings, SongRequest, Weekday } from '../shared/contract';

const TIME_PATTERN = /^([01]\d|2[0-3]):([0-5]\d)$/;
const VIDEO_ID_PATTERN = /^[A-Za-z0-9_-]{11}$/;

export const DEFAULT_SETTINGS: Settings = {
  serverUrl: '',
  deviceToken: '',
  bellFile: null,
  volume: 0.9,
  launchAtLogin: true,
};

type Raw = Record<string, unknown>;

function record(value: unknown): Raw {
  return value !== null && typeof value === 'object' && !Array.isArray(value) ? (value as Raw) : {};
}

function text(value: unknown): string {
  return typeof value === 'string' ? value : '';
}

function clamp(value: unknown, min: number, max: number, fallback: number): number {
  return typeof value === 'number' && Number.isFinite(value) ? Math.min(max, Math.max(min, value)) : fallback;
}

export function parseSettings(value: unknown): Settings {
  const raw = record(value);
  return {
    serverUrl: text(raw.serverUrl).trim().replace(/\/+$/, ''),
    deviceToken: text(raw.deviceToken).trim(),
    bellFile: text(raw.bellFile) || null,
    volume: clamp(raw.volume, 0, 1, DEFAULT_SETTINGS.volume),
    launchAtLogin: raw.launchAtLogin !== false,
  };
}

function parseSchedule(value: unknown): BreakSchedule | null {
  const raw = record(value);
  const time = text(raw.time);
  const id = text(raw.id);
  if (!id || !TIME_PATTERN.test(time)) return null;
  const weekdays = Array.isArray(raw.weekdays)
    ? raw.weekdays.filter((d): d is Weekday => Number.isInteger(d) && d >= 0 && d <= 6)
    : [];
  return {
    id,
    label: text(raw.label) || 'Ra chơi',
    time,
    weekdays,
    enabled: raw.enabled !== false,
    message: text(raw.message).trim(),
    musicMinutes: Math.round(clamp(raw.musicMinutes, 0, 240, 15)),
  };
}

function parseSong(value: unknown): SongRequest | null {
  const raw = record(value);
  const id = text(raw.id);
  const videoId = text(raw.videoId);
  if (!id || !VIDEO_ID_PATTERN.test(videoId)) return null;
  return {
    id,
    videoId,
    title: text(raw.title) || videoId,
    requester: text(raw.requester),
    dedication: text(raw.dedication),
  };
}

export function parseProgram(value: unknown): Program {
  const raw = record(value);
  const list = <T>(items: unknown, parse: (item: unknown) => T | null): T[] =>
    Array.isArray(items) ? items.map(parse).filter((item): item is T => item !== null) : [];
  return { schedules: list(raw.schedules, parseSchedule), queue: list(raw.queue, parseSong) };
}
