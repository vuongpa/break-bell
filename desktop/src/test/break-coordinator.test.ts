import assert from 'node:assert/strict';
import { test } from 'node:test';
import type { BreakOccurrence } from '../domain/bell-timing';
import { BreakProgramComposer } from '../domain/break-program';
import { BreakCoordinator } from '../main/break-coordinator';
import { PlayedReporter } from '../main/played-reporter';
import type { BreakProgram, BreakSchedule } from '../shared/contract';

function setup() {
  const played: BreakProgram[] = [];
  const recorded: string[] = [];
  const coordinator = new BreakCoordinator(
    new BreakProgramComposer('/app/bell.wav', { audioFor: async () => '/cache/speech.mp3' }, { ready: () => null }, () => true),
    () => ({
      queue: [{ id: 'r1', videoId: 'dQw4w9WgXcQ', title: 'Song', requester: 'An', dedication: 'Hi' }],
      volume: 0.8,
      serverUrl: 'https://bell.example.com',
    }),
    { ready: (bellId) => (bellId ? `/data/bells/${bellId}` : null) },
    () => new Date(2026, 11, 7, 8, 30),
    { play: (program) => played.push(program), stop: () => undefined, warn: () => undefined },
    { announce: () => undefined },
    new PlayedReporter({ markPlayed: async () => undefined }, (id) => recorded.push(id)),
  );
  return { coordinator, played, recorded };
}

function due(music: boolean): BreakOccurrence {
  const schedule: BreakSchedule = { id: 's', label: 'Start of work', time: '08:30', weekdays: [1], enabled: true, message: 'Chào buổi sáng', durationMinutes: music ? 10 : 0, music, bellId: music ? null : 'abcdefabcdef.mp3' };
  const startsAt = new Date(2026, 11, 7, 8, 30);
  return { schedule, startsAt, endsAt: new Date(startsAt.getTime() + schedule.durationMinutes * 60_000), startsOn: '2026-12-07' };
}

test('a bell-only time rings and speaks but leaves the songs queued', async () => {
  const { coordinator, played, recorded } = setup();
  await coordinator.ring(due(false));
  assert.deepEqual(played[0].tracks.map((t) => t.kind), ['bell', 'message']);
  assert.equal(played[0].tracks[0].url, 'file:///data/bells/abcdefabcdef.mp3');
  assert.equal(played[0].stopAfterMs, null);
  coordinator.songStarted('r1');
  assert.deepEqual(recorded, []);
});

test('a music break plays the queue', async () => {
  const { coordinator, played } = setup();
  await coordinator.ring(due(true));
  assert.deepEqual(played[0].tracks.map((t) => t.kind), ['bell', 'message', 'note', 'song']);
  assert.equal(played[0].tracks[0].url, 'file:///app/bell.wav');
  assert.equal(played[0].songsMustFinish, true);
});

test('a test run may cut a song short', async () => {
  const { coordinator, played } = setup();
  await coordinator.rehearse('Morning break', 'Hi', null);
  assert.equal(played[0].stopAfterMs, 60_000);
  assert.equal(played[0].songsMustFinish, false);
});
