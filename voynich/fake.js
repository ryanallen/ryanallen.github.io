/* Writes fake Voynich pages. The words come from habits and counted letters, and mean nothing.

   Built on quimqu's scribe, https://github.com/quimqu/voynich-scribe
   MIT License. Copyright (c) 2026 Quim Quadrada
   Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the
   "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish,
   distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to
   the following conditions: The above copyright notice and this permission notice shall be included in all copies or substantial portions
   of the Software. THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE
   WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS
   BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN
   CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

   The letter counts in data/fake-tables.json come from Zandbergen and Landini's typed copy (CC0, https://www.voynich.nu/).
   The same writer in Python is tools/drift-write.py; tools/fake-web-check.py compares the two. */

// Short spellings favored at drawings on the other working sheets, from plant-bank.py.
const pictureLists = {
  "A1": [["al","an","chl","cho","chs","cth","cthy","d","da","dy","ly","o","ol","or","s","shckh","so","sy","yk"],[2478,3172,2478,98,6344,7038,939,5650,6691,38460,3519,49,98,3270,36476,3519,3172,28152,3519]],
  "A2": [["an","chl","chs","cl","cth","cthy","d","da","do","dy","ky","ly","ol","or","s","shckh","sy","yk"],[3508,5987,6330,3508,7016,1762,5644,6673,1450,38401,2822,3508,156,3321,33334,3508,35080,3508]],
  "A3": [["al","an","chl","chs","cl","cth","d","da","do","dy","ky","ly","or","s","shckh","so","sy","yk"],[2715,3080,5795,6160,3445,6890,5430,6525,1620,40200,2350,3445,3400,37805,3445,3080,34450,3445]],
  "A4": [["al","an","chl","chs","cl","cth","cthy","d","da","do","dy","ky","ly","or","s","shckh","so","sy","yk"],[2425,3167,5963,6334,3538,7076,624,5592,6705,1312,41370,2425,3538,2823,36375,3538,3167,35380,3538]],
  "B2": [["al","an","chl","chs","cl","cth","d","da","do","dy","ky","ly","ol","or","s","shckh","so","sy","yk"],[2430,3142,2786,6284,3498,3498,5572,6640,1362,34500,2430,3498,232,4086,36094,3498,3142,31482,3498]],
  "B3": [["al","an","chl","chs","cl","cth","cthy","d","da","do","dy","ky","ly","or","s","shckh","so","sy","yk"],[2430,3162,5958,6324,3528,7056,1902,5592,7056,1332,43536,2430,3528,2898,36084,3528,3162,31752,3528]],
  "B4": [["al","an","chl","chs","cl","cth","d","da","do","dy","ky","ly","or","s","shckh","so","sy","yk"],[2490,3224,6081,6448,3591,7182,5714,6815,1389,39343,2490,3591,3066,37350,3591,3224,35910,3591]],
  "C1": [["al","an","chl","chs","cl","cth","d","da","do","dy","ky","ly","ol","or","s","shckh","so","sy","yk"],[2304,3052,5730,6104,3426,6852,5356,6478,1556,40110,2304,3426,1242,4294,35682,3426,3052,34260,3426]],
  "C2": [["al","an","chl","chs","cl","cth","cthy","d","da","do","dy","ky","ly","ol","s","shckh","so","sy","yk"],[2379,3099,5838,6198,3459,6918,15,5478,6558,1299,33588,2379,3459,2238,32226,3459,3099,34590,3459]],
  "C3": [["al","an","chl","chs","cl","cth","cthy","d","da","do","dy","ky","ly","or","s","shckh","so","sy","y","yk"],[2381,3111,5857,6222,3476,6952,1320,5492,6587,1286,41364,2746,3476,17,31509,3476,3111,31284,191,3476]],
  "C4": [["al","an","chl","chs","cl","cth","cthy","d","da","do","dy","ky","ly","o","or","s","shckh","so","sy","yk"],[2322,3074,5772,6148,3450,6900,330,5772,6524,1194,40028,2322,3450,66,2830,31004,3450,3074,34500,3450]],
  "D1": [["al","an","chl","chs","cl","cth","d","da","do","dy","ky","ly","or","s","so","sy","yk"],[2444,3168,5974,6336,3530,7060,2082,3168,1358,41456,2444,3530,2988,33854,3168,35300,3530]],
  "D3": [["al","an","chl","chs","cl","cth","cthy","d","da","do","dy","ky","o","or","s","shckh","so","sy","yk"],[2426,3138,6276,6276,3494,6988,26,5920,6632,1358,41440,2426,290,3006,36034,3494,3138,34940,3494]],
  "D4": [["al","an","chl","chs","cl","cth","cthy","d","da","do","dy","ky","ly","o","ol","or","s","shckh","so","sy"],[2492,3170,6340,2831,3509,7018,1612,5662,3170,1475,34989,2492,3509,119,238,3408,37380,3509,3170,35090]],
  "E4": [["al","chl","chs","cl","cth","cthy","d","da","do","dy","ky","ly","or","s","shckh","so","sy","yk"],[2441,5968,6330,3527,7054,259,5606,6692,2079,41414,2441,3527,2979,28837,3527,3165,31743,3527]],
  "F4": [["al","an","chl","chs","cl","cth","d","da","do","dy","ky","ly","or","s","shckh","so","sy","yk"],[2357,3089,5812,6178,3455,6910,5812,6544,1259,34506,2723,3455,3045,34623,3455,3089,31095,3455]],
  "G1": [["al","an","chl","cho","chs","cl","cth","d","da","do","dy","ky","ly","or","s","shckh","so","sy","yk"],[2353,3081,5798,1430,6526,3445,6890,5798,6526,1261,37505,2353,3445,2691,34567,3445,3081,34450,3445]],
  "G4": [["al","an","chl","chs","cl","cth","cthy","d","da","do","dy","ky","ly","or","s","shckh","so","sy","yk"],[2412,3144,5922,6288,3510,7020,348,5556,6654,1314,37944,2412,3510,3210,36180,3510,3144,35100,3510]],
  "O1": [["al","an","chl","chs","cl","cth","d","da","do","dy","ky","ly","ol","or","s","shckh","so","sy","yk"],[3074,3074,5816,6148,3406,6812,5484,6480,1414,40380,2410,3406,1832,172,24186,3406,3406,23842,3406]],
  "Q1": [["al","an","chl","chs","cl","cth","cthy","d","da","do","dy","ky","ly","or","s","shckh","so","sy","yk"],[2438,3128,5911,3128,3473,3473,805,2093,6601,1403,37559,2438,3473,4554,24403,3473,3128,34730,3473]]
};

