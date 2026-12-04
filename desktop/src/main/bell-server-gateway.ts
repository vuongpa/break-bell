import { parseProgram } from '../domain/parsing';
import type { Program, Settings } from '../shared/contract';

type Connection = Pick<Settings, 'serverUrl' | 'deviceToken'>;

export class ServerNotConfigured extends Error {
  constructor() {
    super('Chưa nhập địa chỉ web và mã thiết bị trong Cài đặt');
  }
}

export interface SpeechSynthesizer {
  synthesize(text: string): Promise<Buffer>;
}

export class BellServerGateway implements SpeechSynthesizer {
  constructor(private readonly connection: () => Connection) {}

  configured(): boolean {
    const { serverUrl, deviceToken } = this.connection();
    return Boolean(serverUrl && deviceToken);
  }

  async program(): Promise<Program> {
    const response = await this.request('/api/device/program', { method: 'GET' }, 20_000);
    return parseProgram(await response.json());
  }

  async markPlayed(ids: string[]): Promise<void> {
    await this.request(
      '/api/device/played',
      { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ids }) },
      20_000,
    );
  }

  async synthesize(text: string): Promise<Buffer> {
    const response = await this.request(
      '/api/device/speech',
      { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ text }) },
      300_000,
    );
    const audio = Buffer.from(await response.arrayBuffer());
    if (audio.length === 0) throw new Error('Server trả về giọng đọc rỗng');
    return audio;
  }

  private async request(path: string, init: RequestInit, timeoutMs: number): Promise<Response> {
    const { serverUrl, deviceToken } = this.connection();
    if (!serverUrl || !deviceToken) throw new ServerNotConfigured();
    let response: Response;
    try {
      response = await fetch(`${serverUrl}${path}`, {
        ...init,
        headers: { ...init.headers, Authorization: `Bearer ${deviceToken}` },
        signal: AbortSignal.timeout(timeoutMs),
      });
    } catch (error) {
      throw new Error(`Không kết nối được web (${(error as Error).message})`);
    }
    if (response.status === 401) throw new Error('Mã thiết bị không đúng');
    if (!response.ok) {
      const body = (await response.json().catch(() => ({}))) as { error?: string };
      throw new Error(body.error ?? `Web báo lỗi ${response.status}`);
    }
    return response;
  }
}
