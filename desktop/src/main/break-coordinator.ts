import type { BreakProgramComposer } from '../domain/break-program';
import type { BreakProgram, BreakSchedule, Settings, SongRequest } from '../shared/contract';

export interface PlayerOutput {
  play(program: BreakProgram): void;
  stop(): void;
  warn(message: string): void;
}

export interface Announcer {
  announce(title: string, body: string): void;
}

export interface PlayedLedger {
  record(requestId: string): void;
}

export interface RingOptions {
  rehearsal: boolean;
}

export class BreakCoordinator {
  private countsAsPlayed = false;

  constructor(
    private readonly composer: BreakProgramComposer,
    private readonly settings: () => Settings,
    private readonly queue: () => readonly SongRequest[],
    private readonly player: PlayerOutput,
    private readonly announcer: Announcer,
    private readonly ledger: PlayedLedger,
  ) {}

  async ring(schedule: BreakSchedule, { rehearsal }: RingOptions): Promise<void> {
    const { program, warnings } = await this.composer.compose(schedule, this.queue(), this.settings());
    this.countsAsPlayed = !rehearsal;
    this.player.play(program);
    this.announcer.announce(rehearsal ? `Rung thử: ${schedule.label}` : schedule.label, `Chuông ${schedule.time}`);
    for (const warning of warnings) {
      this.player.warn(warning);
      this.announcer.announce('Chuông Ra Chơi', warning);
    }
  }

  songStarted(requestId: string): void {
    if (this.countsAsPlayed) this.ledger.record(requestId);
  }

  stop(): void {
    this.player.stop();
  }
}
