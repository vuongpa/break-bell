import { api, byId, clock, dayLabel, h, longDate, songRow, untilText, slotLabel } from '/common.js';

const MINE_KEY = 'break-bell:mine';
const NAME_KEY = 'break-bell:name';
const VISIBLE_SLOTS = 4;

const mine = new Set(JSON.parse(localStorage.getItem(MINE_KEY) ?? '[]'));
let board = null;

function remember(id) {
  mine.add(id);
  localStorage.setItem(MINE_KEY, JSON.stringify([...mine].slice(-50)));
}

function renderHeader() {
  const tz = board.timezone;
  byId('today').textContent = longDate(board.now, tz);
  const headline = byId('headline');
  const sub = byId('sub');
  headline.className = 'headline';
  if (board.on_now) {
    const ends = new Date(Date.parse(board.on_now.starts_at) + board.on_now.schedule.duration_minutes * 60_000).toISOString();
    headline.classList.add('on');
    headline.replaceChildren('Break is on until ', h('span', { className: 'time' }, clock(ends, tz)));
    sub.replaceChildren(
      board.on_now.now_playing ? h('span', { className: 'playing' }, `Playing ${board.on_now.now_playing}`) : 'Stretch your legs',
    );
    return;
  }
  if (!board.next_break) {
    headline.textContent = 'No breaks scheduled';
    sub.textContent = 'You can still send a song. It plays at the next break.';
    return;
  }
  const next = board.next_break;
  headline.replaceChildren('Next break at ', h('span', { className: 'time' }, clock(next.starts_at, tz)));
  const day = dayLabel(next.starts_at, tz, board.now);
  const waiting = board.queue.length
    ? `${board.queue.length} song${board.queue.length === 1 ? '' : 's'} waiting`
    : board.favourites_count
      ? 'random pick from favourites'
      : '0 songs waiting';
  sub.textContent = [day === 'today' ? untilText(next.starts_at) : day, `${next.schedule.duration_minutes}-min break`, waiting].join(' · ');
}

function renderQueue() {
  const tz = board.timezone;
  byId('queue-count').textContent = board.queue.length ? `${board.queue.length}` : '';
  const container = byId('queue');
  if (board.queue.length === 0) {
    container.replaceChildren(
      h(
        'p',
        { className: 'empty' },
        board.favourites_count ? 'Nothing queued yet. Be the first — or a random favourite plays.' : 'Nothing queued yet. Be the first.',
      ),
    );
    return;
  }
  const slots = [];
  for (const song of board.queue) {
    const label = slotLabel(song.expected_break, tz, board.now);
    if (slots.at(-1)?.label !== label) slots.push({ label, songs: [] });
    slots.at(-1).songs.push(song);
  }
  const shown = slots.slice(0, VISIBLE_SLOTS);
  const hidden = slots.slice(VISIBLE_SLOTS).reduce((sum, slot) => sum + slot.songs.length, 0);
  container.replaceChildren(
    ...shown.map((slot, index) =>
      h(
        'div',
        { className: 'slot' },
        h('h3', { className: index === 0 ? 'slot-title first' : 'slot-title' }, slot.label),
        h('ol', { className: 'list' }, slot.songs.map((song) => songRow(song, { mine: mine.has(song.id) }))),
      ),
    ),
    ...(hidden ? [h('p', { className: 'empty' }, `+${hidden} more after that`)] : []),
  );
}

function renderRecent() {
  const recent = board.recent.slice(0, 4);
  byId('recent-section').hidden = recent.length === 0;
  byId('recent').replaceChildren(
    ...recent.map((song) => songRow({ ...song, dedication: '' }, { meta: `${clock(song.played_at, board.timezone)} ${dayLabel(song.played_at, board.timezone, board.now)}` })),
  );
}

function slotOption(slot) {
  const tz = board.timezone;
  const day = dayLabel(slot.starts_at, tz, board.now);
  const date = new Intl.DateTimeFormat('en-GB', { timeZone: tz, weekday: 'short', day: 'numeric', month: 'short' }).format(new Date(slot.starts_at));
  const when = day === 'today' || day === 'tomorrow' ? `${day[0].toUpperCase()}${day.slice(1)}, ${date}` : date;
  return h('option', { value: slot.break_id }, `${when} · ${clock(slot.starts_at, tz)} · ${slot.schedule.label}`);
}

function renderSlots() {
  const select = byId('slot');
  const chosen = select.value;
  const slots = board.slots ?? [];
  byId('slot-field').hidden = slots.length === 0;
  select.replaceChildren(h('option', { value: '' }, 'Next available break'), ...slots.map(slotOption));
  const stillOpen = slots.some((slot) => slot.break_id === chosen);
  select.value = stillOpen ? chosen : '';
  if (chosen && !stillOpen) {
    const result = byId('result');
    result.className = 'note bad';
    result.textContent = 'That break is over. Pick another one, or leave it on the next available break.';
  }
}

async function refresh() {
  board = await api('/api/board');
  renderHeader();
  renderSlots();
  renderQueue();
  renderRecent();
}

function confirmation(request) {
  const slot = board.queue.find((song) => song.id === request.id)?.expected_break;
  return slot
    ? `Got it. “${request.title}” plays at ${slotLabel(slot, board.timezone, board.now)}.`
    : `Got it. “${request.title}” is in the queue.`;
}

function setupForm() {
  const form = byId('request-form');
  const result = byId('result');
  const send = byId('send');
  form.requester.value = localStorage.getItem(NAME_KEY) ?? '';
  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    if (!form.link.value.trim() || !form.requester.value.trim()) {
      result.className = 'note bad';
      result.textContent = !form.link.value.trim() ? 'Paste a YouTube link first.' : 'Add your name so people know who sent it.';
      return;
    }
    send.disabled = true;
    send.textContent = 'Checking link…';
    result.textContent = '';
    try {
      const request = await api('/api/orders', {
        method: 'POST',
        body: { link: form.link.value, requester: form.requester.value, dedication: form.dedication.value, break_id: form.break_id.value },
      });
      localStorage.setItem(NAME_KEY, form.requester.value.trim());
      remember(request.id);
      await refresh();
      result.className = 'note pen sent';
      result.textContent = confirmation(request);
      document.querySelector('.song.mine:last-of-type')?.scrollIntoView({ behavior: 'smooth', block: 'center' });
      form.link.value = '';
      form.dedication.value = '';
      form.break_id.value = '';
    } catch (error) {
      result.className = 'note bad';
      result.textContent = error.message;
    } finally {
      send.disabled = false;
      send.textContent = 'Send song';
    }
  });
}

setupForm();
await refresh();
setInterval(() => void refresh().catch(() => undefined), 20_000);
