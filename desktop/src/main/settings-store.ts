import { mkdirSync, readFileSync, renameSync, writeFileSync } from 'node:fs';
import { dirname } from 'node:path';
import { DEFAULT_SETTINGS, parseSettings } from '../domain/parsing';
import type { Settings } from '../shared/contract';

export class SettingsStore {
  private current: Settings;

  constructor(private readonly path: string) {
    this.current = this.read();
  }

  get settings(): Settings {
    return this.current;
  }

  save(value: unknown): Settings {
    this.current = parseSettings(value);
    mkdirSync(dirname(this.path), { recursive: true });
    writeFileSync(`${this.path}.tmp`, JSON.stringify(this.current, null, 2));
    renameSync(`${this.path}.tmp`, this.path);
    return this.current;
  }

  private read(): Settings {
    try {
      return parseSettings(JSON.parse(readFileSync(this.path, 'utf8')));
    } catch (error) {
      if ((error as NodeJS.ErrnoException).code === 'ENOENT') return { ...DEFAULT_SETTINGS };
      throw error;
    }
  }
}
