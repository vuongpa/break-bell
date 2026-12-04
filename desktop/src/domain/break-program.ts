import { pathToFileURL } from 'node:url';
import type { BreakProgram, BreakSchedule, Settings, SongRequest, Track } from '../shared/contract';

export interface SpeechSource {
  audioFor(text: string): Promise<string>;
}

export interface ComposedBreak {
  program: BreakProgram;
  warnings: string[];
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

  async compose(schedule: BreakSchedule, queue: readonly SongRequest[], settings: Settings): Promise<ComposedBreak> {
    const warnings: string[] = [];
    const tracks: Track[] = [this.bell(settings, warnings)];

    if (schedule.message) {
      try {
        tracks.push({ kind: 'message', title: 'Lời nhắn', url: pathToFileURL(await this.speech.audioFor(schedule.message)).href });
      } catch (error) {
        warnings.push(`Không đọc được lời nhắn: ${(error as Error).message}`);
      }
    }

    if (settings.serverUrl) {
      for (const song of queue) {
        tracks.push({
          kind: 'song',
          title: song.requester ? `${song.title} · ${song.requester}` : song.title,
          url: embedUrl(settings.serverUrl, song.videoId, settings.volume),
          requestId: song.id,
        });
      }
    }

    return {
      program: {
        label: schedule.label,
        tracks,
        musicMinutes: schedule.musicMinutes,
        volume: settings.volume,
        embedOrigin: settings.serverUrl ? new URL(settings.serverUrl).origin : '',
      },
      warnings,
    };
  }

  private bell(settings: Settings, warnings: string[]): Track {
    if (settings.bellFile && this.fileExists(settings.bellFile)) {
      return { kind: 'bell', title: 'Chuông', url: pathToFileURL(settings.bellFile).href };
    }
    if (settings.bellFile) warnings.push(`Không tìm thấy file chuông, dùng chuông mặc định: ${settings.bellFile}`);
    return { kind: 'bell', title: 'Chuông', url: pathToFileURL(this.defaultBell).href };
  }
}
