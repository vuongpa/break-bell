import { existsSync } from 'node:fs';
import { mkdir, rename, writeFile } from 'node:fs/promises';
import { join } from 'node:path';
import type { ServerBell } from '../shared/contract';

export interface BellSoundSource {
  bellSound(): Promise<Buffer>;
}

export class BellSoundLibrary {
  private readonly pending = new Map<string, Promise<string>>();

  constructor(
    private readonly directory: string,
    private readonly source: BellSoundSource,
  ) {}

  ready(bell: ServerBell | null): string | null {
    if (!bell) return null;
    const path = this.pathFor(bell);
    return existsSync(path) ? path : null;
  }

  fetch(bell: ServerBell | null): Promise<string | null> {
    if (!bell) return Promise.resolve(null);
    const path = this.pathFor(bell);
    if (existsSync(path)) return Promise.resolve(path);
    const inflight = this.pending.get(path) ?? this.download(path).finally(() => this.pending.delete(path));
    this.pending.set(path, inflight);
    return inflight;
  }

  private async download(path: string): Promise<string> {
    const audio = await this.source.bellSound();
    await mkdir(this.directory, { recursive: true });
    const temporary = `${path}.${process.pid}.tmp`;
    await writeFile(temporary, audio);
    await rename(temporary, path);
    return path;
  }

  private pathFor(bell: ServerBell): string {
    return join(this.directory, bell.id);
  }
}
