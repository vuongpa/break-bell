import assert from 'node:assert/strict';
import { test } from 'node:test';
import { BreakProgramComposer, type BreakRequest } from '../domain/break-program';
import { parseProgram } from '../domain/parsing';

const request: BreakRequest = {
  label: 'Morning break',
  message: 'Time for a break',
  stopAfterMs: 600_000,
  queue: [
    { id: 'r1', videoId: 'dQw4w9WgXcQ', title: 'Song', requester: 'An', dedication: '' },
    { id: 'r2', videoId: 'jNQXAC9IVRw', title: 'Zoo', requester: 'Nam béo', dedication: 'For the dev team, ship it!' },
  ],
  volume: 0.8,
  serverUrl: 'https://bell.example.com',
  bellFile: null,
  serverBell: null,
};

test('plays bell, announcement, then queued songs through the server player', async () => {
  const spoken: string[] = [];
  const composer = new BreakProgramComposer('/app/bell.wav', { audioFor: async (text) => (spoken.push(text), '/cache/msg.wav') }, () => true);
  const { program, warnings } = await composer.compose(request);
  assert.deepEqual(warnings, []);
  assert.deepEqual(program.tracks.map((t) => t.kind), ['bell', 'message', 'song', 'note', 'song']);
  assert.equal(spoken[1], 'Lời nhắn của Nam béo: For the dev team, ship it!');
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
  assert.deepEqual(program.tracks.map((t) => t.kind), ['bell', 'song', 'song']);
  assert.equal(program.tracks[0].url, 'file:///app/bell.wav');
  assert.equal(warnings.length, 3);
});

test('rings the admin bell unless this computer picked its own', async () => {
  const composer = new BreakProgramComposer('/app/bell.wav', { audioFor: async () => '/cache/msg.mp3' }, () => true);
  const fromAdmin = await composer.compose({ ...request, serverBell: '/data/bells/abc.mp3' });
  assert.equal(fromAdmin.program.tracks[0].url, 'file:///data/bells/abc.mp3');
  const local = await composer.compose({ ...request, serverBell: '/data/bells/abc.mp3', bellFile: '/music/gong.mp3' });
  assert.equal(local.program.tracks[0].url, 'file:///music/gong.mp3');
});

test('falls back to the built-in bell until the admin bell is downloaded', async () => {
  const composer = new BreakProgramComposer('/app/bell.wav', { audioFor: async () => '/cache/msg.mp3' }, (path) => path !== '/data/bells/abc.mp3');
  const { program } = await composer.compose({ ...request, serverBell: '/data/bells/abc.mp3' });
  assert.equal(program.tracks[0].url, 'file:///app/bell.wav');
});

test('reads the admin bell from the server and from the saved copy', () => {
  const fromServer = parseProgram({ settings: { bell_id: '0123456789ab.mp3', bell_name: 'Chime' } });
  assert.deepEqual(fromServer.bell, { id: '0123456789ab.mp3', name: 'Chime' });
  assert.deepEqual(parseProgram(JSON.parse(JSON.stringify(fromServer))).bell, fromServer.bell);
  assert.equal(parseProgram({ settings: { bell_id: '../../etc/passwd' } }).bell, null);
});
