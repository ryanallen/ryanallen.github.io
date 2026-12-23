// Tables a reader can search, sort and page through, and every way to pair the halves of the plant sheets, worked out here from the measurements.
'use strict';
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const read = async path => {
  const answer = await fetch(path);
  if (!answer.ok) throw new Error(path);
  const lines = (await answer.text()).split(/\r?\n/).filter(l => l && !l.startsWith('#'));
  const head = lines[0].split('\t');
  return { head, rows: lines.slice(1).map(l => l.split('\t')) };
};
const PAGE = 25;

function cell(v, head) {
  if (/^https?:/.test(v)) return `<a href="${esc(v)}">see it</a>`;
  return esc(v);
}

function pager(box, count, draw) {
  let at = 0;
  const bar = document.createElement('div');
  bar.className = 'pager';
  bar.innerHTML = '<button type="button">← Back</button><span aria-live="polite"></span><button type="button">Next →</button>';
  const [back, next] = bar.querySelectorAll('button'), says = bar.querySelector('span');
  const show = () => {
    const n = count();
    at = Math.max(0, Math.min(at, Math.floor((n - 1) / PAGE) * PAGE));
    draw(at, Math.min(n, at + PAGE));
    says.textContent = n ? `${(at + 1).toLocaleString()} to ${Math.min(n, at + PAGE).toLocaleString()} of ${n.toLocaleString()}` : 'Nothing matches';
    back.disabled = at === 0;
    next.disabled = at + PAGE >= n;
  };
  back.onclick = () => { at -= PAGE; show(); };
  next.onclick = () => { at += PAGE; show(); };
  box.append(bar);
  return { show, go(i) { at = Math.floor(i / PAGE) * PAGE; show(); } };
}

async function table(box) {
  const { head, rows } = await read(box.dataset.src);
  let list = rows, by = -1, down = false;
  box.innerHTML = '<label class="find-row">Search this table <input type="search"></label><div class="wide"><table><thead></thead><tbody></tbody></table></div>';
  const top = box.querySelector('thead'), body = box.querySelector('tbody'), find = box.querySelector('input');
  const heads = () => {
    top.innerHTML = '<tr>' + head.map((h, i) => `<th aria-sort="${i === by ? (down ? 'descending' : 'ascending') : 'none'}"><button type="button">${esc(h)}${i === by ? (down ? ' ↓' : ' ↑') : ''}</button></th>`).join('') + '</tr>';
    top.querySelectorAll('button').forEach((b, i) => { b.onclick = () => { down = by === i ? !down : false; by = i; order(); heads(); p.go(0); }; });
  };
  const order = () => {
    if (by < 0) return;
    list = [...list].sort((a, b) => {
      const x = parseFloat(a[by]), y = parseFloat(b[by]);
      const c = Number.isNaN(x) || Number.isNaN(y) ? String(a[by]).localeCompare(String(b[by])) : x - y;
      return down ? -c : c;
    });
  };
  const p = pager(box, () => list.length, (a, b) => { body.innerHTML = list.slice(a, b).map(r => '<tr>' + r.map((v, i) => `<td>${cell(v, head[i])}</td>`).join('') + '</tr>').join(''); });
  find.oninput = () => { const q = find.value.toLowerCase(); list = rows.filter(r => r.some(v => v.toLowerCase().includes(q))); order(); p.go(0); };
  heads();
  p.show();
}

const orders = n => n === 1 ? [[0]] : orders(n - 1).flatMap(o => [...Array(n).keys()].map(i => [...o.slice(0, i), n - 1, ...o.slice(i)])).sort((a, b) => { for (let i = 0; i < n; i++) if (a[i] !== b[i]) return a[i] - b[i]; return 0; });

// groups: [{name, first: [label], second: [label], cost: [[number]]}]. Way 1 is the book as it is. The last bundle changes fastest.
function everyWay(groups) {
  const parts = groups.map(g => { const o = orders(g.first.length); return { ...g, o, sum: o.map(q => q.reduce((s, j, i) => s + g.cost[i][j], 0)) }; });
  let totals = new Float64Array([0]);
  for (const p of parts) {
    const next = new Float64Array(totals.length * p.o.length);
    let k = 0;
    for (const t of totals) for (const s of p.sum) next[k++] = t + s;
    totals = next;
  }
  const way = n => { const out = []; for (let i = parts.length - 1; i >= 0; i--) { const m = parts[i].o.length; out[i] = parts[i].o[n % m]; n = Math.floor(n / m); } return out; };
  return { parts, totals, way };
}

