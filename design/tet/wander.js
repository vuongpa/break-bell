import { h } from '/common.js';

const DANCERS = ["goat", "lion", "ongdia", "chung", "lixi"];
const SHOUT = 'BẠN BỎ TÔI RA,\nBỎ RA!!!!!';
const SULK_MS = 2000;
const FLEE_SPEED = 420;

function between(min, max) {
  return min + Math.random() * (max - min);
}

function clamp(value, min, max) {
  return Math.min(Math.max(value, min), max);
}

function spot(dancer) {
  return {
    x: between(0, document.documentElement.clientWidth - dancer.offsetWidth),
    y: between(0, window.innerHeight - dancer.offsetHeight),
  };
}

function position({ x, y }) {
  return `${x}px ${y}px`;
}

function here(dancer) {
  const [x, y] = getComputedStyle(dancer).translate.split(' ').map(parseFloat);
  return { x: x || 0, y: y || 0 };
}

function shuffle(list) {
  return list
    .map((item) => [Math.random(), item])
    .sort(([a], [b]) => a - b)
    .map(([, item]) => item);
}

function dealer(actions) {
  let deck = [];
  return (current) => {
    if (!deck.length) deck = shuffle(actions);
    const next = deck.findIndex((action) => action !== current);
    return deck.splice(Math.max(next, 0), 1)[0];
  };
}

function shout(dancer) {
  const bubble = h('p', { className: 'shout', 'data-testid': 'shout', role: 'status' }, SHOUT);
  document.body.append(bubble);
  const box = dancer.getBoundingClientRect();
  const left = clamp(box.x + box.width / 2 - bubble.offsetWidth / 2, 4, document.documentElement.clientWidth - bubble.offsetWidth - 4);
  const above = box.y - bubble.offsetHeight + 12;
  const below = above < 4;
  bubble.classList.toggle('below', below);
  bubble.style.translate = position({ x: left, y: below ? box.bottom - 12 : above });
  return bubble;
}

function join({ calm, angry, id, turns }) {
  const figure = h('img', { src: calm, alt: '', draggable: false });
  const dancer = h('div', { className: 'dancer', 'data-testid': id }, figure);
  let rest;
  let run;
  let sulking = false;

  function wander(speed) {
    const from = here(dancer);
    const to = spot(dancer);
    dancer.style.scale = turns && to.x < from.x ? '-1 1' : '1 1';
    dancer.style.translate = position(to);
    dancer.classList.add('running');
    const duration = (Math.hypot(to.x - from.x, to.y - from.y) / speed) * 1000;
    run = dancer.animate({ translate: [position(from), position(to)] }, { duration, easing: 'ease-in-out' });
    run.onfinish = () => {
      dancer.classList.remove('running');
      rest = setTimeout(() => wander(between(60, 170)), between(600, 3000));
    };
  }

  function sulk() {
    if (sulking) return;
    sulking = true;
    clearTimeout(rest);
    const stop = here(dancer);
    run.cancel();
    dancer.classList.remove('running');
    dancer.style.translate = position(stop);
    dancer.style.scale = '1 1';
    if (angry) figure.src = angry;
    dancer.classList.toggle('sulking', !angry);
    const bubble = shout(dancer);
    setTimeout(() => {
      bubble.remove();
      if (angry) figure.src = calm;
      dancer.classList.remove('sulking');
      sulking = false;
      wander(FLEE_SPEED);
    }, SULK_MS);
  }

  dancer.addEventListener('pointerenter', sulk);
  dancer.addEventListener('pointerdown', sulk);
  if (angry) new Image().src = angry;
  document.body.append(dancer);
  dancer.style.translate = position(spot(dancer));
  wander(between(60, 170));
  return dancer;
}

function perform(id, moves, deal) {
  const url = (action) => `/tet/staff/${id}-${action}.webp`;
  const pause = () => (window.innerWidth < 720 ? between(20000, 45000) : between(8000, 20000));
  let action = deal();
  const dancer = join({ calm: url(action), id: 'dancer-staff', turns: false });
  dancer.dataset.move = moves[action];
  dancer.firstChild.style.animationDelay = `-${between(0, 2)}s`;

  function change() {
    if (document.hidden || dancer.classList.contains('sulking')) {
      setTimeout(change, pause());
      return;
    }
    action = deal(action);
    const image = new Image();
    image.onload = () => {
      dancer.firstChild.src = image.src;
      dancer.dataset.move = moves[action];
      setTimeout(change, pause());
    };
    image.onerror = () => setTimeout(change, pause());
    image.src = url(action);
  }

  setTimeout(change, pause());
}

async function joinStaff() {
  const response = await fetch('/tet/staff/index.json');
  if (!response.ok) return;
  const { staff, moves } = await response.json();
  const deal = dealer(Object.keys(moves));
  staff.forEach((id) => perform(id, moves, deal));
}

if (!window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
  void document.fonts.load('24px Bangers', SHOUT);
  DANCERS.forEach((name) =>
    join({ calm: `/tet/dance-${name}.webp`, angry: `/tet/dance-${name}-angry.webp`, id: `dancer-${name}`, turns: true }),
  );
  void joinStaff();
}
