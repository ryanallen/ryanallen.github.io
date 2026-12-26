/* The page around fake.js: draws words with letters cut from the real book, and runs the guessing game. */
import { Writer, letters } from './fake.js';

const $ = (id) => document.getElementById(id);
const get = async (u) => { const r = await fetch(u); if (!r.ok) throw new Error(u + ' ' + r.status); return r.json(); };
const PAPER = '#eadfc3';
const anySeed = () => Math.floor(Math.random() * 1e6);
let T, L, sheet;

/** Draws lines of words. A line too long for a narrow screen goes on below. */
function draw(canvas, lines, seed) {
  const wide = canvas.parentElement.clientWidth, ratio = window.devicePixelRatio || 1, pad = wide < 500 ? 14 : 28;
  const cuts = new Writer(T, seed), SPACE = 26, GAP = 90, HIGH = 118;
  const made = lines.map((l) => l.ws.map((w, i) => {
    let x = 0;
    const at = letters(w).map((c, j) => {
      const all = L.letters[c] || L.letters.o, m = all[cuts.below(all.length)];
      if (j) x += Math.max(-30, Math.min(8, L.before[c] || 0));
      const o = { m, x };
      x += m[2];
      return o;
    });
    return { at, w: x, before: i === 0 ? 0 : l.gaps.has(i) ? GAP : SPACE };
  }));
  const longest = Math.max(...made.map((l) => l.reduce((a, w) => a + w.w + w.before, 0)));
  const k = Math.max(.4, Math.min(.62, (wide - 2 * pad) / longest)), room = (wide - 2 * pad) / k, rows = [];
  made.forEach((l, i) => {
    let row = [], x = 0;
    for (const w of l) {
      if (row.length && x + w.before + w.w > room) { rows.push(row); row = []; x = 40; row.x = x; } else x += row.length ? w.before : 0;
      row.push({ w, x });
      x += w.w;
    }
    row.last = lines[i].end;
    rows.push(row);
  });
  let y = 95;
  for (const r of rows) { r.y = y; y += HIGH + (r.last ? 45 : 0); }
  const high = Math.ceil((rows[rows.length - 1].y + 60) * k) + pad;
  canvas.width = wide * ratio;
  canvas.height = high * ratio;
  canvas.style.height = high + 'px';
  const g = canvas.getContext('2d');
  g.fillStyle = PAPER;
  g.fillRect(0, 0, canvas.width, canvas.height);
  g.setTransform(ratio * k, 0, 0, ratio * k, pad * ratio, 0);
  g.imageSmoothingQuality = 'high';
  for (const r of rows) for (const { w, x } of r) for (const { m, x: dx } of w.at) g.drawImage(sheet, m[0], m[1], m[2], m[3], x + dx, r.y - m[4], m[2], m[3]);
}

const typed = (lines) => lines.map((l) => l.ws.join(' ')).join('\n');

/* The maker */
const KINDS = [['1 herbal', 'Plants'], ['2 biological', 'Bathing women'], ['3 stars', 'Stars in the margin'], ['1 pharmaceutical', 'Jars and roots']];
let now = null;

function settings() {
  const s = T.settings, v = (id) => Number($(id).value);
  return { longStart: $('long-start').checked && !$('long-start').disabled,
    secondTurn: $('second').checked && !$('second').disabled, room: $('room').checked ? .24 : 0, r_copy: [0, s.r_copy, .15, .35][v('copy')], recall: [0, s.recall, .12, .3][v('memory')], patch: [0, s.patch, .7, 1][v('alike')], wide: [0, s.wide, .35, .5][v('alike')] };
}