function pairs(box, groups, say, measure = 'Off by') {
  const { parts, totals, way } = everyWay(groups), n = totals.length, real = totals[0];
  let close = 0, better = 0, sum = 0, low = Infinity, high = -Infinity;
  for (const t of totals) { sum += t; if (t <= real + 1e-8) close++; if (t < real - 1e-8) better++; if (t < low) low = t; if (t > high) high = t; }
  const bins = new Array(40).fill(0), bin = t => Math.min(39, Math.floor((t - low) / ((high - low) || 1) * 40));
  for (const t of totals) bins[bin(t)]++;
  const tall = Math.max(...bins);
  box.innerHTML = `<p><b>${n.toLocaleString()} ways in all.</b> ${close.toLocaleString()} match as closely as the book or better, counting the book itself. ${better ? better.toLocaleString() + ' do better.' : 'None does better.'}</p>
    <div class="bars" role="img" aria-label="How many ways give each score. The book is near the closest end.">${bins.map((b, i) => `<i style="height:${Math.max(b ? 1 : 0, 100 * b / tall)}%"${i === bin(real) ? ' class="book"' : ''}></i>`).join('')}</div>
    <p class="axis"><span>Closest: ${say(low)}</span><span class="mark">The book: ${say(real)}</span><span>Average: ${say(sum / n)}</span><span>Worst: ${say(high)}</span></p>
    <div class="tools"><label>Show <select><option value="number">every way, in order</option><option value="close">every way, closest first</option><option value="tie">only the ones as close as the book</option></select></label><label>Go to number <input type="number" min="1" max="${n}" value="1"></label></div>
    <div class="wide"><table><thead><tr><th>Number</th><th>${measure}</th>${parts.map(p => `<th>Bundle ${esc(p.name)}</th>`).join('')}</tr></thead><tbody></tbody></table></div>`;
  const body = box.querySelector('tbody'), pick = box.querySelector('select'), go = box.querySelector('input');
  let list = null, sorted = null;
  const p = pager(box, () => list ? list.length : n, (a, b) => {
    let out = '';
    for (let k = a; k < b; k++) {
      const i = list ? list[k] : k;
      out += `<tr${i === 0 ? ' class="real"' : ''}><td>${(i + 1).toLocaleString()}${i === 0 ? '<br>the book' : ''}</td><td>${say(totals[i])}</td>${way(i).map((o, g) => `<td>${o.map((j, f) => `<span${j === f ? '' : ' class="moved"'}>${parts[g].first[f]} + ${parts[g].second[j]}</span>`).join('<br>')}</td>`).join('')}</tr>`;
    }
    body.innerHTML = out;
  });
  pick.onchange = () => {
    if (pick.value !== 'number') sorted ||= Uint32Array.from(totals.keys()).sort((a, b) => totals[a] - totals[b] || a - b);
    list = pick.value === 'number' ? null : pick.value === 'close' ? sorted : sorted.subarray(0, close);
    go.parentElement.hidden = pick.value !== 'number';
    p.go(0);
  };
  go.onchange = () => p.go(Math.max(1, Math.min(n, Number(go.value) || 1)) - 1);
  p.show();
}

async function lines(box) {
  const { head, rows } = await read('data/plant-lines.tsv'), c = k => head.indexOf(k), g = new Map();
  for (const r of rows) (g.get(r[c('bundle')]) || g.set(r[c('bundle')], []).get(r[c('bundle')])).push(r);
  pairs(box, [...g].map(([name, q]) => ({
    name, first: q.map(r => `${esc(r[c('first_front')].slice(1, -1))} (${r[c('first_total')]})`), second: q.map(r => `${esc(r[c('second_front')].slice(1, -1))} (${r[c('second_total')]})`),
    cost: q.map(a => q.map(b => Math.abs(a[c('first_total')] - b[c('second_total')]))),
  })), t => Math.round(t) + ' lines');
}

async function greens(box) {
  const { rows } = await read('data/plant-greens.tsv'), g = new Map(), sheets = [];
  for (let i = 0; i < rows.length; i += 4) sheets.push(rows.slice(i, i + 4));
  for (const s of sheets) (g.get(s[0][0]) || g.set(s[0][0], []).get(s[0][0])).push(s);
  const rgb = r => r.slice(4, 7).map(Number), far = (a, b) => Math.hypot(...rgb(a).map((v, i) => v - rgb(b)[i]));
  const dot = r => `<i class="dot" style="background:rgb(${rgb(r).map(Math.round)})"></i>`;
  pairs(box, [...g].map(([name, q]) => ({
    name: 'ABCDEFG'.indexOf(name) + 1, first: q.map(s => `${dot(s[0])}${dot(s[1])}${esc(s[0][3].slice(1, -1))}`), second: q.map(s => `${esc(s[2][3].slice(1, -1))}${dot(s[2])}${dot(s[3])}`),
    cost: q.map(a => q.map(b => (far(a[0], b[2]) + far(a[0], b[3]) + far(a[1], b[2]) + far(a[1], b[3])) / 4 / sheets.length)),
  })), t => t.toFixed(2));
}

async function words(box) {
  const { rows } = await read('data/tests/sheet-words.tsv'), g = new Map();
  for (const r of rows) (g.get(r[0]) || g.set(r[0], []).get(r[0])).push(r);
  const n = [...g.values()].reduce((s, q) => s + Math.sqrt(q.length), 0);
  pairs(box, [...g].map(([name, q]) => {
    const first = [...new Set(q.map(r => r[1]))], second = [...new Set(q.map(r => r[2]))], at = Object.fromEntries(q.map(r => [r[1] + ' ' + r[2], Number(r[4])]));
    return { name, first, second, cost: first.map(a => second.map(b => -at[a + ' ' + b] / n)) };
  }), t => (-t).toFixed(2) + '%', 'Words shared');
}

if (typeof document === 'undefined') module.exports = { everyWay };
else {
  const start = box => ({ lines, greens, words }[box.dataset.pairs] || table)(box).catch(() => { box.textContent = 'This didn’t load. Reload the page to try again.'; });
  const seen = new IntersectionObserver(list => { for (const e of list) if (e.isIntersecting) { seen.unobserve(e.target); start(e.target); } }, { rootMargin: '600px' });
  document.querySelectorAll('[data-src],[data-pairs]').forEach(b => seen.observe(b));
}
