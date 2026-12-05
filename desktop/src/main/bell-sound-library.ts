import { existsSync } from 'node:fs';
import { mkdir, rename, writeFile } from 'node:fs/promises';
import { join } from 'node:path';

export interface BellSoundSource {
  bellSound(bellId: string): Promise<Buffer>;
}

export class BellSoundLibrary {
  private readonly pending = new Map<string, Promise<string>>();

  constructor(
    private readonly directory: string,
    private readonly source: BellSoundSource,
  ) {}

  ready(bellId: string | null): string | null {
    if (!bellId) return null;
    const path = this.pathFor(bellId);
    return existsSync(path) ? path : null;
  }

  fetch(bellId: string): Promise<string> {
    const path = this.pathFor(bellId);
    if (existsSync(path)) return Promise.resolve(path);
    const inflight = this.pending.get(path) ?? this.download(bellId, path).finally(() => this.pending.delete(path));
    this.pending.set(path, inflight);
    return inflight;
  }

  private async download(bellId: string, path: string): Promise<string> {
    const audio = await this.source.bellSound(bellId);
    await mkdir(this.directory, { recursive: true });
    const temporary = `${path}.${process.pid}.tmp`;
    await writeFile(temporary, audio);
    await rename(temporary, path);
    return path;
  }

  private pathFor(bellId: string): string {
    return join(this.directory, bellId);
  }
}
