import type { BreakProgram, PlayerState, Track } from '../shared/contract.js';

const FADE_MS = 4000;
const EMBED_START_TIMEOUT_MS = 30_000;
const PROBE_TIMEOUT_MS = 5000;
const YOUTUBE_ERRORS: Record<number, string> = {
  2: 'the link is broken',
  5: 'YouTube couldn\'t play it',
  100: 'the video was removed or made private',
  101: 'the owner doesn\'t allow it outside YouTube',
  150: 'the owner doesn\'t allow it outside YouTube',
};

interface PlaybackEvents {
  started(durationMs: number | null): void;
  ended(): void;
  failed(reason: string): void;
}

interface TrackPlayback {
  start(track: Track, volume: number, events: PlaybackEvents): void;
  setVolume(volume: number): void;
  stop(): void;
}

class AudioPlayback implements TrackPlayback {
  private readonly audio = new Audio();
  private events: PlaybackEvents | null = null;

  constructor() {
    this.audio.addEventListener('playing', () => this.events?.started(finiteMs(this.audio.duration)));
    this.audio.addEventListener('ended', () => this.events?.ended());
    this.audio.addEventListener('error', () => this.events?.failed("couldn't open the audio file"));
  }

  start(track: Track, volume: number, events: PlaybackEvents): void {
    this.events = events;
    this.audio.volume = volume;
    this.audio.src = track.url;
    this.audio.play().catch(() => undefined);
  }

  setVolume(volume: number): void {
    this.audio.volume = volume;
  }

  stop(): void {
    this.events = null;
    this.audio.pause();
    this.audio.removeAttribute('src');
    this.audio.load();
  }
}

class EmbedPlayback implements TrackPlayback {
  private frame: HTMLIFrameElement | null = null;
  private events: PlaybackEvents | null = null;
  private startTimer: number | null = null;
  private origin = '';

  constructor(private readonly host: HTMLElement) {
    window.addEventListener('message', (event) => {
      const data = event.data as { source?: string; type?: string; detail?: number; durationMs?: number };
      if (!this.frame || event.source !== this.frame.contentWindow || event.origin !== this.origin) return;
      if (data?.source !== 'break-bell-player') return;
      if (data.type === 'playing') {
        this.clearStartTimer();
        this.events?.started(typeof data.durationMs === 'number' && data.durationMs > 0 ? data.durationMs : null);
      }
      if (data.type === 'ended') this.events?.ended();
      if (data.type === 'error') this.events?.failed(YOUTUBE_ERRORS[data.detail ?? 0] ?? 'YouTube couldn\'t play it');
    });
  }

  start(track: Track, _volume: number, events: PlaybackEvents): void {
    this.stop();
    this.events = events;
    this.origin = new URL(track.url).origin;
    this.frame = document.createElement('iframe');
    this.frame.allow = 'autoplay; encrypted-media';
    this.frame.src = track.url;
    this.frame.title = track.title;
    this.host.replaceChildren(this.frame);
    this.startTimer = window.setTimeout(() => this.events?.failed('it took too long to start'), EMBED_START_TIMEOUT_MS);
  }

  setVolume(volume: number): void {
    this.frame?.contentWindow?.postMessage({ type: 'volume', value: volume }, this.origin);
  }

  stop(): void {
    this.clearStartTimer();
    this.events = null;
    this.frame = null;
    this.host.replaceChildren();
  }

  private clearStartTimer(): void {
    if (this.startTimer !== null) window.clearTimeout(this.startTimer);
    this.startTimer = null;
  }
}

function finiteMs(seconds: number): number | null {
  return Number.isFinite(seconds) && seconds > 0 ? seconds * 1000 : null;
}

function probeDurationMs(track: Track): Promise<number | null> {
  if (track.source !== 'file') return Promise.resolve(null);
  return new Promise((resolve) => {
    const probe = new Audio();
    const finish = (value: number | null) => {
      window.clearTimeout(timer);
      probe.removeAttribute('src');
      probe.load();
      resolve(value);
    };
    const timer = window.setTimeout(() => finish(null), PROBE_TIMEOUT_MS);
    probe.preload = 'metadata';
    probe.addEventListener('loadedmetadata', () => finish(finiteMs(probe.duration)), { once: true });
    probe.addEventListener('error', () => finish(null), { once: true });
    probe.src = track.url;
  });
}