const cut = new Map();
export function letters(w) {
  let g = cut.get(w);
  if (!g) cut.set(w, g = w.match(/cth|ckh|cph|cfh|ch|sh|[a-z]/g) || []);
  return g;
}
const last = (a) => a[a.length - 1];
const TALL = new Set(['k', 't', 'p', 'f', 'cth', 'ckh', 'cph', 'cfh']);
const CORE = new Set(['ch', 'sh', ...TALL]);
const STYLE = ['t', 'sh', 'q', 'dy'];

function family(w) {
  if (/^(ch|sh|cth|ckh|cph|cfh)o(l|r)$/.test(w)) return 'banc+o+l/r';
  const bench = /(ch|sh)e+(dy|y)$/.test(w);
  if (/[ktpf]e+(dy|y)$/.test(w) && !bench) return 'gallows+e+dy/y';
  if (bench) return 'banc+e+y/dy';
  if (/a?i+n$/.test(w)) return '-aiin/-ain';
  return 'altres';
}

function splitFront(w) {
  if (w[0] === 'a' || w[0] === 'o') return ['nu', w];
  const two = w.slice(0, 2);
  if (two === 'da' || two === 'do') return ['d', w.slice(1)];
  if (two === 'sa' || two === 'so') return ['s', w.slice(1)];
  if (two === 'qo') return ['q', w.slice(1)];
  return [null, null];
}
const FRONT = { nu: '', d: 'd', s: 's', q: 'q' };

