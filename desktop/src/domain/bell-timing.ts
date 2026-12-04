import type { BreakSchedule, Weekday } from '../shared/contract';

export interface Timetable {
  schedules: readonly BreakSchedule[];
  holidays: readonly string[];
}

export interface BreakOccurrence {
  schedule: BreakSchedule;
  startsAt: Date;
  endsAt: Date;
  startsOn: string;
}

function pad(value: number): string {
  return String(value).padStart(2, '0');
}

export function localDate(moment: Date): string {
  return `${moment.getFullYear()}-${pad(moment.getMonth() + 1)}-${pad(moment.getDate())}`;
}

export function clockTime(moment: Date): string {
  return `${pad(moment.getHours())}:${pad(moment.getMinutes())}`;
}

function occurrence(schedule: BreakSchedule, day: Date): BreakOccurrence {
  const [hours, minutes] = schedule.time.split(':').map(Number);
  const startsAt = new Date(day.getFullYear(), day.getMonth(), day.getDate(), hours, minutes, 0, 0);
  return {
    schedule,
    startsAt,
    endsAt: new Date(startsAt.getTime() + schedule.durationMinutes * 60_000),
    startsOn: localDate(startsAt),
  };
}

function ringsOn(schedule: BreakSchedule, day: Date, holidays: readonly string[]): boolean {
  return schedule.enabled && schedule.weekdays.includes(day.getDay() as Weekday) && !holidays.includes(localDate(day));
}

export function breaksOn(timetable: Timetable, day: Date): BreakOccurrence[] {
  return timetable.schedules
    .filter((s) => ringsOn(s, day, timetable.holidays))
    .map((s) => occurrence(s, day))
    .sort((a, b) => a.startsAt.getTime() - b.startsAt.getTime());
}

export function nextBreak(timetable: Timetable, now: Date): BreakOccurrence | null {
  for (let offset = 0; offset <= 14; offset++) {
    const day = new Date(now.getFullYear(), now.getMonth(), now.getDate() + offset);
    const found = breaksOn(timetable, day).find((b) => b.startsAt > now);
    if (found) return found;
  }
  return null;
}

export function breakInProgress(timetable: Timetable, now: Date): BreakOccurrence | null {
  return breaksOn(timetable, now).find((b) => b.startsAt <= now && now < b.endsAt) ?? null;
}

export class BellScheduler {
  private firedMinute = '';
  private readonly fired = new Set<string>();
  private timer: NodeJS.Timeout | null = null;

  constructor(
    private readonly timetable: () => Timetable,
    private readonly onDue: (due: BreakOccurrence) => void,
    private readonly now: () => Date = () => new Date(),
  ) {}

  tick(): void {
    const now = this.now();
    const key = `${localDate(now)} ${clockTime(now)}`;
    if (key !== this.firedMinute) {
      this.firedMinute = key;
      this.fired.clear();
    }
    for (const due of breaksOn(this.timetable(), now)) {
      if (clockTime(due.startsAt) === clockTime(now) && !this.fired.has(due.schedule.id)) {
        this.fired.add(due.schedule.id);
        this.onDue(due);
      }
    }
  }

  start(intervalMs = 500): void {
    this.stop();
    this.tick();
    this.timer = setInterval(() => this.tick(), intervalMs);
  }

  stop(): void {
    if (this.timer) clearInterval(this.timer);
    this.timer = null;
  }
}
