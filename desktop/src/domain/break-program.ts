import { pathToFileURL } from 'node:url';
import type { BreakProgram, SongRequest, Track } from '../shared/contract';

export interface SpeechSource {
  audioFor(text: string): Promise<string>;
}

export function dedicationLine(song: SongRequest): string {
  const note = song.dedication.trim();
  return note ? `Lời nhắn của ${song.requester.trim() || 'một người bạn'}: ${note}` : '';
}

export interface SongAudioSource {
  ready(videoId: string): string | null;
}

export interface ComposedBreak {
  program: BreakProgram;
  warnings: string[];
}

export interface BreakRequest {
  label: string;
  message: string;
  stopAfterMs: number | null;
  songsMustFinish: boolean;
  queue: readonly SongRequest[];
  volume: number;
  serverUrl: string;
  bell: string | null;
}

export function embedUrl(serverUrl: string, videoId: string, volume: number): string {
  return `${serverUrl}/play/${videoId}?volume=${volume.toFixed(2)}`;
}

export class BreakProgramComposer {
  constructor(
    private readonly defaultBell: string,
    private readonly speech: SpeechSource,
    private readonly songs: SongAudioSource,
    private readonly fileExists: (path: string) => boolean,
  ) {}

  async compose(request: BreakRequest): Promise<ComposedBreak> {
    const warnings: string[] = [];
    const tracks: Track[] = [this.bell(request.bell)];

    if (request.message) {
      try {
        tracks.push({ kind: 'message', source: 'file', title: 'Announcement', url: pathToFileURL(await this.speech.audioFor(request.message)).href });
      } catch (error) {
        warnings.push(`Skipped the announcement: ${(error as Error).message}`);
      }
    }

    if (request.serverUrl) {
      for (const song of request.queue) {
        const line = dedicationLine(song);
        if (line) {
          try {
            tracks.push({ kind: 'note', source: 'file', title: `Note from ${song.requester}`, url: pathToFileURL(await this.speech.audioFor(line)).href, requestId: song.id });
          } catch (error) {
            warnings.push(`Skipped the note from ${song.requester}: ${(error as Error).message}`);
          }
        }
        tracks.push({ ...this.song(song, request), title: song.title, requestId: song.id });
      }
    }

    return {
      program: { label: request.label, tracks, stopAfterMs: request.stopAfterMs, songsMustFinish: request.songsMustFinish, volume: request.volume },
      warnings,
    };
  }

  private song(song: SongRequest, request: BreakRequest): Pick<Track, 'kind' | 'source' | 'url'> {
    const file = this.songs.ready(song.videoId);
    if (file) return { kind: 'song', source: 'file', url: pathToFileURL(file).href };
    return { kind: 'song', source: 'embed', url: embedUrl(request.serverUrl, song.videoId, request.volume) };
  }

  private bell(path: string | null): Track {
    const file = path && this.fileExists(path) ? path : this.defaultBell;
    return { kind: 'bell', source: 'file', title: 'Bell', url: pathToFileURL(file).href };
  }
}