export class Writer {
  /** T is data/fake-tables.json, seed a whole number, change any settings to use in place of the usual ones. */
  constructor(T, seed, change = {}) {
    this.T = T;
    const p = this.p = { fast: 0, slow: 0, patch: 0, across: 1, down: 1, wide: 0, tall: 8, side: 0, tired: 0, skip: '', longer: 0, line: 1, requ: 0, recall: 0, stay: 0, fade: 10, seen: 0, slip: 0, ...T.settings, ...change };
    this.sigLine = p.sigma_line * p.line;
    this.sigTallLine = p.sigma_g0_line * p.line;
    this.sigLen = p.sigma_len * p.line;
    this.state = seed >>> 0;
    this.choiceState = (seed ^ 0xd54ab012) >>> 0;
    this.yWeight = 1;
    this.spare = null;
    this.sums = new Map();
    this.marked = new Map();
    this.sheets = new Map();
    this.plantPages = new Map();
    this.plantCounts = new Map();
    this.after = new Map();
    this.pageNo = 0;
    this.dims = T.letters.length + (p.longer ? 1 : 0);
    this.total = Object.values(T.words).reduce((a, b) => a + b, 0);
    this.top = new Set(T.top);
    this.slots = T.slots.map((s) => new Set(s));
  }

  random() {
    let t = this.state = (this.state + 0x6D2B79F5) >>> 0;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  }

  normal(size = 1) {
    if (this.spare !== null) { const v = this.spare; this.spare = null; return v * size; }
    const r = Math.sqrt(-2 * Math.log(1 - this.random())), a = 2 * Math.PI * this.random();
    this.spare = r * Math.sin(a);
    return r * Math.cos(a) * size;
  }

  below(n) { return Math.floor(this.random() * n); }

  pick(list, weights) {
    let sum = 0;
    for (const x of weights) sum += x;
    let r = this.random() * sum;
    for (let i = 0; i < list.length; i++) if ((r -= weights[i]) < 0) return list[i];
    return last(list);
  }

  /** A counted table as names, weights and their sum. */
  counts(c) {
    let e = this.sums.get(c);
    if (!e) {
      const k = Object.keys(c), w = Object.values(c);
      this.sums.set(c, e = { k, w, sum: w.reduce((a, b) => a + b, 0) });
    }
    return e;
  }

  table(l, end) {
    const T = this.T, e = end ? '_end' : '';
    return T['part' + e][l.hand + ' ' + l.section] || T['hand' + e][l.hand] || T['lang' + e][l.lang] || T['lang' + e]['*'];
  }

  nextLetter(tab, a, b, g, style) {
    let c = tab[a + ' ' + b];
    if (!c || this.counts(c).sum < 5) c = this.T.back[(a[0] === '<' ? '*' : a) + ' ' + b] || c;
    if (!c) return '$';
    const { k, w } = this.counts(c), p = this.p, first = g.length === 0, before = last(g), drift = style.drift || 0, out = new Array(k.length);
    for (let i = 0; i < k.length; i++) {
      const x = k[i];
      let v = w[i];
      if (x === 't' && c.k) v *= Math.exp(style.t);
      else if (x === 'sh' && c.ch) v *= Math.exp(style.sh);
      else if (x === 'q' && first) v *= Math.exp(style.q);
      else if (x === 'd' && before === 'e') v *= Math.exp(style.dy);
      else if (x === 'e' && CORE.has(before)) v *= Math.exp(style.e);
      else if (first && (x === 't' || x === 'k' || x === 'p' || x === 'f') && style.tall) v *= Math.exp(style.tall);
      else if (x === 'ch' && first && style.lastCh) v *= Math.exp(style.lastCh);
      if (drift) {
        if (first && (x === 'ch' || x === 'sh')) v *= Math.exp(-p.ld_bench * drift);
        else if (first && x === 'o') v *= Math.exp(p.ld_o * drift);
        else if (first && x === 'd') v *= Math.exp(p.ld_d * drift);
        else if (x === 'e' && CORE.has(before)) v *= Math.exp(-p.ld_e * drift);
      }
      out[i] = v;
    }
    return this.pick(k, out);
  }

  slotOk(w) {
    let at = -1;
    for (const x of w.match(/cth|ckh|cph|cfh|ch|sh|e+|i+|[a-z]/g)) {
      do at++; while (at < this.slots.length && !this.slots[at].has(x));
      if (at >= this.slots.length) return false;
    }
    return true;
  }

