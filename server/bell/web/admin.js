import { agoText, api, busy, byId, clock, dayLabel, h, longDate, songRow, untilText, slotLabel } from '/common.js';

const VIEWS = ['today', 'queue', 'breaks', 'players'];
const DAYS = [
  [1, 'Mon'],
  [2, 'Tue'],
  [3, 'Wed'],
  [4, 'Thu'],
  [5, 'Fri'],
  [6, 'Sat'],
  [0, 'Sun'],
];
const UNDO_MS = 5000;

let board = null;
let voices = null;
let selectedBreak = null;
const hiddenRequests = new Set();

function toast(message, undo) {
  const element = byId('toast');
  element.replaceChildren(message, undo ? h('button', { onclick: () => undo() }, 'Undo') : '');
  element.hidden = false;
  clearTimeout(element.timer);
  element.timer = setTimeout(() => (element.hidden = true), UNDO_MS);
}

function describeDays(days) {
  if (days.length === 7) return 'Every day';
  if (days.length === 5 && [1, 2, 3, 4, 5].every((d) => days.includes(d))) return 'Weekdays';
  if (days.length === 0) return 'No days picked';
  return DAYS.filter(([d]) => days.includes(d))
    .map(([, name]) => name)
    .join(', ');
}

function localParts(iso, tz) {
  const parts = Object.fromEntries(
    new Intl.DateTimeFormat('en-US', { timeZone: tz, weekday: 'short', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' })
      .formatToParts(new Date(iso))
      .map((p) => [p.type, p.value]),
  );
  return {
    date: `${parts.year}-${parts.month}-${parts.day}`,
    weekday: ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'].indexOf(parts.weekday),
    minute: Number(parts.hour) * 60 + Number(parts.minute),
  };
}

function minuteOf(time) {
  const [hours, minutes] = time.split(':').map(Number);
  return hours * 60 + minutes;
}

function hhmm(minute) {
  return `${String(Math.floor(minute / 60) % 24).padStart(2, '0')}:${String(minute % 60).padStart(2, '0')}`;
}

function playerHealth(player) {
  if (!player.paired) return { tone: 'warn', text: 'Waiting to pair' };
  if (!player.online) return { tone: 'bad', text: player.last_seen ? `Offline · last seen ${agoText(player.last_seen)}` : 'Never connected' };
  return { tone: 'ok', text: player.now_playing ? `Playing ${player.now_playing}` : 'Online' };
}

function clockNote(player) {
  if (player.clock_offset_ms === null || !player.online) return null;
  const seconds = player.clock_offset_ms / 1000;
  if (Math.abs(seconds) < 1) return 'clock in sync';
  const text = `clock off by ${Math.abs(seconds).toFixed(1)} s, corrected`;
  return Math.abs(seconds) > 5 ? h('span', { className: 'warn' }, text) : text;
}

function playerRow(player, { compact }) {
  const health = playerHealth(player);
  const meta = compact
    ? [h('span', { className: health.tone === 'bad' ? 'bad' : '' }, health.text)]
    : [h('span', { className: health.tone === 'bad' ? 'bad' : '' }, health.text), clockNote(player), player.app_version ? `v${player.app_version}` : null].filter(Boolean);
  const actions = compact
    ? null
    : h(
        'div',
        { className: 'actions' },
        h('button', { className: 'button subtle', onclick: (event) => removePlayer(player, event.currentTarget) }, 'Remove'),
      );
  return h(
    'li',
    { className: 'player', 'data-testid': `player-${player.id}` },
    h('span', { className: `dot ${health.tone}` }),
    h(
      'div',
      {},
      h('p', { className: 'player-name' }, player.name),
      h('p', { className: 'player-meta' }, ...meta.flatMap((part, i) => (i ? [' · ', part] : [part]))),
      !compact && !player.paired && player.pairing_code
        ? h(
            'div',
            {},
            h('p', { className: 'pairing', 'data-testid': 'pairing-code' }, player.pairing_code),
            h('p', { className: 'muted small' }, `Type this code in the player app. Expires ${untilText(player.pairing_expires)}.`),
          )
        : null,
    ),
    actions ?? h('span'),
  );
}

function played0(b) {
  return playedIn(b.id, localParts(board.now, board.timezone).date) > 0 || board.queue.length === 0;
}

function todayBreaks() {
  const tz = board.timezone;
  const now = localParts(board.now, tz);
  const holiday = board.holidays.find((d) => d.day === now.date);
  const breaks = board.schedules
    .filter((s) => s.enabled && s.weekdays.includes(now.weekday))
    .sort((a, b) => minuteOf(a.time) - minuteOf(b.time));
  return { now, holiday, breaks };
}

function playedIn(scheduleId, date) {
  return board.history.filter((song) => song.break_id === `${date}:${scheduleId}`).length;
}

function renderToday() {
  const tz = board.timezone;
  const { now, holiday, breaks } = todayBreaks();
  const offline = board.devices.filter((d) => d.paired && !d.online);
  const paired = board.devices.filter((d) => d.paired);
  const conclusion = byId('today-conclusion');
  conclusion.className = 'conclusion';
  if (offline.length) {
    conclusion.classList.add('bad');
    conclusion.textContent = `${offline.length} player${offline.length > 1 ? 's' : ''} offline`;
  } else if (board.on_now) {
    conclusion.replaceChildren('Break is on until ', h('span', { className: 'big' }, hhmm(minuteOf(board.on_now.schedule.time) + board.on_now.schedule.duration_minutes)));
  } else if (board.next_break) {
    conclusion.replaceChildren('Next break ', h('span', { className: 'big' }, clock(board.next_break.starts_at, tz)), ` ${dayLabel(board.next_break.starts_at, tz, board.now)}`);
  } else {
    conclusion.textContent = 'No breaks scheduled';
  }
  byId('today-sub').textContent = [
    longDate(board.now, tz),
    paired.length ? `${paired.length - offline.length} of ${paired.length} players online` : 'No players paired yet',
    `${board.queue.length} songs queued`,
  ]
    .filter(Boolean)
    .join(' · ');

  const timeline = byId('today-breaks');
  if (holiday) {
    timeline.replaceChildren(h('li', { className: 'empty' }, `Day off today: ${holiday.label}. No bell.`));
  } else if (breaks.length === 0) {
    timeline.replaceChildren(h('li', { className: 'empty' }, 'No breaks on this day.'));
  } else {
    timeline.replaceChildren(
      ...breaks.map((b) => {
        const start = minuteOf(b.time);
        const end = start + b.duration_minutes;
        let state = 'later';
        let text = `${b.label} · ${b.duration_minutes} min`;
        if (now.minute >= end) {
          state = played0(b) ? 'done' : 'missed';
          const played = playedIn(b.id, now.date);
          text = played ? `${b.label} · over, ${played} song${played === 1 ? "" : "s"} played` : `${b.label} · over, no songs played`;
        } else if (now.minute >= start) {
          state = 'on';
          text = `${b.label} · on now until ${hhmm(end)}`;
        } else if (board.next_break?.schedule.id === b.id) {
          state = 'next';
          text = `${b.label} · ${untilText(board.next_break.starts_at)}`;
        }
        return h('li', { className: state }, h('span', { className: 'at' }, b.time), h('span', { className: 'state' }, text));
      }),
    );
  }

  const players = byId('today-players');
  players.replaceChildren(
    ...(board.devices.length ? board.devices.map((d) => playerRow(d, { compact: true })) : [h('li', { className: 'empty' }, h('a', { href: '#players' }, 'Pair your first player'))]),
  );

  const upNext = board.queue.filter((s) => !hiddenRequests.has(s.id)).slice(0, 5);
  byId('today-queue').replaceChildren(
    ...(upNext.length ? upNext.map((s) => requestRow(s)) : [h('li', { className: 'empty' }, 'Nobody has sent a song yet.')]),
  );
}

function requestRow(song, { movable = false, first = false, last = false } = {}) {
  const tz = board.timezone;
  const when = song.expected_break ? `${clock(song.expected_break.starts_at, tz)} ${dayLabel(song.expected_break.starts_at, tz, board.now)}` : null;
  const buttons = [];
  if (movable) {
    buttons.push(h('button', { className: 'icon-button', title: 'Move up', 'aria-label': `Move ${song.title} up`, disabled: first, onclick: (event) => move(event.currentTarget, song, -1) }, '↑'));
    buttons.push(h('button', { className: 'icon-button', title: 'Move down', 'aria-label': `Move ${song.title} down`, disabled: last, onclick: (event) => move(event.currentTarget, song, 1) }, '↓'));
  }
  buttons.push(h('button', { className: 'icon-button', title: 'Remove from queue', 'aria-label': `Remove ${song.title}`, 'data-testid': `remove-${song.id}`, onclick: () => removeRequest(song) }, '×'));
  return songRow(song, { meta: movable ? null : when, actions: h('div', { className: 'actions' }, ...buttons) });
}

function renderQueue() {
  const queue = board.queue.filter((s) => !hiddenRequests.has(s.id));
  byId('queue-sub').textContent = `${queue.length} queued · about ${Math.max(1, Math.floor((board.schedules[0]?.duration_minutes ?? 10) / 4))} songs fit in a break`;
  byId('queue-list').replaceChildren(
    ...(queue.length
      ? queue.flatMap((s, i) => {
          const label = slotLabel(s.expected_break, board.timezone, board.now);
          const previous = i ? slotLabel(queue[i - 1].expected_break, board.timezone, board.now) : null;
          const row = requestRow(s, { movable: true, first: i === 0, last: i === queue.length - 1 });
          return label === previous ? [row] : [h('li', { className: i ? 'slot-title' : 'slot-title first' }, label), row];
        })
      : [h('li', { className: 'empty' }, 'No requests.')]),
  );
  const groups = [];
  for (const song of board.history) {
    if (groups.at(-1)?.id !== song.break_id) groups.push({ id: song.break_id, songs: [] });
    groups.at(-1).songs.push(song);
  }
  const tz = board.timezone;
  byId('history').replaceChildren(
    ...(groups.length
      ? groups.slice(0, 10).map((g) => {
          const [, scheduleId] = g.id.split(':');
          const label = board.schedules.find((s) => s.id === scheduleId)?.label ?? 'Removed break';
          return h(
            'div',
            { className: 'history-break' },
            h('h3', { className: 'history-title' }, `${label} · ${longDate(g.songs[0].played_at, tz)}`),
            h('ol', { className: 'list' }, g.songs.map((s) => songRow(s, { meta: clock(s.played_at, tz) }))),
          );
        })
      : [h('p', { className: 'empty' }, 'Nothing played yet.')]),
  );
}

function renderBreaks() {
  const schedules = board.schedules;
  if (!selectedBreak || (selectedBreak !== 'new' && !schedules.some((s) => s.id === selectedBreak))) selectedBreak = schedules[0]?.id ?? 'new';
  byId('break-list').replaceChildren(
    ...schedules.map((s) =>
      h(
        'li',
        {},
        h(
          'button',
          {
            className: ['break-item', s.id === selectedBreak ? 'active' : '', s.enabled ? '' : 'off'].join(' '),
            onclick: () => {
              selectedBreak = s.id;
              renderBreaks();
            },
            'data-testid': `break-${s.id}`,
          },
          h('span', { className: 'at' }, s.time),
          h('span', { className: 'what' }, s.label, h('small', {}, s.enabled ? `${s.duration_minutes} min · ${describeDays(s.weekdays)}` : 'Off', s.message ? '' : h('span', { className: 'warn' }, ' · no announcement'))),
        ),
      ),
    ),
  );
  renderBreakForm(schedules.find((s) => s.id === selectedBreak));
  byId('holidays').replaceChildren(
    ...(board.holidays.length
      ? board.holidays.map((d) =>
          h(
            'li',
            {},
            h('span', {}, new Intl.DateTimeFormat('en-US', { weekday: 'short', month: 'short', day: 'numeric', year: 'numeric', timeZone: 'UTC' }).format(new Date(`${d.day}T00:00:00Z`))),
            h('span', {}, d.label),
            h('button', { className: 'icon-button', title: 'Remove day off', onclick: (event) => removeHoliday(d, event.currentTarget) }, '×'),
          ),
        )
      : [h('li', { className: 'empty' }, 'None yet.')]),
  );
}

function renderBreakForm(schedule) {
  const value = schedule ?? { id: 'new', label: 'Break', time: '10:00', duration_minutes: 10, weekdays: [1, 2, 3, 4, 5], enabled: true, message: '' };
  const form = byId('break-form');
  const voice = h('p', { className: 'note' });
  const preview = h('audio', { controls: false });
  form.replaceChildren(
    h('h2', {}, schedule ? `${value.label} at ${value.time}` : 'New break'),
    h(
      'div',
      { className: 'row' },
      h('label', { className: 'field' }, h('span', {}, 'Starts at'), h('input', { className: 'input time-input', type: 'time', name: 'time', value: value.time, required: true, 'data-testid': 'break-time' })),
      h('label', { className: 'field' }, h('span', {}, 'Length (min)'), h('input', { className: 'input', type: 'number', name: 'duration_minutes', min: 1, max: 240, value: value.duration_minutes, 'data-testid': 'break-length' })),
      h('label', { className: 'field grow' }, h('span', {}, 'Name'), h('input', { className: 'input', name: 'label', maxLength: 60, value: value.label, 'data-testid': 'break-name' })),
    ),
    h(
      'div',
      { className: 'field' },
      h('span', {}, 'Rings on'),
      h(
        'div',
        { className: 'chips' },
        DAYS.map(([day, name]) => h('label', { className: 'chip' }, h('input', { type: 'checkbox', name: 'weekdays', value: day, checked: value.weekdays.includes(day) }), h('span', {}, name))),
      ),
    ),
    h(
      'label',
      { className: 'field' },
      h('span', {}, 'Announcement read after the bell (Vietnamese voice)'),
      h('textarea', { className: 'textarea', name: 'message', rows: 3, maxLength: 1000, value: value.message, placeholder: 'Giải lao 10 phút, mọi người đứng dậy vận động nhé.', 'data-testid': 'break-message' }),
    ),
    h(
      'div',
      { className: 'inline' },
      h('button', { type: 'button', className: 'button quiet', onclick: (event) => listen(event.currentTarget, form.message.value, voice, preview, board.settings.voice) }, 'Listen'),
      voice,
      preview,
    ),
    h('label', { className: 'check' }, h('input', { type: 'checkbox', name: 'enabled', checked: value.enabled }), h('span', {}, 'Ring this break')),
    h(
      'div',
      { className: 'form-foot' },
      schedule ? h('button', { type: 'button', className: 'button danger', onclick: (event) => removeBreak(schedule, event.currentTarget) }, 'Delete break') : h('span'),
      h('button', { className: 'button', 'data-testid': 'break-save' }, 'Save'),
    ),
  );
  form.onsubmit = async (event) => {
    event.preventDefault();
    const button = submitter(event);
    button.disabled = true;
    button.classList.add('busy');
    try {
      const saved = await api(`/api/admin/schedules/${value.id}`, {
        method: 'PUT',
        body: {
          time: form.time.value,
          duration_minutes: Number(form.duration_minutes.value),
          label: form.label.value,
          weekdays: [...form.querySelectorAll('input[name=weekdays]:checked')].map((i) => Number(i.value)),
          message: form.message.value,
          enabled: form.enabled.checked,
        },
      });
      selectedBreak = saved.id;
      toast(`Saved ${saved.label} at ${saved.time}`);
      await refresh();
    } catch (error) {
      toast(error.message);
    } finally {
      button.disabled = false;
      button.classList.remove('busy');
    }
  };
}

async function listen(button, text, line, audio, voiceId) {
  if (!text.trim()) {
    line.className = 'note bad';
    line.textContent = 'Write an announcement first.';
    return;
  }
  button.disabled = true;
  button.classList.add('busy');
  line.className = 'note';
  line.textContent = 'Preparing voice… this can take up to a minute';
  try {
    const response = await fetch(`/api/admin/speech?text=${encodeURIComponent(text)}&voice=${encodeURIComponent(voiceId ?? '')}`);
    if (!response.ok) throw new Error((await response.json().catch(() => ({}))).detail ?? 'The voice server failed');
    audio.src = URL.createObjectURL(await response.blob());
    await audio.play();
    line.className = 'note ok';
    line.textContent = 'Playing. This is how it sounds at the break.';
  } catch (error) {
    line.className = 'note bad';
    line.textContent = error.message;
  } finally {
    button.disabled = false;
    button.classList.remove('busy');
  }
}

function renderPlayers() {
  byId('players').replaceChildren(
    ...(board.devices.length ? board.devices.map((d) => playerRow(d, { compact: false })) : [h('li', { className: 'empty' }, 'No players yet. Add one, then type its code in the player app.')]),
  );
  const form = byId('settings-form');
  if (!form.dataset.dirty) {
    form.volume.value = board.settings.volume;
  }
  renderVoices();
  byId('volume-out').textContent = `${Math.round(Number(form.volume.value) * 100)}%`;
  byId('timezone').textContent = board.settings.timezone === 'Asia/Ho_Chi_Minh' ? 'Times are Vietnam time (GMT+7).' : `Times are ${board.settings.timezone.split('/').pop().replaceAll('_', ' ')} time.`;
}

function renderNav() {
  const offline = board.devices.filter((d) => d.paired && !d.online).length;
  byId('nav-queue').textContent = board.queue.length || '';
  const players = byId('nav-players');
  players.textContent = offline ? `● ${offline}` : board.devices.length || '';
  players.title = offline ? `${offline} offline` : '';
  players.className = offline ? 'count bad' : 'count';
}

function render() {
  renderNav();
  renderToday();
  renderQueue();
  renderBreaks();
  renderPlayers();
}

function showView() {
  const view = VIEWS.includes(location.hash.slice(1)) ? location.hash.slice(1) : 'today';
  for (const name of VIEWS) byId(`view-${name}`).hidden = name !== view;
  for (const link of document.querySelectorAll('.sidebar a[data-view]')) link.classList.toggle('active', link.dataset.view === view);
}

async function refresh() {
  board = await api('/api/admin/board');
  render();
}

async function mutate(action, success, button) {
  await busy(button, async () => {
    try {
      await action();
      if (success) toast(success);
    } catch (error) {
      toast(error.message);
    }
    await refresh().catch((error) => toast(error.message));
  });
}

function submitter(event) {
  return event.submitter ?? event.currentTarget.querySelector('button:not([type=button])');
}

function removeRequest(song) {
  hiddenRequests.add(song.id);
  render();
  const timer = setTimeout(() => {
    hiddenRequests.delete(song.id);
    void mutate(() => api(`/api/admin/queue/${song.id}`, { method: 'DELETE' }));
  }, UNDO_MS);
  toast(`Removed “${song.title}”`, () => {
    clearTimeout(timer);
    hiddenRequests.delete(song.id);
    byId('toast').hidden = true;
    render();
  });
}

function move(button, song, direction) {
  const index = board.queue.findIndex((s) => s.id === song.id);
  const target = index + direction;
  if (index >= 0 && target >= 0 && target < board.queue.length) {
    [board.queue[index], board.queue[target]] = [board.queue[target], board.queue[index]];
    render();
  }
  void mutate(() => api(`/api/admin/queue/${song.id}/move`, { method: 'POST', body: { direction } }));
}

const removeHoliday = (day, button) => mutate(() => api(`/api/admin/holidays/${day.day}`, { method: 'DELETE' }), null, button);

function removeBreak(schedule, button) {
  if (!confirm(`Delete the ${schedule.time} break?`)) return;
  selectedBreak = null;
  void mutate(() => api(`/api/admin/schedules/${schedule.id}`, { method: 'DELETE' }), `Deleted the ${schedule.time} break`, button);
}

function removePlayer(player, button) {
  if (!confirm(`Remove ${player.name}? It stops ringing until you pair it again.`)) return;
  void mutate(() => api(`/api/admin/devices/${player.id}`, { method: 'DELETE' }), `Removed ${player.name}`, button);
}

async function loadVoices() {
  try {
    voices = (await api('/api/admin/voices')).voices;
  } catch (error) {
    voices = { error: error.message };
  }
  renderVoices();
}

function renderVoices() {
  const select = byId('voice-select');
  const list = byId('custom-voices');
  const state = byId('voice-state');
  if (!voices) {
    state.textContent = 'Loading voices…';
    return;
  }
  if (voices.error) {
    select.replaceChildren(h('option', { value: board.settings.voice }, board.settings.voice || 'Default voice'));
    state.className = 'note bad';
    state.textContent = `Couldn't load voices: ${voices.error}`;
    return;
  }
  state.textContent = '';
  const chosen = board.settings.voice;
  select.replaceChildren(
    h('option', { value: '' }, 'Default voice'),
    ...voices.map((v) => h('option', { value: v.id, selected: v.id === chosen }, v.custom ? `${v.name} (uploaded)` : v.name)),
  );
  select.value = voices.some((v) => v.id === chosen) ? chosen : '';
  const custom = voices.filter((v) => v.custom);
  list.replaceChildren(
    ...custom.map((v) =>
      h(
        'li',
        { className: 'voice-row' },
        h('span', {}, v.name),
        h('button', { type: 'button', className: 'button subtle', onclick: (event) => removeVoice(v, event.currentTarget) }, 'Delete'),
      ),
    ),
  );
  list.hidden = custom.length === 0;
}

async function removeVoice(voice, button) {
  if (!confirm(`Delete the voice “${voice.name}”?`)) return;
  await mutate(() => api(`/api/admin/voices/${encodeURIComponent(voice.id)}`, { method: 'DELETE' }), `Deleted ${voice.name}`, button);
  await loadVoices();
}

function wireForms() {
  byId('add-break').addEventListener('click', () => {
    selectedBreak = 'new';
    renderBreaks();
  });
  byId('holiday-form').addEventListener('submit', (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    void mutate(() => api('/api/admin/holidays', { method: 'PUT', body: { day: form.day.value, label: form.label.value } }), 'Day off added', submitter(event)).then(() => form.reset());
  });
  byId('add-player').addEventListener('submit', (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    void mutate(() => api('/api/admin/devices', { method: 'POST', body: { name: form.name.value } }), null, submitter(event)).then(() => form.reset());
  });
  const settings = byId('settings-form');
  settings.addEventListener('input', () => {
    settings.dataset.dirty = '1';
    byId('volume-out').textContent = `${Math.round(Number(settings.volume.value) * 100)}%`;
  });
  settings.addEventListener('submit', (event) => {
    event.preventDefault();
    delete settings.dataset.dirty;
    void mutate(
      () => api('/api/admin/settings', { method: 'PUT', body: { volume: Number(settings.volume.value), voice: settings.voice.value } }),
      'Playback settings saved',
      submitter(event),
    );
  });
  byId('voice-listen').addEventListener('click', (event) => {
    const sample = board.schedules.find((s) => s.message)?.message || 'Đã đến giờ giải lao. Mọi người đứng dậy vận động mười phút nhé.';
    void listen(event.currentTarget, sample, byId('voice-state'), byId('voice-audio'), settings.voice.value);
  });
  byId('voice-upload').addEventListener('submit', (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const body = new FormData(form);
    const state = byId('voice-state');
    state.className = 'note';
    state.textContent = 'Uploading and learning the voice… this can take a minute';
    void busy(submitter(event), async () => {
      try {
        const voice = await api('/api/admin/voices', { method: 'POST', body });
        form.reset();
        state.className = 'note ok';
        state.textContent = `Added “${voice.name}”. Pick it above and press Save.`;
        await loadVoices();
        settings.voice.value = voice.id;
        settings.dataset.dirty = '1';
      } catch (error) {
        state.className = 'note bad';
        state.textContent = error.message;
      }
    });
  });
  byId('sign-out').addEventListener('click', async () => {
    await api('/api/session', { method: 'DELETE' });
    location.reload();
  });
  byId('login-form').addEventListener('submit', async (event) => {
    event.preventDefault();
    try {
      const button = submitter(event);
      const password = event.currentTarget.password.value;
      await busy(button, async () => {
        await api('/api/session', { method: 'POST', body: { password } });
        await start();
      });
    } catch (error) {
      byId('login-error').textContent = error.message;
    }
  });
}

async function start() {
  try {
    await refresh();
  } catch (error) {
    if (error.status !== 401) throw error;
    byId('boot').hidden = true;
    byId('login').hidden = false;
    byId('shell').hidden = true;
    return;
  }
  byId('login').hidden = true;
  byId('shell').hidden = false;
  byId('boot').hidden = true;
  showView();
  void loadVoices();
}

wireForms();
window.addEventListener('hashchange', showView);
await start();
setInterval(() => {
  if (!byId('shell').hidden && !document.activeElement?.closest('form')) void refresh().catch(() => undefined);
}, 15_000);
