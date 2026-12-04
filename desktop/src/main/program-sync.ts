import { mkdirSync, readFileSync, renameSync, writeFileSync } from 'node:fs';
import { dirname } from 'node:path';
import { parseProgram } from '../domain/parsing';
import type { Program, SyncState } from '../shared/contract';
import type { BellServerGateway } from './bell-server-gateway';

export class ProgramSync {
  private current: Program;
  private lastOkAt: string | null = null;
  private status: SyncState = { state: 'unconfigured' };
  private timer: NodeJS.Timeout | null = null;
  private readonly listeners = new Set<() => void>();

  constructor(
    private readonly server: BellServerGateway,
    private readonly cachePath: string,
  ) {
    this.current = this.readCache();
  }

  get program(): Program {
    return this.current;
  }

  get state(): SyncState {
    return this.status;
  }

  subscribe(listener: () => void): void {
    this.listeners.add(listener);
  }

  start(intervalMs = 30_000): void {
    if (this.timer) clearInterval(this.timer);
    void this.refresh();
    this.timer = setInterval(() => void this.refresh(), intervalMs);
  }

  stop(): void {
    if (this.timer) clearInterval(this.timer);
    this.timer = null;
  }

  async refresh(): Promise<void> {
    const at = new Date().toISOString();
    if (!this.server.configured()) {
      this.status = { state: 'unconfigured' };
    } else {
      try {
        this.current = await this.server.program();
        this.lastOkAt = at;
        this.status = { state: 'ok', at };
        this.writeCache();
      } catch (error) {
        this.status = { state: 'failed', at, reason: (error as Error).message, lastOkAt: this.lastOkAt };
      }
    }
    for (const listener of this.listeners) listener();
  }

  forget(ids: readonly string[]): void {
    this.current = { ...this.current, queue: this.current.queue.filter((song) => !ids.includes(song.id)) };
    this.writeCache();
    for (const listener of this.listeners) listener();
  }

  private readCache(): Program {
    try {
      return parseProgram(JSON.parse(readFileSync(this.cachePath, 'utf8')));
    } catch {
      return { schedules: [], queue: [] };
    }
  }

  private writeCache(): void {
    mkdirSync(dirname(this.cachePath), { recursive: true });
    writeFileSync(`${this.cachePath}.tmp`, JSON.stringify(this.current));
    renameSync(`${this.cachePath}.tmp`, this.cachePath);
  }
}
