import { agoText, api, busy, byId, clock, dayLabel, h, longDate, songRow, untilText, slotLabel } from '/common.js';

const VIEWS = ['today', 'queue', 'breaks', 'players', 'sound'];
const ICONS = {
  play: '<path d="M7 4.5v15l13-7.5z" fill="currentColor"/>',
  close: '<path d="M6 6l12 12M18 6L6 18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>',
  bell: '<path d="M12 3a6 6 0 0 0-6 6v4l-2 3h16l-2-3V9a6 6 0 0 0-6-6zM10 19a2 2 0 0 0 4 0" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/>',
  upload: '<path d="M12 16V4M7 9l5-5 5 5M5 20h14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>',
  stop: '<rect x="6" y="6" width="12" height="12" rx="1.5" fill="currentColor"/>',
  plus: '<path d="M12 5v14M5 12h14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>',
};

function icon(name) {
  const span = document.createElement('span');
  span.className = 'icon';
  span.innerHTML = `<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true">${ICONS[name]}</svg>`;
  return span;
}

const SAMPLE_LINE = 'Đã đến giờ giải lao. Mọi người đứng dậy vận động mười phút nhé.';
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
  if (!player.online) return { tone: 'warn', text: player.last_seen ? `Offline · last seen ${agoText(player.last_seen)}` : 'Never connected' };
  if (player.now_playing) return { tone: 'ok', text: `Playing ${player.now_playing}` };
  return { tone: 'ok', text: player.last_seen ? `Online · seen ${agoText(player.last_seen)}` : 'Online' };
}

function clockNote(player) {
  if (!player.online) return null;
  if (player.clock_offset_ms === null || player.clock_offset_ms === undefined) return 'clock not checked yet';
  const seconds = player.clock_offset_ms / 1000;
  if (Math.abs(seconds) < 1) return 'clock in sync';
  const text = `clock off by ${Math.abs(seconds).toFixed(1)} s, corrected`;
  return Math.abs(seconds) > 5 ? h('span', { className: 'warn' }, text) : text;
}

function bellOnlyTimes(player) {
  const slots = board.schedules.filter((s) => !s.music);
  if (!slots.length) return null;
  return h(
    'div',
    { className: 'player-times' },
    h('p', { className: 'muted small' }, 'Bell-only times for this player'),
    ...slots.map((slot) => {
      const own = player.time_overrides?.[slot.id] ?? '';
      const form = h(
        'form',
        { className: 'time-row', 'data-testid': `player-time-${player.id}-${slot.id}` },
        h('label', { className: 'field' }, h('span', {}, slot.label), h('input', { className: 'input time-input', type: 'text', inputMode: 'numeric', pattern: '([01][0-9]|2[0-3]):[0-5][0-9]', title: '24-hour time, e.g. 08:30', maxLength: 5, placeholder: slot.time, autocomplete: 'off', name: 'time', value: own || slot.time, required: true })),
        h('button', { className: 'button subtle', type: 'submit' }, 'Save'),
        own ? h('button', { className: 'button subtle', type: 'button', onclick: (event) => saveTime(player, slot, '', event.currentTarget) }, `Use ${slot.time}`) : null,
      );
      form.addEventListener('submit', (event) => {
        event.preventDefault();
        const value = form.time.value.trim();
        void saveTime(player, slot, value === slot.time ? '' : value, submitter(event));
      });
      return form;
    }),
  );
}

function saveTime(player, slot, time, button) {
  return mutate(() => api(`/api/admin/devices/${player.id}/times/${slot.id}`, { method: 'PUT', body: { time } }), `${player.name}: ${slot.label} ${time || `back to ${slot.time}`}`, button);
}

