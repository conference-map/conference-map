/* Conference Map · the page of one conference. The page already holds everything (templates/conference.html);
 * this puts dates and places into the interface language and deadlines into the visitor's time zone. */
{
const {$, placeName, fmtRange, moments, fmtDL, zoneName, countdown, subscribe} = CM;
const tr = I18N.t;
const all = (sel, f) => document.querySelectorAll(sel).forEach(f);

function deadlines(){
  const now = Date.now();
  all('.dls li', li => {
    const {at, raw, until, zone} = li.dataset, x = {at, raw, until, zone, ...moments({at, raw, until}, zone)};
    const last = x.t <= now && x.u > now, over = x.t <= now && !last;  // last: no zone given, and the date is not over everywhere yet
    li.className = over ? 'over' : x.t - now < 7 * CM.DAY ? 'soon' : '';
    li.querySelector('.left').innerHTML = last ? CM.esc(tr('cd.last')) : countdown(x.t - now);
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
  const z = $('#zone');
  if (z){ z.hidden = !zoned; z.textContent = tr('zone.shown', zoneName()); }
  deadlines();
}
draw();
setInterval(deadlines, 30000);
document.addEventListener('langchange', draw);
$('#cal')?.addEventListener('click', e => { const {title, path} = e.target.closest('button').dataset; subscribe({title, path: () => path}); });
}
