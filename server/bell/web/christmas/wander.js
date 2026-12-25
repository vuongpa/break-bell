import { h } from '/common.js';

const DANCERS = ['santa', 'reindeer', 'snowman', 'gingerbread', 'tree'];

function between(min, max) {
  return min + Math.random() * (max - min);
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

async function wander(dancer, from) {
  const to = spot(dancer);
  dancer.style.scale = to.x < from.x ? '-1 1' : '1 1';
  dancer.style.translate = position(to);
  dancer.classList.add('running');
  const distance = Math.hypot(to.x - from.x, to.y - from.y);
  await dancer.animate({ translate: [position(from), position(to)] }, { duration: (distance / between(60, 170)) * 1000, easing: 'ease-in-out' }).finished;
  dancer.classList.remove('running');
  setTimeout(() => void wander(dancer, to), between(600, 3000));
}

function join(name) {
  const dancer = h('img', { className: 'dancer', src: `/christmas/dance-${name}.webp`, alt: '', 'data-testid': `dancer-${name}` });
  document.body.append(dancer);
  const start = spot(dancer);
  dancer.style.translate = position(start);
  void wander(dancer, start);
}

if (!window.matchMedia('(prefers-reduced-motion: reduce)').matches) DANCERS.forEach(join);
