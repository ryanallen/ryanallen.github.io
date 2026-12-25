// Snow for the days around Christmas. index.html loads this file only in season (or with ?snow).
// Flakes fall behind the whole page and move with the pointer. Snow settles on the light bar under
// the name. Moving the pointer through it rolls a ball, dragging a ball picks it up, and a ball
// dropped on a bigger one makes a snowman, which looks at the pointer.
(() => {
  const hero = document.getElementById('top'), bar = lockup.querySelector('.bar');
  const css = document.createElement('style');
  css.textContent = `
    body { background: none; }
    .snow-sky { position: fixed; inset: 0; width: 100%; height: 100%; z-index: -1; pointer-events: none; }
    .snow-sky[hidden] { display: none; }
    .snow-play { position: absolute; z-index: 3; pointer-events: none; }
    .snow-grab, .snow-grab * { cursor: grab !important; }
    .snow-hold, .snow-hold * { cursor: grabbing !important; user-select: none; -webkit-user-select: none; }
    @media (prefers-reduced-motion: reduce) { .snow-sky, .snow-play { display: none; } }`;
  document.head.appendChild(css);
  const canvas = (name, parent) => {
    const c = document.createElement('canvas');
    c.className = name; c.setAttribute('aria-hidden', 'true'); parent.appendChild(c);
    return c;
  };
  const sky = canvas('snow-sky', document.body);
  const play = canvas('snow-play', lockup), cx = play.getContext('2d');
  const TAU = Math.PI * 2, between = (a, b) => a + Math.random() * (b - a);
  const limit = (v, a, b) => Math.max(a, Math.min(b, v));

  // ---- Drawing the flakes ----
  // Four numbers a flake: x, y, radius and turn. This also runs inside the worker, so it uses nothing from outside.
  function drawFlakes(cx, list, vw, vh, w, h) {
    const c = cx.canvas;
    if (c.width !== w || c.height !== h) { c.width = w; c.height = h; }
    cx.setTransform(w / vw, 0, 0, h / vh, 0, 0);
    cx.clearRect(0, 0, vw, vh);
    cx.fillStyle = 'rgba(242,241,237,.72)';
    cx.beginPath();
    for (let i = 0; i < list.length; i += 4) {
      cx.moveTo(list[i] + list[i + 2], list[i + 1]);
      cx.ellipse(list[i], list[i + 1], list[i + 2] * 1.15, list[i + 2] * .85, list[i + 3], 0, Math.PI * 2);
    }
    cx.fill();
  }
  // Without a GPU, painting a canvas as big as the window holds up everything else on the page. A
  // worker paints it on its own thread. Browsers that can't do that paint it here.
  let painter = null, skyCx = null, list = new Float32Array(0);
  try {
    if (sky.transferControlToOffscreen) {
      const url = URL.createObjectURL(new Blob([`${drawFlakes}
        let cx;
        onmessage = ({ data }) => {
          if (data.canvas) { cx = data.canvas.getContext('2d'); return; }
          drawFlakes(cx, ...data);
          postMessage(data[0], [data[0].buffer]);
        };`], { type: 'text/javascript' }));
      const worker = new Worker(url), off = sky.transferControlToOffscreen();
      worker.postMessage({ canvas: off }, [off]);
      // The list comes back when its drawing is done, so drawings never queue up.
      worker.onmessage = e => { list = e.data; };
      painter = worker;
    }
  } catch { /* Painted here instead. */ }
  if (!painter) skyCx = sky.getContext('2d');

  // ---- Falling flakes, in window coordinates ----
  let vw = 0, vh = 0, skyW = 0, skyH = 0, density = 0, flakes = [];
  const mouse = { x: -9999, y: -9999, vx: 0, vy: 0, at: 0 };
  const flake = (anywhere = false) => {
    const near = Math.random();
    return { x: between(-20, vw + 20), y: anywhere ? between(0, vh) : between(-30, -4), r: .6 + near * 1.1,
      fall: 24 + near * 38, vx: 0, vy: 24 + near * 38, sway: between(0, TAU) };
  };
  function sizeSky() {
    vw = innerWidth; vh = innerHeight;
    // One canvas pixel per screen pixel, or per 2x2 block on dense screens. Any other scale makes
    // browsers without a GPU resample the whole window every time the flakes move.
    const ratio = density = devicePixelRatio || 1, d = ratio >= 2 ? ratio / 2 : ratio;
    skyW = Math.round(vw * d); skyH = Math.round(vh * d);
    const count = Math.round(limit(vw * vh / 9500, 40, 170));
    flakes = flakes.filter(f => f.x < vw + 20 && f.y < vh).slice(0, count);
    while (flakes.length < count) flakes.push(flake(true));
  }
  function moveFlakes(dt, now) {
    // Positions are kept from the last resize and scroll. Reading them here would force the page to lay out again.
    const landing = heroSeen && ready, left = lockX + barX - rolledX, line = lockY + barY - rolledY;
    const stirring = now - mouse.at < 120, settle = 1 - Math.exp(-dt * 1.6);
    const wind = Math.sin(now / 7000) * 9;
    if (list && list.length !== flakes.length * 4) list = new Float32Array(flakes.length * 4);
    for (let i = 0; i < flakes.length; i++) {
      let f = flakes[i];
      if (stirring) {
        const dx = f.x - mouse.x, dy = f.y - mouse.y, d = Math.hypot(dx, dy);
        if (d < 150) {
          const k = (1 - d / 150) ** 2, push = Math.min(Math.hypot(mouse.vx, mouse.vy), 900) * .9;
          f.vx += (mouse.vx * 3.2 + dx / (d + 1) * push) * k * dt;
          f.vy += (mouse.vy * 3.2 + dy / (d + 1) * push) * k * dt;
        }
      }
      f.vx += (wind + Math.sin(now / 1300 + f.sway) * 10 - f.vx) * settle;
      f.vy += (f.fall - f.vy) * settle;
      const before = f.y;
      f.x += f.vx * dt; f.y += f.vy * dt;
      if (landing && f.x > left && f.x < left + W) {
        const at = f.x - left, top = line - height(at);
        if (before <= top && f.y >= top) {
          // Once the snow is deep enough, flakes melt into it.
          if (height(at) < caps[Math.round(at / COL)] * 1.15) pile(at, 18, 14, 12);
          f = flakes[i] = flake();
        }
      }
      if (f.y > vh + 6 || f.x < -40 || f.x > vw + 40) f = flakes[i] = flake();
      if (list) { list[i * 4] = f.x; list[i * 4 + 1] = f.y; list[i * 4 + 2] = f.r; list[i * 4 + 3] = f.sway; }
    }
    if (!painter) drawFlakes(skyCx, list, vw, vh, skyW, skyH);
    else if (list) { painter.postMessage([list, vw, vh, skyW, skyH], [list.buffer]); list = null; }
  }

  // ---- Snow on the bar. x runs 0 to W along it, y is 0 at the bar and negative above. ----
  const COL = 3;
  let W = 0, barX = 0, barY = 0, lockX = 0, lockY = 0, rolledX = scrollX, rolledY = scrollY, H = [], caps = [], maxR = 0, filled = false;
  let ready = false, dirty = true, stir = 0, grown = 0;
  let stacks = [];  // standing: { x, base, balls: [bottom, ..., top] }
  let loose = [];   // falling: the same with y (center of the bottom ball) and vy
  let held = null, bits = [];
  const height = x => H[limit(Math.round(x / COL), 0, H.length - 1)] || 0;
  function sizeBar() {
    const width = bar.offsetWidth;
    barX = bar.offsetLeft; barY = bar.offsetTop; dirty = true;
    lockX = lockup.offsetLeft; lockY = lockup.offsetTop;
    if (!width || width === W) return;
    const scale = W ? width / W : 1, old = H;
    W = width; maxR = limit(W * .16, 24, 60);
    const n = Math.floor(W / COL) + 1, deep = limit(W * .045, 9, 19), a = between(0, 9), b = between(0, 9);
    caps = Array.from({ length: n }, (_, i) => {
      const x = i * COL, end = limit(Math.min(x, W - x) / 14, 0, 1);
      return deep * (1 + .16 * Math.sin(x / 41 + a) + .1 * Math.sin(x / 17 + b)) * Math.sqrt(1 - (1 - end) ** 2);
    });
    H = caps.map((_, i) => old.length ? old[Math.min(old.length - 1, Math.round(i / n * old.length))] : 0);
    for (const s of stacks) s.x = limit(s.x * scale, 0, W);
  }
  // Puts an area of snow down around x.
  function pile(x, spread, area, settle = 40) {
    const from = Math.max(0, Math.ceil((x - spread) / COL)), to = Math.min(H.length - 1, Math.floor((x + spread) / COL));
    let sum = 0;
    for (let i = from; i <= to; i++) sum += 1 - ((i * COL - x) / spread) ** 2;
    for (let i = from; i <= to; i++) H[i] = Math.min(H[i] + area / COL * (1 - ((i * COL - x) / spread) ** 2) / (sum || 1), 44);
    stir = Math.max(stir, settle); dirty = true;
  }
  // Takes the snow between two points and returns its area.
  function scoop(a, b, most) {
    let got = 0;
    for (let i = Math.max(0, Math.ceil(a / COL)); i <= Math.min(H.length - 1, Math.floor(b / COL)); i++) {
      const take = limit(H[i] - 1.6, 0, (most - got) / COL);
      H[i] -= take; got += take * COL;
    }
    stir = 40; dirty = true;
    return got;
  }
  // Steep snow slides down and small bumps smooth out. The outer sides of both ends stay steep, so they look rounded.
  function slump() {
    for (let pass = 0; pass < 3; pass++) for (let i = 1; i < H.length; i++) {
      const d = H[i] - H[i - 1], end = i < 6 ? d > 0 : i > H.length - 6 && d < 0;
      const over = Math.abs(d) - COL * (end ? 3 : .8);
      const m = (over > 0 ? over / 3 * Math.sign(d) : 0) + (end ? 0 : d * .04);
      H[i] -= m; H[i - 1] += m;
    }
    H[0] = Math.min(H[0], 4); H[H.length - 1] = Math.min(H[H.length - 1], 4);
  }
  function grow(dt) {
    let full = true;
    for (let i = 0; i < H.length; i++) if (H[i] < caps[i]) {
      H[i] = Math.min(caps[i], H[i] + dt * (filled ? .3 : 1.1) * (.4 + .6 * caps[i] / 19));
      full = false; dirty = true;
    }
    if (full) filled = true;
  }

  // ---- Balls ----
  const ball = r => ({ r, turn: between(0, TAU), a: between(0, TAU), b: between(0, TAU) });
  // Center height of each ball in a stack, given the bottom one's.
  function centers(s) {
    let y = s.y ?? -s.base - s.balls[0].r * .92;
    return s.balls.map((b, i) => i ? (y -= (s.balls[i - 1].r + b.r) * .84) : y);
  }
  function hit(p, slack = 5) {
    for (const s of stacks) {
      const ys = centers(s);
      for (let i = s.balls.length - 1; i >= 0; i--)
        if (Math.hypot(p.x - s.x, p.y - ys[i]) < s.balls[i].r + slack) return { s, i };
    }
    return null;
  }
  // Rolls a lone ball to x, picking up snow as it goes and stopping at its neighbors.
  function roll(s, x) {
    const b = s.balls[0], from = s.x;
    x = limit(x, 0, W);
    for (const o of stacks) if (o !== s) {
      const gap = (o.balls[0].r + b.r) * .94;
      if (o.x >= from) x = Math.min(x, Math.max(from, o.x - gap)); else x = Math.max(x, Math.min(from, o.x + gap));
    }
    if (x === from) return;
    const got = scoop(Math.min(from, x) - b.r * .5, Math.max(from, x) + b.r * .5, Math.PI * (maxR ** 2 - b.r ** 2));
    b.r = Math.min(maxR, Math.sqrt(b.r ** 2 + got / Math.PI));
    b.turn += (x - from) / b.r; s.x = x; s.base = Math.min(s.base, 1.6); dirty = true;
  }
  function puff(x, y, r) {
    for (let i = 0; i < 14; i++) { const a = between(Math.PI, TAU), v = between(30, 130);
      bits.push({ x: x + Math.cos(a) * r * .6, y: y + Math.sin(a) * r * .4, vx: Math.cos(a) * v, vy: Math.sin(a) * v, r: between(1, 2.6), life: 1 }); }
  }
  // Moves a falling stack. Returns false once it has landed or gone.
  function fall(s, dt) {
    dirty = true;
    s.vy += 1500 * dt; s.y += s.vy * dt;
    const b = s.balls[0];
    if (!s.missed) for (;;) {
      const on = stacks.find(o => Math.abs(o.x - s.x) < (o.balls[o.balls.length - 1].r + b.r) * .62);
      if (!on) break;
      const top = on.balls[on.balls.length - 1], y = centers(on).pop() - (top.r + b.r) * .84;
      if (s.y < y) return true;
      if (b.r > top.r * 1.04) {
        // Too heavy for the ball below, which is crushed back to loose snow.
        on.balls.pop();
        puff(on.x, y + b.r, top.r);
        if (!on.balls.length) stacks.splice(stacks.indexOf(on), 1);
        pile(on.x, top.r * 1.9, Math.PI * top.r ** 2 * .7);
        s.vy *= .4;
        continue;
      }
      on.balls.push(...s.balls);
      return false;
    }
    const inside = s.x > -b.r * .3 && s.x < W + b.r * .3;
    const base = Math.min(height(s.x) * .45, b.r * .5), rest = -base - b.r * .92;
    if (inside && !s.missed && s.y >= rest) {
      let x = limit(s.x, 0, W);
      for (const o of stacks) { const gap = (o.balls[0].r + b.r) * .94;
        if (Math.abs(o.x - x) < gap) x = o.x + (x < o.x ? -gap : gap); }
      if (x >= 0 && x <= W && stacks.every(o => Math.abs(o.x - x) > (o.balls[0].r + b.r) * .9)) {
        stacks.push({ x, base, balls: s.balls }); puff(x, 0, b.r * .7);
        return false;
      }
      s.missed = true;
    }
    if (!inside && s.y > 0) s.missed = true;
    const floor = hero.clientHeight - lockup.offsetTop - barY;
    if (s.y < floor - b.r) return true;
    puff(s.x, floor - 4, b.r);
    return false;
  }

  // ---- Pointer ----
  // The name's block tilts toward the pointer, so window points are turned back through that tilt.
  let spot = null, look = null, combed = 0, rolling = null, skipClick = false, tilt = null, tiltAt = 0;
  function local(e) {
    const r = hero.getBoundingClientRect(), hw = lockup.offsetWidth / 2, hh = lockup.offsetHeight / 2;
    let x = e.clientX - r.left - lockup.offsetLeft - hw, y = e.clientY - r.top - lockup.offsetTop - hh;
    // The tilt eases for 900 ms after it last changed; past that the same matrix holds.
    if (!tilt || performance.now() - tiltAt < 1000) {
      const t = getComputedStyle(lockup).transform;
      tilt = new DOMMatrix(t === 'none' ? '' : t);
    }
    if (!tilt.isIdentity) {
      const m = tilt;
      const a = m.m11 - x * m.m14, b = m.m21 - x * m.m24, c = m.m12 - y * m.m14, d = m.m22 - y * m.m24;
      const u = x * m.m44 - m.m41, v = y * m.m44 - m.m42, det = a * d - b * c;
      if (det) { x = (u * d - b * v) / det; y = (a * v - u * c) / det; }
    }
    return { x: x + hw - barX, y: y + hh - barY };
  }
  const inSnow = p => p.x > 0 && p.x < W && p.y < 9 && p.y > -height(p.x) - 9;
  function cursor(p) {
    hero.classList.toggle('snow-hold', !!held);
    hero.classList.toggle('snow-grab', !held && !!p && !!hit(p));
  }
  // Moving through the snow without pressing starts a ball or rolls the one it meets.
  function comb(from, p) {
    const steps = Math.max(1, Math.ceil(Math.abs(p.x - from.x) / 6));
    for (let k = 1; k <= steps; k++) {
      const a = { x: from.x + (p.x - from.x) * (k - 1) / steps, y: from.y + (p.y - from.y) * (k - 1) / steps };
      const b = { x: from.x + (p.x - from.x) * k / steps, y: from.y + (p.y - from.y) * k / steps };
      const h = hit(a);
      if (h) { if (h.s.balls.length === 1) roll(h.s, h.s.x + b.x - a.x); combed = 0; continue; }
      if (!inSnow(b) || height(b.x) < 4) { combed = 0; continue; }
      combed += Math.abs(b.x - a.x);
      if (combed < 14 || stacks.length > 11 || stacks.some(s => Math.abs(s.x - b.x) < s.balls[0].r + 6)) continue;
      const got = scoop(b.x - 9, b.x + 9, 110);
      stacks.push({ x: b.x, base: 1.6, balls: [ball(Math.max(4.5, Math.sqrt(got / Math.PI)))] });
      combed = 0;
    }
  }
  function lift(s, i, p) {
    const y = centers(s)[i], balls = s.balls.splice(i);
    if (!s.balls.length) stacks.splice(stacks.indexOf(s), 1);
    held = { x: s.x, y, vy: 0, balls, dx: s.x - p.x, dy: y - p.y };
    dirty = true;
  }
  addEventListener('pointermove', e => {
    const now = performance.now(), dt = Math.max(now - mouse.at, 8) / 1000;
    if (dt < .2) {
      mouse.vx = limit((e.clientX - mouse.x) / dt, -1400, 1400); mouse.vy = limit((e.clientY - mouse.y) / dt, -1400, 1400);
    } else mouse.vx = mouse.vy = 0;
    mouse.x = e.clientX; mouse.y = e.clientY; mouse.at = now;
    if (!ready || !heroSeen || reducedMotion.matches) return;
    if (held && !e.buttons && e.pointerType !== 'touch') drop();
    const p = local(e);
    look = p;
    if (stacks.some(s => s.balls.length > 1) || held) { dirty = true; wake(); }
    // The name and the bar hold still while the pointer plays with the snow, which keeps rolling
    // steady and spares redrawing the whole name. Elsewhere they tilt toward it.
    if (held || rolling || inSnow(p) || hit(p)) { e.stopPropagation(); wake(); } else tiltAt = now;
    if (rolling && !held) {
      // On a touch screen a ball rolls with the finger until the finger lifts it off the bar.
      if (rolling.s && p.y < rolling.y - 16) { lift(rolling.s, 0, p); held.dx *= .5; }
      else if (rolling.s) roll(rolling.s, rolling.s.x + p.x - spot.x);
      else comb(spot, p);
    } else if (held) { held.x = p.x + held.dx; held.y = p.y + held.dy; }
    else if (spot && e.pointerType !== 'touch' && !e.buttons) comb(spot, p);
    spot = p;
    if (e.pointerType !== 'touch') cursor(p);
  }, { passive: true, capture: true });
  hero.addEventListener('pointerdown', e => {
    skipClick = false;
    if (!ready || e.button || !e.isPrimary || reducedMotion.matches) return;
    const p = local(e), touch = e.pointerType === 'touch', h = hit(p, touch ? 14 : 5);
    spot = look = p;
    if (!h && !(touch && inSnow(p))) return;
    skipClick = true;
    if (touch && (!h || h.s.balls.length === 1)) rolling = { s: h && h.s, y: p.y };
    else lift(h.s, h.i, p);
    try { hero.setPointerCapture(e.pointerId); } catch { /* The pointer has already gone. */ }
    cursor(p);
  });
  const drop = () => {
    rolling = null;
    if (!held) return;
    loose.push({ x: held.x, y: held.y, vy: 0, balls: held.balls, missed: held.y > 0 });
    held = null; cursor(spot); wake();
  };
  addEventListener('pointerup', drop); addEventListener('pointercancel', drop); addEventListener('blur', drop);
  hero.addEventListener('pointerleave', () => { tiltAt = performance.now(); if (!held) { spot = null; combed = 0; cursor(null); } });
  // A finger on the snow plays with it. Anywhere else it scrolls the page.
  hero.addEventListener('touchstart', e => {
    if (!ready || e.touches.length > 1 || reducedMotion.matches) return;
    const p = local(e.touches[0]);
    if (hit(p, 14) || inSnow(p)) e.preventDefault();
  }, { passive: false });
  hero.addEventListener('click', e => { if (skipClick) { skipClick = false; e.stopImmediatePropagation(); e.preventDefault(); } }, true);

  // ---- Drawing the bar's snow ----
  const grain = document.createElement('canvas');
  grain.width = grain.height = 256;
  {
    const g = grain.getContext('2d');
    g.fillStyle = '#ecebe7'; g.fillRect(0, 0, 256, 256);
    for (let k = 0; k < 13; k++) {
      const x = between(0, 256), y = between(0, 256), r = between(20, 40);
      for (let i = 0; i < 1500; i++) { const a = between(0, TAU), d = r * Math.sqrt(Math.random());
        g.fillStyle = `rgba(140,140,146,${between(.06, .26)})`; g.fillRect((x + Math.cos(a) * d + 256) % 256, (y + Math.sin(a) * d + 256) % 256, 1.2, 1.2); }
    }
  }
  const snow = cx.createPattern(grain, 'repeat');
  let view = null;
  // The canvas covers the snow, stretched only as far as whatever is in the air.
  function frameView() {
    let top = 60, left = 24, right = 24, bottom = 14;
    const reach = (x, y, r) => { top = Math.max(top, r - y); left = Math.max(left, r - x);
      right = Math.max(right, x + r - W); bottom = Math.max(bottom, y + r); };
    for (const s of held ? [...stacks, ...loose, held] : [...stacks, ...loose]) {
      const ys = centers(s); s.balls.forEach((b, i) => reach(s.x, ys[i], b.r * (s.balls.length > 1 ? 1.8 : 1.1)));
    }
    for (const b of bits) reach(b.x, b.y, b.r);
    // Grows in steps, so it is not made again on every move, and never past the opening.
    const step = v => Math.ceil(v / 80) * 80;
    left = Math.min(step(left), lockup.offsetLeft + barX); top = Math.min(step(top), lockup.offsetTop + barY);
    right = Math.min(step(right), hero.clientWidth - lockup.offsetLeft - barX - W);
    if (bottom > 14) bottom = Math.min(step(bottom), hero.clientHeight - lockup.offsetTop - barY);
    const v = [barX - left, barY - top, W + left + right, top + bottom];
    const d = Math.min(devicePixelRatio || 1, 2, Math.sqrt(3e6 / (v[2] * v[3]))), key = v.join() + d;
    if (view !== key) {
      view = key;
      play.width = Math.round(v[2] * d); play.height = Math.round(v[3] * d);
      play.style.cssText = `left:${v[0]}px;top:${v[1]}px;width:${v[2]}px;height:${v[3]}px`;
    }
    cx.setTransform(1, 0, 0, 1, 0, 0); cx.clearRect(0, 0, play.width, play.height);
    cx.setTransform(d, 0, 0, d, (barX - v[0]) * d, (barY - v[1]) * d);
  }
  function drawBall(b, x, y) {
    cx.save(); cx.translate(x, y);
    cx.save(); cx.rotate(b.turn);
    cx.beginPath();
    for (let i = 0; i <= 40; i++) { const a = i / 40 * TAU, r = b.r * (1 + .022 * Math.sin(a * 2 + b.a) + .016 * Math.sin(a * 3 + b.b));
      cx.lineTo(Math.cos(a) * r, Math.sin(a) * r); }
    cx.closePath();
    // A dark edge keeps a ball readable in front of the name.
    cx.lineWidth = 3; cx.strokeStyle = 'rgba(6,6,6,.55)'; cx.stroke();
    cx.fillStyle = snow; cx.fill(); cx.restore();
    const g = cx.createRadialGradient(-b.r * .25, -b.r * .35, b.r * .5, 0, 0, b.r * 1.04);
    g.addColorStop(0, 'rgba(70,72,82,0)'); g.addColorStop(1, 'rgba(70,72,82,.16)');
    cx.fillStyle = g; cx.beginPath(); cx.arc(0, 0, b.r * .99, 0, TAU); cx.fill();
    cx.restore();
  }
  function drawArms(b, x, y) {
    cx.strokeStyle = '#5a5049'; cx.lineCap = 'round'; cx.lineWidth = Math.max(1.2, b.r * .09);
    for (const s of [-1, 1]) {
      const at = (u, v) => [x + s * b.r * u, y + b.r * v];
      cx.beginPath();
      cx.moveTo(...at(.85, -.1)); cx.lineTo(...at(1.5, -.45));
      cx.moveTo(...at(1.3, -.34)); cx.lineTo(...at(1.38, -.72));
      cx.moveTo(...at(1.3, -.34)); cx.lineTo(...at(1.66, -.28));
      cx.stroke();
    }
  }
  function drawFace(s, b, x, y) {
    let tx = 0, ty = 0;
    if (look) { const dx = look.x - x, dy = look.y - y, d = Math.hypot(dx, dy) || 1, k = Math.min(1, d / (b.r * 3)); tx = dx / d * k; ty = dy / d * k; }
    s.lx = (s.lx || 0) + (tx - (s.lx || 0)) * .2; s.ly = (s.ly || 0) + (ty - (s.ly || 0)) * .2;
    if (Math.abs(tx - s.lx) + Math.abs(ty - s.ly) > .01) dirty = true;
    const r = b.r, fx = x + s.lx * r * .42, fy = y - r * .1 + s.ly * r * .34, squeeze = 1 - Math.abs(s.lx) * .3;
    cx.fillStyle = '#1b1b1d';
    for (const e of [-1, 1]) { cx.beginPath(); cx.arc(fx + e * r * .3 * squeeze, fy - r * .14, Math.max(1, r * .095), 0, TAU); cx.fill(); }
    // The carrot points where the snowman looks.
    const nx = fx + s.lx * r * .1, ny = fy + r * .1, a = Math.atan2(s.ly * .8 + .12, s.lx || .01);
    const long = r * (.22 + .5 * Math.min(1, Math.hypot(s.lx, s.ly))), wide = r * .12;
    cx.fillStyle = '#e07a45'; cx.beginPath();
    cx.moveTo(nx - Math.sin(a) * wide, ny + Math.cos(a) * wide);
    cx.lineTo(nx + Math.cos(a) * long, ny + Math.sin(a) * long);
    cx.lineTo(nx + Math.sin(a) * wide, ny - Math.cos(a) * wide);
    cx.arc(nx, ny, wide, a - Math.PI / 2, a + Math.PI / 2, true);
    cx.fill();
  }
  function drawStack(s) {
    const ys = centers(s), n = s.balls.length;
    if (n > 1) drawArms(s.balls[n - 2], s.x, ys[n - 2]);
    s.balls.forEach((b, i) => drawBall(b, s.x, ys[i]));
    if (n > 1) drawFace(s, s.balls[n - 1], s.x, ys[n - 1]);
  }
  function drawPlay() {
    dirty = false;
    frameView();
    stacks.forEach(drawStack);
    if (H.some(h => h > .3)) {
      const last = H.length - 1;
      cx.beginPath(); cx.moveTo(0, 1);
      for (let i = 0; i < last; i++) cx.quadraticCurveTo(i * COL, -H[i], (i + .5) * COL, -(H[i] + H[i + 1]) / 2);
      cx.lineTo(last * COL, -H[last]); cx.lineTo(last * COL, 1);
      for (let i = last; i >= 0; i--) cx.lineTo(i * COL, 1 + Math.min(1, H[i] / 9) * (1.6 + 1.4 * Math.sin(i * COL / 23)));
      cx.closePath(); cx.fillStyle = snow; cx.fill();
    }
    loose.forEach(drawStack);
    if (held) drawStack(held);
    cx.fillStyle = '#ecebe7';
    for (const b of bits) { cx.globalAlpha = b.life; cx.beginPath(); cx.arc(b.x, b.y, b.r, 0, TAU); cx.fill(); }
    cx.globalAlpha = 1;
  }

  // ---- One loop for all of it ----
  // Flakes move 30 times a second, or every frame while the pointer blows them about. Between
  // those the loop sleeps, unless a ball is moving. Past the opening it times the frame after each
  // flake drawing. A device that keeps missing them stops the flakes there, so the page scrolls freely.
  let raf = 0, nap = 0, last = 0, flaked = 0, cost = 16, tired = false, past = 0;
  const probe = drawn => requestAnimationFrame(now => {
    if (heroSeen || now - drawn > 400 || drawn - past < 600) return;
    cost += (now - drawn - cost) * .08;
    if (cost > 25) { tired = true; sky.hidden = true; }
  });
  function frame(now) {
    raf = 0;
    const dt = Math.min((now - (last || now)) / 1000, .05), since = now - (flaked || now);
    last = now;
    if (heroSeen) past = now;
    // Moving to a screen with a different pixel density does not always count as a resize.
    if (density !== (devicePixelRatio || 1)) { sizeSky(); dirty = true; }
    const blown = cost < 20 && now - mouse.at < 500;
    if (!flaked || since >= 28 || (blown && since > 14)) {
      flaked = now;
      if (heroSeen || !tired) {
        if (sky.hidden) sky.hidden = false;
        moveFlakes(Math.min(since / 1000, .1), now);
        if (!heroSeen) probe(now);
      }
      if (ready && heroSeen && stir > 0) { stir--; slump(); dirty = true; }
    }
    if (ready && heroSeen) {
      grown += dt;
      if (grown > .1) { grow(grown); grown = 0; }
      if (loose.length) loose = loose.filter(s => fall(s, dt));
      if (bits.length) { dirty = true;
        bits = bits.filter(b => { b.vy += 420 * dt; b.x += b.vx * dt; b.y += b.vy * dt; b.life -= dt * 1.7; return b.life > 0; }); }
      if (dirty) drawPlay();
    }
    if (dirty || held || loose.length || bits.length || blown) raf = requestAnimationFrame(frame);
    else nap = setTimeout(wake, Math.max(0, 25 - (performance.now() - flaked)));
  }
  function wake() {
    clearTimeout(nap);
    if (!raf && !document.hidden && !reducedMotion.matches) raf = requestAnimationFrame(frame);
  }
  const sync = () => {
    cancelAnimationFrame(raf); clearTimeout(nap); raf = last = flaked = 0;
    wake();
  };
  // Snow settles once the light bar has opened.
  const begin = () => setTimeout(() => { sizeBar(); ready = true; }, 900);
  if (lockup.classList.contains('on')) begin();
  else new MutationObserver((_, o) => { if (lockup.classList.contains('on')) { o.disconnect(); begin(); } })
    .observe(lockup, { attributes: true, attributeFilter: ['class'] });
  const resized = new ResizeObserver(() => { if (ready) sizeBar(); });
  resized.observe(lockup); resized.observe(hero);
  addEventListener('scroll', () => { rolledX = scrollX; rolledY = scrollY; }, { passive: true });
  addEventListener('resize', sizeSky);
  document.addEventListener('visibilitychange', sync);
  reducedMotion.addEventListener('change', sync);
  sizeSky(); sync();
})();
