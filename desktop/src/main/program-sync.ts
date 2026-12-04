import { mkdirSync, readFileSync, renameSync, writeFileSync } from 'node:fs';
import { dirname } from 'node:path';
import { EMPTY_PROGRAM, parseProgram } from '../domain/parsing';
import type { Program, SyncState } from '../shared/contract';
import { type BellServerGateway, ServerError } from './bell-server-gateway';

interface Cache {
  program: Program;
  clockOffsetMs: number;
}

export class ProgramSync {
  private current: Program;
  private offsetMs: number;
  private lastOkAt: string | null = null;
  private status: SyncState = { state: 'unpaired' };
  private timer: NodeJS.Timeout | null = null;
  private readonly listeners = new Set<() => void>();

  constructor(
    private readonly server: BellServerGateway,
    private readonly cachePath: string,
    private readonly onRevoked: () => void,
  ) {
    const cache = this.readCache();
    this.current = cache.program;
    this.offsetMs = cache.clockOffsetMs;
  }

  get program(): Program {
    return this.current;
  }

  get state(): SyncState {
    return this.status;
  }

  get clockOffsetMs(): number {
    return this.offsetMs;
  }

  now(): Date {
    return new Date(Date.now() + this.offsetMs);
  }

  subscribe(listener: () => void): void {
    this.listeners.add(listener);
  }

  start(intervalMs = 30_000): void {
    this.stop();
    void this.refresh();
    this.timer = setInterval(() => void this.refresh(), intervalMs);
  }

  stop(): void {
    if (this.timer) clearInterval(this.timer);
    this.timer = null;
  }

  reset(): void {
    this.current = EMPTY_PROGRAM;
    this.offsetMs = 0;
    this.lastOkAt = null;
    this.status = { state: 'unpaired' };
    this.writeCache();
    this.emit();
  }

  async refresh(): Promise<void> {
    const at = new Date().toISOString();
    if (!this.server.paired()) {
      this.status = { state: 'unpaired' };
    } else {
      try {
        const { program, serverTime, roundTripMs } = await this.server.program();
        this.current = program;
        this.offsetMs = Math.round(serverTime.getTime() + roundTripMs / 2 - Date.now());
        this.lastOkAt = at;
        this.status = { state: 'ok', at };
        this.writeCache();
      } catch (error) {
        if (error instanceof ServerError && error.status === 401) {
          this.onRevoked();
          return;
        }
        this.status = { state: 'failed', at, reason: (error as Error).message, lastOkAt: this.lastOkAt };
      }
    }
    this.emit();
  }

  forget(ids: readonly string[]): void {
    this.current = { ...this.current, queue: this.current.queue.filter((song) => !ids.includes(song.id)) };
    this.writeCache();
    this.emit();
  }

  private emit(): void {
    for (const listener of this.listeners) listener();
  }

  private readCache(): Cache {
    try {
      const raw = JSON.parse(readFileSync(this.cachePath, 'utf8')) as { program?: unknown; clockOffsetMs?: unknown };
      return {
        program: parseProgram(raw.program),
        clockOffsetMs: typeof raw.clockOffsetMs === 'number' ? raw.clockOffsetMs : 0,
      };
    } catch {
      return { program: EMPTY_PROGRAM, clockOffsetMs: 0 };
    }
  }

  private writeCache(): void {
    mkdirSync(dirname(this.cachePath), { recursive: true });
    const body = { program: this.current, clockOffsetMs: this.offsetMs };
    writeFileSync(`${this.cachePath}.tmp`, JSON.stringify(body));
    renameSync(`${this.cachePath}.tmp`, this.cachePath);
  }
}
