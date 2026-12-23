// Puts a small "copy" link after each outside link that has a saved copy at the Internet Archive, in case the original goes away.
'use strict';
(async () => {
  const answer = await fetch('data/tests/saved-copies.tsv');
  if (!answer.ok) return;
  const copies = new Map((await answer.text()).split('\n').filter(l => l && !l.startsWith('#')).slice(1).map(l => l.split('\t')).filter(q => q[1]).map(([address, copy, day]) => [address, { copy, day }]));
  for (const a of document.querySelectorAll('body a[href^="http"]')) {
    const has = copies.get(a.getAttribute('href').split('#')[0]);
    if (!has || a.querySelector('img') || a.closest('.data, nav, header, footer')) continue;
    const link = document.createElement('a');
    link.className = 'copy';
    link.href = has.copy;
    link.textContent = 'copy';
    link.title = `Saved at the Internet Archive on ${new Date(`${has.day.slice(0, 4)}-${has.day.slice(4, 6)}-${has.day.slice(6)}T12:00`).toLocaleDateString('en-US', { dateStyle: 'long' })}`;
    link.setAttribute('aria-label', `Saved copy of ${a.textContent.trim()}`);
    const up = document.createElement('sup');
    up.append(link);
    a.after(up);
  }
})();
