import type { BellApi, PlayerState, StatusView, SyncState, TrackKind, UpdateState } from '../shared/contract.js';
import { byId, fileName, h } from './dom.js';
import { SequentialPlayer } from './player.js';

declare global {
  interface Window {
    bell: BellApi;
  }
}

const KIND_LABEL: Record<TrackKind, string> = { bell: 'Ringing the bell', message: 'Reading the announcement', note: 'Reading a note', song: 'Playing' };
const MAX_TOASTS = 1;
const REMOTE_PREFIX = /^Error invoking remote method '[^']+': (Error: )?/;

function toast(message: string): void {
  const item = h('div', { className: 'toast', role: 'status' }, message);
  const host = byId('toasts');
  host.append(item);
  while (host.childElementCount > MAX_TOASTS) host.firstElementChild?.remove();
  window.setTimeout(() => item.remove(), 6000);
}

function clock(iso: string): string {
  return new Date(iso).toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit', hour12: false });
}

function until(iso: string, offsetMs: number): string {
  const minutes = Math.max(0, Math.round((Date.parse(iso) - Date.now() - offsetMs) / 60_000));
  if (minutes < 1) return 'any moment now';
  if (minutes < 60) return `in ${minutes} min`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `in ${hours} h ${minutes % 60} min`;
  return new Date(iso).toLocaleDateString('en-US', { weekday: 'long' });
}

function setTone(id: string, text: string, tone: 'ok' | 'warn' | 'bad'): void {
  const element = byId(id);
  element.textContent = text;
  element.dataset.tone = tone;
}

function describeSync(sync: SyncState): [string, 'ok' | 'warn' | 'bad'] {
  switch (sync.state) {
    case 'unpaired':
      return ['Not connected', 'bad'];
    case 'ok':
      return [`Synced ${clock(sync.at)}`, 'ok'];
    case 'failed':
      return sync.lastOkAt ? [`Offline, using ${clock(sync.lastOkAt)} copy`, 'warn'] : [`Offline: ${sync.reason}`, 'bad'];
  }
}

function renderBoard(status: StatusView): void {
  byId('device-name').textContent = status.deviceName;
  const headline = byId('headline');
  headline.className = 'headline';
  if (status.onNow) {
    headline.classList.add('on');
    headline.replaceChildren('Break until ', h('span', { className: 'time' }, clock(status.onNow.until)));
    byId('sub').textContent = status.onNow.label;
  } else if (status.next) {
    headline.replaceChildren(status.next.music ? 'Next break at ' : 'Next bell at ', h('span', { className: 'time' }, clock(status.next.at)));
    byId('sub').textContent = `${status.next.label} · ${until(status.next.at, status.clockOffsetMs)}`;
  } else {
    headline.textContent = 'No breaks scheduled';
    byId('sub').textContent = 'Add breaks in the admin page.';
  }

  const [syncText, syncTone] = describeSync(status.sync);
  setTone('sync-state', syncText, syncTone);
  byId('rehearse-hint').textContent = status.rehearsalMessage
    ? `Reads: “${status.rehearsalMessage}”`
    : 'No announcement set in any break, so only the bell and music play.';
  if (status.messageReady === null) setTone('message-state', 'None for the next break', 'warn');
  else setTone('message-state', status.messageReady ? 'Ready' : 'Preparing voice…', status.messageReady ? 'ok' : 'warn');
  const drift = Math.abs(status.clockOffsetMs) / 1000;
  setTone('clock-state', drift < 1 ? 'In sync' : `Corrected by ${drift.toFixed(1)} s`, drift > 30 ? 'warn' : 'ok');
  if (status.sync.state === 'failed') byId('sync-state').title = status.sync.reason;

  byId('queue-count').textContent = status.queue.length ? String(status.queue.length) : '';
  byId('queue').replaceChildren(
    ...(status.queue.length
      ? status.queue.map((song) =>
          h(
            'li',
            { className: 'song' },
            h('img', { className: 'thumb', src: `https://i.ytimg.com/vi/${song.videoId}/mqdefault.jpg`, alt: '' }),
            h(
              'div',
              { className: 'song-body' },
              h('p', { className: 'song-title' }, song.title),
              song.dedication ? h('p', { className: 'hand' }, `“${song.dedication}”`) : null,
              h('p', { className: 'song-by' }, song.requester),
            ),
          ),
        )
      : [h('li', { className: 'empty' }, 'Nobody has sent a song yet. The bell and announcement still play.')]),
  );
}

