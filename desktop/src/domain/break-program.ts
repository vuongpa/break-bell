import { pathToFileURL } from 'node:url';
import type { BreakProgram, SongRequest, Track } from '../shared/contract';

export interface SpeechSource {
  audioFor(text: string): Promise<string>;
}

export function dedicationLine(song: SongRequest): string {
  const note = song.dedication.trim();
  return note ? `Lời nhắn của ${song.requester.trim() || 'một người bạn'}: ${note}` : '';
}

export interface ComposedBreak {
  program: BreakProgram;
  warnings: string[];
}

export interface BreakRequest {
  label: string;
  message: string;
  stopAfterMs: number | null;
  queue: readonly SongRequest[];
  volume: number;
  serverUrl: string;
  bellFile: string | null;
  serverBell: string | null;
}

export function embedUrl(serverUrl: string, videoId: string, volume: number): string {
  return `${serverUrl}/play/${videoId}?volume=${volume.toFixed(2)}`;
}

export class BreakProgramComposer {
  constructor(
    private readonly defaultBell: string,
    private readonly speech: SpeechSource,
    private readonly fileExists: (path: string) => boolean,
  ) {}

  async compose(request: BreakRequest): Promise<ComposedBreak> {
    const warnings: string[] = [];
    const tracks: Track[] = [this.bell(request.bellFile, request.serverBell, warnings)];

    if (request.message) {
      try {
        tracks.push({ kind: 'message', title: 'Announcement', url: pathToFileURL(await this.speech.audioFor(request.message)).href });
      } catch (error) {
        warnings.push(`Skipped the announcement: ${(error as Error).message}`);
      }
    }

    if (request.serverUrl) {
      for (const song of request.queue) {
        const line = dedicationLine(song);
        if (line) {
          try {
            tracks.push({ kind: 'note', title: `Note from ${song.requester}`, url: pathToFileURL(await this.speech.audioFor(line)).href });
          } catch (error) {
            warnings.push(`Skipped the note from ${song.requester}: ${(error as Error).message}`);
          }
        }
        tracks.push({
          kind: 'song',
          title: song.title,
          url: embedUrl(request.serverUrl, song.videoId, request.volume),
          requestId: song.id,
        });
      }
    }

    return {
      program: { label: request.label, tracks, stopAfterMs: request.stopAfterMs, volume: request.volume },
      warnings,
    };
  }

  private bell(bellFile: string | null, serverBell: string | null, warnings: string[]): Track {
    if (bellFile && this.fileExists(bellFile)) return { kind: 'bell', title: 'Bell', url: pathToFileURL(bellFile).href };
    if (bellFile) warnings.push(`Couldn't find the bell file, using the default bell: ${bellFile}`);
    const fallback = serverBell && this.fileExists(serverBell) ? serverBell : this.defaultBell;
    return { kind: 'bell', title: 'Bell', url: pathToFileURL(fallback).href };
  }
}
