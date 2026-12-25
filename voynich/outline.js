// The outline beside every reading page, built from its h1 to h6 headings, nested as they are on the page.
// Wide screens keep it open on the left. Narrow ones get an "On this page" button.
(() => {
  const nav = document.createElement('nav');
  nav.className = 'outline';
  nav.setAttribute('aria-label', 'On this page');
  nav.innerHTML = '<button type="button" aria-expanded="false" aria-controls="outline-list">On this page</button><div id="outline-list"></div>';
  const button = nav.firstChild, list = nav.lastChild;
  const page = location.pathname.split('/').pop();
  const past = document.createElement('a');
  past.className = 'past';
  past.href = 'https://github.com/ryanallen/ryanallen.github.io/commits/main/voynich/' + (page.endsWith('.html') ? page : page + '.html');
  past.textContent = 'When this page changed';
  let heads = [], links = [], seen = '';

  const text = h => h.textContent.replace(/\s+/g, ' ').trim();
  const shown = h => h.getClientRects().length && !h.closest('.outline, dialog, details:not([open])') && text(h);

  // A heading that opens a section or card uses that box's id, so links made before still work.
  function target(h, used) {
    if (h.id) return h.id;
    const box = h.closest('article[id], section[id]');
    if (box && !used.has(box.id) && box.querySelector('h1,h2,h3,h4,h5,h6') === h) return box.id;
    const base = text(h).toLowerCase().normalize('NFKD').replace(/[’'\u0300-\u036f]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 60) || 'part';
    let id = base, n = 2;
    while (used.has(id) || document.getElementById(id)) id = base + '-' + n++;
    return h.id = id;
  }

  function build() {
    const found = [...document.querySelectorAll('h1,h2,h3,h4,h5,h6')].filter(shown);
    const key = found.map(h => h.tagName + text(h)).join('|');
    if (key === seen) return;
    const first = !seen;
    seen = key;
    heads = found;
    const used = new Set(), root = document.createElement('ol'), stack = [{ level: 0, ol: root }];
    links = heads.map(h => {
      const level = +h.tagName[1], a = document.createElement('a'), li = document.createElement('li');
      const id = level === 1 ? '' : target(h, used);
      used.add(id);
      a.href = level === 1 ? '#' : '#' + id;
      a.textContent = text(h).replace(/ \([^)]*=[^)]*\)$/, '');
      li.append(a);
      while (stack.at(-1).level >= level) stack.pop();
      let up = stack.at(-1);
      // The page's title is the first line, and its sections sit level with it.
      if (level > 1 && up.level > 1) {
        up.li.querySelector(':scope > ol') || up.li.append(document.createElement('ol'));
        up = { ol: up.li.querySelector(':scope > ol') };
      }
      up.ol.append(li);
      stack.push({ level, li, ol: root });
      return a;
    });
    list.replaceChildren(root, past);
    const on = heads.length > 2;
    nav.hidden = !on;
    document.body.classList.toggle('outlined', on);
    mark();
    const id = decodeURIComponent(location.hash.slice(1));
    if (first && id && used.has(id)) document.getElementById(id).scrollIntoView();
  }

  function mark() {
    const header = document.querySelector('body > header');
    nav.style.setProperty('--top', Math.max(18, header ? header.getBoundingClientRect().bottom + 18 : 18) + 'px');
    let now = 0;
    heads.forEach((h, i) => { if (h.getBoundingClientRect().top < 130) now = i; });
    if (innerHeight + scrollY >= document.documentElement.scrollHeight - 4) now = heads.length - 1;
    links.forEach((a, i) => {
      if (i !== now) return a.removeAttribute('aria-current');
      if (a.hasAttribute('aria-current')) return;
      a.setAttribute('aria-current', 'true');
      const top = a.offsetTop - list.offsetTop;
      if (top < list.scrollTop || top > list.scrollTop + list.clientHeight - 40) list.scrollTop = top - list.clientHeight / 2;
    });
  }

  const open = on => { nav.classList.toggle('open', on); button.setAttribute('aria-expanded', on); };
  button.onclick = () => open(!nav.classList.contains('open'));
  list.addEventListener('click', e => e.target.closest('a') && open(false));
  addEventListener('click', e => nav.contains(e.target) || open(false));
  addEventListener('keydown', e => { if (e.key === 'Escape' && nav.classList.contains('open')) { open(false); button.focus(); } });

  let drawn = 0, wait = 0;
  addEventListener('scroll', () => { drawn = drawn || requestAnimationFrame(() => { drawn = 0; mark(); }); }, { passive: true });
  addEventListener('resize', mark);
  document.querySelector('body > header').after(nav);
  build();
  // Some pages fill in after their data loads.
  new MutationObserver(all => {
    if (all.every(m => nav.contains(m.target) || m.target === document.body && m.type === 'attributes')) return;
    clearTimeout(wait);
    wait = setTimeout(build, 120);
  }).observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ['hidden', 'open'] });
})();

// A link to something inside a folded part opens that part first.
(() => {
  const open = () => {
    const to = location.hash.length > 1 && document.getElementById(decodeURIComponent(location.hash.slice(1)));
    if (!to || !to.closest('details:not([open])')) return;
    for (let d = to.closest('details'); d; d = d.parentElement.closest('details')) d.open = true;
    to.scrollIntoView();
  };
  addEventListener('hashchange', open);
  open();
})();
