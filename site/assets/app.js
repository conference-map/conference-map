/* Conference Map · the map page.
 *
 * One discipline at a time: its host cities on the map (sky.js), its conferences in the column on the
 * right, its months on the scale under the map. The page stays when the visitor goes on to another
 * discipline or into a conference: go() fetches what is new, and the address changes with it. Every
 * address also works on its own, as a page of its own.
 *
 * Interface text comes from i18n.js (I18N.t), names, dates and the search box from common.js (CM), one
 * conference from its own page (conf.js). Every value from the data is escaped before it reaches
 * innerHTML. */
{
const {$, esc, safeUrl, zh, pad, md, DAY, BASE, CN, placeName, moments, fmtDL, zoneName, countdown, leftClass, page, now0, thisYear} = CM;
const {t: tr, L} = I18N;
const {disciplines: SITE, trails: TRAILS} = JSON.parse($('#site').textContent);   // {slug: {name, rank, src, levels}}
const CONT_ORDER = ['AS', 'EU', 'NA', 'SA', 'OC', 'AF', 'XX'];
const WHEN = ['next12', String(thisYear), String(thisYear + 1), 'all'];
const whenLabel = k => k === 'next12' ? tr('when.next12') : k === 'all' ? tr('when.all') : tr('when.year', k);
const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
const wide = () => innerWidth >= 1024;
const EASE = 'cubic-bezier(.22,.7,.2,1)';

let slug = CM.slug, D = null, byId = new Map(), st = null;   // the discipline, its data, and what is chosen in it
let sky = null, cities = [], shown = [];                     // shown: the conferences that pass the filters
let open = null;                                             // the conference in the column: {key, view}

/* ---------- choices, kept per discipline ---------- */
const KEPT = ['when', 'open', 'sys', 'levels', 'subs', 'sort'];
function load(){
  st = {when: 'next12', open: false, sys: '', levels: {}, subs: [], sort: 'ddl', q: '', cont: '', month: '', city: ''};
  try{
    const v = JSON.parse(localStorage.getItem(`conf-map:${slug}`) || 'null') || {};
    if (WHEN.includes(v.when)) st.when = v.when;
    if (typeof v.open === 'boolean') st.open = v.open;
    if (typeof v.sys === 'string') st.sys = v.sys;
    if (v.levels && typeof v.levels === 'object') st.levels = v.levels;
    if (Array.isArray(v.subs)) st.subs = v.subs;
    if (v.sort === 'ddl' || v.sort === 'event') st.sort = v.sort;
  }catch{}
  if (!D.ranks.some(r => r.key === st.sys)) st.sys = D.ranks[0].key;
  st.subs = st.subs.filter(s => subs().includes(s));
}
function save(){ try{ localStorage.setItem(`conf-map:${slug}`, JSON.stringify(Object.fromEntries(KEPT.map(k => [k, st[k]])))); }catch{} }
const projection = () => { try{ const v = localStorage.getItem('conf-map:proj'); if (v === 'globe' || v === 'mercator') return v; }catch{} return innerWidth < 700 ? 'globe' : 'mercator'; };

/* ---------- levels and fields ---------- */
const sysDef = () => D.ranks.find(r => r.key === st.sys) || D.ranks[0];
const lvlOf = c => c.rank[sysDef().key] ?? sysDef().levels.at(-1)[0];
const lvlIdx = k => sysDef().levels.findIndex(l => l[0] === k);
const lvl = k => sysDef().levels.find(l => l[0] === k) || [k, k, '#8492c6'];
const subLabel = k => L(D.subs[k]) || k;
const subs = () => Object.keys(D.subs).filter(k => D.confs.some(c => c.sub === k));  // fields that have a conference
const allLevels = () => sysDef().levels.map(l => l[0]);
/* The levels shown: the visitor's choice for this ranking system ([] = all), else its default. */
const selLevels = () => { const all = allLevels(), v = (st.levels[sysDef().key] || sysDef().default).filter(k => all.includes(k)); return v.length ? v : all; };
const allLevelsOn = () => selLevels().length === allLevels().length;

/* ---------- data ---------- */
const ckey = l => l.lat + ',' + l.lon;
const mkey = c => c.start ? c.start.slice(0, 7) : '';
const startOf = c => c.s ?? Date.parse(c.year + '-12-31');
/* A deadline without a time zone (zone 'unstated') is counted down to x.t, the end of its date in the
   first zone on Earth to finish it, and stays open until x.u, when the date is over everywhere. */
function nextDL(c, t){
  let best = null;
  for (const x of c.dl) if ((x.k === 'paper' || x.k === 'abstract') && x.t && (x.u || x.t) > t && (!best || x.t < best.t)) best = x;
  return best;
}
const fetched = new Map();
const data = s => {
  if (!fetched.has(s)) fetched.set(s, fetch(BASE + SITE[s].src).then(r => r.ok ? r.json() : Promise.reject(new Error(`${SITE[s].src}: HTTP ${r.status}`)))
    .then(prep).catch(e => { fetched.delete(s); throw e; }));
  return fetched.get(s);
};
function prep(d){
  for (const c of d.confs){
    c.s = c.start ? Date.parse(c.start + 'T00:00:00') : null;
    c.e = c.end ? Date.parse(c.end + 'T23:59:59') : c.s;
    c.dl = c.dl.map(x => {
      const zone = x.tz || c.tz;
      return {...x, zone, ...moments(x, zone)};
    });
    c.conts = c.locs.length ? [...new Set(c.locs.map(l => l.cont))] : ['XX'];
    // searchable in both languages, whichever one is on screen
    const sub = d.subs[c.sub], subText = sub && typeof sub === 'object' ? `${sub.zh} ${sub.en}` : sub;
    c.hay = [c.title, c.title_zh, c.full, c.society, c.place, c.year, subText, ...c.locs.map(l => `${l.city} ${l.country} ${CN[l.cc] || ''}`)].join(' ').toLowerCase();
  }
  return d;
}
/* "Next 12 months" runs to the end of the 11th month after this one: the span of the scale of months. */
const winEnd = new Date(thisYear, now0.getMonth() + 12, 1).getTime() - 1;
function inWhen(c, t){
  if (st.when === 'all') return true;
  if (st.when === 'next12') return c.s == null ? c.year >= thisYear && c.year <= new Date(winEnd).getFullYear()
    : c.e >= t - DAY && c.s <= winEnd;
  return String(c.year) === st.when;
}
function base(){
  const t = Date.now(), words = st.q.trim().toLowerCase().split(/\s+/).filter(Boolean), lv = selLevels();
  return D.confs.filter(c => inWhen(c, t) && lv.includes(lvlOf(c)) && (!st.subs.length || st.subs.includes(c.sub))
    && (!st.open || nextDL(c, t)) && words.every(w => c.hay.includes(w)));
}
const byCont = c => !st.cont || c.conts.includes(st.cont);
const byMonth = c => !st.month || mkey(c) === st.month;
const byCity = c => !st.city || c.locs.some(l => ckey(l) === st.city);

/* ---------- words ---------- */
const fmtRange = c => c.start ? CM.fmtRange(c.start, c.end) : /tbd/i.test(c.date) || !c.date ? tr('dates.tba') : c.date;
function status(c, t){
  if (c.e && c.e < t) return tr('st.ended');
  if (c.s && c.s <= t) return tr('st.live');
  return c.dl.some(x => x.t) ? tr('st.closed') : tr('st.tba');
}
// a place the geocoder could not resolve is shown as written, not as "venue TBA"
const where = c => c.locs.length ? c.locs.map(l => placeName(l.city, l.cc, l.country)).join(' / ')
  : c.online ? tr('online') : /^\s*(tbd|tba|tbc)?\s*$/i.test(c.place) ? tr('venue.tba') : c.place;

/* Drawing again replaces buttons and rows: keep the keyboard focus on the same one. */
function keepFocus(fn){
  const a = document.activeElement, d = a && a !== document.body ? a.dataset : null;
  const k = d && ['id', 'month', 'cont', 'sys', 'lvl', 'sub', 'when', 'sort'].find(k => k in d);
  fn();
  if (k && !a.isConnected) document.querySelector(`[data-${k}="${CSS.escape(d[k])}"]`)?.focus({preventScroll: true});
}

/* ---------- filters ---------- */
const toggle = (arr, v) => arr.includes(v) ? arr.filter(x => x !== v) : [...arr, v];
/* Words that start with "All" (levels, fields): "All" clears the choice ([]), another one is
   added or removed, and choosing none or every one of them is the same as "All". */
const pick = (all, sel, v) => { if (!v) return []; const s = toggle(sel, v); return s.length === all.length ? [] : s; };
const opt = (attr, v, label) => `<button type="button" class="opt" data-${attr}="${esc(v)}">${label}</button>`;
const opts = list => `<div class="opts">${list.join('')}</div>`;
function drawFilters(){
  $('#f-when').innerHTML = WHEN.map(k => opt('when', k, esc(whenLabel(k)))).join('');
  const sys = $('#f-sys');
  sys.hidden = D.ranks.length < 2;
  sys.innerHTML = `<i>${esc(tr('f.sys'))}</i>` + opts(D.ranks.map(r => opt('sys', r.key, esc(L(r.name)))));
  drawLevels();
  $('#f-sub').innerHTML = `<i>${esc(tr('f.sub'))}</i>` + opts([opt('sub', '', esc(tr('all'))), ...subs().map(k => opt('sub', k, esc(subLabel(k))))])
    + `<button type="button" class="link rest" data-rest hidden>${esc(tr('f.more', subs().length))}</button>`;
  syncFilters();
  fold();
}
/* A long row of fields shows its first three lines, or all of it when a field further down is chosen. */
function fold(){
  const row = $('#f-sub'), box = row.querySelector('.opts'); if (!box) return;
  row.classList.add('short');
  const over = box.scrollHeight > box.clientHeight + 6, low = [...box.querySelectorAll('[aria-pressed=true]')].some(b => b.offsetTop - box.offsetTop >= box.clientHeight - 4);
  row.classList.toggle('short', over && !low);
  row.querySelector('.rest').hidden = !over || low;
}
function drawLevels(){
  $('#f-rank').innerHTML = `<i>${esc(tr(SITE[slug].rank))}</i>`
    + opts([opt('lvl', '', esc(tr('all'))), ...sysDef().levels.map(([k, l, c]) => opt('lvl', k, `<i class="mag" style="--c:${esc(c)}"></i>${esc(L(l))}`))]);
}
function syncFilters(){
  const on = (sel, f, attr = 'aria-pressed') => document.querySelectorAll(sel).forEach(b => b.setAttribute(attr, f(b.dataset)));
  on('[data-when]', d => d.when === st.when);
  on('#f-open', () => st.open, 'aria-checked');
  on('[data-sys]', d => d.sys === sysDef().key);
  on('[data-lvl]', d => d.lvl ? !allLevelsOn() && selLevels().includes(d.lvl) : allLevelsOn());
  document.querySelectorAll('#f-rank .mag').forEach(m => m.classList.toggle('off', !selLevels().includes(m.parentElement.dataset.lvl)));
  on('[data-sub]', d => d.sub ? st.subs.includes(d.sub) : !st.subs.length);
  on('[data-sort]', d => d.sort === st.sort);
  on('[data-proj]', d => d.proj === $('.dome').dataset.proj);
  // the choice in one line, for when the filters are folded away
  $('#fsum').textContent = [...(allLevelsOn() ? [] : selLevels().map(k => L(lvl(k)[1]))), ...st.subs.map(subLabel), ...(st.cont ? [tr('cont.' + st.cont)] : [])].join(zh() ? '、' : ', ');
}
/* Regions, each with the number of conferences there. The buttons stay, so the line under them can move. */
function drawConts(set){
  const n = {};
  for (const c of set) for (const k of c.conts) n[k] = (n[k] || 0) + 1;
  const keys = CONT_ORDER.filter(k => D.confs.some(c => c.conts.includes(k))), box = $('#f-cont');
  const drawn = keys.join() + I18N.lang;
  if (box.dataset.drawn !== drawn){
    box.dataset.drawn = drawn;
    box.innerHTML = `<i>${esc(tr('f.cont'))}</i>` + opts([opt('cont', '', esc(tr('all'))), ...keys.map(k => opt('cont', k, `${esc(tr('cont.' + k))}<span class="n"></span>`))]);
  }
  box.querySelectorAll('[data-cont]').forEach(b => {
    const k = b.dataset.cont;
    b.setAttribute('aria-pressed', st.cont === k);
    if (k){ b.querySelector('.n').textContent = n[k] || 0; b.hidden = !n[k] && st.cont !== k; }
  });
}

/* ---------- the scale of months ----------
   Every conference is a line at the day it begins, taller and brighter the higher its level, like the
   lines in the spectrum of a star. */
const scale = (() => {
  const box = $('#ruler'), cv = box.querySelector('canvas'), g = cv.getContext('2d'), row = $('#months');
  const TALL = [30, 21, 15, 12, 10], lines = new Map();
  let keys = [], W = 0, H = 0, ratio = 1, raf = 0, last = 0, hot = '', only = null;
  function months(set){
    const out = [], push = (y, m) => out.push(`${y}-${pad(m)}`), run = (a, b) => { let [y, m] = a, [y2, m2] = b; while (y < y2 || y === y2 && m <= m2){ push(y, m); if (++m > 12){ m = 1; y++; } } };
    const num = k => k.split('-').map(Number);
    if (st.when === 'next12'){
      // this month (or the month a conference still running began) to 11 months ahead
      const first = set.reduce((f, c) => { const k = mkey(c); return k && k < f ? k : f; }, `${thisYear}-${pad(now0.getMonth() + 1)}`), end = new Date(winEnd);
      run(num(first), [end.getFullYear(), end.getMonth() + 1]);
    }else if (st.when === 'all'){
      const ks = set.map(mkey).filter(Boolean).sort();
      if (ks.length) run(num(ks[0]), num(ks.at(-1)));
    }else run([+st.when, 1], [+st.when, 12]);
    return out;
  }
  function set(all, picked){
    keys = months(all);
    const at = new Map(keys.map((k, i) => [k, i])), n = {};
    for (const c of picked){ const k = mkey(c); if (k) n[k] = (n[k] || 0) + 1; }
    const seen = new Set();
    for (const c of picked){
      const i = at.get(mkey(c)); if (i === undefined) continue;
      const [y, m] = keys[i].split('-').map(Number), x = (i + (+c.start.slice(8) - .5) / new Date(y, m, 0).getDate()) / keys.length, lv = lvlIdx(lvlOf(c));
      const o = lines.get(c.id) || {x, h: 0, a: 0};
      Object.assign(o, {X: x, HH: TALL[lv] ?? 10, A: 1, lv, color: lvl(lvlOf(c))[2], month: keys[i]});
      lines.set(c.id, o); seen.add(c.id);
    }
    for (const [id, o] of lines) if (!seen.has(id)) o.A = o.HH = 0;
    row.innerHTML = keys.map(k => { const [y, m] = k.split('-');
      return `<button type="button" class="mbtn" data-month="${k}" data-m="${+m}" data-y="${y}" aria-pressed="${st.month === k}" title="${esc(tr('ym.n', y, +m, n[k] || 0))}"><span class="m"></span><span class="n">${n[k] || ''}</span></button>`; }).join('');
    label(); wake();
  }
  /* As many names as there is room for: every month, every third, or only the years. */
  function label(){
    const w = W / (keys.length || 1), step = w >= (zh() ? 34 : 30) ? 1 : w >= 11 ? 3 : 12, full = w >= (zh() ? 78 : 62);   // full: room for the year too
    row.querySelectorAll('.mbtn').forEach((b, i) => {
      const m = +b.dataset.m, year = m === 1 || !i;
      b.firstChild.textContent = step === 12 ? (m === 1 ? b.dataset.y : '') : (m - 1) % step && i ? '' : year && full ? tr('ym', b.dataset.y, m) : m === 1 && i && !full ? b.dataset.y : tr('month', m);
      b.lastChild.hidden = w < 22;
    });
  }
  function draw(){
    g.setTransform(ratio, 0, 0, ratio, 0, 0);
    g.clearRect(0, 0, W, H);
    const n = keys.length || 1, w = W / n, floor = H - .5, chosen = keys.indexOf(st.month);
    if (chosen >= 0){ g.fillStyle = 'rgba(158,178,246,.13)'; g.fillRect(chosen * w, 0, w, H); }
    g.strokeStyle = 'rgba(170,182,224,.55)'; g.lineWidth = 1; g.beginPath(); g.moveTo(0, floor); g.lineTo(W, floor);
    for (let i = 0; i <= n; i++){
      const x = Math.min(W - .5, Math.round(i * w) + .5), year = keys[i]?.endsWith('-01');
      g.moveTo(x, floor); g.lineTo(x, floor - (year ? 11 : 7));
      if (w > 40 && i < n) for (let j = 1; j < 6; j++){ const u = Math.round((i + j / 6) * w) + .5; g.moveTo(u, floor); g.lineTo(u, floor - (j === 3 ? 4.5 : 3)); }
    }
    g.stroke();
    g.lineWidth = 1.4;
    for (const [id, o] of [...lines].sort((a, b) => b[1].lv - a[1].lv)){
      const x = o.x * W, on = id === hot || only?.has(id), out = only ? !on : chosen >= 0 && o.month !== st.month;
      g.globalAlpha = o.a * (out ? .22 : 1); g.strokeStyle = g.fillStyle = on ? '#f4efe2' : o.color;
      const top = floor - (on ? 36 : o.h);
      g.beginPath(); g.moveTo(x, floor); g.lineTo(x, top); g.stroke();
      if (on || !o.lv){ g.beginPath(); g.arc(x, top, on ? 2.6 : 1.7, 0, 7); g.fill(); }
    }
    g.globalAlpha = 1;
  }
  function tick(now){
    const f = still ? 1 : 1 - Math.exp(-Math.min(50, now - last) / 90); last = now; raf = 0;
    let busy = false;
    for (const [id, o] of lines){
      o.x += (o.X - o.x) * f; o.h += (o.HH - o.h) * f; o.a += (o.A - o.a) * f;
      if (Math.abs(o.X - o.x) * W > .2 || Math.abs(o.HH - o.h) > .2 || Math.abs(o.A - o.a) > .02) busy = true;
      else { o.x = o.X; o.h = o.HH; o.a = o.A; if (!o.A) lines.delete(id); }
    }
    draw();
    if (busy) raf = requestAnimationFrame(tick);
  }
  const wake = () => { if (!raf){ last = performance.now(); raf = requestAnimationFrame(tick); } };
  new ResizeObserver(() => {
    W = cv.clientWidth; H = cv.clientHeight; ratio = Math.min(devicePixelRatio || 1, 2.5);
    cv.width = Math.round(W * ratio); cv.height = Math.round(H * ratio);
    if (st){ label(); draw(); }
  }).observe(cv);
  return {set, label, hover(id){ if (id !== hot){ hot = id; wake(); } }, only(ids){ only = ids; wake(); }};
})();

/* ---------- cities ---------- */
function drawCities(set){
  const m = new Map(), t = Date.now();
  for (const c of set) for (const l of c.locs){
    if (st.cont && l.cont !== st.cont) continue;
    const k = ckey(l);
    let o = m.get(k);
    if (!o){ o = {k, lat: l.lat, lon: l.lon, cc: l.cc, country: l.country, names: {}, confs: []}; m.set(k, o); }
    o.names[l.city] = (o.names[l.city] || 0) + 1;
    if (!o.confs.includes(c)) o.confs.push(c);
  }
  cities = [...m.values()];
  for (const o of cities){
    o.name = Object.entries(o.names).sort((a, b) => b[1] - a[1])[0][0];
    o.lv = Math.min(...o.confs.map(c => lvlIdx(lvlOf(c))));
    o.color = sysDef().levels[o.lv][2];
    o.n = o.confs.length;
    o.soon = o.confs.some(c => { const n = nextDL(c, t); return n && n.t - t < 14 * DAY; });
    o.confs.sort((a, b) => startOf(a) - startOf(b));
  }
  if (st.city && !m.has(st.city)) st.city = '';
  sky?.show(cities);
}
/* The note beside a star: the conferences in that city, or the years a conference was there. */
function note(o, pinned){
  const x = pinned ? `<button type="button" class="x" aria-label="${esc(tr('popup.close'))}">×</button>` : '';
  if (!o.confs) return `<h3>${esc(o.name)}</h3><p>${esc([...new Set(o.when)].sort((a, b) => b - a).join(', '))}</p>`;
  const max = pinned ? Infinity : 6, more = o.confs.length - max;
  return `${x}<h3>${esc(placeName(o.name, o.cc, o.country))}</h3><ul>` + o.confs.slice(0, max).map(c =>
    `<li><a href="${esc(page(slug, c.series))}"><i class="mag" style="--c:${esc(lvl(lvlOf(c))[2])}"></i>${esc(c.title)} ${c.year}</a><span>${esc(fmtRange(c))}</span></li>`).join('')
    + '</ul>' + (more > 0 ? `<p>${esc(tr('more', more))}</p>` : '');
}
/* A click on a star narrows the list to that city; a click beside it, or on the cross, ends that. */
function pickCity(k){
  if (open || !k && !st.city) return;
  if (k === st.city) k = '';
  st.city = k;
  sky.select(k);
  drawList(true);
  if (k && wide()) $('#panel').scrollTo({top: 0, behavior: still ? 'auto' : 'smooth'});
}

/* ---------- the list ---------- */
function item({c, n}, t){
  const ddl = st.sort === 'ddl' && n, last = n && n.t <= t;  // last: no zone given, and the date is not over everywhere yet
  const left = ddl ? (last ? `<div class="left word" data-at="${n.u}" data-last>${esc(tr('cd.last'))}</div>` : `<div class="left ${leftClass(n.t - t)}" data-at="${n.t}">${countdown(n.t - t)}</div>`)
    : c.start ? `<div class="left long">${tr('md', ...md(c.start))}</div>` : `<div class="left word">${esc(tr('tbd'))}</div>`;
  // several deadlines: rounds in ccf-deadlines, kinds of submission (posters, late-breaking) in our own
  // data; what follows "; " in a comment is for maintainers
  const kind = slug !== 'cs' && n && c.dl.length > 1 ? n.note.split('; ')[0] : '';
  const free = n && (n.zone === 'unstated' || n.zone === 'submitter');  // the organiser names no zone
  const tip = !n ? '' : (free ? tr('official.' + n.zone, n.raw) : tr('official', n.raw, n.zone)) + (n.note ? `\n${n.note}` : '');
  const closes = !n ? esc(status(c, t)) : `${esc(tr('kind.' + n.k))}${n.round > 1 && !kind ? esc(tr('round', n.round)) : ''} ${esc(fmtDL(n))}`
    + (ddl ? '' : ` · ${esc(last ? tr('cd.last') : tr('due', Math.max(1, Math.floor((n.t - t) / DAY))))}`);
  const [, level, color] = lvl(lvlOf(c));
  // the Chinese name in Chinese, the full official name in English
  const alt = c.title_zh ? (zh() ? c.title_zh : c.full) : '';
  return `<li class="item${ddl && n.t - t < 7 * DAY ? ' soon' : ''}" data-id="${esc(c.id)}" tabindex="0">${left}`
    + `<div class="what"><div class="nm"><span><a href="${esc(page(slug, c.series))}" title="${esc(c.full)}">${esc(c.title)} ${c.year}</a>`
    + (c.link ? `\u2060<a class="ext" href="${safeUrl(c.link)}" target="_blank" rel="noopener" title="${esc(tr('site'))}" aria-label="${esc(`${c.title} ${c.year} ${tr('site')}`)}">↗</a>` : '') + '</span>'
    + (alt && zh() ? `<span class="alt">${esc(alt)}</span>` : '') + '</div>'
    + `<span class="lv">${esc(L(level))}<i class="mag" style="--c:${esc(color)}"></i></span>` + (alt && !zh() ? `<p class="alt" title="${esc(alt)}">${esc(alt)}</p>` : '')
    + `<p><em>${esc(where(c))}</em> · ${esc(fmtRange(c))}${c.hybrid ? ' · ' + esc(tr('hybrid')) : ''}</p>`
    + `<p class="due"><span title="${esc(tip)}">${closes}${kind ? ` · ${esc(kind)}` : ''}</span>${free ? `<span class="tz">${esc(tr('zone.' + n.zone))}</span>` : ''}<span class="fd">${esc(subLabel(c.sub))}</span></p></div></li>`;
}
/* Rows on screen glide to their new places, and new ones fade in. */
function glide(list, change){
  if (still) return change();
  const frame = wide() ? $('#panel').getBoundingClientRect() : {top: 0, bottom: innerHeight}, old = new Map();
  for (const li of list.children){ const r = li.getBoundingClientRect(); if (r.top > frame.bottom) break; if (r.bottom > frame.top) old.set(li.dataset.id, r.top); }
  change();
  let i = 0;
  for (const li of list.children){
    const r = li.getBoundingClientRect();
    if (r.top > frame.bottom) break;
    if (r.bottom < frame.top) continue;
    const was = old.get(li.dataset.id);
    if (was === undefined) li.animate([{opacity: 0, transform: 'translateY(9px)'}, {opacity: 1, transform: 'none'}], {duration: 280, delay: Math.min(i++ * 22, 180), easing: EASE, fill: 'backwards'});
    else if (Math.abs(was - r.top) > 1) li.animate([{transform: `translateY(${was - r.top}px)`}, {transform: 'none'}], {duration: 360, easing: EASE});
  }
}
let rest = '', later = 0;       // rows that are not in the page yet: the long tail of a list waits for a free moment
const FIRST = 40;
function finish(){ cancelIdleCallback?.(later); if (rest){ $('#list').insertAdjacentHTML('beforeend', rest); rest = ''; } }
const cancelIdleCallback = window.cancelIdleCallback?.bind(window), idle = f => window.requestIdleCallback ? requestIdleCallback(f, {timeout: 500}) : setTimeout(f, 60);
function drawList(moving = false){
  const t = Date.now(), rows = shown.filter(byCity).map(c => ({c, n: nextDL(c, t)}));
  let html;
  if (st.sort === 'ddl'){
    const due = rows.filter(r => r.n).sort((a, b) => a.n.t - b.n.t), over = rows.filter(r => !r.n).sort((a, b) => startOf(a.c) - startOf(b.c));
    html = [...due.map(r => item(r, t)), ...(over.length ? [`<li class="sep">${esc(tr('sep', over.length))}</li>`, ...over.map(r => item(r, t))] : [])];
  } else html = rows.sort((a, b) => startOf(a.c) - startOf(b.c)).map(r => item(r, t));
  const list = $('#list'), change = () => {
    finish();
    list.innerHTML = html.slice(0, FIRST).join('') || `<li class="empty">${esc(tr('empty'))}</li>`;
    rest = html.slice(FIRST).join('');
    if (rest) later = idle(finish);
  };
  if (moving) glide(list, change); else change();
  $('#summary').innerHTML = tr('summary', rows.length, new Set(rows.flatMap(r => r.c.locs.map(ckey))).size, rows.filter(r => r.n).length);
  const act = [];
  if (st.q.trim()) act.push(['q', tr('chip.q', st.q.trim())]);
  if (st.month) act.push(['month', tr('ym', st.month.slice(0, 4), +st.month.slice(5))]);
  if (st.city){ const o = cities.find(o => o.k === st.city); if (o) act.push(['city', tr('chip.city', o.name)]); }
  $('#active').innerHTML = act.map(([k, l]) => `<button type="button" data-clear="${k}" aria-label="${esc(tr('clear', l))}">${esc(l)} ×</button>`).join('');
}
function drawFoot(){
  $('#zone').textContent = tr('zone.shown', zoneName());
  $('#pfoot').innerHTML = tr(slug === 'cs' ? 'foot.cs' : 'foot.curated') + (zh() ? '' : ' ') + tr('foot.common')
    + (D ? ` <span>${tr('foot.gen', esc(D.generated.slice(0, 10)), page('conferences', '').replace(/\/\/$/, '/'))}</span>` : '');
}

/* ---------- drawing all of it ---------- */
function render({moving = false, fit = false} = {}){
  const B = base();
  syncFilters();
  drawConts(B.filter(byMonth));
  shown = B.filter(c => byCont(c) && byMonth(c));
  scale.set(B, B.filter(byCont));
  drawCities(shown);
  if (fit) view();
  keepFocus(() => drawList(moving));
}
const view = (animate = true) => st.cont && cities.length ? sky?.around(cities, animate, 5) : sky?.home(animate);

/* ---------- from place to place ----------
   Links to a discipline or a conference are followed inside the page. */
const root = new URL(BASE).pathname;
function parse(href){
  const u = new URL(href, location.href);
  if (u.origin !== location.origin || !u.pathname.startsWith(root)) return null;
  const [s, key = '', more] = u.pathname.slice(root.length).replace(/index\.html$/, '').split('/');
  return SITE[s] && !more ? {slug: s, key, at: u.searchParams.get('at') || ''} : null;
}
let trip = 0;
async function go(to, push = ''){
  const mine = ++trip;
  const slow = setTimeout(() => document.body.classList.add('waiting'), 180);
  try{
    const bar = document.querySelector(`.disc a[href^="${CSS.escape(BASE + to.slug)}/"]`);
    if (to.slug !== slug && bar){   // the ribbon moves at once, whatever the network does
      document.querySelectorAll('.disc [aria-current]').forEach(a => a.removeAttribute('aria-current'));
      bar.setAttribute('aria-current', 'page');
      CM.center(true);
    }
    const found = await data(to.slug);
    if (mine !== trip) return;
    const id = to.at && found.confs.find(c => c.id === to.at), key = to.key || (id ? id.series : '');
    const doc = key ? await article(to.slug, key) : null;
    if (mine !== trip) return;
    if (push && push !== location.href) history.pushState(null, '', push);
    if (to.slug !== slug || !st) enter(to.slug, found);
    if (doc) show(key, doc); else if (open) hide();
    title(doc);
  }catch(e){
    if (mine !== trip) return;
    console.error(e);
    if (push) location.href = push; else fail(e);
  }finally{
    clearTimeout(slow);
    if (mine === trip) document.body.classList.remove('waiting');
  }
}
function title(doc){
  const names = doc ? doc.title : Object.fromEntries(['zh', 'en'].map(l => [l, `${SITE[slug].name[l]} · Conference Map`]));
  const el = document.querySelector('title');
  el.dataset.zh = names.zh; el.dataset.en = names.en;
  document.title = names[I18N.lang];
}
/* Another discipline: the map stays, the stars change. */
function enter(s, d){
  const first = !D, name = SITE[s].name;
  slug = CM.slug = document.body.dataset.slug = s;
  D = d;
  byId = new Map(D.confs.map(c => [c.id, c]));
  load();
  for (const [el, a, b] of [[$('#name'), name.zh, name.en], [$('#name2'), name.en, '']]){ el.dataset.zh = a; el.dataset.en = b; el.textContent = zh() ? a : b; }
  if (!first) $('#q').value = '';
  $('#f-cont').dataset.drawn = '';
  sky?.select('');
  drawFilters();
  render({moving: !first && !open, fit: !first && !open});
  drawFoot();
  if (first) return;
  place = 0; lastRow = '';
  window.scrollTo(0, 0); $('#panel').scrollTop = 0;
  if (!still) for (const el of [$('.ph'), $('#filters')]) el.animate([{opacity: 0, transform: 'translateY(6px)'}, {opacity: 1, transform: 'none'}], {duration: 320, easing: EASE});
}

/* ---------- one conference in the column ---------- */
const articles = new Map();
/* The page of a conference: its <main>, and its title in both languages. */
function article(s, key){
  const at = `${s}/${key}`;
  if (!articles.has(at)) articles.set(at, fetch(`${BASE}${at}/`).then(r => r.ok ? r.text() : Promise.reject(new Error(`${at}: HTTP ${r.status}`))).then(text => {
    const doc = new DOMParser().parseFromString(text, 'text/html'), main = doc.querySelector('main.doc'), t = doc.querySelector('title');
    if (!main) throw new Error(`${at}: not a conference`);
    main.querySelectorAll('a[href]').forEach(a => a.setAttribute('href', new URL(a.getAttribute('href'), `${BASE}${at}/`).href));  // its links count from its own address
    return {html: main.innerHTML, title: {zh: t.dataset.zh, en: t.dataset.en}};
  }).catch(e => { articles.delete(at); throw e; }));
  return articles.get(at);
}
let trails = null;
const trail = async (s, key) => {
  trails ||= fetch(BASE + TRAILS).then(r => r.ok ? r.json() : {}).catch(() => ({}));
  const line = (await trails)[s]?.[key] || [];                    // [[year, latitude, longitude, city], ...], oldest first
  const now = D.confs.filter(c => c.series === key && (c.e ?? Infinity) >= Date.now()).map(c => c.year);
  return line.map(([year, lat, lon, name]) => ({year, lat, lon, name, next: now.includes(year)}));
};
const nextFirst = stops => [...stops.filter(s => s.next), ...stops.filter(s => !s.next).reverse()];
const scroller = () => wide() ? $('#panel') : document.scrollingElement;
let place = 0, lastRow = '';
/* The column turns over from the list to a conference and back. */
async function turn(on, change){
  const [out, into] = on ? [$('#leaf'), $('#detail')] : [$('#detail'), $('#leaf')], dx = on ? 20 : -20;
  if (!still && !out.hidden) await out.animate([{opacity: 1, transform: 'none'}, {opacity: 0, transform: `translateX(${-dx * .7}px)`}], {duration: 120, easing: 'ease-in'}).finished.catch(() => {});
  change(out, into);
  if (!still) into.animate([{opacity: 0, transform: `translateX(${dx}px)`}, {opacity: 1, transform: 'none'}], {duration: 340, easing: EASE});
}
function show(key, doc){
  const again = !!open, box = $('#detail');
  if (!again){ place = scroller().scrollTop; lastRow = document.activeElement?.closest?.('.item')?.dataset.id || ''; }
  const now = open = {key, view: null};
  turn(true, (list, detail) => {
    if (open !== now) return;
    list.hidden = true; detail.hidden = false;
    detail.innerHTML = `<article class="doc">${doc.html}</article>`;
    I18N.apply(detail);
    now.view = CM.conference(detail);
    document.body.classList.add('reading');
    scroller().scrollTop = 0;
    const h = detail.querySelector('h1'); h.tabIndex = -1; h.style.outline = 'none'; h.focus({preventScroll: true});
  });
  const ids = new Set(D.confs.filter(c => c.series === key).map(c => c.id));
  scale.only(ids);
  sky?.select('');
  trail(slug, key).then(stops => {
    if (open !== now || !sky) return;
    sky.follow(stops, true);
    sky.around(nextFirst(stops));
  });
}
function hide(){
  open = null;
  clearTimeout(hover.t); hover.id = '';
  scale.only(null);
  sky?.follow(null);
  view();
  if (st.city) sky?.select(st.city);
  turn(false, (detail, list) => {
    if (open) return;
    detail.hidden = true; detail.innerHTML = ''; list.hidden = false;
    document.body.classList.remove('reading');
    finish();
    scroller().scrollTop = place;
    document.querySelector(`.item[data-id="${CSS.escape(lastRow)}"]`)?.focus({preventScroll: true});
  });
}

/* ---------- pointing at a row: its star, its line on the scale, and where the conference has been ---------- */
const hover = {t: 0, id: ''};
function point(id){
  if (id === hover.id || open) return;
  hover.id = id;
  clearTimeout(hover.t);
  const c = byId.get(id);
  scale.hover(id);
  sky?.hover(c?.locs.length ? ckey(c.locs[0]) : '');
  if (!c) return sky?.follow(null);
  hover.t = setTimeout(async () => {
    article(slug, c.series).catch(() => {});       // likely to be opened next
    const stops = await trail(slug, c.series);
    if (hover.id === id && !open) sky?.follow(stops.length > 1 ? stops : null);
  }, 240);
}

/* ---------- events ---------- */
document.addEventListener('click', e => {
  if (e.defaultPrevented || e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
  const a = e.target.closest('a[href]');
  if (!a || a.target && a.target !== '_self') return;
  const to = parse(a.href);
  if (!to) return;
  e.preventDefault();
  if (a.closest('#hits')){ $('#q').value = ''; $('#q').blur(); $('#hits').hidden = true; $('#search').classList.remove('open'); if (st?.q){ st.q = ''; render(); } }
  if (a.closest('.brand') && to.slug === slug && !open) return reset();
  go(to, a.href);
});
/* The name of the site, on the first page: everything as it was at the beginning. */
function reset(){ Object.assign(st, {q: '', cont: '', month: '', city: ''}); $('#q').value = ''; sky?.select(''); render({moving: true, fit: true}); scroller().scrollTo({top: 0, behavior: still ? 'auto' : 'smooth'}); }
addEventListener('popstate', () => { const to = parse(location.href); if (to) go(to); });
history.scrollRestoration = 'manual';
for (const type of ['pointerover', 'pointerdown', 'focusin']) $('.disc').addEventListener(type, e => { const to = e.target.closest('a') && parse(e.target.closest('a').href); if (to) data(to.slug).catch(() => {}); });

$('#leaf').addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b || !D) return;
  const d = b.dataset;
  if ('rest' in d){ $('#f-sub').classList.remove('short'); b.hidden = true; return; }
  if (b.id === 'f-open') st.open = !st.open;
  else if (d.sys){ st.sys = d.sys; drawLevels(); }
  else if ('lvl' in d) st.levels = {...st.levels, [sysDef().key]: pick(allLevels(), allLevelsOn() ? [] : selLevels(), d.lvl)};
  else if ('sub' in d) st.subs = pick(subs(), st.subs, d.sub);
  else if ('cont' in d){ st.cont = st.cont === d.cont ? '' : d.cont; st.city = ''; sky?.select(''); render({moving: true, fit: true}); return; }
  else if (d.sort){ st.sort = d.sort; syncFilters(); drawList(true); save(); return; }
  else if (d.clear === 'q'){ st.q = ''; $('#q').value = ''; }
  else if (d.clear === 'month') st.month = '';
  else if (d.clear === 'city') return pickCity('');
  else if (b.id === 'cal') return calendar();
  else return;
  render({moving: true}); save();
});
$('.projector').addEventListener('click', () => $('#proj [aria-pressed=false]')?.click());   // it is what makes the projection
$('.desk').addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b || !D) return;
  const d = b.dataset;
  if (d.proj){
    if (!sky) return;
    sky.project(d.proj);
    try{ localStorage.setItem('conf-map:proj', d.proj); }catch{}
    b.parentElement.querySelectorAll('[data-proj]').forEach(x => x.setAttribute('aria-pressed', x === b));
  }
  else if (b.id === 'zin') sky?.zoom(1);
  else if (b.id === 'zout') sky?.zoom(-1);
  else {
    if (d.when){ st.when = d.when; st.month = ''; } else if (d.month) st.month = st.month === d.month ? '' : d.month; else return;
    if (open) return leave().then(() => { render(); save(); });
    render({moving: true}); save();
  }
});
/* Back to the list, when something is chosen on the desk while a conference is open. */
const leave = () => go({slug, key: '', at: ''}, new URL(page(slug, '').replace(/\/\/$/, '/'), location.href).href);
let qTimer;
$('#q').addEventListener('input', e => { clearTimeout(qTimer); qTimer = setTimeout(() => { if (!D) return; st.q = e.target.value; st.city = ''; sky?.select(''); render({moving: true}); }, 150); });
/* The subscription dialog starts from the level and the field selected in the filters. */
function calendar(){
  const levels = SITE[slug].levels, sel = allLevelsOn() ? '' : selLevels().join();
  const level = levels.find(l => l.sys === sysDef().key && l.levels.join() === sel) || levels[0];
  CM.subscribe({title: L(SITE[slug].name), path: v => `calendar/${slug}/${v.level}${v.sub && '.' + v.sub.toLowerCase()}`, choices: [
    {key: 'level', label: tr(SITE[slug].rank), value: level.key, options: levels.map(l => [l.key, L(l.label)])},
    {key: 'sub', label: tr('f.sub'), value: st.subs.length === 1 ? st.subs[0] : '', options: [['', tr('all')], ...subs().map(k => [k, subLabel(k)])]}]});
}
$('#filters').addEventListener('toggle', () => { if (D) fold(); });
document.fonts?.ready.then(() => { if (D) fold(); });
const list = $('#list');
const enterRow = li => { const c = byId.get(li.dataset.id); if (c) go({slug, key: c.series, at: ''}, new URL(page(slug, c.series), location.href).href); };
list.addEventListener('click', e => { if (e.target.closest('a')) return; const li = e.target.closest('.item'); if (li && !String(getSelection())) enterRow(li); });
list.addEventListener('keydown', e => { if (e.key === 'Enter' && e.target.classList.contains('item')) enterRow(e.target); });
if (matchMedia('(hover: hover)').matches){
  list.addEventListener('pointermove', e => { if (e.movementX || e.movementY) point(e.target.closest('.item')?.dataset.id || ''); }, {passive: true});
  list.addEventListener('pointerleave', () => point(''));
}
setInterval(() => {
  open?.view?.tick();
  const t = Date.now(), els = [...document.querySelectorAll('#list [data-at]')];
  if (els.some(el => +el.dataset.at <= t)) render();  // a deadline just passed: move it out of the open list
  else els.forEach(el => { if (!('last' in el.dataset)) el.innerHTML = countdown(+el.dataset.at - t); });
}, 30000);
document.addEventListener('langchange', () => {
  sky?.label(tr('map'));
  drawFoot();
  if (!D) return;
  keepFocus(drawFilters);
  render();
  open?.view?.draw();
  sky?.retell();
});

