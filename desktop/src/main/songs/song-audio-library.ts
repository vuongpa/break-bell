import { existsSync, readdirSync } from 'node:fs';
import { mkdir, rename, rm } from 'node:fs/promises';
import { join } from 'node:path';
import type { SongAudioSource } from '../../domain/break-program';

export interface SongAudioDownloader {
  download(videoId: string, directory: string, name: string): Promise<string>;
}

const AUDIO_SUFFIX = '.audio';
const RETRY_AFTER_MS = 30 * 60 * 1000;

export class SongAudioLibrary implements SongAudioSource {
  private readonly failedAt = new Map<string, number>();
  private queue: Promise<void> = Promise.resolve();
  private readonly scheduled = new Set<string>();

  constructor(
    private readonly directory: string,
    private readonly downloader: SongAudioDownloader,
    private readonly onFailure: (videoId: string, error: Error) => void,
  ) {}

  ready(videoId: string): string | null {
    const path = this.pathFor(videoId);
    return existsSync(path) ? path : null;
  }

  prepare(videoIds: readonly string[], playing = false): void {
    const wanted = new Set(videoIds);
    if (!playing) this.prune(wanted);
    for (const videoId of wanted) {
      if (this.ready(videoId) || this.scheduled.has(videoId) || this.recentlyFailed(videoId)) continue;
      this.scheduled.add(videoId);
      this.queue = this.queue
        .then(() => this.fetch(videoId))
        .catch((error: Error) => {
          this.failedAt.set(videoId, Date.now());
          this.onFailure(videoId, error);
        })
        .finally(() => this.scheduled.delete(videoId));
    }
  }

  idle(): Promise<void> {
    return this.queue;
  }

  private recentlyFailed(videoId: string): boolean {
    const at = this.failedAt.get(videoId);
    return at !== undefined && Date.now() - at < RETRY_AFTER_MS;
  }

  private async fetch(videoId: string): Promise<void> {
    await mkdir(this.directory, { recursive: true });
    const downloaded = await this.downloader.download(videoId, this.directory, `${videoId}.${process.pid}.part`);
    await rename(downloaded, this.pathFor(videoId));
  }

  private prune(wanted: ReadonlySet<string>): void {
    if (!existsSync(this.directory)) return;
    for (const file of readdirSync(this.directory)) {
      const videoId = file.split('.')[0];
      if (wanted.has(videoId) || this.scheduled.has(videoId)) continue;
      rm(join(this.directory, file), { force: true }).catch(() => undefined);
    }
  }

  private pathFor(videoId: string): string {
    return join(this.directory, `${videoId}${AUDIO_SUFFIX}`);
  }
}
