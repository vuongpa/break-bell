import type { BreakOccurrence } from '../domain/bell-timing';
import type { BreakProgramComposer, BreakRequest } from '../domain/break-program';
import type { BreakProgram } from '../shared/contract';
import type { PlayedReporter } from './played-reporter';

export interface PlayerOutput {
  play(program: BreakProgram): void;
  stop(): void;
  warn(message: string): void;
}

export interface Announcer {
  announce(title: string, body: string): void;
}

type Context = Omit<BreakRequest, 'label' | 'message' | 'stopAfterMs'>;

export class BreakCoordinator {
  private session: BreakOccurrence | null = null;

  constructor(
    private readonly composer: BreakProgramComposer,
    private readonly context: () => Context,
    private readonly now: () => Date,
    private readonly player: PlayerOutput,
    private readonly announcer: Announcer,
    private readonly reporter: PlayedReporter,
  ) {}

  async ring(due: BreakOccurrence): Promise<void> {
    if (!due.schedule.music) {
      this.session = null;
      await this.play(due.schedule.label, due.schedule.message, null, false);
      this.announcer.announce(due.schedule.label, due.schedule.message || 'Bell');
      return;
    }
    this.session = due;
    await this.play(due.schedule.label, due.schedule.message, due.endsAt.getTime() - this.now().getTime());
    this.announcer.announce(due.schedule.label, `Break until ${due.endsAt.toTimeString().slice(0, 5)}`);
  }

  async rehearse(label: string, message: string): Promise<void> {
    this.session = null;
    await this.play(`Test: ${label}`, message, 60_000);
  }

  songStarted(requestId: string): void {
    if (!this.session) return;
    this.reporter.record({ requestId, scheduleId: this.session.schedule.id, startsOn: this.session.startsOn });
  }

  stop(): void {
    this.player.stop();
  }

  private async play(label: string, message: string, stopAfterMs: number | null, music = true): Promise<void> {
    const context = this.context();
    const { program, warnings } = await this.composer.compose({ ...context, queue: music ? context.queue : [], label, message, stopAfterMs });
    this.player.play(program);
    for (const warning of warnings) {
      this.player.warn(warning);
      this.announcer.announce('Break Bell', warning);
    }
  }
}
