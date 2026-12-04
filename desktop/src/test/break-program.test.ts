import assert from 'node:assert/strict';
import { test } from 'node:test';
import { BreakProgramComposer } from '../domain/break-program';
import { parseProgram } from '../domain/parsing';
import type { BreakSchedule, Settings } from '../shared/contract';

const settings: Settings = { serverUrl: 'https://bell.example.com', deviceToken: 't', bellFile: null, volume: 0.5, launchAtLogin: false };
const schedule: BreakSchedule = { id: 's', label: 'Ra chơi', time: '09:30', weekdays: [1], enabled: true, message: 'Ra chơi rồi', musicMinutes: 10 };
const queue = parseProgram({
  queue: [
    { id: 'r1', videoId: 'aaaaaaaaaaa', title: 'Bài 1', requester: 'Lan' },
    { id: 'r2', videoId: 'bad', title: 'Hỏng' },
  ],
}).queue;

test('orders bell, spoken message, then queued songs through the web player', async () => {
  const composer = new BreakProgramComposer('/app/bell.wav', { audioFor: async () => '/cache/msg.mp3' }, () => true);
  const { program, warnings } = await composer.compose(schedule, queue, settings);
  assert.deepEqual(warnings, []);
  assert.deepEqual(
    program.tracks.map((t) => [t.kind, t.url, t.requestId]),
    [
      ['bell', 'file:///app/bell.wav', undefined],
      ['message', 'file:///cache/msg.mp3', undefined],
      ['song', 'https://bell.example.com/play/aaaaaaaaaaa?volume=0.50', 'r1'],
    ],
  );
  assert.equal(program.embedOrigin, 'https://bell.example.com');
});

test('still rings when speech or the custom bell is unavailable', async () => {
  const composer = new BreakProgramComposer(
    '/app/bell.wav',
    { audioFor: async () => Promise.reject(new Error('offline')) },
    () => false,
  );
  const { program, warnings } = await composer.compose(schedule, [], { ...settings, bellFile: '/missing.mp3' });
  assert.deepEqual(program.tracks.map((t) => t.kind), ['bell']);
  assert.equal(program.tracks[0].url, 'file:///app/bell.wav');
  assert.equal(warnings.length, 2);
});