  drawWord(tab, A, style) {
    let w = '';
    for (let t = 0; t < 15; t++) {
      const g = [];
      for (let j = 0; j < 13; j++) {
        const x = j === 0 ? this.nextLetter(tab, A, '_', g, style) : j === 1 ? this.nextLetter(tab, A, g[0], g, style) : this.nextLetter(tab, g[j - 2], g[j - 1], g, style);
        if (x === '$') break;
        g.push(x);
      }
      w = g.join('');
      if (!w || !this.slotOk(w)) continue;
      if (g.filter((x) => TALL.has(x)).length >= 2 && this.random() < this.p.rej_2gall) continue;
      if (g.includes('e') && g.includes('i') && this.random() < this.p.rej_ei) continue;
      return w;
    }
    return w || 'o';
  }

  moodWord(tab, A, style) {
    const p = this.p, T = this.T, c = [], wt = [];
    for (let i = 0; i < p.n_tau; i++) {
      const w = this.drawWord(tab, A, style);
      let v = Math.exp(this.mood * ((-Math.log((T.words[w] || 0) + 1) - T.rare[0]) / T.rare[1]));
      if (p.ff_beta > 0 && A[0] === '<' && A.length > 1) v *= Math.exp(p.ff_beta * (this.top.has(w) ? 1 : -p.ff_gamma) * (T.pull[A.slice(1) + ' ' + letters(w)[0]] ?? -3));
      if (this.starEndings && /[ktpf]e+d?y$/.test(w)) v *= 1.5;
      c.push(w);
      wt.push(v);
    }
    return this.pick(c, wt);
  }

  newWord(tab, A, style) {
    if (!this.once && !this.p.patch && !this.p.wide && !this.p.tired) return this.moodWord(tab, A, style);
    const c = [];
    for (let i = 0; i < 5; i++) c.push(this.moodWord(tab, A, style));
    return this.pick(c, c.map((w) => {
      let weight = 1;
      if (this.once && w !== this.previous) {
        if (this.plantPicks) {
          if (this.plantPicks.has(w)) weight = this.once.has(w) ? 2 : 1.25;
        } else {
          if (this.once.get(w) === 1) weight = this.p.sheetWords ? 2 : 4;
          if (this.previousPlant?.get(w) === 1) weight = 4;
        }
      }
      return this.like(w) * weight;
    }));
  }

  /* The habits: liking some letters for a while, and going easy on the ones a line has used. */

  marks(w) {
    let z = this.marked.get(w);
    if (!z) {
      const T = this.T, m = w.slice(1, -1);
      z = T.letters.map((c, i) => this.p.skip.includes(c) ? 0 : (m.split(c).length - 1 - T.mean[i]) / T.spread[i]);
      if (this.p.longer) z.push(this.p.longer * (w.length - T.size[0]) / T.size[1]);
      this.marked.set(w, z);
    }
    return z;
  }

  pageToss() {
    this.choiceState = (Math.imul(1664525, this.choiceState) + 1013904223) >>> 0;
    return this.choiceState >= 2147483648 ? 2 : 0.5;
  }

  like(w) {
    const z = this.marks(w), p = this.p, n = this.dims;
    let v = 0;
    if (p.patch) { const f = this.patches[this.row][this.at]; let s = 0; for (let i = 0; i < n; i++) s += f[i] * z[i]; v += p.patch * s; }
    if (p.wide) { const f = this.long[this.row]; let s = 0; for (let i = 0; i < n; i++) s += f[i] * z[i]; v += p.wide * s; }
    const far = this.used.length - 3;
    if (p.tired && far > 0) {
      let s = 0;
      for (let j = 0; j < far; j++) for (let i = 0; i < n; i++) s += this.used[j][i] * z[i];
      v -= p.tired * s / far;
    }
    const weight = Math.exp(Math.max(-6, Math.min(6, v)));
    return this.yWeight !== 1 && w.endsWith('y') ? weight * this.yWeight : weight;
  }

  /** Random numbers blurred so that two places a distance d apart are alike by exp(-(d / reach) squared). */
  blurred(n, reach, half, make) {
    const k = [];
    for (let i = -half; i <= half; i++) k.push(Math.exp(-((i / Math.max(.05, reach / 2)) ** 2) / 2));
    const size = Math.sqrt(k.reduce((a, b) => a + b * b, 0)), rows = [];
    for (let i = 0; i < n + 2 * half; i++) rows.push(make());
    const out = [];
    for (let i = 0; i < n; i++) {
      const o = new Float64Array(rows[0].length);
      for (let j = 0; j < k.length; j++) { const r = rows[i + j], f = k[j] / size; if (f > 1e-7) for (let q = 0; q < o.length; q++) o[q] += f * r[q]; }
      out.push(o);
    }
    return out;
  }

