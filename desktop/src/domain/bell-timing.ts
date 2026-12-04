import type { BreakSchedule, StatusView } from '../shared/contract';

type NextBell = NonNullable<StatusView['next']>;

function minuteOfDay(time: string): number {
  const [hours, minutes] = time.split(':').map(Number);
  return hours * 60 + minutes;
}

function pad(value: number): string {
  return String(value).padStart(2, '0');
}

export function clockTime(now: Date): string {
  return `${pad(now.getHours())}:${pad(now.getMinutes())}`;
}

export function minuteKey(now: Date): string {
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())} ${clockTime(now)}`;
}

export function isDue(schedule: BreakSchedule, now: Date): boolean {
  return (
    schedule.enabled &&
    schedule.weekdays.includes(now.getDay() as BreakSchedule['weekdays'][number]) &&
    schedule.time === clockTime(now)
  );
}

export function nextBell(schedules: readonly BreakSchedule[], now: Date): NextBell | null {
  const current = now.getHours() * 60 + now.getMinutes();
  for (let dayOffset = 0; dayOffset <= 7; dayOffset++) {
    const day = (now.getDay() + dayOffset) % 7;
    const candidates = schedules
      .filter((s) => s.enabled && s.weekdays.includes(day as BreakSchedule['weekdays'][number]))
      .filter((s) => dayOffset > 0 || minuteOfDay(s.time) > current)
      .sort((a, b) => minuteOfDay(a.time) - minuteOfDay(b.time));
    if (candidates.length > 0) {
      const target = new Date(now);
      target.setDate(now.getDate() + dayOffset);
      const [hours, minutes] = candidates[0].time.split(':').map(Number);
      target.setHours(hours, minutes, 0, 0);
      return { id: candidates[0].id, label: candidates[0].label, at: target.toISOString() };
    }
  }
  return null;
}

export class BellScheduler {
  private firedMinute = '';
  private readonly fired = new Set<string>();
  private timer: NodeJS.Timeout | null = null;

  constructor(
    private readonly schedules: () => readonly BreakSchedule[],
    private readonly onDue: (schedule: BreakSchedule) => void,
    private readonly now: () => Date = () => new Date(),
  ) {}

  tick(): void {
    const now = this.now();
    const key = minuteKey(now);
    if (key !== this.firedMinute) {
      this.firedMinute = key;
      this.fired.clear();
    }
    for (const schedule of this.schedules()) {
      if (isDue(schedule, now) && !this.fired.has(schedule.id)) {
        this.fired.add(schedule.id);
        this.onDue(schedule);
      }
    }
  }

  start(intervalMs = 1000): void {
    this.stop();
    this.tick();
    this.timer = setInterval(() => this.tick(), intervalMs);
  }

  stop(): void {
    if (this.timer) clearInterval(this.timer);
    this.timer = null;
  }
}
