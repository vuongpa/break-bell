import assert from 'node:assert/strict';
import { test } from 'node:test';
import { BellScheduler, breakInProgress, nextBreak, type Timetable } from '../domain/bell-timing';
import type { BreakSchedule } from '../shared/contract';

function schedule(id: string, time: string, extra: Partial<BreakSchedule> = {}): BreakSchedule {
  return { id, label: id, time, weekdays: [1, 2, 3, 4, 5], enabled: true, message: '', durationMinutes: 10, music: true, bellId: null, ...extra };
}

const office: Timetable = { schedules: [schedule('morning', '10:00'), schedule('afternoon', '15:00')], holidays: [] };

test('finds the next break later the same day', () => {
  const next = nextBreak(office, new Date(2026, 11, 4, 11, 0));
  assert.equal(next?.schedule.id, 'afternoon');
  assert.equal(next?.startsOn, '2026-12-04');
});

test('skips the weekend and holidays', () => {
  const friday = new Date(2026, 11, 4, 16, 0);
  assert.equal(nextBreak(office, friday)?.startsOn, '2026-12-07');
  assert.equal(nextBreak({ ...office, holidays: ['2026-12-07'] }, friday)?.startsOn, '2026-12-08');
});

test('ignores disabled breaks', () => {
  const timetable = { schedules: [schedule('morning', '10:00', { enabled: false }), schedule('afternoon', '15:00')], holidays: [] };
  assert.equal(nextBreak(timetable, new Date(2026, 11, 4, 9, 0))?.schedule.id, 'afternoon');
});

test('reports a break in progress until it ends', () => {
  assert.equal(breakInProgress(office, new Date(2026, 11, 4, 10, 9))?.schedule.id, 'morning');
  assert.equal(breakInProgress(office, new Date(2026, 11, 4, 10, 10)), null);
});

test('rings once per break even when ticking many times in the minute', () => {
  let now = new Date(2026, 11, 4, 9, 59, 59);
  const rung: string[] = [];
  const scheduler = new BellScheduler(() => office, (due) => rung.push(due.schedule.id), () => now);
  scheduler.tick();
  now = new Date(2026, 11, 4, 10, 0, 0);
  scheduler.tick();
  now = new Date(2026, 11, 4, 10, 0, 30);
  scheduler.tick();
  assert.deepEqual(rung, ['morning']);
});

test('does not ring on a holiday', () => {
  const rung: string[] = [];
  const scheduler = new BellScheduler(
    () => ({ ...office, holidays: ['2026-12-04'] }),
    (due) => rung.push(due.schedule.id),
    () => new Date(2026, 11, 4, 10, 0, 0),
  );
  scheduler.tick();
  assert.deepEqual(rung, []);
});
