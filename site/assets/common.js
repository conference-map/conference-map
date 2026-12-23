/* Conference Map · what the map page and the conference pages share: names, dates and deadlines in the
 * interface language, the search box in the top bar, calendar subscriptions, the star count.
 * Loaded after i18n.js; the page's own script uses CM.*. */
const CM = (() => {
const $ = s => document.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const safeUrl = u => /^https?:\/\//i.test(u || '') ? esc(u) : '#';
const tr = I18N.t;
const zh = () => I18N.lang === 'zh';
const pad = n => String(n).padStart(2, '0');
const DAY = 864e5;
const BASE = new URL(document.body.dataset.base || './', location.href).href;  // in full: the map page changes its address
let slug = document.body.dataset.slug || '';                                    // and its discipline
const now0 = new Date(), thisYear = now0.getFullYear();

/* ---------- places ---------- */
const CN = {US:'美国',CN:'中国',HK:'中国香港',MO:'中国澳门',TW:'中国台湾',JP:'日本',KR:'韩国',SG:'新加坡',IN:'印度',VN:'越南',TH:'泰国',MY:'马来西亚',ID:'印度尼西亚',KH:'柬埔寨',AE:'阿联酋',TR:'土耳其',IL:'以色列',QA:'卡塔尔',SA:'沙特阿拉伯',PH:'菲律宾',LK:'斯里兰卡',NP:'尼泊尔',BD:'孟加拉国',PK:'巴基斯坦',KZ:'哈萨克斯坦',UZ:'乌兹别克斯坦',MN:'蒙古',JO:'约旦',LB:'黎巴嫩',OM:'阿曼',BH:'巴林',KW:'科威特',IR:'伊朗',GE:'格鲁吉亚',AM:'亚美尼亚',AZ:'阿塞拜疆',MV:'马尔代夫',
  GB:'英国',IE:'爱尔兰',FR:'法国',DE:'德国',IT:'意大利',ES:'西班牙',PT:'葡萄牙',NL:'荷兰',BE:'比利时',LU:'卢森堡',CH:'瑞士',AT:'奥地利',CZ:'捷克',SK:'斯洛伐克',PL:'波兰',HU:'匈牙利',RO:'罗马尼亚',BG:'保加利亚',GR:'希腊',CY:'塞浦路斯',HR:'克罗地亚',SI:'斯洛文尼亚',RS:'塞尔维亚',DK:'丹麦',SE:'瑞典',NO:'挪威',FI:'芬兰',IS:'冰岛',EE:'爱沙尼亚',LV:'拉脱维亚',LT:'立陶宛',MT:'马耳他',RU:'俄罗斯',UA:'乌克兰',MC:'摩纳哥',ME:'黑山',MK:'北马其顿',AL:'阿尔巴尼亚',BA:'波黑',MD:'摩尔多瓦',BY:'白俄罗斯',
  CA:'加拿大',MX:'墨西哥',CR:'哥斯达黎加',PA:'巴拿马',BB:'巴巴多斯',KN:'圣基茨和尼维斯',CU:'古巴',PR:'波多黎各',BS:'巴哈马',DO:'多米尼加',GD:'格林纳达',JM:'牙买加',TT:'特立尼达和多巴哥',CW:'库拉索',AW:'阿鲁巴',GT:'危地马拉',BR:'巴西',AR:'阿根廷',CL:'智利',UY:'乌拉圭',CO:'哥伦比亚',PE:'秘鲁',EC:'厄瓜多尔',BO:'玻利维亚',PY:'巴拉圭',VE:'委内瑞拉',
  AU:'澳大利亚',NZ:'新西兰',FJ:'斐济',ZA:'南非',MA:'摩洛哥',EG:'埃及',KE:'肯尼亚',NG:'尼日利亚',RW:'卢旺达',TN:'突尼斯',ZM:'赞比亚',GH:'加纳',ET:'埃塞俄比亚',UG:'乌干达',TZ:'坦桑尼亚',SN:'塞内加尔',MU:'毛里求斯',NA:'纳米比亚',BW:'博茨瓦纳',ZW:'津巴布韦',MZ:'莫桑比克',MG:'马达加斯加',CM:'喀麦隆',CI:'科特迪瓦',DZ:'阿尔及利亚'};
/* Country name in the interface language (the data carries the English name). */
const country = (cc, en) => zh() ? CN[cc] || en || cc : en || cc;
/* "City, Country"; for a city-state just its name ("Singapore", in Chinese "新加坡"). */
const sameName = (a, b) => { const k = x => String(x || '').toLowerCase().replace('macau', 'macao'); return k(a) === k(b); };
const placeName = (city, cc, en) => sameName(city, en) ? (zh() ? CN[cc] || city : city) : tr('place', city, country(cc, en));

/* ---------- dates and deadlines ---------- */
const md = s => s.split('-').slice(1).map(Number);
/* "2027-07-20", "2027-07-29" -> "7月20–29日", "Jul 20–29"; with the year when it is not `plain`. */
function fmtRange(start, end, plain = String(thisYear)){
  end = end || start;
  const [m1, d1] = md(start), [m2, d2] = md(end), y1 = start.slice(0, 4), y2 = end.slice(0, 4), cross = y1 !== y2;  // "Dec 28, 2027 – Jan 3, 2028"
  return tr('range', cross || y1 !== plain ? y1 : '', m1, d1, cross ? y2 : '', m2, d2);
}
/* "2027-01-12 23:59:00" in the visitor's own time zone; a bare date means the end of that day. */
const localTime = raw => { const [d, h] = raw.split(/[ T]+/); return Date.parse(`${d}T${h || '23:59:59'}`); };
/* A deadline from the data -> t, the moment it is counted down to, and u, the moment it is over everywhere.
   u differs from t only without a time zone (zone 'unstated'): t is then the end of the date in the first
   zone on Earth to finish it, and the deadline stays open until the date is over in the last one. */
const moments = (x, zone) => ({t: !x.at ? null : zone === 'submitter' ? localTime(x.raw) : Date.parse(x.at), u: x.until ? Date.parse(x.until) : 0});
/* In the visitor's time zone; as the organiser wrote it when no zone was given. `year`: write the year too. */
function fmtDL(x, year = false){
  if (x.zone === 'unstated'){ const [d, h] = x.raw.split(/[ T]+/); return tr('dl', year ? d.slice(0, 4) : '', ...md(d), h ? h.slice(0, 5) : ''); }
  const d = new Date(x.t);
  return tr('dl', year ? d.getFullYear() : '', d.getMonth() + 1, d.getDate(), `${pad(d.getHours())}:${pad(d.getMinutes())}`);
}
/* "北京时间", "Pacific Time": the visitor's time zone by name, or its UTC offset where the browser has no name. */
function zoneName(){
  try{
    const lang = zh() ? 'zh-CN' : 'en-US', id = Intl.DateTimeFormat().resolvedOptions().timeZone;
    if (zh() && /^(Asia\/(Shanghai|Chongqing|Harbin|Urumqi)|PRC)$/.test(id)) return '北京时间';
    const name = Intl.DateTimeFormat(lang, {timeZoneName: 'longGeneric'}).formatToParts(now0).find(p => p.type === 'timeZoneName')?.value;
    if (name) return name;
  }catch{}
  const m = -now0.getTimezoneOffset(), a = Math.abs(m);
  return `UTC${m < 0 ? '−' : '+'}${Math.floor(a / 60)}${a % 60 ? ':' + pad(a % 60) : ''}`;
}
/* "13天", "5时32分"; leftClass() says how large it can be set. */
const leftClass = ms => ms <= 0 ? 'word' : ms < DAY ? 'hours' : '';
function countdown(ms){
  if (ms <= 0) return tr('cd.over');
  const d = Math.floor(ms / DAY);
  if (d >= 1) return tr('cd.d', d);
  const h = Math.floor(ms / 36e5), m = Math.floor(ms % 36e5 / 6e4);
  return h ? tr('cd.hm', h, m) : tr('cd.m', m);
}
/* The page of a conference. A language given in the URL goes along. */
const page = (slug, key) => I18N.link(`${BASE}${slug}/${key}/`);

/* ---------- search across all disciplines ----------
   data/search.json: one row per series, [discipline, key, title, full name, Chinese name, editions, other name],
   where editions are [year, start, [[city, country code, country], ...]] from this year on. Fetched on first use. */
function search(){
  const box = $('#search'), q = $('#q'), hits = $('#hits');
  if (!box || !hits) return;
  const MAX = 40;
  let index = null, loading = null, at = -1;
  const load = () => loading ||= fetch(`${BASE}data/search.json`)
    .then(r => r.ok ? r.json() : Promise.reject(new Error(`HTTP ${r.status}`)))
    .then(j => {
      index = j.series.map(([slug, key, title, full, cn, editions, other = '']) => ({slug, key, title, full, cn,
        name: title.toLowerCase(), other, hay: `${title} ${other} ${full} ${cn}`.toLowerCase(),
        eds: editions.map(([y, start, locs]) => ({y, start, locs, hay: `${y} ${locs.map(([c, cc, en]) => `${c} ${en} ${CN[cc] || ''}`).join(' ')}`.toLowerCase()}))}));
      index.names = Object.fromEntries(j.disciplines.map(d => [d.slug, d.short]));
    })
    .catch(e => { loading = null; console.warn('search:', e.message); });
  /* Every word must be found in the names of a series or in one of its editions (city, country, year).
     Titles come before full names, names before places, the current discipline before the others. */
  function find(text){
    const words = text.toLowerCase().split(/\s+/).filter(Boolean), whole = words.join(' '), out = [];
    const ahead = e => !e.start || Date.parse(e.start) >= Date.now() - 5 * DAY;
    for (const s of index){
      const rest = words.filter(w => !s.hay.includes(w));
      const eds = s.eds.filter(e => rest.every(w => e.hay.includes(w)));
      if (rest.length && !eds.length) continue;
      const ed = eds.find(ahead) || eds.at(-1), inTitle = words.filter(w => s.name.includes(w)).length;
      const score = (s.name === whole || s.other === whole ? 100 : s.name.startsWith(whole) ? 60 : 0) + inTitle * 10 + (rest.length ? 0 : 5)
        + (ed && ahead(ed) ? 2 : 0) + (s.slug === slug ? 1 : 0);
      out.push({s, ed, score});
    }
    return out.sort((a, b) => b.score - a.score || (a.ed?.start || '9').localeCompare(b.ed?.start || '9') || a.s.name.localeCompare(b.s.name));
  }
  // on a phone the field is only a lens until it is in use, or its results are on screen
  const spread = () => box.classList.toggle('open', box.contains(document.activeElement) || !hits.hidden);
  const close = () => { hits.hidden = true; at = -1; q.setAttribute('aria-expanded', 'false'); q.removeAttribute('aria-activedescendant'); spread(); };
  function draw(){
    const text = q.value.trim();
    if (!index || text.length < 2 && !/[\u4e00-\u9fff]/.test(text)) return close();
    const found = find(text);
    at = -1; q.removeAttribute('aria-activedescendant');
    hits.innerHTML = found.slice(0, MAX).map(({s, ed}, i) => {
      const where = !ed ? '' : [ed.start ? tr('ym', ed.start.slice(0, 4), +ed.start.slice(5, 7)) : tr('when.year', ed.y),
        ed.locs.slice(0, 2).map(l => placeName(...l)).join(' / ')].filter(Boolean).join(' · ');
      return `<a role="option" id="hit-${i}" tabindex="-1" href="${esc(page(s.slug, s.key))}"><b>${esc(s.title)}</b><i>${esc(I18N.L(index.names[s.slug]))}</i>`
        + `<span>${esc((zh() && s.cn) || s.full)}</span>${where ? `<small>${esc(where)}</small>` : ''}</a>`;
    }).join('') + (found.length > MAX ? `<p>${esc(tr('search.more', found.length - MAX))}</p>` : '') || `<p>${esc(tr('search.none'))}</p>`;
    hits.scrollTop = 0;
    hits.hidden = false; q.setAttribute('aria-expanded', 'true');
  }
  function move(step){
    const rows = [...hits.querySelectorAll('a')]; if (!rows.length) return;
    rows[at]?.classList.remove('on');
    at = (at + step + rows.length + (at < 0 && step < 0 ? 1 : 0)) % rows.length;
    rows[at].classList.add('on'); rows[at].scrollIntoView({block: 'nearest'});
    q.setAttribute('aria-activedescendant', rows[at].id);
  }
  q.addEventListener('focus', () => { spread(); load().then(() => { if (document.activeElement === q) draw(); }); });
  q.addEventListener('input', () => { load().then(draw); });
  q.addEventListener('keydown', e => {
    if (e.key === 'Escape' && !hits.hidden){ e.preventDefault(); close(); }
    else if (e.key === 'ArrowDown' || e.key === 'ArrowUp'){ e.preventDefault(); if (hits.hidden) draw(); else move(e.key === 'ArrowDown' ? 1 : -1); }
    else if (e.key === 'Enter'){ const on = hits.hidden ? null : hits.querySelectorAll('a')[at]; if (on) on.click(); else close(); }
  });
  document.addEventListener('pointerdown', e => { if (!box.contains(e.target)) close(); });
  box.addEventListener('focusout', e => { if (e.relatedTarget && !box.contains(e.relatedTarget)) close(); setTimeout(spread, 250); });
  document.addEventListener('langchange', () => { if (!hits.hidden) draw(); });
}

/* ---------- calendar subscriptions ----------
   One dialog for a conference and for a whole discipline. `choices` ([{key, label, options: [[value, label]], value}])
   are pull-downs that pick the calendar; `path(values)` gives its address below BASE, without ".<lang>.ics". */
let dialog = null;
function subscribe({title, choices = [], path}){
  dialog?.remove();
  const d = dialog = document.createElement('dialog');
  d.className = 'subs';
  d.innerHTML = `<form method="dialog"><button class="x" aria-label="${esc(tr('popup.close'))}">×</button></form><h2>${esc(tr('cal.title', title))}</h2>`
    + choices.map(c => `<label><span>${esc(c.label)}</span><select data-k="${esc(c.key)}">${c.options.map(([v, l]) =>
      `<option value="${esc(v)}"${v === c.value ? ' selected' : ''}>${esc(l)}</option>`).join('')}</select></label>`).join('')
    + `<div class="to"><a class="btn" data-to="google" target="_blank" rel="noopener">${esc(tr('cal.google'))}</a><a class="btn" data-to="apple">${esc(tr('cal.apple'))}</a>`
    + `<a class="btn" data-to="outlook" target="_blank" rel="noopener">${esc(tr('cal.outlook'))}</a></div>`
    + `<label class="url"><span>${esc(tr('cal.url'))}</span><input readonly><button type="button" class="btn">${esc(tr('cal.copy'))}</button></label>`
    + `<p>${esc(tr('cal.note'))}</p>`;
  document.body.append(d);
  const input = d.querySelector('input'), copy = d.querySelector('.url button');
  const update = () => {
    const v = Object.fromEntries([...d.querySelectorAll('select')].map(s => [s.dataset.k, s.value]));
    const url = new URL(`${BASE}${path(v)}.${I18N.lang}.ics`, location.href).href, webcal = url.replace(/^https?:/, 'webcal:');
    input.value = url;
    copy.textContent = tr('cal.copy');
    d.querySelector('[data-to=google]').href = `https://calendar.google.com/calendar/render?cid=${encodeURIComponent(webcal)}`;
    d.querySelector('[data-to=apple]').href = webcal;
    d.querySelector('[data-to=outlook]').href = `https://outlook.live.com/calendar/0/addfromweb?url=${encodeURIComponent(url)}&name=${encodeURIComponent('Conference Map')}`;
  };
  d.addEventListener('change', update);
  input.addEventListener('focus', () => input.select());
  copy.addEventListener('click', async () => {
    try{ await navigator.clipboard.writeText(input.value); }catch{ input.select(); document.execCommand('copy'); }
    copy.textContent = tr('cal.copied');
  });
  d.addEventListener('click', e => { if (e.target === d) d.close(); });  // outside the box
  d.addEventListener('close', () => { d.remove(); if (dialog === d) dialog = null; });
  update();
  d.showModal();
}
document.addEventListener('langchange', () => dialog?.close());

/* Star count on the GitHub link in the top bar. The last count shows at once, then GitHub is asked
   again on every page load and every return to the tab, at most once a minute (GitHub itself caches
   the count for a minute, and answers 60 requests an hour per IP without a token). Coming back
   after clicking the link always asks, so a new star shows up right away. When GitHub cannot be
   reached the link keeps the last count it had, or none. */
function stars(){
  const a = $('#star'), el = $('#stars'), KEY = 'conf-map:stars';
  if (!a || !el) return;
  const url = `https://api.github.com/repos${new URL(a.href).pathname}`;
  const show = n => { el.hidden = !(n > 0); el.textContent = n > 0 ? n.toLocaleString('en-US') : ''; };
  let asked = 0, clicked = false;  // asked: when GitHub was last asked, by this page or another
  try{
    const c = JSON.parse(localStorage.getItem(KEY) || 'null');
    if (typeof c?.n === 'number'){ show(c.n); asked = c.t || 0; }
  }catch{}
  const refresh = () => {
    if (!clicked && Date.now() - asked < 6e4) return;
    clicked = false;
    asked = Date.now();
    fetch(url, {cache: 'reload'})
      .then(r => r.ok ? r.json() : null)
      .then(j => {
        const n = j?.stargazers_count;
        if (typeof n !== 'number') return;
        show(n);
        try{ localStorage.setItem(KEY, JSON.stringify({n, t: Date.now()})); }catch{}
      })
      .catch(() => {});
  };
  a.addEventListener('click', () => { clicked = true; });
  document.addEventListener('visibilitychange', () => { if (!document.hidden) refresh(); });
  refresh();
}

/* The ribbon under the current discipline; it follows the pointer along the bar. On a narrow screen the
   bar scrolls sideways, and `center` brings the current discipline into view. */
const bar = $('.disc'), ribbon = $('.ribbon');
function mark(a = bar?.querySelector('[aria-current]')){
  if (!ribbon) return;
  const pad = 9;
  ribbon.style.setProperty('--x', `${a ? a.offsetLeft + pad : 0}px`);
  ribbon.style.setProperty('--w', a ? (a.offsetWidth - 2 * pad) / 100 : 0);
}
function center(smooth = false){
  const cur = bar?.querySelector('[aria-current]');
  mark();
  if (cur && bar.scrollWidth > bar.clientWidth) bar.scrollTo({left: cur.offsetLeft - (bar.clientWidth - cur.offsetWidth) / 2, behavior: smooth ? 'smooth' : 'auto'});
}
function nav(){
  if (!bar) return;
  ribbon.style.transition = 'none';
  center();
  requestAnimationFrame(() => requestAnimationFrame(() => { ribbon.style.transition = ''; }));
  if (matchMedia('(hover: hover)').matches){
    bar.addEventListener('pointerover', e => { const a = e.target.closest('a'); if (a) mark(a); });
    bar.addEventListener('pointerleave', () => mark());
  }
  new ResizeObserver(() => center()).observe(bar);
  document.fonts?.ready.then(() => center());
  document.addEventListener('langchange', () => center());
}
search();
stars();
nav();

return {$, esc, safeUrl, zh, pad, DAY, BASE, now0, thisYear, CN, placeName, md, fmtRange, moments, fmtDL, zoneName, countdown, leftClass, page, subscribe, center,
  get slug(){ return slug; }, set slug(v){ slug = v; }};
})();
