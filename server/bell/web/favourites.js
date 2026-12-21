import { api, byId, h, thumbnail } from '/common.js';

const NAME_KEY = 'break-bell:name';

let favourites = [];

function row(favourite) {
  return h(
    'li',
    { className: 'song', 'data-testid': `favourite-${favourite.video_id}` },
    h('img', { className: 'thumb', src: thumbnail(favourite.video_id), alt: '', loading: 'lazy' }),
    h(
      'div',
      { className: 'song-body' },
      h(
        'a',
        { className: 'song-title', href: `https://www.youtube.com/watch?v=${favourite.video_id}`, target: '_blank', rel: 'noreferrer', title: favourite.title },
        favourite.title,
      ),
      h('p', { className: 'song-by' }, favourite.added_by ? `Added by ${favourite.added_by}` : 'Saved by the office'),
    ),
    h(
      'button',
      {
        className: 'icon-button',
        type: 'button',
        title: 'Remove from favourites',
        'aria-label': `Remove ${favourite.title}`,
        'data-testid': `remove-favourite-${favourite.video_id}`,
        onclick: (event) => void remove(favourite, event.currentTarget),
      },
      '×',
    ),
  );
}

function render() {
  byId('count').textContent = favourites.length ? `${favourites.length}` : '';
  const list = byId('favourites');
  if (favourites.length === 0) {
    list.replaceChildren(h('li', { className: 'empty' }, 'No favourites yet. Add a song the office can fall back on.'));
    return;
  }
  list.replaceChildren(...favourites.map(row));
}

async function refresh() {
  const body = await api('/api/favourites');
  favourites = body.favourites;
  render();
}

async function remove(favourite, button) {
  const note = byId('list-note');
  button.disabled = true;
  try {
    await api(`/api/favourites/${favourite.video_id}`, { method: 'DELETE' });
    await refresh();
    note.className = 'note';
    note.textContent = `Removed “${favourite.title}”.`;
  } catch (error) {
    button.disabled = false;
    note.className = 'note bad';
    note.textContent = error.message;
  }
}

function setupForm() {
  const form = byId('favourite-form');
  const result = byId('result');
  const send = byId('send');
  form.requester.value = localStorage.getItem(NAME_KEY) ?? '';
  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    const note = byId('list-note');
    note.textContent = '';
    if (!form.link.value.trim()) {
      result.className = 'note bad';
      result.textContent = 'Paste a YouTube link first.';
      return;
    }
    send.disabled = true;
    send.textContent = 'Checking link…';
    result.textContent = '';
    try {
      const favourite = await api('/api/favourites', {
        method: 'POST',
        body: { link: form.link.value, requester: form.requester.value },
      });
      if (form.requester.value.trim()) localStorage.setItem(NAME_KEY, form.requester.value.trim());
      await refresh();
      result.className = 'note ok';
      result.textContent = `Added “${favourite.title}” to favourites.`;
      form.link.value = '';
    } catch (error) {
      result.className = 'note bad';
      result.textContent = error.message;
    } finally {
      send.disabled = false;
      send.textContent = 'Add to favourites';
    }
  });
}

setupForm();
await refresh();