  freshPage(l, count) {
    const p = this.p, n = this.dims, noise = (size) => { const a = new Float64Array(size); for (let i = 0; i < size; i++) a[i] = this.normal(); return a; };
    this.pageNo++;
    this.hand = l.hand;
    this.leaf = parseInt((l.page.match(/\d+/) || [0])[0], 10);
    if (p.patch) {
      const W = 60, rows = this.blurred(count, p.down, 15, () => noise(W * n));
      this.patches = rows.map((r) => {
        let i = -1;
        const cols = [];
        for (let c = 0; c < W; c++) cols.push(r.subarray(c * n, c * n + n));
        return this.blurred(30, p.across, 15, () => cols[++i]);
      });
    }
    if (p.wide) this.long = this.blurred(count, p.tall, 45, () => noise(n));
  }

  remember(ws) {
    const p = this.p;
    if (!ws.length || !p.recall) return null;
    let t = this.trail;
    this.trail = null;
    if (t && t.i + 1 < t.ws.length && this.random() < p.stay) t = { ws: t.ws, i: t.i + 1 };
    else if (this.random() < p.recall) {
      const c = [], wt = [];
      for (const x of this.after.get(last(ws)) || []) {
        if (p.earlierPairs && x.n === this.pageNo) continue;
        const v = x.hand === this.hand ? 2 ** (-(this.pageNo - x.n) / p.fade) : Math.abs(x.leaf - this.leaf) < 2 ? p.seen : 0;
        if (v > 1e-6) { c.push(x); wt.push(v); }
      }
      if (!c.length) return null;
      t = this.pick(c, wt);
    } else return null;
    const w = t.ws[t.i];
    if (this.random() < p.slip) return this.modify(w);
    this.trail = t;
    return w;
  }

  /* Copying a word from the page. */

  contactOk(w) {
    const g = [...letters(w), '$'], T = this.T, min = this.p.mod_contact;
    if (g.length >= 2 && ((T.back['* ' + g[0]] || {})[g[1]] || 0) < min) return false;
    for (let j = 2; j < g.length; j++) if (((T.lang['*'][g[j - 2] + ' ' + g[j - 1]] || {})[g[j]] || 0) < min) return false;
    return true;
  }

  modify(w) {
    const T = this.T, g = letters(w), [ns, ni, nd] = T.edits, tall = (a) => a.filter((x) => TALL.has(x)).length;
    for (let t = 0; t < this.p.mod_tries; t++) {
      const r = this.random() * (ns + ni + nd), h = g.slice();
      if (r < ns) {
        const i = this.below(h.length), c = T.change[h[i]];
        if (!c) continue;
        const e = this.counts(c);
        h[i] = this.pick(e.k, e.w);
      } else if (r < ns + ni) {
        const e = this.counts(T.add);
        h.splice(this.below(h.length + 1), 0, this.pick(e.k, e.w));
      } else {
        if (h.length < 2) continue;
        h.splice(this.below(h.length), 1);
      }
      const v = h.join('');
      if (v === w || !this.slotOk(v) || !this.contactOk(v)) continue;
      if (tall(h) >= 2 && tall(g) < 2 && this.random() < this.p.rej_2gall) continue;
      return v;
    }
    return w;
  }

  /** The form a word has inside a line, for one that ends the way words do at the end of a line. */
  open(w) {
    if (w.endsWith('m')) {
      const s = w.slice(0, -1), n = this.T.open;
      return (n[s + 'iin'] || 0) >= (n[s + 'in'] || 0) ? s + 'iin' : s + 'in';
    }
    if (/[lrs]y$/.test(w)) return w.slice(0, -1);
    if (w.endsWith('g')) return w.slice(0, -1) + 'y';
    return w;
  }

