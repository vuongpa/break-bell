import type { BreakProgram, PlayerState, Track } from '../shared/contract.js';

const FADE_MS = 4000;
const EMBED_START_TIMEOUT_MS = 30_000;
const YOUTUBE_ERRORS: Record<number, string> = {
  2: 'the link is broken',
  5: 'YouTube couldn\'t play it',
  100: 'the video was removed or made private',
  101: 'the owner doesn\'t allow it outside YouTube',
  150: 'the owner doesn\'t allow it outside YouTube',
};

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
      const data = event.data as { source?: string; type?: string; detail?: number };
      if (!this.frame || event.source !== this.frame.contentWindow || event.origin !== this.origin) return;
      if (data?.source !== 'break-bell-player') return;
      if (data.type === 'playing') {
        this.clearStartTimer();
        this.events?.started();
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
  private stopTimer: number | null = null;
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
    this.armStop(program.stopAfterMs);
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
    this.active = track.source === 'embed' ? this.embed : this.audio;
    this.active.start(track, this.program.volume, {
      started: () => {
        if (track.kind === 'song' && track.requestId) this.observer.songStarted(track.requestId);
      },
      ended: () => this.advance(),
      failed: (reason) => {
        this.observer.trackFailed(`Skipped “${track.title}”: ${reason}`);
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

  private armStop(afterMs: number | null): void {
    if (afterMs === null) return;
    this.stopTimer = window.setTimeout(() => this.fadeOut(), Math.max(0, afterMs - FADE_MS));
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
    if (this.stopTimer !== null) window.clearTimeout(this.stopTimer);
    if (this.fadeTimer !== null) window.clearInterval(this.fadeTimer);
    this.stopTimer = null;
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
