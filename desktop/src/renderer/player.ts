import type { BreakProgram, PlayerState, Track } from '../shared/contract.js';

const FADE_MS = 4000;
const EMBED_START_TIMEOUT_MS = 30_000;

interface PlaybackEvents {
  started(): void;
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
    this.audio.addEventListener('playing', () => this.events?.started());
    this.audio.addEventListener('ended', () => this.events?.ended());
    this.audio.addEventListener('error', () => this.events?.failed('không mở được file âm thanh'));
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
      const data = event.data as { source?: string; type?: string; detail?: number };
      if (!this.frame || event.source !== this.frame.contentWindow || event.origin !== this.origin) return;
      if (data?.source !== 'school-bell-player') return;
      if (data.type === 'playing') {
        this.clearStartTimer();
        this.events?.started();
      }
      if (data.type === 'ended') this.events?.ended();
      if (data.type === 'error') this.events?.failed(`YouTube không phát được (mã ${data.detail ?? '?'})`);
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
    this.startTimer = window.setTimeout(() => this.events?.failed('quá lâu không phát được'), EMBED_START_TIMEOUT_MS);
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
    this.startCurrent();
  }

  stop(): void {
    this.halt();
    this.program = null;
    this.publish();
  }

  private startCurrent(): void {
    const track = this.queue[0];
    if (!track || !this.program) {
      this.stop();
      return;
    }
    if (track.kind === 'song') this.armMusicLimit(this.program.musicMinutes);
    this.active = track.kind === 'song' ? this.embed : this.audio;
    this.active.start(track, this.program.volume, {
      started: () => {
        if (track.requestId) this.observer.songStarted(track.requestId);
      },
      ended: () => this.advance(),
      failed: (reason) => {
        this.observer.trackFailed(`Bỏ qua "${track.title}": ${reason}`);
        this.advance();
      },
    });
    this.publish();
  }

  private advance(): void {
    this.active?.stop();
    this.queue.shift();
    this.startCurrent();
  }

  private armMusicLimit(minutes: number): void {
    if (this.musicTimer !== null || minutes <= 0) return;
    this.musicTimer = window.setTimeout(() => this.fadeOut(), Math.max(0, minutes * 60_000 - FADE_MS));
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