let lastPlayer: PlayerState = { playing: false, label: '', title: '', kind: null };

function render(status: StatusView): void {
  breakOn = status.onNow !== null;
  showPlayer(lastPlayer, status);
  const paired = status.sync.state !== 'unpaired';
  byId('pair-view').hidden = paired;
  byId('board-view').hidden = !paired;
  if (paired) renderBoard(status);
}

function idleText(status: StatusView | null): string {
  return status?.onNow ? 'Break is on · nothing playing' : 'Waiting for the next break';
}

function showPlayer(state: PlayerState, status: StatusView | null): void {
  byId('now').classList.toggle('playing', state.playing);
  byId('now-kind').textContent = state.kind ? `${KIND_LABEL[state.kind]} · ${state.label}` : idleText(status);
  byId('now-title').textContent = state.kind === 'song' || state.kind === 'note' ? state.title : '';
  byId('stop').hidden = !state.playing;
  byId('rehearse').hidden = state.playing;
  byId('rehearse-hint').hidden = state.playing;
}

function describeUpdate(update: UpdateState): { note: string; button: string; disabled: boolean } {
  switch (update.state) {
    case 'unsupported':
      return { note: 'This build updates by installing a new copy.', button: 'Check for updates', disabled: true };
    case 'idle':
      return { note: 'Checks every hour and installs when no break is on.', button: 'Check for updates', disabled: false };
    case 'checking':
      return { note: 'Checking for a new version…', button: 'Check for updates', disabled: true };
    case 'latest':
      return { note: 'This is the newest version.', button: 'Check for updates', disabled: false };
    case 'downloading':
      return { note: `Downloading ${update.version}… ${update.percent}%`, button: 'Check for updates', disabled: true };
    case 'ready':
      return { note: `${update.version} is ready. It installs by itself a few minutes after you close Settings, outside breaks.`, button: 'Restart and update', disabled: false };
    case 'failed':
      return {
        note: /ERR_INTERNET_DISCONNECTED|ERR_NAME_NOT_RESOLVED|ENOTFOUND|ETIMEDOUT|ECONNREFUSED|ERR_NETWORK/.test(update.reason)
          ? 'This computer is offline, so it can’t check for updates. It tries again every hour.'
          : 'Couldn’t check for updates. It tries again every hour.',
        button: 'Try again',
        disabled: false,
      };
  }
}

let currentUpdate: UpdateState = { state: 'idle' };
let breakOn = false;
let settingsDirty = false;

function showUpdate(update: UpdateState): void {
  currentUpdate = update;
  const interrupts = update.state === 'ready' && breakOn;
  const base = interrupts
    ? { note: `${update.version} is ready and installs by itself after the break. Restarting now ends the break on this player.`, button: 'Restart now', disabled: false }
    : describeUpdate(update);
  const view = update.state === 'ready' && settingsDirty ? { ...base, button: 'Save and restart' } : base;
  const button = byId<HTMLButtonElement>('update-button');
  button.textContent = view.button;
  button.disabled = view.disabled;
  const note = byId('update-state');
  note.textContent = view.note;
  note.dataset.tone = update.state === 'failed' || interrupts ? 'warn' : update.state === 'ready' ? 'ok' : '';
  note.title = update.state === 'failed' ? update.reason : '';
}

