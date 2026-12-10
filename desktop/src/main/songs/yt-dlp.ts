import { spawn } from 'node:child_process';
import { existsSync, statSync } from 'node:fs';
import { chmod, mkdir, rename, writeFile } from 'node:fs/promises';
import { join } from 'node:path';
import type { SongAudioDownloader } from './song-audio-library';

const RELEASE_URL = 'https://github.com/yt-dlp/yt-dlp/releases/latest/download';
const REFRESH_AFTER_MS = 3 * 24 * 60 * 60 * 1000;
const DOWNLOAD_TIMEOUT_MS = 5 * 60 * 1000;

function releaseAsset(platform: NodeJS.Platform, arch: string): string {
  if (platform === 'win32') return 'yt-dlp.exe';
  if (platform === 'darwin') return 'yt-dlp_macos';
  return arch === 'arm64' ? 'yt-dlp_linux_aarch64' : 'yt-dlp_linux';
}

export class YtDlp implements SongAudioDownloader {
  private readonly binary: string;
  private installing: Promise<string> | null = null;

  constructor(
    private readonly directory: string,
    private readonly asset = releaseAsset(process.platform, process.arch),
  ) {
    this.binary = join(directory, asset);
  }

  async download(videoId: string, directory: string, name: string): Promise<string> {
    const binary = await this.ensure();
    const printed = await this.run(binary, [
      '--no-playlist',
      '--no-progress',
      '--no-warnings',
      '--no-simulate',
      '-f',
      'bestaudio[ext=webm]/bestaudio[ext=m4a]/bestaudio',
      '-o',
      join(directory, `${name}.%(ext)s`),
      '--print',
      'after_move:filepath',
      `https://www.youtube.com/watch?v=${videoId}`,
    ]);
    const path = printed.trim().split(/\r?\n/).pop() ?? '';
    if (!path || !existsSync(path)) throw new Error('yt-dlp finished without a file');
    return path;
  }

  private ensure(): Promise<string> {
    if (existsSync(this.binary) && Date.now() - statSync(this.binary).mtimeMs < REFRESH_AFTER_MS) return Promise.resolve(this.binary);
    this.installing ??= this.install()
      .catch((error: Error) => {
        if (existsSync(this.binary)) return this.binary;
        throw error;
      })
      .finally(() => (this.installing = null));
    return this.installing;
  }

  private async install(): Promise<string> {
    const response = await fetch(`${RELEASE_URL}/${this.asset}`);
    if (!response.ok) throw new Error(`couldn't download yt-dlp (${response.status})`);
    await mkdir(this.directory, { recursive: true });
    const temporary = `${this.binary}.${process.pid}.tmp`;
    await writeFile(temporary, Buffer.from(await response.arrayBuffer()));
    await chmod(temporary, 0o755);
    await rename(temporary, this.binary);
    return this.binary;
  }

  private run(binary: string, args: string[]): Promise<string> {
    return new Promise((resolve, reject) => {
      const child = spawn(binary, args, { windowsHide: true });
      let stdout = '';
      let stderr = '';
      const timer = setTimeout(() => child.kill(), DOWNLOAD_TIMEOUT_MS);
      child.stdout.on('data', (chunk: Buffer) => (stdout += chunk.toString()));
      child.stderr.on('data', (chunk: Buffer) => (stderr += chunk.toString()));
      child.on('error', (error) => {
        clearTimeout(timer);
        reject(error);
      });
      child.on('close', (code) => {
        clearTimeout(timer);
        if (code === 0) resolve(stdout);
        else reject(new Error(stderr.trim().split(/\r?\n/).pop() || `yt-dlp exited with ${code}`));
      });
    });
  }
}