function write(seed) {
  const [hand, section] = $('kind').value.split(' ');
  $('second').disabled = $('kind').value !== '1 herbal';
  $('tiny-gap').disabled = $('second').disabled;
  $('short-inside').disabled = $('second').disabled;
  $('star-endings').disabled = $('kind').value !== '3 stars';
  $('picture-list').disabled = $('tiny-gap').disabled || !$('tiny-gap').checked;
  $('earlier').disabled = $('second').disabled || Number($('memory').value) === 0;
  $('long-start').disabled = section === 'pharmaceutical';
  const pages = T.pages.map((p, i) => i).filter((i) => T.pages[i][3] === hand && T.pages[i][4] === section && T.lines[i].length >= 6);
  const w = new Writer(T, seed, settings()), at = 2 + w.below(pages.length - 2);
  w.page(pages[at - 2]);
  w.page(pages[at - 1]);
  w.p.earlierPairs = $('earlier').checked && !$('earlier').disabled;
  w.p.tinyGap = $('tiny-gap').checked && !$('tiny-gap').disabled;
  w.p.pictureList = $('picture-list').checked && !$('picture-list').disabled;
  w.p.shortInside = $('short-inside').checked && !$('short-inside').disabled;
  w.p.starEndings = $('star-endings').checked && !$('star-endings').disabled;
  now = { seed, lines: w.page(pages[at]) };
  show();
}

function show() {
  if (!now) return;
  draw($('page'), now.lines, now.seed);
  $('page').setAttribute('aria-label', 'A made-up page of Voynich writing, ' + now.lines.length + ' lines long');
  $('typed').textContent = typed(now.lines);
}

/* The game */
let real = null, round = null, right = 0, played = 0;

async function deal() {
  $('deal').disabled = true;
  $('result').textContent = '';
  try { real = real || await get('data/fake-real.json'); } catch (e) { $('result').textContent = 'The real pages did not load: ' + e.message; $('deal').disabled = false; return; }
  const seed = anySeed(), w = new Writer(T, seed), names = Object.keys(real);
  const at = T.pages.findIndex((p) => p[0] === names[w.below(names.length)]);
  if (at < 0) { deal(); return; }
  const n = Math.min(5, T.lines[at].length), from = w.below(T.lines[at].length - n + 1), page = T.pages[at][0];
  if (at > 0) w.page(at - 1);
  const fake = w.page(at).slice(from, from + n), true_ = fake.map((l, i) => ({ ...l, ws: real[page][from + i] }));
  round = { page, seed, side: w.below(2), sets: null };
  round.sets = round.side === 0 ? [true_, fake] : [fake, true_];
  $('game').hidden = false;
  showGame();
  document.querySelectorAll('.pick').forEach((b) => { b.disabled = false; b.parentElement.className = 'side'; });
  $('deal').disabled = false;
  $('deal').textContent = 'Try another';
}

function showGame() {
  if (round) round.sets.forEach((s, i) => draw($('side' + i), s, round.seed + i));
}

function guess(i) {
  document.querySelectorAll('.pick').forEach((b, j) => { b.disabled = true; b.parentElement.classList.add(j === round.side ? 'real' : 'fake'); });
  const ok = i === round.side;
  played++;
  if (ok) right++;
  $('result').textContent = `${ok ? 'You got it.' : 'That one’s the fake.'} The real one is from page ${round.page}. You’ve picked right ${right} out of ${played}.`;
}

(async () => {
  try {
    [T, L] = await Promise.all([get('data/fake-tables.json'), get('data/fake-letters.json')]);
    sheet = new Image();
    sheet.src = 'data/fake-letters.png';
    await sheet.decode();
  } catch (e) { $('status').textContent = 'The page maker did not load: ' + e.message; return; }
  $('status').remove();
  $('kind').innerHTML = KINDS.map(([v, n]) => `<option value="${v}">${n}</option>`).join('');
  $('write').disabled = $('deal').disabled = false;
  $('write').onclick = () => write(anySeed());
  $('controls').onchange = () => write(now.seed);
  $('usual').onclick = () => {
    for (const id of ['copy', 'memory', 'alike']) $(id).value = 1;
    for (const id of ['room', 'second', 'long-start', 'earlier', 'tiny-gap', 'picture-list', 'short-inside', 'star-endings']) $(id).checked = false;
    write(now.seed);
  };
  $('deal').onclick = deal;
  document.querySelectorAll('.pick').forEach((b, i) => { b.onclick = () => guess(i); });
  let wide = innerWidth;
  addEventListener('resize', () => { if (innerWidth !== wide) { wide = innerWidth; show(); showGame(); } });
  write(anySeed());
})();
