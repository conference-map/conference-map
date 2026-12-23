/* Conference Map · one conference: on its own page, and in the column of the map page. The markup already
 * holds everything (templates/conference.html); this puts dates and places into the interface language and
 * deadlines into the visitor's time zone. CM.conference(root) -> {draw, tick}. */
CM.conference = root => {
  const {esc, placeName, fmtRange, moments, fmtDL, zoneName, countdown, leftClass, DAY} = CM;
  const tr = I18N.t;
  const all = (sel, f) => root.querySelectorAll(sel).forEach(f);

  function tick(){
    const now = Date.now();
    all('.dls li', li => {
      const {at, raw, until, zone} = li.dataset, x = {at, raw, until, zone, ...moments({at, raw, until}, zone)};
      const last = x.t <= now && x.u > now, over = x.t <= now && !last;  // last: no zone given, and the date is not over everywhere yet
      li.className = over ? 'over' : x.t - now < 7 * DAY ? 'soon' : '';
      const left = li.querySelector('.left');
      left.className = `left ${last ? 'word' : leftClass(x.t - now)}`;
      left.innerHTML = last ? esc(tr('cd.last')) : countdown(x.t - now);
    });
  }
  function draw(){
    // in the table of past editions the row already gives the year
    all('time[data-from]', el => { el.textContent = fmtRange(el.dataset.from, el.dataset.to, el.closest('tr')?.dataset.year || ''); });
    all('[data-places]', el => { el.textContent = JSON.parse(el.dataset.places).map(p => placeName(...p)).join(' / '); });
    all('[data-days]', el => {
      const n = +el.dataset.n, raw = el.dataset.days.split(',');
      const days = raw.map((d, i) => fmtRange(d, d, i && n === raw.length ? raw[i - 1].slice(0, 4) : ''));  // the year once, then only when it changes
      el.textContent = n > days.length ? tr('conf.times', n, days[0], days.at(-1)) : days.join(tr('sep.list'));
    });
    let zoned = false;
    all('.dls li', li => {
      const {at, raw, until, zone} = li.dataset, free = zone === 'unstated' || zone === 'submitter';
      const time = li.querySelector('time');
      time.textContent = fmtDL({raw, zone, ...moments({at, raw, until}, zone)}, true);
      time.title = free ? tr('official.' + zone, raw) : tr('official', raw, zone);
      zoned ||= !free;
    });
    const z = root.querySelector('.coming .zone');
    if (z){ z.hidden = !zoned; z.textContent = tr('zone.shown', zoneName()); }
    tick();
  }
  /* Deadlines that are over fold away when there are many; the last two stay when nothing is open any more. */
  all('.dls', ul => {
    const over = [...ul.children].filter(li => { const {at, raw, until, zone} = li.dataset, x = moments({at, raw, until}, zone); return Math.max(x.t, x.u) <= Date.now(); });
    const away = over.length === ul.children.length ? over.slice(0, -2) : over;
    if (away.length < 3) return;
    const box = document.createElement('details'), list = document.createElement('ul');
    box.className = 'fold'; list.className = 'dls'; list.append(...away);
    box.innerHTML = `<summary data-t="conf.over" data-t-arg="${away.length}">${esc(tr('conf.over', away.length))}</summary>`;
    box.append(list);
    ul.before(box);
  });
  all('.cal', b => b.addEventListener('click', () => CM.subscribe({title: b.dataset.title, path: () => b.dataset.path})));
  draw();
  return {draw, tick};
};
if (document.body.classList.contains('conf')){
  const c = CM.conference(document);
  setInterval(c.tick, 30000);
  document.addEventListener('langchange', c.draw);
}
