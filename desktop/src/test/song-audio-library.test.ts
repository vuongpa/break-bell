import assert from 'node:assert/strict';
import { existsSync, mkdtempSync, writeFileSync } from 'node:fs';
import { writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';
import { SongAudioLibrary } from '../main/songs/song-audio-library';

function library(fail = new Set<string>()) {
  const directory = mkdtempSync(join(tmpdir(), 'songs-'));
  const downloads: string[] = [];
  const failures: string[] = [];
  const songs = new SongAudioLibrary(
    directory,
    {
      download: async (videoId, dir, name) => {
        downloads.push(videoId);
        if (fail.has(videoId)) throw new Error('blocked');
        const path = join(dir, `${name}.webm`);
        await writeFile(path, 'audio');
        return path;
      },
    },
    (videoId) => failures.push(videoId),
  );
  return { directory, songs, downloads, failures };
}

test('downloads each waiting song once and serves the saved file', async () => {
  const { songs, downloads } = library();
  songs.prepare(['aaaaaaaaaaa', 'bbbbbbbbbbb', 'aaaaaaaaaaa']);
  songs.prepare(['aaaaaaaaaaa', 'bbbbbbbbbbb']);
  await songs.idle();
  assert.deepEqual(downloads, ['aaaaaaaaaaa', 'bbbbbbbbbbb']);
  assert.match(songs.ready('aaaaaaaaaaa') ?? '', /aaaaaaaaaaa\.audio$/);
});

test('leaves a failed song to stream and does not hammer YouTube', async () => {
  const { songs, downloads, failures } = library(new Set(['ccccccccccc']));
  songs.prepare(['ccccccccccc']);
  await songs.idle();
  songs.prepare(['ccccccccccc']);
  await songs.idle();
  assert.equal(songs.ready('ccccccccccc'), null);
  assert.deepEqual(downloads, ['ccccccccccc']);
  assert.deepEqual(failures, ['ccccccccccc']);
});

test('deletes songs that left the queue', async () => {
  const { directory, songs } = library();
  writeFileSync(join(directory, 'ddddddddddd.audio'), 'old');
  songs.prepare(['eeeeeeeeeee']);
  await songs.idle();
  await new Promise((resolve) => setTimeout(resolve, 20));
  assert.equal(existsSync(join(directory, 'ddddddddddd.audio')), false);
  assert.ok(songs.ready('eeeeeeeeeee'));
});
