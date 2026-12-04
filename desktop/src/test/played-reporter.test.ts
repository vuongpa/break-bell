import assert from 'node:assert/strict';
import { test } from 'node:test';
import { PlayedReporter } from '../main/played-reporter';

test('keeps played songs pending until the web confirms them', async () => {
  const sent: string[][] = [];
  let online = false;
  const forgotten: string[] = [];
  const reporter = new PlayedReporter(
    {
      markPlayed: async (ids) => {
        if (!online) throw new Error('offline');
        sent.push(ids);
      },
    },
    (ids) => forgotten.push(...ids),
  );
  reporter.record('r1');
  await reporter.flush();
  assert.deepEqual(reporter.pending(), ['r1']);
  assert.deepEqual(forgotten, ['r1']);

  online = true;
  reporter.record('r2');
  await reporter.flush();
  await reporter.flush();
  assert.deepEqual(reporter.pending(), []);
  assert.deepEqual(sent.flat().sort(), ['r1', 'r2']);
});
