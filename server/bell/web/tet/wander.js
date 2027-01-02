import { h } from '/common.js';

const DANCERS = ["goat", "lion", "ongdia", "chung", "lixi"];
const SHOUT = 'BẠN BỎ TÔI RA,\nBỎ RA!!!!!';
const SULK_MS = 2000;
const FLEE_SPEED = 420;
const MEET_SPEED = 240;
const MEET_SECONDS = 2.5;
const FRAMES = 4;
const GAP = 12;
const ROOM = 220;
const STAFF_KEY = 'tet-staff';

function between(min, max) {
  return min + Math.random() * (max - min);
}

function clamp(value, min, max) {
  return Math.min(Math.max(value, min), max);
}

function lane(side) {
  const form = document.querySelector('form').getBoundingClientRect();
  return side ? { from: form.right + GAP, to: document.documentElement.clientWidth } : { from: 0, to: form.left - GAP };
}

function roomy() {
  const { from, to } = lane(0);
  return to - from >= ROOM;
}

function staffOn() {
  return localStorage.getItem(STAFF_KEY) === 'on';
}

function spot(dancer, side) {
  const { from, to } = lane(side);
  return {
    x: between(from, Math.max(to - dancer.offsetWidth, from)),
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

function load(url) {
  const image = new Image();
  image.src = url;
  return image.decode();
}

function shout(dancer, side) {
  const bubble = h('p', { className: 'shout', 'data-testid': 'shout', role: 'status' }, SHOUT);
  document.body.append(bubble);
  const box = dancer.getBoundingClientRect();
  const { from, to } = lane(side);
  const left = clamp(box.x + box.width / 2 - bubble.offsetWidth / 2, from + 4, to - bubble.offsetWidth - 4);
  const above = box.y - bubble.offsetHeight + 12;
  const below = above < 4;
  bubble.classList.toggle('below', below);
  bubble.style.translate = position({ x: left, y: below ? box.bottom - 12 : above });
  return bubble;
}

function join({ calm, angry, id, turns, side, staff = false }) {
  const figure = h('img', { src: calm, alt: '', draggable: false });
  const element = h('div', { className: 'dancer', 'data-testid': id }, figure);
  const actor = { element, figure, turns, side, staff, pace: null, busy: null, sulking: false };
  let rest;
  let run;

  actor.face = (left) => {
    element.style.scale = left ? '-1 1' : '1 1';
  };

  actor.halt = () => {
    clearTimeout(rest);
    const at = here(element);
    run?.cancel();
    element.classList.remove('running');
    element.style.translate = position(at);
    return at;
  };

  actor.glide = (from, to, duration, easing) => {
    element.style.translate = position(to);
    run = element.animate({ translate: [position(from), position(to)] }, { duration, easing });
    return run.finished;
  };

  actor.walk = (to, speed) => {
    const from = actor.halt();
    actor.face(actor.turns && to.x < from.x);
    element.classList.add('running');
    const duration = (Math.hypot(to.x - from.x, to.y - from.y) / speed) * 1000;
    return actor.glide(from, to, duration, 'ease-in-out').then(() => element.classList.remove('running'));
  };

  actor.place = () => {
    actor.halt();
    element.hidden = !roomy() || (staff && !staffOn());
    element.style.translate = position(spot(element, side));
  };

  function roam(speed) {
    actor.walk(spot(element, side), speed).then(
      () => {
        rest = setTimeout(actor.wander, between(600, 3000));
      },
      () => {},
    );
  }

  actor.wander = () => {
    if (actor.pace !== 0) roam(actor.pace ?? between(60, 170));
  };

  function sulk() {
    if (actor.sulking) return;
    actor.sulking = true;
    actor.busy?.abort();
    actor.halt();
    actor.face(false);
    if (angry) figure.src = angry;
    element.classList.toggle('sulking', !angry);
    const bubble = shout(element, side);
    setTimeout(() => {
      bubble.remove();
      if (angry) figure.src = calm;
      element.classList.remove('sulking');
      actor.sulking = false;
      roam(FLEE_SPEED);
    }, SULK_MS);
  }

  element.addEventListener('pointerenter', sulk);
  element.addEventListener('pointerdown', sulk);
  if (angry) new Image().src = angry;
  document.body.append(element);
  actor.place();
  return actor;
}

function perform(id, side, { moves, speeds, skips }, deal) {
  const url = (action) => `/tet/staff/${id}-${action}.webp`;
  const pause = () => between(8000, 20000);
  const draw = (current) => {
    let next = deal(current);
    while (skips[id]?.includes(next)) next = deal(current);
    return next;
  };
  let action = draw();
  const actor = join({ calm: url(action), id: 'dancer-staff', turns: false, side, staff: true });
  const { element, figure } = actor;
  let playing = [];

  function settle() {
    figure.src = url(action);
    element.dataset.move = moves[action];
    element.dataset.action = action;
    actor.pace = speeds[action] ?? null;
    actor.turns = actor.pace > 0;
  }

  actor.load = (name) => load(url(name));

  actor.show = (name) => {
    playing.forEach((animation) => animation.cancel());
    playing = [];
    figure.src = url(name);
    figure.style.objectPosition = '';
    element.classList.add('strip');
    delete element.dataset.move;
    element.dataset.action = name;
  };

  actor.wave = () => {
    figure.src = url('wave');
    element.dataset.action = 'wave';
    delete element.dataset.move;
    actor.turns = false;
  };

  actor.play = (ms, { from = 0, count = FRAMES, times = Infinity, delay = 0, start = document.timeline.currentTime } = {}) => {
    const at = (frame) => `${(frame * 100) / (FRAMES - 1)}% 0`;
    const animation = figure.animate(
      { objectPosition: [at(from), at(from + count - 1)] },
      { duration: ms * count, delay, iterations: times, easing: `steps(${count}, jump-none)`, fill: 'forwards' },
    );
    animation.startTime = start;
    playing.push(animation);
  };

  actor.release = () => {
    playing.forEach((animation) => animation.cancel());
    playing = [];
    element.classList.remove('strip');
    figure.style.objectPosition = '';
    element.style.zIndex = '';
    delete element.dataset.scene;
    actor.busy = null;
    settle();
    if (actor.sulking) return;
    actor.face(false);
    actor.halt();
    actor.wander();
  };

  function change() {
    const later = () => setTimeout(change, pause());
    if (document.hidden || element.hidden || actor.sulking || actor.busy) return later();
    const next = draw(action);
    load(url(next)).then(() => {
      if (actor.busy || actor.sulking) return later();
      const previous = actor.pace;
      action = next;
      settle();
      if (actor.pace !== previous) {
        actor.halt();
        actor.face(false);
        actor.wander();
      }
      return later();
    }, later);
  }

  settle();
  figure.style.animationDelay = `-${between(0, 2)}s`;
  actor.wander();
  setTimeout(change, pause());
  return actor;
}

function stage(signal, props, cast, reach) {
  const width = cast[0].element.offsetWidth;
  const height = cast[0].element.offsetHeight;
  const area = lane(cast[0].side);

  const check = () => {
    if (signal.aborted) throw signal.reason;
  };

  const wait = (ms) =>
    new Promise((resolve, reject) => {
      check();
      const timer = setTimeout(resolve, ms);
      signal.addEventListener(
        'abort',
        () => {
          clearTimeout(timer);
          reject(signal.reason);
        },
        { once: true },
      );
    });

  const aborted = new Promise((_, reject) => signal.addEventListener('abort', () => reject(signal.reason), { once: true }));
  aborted.catch(() => {});
  const until = (promise) => Promise.race([promise, aborted]);

  const centre = (tall) => ({
    x: between(area.from + reach * width, Math.max(area.to - reach * width, area.from + reach * width)),
    y: between(Math.min(tall * height + 8, window.innerHeight - 8), window.innerHeight - 8),
  });

  const stand = (actor, x, ground) => {
    const to = { x: x - width / 2, y: ground - height };
    const from = here(actor.element);
    return until(actor.walk(to, Math.max(MEET_SPEED, Math.hypot(to.x - from.x, to.y - from.y) / MEET_SECONDS)));
  };

  const gather = async (places, names) => {
    await until(Promise.all(cast.flatMap((actor) => ['wave', ...names].map((name) => actor.load(name)))));
    check();
    cast.forEach((actor) => actor.wave());
    await Promise.all(cast.map((actor, index) => stand(actor, places[index].x, places[index].y)));
    check();
  };

  const prop = (className, { x, y, w, z, src }) => {
    const node = h('img', { className: `prop ${className}`, src, alt: '', 'data-testid': className });
    node.style.width = `${w}px`;
    node.style.left = `${x - w / 2}px`;
    node.style.bottom = `${window.innerHeight - y}px`;
    node.style.zIndex = z;
    document.body.append(node);
    props.push(node);
    return node;
  };

  const pop = (text, x, y) => {
    const node = h('p', { className: 'pow', 'data-testid': 'pow' }, text);
    document.body.append(node);
    node.style.left = `${clamp(x - node.offsetWidth / 2, area.from + 4, area.to - node.offsetWidth - 4)}px`;
    node.style.top = `${Math.max(y - node.offsetHeight / 2, 4)}px`;
    node.style.rotate = `${between(-12, 12)}deg`;
    node.addEventListener('animationend', () => node.remove());
    props.push(node);
  };

  return { width, height, wait, check, centre, stand, gather, prop, pop };
}

async function slap(cast, { width, height, wait, centre, gather, pop }) {
  const at = centre(1);
  await gather(
    [
      { x: at.x - width * 0.235, y: at.y },
      { x: at.x + width * 0.235, y: at.y },
    ],
    ['slap', 'slapped'],
  );
  cast.forEach((actor, index) => {
    actor.show('slapped');
    actor.face(index === 1);
  });
  await wait(500);
  for (let turn = 0; turn < 4; turn += 1) {
    const hitter = cast[turn % 2];
    const victim = cast[1 - (turn % 2)];
    hitter.show('slap');
    victim.show('slapped');
    hitter.element.style.zIndex = 35;
    victim.element.style.zIndex = 34;
    const start = document.timeline.currentTime;
    hitter.play(240, { times: 1, start });
    victim.play(240, { times: 1, start });
    await wait(480);
    pop(turn % 2 ? 'CHÁT!' : 'BỐP!', at.x + (turn % 2 ? -0.2 : 0.2) * width, at.y - height * 0.62);
    await wait(750);
  }
}

async function fight(cast, { width, height, wait, centre, gather, prop, pop }) {
  const at = centre(1);
  await gather(
    [
      { x: at.x - width * 0.3, y: at.y },
      { x: at.x + width * 0.3, y: at.y },
    ],
    ['brawl', 'slapped'],
  );
  cast.forEach((actor, index) => {
    actor.show('brawl');
    actor.face(index === 1);
    actor.play(130, { delay: index * 130 });
  });
  await wait(900);
  const cloud = prop('prop-dust', { x: at.x, y: at.y - height * 0.02, w: width * 0.82, z: 36, src: '/tet/staff/prop-dust.webp' });
  for (let hit = 0; hit < 11; hit += 1) {
    pop(['BỤP!', 'CHÁT!', 'ÁI DA!', 'BỐP!', 'HỰ!'][hit % 5], at.x + between(-0.5, 0.5) * width, at.y - between(0.2, 0.8) * height);
    await wait(420);
  }
  cloud.remove();
  cast.forEach((actor) => {
    actor.show('slapped');
    actor.figure.style.objectPosition = '100% 0';
  });
  await wait(1600);
}

const SEATS = {
  2: [
    [-0.46, 0],
    [0.46, 0],
  ],
  3: [
    [-0.6, 0],
    [0.6, 0],
    [0, -0.48],
  ],
  4: [
    [-0.66, 0],
    [0.66, 0],
    [-0.3, -0.5],
    [0.3, -0.5],
  ],
};

async function cards(cast, { width, height, wait, centre, gather, prop, pop }) {
  const seats = SEATS[cast.length];
  const at = centre(1.5);
  await gather(
    seats.map(([dx, dy]) => ({ x: at.x + dx * width, y: at.y + dy * width })),
    ['cards'],
  );
  const mat = width * (cast.length > 2 ? 2.1 : 1.7);
  prop('prop-mat', { x: at.x, y: at.y + mat * 0.13 + width * 0.06, w: mat, z: 32, src: '/tet/staff/prop-mat.webp' });
  cast.forEach((actor, index) => {
    const [dx, dy] = seats[index];
    actor.show('cards');
    actor.face(dx > 0);
    actor.element.style.zIndex = dy < 0 ? 33 : 34;
  });
  const calls = ['Ăn!', 'Chặt nè!', 'Đôi heo!', 'Tứ quý!', 'Bỏ lượt', 'Sảnh!'];
  await wait(700);
  for (let turn = 0; turn < 8; turn += 1) {
    const player = cast[turn % cast.length];
    const [dx, dy] = seats[turn % cast.length];
    player.show('cards');
    player.play(230, { times: 1 });
    await wait(460);
    pop(calls[Math.floor(between(0, calls.length))], at.x + dx * width * 0.6, at.y + dy * width - height * 0.9);
    await wait(640);
  }
  const winner = Math.floor(between(0, cast.length));
  pop('TỚI TRẮNG!', at.x + seats[winner][0] * width, at.y + seats[winner][1] * width - height);
  cast[winner].show('cards');
  cast[winner].play(160);
  await wait(1800);
}

async function boxi(cast, { width, height, wait, centre, gather, stand, pop, check }) {
  const at = centre(1);
  await gather(
    [
      { x: at.x - width * 0.33, y: at.y },
      { x: at.x + width * 0.33, y: at.y },
    ],
    ['boxi'],
  );
  cast.forEach((actor, index) => {
    actor.show('boxi');
    actor.face(index === 1);
    actor.play(360, { count: 2, delay: index * 360 });
  });
  await wait(500);
  pop('BO XÌ!', at.x - width * 0.35, at.y - height);
  await wait(800);
  pop('BO XÌ LUÔN!', at.x + width * 0.35, at.y - height);
  await wait(900);
  await Promise.all(cast.map((actor, index) => stand(actor, at.x + (index ? 0.46 : -0.46) * width, at.y)));
  check();
  cast.forEach((actor, index) => {
    actor.show('boxi');
    actor.face(index === 0);
    actor.play(420, { from: 2, count: 2 });
  });
  for (let huff = 0; huff < 3; huff += 1) {
    pop('HỨ!', at.x + (huff % 2 ? 0.5 : -0.5) * width, at.y - height);
    await wait(900);
  }
}

async function ascend(cast, { width, height, wait, check, pop }, path) {
  const [climber] = cast;
  const place = ({ x, y }) => ({ x: x - width / 2, y: y - height * 0.96 });
  const foot = place(path.foot);
  const top = place(path.top);
  const mid = { x: (foot.x + top.x) / 2, y: (foot.y + top.y) / 2 };
  climber.show('climb');
  climber.element.style.zIndex = 34;
  climber.play(170);
  const move = async (from, to, duration, easing) => {
    await climber.glide(from, to, duration, easing);
    check();
  };
  const stops = [foot, { x: (foot.x * 3 + top.x) / 4, y: (foot.y * 3 + top.y) / 4 }, mid, { x: (foot.x + top.x * 3) / 4, y: (foot.y + top.y * 3) / 4 }, top];
  for (let step = 1; step < stops.length; step += 1) await move(stops[step - 1], stops[step], 800, 'ease-in-out');
  pop(path.cheer, path.top.x, path.top.y - height);
  await wait(1800);
  await move(top, foot, 550, 'ease-in');
  pop('BỊCH!', path.foot.x + width * 0.4, path.foot.y - height * 0.2);
  await wait(700);
}

async function tree(cast, tools) {
  const { width, centre, gather, prop } = tools;
  const kind = Math.random() < 0.5 ? { name: 'mai', ratio: 781 / 520, foot: [0.51, 0.75], top: [0.47, 0.37] } : { name: 'dao', ratio: 680 / 520, foot: [0.55, 0.75], top: [0.6, 0.35] };
  const size = width * 2.6;
  const tall = size * kind.ratio;
  const at = centre(1);
  const base = Math.max(at.y, Math.min(tall, window.innerHeight - 8));
  const point = ([x, y]) => ({ x: at.x + (x - 0.5) * size, y: base - (1 - y) * tall });
  const path = { foot: point(kind.foot), top: point(kind.top), cheer: 'YAHOO!' };
  await gather([{ x: path.foot.x, y: path.foot.y + width * 0.05 }], ['climb']);
  prop('prop-tree', { x: at.x, y: base, w: size, z: 32, src: `/tet/${kind.name}-tree.webp` });
  await ascend(cast, tools, path);
}

async function wall(cast, tools) {
  const { width, height, centre, gather, prop } = tools;
  const at = centre(2.1);
  const path = { foot: { x: at.x, y: at.y }, top: { x: at.x, y: at.y - width * 1.25 }, cheer: 'TỚI NÓC!' };
  await gather([{ x: at.x, y: at.y }], ['climb']);
  prop('prop-wall', { x: at.x, y: at.y + height * 0.03, w: width * 1.05, z: 32, src: '/tet/staff/prop-wall.webp' });
  await ascend(cast, tools, path);
}

const SCENES = {
  slap: { seats: [2, 2], reach: 0.85, run: slap },
  fight: { seats: [2, 2], reach: 0.9, run: fight },
  cards: { seats: [2, 4], reach: 1.2, run: cards },
  boxi: { seats: [2, 2], reach: 1, run: boxi },
  tree: { seats: [1, 1], reach: 1.35, run: tree },
  wall: { seats: [1, 1], reach: 0.8, run: wall },
};

async function play(name, cast) {
  const abort = new AbortController();
  const props = [];
  cast.forEach((actor) => {
    actor.busy = abort;
    actor.halt();
    actor.element.style.zIndex = 33;
    actor.element.dataset.scene = name;
  });
  try {
    await SCENES[name].run(cast, stage(abort.signal, props, cast, SCENES[name].reach));
  } catch (error) {
    if (!abort.signal.aborted) console.warn(error);
  } finally {
    abort.abort();
    props.forEach((node) => node.remove());
    cast.forEach((actor) => actor.release());
  }
}

function direct(staff) {
  const deal = dealer(Object.keys(SCENES));
  let running = 0;
  let name;

  function next() {
    setTimeout(next, between(3000, 7000));
    if (document.hidden || !staffOn() || !roomy() || running >= 2 || document.activeElement?.matches('input, textarea, select')) return;
    name = deal(name);
    const {
      seats: [fewest, most],
      reach,
    } = SCENES[name];
    const side = Math.floor(between(0, 2));
    const free = shuffle(staff.filter((actor) => actor.side === side && !actor.busy && !actor.sulking));
    const cast = free.slice(0, Math.floor(between(fewest, most + 1)));
    const { from, to } = lane(side);
    if (cast.length < fewest || to - from < 2 * reach * cast[0].element.offsetWidth) return;
    running += 1;
    void play(name, cast).finally(() => {
      running -= 1;
    });
  }

  setTimeout(next, 3000);
}

async function joinStaff() {
  const response = await fetch('/tet/staff/index.json');
  if (!response.ok) return;
  const index = await response.json();
  const deal = dealer(Object.keys(index.moves));
  const staff = index.staff.map((id, order) => perform(id, order % 2, index, deal));
  direct(staff);
  return staff;
}

function relocate(crowd) {
  crowd.forEach((actor) => {
    actor.busy?.abort();
    actor.place();
    if (!actor.busy && !actor.sulking) actor.wander();
  });
}

if (!window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
  void document.fonts.load('24px Bangers', SHOUT);
  const crowd = DANCERS.map((name, order) =>
    join({ calm: `/tet/dance-${name}.webp`, angry: `/tet/dance-${name}-angry.webp`, id: `dancer-${name}`, turns: true, side: order % 2 }),
  );
  crowd.forEach((actor) => actor.wander());
  const toggle = h('button', { type: 'button', className: 'staff-toggle', 'data-testid': 'staff-toggle' });
  let joining;

  const label = () => {
    toggle.hidden = !roomy();
    toggle.textContent = staffOn() ? 'Hide teammates' : 'Show teammates';
    toggle.setAttribute('aria-pressed', staffOn());
  };

  const enlist = () => {
    if (staffOn()) joining ??= joinStaff().then((staff = []) => crowd.push(...staff));
  };

  toggle.addEventListener('click', () => {
    localStorage.setItem(STAFF_KEY, staffOn() ? 'off' : 'on');
    label();
    enlist();
    relocate(crowd.filter((actor) => actor.staff));
  });
  window.addEventListener('resize', () => {
    label();
    relocate(crowd);
  });
  document.body.append(toggle);
  label();
  enlist();
}