function playerRow(player, { compact }) {
  const health = playerHealth(player);
  const meta = compact
    ? [h('span', { className: health.tone === 'ok' ? '' : health.tone }, health.text)]
    : [h('span', { className: health.tone === 'ok' ? '' : health.tone }, health.text), clockNote(player), player.app_version ? `v${player.app_version}` : null].filter(Boolean);
  const actions = compact
    ? null
    : h(
        'div',
        { className: 'actions' },
        h('button', { className: 'button subtle', onclick: (event) => removePlayer(player, event.currentTarget) }, player.paired ? 'Remove' : 'Cancel'),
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
      !compact && player.paired ? bellOnlyTimes(player) : null,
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
    conclusion.classList.add('warn');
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
    paired.length ? [`${paired.length - offline.length} of ${paired.length} players online`, board.devices.length > paired.length ? `${board.devices.length - paired.length} waiting to pair` : null].filter(Boolean).join(' · ') : 'No players paired yet',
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
        let text = `${b.label} · ${b.music === false ? 'bell only' : `${b.duration_minutes} min`}`;
        if (b.music === false) {
          state = now.minute > start ? 'done bell-only' : 'later bell-only';
          const nowMs = Date.parse(board.now);
          const at = new Date(nowMs - (nowMs % 60_000) + (start - now.minute) * 60_000).toISOString();
          text = now.minute > start ? `${b.label} · bell only · rang` : `${b.label} · bell only · ${untilText(at, nowMs)}`;
        } else if (now.minute >= end) {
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
        return h('li', { className: state }, h('span', { className: 'at' }, b.time), h('span', { className: 'state' }, h('span', { className: 'slot' }, b.music === false ? icon('bell') : null), text));
      }),
    );
  }

  const players = byId('today-players');
  players.replaceChildren(
    ...(board.devices.length ? board.devices.map((d) => playerRow(d, { compact: true })) : [h('li', { className: 'empty' }, h('a', { href: '#players' }, 'Pair your first player'))]),
  );

  const upNext = board.queue.filter((s) => !hiddenRequests.has(s.id)).slice(0, 5);
  byId('today-queue').replaceChildren(
    ...(upNext.length
      ? upNext.map((s) => requestRow(s))
      : [h('li', { className: 'empty' }, board.favourites_count ? 'Nobody has sent a song yet. A break will play random favourites.' : 'Nobody has sent a song yet.')]),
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
  byId('queue-sub').textContent = `${queue.length} queued · each break plays 2 songs`;
  byId('queue-list').replaceChildren(
    ...(queue.length
      ? queue.flatMap((s, i) => {
          const label = slotLabel(s.expected_break, board.timezone, board.now);
          const previous = i ? slotLabel(queue[i - 1].expected_break, board.timezone, board.now) : null;
          const next = queue[i + 1];
          const row = requestRow(s, { movable: true, first: label !== previous || i === 0, last: !next || slotLabel(next.expected_break, board.timezone, board.now) !== label });
          return label === previous ? [row] : [h('li', { className: i ? 'slot-title' : 'slot-title first' }, label), row];
        })
      : [h('li', { className: 'empty' }, board.favourites_count ? 'No requests. A break will play random favourites.' : 'No requests.')]),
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
            className: ['break-item', s.id === selectedBreak ? 'active' : '', s.enabled ? '' : 'off', s.music === false ? 'bell-only' : ''].join(' '),
            onclick: () => {
              selectedBreak = s.id;
              renderBreaks();
            },
            'data-testid': `break-${s.id}`,
          },
          h('span', { className: 'at' }, s.time),
          h('span', { className: 'what' }, s.label, h('small', {}, s.music === false ? icon('bell') : null, s.enabled ? `${s.music === false ? 'Bell only' : `${s.duration_minutes} min`} · ${describeDays(s.weekdays)}${s.bell_id ? ` · ${bellName(s.bell_id)}` : ''}` : 'Off', s.message ? '' : h('span', { className: 'warn' }, ' · no\u00a0announcement'))),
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
            h('span', {}, new Intl.DateTimeFormat(undefined, { weekday: 'short', month: '2-digit', day: '2-digit', year: 'numeric', timeZone: 'UTC' }).format(new Date(`${d.day}T00:00:00Z`))),
            h('span', {}, d.label),
            h('button', { className: 'icon-button', title: 'Remove day off', onclick: (event) => removeHoliday(d, event.currentTarget) }, '×'),
          ),
        )
      : [h('li', { className: 'empty' }, 'None yet.')]),
  );
}