  close(w, odds, scale = 1) {
    for (const pair in odds) {
      const [o, c] = pair.split(' ');
      if (!w.endsWith(o) || w.endsWith(c)) continue;
      let v = odds[pair] * scale;
      if (c === 'g') {
        const g = letters(w);
        if (g.length > 1) v = Math.min(1, v * (this.T.yg[g[g.length - 2]] ?? 1));
      } else if (o === 'iin') v = 1 - (1 - v) * (1 - (odds['in m'] || 0) * scale);
      return this.random() < v ? w.slice(0, -o.length) + c : w;
    }
    return w;
  }

  copyWord(l, i, ws, seen, li, tab, A, style, firstLine) {
    const p = this.p, T = this.T, c = tab[A + ' _'] || {}, sum = this.counts(c).sum || 1;
    const wt = seen.map((s) => Math.exp(-(li - s.li) / p.tau) * (li - s.li === 1 && Math.abs(s.i - i) <= 1 ? p.vert_bonus : 1) * ((c[letters(s.w)[0]] || 0) / sum + 1e-4)
      * (s.li === li && s.i === i - 1 ? (T.family[family(s.w)] ?? 1) * p.adj_boost : 1) * this.like(s.w) * (p.side ? Math.exp(-(((s.i - i) / p.side) ** 2)) : 1));
    let w = this.pick(seen, wt).w, edited = false;
    if (firstLine || this.random() < p.r_mod) { const v = this.modify(w); edited = v !== w; w = v; }
    if (i < l.n - 1 && this.random() < p.declose_p) w = this.open(w);
    if (l.gap.has(i) && w.startsWith('qo') && this.random() < p.gap_noq) w = w.slice(1);
    if ((edited || this.random() < p.requ) && !l.gap.has(i)) {
      const [k, core] = splitFront(w);
      if (k) {
        const a = last(letters(last(ws))), b = letters(core).slice(0, 2).join('');
        let f = T.front[a + ' ' + b];
        if (!f || this.counts(f).sum < 8) f = T.front_back[a + ' ' + b.slice(0, 1)];
        if (f) {
          const e = this.counts(f), x = this.pick(e.k, e.k.map((q, j) => e.w[j] * (q === 'q' ? Math.exp(style.q) : 1)));
          if (!(x === 'q' && core[0] !== 'o')) w = FRONT[x] + core;
        }
      }
    }
    if (!firstLine && this.random() < p.pf_back) w = w.replaceAll('cph', 'ckh').replaceAll('cfh', 'cth').replaceAll('p', 'k').replaceAll('f', 't');
    return w;
  }

  openingWord(l, i, tab, A, style, firstLine, lean) {
    const word = this.inventWord(l, i, tab, A, style, firstLine, lean);
    const signs = letters(word), state = this.state, spare = this.spare;
    // Draw the alternative separately so a failed search leaves the next draw alone.
    this.state = (state ^ 0x94d049bb) >>> 0;
    try {
      for (let j = 0; j < 8; j++) {
        const other = this.inventWord(l, i, tab, A, style, firstLine, lean);
        const parts = letters(other);
        if (parts[0] === signs[0]) return parts.length > signs.length ? other : word;
      }
      return word;
    } finally {
      this.state = state;
      this.spare = spare;
    }
  }

  inventWord(l, i, tab, A, style, firstLine, lean) {
    const p = this.p, T = this.T, end = i === l.n - 1, tb = end && l.n > 1 ? this.table(l, true) : tab, by = T.lengths[i === 0 ? 'first' : end ? 'last' : 'mid'] || {};
    const short = p.shortInside && l.hand === '1' && l.section === 'herbal' &&
      i > 0 && !end && !l.gap.has(i) && !l.gap.has(i + 1);
    const c = [], wt = [];
    for (let j = 0; j < p.len_cands; j++) {
      const w = this.newWord(tb, A, style), n = letters(w).length;
      c.push(w);
      const weight = by[Math.min(n, 10)] ?? 1;
      const lengthWeight = short && (n === 1 || n === 2) ? weight * 1.5 : weight;
      wt.push(Math.exp(lean * (n - 4.8)) * lengthWeight * (firstLine && i > 0 && (T.words[w] || 0) >= p.fl_rare_min * this.total ? Math.exp(-p.fl_rare) : 1));
    }
    let w = this.pick(c, wt);
    if (i === 0 && !l.ps && this.above && letters(w)[0] === this.above && this.random() < Math.min(1, p.avoid_scale * (T.avoid[this.above] ?? .4))) {
      for (let t = 0; t < 6; t++) {
        const v = this.newWord(tab, A, style);
        if (letters(v)[0] !== this.above) { w = v; break; }
      }
    }
    return w;
  }

