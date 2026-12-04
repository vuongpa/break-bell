import type { PlayedLedger } from './break-coordinator';

export interface PlayedSink {
  markPlayed(ids: string[]): Promise<void>;
}

export class PlayedReporter implements PlayedLedger {
  private readonly unsent = new Set<string>();
  private sending: Promise<void> | null = null;

  constructor(
    private readonly sink: PlayedSink,
    private readonly onRecorded: (ids: string[]) => void,
  ) {}

  record(requestId: string): void {
    this.unsent.add(requestId);
    this.onRecorded([requestId]);
    void this.flush();
  }

  flush(): Promise<void> {
    if (this.sending || this.unsent.size === 0) return this.sending ?? Promise.resolve();
    const ids = [...this.unsent];
    this.sending = this.sink
      .markPlayed(ids)
      .then(() => ids.forEach((id) => this.unsent.delete(id)))
      .catch(() => undefined)
      .finally(() => {
        this.sending = null;
      });
    return this.sending;
  }

  pending(): string[] {
    return [...this.unsent];
  }
}
