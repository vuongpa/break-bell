import type { BreakSchedule, Program, ServerBell, Settings, SongRequest, Weekday } from '../shared/contract';

const TIME_PATTERN = /^([01]\d|2[0-3]):([0-5]\d)$/;
const DATE_PATTERN = /^\d{4}-\d{2}-\d{2}$/;
const VIDEO_ID_PATTERN = /^[A-Za-z0-9_-]{11}$/;
const BELL_ID_PATTERN = /^[a-f0-9]{12}\.(mp3|wav|ogg|m4a|aac|webm|flac)$/;

export const DEFAULT_SETTINGS: Settings = {
  serverUrl: '',
  deviceToken: '',
  deviceName: '',
  bellFile: null,
  launchAtLogin: true,
};

export const EMPTY_PROGRAM: Program = { schedules: [], holidays: [], queue: [], volume: 0.9, voice: '', bell: null };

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

export function normalizeServerUrl(value: string): string {
  const trimmed = value.trim().replace(/\/+$/, '');
  if (!trimmed) return '';
  return /^https?:\/\//.test(trimmed) ? trimmed : `https://${trimmed}`;
}

export function parseSettings(value: unknown): Settings {
  const raw = record(value);
  return {
    serverUrl: normalizeServerUrl(text(raw.serverUrl)),
    deviceToken: text(raw.deviceToken).trim(),
    deviceName: text(raw.deviceName),
    bellFile: text(raw.bellFile) || null,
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
    label: text(raw.label) || 'Break',
    time,
    weekdays,
    enabled: raw.enabled !== false,
    message: text(raw.message).trim(),
    durationMinutes: Math.round(clamp(raw.duration_minutes ?? raw.durationMinutes, 0, 240, 10)),
    music: raw.music !== false,
  };
}

function parseSong(value: unknown): SongRequest | null {
  const raw = record(value);
  const id = text(raw.id);
  const videoId = text(raw.video_id ?? raw.videoId);
  if (!id || !VIDEO_ID_PATTERN.test(videoId)) return null;
  return {
    id,
    videoId,
    title: text(raw.title) || videoId,
    requester: text(raw.requester),
    dedication: text(raw.dedication),
  };
}

function parseBell(raw: Raw): ServerBell | null {
  const settings = record(raw.settings);
  const cached = record(raw.bell);
  const id = text(settings.bell_id ?? cached.id);
  return BELL_ID_PATTERN.test(id) ? { id, name: text(settings.bell_name ?? cached.name) || 'Custom bell' } : null;
}

export function parseProgram(value: unknown): Program {
  const raw = record(value);
  const list = <T>(items: unknown, parse: (item: unknown) => T | null): T[] =>
    Array.isArray(items) ? items.map(parse).filter((item): item is T => item !== null) : [];
  const holidays = Array.isArray(raw.holidays)
    ? raw.holidays.map((d) => (typeof d === 'string' ? d : text(record(d).day))).filter((d) => DATE_PATTERN.test(d))
    : [];
  return {
    schedules: list(raw.schedules, parseSchedule),
    holidays,
    queue: list(raw.queue, parseSong),
    volume: clamp(record(raw.settings).volume ?? raw.volume, 0, 1, EMPTY_PROGRAM.volume),
    voice: text(record(raw.settings).voice ?? raw.voice),
    bell: parseBell(raw),
  };
}