function clock(ms: number): string {
  const seconds = Math.max(0, Math.round(ms / 1000));
  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`;
}

export interface PlayerObserver {
  changed(state: PlayerState): void;
  songStarted(requestId: string): void;
  trackFailed(message: string): void;
}

export class SequentialPlayer {
  private readonly audio = new AudioPlayback();
  private readonly embed: EmbedPlayback;
  private active: TrackPlayback | null = null;
  private queue: Track[] = [];
  private program: BreakProgram | null = null;
  private musicTimer: number | null = null;
  private fadeTimer: number | null = null;
  private musicEndsAt: number | null = null;
  private musicWindowMs = 0;
  private songPlayed = false;
  private fittedRequest: string | null = null;
  private run = 0;

  constructor(
    embedHost: HTMLElement,
    private readonly observer: PlayerObserver,
  ) {
    this.embed = new EmbedPlayback(embedHost);
  }

  play(program: BreakProgram): void {
    this.halt();
    this.program = program;
    this.queue = [...program.tracks];
    this.armStop(program.stopAfterMs);
    void this.startCurrent();
  }

  stop(): void {
    this.halt();
    this.program = null;
    this.publish();
  }

  private async startCurrent(): Promise<void> {
    const track = this.queue[0];
    if (!track || !this.program) {
      this.stop();
      return;
    }
    if (track.requestId && track.requestId !== this.fittedRequest) {
      const run = this.run;
      const neededMs = await this.requestDurationMs(track.requestId);
      if (run !== this.run) return;
      if (!this.fits(neededMs)) {
        this.postpone(track.requestId, neededMs);
        return;
      }
      this.fittedRequest = track.requestId;
    }
    this.active = track.source === 'embed' ? this.embed : this.audio;
    this.active.start(track, this.program.volume, {
      started: (durationMs) => {
        if (track.kind !== 'song' || !track.requestId) return;
        if (durationMs !== null && !this.fits(durationMs)) {
          this.active?.stop();
          this.postpone(track.requestId, durationMs);
          return;
        }
        this.songPlayed = true;
        this.observer.songStarted(track.requestId);
      },
      ended: () => this.advance(),
      failed: (reason) => {
        this.observer.trackFailed(`Skipped “${track.title}”: ${reason}`);
        this.advance();
      },
    });
    this.publish();
  }

  private async requestDurationMs(requestId: string): Promise<number> {
    const durations = await Promise.all(this.queue.filter((t) => t.requestId === requestId).map(probeDurationMs));
    return durations.reduce<number>((sum, ms) => sum + (ms ?? 0), 0);
  }

  private fits(durationMs: number): boolean {
    if (!this.program?.songsMustFinish || this.musicEndsAt === null) return true;
    if (durationMs > this.musicWindowMs) return !this.songPlayed;
    return performance.now() + durationMs <= this.musicEndsAt;
  }

  private postpone(requestId: string, neededMs: number): void {
    const song = this.queue.find((t) => t.requestId === requestId && t.kind === 'song');
    const leftMs = this.musicEndsAt === null ? 0 : this.musicEndsAt - performance.now();
    this.observer.trackFailed(`Moved “${song?.title ?? 'a song'}” to the next break: it needs ${clock(neededMs)}, ${clock(leftMs)} left`);
    this.queue = this.queue.filter((t) => t.requestId !== requestId);
    void this.startCurrent();
  }

  private advance(): void {
    this.active?.stop();
    this.queue.shift();
    void this.startCurrent();
  }

  private armStop(afterMs: number | null): void {
    if (afterMs === null) return;
    this.musicWindowMs = afterMs - FADE_MS;
    this.musicEndsAt = performance.now() + this.musicWindowMs;
    this.musicTimer = window.setTimeout(() => this.fadeOut(), Math.max(0, afterMs - FADE_MS));
  }

  private fadeOut(): void {
    const start = this.program?.volume ?? 1;
    const began = performance.now();
    this.fadeTimer = window.setInterval(() => {
      const progress = Math.min(1, (performance.now() - began) / FADE_MS);
      this.active?.setVolume(start * (1 - progress));
      if (progress >= 1) this.stop();
    }, 200);
  }

  private halt(): void {
    this.run += 1;
    this.musicEndsAt = null;
    this.musicWindowMs = 0;
    this.songPlayed = false;
    this.fittedRequest = null;
    if (this.musicTimer !== null) window.clearTimeout(this.musicTimer);
    if (this.fadeTimer !== null) window.clearInterval(this.fadeTimer);
    this.musicTimer = null;
    this.fadeTimer = null;
    this.queue = [];
    this.audio.stop();
    this.embed.stop();
    this.active = null;
  }

  private publish(): void {
    const track = this.queue[0];
    this.observer.changed({
      playing: Boolean(track),
      label: this.program?.label ?? '',
      title: track?.title ?? '',
      kind: track?.kind ?? null,
    });
  }
}
