import type { PlayedSong } from './bell-server-gateway';

export interface PlayedSink {
  markPlayed(song: PlayedSong): Promise<void>;
}

export class PlayedReporter {
  private readonly unsent = new Map<string, PlayedSong>();
  private sending: Promise<void> | null = null;

  constructor(
    private readonly sink: PlayedSink,
    private readonly onRecorded: (requestId: string) => void,
  ) {}

  record(song: PlayedSong): void {
    this.unsent.set(song.requestId, song);
    this.onRecorded(song.requestId);
    void this.flush();
  }

  flush(): Promise<void> {
    if (this.sending) return this.sending;
    if (this.unsent.size === 0) return Promise.resolve();
    const batch = [...this.unsent.values()];
    this.sending = (async () => {
      for (const song of batch) {
        try {
          await this.sink.markPlayed(song);
          this.unsent.delete(song.requestId);
        } catch {
          return;
        }
      }
    })().finally(() => {
      this.sending = null;
    });
    return this.sending;
  }

  pending(): string[] {
    return [...this.unsent.keys()];
  }
}