const KIND_HINT = {
  music: 'Bell, announcement, then queued songs.',
  bell: 'Bell and announcement only. Songs stay queued.',
};

function toggleKind(form) {
  const bellOnly = form.kind.value === 'bell';
  form.querySelector('.length-field').hidden = bellOnly;
  form.querySelector('.kind-hint').textContent = bellOnly ? KIND_HINT.bell : KIND_HINT.music;
}

function renderBreakForm(schedule) {
  const value = schedule ?? { id: 'new', label: 'Break', time: '10:00', duration_minutes: 10, weekdays: [1, 2, 3, 4, 5], enabled: true, message: '', music: true, bell_id: '' };
  const form = byId('break-form');
  const voice = h('p', { className: 'note' });
  const preview = h('audio', { controls: false });
  form.replaceChildren(
    h('h2', {}, schedule ? `${value.label} at ${value.time}` : 'New break'),
    h(
      'div',
      { className: 'field', role: 'radiogroup', 'aria-label': 'Kind' },
      h('span', {}, 'Kind'),
      h(
        'div',
        { className: 'segmented' },
        h('label', {}, h('input', { type: 'radio', name: 'kind', value: 'music', checked: value.music !== false, 'data-testid': 'break-kind-music', onchange: () => toggleKind(form) }), h('span', {}, 'Break with music')),
        h('label', {}, h('input', { type: 'radio', name: 'kind', value: 'bell', checked: value.music === false, 'data-testid': 'break-kind-bell', onchange: () => toggleKind(form) }), h('span', {}, 'Bell only')),
      ),
      h('small', { className: 'muted kind-hint', 'aria-live': 'polite' }, value.music === false ? KIND_HINT.bell : KIND_HINT.music),
    ),
    h(
      'div',
      { className: 'row' },
      h('label', { className: 'field' }, h('span', {}, 'Starts at'), h('input', { className: 'input time-input', type: 'text', inputMode: 'numeric', pattern: '([01][0-9]|2[0-3]):[0-5][0-9]', title: '24-hour time, e.g. 15:00', maxLength: 5, placeholder: '15:00', autocomplete: 'off', name: 'time', value: value.time, required: true, 'data-testid': 'break-time' })),
      h('label', { className: 'field length-field' }, h('span', {}, 'Length (min)'), h('input', { className: 'input', type: 'number', name: 'duration_minutes', min: 1, max: 240, value: value.duration_minutes, 'data-testid': 'break-length' })),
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
      'div',
      { className: 'field' },
      h('span', { id: 'break-bell-label' }, 'Bell'),
      h(
        'div',
        { className: 'inline bell-pick' },
        h(
          'select',
          { className: 'select', id: 'break-bell', name: 'bell_id', 'aria-labelledby': 'break-bell-label', 'data-testid': 'break-bell' },
          [BUILT_IN_BELL, ...board.bells].map((b) => h('option', { value: b.id, selected: (value.bell_id || '') === b.id }, b.name)),
        ),
        h('button', { type: 'button', className: 'button quiet', onclick: (event) => playBell(event.currentTarget, form.bell_id.value) }, 'Play bell'),
      ),
      board.bells.length ? null : h('small', { className: 'muted' }, 'Add more bell sounds in Sound.'),
    ),
    h(
      'label',
      { className: 'field' },
      h('span', {}, `Announcement read after the bell, in ${voiceName(board.settings.voice)}`),
      h('textarea', { className: 'textarea', name: 'message', rows: 3, maxLength: 1000, value: value.message, placeholder: 'Giải lao 10 phút, mọi người đứng dậy vận động nhé.', 'data-testid': 'break-message' }),
    ),
    h(
      'div',
      { className: 'inline' },
      h('button', { type: 'button', className: 'button quiet', onclick: (event) => listen(event.currentTarget, form.message.value, voice, preview, board.settings.voice) }, 'Play announcement'),
      voice,
      preview,
    ),
    h('label', { className: 'check' }, h('input', { type: 'checkbox', name: 'enabled', checked: value.enabled }), h('span', {}, 'Active')),
    h(
      'div',
      { className: 'form-foot' },
      schedule ? h('button', { type: 'button', className: 'button danger', onclick: (event) => removeBreak(schedule, event.currentTarget) }, 'Delete break') : h('span'),
      h('button', { className: 'button', 'data-testid': 'break-save' }, 'Save'),
    ),
  );
  toggleKind(form);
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
          music: form.kind.value !== 'bell',
          bell_id: form.bell_id.value,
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

function markPlaying(button, audio) {
  const iconHost = button.querySelector('.icon');
  const original = iconHost ? iconHost.innerHTML : button.textContent;
  button.setAttribute('aria-pressed', 'true');
  button.classList.add('playing');
  if (iconHost) iconHost.replaceWith(icon('stop'));
  else button.textContent = 'Stop';
  const restore = () => {
    button.removeAttribute('aria-pressed');
    button.classList.remove('playing');
    const current = button.querySelector('.icon');
    if (current) current.innerHTML = original;
    else button.textContent = original;
    button.onclick = handler;
  };
  const handler = button.onclick;
  button.onclick = () => {
    audio.pause();
    restore();
  };
  audio.addEventListener('ended', restore, { once: true });
  audio.addEventListener('emptied', restore, { once: true });
}

async function listen(button, text, line, audio, voiceId) {
  if (!audio.paused) audio.pause();
  if (!text.trim()) {
    line.className = 'note bad';
    line.textContent = 'Write an announcement first.';
    return;
  }
  button.disabled = true;
  button.classList.add('busy');
  line.className = 'note';
  line.textContent = 'Preparing a sample… this can take up to a minute';
  try {
    const response = await fetch(`/api/admin/speech?text=${encodeURIComponent(text)}&voice=${encodeURIComponent(voiceId ?? '')}`);
    if (!response.ok) throw new Error((await response.json().catch(() => ({}))).detail ?? 'The voice server failed');
    audio.src = URL.createObjectURL(await response.blob());
    await audio.play();
    markPlaying(button, audio);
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
  const paired = board.devices.filter((d) => d.paired);
  const online = paired.filter((d) => d.online).length;
  const waiting = board.devices.length - paired.length;
  const offline = paired.length - online;
  const sub = byId('players-sub');
  sub.className = offline ? 'note warn' : 'muted';
  sub.textContent = offline
    ? `${offline} offline. ${offline > 1 ? 'They' : 'It'} still ring${offline > 1 ? '' : 's'} on the saved schedule but won't get new songs until the app is back online.`
    : board.devices.length
    ? [online ? `${online} online` : null, paired.length - online ? `${paired.length - online} offline` : null, waiting ? `${waiting} waiting to pair` : null].filter(Boolean).join(' · ')
    : 'Add a player, then type its code in the Break Bell app on that computer.';
  byId('players').replaceChildren(...board.devices.map((d) => playerRow(d, { compact: false })));
  renderSound();
}

function voiceName(id) {
  if (!id) return 'the server default voice';
  return (Array.isArray(voices) && voices.find((v) => v.id === id)?.name) || id;
}

function renderSound() {
  const volume = byId('volume');
  if (document.activeElement !== volume) volume.value = board.settings.volume;
  byId('volume-out').textContent = `${Math.round(Number(volume.value) * 100)}%`;
  const count = board.bells.length + 1;
  byId('sound-conclusion').replaceChildren(h('span', { className: 'pen' }, `${count} bell${count === 1 ? '' : 's'}`), ', one voice');
  const withMessage = board.schedules.filter((s) => s.message).length;
  byId('sound-sub').textContent = 'Each break picks its bell in Breaks · same on every player';
  const announced = withMessage ? `${withMessage} of ${board.schedules.length} breaks have an announcement.` : 'No break has an announcement yet.';
  byId('voice-now').replaceChildren('Announcements and notes are read in ', h('span', { className: 'pen' }, voiceName(board.settings.voice)), `. ${announced}`);
  renderBell();
  renderVoices();
}

function renderNav() {
  const offline = board.devices.filter((d) => d.paired && !d.online).length;
  byId('nav-queue').textContent = board.queue.length || '';
  const players = byId('nav-players');
  players.textContent = offline ? `${offline} offline` : board.devices.length || '';
  players.title = offline ? `${offline} offline` : '';
  players.setAttribute('aria-label', offline ? `${offline} offline` : `${board.devices.length} players`);
  players.className = offline ? 'count warn' : 'count';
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

const MAX_BELL_BYTES = 2 * 1024 * 1024;

function bellState(text, tone = '') {
  const state = byId('bell-state');
  state.className = tone ? `note ${tone}` : 'note';
  state.textContent = text;
}

const BUILT_IN_BELL = { id: '', name: 'Built-in bell' };

const bellName = (id) => (board.bells.find((b) => b.id === id) ?? BUILT_IN_BELL).name;

const bellUsers = (id) => board.schedules.filter((s) => (s.bell_id || '') === id).map((s) => s.label);

function bellUse(id) {
  const users = bellUsers(id);
  const rings = users.length ? `Rings at ${users.join(', ')}` : 'Not used by any break';
  return id ? rings : `${rings} · takes over when a bell is deleted`;
}

function bellRow(bell) {
  const builtIn = !bell.id;
  return h(
    'li',
    { className: 'voice bell', 'data-testid': builtIn ? 'bell-built-in' : `bell-${bell.id}` },
    h(
      'div',
      { className: 'voice-pick bell-now' },
      h('span', { className: 'plus' }, icon('bell')),
      h('span', { className: 'bell-text' }, h('span', { className: 'voice-name' }, bell.name), h('small', { className: 'muted' }, bellUse(bell.id))),
    ),
    h(
      'button',
      {
        type: 'button',
        className: 'button quiet bell-apply',
        title: `Use ${bell.name} for every break`,
        'aria-label': `Use ${bell.name} for every break`,
        'data-testid': `bell-apply-${bell.id || 'built-in'}`,
        onclick: (event) => applyBellToAll(bell, event.currentTarget),
      },
      'Use for all breaks',
    ),
    h('button', { type: 'button', className: 'icon-button', title: `Play ${bell.name}`, 'aria-label': `Play ${bell.name}`, onclick: (event) => playBell(event.currentTarget, bell.id) }, icon('play')),
    builtIn ? h('span') : h('button', { type: 'button', className: 'icon-button', title: `Delete ${bell.name}`, 'aria-label': `Delete ${bell.name}`, onclick: (event) => removeBell(bell, event.currentTarget) }, icon('close')),
  );
}

function applyBellToAll(bell, button) {
  const count = board.schedules.length;
  if (!count) {
    toast('No breaks yet. Add one in Breaks first.');
    return;
  }
  void mutate(() => api('/api/admin/schedules/bell', { method: 'PUT', body: { bell_id: bell.id } }), `All ${count} break${count === 1 ? '' : 's'} now ring ${bell.name}`, button);
}

function renderBell() {
  const file = h('input', { type: 'file', accept: 'audio/*', className: 'visually-hidden', id: 'bell-file', 'data-testid': 'bell-file', onchange: () => uploadBell(file, pick) });
  const pick = h(
    'label',
    { className: 'voice-pick', htmlFor: 'bell-file' },
    h('span', { className: 'plus' }, icon('upload')),
    h('span', {}, 'Add a bell sound'),
    h('span', { className: 'tag hint' }, 'MP3, WAV or M4A · up to 2 MB'),
  );
  byId('bell').replaceChildren(...[BUILT_IN_BELL, ...board.bells].map(bellRow), h('li', { className: 'voice add' }, file, pick));
}

async function playBell(button, id) {
  const audio = byId('bell-audio');
  if (!audio.paused) audio.pause();
  audio.src = id ? `/api/admin/bells/${encodeURIComponent(id)}` : '/bell.wav';
  try {
    await busy(button, () => audio.play());
    markPlaying(button, audio);
  } catch (error) {
    bellState(`Can't play the bell: ${error.message}`, 'bad');
  }
}

async function uploadBell(input, label) {
  const chosen = input.files[0];
  if (!chosen) return;
  if (chosen.size > MAX_BELL_BYTES) {
    bellState(`${chosen.name} is larger than 2 MB. Trim it to a few seconds and try again.`, 'bad');
    return;
  }
  const body = new FormData();
  body.append('file', chosen);
  bellState(`Uploading ${chosen.name}…`);
  label.classList.add('busy');
  try {
    const saved = await api('/api/admin/bells', { method: 'POST', body });
    await refresh();
    bellState(`Added ${saved.name}. Pick it for a break in Breaks.`, 'ok');
  } catch (error) {
    bellState(error.message, 'bad');
  } finally {
    label.classList.remove('busy');
  }
}

async function removeBell(bell, button) {
  const users = bellUsers(bell.id);
  const note = users.length ? ` ${users.join(', ')} will ring the built-in bell.` : '';
  if (!confirm(`Delete “${bell.name}”?${note}`)) return;
  await mutate(() => api(`/api/admin/bells/${encodeURIComponent(bell.id)}`, { method: 'DELETE' }), `Deleted ${bell.name}`, button);
  bellState('');
}

async function loadVoices() {
  try {
    voices = (await api('/api/admin/voices')).voices;
  } catch (error) {
    voices = { error: error.message };
  }
  if (board) renderSound();
}

function sampleLine() {
  return board.schedules.find((s) => s.message)?.message || SAMPLE_LINE;
}

function voiceRow(voice) {
  const chosen = (board.settings.voice || '') === voice.id;
  return h(
    'li',
    { className: chosen ? 'voice chosen' : 'voice', 'data-testid': `voice-${voice.id || 'default'}` },
    h(
      'button',
      { type: 'button', className: 'voice-pick', 'aria-pressed': String(chosen), onclick: (event) => chooseVoice(voice, event.currentTarget) },
      h('span', { className: 'radio' }),
      h('span', { className: 'voice-name' }, voice.name),
      voice.custom ? h('span', { className: 'tag' }, 'Uploaded') : null,
    ),
    h('button', { type: 'button', className: 'icon-button', title: `Play ${voice.name}`, 'aria-label': `Play ${voice.name}`, onclick: (event) => listen(event.currentTarget, sampleLine(), byId('voice-state'), byId('voice-audio'), voice.id) }, icon('play')),
    voice.custom ? h('button', { type: 'button', className: 'icon-button', title: `Delete ${voice.name}`, 'aria-label': `Delete ${voice.name}`, onclick: (event) => removeVoice(voice, event.currentTarget) }, icon('close')) : h('span'),
  );
}

function addVoiceRow() {
  const open = byId('voices').dataset.adding === '1';
  if (!open) {
    return h(
      'li',
      { className: 'voice add' },
      h('button', { type: 'button', className: 'voice-pick', 'data-testid': 'voice-add-open', onclick: () => { byId('voices').dataset.adding = '1'; renderVoices(); byId('voice-name')?.focus(); } }, h('span', { className: 'plus' }, icon('plus')), h('span', {}, 'Add a voice from a recording')),
    );
  }
  const fileLabel = h('span', { className: 'file-name' }, 'No recording chosen');
  const file = h('input', { type: 'file', name: 'file', accept: 'audio/*', className: 'visually-hidden', id: 'voice-file', 'data-testid': 'voice-file', onchange: () => {
      fileLabel.textContent = file.files[0]?.name ?? 'No recording chosen';
      byId('voice-file-error').textContent = '';
    } });
  const form = h(
    'form',
    { className: 'voice-form', noValidate: true, 'data-testid': 'voice-upload', onsubmit: (event) => uploadVoice(event) },
    h('h3', { className: 'voice-form-title' }, 'New voice'),
    h('label', { className: 'field' }, h('span', {}, 'Voice name'), h('input', { className: 'input', name: 'name', id: 'voice-name', maxLength: 60, required: true, placeholder: 'e.g. Chị Lan', 'data-testid': 'voice-name' })),
    h(
      'div',
      { className: 'field' },
      h('span', {}, 'Recording'),
      h('div', { className: 'file-pick' }, file, h('label', { className: 'button quiet', htmlFor: 'voice-file' }, 'Choose file'), fileLabel),
      h('p', { className: 'muted small' }, '5–15 seconds of one person speaking clearly, no music. wav, mp3 or m4a.'),
      h('p', { className: 'note bad', id: 'voice-file-error', role: 'alert' }),
    ),
    h(
      'div',
      { className: 'inline' },
      h('button', { className: 'button', 'data-testid': 'voice-add' }, 'Add voice'),
      h('button', { type: 'button', className: 'button subtle', onclick: () => { delete byId('voices').dataset.adding; renderVoices(); } }, 'Cancel'),
    ),
  );
  return h('li', { className: 'voice adding' }, form);
}

function renderVoices() {
  const list = byId('voices');
  const state = byId('voice-state');
  if (!voices) {
    list.replaceChildren(h('li', { className: 'empty' }, 'Loading voices…'));
    return;
  }
  if (voices.error) {
    list.replaceChildren(h('li', { className: 'empty bad' }, `Can't reach the voice server: ${voices.error}`));
    return;
  }
  if (state.dataset.sticky !== '1') state.textContent = '';
  const ids = new Set(voices.map((v) => v.id));
  const rows = [{ id: '', name: 'Server default voice', custom: false }, ...voices.filter((v) => v.id)];
  if (board.settings.voice && !ids.has(board.settings.voice)) rows.push({ id: board.settings.voice, name: board.settings.voice, custom: false });
  const keep = list.dataset.adding === '1' ? list.querySelector('.voice.adding') : null;
  list.replaceChildren(...rows.map(voiceRow), keep ?? addVoiceRow());
}

async function saveSettings(patch, button, message) {
  await mutate(() => api('/api/admin/settings', { method: 'PUT', body: { volume: board.settings.volume, voice: board.settings.voice, ...patch } }), message, button);
}

function chooseVoice(voice, button) {
  if ((board.settings.voice || '') === voice.id) return;
  void saveSettings({ voice: voice.id }, button, `Announcements now use ${voice.name}`);
}

function uploadVoice(event) {
  event.preventDefault();
  const form = event.currentTarget;
  if (!form.file.files.length) {
    byId('voice-file-error').textContent = 'Choose a recording first.';
    return;
  }
  const body = new FormData(form);
  const state = byId('voice-state');
  state.className = 'note';
  state.textContent = 'Learning the voice… this takes up to a minute';
  void busy(submitter(event), async () => {
    try {
      const voice = await api('/api/admin/voices', { method: 'POST', body });
      delete byId('voices').dataset.adding;
      await api('/api/admin/settings', { method: 'PUT', body: { volume: board.settings.volume, voice: voice.id } });
      state.className = 'note ok';
      state.textContent = `Added ${voice.name}. Announcements now use this voice.`;
      state.dataset.sticky = '1';
      setTimeout(() => delete state.dataset.sticky, 8000);
      await loadVoices();
      await refresh();
    } catch (error) {
      state.className = 'note bad';
      state.textContent = error.message;
    }
  });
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
  const volume = byId('volume');
  volume.addEventListener('input', () => (byId('volume-out').textContent = `${Math.round(Number(volume.value) * 100)}%`));
  volume.addEventListener('change', () => void saveSettings({ volume: Number(volume.value) }, null, `Volume set to ${Math.round(Number(volume.value) * 100)}%`));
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