  pictureWord(l, i, tab, A, style, firstLine, lean) {
    const first = this.inventWord(l, i, tab, A, style, firstLine, lean);
    if (letters(first).length <= 2) return first;
    const state = this.state, spare = this.spare;
    this.state = (state ^ 0x415a63bf) >>> 0;
    try {
      const second = this.inventWord(l, i, tab, A, style, firstLine, lean);
      if (letters(second).length <= 2) return second;
      const list = this.p.pictureList && pictureLists[l.sheet];
      if (!list) return first;
      this.state = (state ^ 0x203a51ef) >>> 0;
      return this.random() < 1 / 16 ? this.pick(...list) : first;
    } finally {
      this.state = state;
      this.spare = spare;
    }
  }

  /** Letters p and f, which the first line of a paragraph likes. */
  flourish(w) {
    if (w.includes('ckh') || w.includes('cth')) return w.replaceAll('ckh', 'cph').replaceAll('cth', 'cfh');
    if (!(w.includes('k') || (w.includes('t') && this.random() < this.p.pf_f))) return w;
    const j = w.includes('k') ? w.indexOf('k') : w.indexOf('t'), rest = w.slice(j + 1);
    if (rest[0] === 'a' && this.random() > this.p.pf_a) return w;
    return w.slice(0, j) + (w[j] === 'k' ? 'p' : 'f') + (rest[0] === 'e' ? 'ch' + rest.slice(1) : rest);
  }

  /** Center the preference on the line length a typical word sees on this page. */
  lineRoom(lines) {
    const rows = lines.filter(([, , end, gaps]) => !end && !gaps.length);
    const words = rows.reduce((s, [n]) => s + n, 0) || 1;
    const mean = rows.reduce((s, [n]) => s + n * n, 0) / words;
    const sd = Math.sqrt(rows.reduce((s, [n]) => s + n * (n - mean) ** 2, 0) / words);
    return lines.map(([n, , end, gaps]) => end || gaps.length || sd < 1e-8 ? 0
      : this.p.room * Math.max(-2, Math.min(2, (n - mean) / sd)));
  }

