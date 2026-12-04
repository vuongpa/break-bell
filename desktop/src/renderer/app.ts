import type { BellApi, PlayerState, StatusView, SyncState, TrackKind } from '../shared/contract.js';
import { byId, h } from './dom.js';
import { SequentialPlayer } from './player.js';
import { SettingsDialog } from './settings-dialog.js';

declare global {
  interface Window {
    bell: BellApi;
  }
}

const KIND_LABEL: Record<TrackKind, string> = { bell: 'Chuông', message: 'Lời nhắn', song: 'Nhạc' };

function toast(message: string): void {
  const item = h('div', { className: 'toast', role: 'status' }, message);
  byId('toasts').append(item);
  window.setTimeout(() => item.remove(), 8000);
}

function clock(iso: string): string {
  return new Date(iso).toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit', hour12: false });
}

function countdown(target: Date, now: Date): string {
  const minutes = Math.max(0, Math.ceil((target.getTime() - now.getTime()) / 60_000));
  const days = Math.floor(minutes / 1440);
  const hours = Math.floor((minutes % 1440) / 60);
  const rest = minutes % 60;
  if (days > 0) return `còn ${days} ngày ${hours} giờ`;
  if (hours > 0) return `còn ${hours} giờ ${rest} phút`;
  return `còn ${rest} phút`;
}

function describeSync(sync: SyncState): { text: string; tone: string } {
  switch (sync.state) {
    case 'unconfigured':
      return { text: 'Chưa cài đặt', tone: 'warn' };
    case 'ok':
      return { text: `Đã đồng bộ ${clock(sync.at)}`, tone: 'ok' };
    case 'failed':
      return {
        text: sync.lastOkAt ? `Mất kết nối, dùng bản lúc ${clock(sync.lastOkAt)}` : `Lỗi: ${sync.reason}`,
        tone: 'bad',
      };
  }
}

function renderStatus(status: StatusView): void {
  const now = new Date();
  if (status.next) {
    const at = new Date(status.next.at);
    const day = at.toDateString() === now.toDateString() ? '' : `${at.toLocaleDateString('vi-VN', { weekday: 'long' })}, `;
    byId('next-time').textContent = clock(status.next.at);
    byId('next-detail').textContent = `${day}${status.next.label} · ${countdown(at, now)}`;
  } else {
    byId('next-time').textContent = '--:--';
    byId('next-detail').textContent = 'Chưa có giờ chuông nào đang bật';
  }

  const sync = describeSync(status.sync);
  const syncState = byId('sync-state');
  syncState.textContent = sync.text;
  syncState.dataset.tone = sync.tone;
  if (status.sync.state === 'failed') syncState.title = status.sync.reason;

  const message = byId('message-state');
  message.textContent = status.messageReady === null ? 'Không có' : status.messageReady ? 'Đã sẵn sàng' : 'Đang tạo giọng đọc…';
  message.dataset.tone = status.messageReady === false ? 'warn' : 'ok';

  byId('queue-count').textContent = `${status.queue.length} bài`;
  const queue = byId<HTMLOListElement>('queue');
  if (status.queue.length === 0) {
    queue.replaceChildren(h('li', { className: 'empty' }, 'Chưa có ai order. Mọi người order trên web, bài sẽ hiện ở đây.'));
    return;
  }
  queue.replaceChildren(
    ...status.queue.map((song, index) =>
      h(
        'li',
        { className: 'song' },
        h('span', { className: 'position' }, String(index + 1)),
        h('img', { className: 'thumb', src: `https://i.ytimg.com/vi/${song.videoId}/mqdefault.jpg`, alt: '' }),
        h(
          'span',
          { className: 'song-text' },
          h('span', { className: 'song-title' }, song.title),
          h('span', { className: 'song-by' }, [song.requester, song.dedication && `“${song.dedication}”`].filter(Boolean).join(' · ')),
        ),
      ),
    ),
  );
}

function showPlayer(state: PlayerState): void {
  byId('now').classList.toggle('playing', state.playing);
  byId('now-kind').textContent = state.kind ? `${KIND_LABEL[state.kind]} · ${state.label}` : 'Đang chờ giờ chuông';
  byId('now-title').textContent = state.title;
  byId('stop').hidden = !state.playing;
  byId('rehearse').hidden = state.playing;
}

async function main(): Promise<void> {
  const api = window.bell;
  let latest = await api.status();

  const player = new SequentialPlayer(byId('embed-host'), {
    changed: (state) => {
      showPlayer(state);
      api.reportPlayer(state);
    },
    songStarted: (requestId) => api.reportSongStarted(requestId),
    trackFailed: toast,
  });
  api.onPlay((program) => player.play(program));
  api.onStop(() => player.stop());
  api.onWarning(toast);
  api.onStatus((status) => {
    latest = status;
    renderStatus(status);
  });

  const settings = new SettingsDialog(api, async () => renderStatus(await api.status()));
  byId('stop').addEventListener('click', () => player.stop());
  byId('rehearse').addEventListener('click', () => void api.rehearse());
  byId('sync-now').addEventListener('click', async () => renderStatus(await api.syncNow()));

  renderStatus(latest);
  window.setInterval(() => renderStatus(latest), 20_000);
  if (latest.sync.state === 'unconfigured') void settings.open();
}

void main();