/* ---------- start ---------- */
const fail = e => { const el = $('#loading'); if (el){ el.removeAttribute('data-t'); el.textContent = tr('failed', e.message === 'nomaplib' ? tr('nomaplib') : e.message); } };
document.querySelectorAll('.top a[href], link[rel=icon]').forEach(a => { a.href = a.href; });   // in full, for the addresses to come
if (!wide()) $('#filters').open = false;
(async () => {
  const to = parse(location.href);
  drawFoot();
  const map = window.maplibregl ? Sky.open({
    projection: projection(), tip: note, onPick: pickCity,
    onHover(k){ const c = k && cities.find(o => o.k === k)?.confs; scale.hover(c?.length === 1 ? c[0].id : ''); },
  }) : Promise.reject(new Error('nomaplib'));
  map.catch(() => {});
  await go(to);
  try{
    sky = await map;
    sky.label(tr('map'));
    sky.show(cities);
    syncFilters();
    if (open){ const now = open; trail(slug, now.key).then(s => { if (open === now){ sky.follow(s, true); sky.around(nextFirst(s), false); } }); }
    else view(false);
    $('#loading')?.remove();
    $('.dome').classList.add('lit');
    idle(() => trail(slug, ''));
  }catch(e){ console.error(e); fail(e); }
})();
}
