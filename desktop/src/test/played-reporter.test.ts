import assert from 'node:assert/strict';
import { test } from 'node:test';
import type { PlayedSong } from '../main/bell-server-gateway';
import { PlayedReporter } from '../main/played-reporter';

const song = (requestId: string): PlayedSong => ({ requestId, scheduleId: 'morning', startsOn: '2026-12-04' });

test('keeps played songs pending until the server confirms them', async () => {
  const sent: PlayedSong[] = [];
  const forgotten: string[] = [];
  let online = false;
  const reporter = new PlayedReporter(
    {
      markPlayed: async (played) => {
        if (!online) throw new Error('offline');
        sent.push(played);
      },
    },
    (id) => forgotten.push(id),
  );

  reporter.record(song('a'));
  await reporter.flush();
  assert.deepEqual(reporter.pending(), ['a']);
  assert.deepEqual(forgotten, ['a']);

  online = true;
  reporter.record(song('b'));
  await reporter.flush();
  await reporter.flush();
  assert.deepEqual(reporter.pending(), []);
  assert.deepEqual(sent.map((s) => s.requestId).sort(), ['a', 'b']);
  assert.equal(sent[0].scheduleId, 'morning');
});
