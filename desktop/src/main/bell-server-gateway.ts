import { parseProgram } from '../domain/parsing';
import type { Program, Settings } from '../shared/contract';

type Connection = Pick<Settings, 'serverUrl' | 'deviceToken'>;

export interface PlayedSong {
  requestId: string;
  scheduleId: string;
  startsOn: string;
}

export interface SpeechSynthesizer {
  synthesize(text: string): Promise<Buffer>;
}

export interface TimedProgram {
  program: Program;
  serverTime: Date;
  roundTripMs: number;
}

export class ServerError extends Error {
  constructor(
    message: string,
    readonly status: number | null,
  ) {
    super(message);
  }
}

export class BellServerGateway implements SpeechSynthesizer {
  constructor(private readonly connection: () => Connection) {}

  paired(): boolean {
    const { serverUrl, deviceToken } = this.connection();
    return Boolean(serverUrl && deviceToken);
  }

  async pair(serverUrl: string, code: string): Promise<{ token: string; name: string }> {
    const response = await this.send(serverUrl, '/api/device/pair', { method: 'POST', body: JSON.stringify({ code }) }, '', 20_000);
    const body = (await response.json()) as { token?: string; name?: string };
    if (!body.token) throw new ServerError('The server did not return a player token', null);
    return { token: body.token, name: body.name ?? 'Player' };
  }

  async program(): Promise<TimedProgram> {
    const started = Date.now();
    const response = await this.request('/api/device/program', { method: 'GET' }, 20_000);
    const body = (await response.json()) as { server_time?: string };
    const roundTripMs = Date.now() - started;
    return {
      program: parseProgram(body),
      serverTime: new Date(body.server_time ?? Date.now()),
      roundTripMs,
    };
  }

  async heartbeat(nowPlaying: string, appVersion: string): Promise<void> {
    await this.request(
      '/api/device/heartbeat',
      { method: 'POST', body: JSON.stringify({ client_time: new Date().toISOString(), app_version: appVersion, now_playing: nowPlaying }) },
      15_000,
    );
  }

  async markPlayed(song: PlayedSong): Promise<void> {
    await this.request(
      '/api/device/played',
      { method: 'POST', body: JSON.stringify({ request_id: song.requestId, schedule_id: song.scheduleId, starts_on: song.startsOn }) },
      20_000,
    );
  }

  async bellSound(bellId: string): Promise<Buffer> {
    const response = await this.request(`/api/device/bells/${encodeURIComponent(bellId)}`, { method: 'GET' }, 60_000);
    const audio = Buffer.from(await response.arrayBuffer());
    if (audio.length === 0) throw new ServerError('The server returned an empty bell', null);
    return audio;
  }

  async synthesize(text: string): Promise<Buffer> {
    const response = await this.request('/api/device/speech', { method: 'POST', body: JSON.stringify({ text }) }, 300_000);
    const audio = Buffer.from(await response.arrayBuffer());
    if (audio.length === 0) throw new ServerError('The server returned an empty announcement', null);
    return audio;
  }

  private request(path: string, init: RequestInit, timeoutMs: number): Promise<Response> {
    const { serverUrl, deviceToken } = this.connection();
    if (!serverUrl || !deviceToken) return Promise.reject(new ServerError('This player is not paired yet', null));
    return this.send(serverUrl, path, init, deviceToken, timeoutMs);
  }

  private async send(serverUrl: string, path: string, init: RequestInit, token: string, timeoutMs: number): Promise<Response> {
    let response: Response;
    try {
      response = await fetch(`${serverUrl}${path}`, {
        ...init,
        headers: {
          'Content-Type': 'application/json',
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
        },
        signal: AbortSignal.timeout(timeoutMs),
      });
    } catch (error) {
      throw new ServerError(`Can't reach the server (${(error as Error).message})`, null);
    }
    if (!response.ok) {
      const body = (await response.json().catch(() => ({}))) as { detail?: unknown };
      const detail = typeof body.detail === 'string' ? body.detail : `The server returned ${response.status}`;
      throw new ServerError(detail, response.status);
    }
    return response;
  }
}