function markDirty(dirty: boolean): void {
  settingsDirty = dirty;
  showUpdate(currentUpdate);
}

function wireUpdates(api: BellApi, saveSettings: () => Promise<void>): void {
  api.onUpdate(showUpdate);
  byId('update-button').addEventListener('click', async () => {
    if (currentUpdate.state === 'ready') {
      await saveSettings();
      await api.installUpdate();
      return;
    }
    showUpdate({ state: 'checking' });
    showUpdate(await api.checkUpdate());
  });
}

function wirePairing(api: BellApi): void {
  const form = byId<HTMLFormElement>('pair-form');
  const error = byId('pair-error');
  const submit = byId<HTMLButtonElement>('pair-submit');
  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    const data = new FormData(form);
    submit.disabled = true;
    submit.textContent = 'Connecting…';
    error.textContent = '';
    try {
      render(await api.pair(String(data.get('server')), String(data.get('code'))));
    } catch (failure) {
      error.textContent = (failure as Error).message.replace(REMOTE_PREFIX, '');
    } finally {
      submit.disabled = false;
      submit.textContent = 'Connect';
    }
  });
}

function wirePreferences(api: BellApi): () => Promise<void> {
  const dialog = byId<HTMLDialogElement>('preferences');
  const form = byId<HTMLFormElement>('preferences-form');
  const bellName = byId('bell-name');
  const resetBell = byId('reset-bell');
  let bellFile: string | null = null;
  let serverBellName: string | null = null;
  const fallbackName = () => (serverBellName ? `${serverBellName} (from admin)` : 'Built-in bell');
  const setBell = (file: string | null) => {
    bellFile = file;
    markDirty(true);
    bellName.textContent = file ? fileName(file) : fallbackName();
    bellName.title = file ?? '';
    resetBell.hidden = !file;
    resetBell.textContent = serverBellName ? 'Use the admin bell' : 'Use the built-in bell';
  };
  byId('open-preferences').addEventListener('click', async () => {
    const preferences = await api.preferences();
    serverBellName = preferences.serverBellName;
    byId('app-version').textContent = preferences.version;
    showUpdate(preferences.update);
    setBell(preferences.bellFile);
    (form.elements.namedItem('launch') as HTMLInputElement).checked = preferences.launchAtLogin;
    markDirty(false);
    api.reportSettingsOpen(true);
    dialog.showModal();
  });
  byId('pick-bell').addEventListener('click', async () => {
    const file = await api.pickBellFile();
    if (file) setBell(file);
  });
  resetBell.addEventListener('click', () => setBell(null));
  byId('cancel-preferences').addEventListener('click', () => dialog.close());
  dialog.addEventListener('close', () => api.reportSettingsOpen(false));
  byId('unpair').addEventListener('click', async () => {
    if (!confirm('Disconnect this player? It stops ringing until you pair it again.')) return;
    dialog.close();
    render(await api.unpair());
  });
  (form.elements.namedItem('launch') as HTMLInputElement).addEventListener('change', () => markDirty(true));
  const save = async () => {
    await api.savePreferences({ bellFile, launchAtLogin: (form.elements.namedItem('launch') as HTMLInputElement).checked });
    markDirty(false);
  };
  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    await save();
    dialog.close();
  });
  return save;
}

async function main(): Promise<void> {
  const api = window.bell;
  let latest = await api.status();
  const refresh = async () => {
    latest = await api.status();
    render(latest);
  };

  const player = new SequentialPlayer(byId('embed-host'), {
    changed: (state) => {
      lastPlayer = state;
      void refresh();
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
    render(status);
  });

  wirePairing(api);
  wireUpdates(api, wirePreferences(api));
  byId('stop').addEventListener('click', () => player.stop());
  byId('rehearse').addEventListener('click', () => void api.rehearse());
  byId('sync-now').addEventListener('click', async () => render(await api.syncNow()));

  render(latest);
  window.setInterval(() => void refresh(), 20_000);
}

void main();
