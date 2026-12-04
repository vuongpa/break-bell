import assert from 'node:assert/strict';
import { test } from 'node:test';
import { BreakProgramComposer, type BreakRequest } from '../domain/break-program';

const request: BreakRequest = {
  label: 'Morning break',
  message: 'Time for a break',
  stopAfterMs: 600_000,
  queue: [{ id: 'r1', videoId: 'dQw4w9WgXcQ', title: 'Song', requester: 'An', dedication: '' }],
  volume: 0.8,
  serverUrl: 'https://bell.example.com',
  bellFile: null,
};

test('plays bell, announcement, then queued songs through the server player', async () => {
  const composer = new BreakProgramComposer('/app/bell.wav', { audioFor: async () => '/cache/msg.wav' }, () => true);
  const { program, warnings } = await composer.compose(request);
  assert.deepEqual(warnings, []);
  assert.deepEqual(program.tracks.map((t) => t.kind), ['bell', 'message', 'song']);
  assert.equal(program.tracks[2].url, 'https://bell.example.com/play/dQw4w9WgXcQ?volume=0.80');
  assert.equal(program.tracks[2].requestId, 'r1');
  assert.equal(program.stopAfterMs, 600_000);
});

test('still rings when the voice service and custom bell fail', async () => {
  const composer = new BreakProgramComposer(
    '/app/bell.wav',
    { audioFor: async () => Promise.reject(new Error('TTS down')) },
    () => false,
  );
  const { program, warnings } = await composer.compose({ ...request, bellFile: '/missing.mp3' });
  assert.deepEqual(program.tracks.map((t) => t.kind), ['bell', 'song']);
  assert.equal(program.tracks[0].url, 'file:///app/bell.wav');
  assert.equal(warnings.length, 2);
});
