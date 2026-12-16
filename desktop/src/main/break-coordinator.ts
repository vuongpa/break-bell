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

type Context = Omit<BreakRequest, 'label' | 'message' | 'stopAfterMs' | 'songsMustFinish' | 'bell'>;

export interface BellFiles {
  ready(bellId: string | null): string | null;
}

interface Cue {
  label: string;
  message: string;
  bellId: string | null;
  stopAfterMs: number | null;
  songsMustFinish: boolean;
  music: boolean;
}

export class BreakCoordinator {
  private session: BreakOccurrence | null = null;

  constructor(
    private readonly composer: BreakProgramComposer,
    private readonly context: () => Context,
    private readonly bells: BellFiles,
    private readonly now: () => Date,
    private readonly player: PlayerOutput,
    private readonly announcer: Announcer,
    private readonly reporter: PlayedReporter,
  ) {}

  async ring(due: BreakOccurrence): Promise<void> {
    const { label, message, bellId, music } = due.schedule;
    if (!music) {
      this.session = null;
      await this.play({ label, message, bellId, stopAfterMs: null, songsMustFinish: true, music: false });
      this.announcer.announce(label, message || 'Bell');
      return;
    }
    this.session = due;
    await this.play({ label, message, bellId, stopAfterMs: due.endsAt.getTime() - this.now().getTime(), songsMustFinish: true, music: true });
    this.announcer.announce(due.schedule.label, `Break until ${due.endsAt.toTimeString().slice(0, 5)}`);
  }

  async rehearse(label: string, message: string, bellId: string | null): Promise<void> {
    this.session = null;
    await this.play({ label: `Test: ${label}`, message, bellId, stopAfterMs: 60_000, songsMustFinish: false, music: true });
  }

  songStarted(requestId: string): void {
    if (!this.session) return;
    this.reporter.record({ requestId, scheduleId: this.session.schedule.id, startsOn: this.session.startsOn });
  }

  stop(): void {
    this.player.stop();
  }

  private async play(cue: Cue): Promise<void> {
    const context = this.context();
    const { program, warnings } = await this.composer.compose({
      ...context,
      queue: cue.music ? context.queue : [],
      label: cue.label,
      message: cue.message,
      stopAfterMs: cue.stopAfterMs,
      songsMustFinish: cue.songsMustFinish,
      bell: this.bells.ready(cue.bellId),
    });
    this.player.play(program);
    for (const warning of warnings) {
      this.player.warn(warning);
      this.announcer.announce('Break Bell', warning);
    }
  }
}
