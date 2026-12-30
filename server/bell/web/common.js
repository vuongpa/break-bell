export function h(tag, attributes = {}, ...children) {
  const element = document.createElement(tag);
  for (const [name, value] of Object.entries(attributes)) {
    if (value === undefined || value === null || value === false) continue;
    if (name.startsWith('on') && typeof value === 'function') element.addEventListener(name.slice(2), value);
    else if (name in element && !name.startsWith('data')) element[name] = value;
    else element.setAttribute(name, value === true ? '' : String(value));
  }
  for (const child of children.flat()) {
    if (child !== null && child !== undefined && child !== false) element.append(child);
  }
  return element;
}

export function byId(id) {
  return document.getElementById(id);
}

let inflight = 0;

function track(delta) {
  inflight += delta;
  document.documentElement.classList.toggle('loading', inflight > 0);
}

export async function busy(button, work) {
  if (!button) return work();
  button.disabled = true;
  button.classList.add('busy');
  button.setAttribute('aria-busy', 'true');
  try {
    return await work();
  } finally {
    button.disabled = false;
    button.classList.remove('busy');
    button.removeAttribute('aria-busy');
  }
}

export async function api(path, options = {}) {
  const form = options.body instanceof FormData;
  track(1);
  let response;
  try {
    response = await fetch(path, {
      ...options,
      headers: form ? options.headers : { 'Content-Type': 'application/json', ...(options.headers ?? {}) },
      body: options.body === undefined || form ? options.body : JSON.stringify(options.body),
    });
  } finally {
    track(-1);
  }
  const body = response.headers.get('content-type')?.includes('json') ? await response.json() : null;
  if (!response.ok) {
    const detail = Array.isArray(body?.detail) ? 'Please check the form' : body?.detail;
    throw Object.assign(new Error(detail ?? `Request failed (${response.status})`), { status: response.status });
  }
  return body;
}

function zoned(iso, timeZone, options) {
  return new Intl.DateTimeFormat('en-GB', { timeZone, ...options }).format(new Date(iso));
}

export function clock(iso, timeZone) {
  return zoned(iso, timeZone, { hour: '2-digit', minute: '2-digit', hourCycle: 'h23' });
}

function dayKey(iso, timeZone) {
  return zoned(iso, timeZone, { year: 'numeric', month: '2-digit', day: '2-digit' });
}

export function dayLabel(iso, timeZone, now = new Date().toISOString()) {
  const target = dayKey(iso, timeZone);
  if (target === dayKey(now, timeZone)) return 'today';
  if (target === dayKey(new Date(Date.parse(now) + 86_400_000).toISOString(), timeZone)) return 'tomorrow';
  return new Intl.DateTimeFormat('en-US', { timeZone, weekday: 'long' }).format(new Date(iso));
}

export function longDate(iso, timeZone) {
  return new Intl.DateTimeFormat('en-US', { timeZone, weekday: 'long', month: 'short', day: 'numeric' }).format(new Date(iso));
}

export function untilText(iso, now = Date.now()) {
  const minutes = Math.max(0, Math.round((Date.parse(iso) - now) / 60_000));
  if (minutes < 1) return 'any moment now';
  if (minutes < 60) return `in ${minutes} min`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `in ${hours} h ${minutes % 60} min`;
  const days = Math.floor(hours / 24);
  return `in ${days} day${days > 1 ? 's' : ''}`;
}

export function agoText(iso, now = Date.now()) {
  const seconds = Math.max(0, Math.round((now - Date.parse(iso)) / 1000));
  if (seconds < 60) return `${seconds} s ago`;
  const minutes = Math.round(seconds / 60);
  if (minutes < 60) return `${minutes} min ago`;
  const hours = Math.round(minutes / 60);
  if (hours < 48) return `${hours} h ago`;
  return `${Math.round(hours / 24)} days ago`;
}

export function slotLabel(expected, tz, now) {
  if (!expected) return 'Later';
  return `${clock(expected.starts_at, tz)} ${dayLabel(expected.starts_at, tz, now)}`;
}

export function thumbnail(videoId) {
  return `https://i.ytimg.com/vi/${videoId}/mqdefault.jpg`;
}

function pickedNote(song) {
  if (!song.target || !song.expected_break) return '';
  if (song.expected_break.break_id === song.target) return ' · picked for this break';
  return song.slot && song.slot !== song.target ? ' · moved by an admin' : ' · its break is gone, moved to the next one';
}

export function songRow(song, { mine = false, actions = null, meta = null } = {}) {
  return h(
    'li',
    { className: mine ? 'song mine' : 'song', 'data-testid': `song-${song.video_id}` },
    h('img', { className: 'thumb', src: thumbnail(song.video_id), alt: '', loading: 'lazy' }),
    h(
      'div',
      { className: 'song-body' },
      h('a', { className: 'song-title', href: `https://www.youtube.com/watch?v=${song.video_id}`, target: '_blank', rel: 'noreferrer', title: song.title }, song.title),
      song.dedication ? h('p', { className: 'hand' }, `“${song.dedication}”`) : null,
      h('p', { className: 'song-by' }, mine ? `${song.requester} · you` : song.requester, pickedNote(song), meta ? ` · ${meta}` : ''),
    ),
    actions ?? h('span'),
  );
}
