import assert from 'node:assert/strict';
import { test } from 'node:test';
import { BellScheduler, nextBell } from '../domain/bell-timing';
import type { BreakSchedule } from '../shared/contract';

const schedule = (patch: Partial<BreakSchedule>): BreakSchedule => ({
  id: 's',
  label: 'Ra chơi',
  time: '09:30',
  weekdays: [1, 2, 3, 4, 5],
  enabled: true,
  message: '',
  musicMinutes: 15,
  ...patch,
});

test('rings once per minute for each due schedule', () => {
  let now = new Date(2026, 11, 7, 9, 30, 0);
  const rung: string[] = [];
  const scheduler = new BellScheduler(
    () => [schedule({ id: 'a' }), schedule({ id: 'b', enabled: false }), schedule({ id: 'c', weekdays: [6] })],
    (s) => rung.push(s.id),
    () => now,
  );
  scheduler.tick();
  now = new Date(2026, 11, 7, 9, 30, 40);
  scheduler.tick();
  assert.deepEqual(rung, ['a']);
  now = new Date(2026, 11, 8, 9, 30, 1);
  scheduler.tick();
  assert.deepEqual(rung, ['a', 'a']);
});

test('next bell skips past times and disabled days', () => {
  const friday = new Date(2026, 11, 4, 10, 0, 0);
  const next = nextBell([schedule({ id: 'early', time: '09:30' }), schedule({ id: 'sat', time: '08:00', weekdays: [6], enabled: false })], friday);
  assert.equal(next?.id, 'early');
  assert.equal(new Date(next!.at).getDay(), 1);
});
