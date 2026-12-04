import { createHash } from 'node:crypto';
import { existsSync } from 'node:fs';
import { mkdir, rename, writeFile } from 'node:fs/promises';
import { join } from 'node:path';
import type { SpeechSource } from '../../domain/break-program';
import type { SpeechSynthesizer } from '../bell-server-gateway';

export class SpeechLibrary implements SpeechSource {
  private readonly pending = new Map<string, Promise<string>>();

  constructor(
    private readonly directory: string,
    private readonly synthesizer: SpeechSynthesizer,
    private readonly namespace: () => string,
  ) {}

  has(text: string): boolean {
    return existsSync(this.pathFor(text));
  }

  audioFor(text: string): Promise<string> {
    const path = this.pathFor(text);
    if (existsSync(path)) return Promise.resolve(path);
    const inflight = this.pending.get(path);
    if (inflight) return inflight;
    const job = this.create(text.trim(), path).finally(() => this.pending.delete(path));
    this.pending.set(path, job);
    return job;
  }

  private async create(text: string, path: string): Promise<string> {
    const audio = await this.synthesizer.synthesize(text);
    await mkdir(this.directory, { recursive: true });
    const temporary = `${path}.${process.pid}.tmp`;
    await writeFile(temporary, audio);
    await rename(temporary, path);
    return path;
  }

  private pathFor(text: string): string {
    const digest = createHash('sha256').update(`${this.namespace()}\u0000${text.trim()}`).digest('hex').slice(0, 32);
    return join(this.directory, `${digest}.mp3`);
  }
}