  /** One page of the book's layout, by its place in T.pages. Pages written before it are remembered. */
  page(at) {
    const p = this.p, T = this.T, [page, sheet, lang, hand, section] = T.pages[at], info = { page, sheet, lang, hand, section };
    this.starEndings = p.starEndings && hand === '3' && section === 'stars';
    if (p.plantY && p.plantFavorites && !p.secondTurn && !p.sheetWords) {
      // Reserve the first draw on each sheet for the sheet comparison.
      if (!this.sheets.has(sheet)) this.pageToss();
      const flip = this.pageToss();
      this.yWeight = hand === '1' && section === 'herbal' ? flip : 1;
    } else {
      this.yWeight = 1;
    }
    if (!this.sheets.has(sheet)) {
      const s = { mood: this.normal(p.sigma_tau), e: p.sheet_k * this.normal(p.sigma_e), tall: this.normal(p.sigma_g0_pg) };
      for (const d of STYLE) s[d] = p.sheet_k * this.normal(p.sigma_style);
      this.sheets.set(sheet, s);
    }
    const S = this.sheets.get(sheet), seen = [], out = [];
    this.mood = S.mood;
    const plant = hand === '1' && section === 'herbal';
    this.plantPicks = null;
    if (plant && p.plantFavorites && !p.secondTurn && !p.sheetWords) {
      const ranked = [...this.plantCounts.keys()].filter(w => this.plantCounts.get(w) >= 2);
      ranked.sort((a, b) => this.plantCounts.get(b) - this.plantCounts.get(a) || (a < b ? -1 : a > b ? 1 : 0));
      this.plantPicks = new Set(ranked.slice(1, 12));
    }
    this.once = (p.secondTurn || this.plantPicks) && plant ? new Map() : null;
    // Use a prior page only where both this sheet and another have been seen.
    this.previousPlant = p.sheetWords && this.once && this.plantPages.size > 1
      ? this.plantPages.get(sheet) : null;
    this.above = null;
    this.freshPage(info, T.lines[at].length);
    let dev = { t: 0, sh: 0, q: 0, dy: 0, e: 0 };
    const tab = this.table(info, false);
    const room = p.room ? this.lineRoom(T.lines[at]) : null;
    T.lines[at].forEach(([n, ps, pe, gaps, locus], li) => {
      const l = { ...info, n, ps, pe, gap: new Set(gaps) }, style = {}, ws = [];
      this.row = li;
      this.at = 0;
      this.used = [];
      this.trail = null;
      if (ps) { this.above = null; dev = { t: 0, sh: 0, q: 0, dy: 0, e: 0 }; }
      for (const d of [...STYLE, 'e']) style[d] = S[d] + (dev[d] = p.rho_line * dev[d] + this.normal(this.sigLine));
      const tall = S.tall + this.normal(this.sigTallLine) - (p.sigma_g0_pg ** 2 + this.sigTallLine ** 2) / 2 + p.g0_mu, lean = this.normal(this.sigLen) - (room ? room[li] : 0), firstLine = ps === 1;
      if (firstLine) { style.t += p.fl_t; style.sh += p.fl_sh; style.e += p.fl_e; }
      if (pe === 1 && !firstLine) { style.q += p.ll_q; style.lastCh = p.ll_ch; }
      for (let i = 0; i < n; i++) {
        const A = i === 0 ? (firstLine ? '¶' : '^') : l.gap.has(i) ? '|' : '<' + last(letters(ws[i - 1]));
        style.tall = i > 0 ? tall : 0;
        style.drift = n >= 3 && i > 0 && i < n - 1 && !l.gap.has(i) && !l.gap.has(i + 1) ? i / (n - 1) - .5 : 0;
        if (this.once) {
          // A line ending can change after the writer has picked its last word.
          this.once.clear();
          for (const s of seen) this.once.set(s.w, (this.once.get(s.w) || 0) + 1);
          this.previous = seen.length ? last(seen).w : null;
        }
        let w = this.remember(ws);
        if (w === null && i > 0 && seen.length && this.random() < p.r_copy * (firstLine ? p.first_copy : 1)) w = this.copyWord(l, i, ws, seen, li, tab, A, style, firstLine);
        if (w === null) {
          const choose = p.longStart && firstLine && i === 0 && n > 1 && section !== 'pharmaceutical';
          const picture = p.tinyGap && hand === '1' && section === 'herbal' && i > 0 && l.gap.has(i + 1);
          const make = choose ? this.openingWord : picture ? this.pictureWord : this.inventWord;
          w = make.call(this, l, i, tab, A, style, firstLine, lean);
        }
        if (firstLine && i > 0 && this.random() < p.p_pf) w = this.flourish(w);
        ws.push(w);
        this.used.push(this.marks(w));
        this.at = Math.min(this.at + 1, 29);
        seen.push({ w, li, i });
      }
      if (pe === 1) ws[n - 1] = this.close(ws[n - 1], T.close.par, p.par_scale);
      else {
        const b = T.bins.find((x) => x[0] <= n && n <= x[1]);
        ws[n - 1] = this.close(ws[n - 1], T.close.hand_n[hand + ' ' + b[0]] || T.close.hand[hand] || T.close.line);
      }
      for (let i = 2; i < n; i++) if (l.gap.has(i)) ws[i - 1] = this.close(ws[i - 1], T.close.gap, p.gap_scale);
      this.above = letters(ws[0])[0];
      ws.forEach((w, i) => { seen[seen.length - n + i].w = w; });
      for (let i = 1; i < n; i++) {
        if (!this.after.has(ws[i - 1])) this.after.set(ws[i - 1], []);
        this.after.get(ws[i - 1]).push({ ws, i, n: this.pageNo, hand, leaf: this.leaf });
      }
      out.push({ ws, gaps: l.gap, start: firstLine, end: pe === 1, locus });
    });
    if (this.plantPicks) {
      for (const { w } of seen) this.plantCounts.set(w, (this.plantCounts.get(w) || 0) + 1);
    }
    if (p.sheetWords && this.once) {
      const counts = new Map();
      for (const { w } of seen) counts.set(w, (counts.get(w) || 0) + 1);
      this.plantPages.set(sheet, counts);
    }
    return out;
  }
}
