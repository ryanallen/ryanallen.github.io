// Puts a small "copy" link after each outside link that has one: our own photo of the page if we may keep it, or else the one at the Internet Archive.
'use strict';
(async () => {
  const table = async path => {
    const answer = await fetch(path);
    return answer.ok ? (await answer.text()).split('\n').filter(l => l && !l.startsWith('#')).slice(1).map(l => l.split('\t')) : [];
  };
  const copies = new Map(), day = d => new Date(`${d.slice(0, 4)}-${d.slice(4, 6)}-${d.slice(6)}T12:00`).toLocaleDateString('en-US', { dateStyle: 'long' });
  const [archive, ours] = await Promise.all(['data/tests/saved-copies.tsv', 'data/tests/page-copies.tsv'].map(table));
  for (const [address, copy, when] of archive) if (copy) copies.set(address, [{ copy, says: `Saved at the Internet Archive on ${day(when)}` }]);
  const mine = new Map();
  for (const [address, copy, when] of ours) if (copy) mine.set(address, [...(mine.get(address) ?? []), { copy, says: `My copy of this page, downloaded ${day(when)}` }]);
  for (const [address, list] of mine) copies.set(address, list);
  for (const a of document.querySelectorAll('body a[href^="http"]')) {
    const has = copies.get(a.getAttribute('href').split('#')[0]);
    if (!has || a.querySelector('img') || a.closest('.data, nav, header, footer')) continue;
    const up = document.createElement('sup');
    has.forEach(({ copy, says }, i) => {
      const link = document.createElement('a');
      link.className = 'copy';
      link.href = copy;
      link.textContent = has.length > 1 ? `copy ${i + 1}` : 'copy';
      link.title = says;
      link.setAttribute('aria-label', `${says}: ${a.textContent.trim()}`);
      up.append(link, i + 1 < has.length ? ' ' : '');
    });
    a.after(up);
  }
})();
