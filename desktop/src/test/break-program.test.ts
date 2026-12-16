import assert from 'node:assert/strict';
import { test } from 'node:test';
import { BreakProgramComposer, type BreakRequest } from '../domain/break-program';
import { parseProgram } from '../domain/parsing';

const request: BreakRequest = {
  label: 'Morning break',
  message: 'Time for a break',
  stopAfterMs: 600_000,
  songsMustFinish: true,
  queue: [
    { id: 'r1', videoId: 'dQw4w9WgXcQ', title: 'Song', requester: 'An', dedication: '' },
    { id: 'r2', videoId: 'jNQXAC9IVRw', title: 'Zoo', requester: 'Nam béo', dedication: 'For the dev team, ship it!' },
  ],
  volume: 0.8,
  serverUrl: 'https://bell.example.com',
  bell: null,
};

const noSongs = { ready: () => null };

test('plays bell, announcement, then queued songs through the server player', async () => {
  const spoken: string[] = [];
  const composer = new BreakProgramComposer('/app/bell.wav', { audioFor: async (text) => (spoken.push(text), '/cache/msg.wav') }, noSongs, () => true);
  const { program, warnings } = await composer.compose(request);
  assert.deepEqual(warnings, []);
  assert.deepEqual(program.tracks.map((t) => t.kind), ['bell', 'message', 'song', 'note', 'song']);
  assert.equal(spoken[1], 'Lời nhắn của Nam béo: For the dev team, ship it!');
  assert.equal(program.tracks[2].url, 'https://bell.example.com/play/dQw4w9WgXcQ?volume=0.80');
  assert.equal(program.tracks[2].requestId, 'r1');
  assert.deepEqual(program.tracks.slice(3).map((t) => t.requestId), ['r2', 'r2']);
  assert.equal(program.stopAfterMs, 600_000);
  assert.equal(program.songsMustFinish, true);
});

test('still rings when the voice service and the break bell fail', async () => {
  const composer = new BreakProgramComposer(
    '/app/bell.wav',
    { audioFor: async () => Promise.reject(new Error('TTS down')) },
    noSongs,
    () => false,
  );
  const { program, warnings } = await composer.compose({ ...request, bell: '/data/bells/abc.mp3' });
  assert.deepEqual(program.tracks.map((t) => t.kind), ['bell', 'song', 'song']);
  assert.equal(program.tracks[0].url, 'file:///app/bell.wav');
  assert.equal(warnings.length, 2);
});

test('rings the bell the break picked once it is downloaded', async () => {
  const composer = new BreakProgramComposer('/app/bell.wav', { audioFor: async () => '/cache/msg.mp3' }, noSongs, () => true);
  const { program } = await composer.compose({ ...request, bell: '/data/bells/abc.mp3' });
  assert.equal(program.tracks[0].url, 'file:///data/bells/abc.mp3');
});

test('plays a song from the saved file once it is downloaded, streams the rest', async () => {
  const saved = { ready: (videoId: string) => (videoId === 'dQw4w9WgXcQ' ? '/data/songs/dQw4w9WgXcQ.audio' : null) };
  const composer = new BreakProgramComposer('/app/bell.wav', { audioFor: async () => '/cache/msg.mp3' }, saved, () => true);
  const { program } = await composer.compose(request);
  const songs = program.tracks.filter((t) => t.kind === 'song');
  assert.deepEqual(songs.map((t) => [t.source, t.url]), [
    ['file', 'file:///data/songs/dQw4w9WgXcQ.audio'],
    ['embed', 'https://bell.example.com/play/jNQXAC9IVRw?volume=0.80'],
  ]);
});

test('reads each break bell from the server and from the saved copy', () => {
  const fromServer = parseProgram({ schedules: [{ id: 'a', time: '10:00', bell_id: '0123456789ab.mp3' }, { id: 'b', time: '15:00', bell_id: '../../etc/passwd' }] });
  assert.deepEqual(fromServer.schedules.map((s) => s.bellId), ['0123456789ab.mp3', null]);
  assert.deepEqual(parseProgram(JSON.parse(JSON.stringify(fromServer))).schedules, fromServer.schedules);
});
