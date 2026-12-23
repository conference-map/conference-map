/* Conference Map · interface language (zh / en).
 *
 * Loaded in <head>, so the language is settled before the body is painted.
 * Each page calls I18N.apply() right after its markup; the other scripts read I18N.t()
 * and redraw when the "langchange" event fires.
 *
 *   data-t="key"        text from the table below; data-t-arg="a|b" gives its arguments
 *   data-t-ph="key"     placeholder from the table
 *   data-t-aria="key"   aria-label from the table
 *   data-t-title="key"  title (tooltip) from the table
 *   data-zh / data-en   page-specific text written by scripts/build_pages.py
 *
 * Language: ?lang=zh|en, else the visitor's last choice, else the browser. */
(() => {
const STORE = 'conf-map:lang';
const REPO = 'https://github.com/conference-map/conference-map';
const REPORT = `${REPO}/issues/new/choose`;  // the forms in .github/ISSUE_TEMPLATE/
const CRITERIA = {zh: `${REPO}/blob/main/CONTRIBUTING.md#收录标准`, en: `${REPO}/blob/main/CONTRIBUTING.en.md#what-is-listed`};
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const s = (n, one, many) => n === 1 ? one : many;

const S = {
  zh: {
    'lang': 'EN', 'lang.aria': 'EN: Switch to English', 'star': 'Star', 'star.title': '在 GitHub 上给本项目点 Star',
    'nav': '学科', 'search': '搜索会议、城市或国家', 'filters': '筛选',
    'f.when': '时间', 'f.sys': '分级', 'f.rank': '等级', 'f.tier': '级别', 'f.sub': '领域', 'f.cont': '地区', 'f.more': n => `全部 ${n} 个领域`,
    'when.next12': '未来 12 个月', 'when.year': y => `${y}年`, 'when.all': '全部', 'open': '仍可投稿', 'all': '全部',
    'map': '会议举办城市地图', 'proj': '投影', 'proj.flat': '平面', 'proj.globe': '球面', 'zoom.in': '放大', 'zoom.out': '缩小',
    'panel': '会议列表', 'by.month': '按月份筛选', 'more': n => `还有 ${n} 场`,
    'sort': '排序', 'sort.ddl': '按截稿', 'sort.event': '按会期', 'popup.close': '关闭', 'tbd': '待定',
    'loading': '正在加载…', 'loading.data': kb => `正在加载会议数据… ${kb} KB`, 'loading.map': kb => `正在加载地图… ${kb} KB`,
    'failed': m => `加载失败：${m}`, 'nomaplib': '地图库',
    'cont.AS': '亚洲', 'cont.EU': '欧洲', 'cont.NA': '北美洲', 'cont.SA': '南美洲', 'cont.OC': '大洋洲', 'cont.AF': '非洲', 'cont.XX': '线上或待定',
    'kind.abstract': '摘要', 'kind.paper': '全文', 'kind.rebuttal': 'Rebuttal', 'kind.decision': '录用通知', 'round': n => ` 第 ${n} 轮`,
    'due': d => `${d} 天后截止`,
    'cd.d': d => `${d}<small>天</small>`, 'cd.hm': (h, m) => `${h}<small>时</small>${m}<small>分</small>`, 'cd.m': m => `${m}<small>分</small>`,
    'cd.over': '已截稿', 'cd.last': '最后一天',
    'st.ended': '已结束', 'st.live': '进行中', 'st.closed': '已截稿', 'st.tba': '暂无截稿信息', 'st.tba.line': '暂无截稿信息',
    'site': '官网', 'online': '线上', 'venue.tba': '地点待定', 'dates.tba': '日期待定', 'hybrid': '可线上参会',
    'place': (city, country) => `${city}，${country}`,
    'official': (raw, tz) => `官方截止时间：${raw} ${tz}`.trim(),
    'official.unstated': raw => `官方截止时间：${raw}，没写时区`, 'official.submitter': raw => `官方截止时间：${raw}（投稿人当地时间）`,
    'zone.shown': z => `截稿时间均为${z}（你所在的时区）`, 'zone.unstated': '官网没写截稿时区', 'zone.submitter': '按投稿人当地时间截稿',
    'summary': (n, c, o) => `<b>${n}</b> 场会议 · <b>${c}</b> 座城市 · <b>${o}</b> 场仍可投稿`,
    'sep': n => `已截稿或暂无截稿信息 · ${n} 场，按会期排列`,
    'empty': '没有符合条件的会议',
    'chip.q': q => `搜索：${q}`, 'chip.city': c => `城市：${c}`, 'clear': l => `清除筛选：${l}`,
    'range': (sy, m1, d1, ey, m2, d2) => {  // sy: start year to show, ey: end year when it differs
      const p = sy ? `${sy}年` : '';
      if (ey) return `${p}${m1}月${d1}日–${ey}年${m2}月${d2}日`;
      if (m1 === m2) return d1 === d2 ? `${p}${m1}月${d1}日` : `${p}${m1}月${d1}–${d2}日`;
      return `${p}${m1}月${d1}日–${m2}月${d2}日`;
    },
    'md': (m, d) => `${m}/${d}`,
    'dl': (y, m, d, hm) => `${y ? `${y}年${m}月${d}日` : `${m}/${d}`} ${hm}`.trim(),
    'month': m => `${m}月`, 'ym': (y, m) => `${y}年${m}月`, 'ym.n': (y, m, n) => `${y}年${m}月：${n} 场`,
    'search.more': n => `还有 ${n} 个，请多输入几个字`, 'search.none': '没有找到会议',
    'cal': '订阅日历', 'cal.title': t => `订阅日历：${t}`, 'cal.google': 'Google 日历', 'cal.apple': '苹果日历', 'cal.outlook': 'Outlook',
    'cal.url': '其他日历用这个网址', 'cal.copy': '复制', 'cal.copied': '已复制', 'cal.note': '包含截稿时间和会期，日期有变动时日历会自动更新。',
    'conf.by': '主办', 'conf.next': '即将举行', 'conf.none': '还没有下一届的信息。', 'conf.past': '往届', 'conf.map': '历届举办城市',
    'conf.year': '年份', 'conf.place': '地点', 'conf.dates': '会期', 'conf.ddl': '截稿', 'conf.cancelled': '取消', 'conf.over': n => `已截稿的 ${n} 个`,
    'sep.list': '、', 'conf.source': '来源', 'conf.where': '会期和地点的来源', 'conf.checked': d => `${d} 核对过官网`, 'conf.times': (n, a, b) => `${a}至${b}，共 ${n} 次`,
    'conf.show': '在地图上看', 'conf.edit': '修改这份数据', 'conf.report': '报错或补充', 'conf.data': '数据文件',
    'conf.cs': '数据来自 ccf-deadlines，每日同步。有错误请到那边反馈，更新后这里会自动同步。',
    'conf.curated': '信息整理自会议官网，投稿前请以官网为准。', 'conf.before': '往年的截稿日期照官网显示，没有换算时区。',
    'list.title': '全部会议', 'list.intro': (n, d) => `${d} 个学科，${n} 个会议系列。`,
    'gone.title': '没有这个页面', 'gone.text': '网址可能写错了，或者会议改了名。可以在上面搜索，或者看全部会议。',
    'foot.cs': '会议数据来自 <a href="https://github.com/ccfddl/ccf-deadlines">ccf-deadlines</a>，每日同步。',
    'foot.curated': `收录各领域的主要会议（<a href="${CRITERIA.zh}">收录标准</a>），信息整理自会议官网。官网没写时区的截稿时间，日期与官网一致，倒计时按全球最早的时区（UTC+14）计算。`,
    'foot.common': '城市坐标来自 <a href="https://www.geonames.org/">GeoNames</a>（CC BY 4.0）。投稿前请以会议官网为准。',
    'foot.gen': (d, all) => `数据更新于 ${d} · <a href="${all}">全部会议</a> · <a href="${REPO}">GitHub</a> · <a href="${REPORT}">报错或补充</a>`,
  },
  en: {
    'lang': '中文', 'lang.aria': '中文：切换到中文', 'star': 'Star', 'star.title': 'Star this project on GitHub',
    'nav': 'Disciplines', 'search': 'Search conferences, cities, countries', 'filters': 'Filters',
    'f.when': 'Time', 'f.sys': 'Ranking', 'f.rank': 'Rank', 'f.tier': 'Tier', 'f.sub': 'Field', 'f.cont': 'Region', 'f.more': n => `All ${n} fields`,
    'when.next12': 'Next 12 months', 'when.year': y => `${y}`, 'when.all': 'All', 'open': 'Open only', 'all': 'All',
    'map': 'Map of host cities', 'proj': 'Projection', 'proj.flat': 'Flat', 'proj.globe': 'Globe', 'zoom.in': 'Zoom in', 'zoom.out': 'Zoom out',
    'panel': 'Conference list', 'by.month': 'Filter by month', 'more': n => `${n} more`,
    'sort': 'Sort by', 'sort.ddl': 'By deadline', 'sort.event': 'By date', 'popup.close': 'Close', 'tbd': 'TBA',
    'loading': 'Loading…', 'loading.data': kb => `Loading conferences… ${kb} KB`, 'loading.map': kb => `Loading map… ${kb} KB`,
    'failed': m => `Failed to load: ${m}`, 'nomaplib': 'map library',
    'cont.AS': 'Asia', 'cont.EU': 'Europe', 'cont.NA': 'North America', 'cont.SA': 'South America', 'cont.OC': 'Oceania', 'cont.AF': 'Africa', 'cont.XX': 'Online or TBA',
    'kind.abstract': 'Abstract', 'kind.paper': 'Paper', 'kind.rebuttal': 'Rebuttal', 'kind.decision': 'Notification', 'round': n => ` R${n}`,
    'due': d => `in ${d} ${s(d, 'day', 'days')}`,
    'cd.d': d => `${d}<small>d</small>`, 'cd.hm': (h, m) => `${h}<small>h</small> ${m}<small>m</small>`, 'cd.m': m => `${m}<small>m</small>`,
    'cd.over': 'Closed', 'cd.last': 'Last day',
    'st.ended': 'Ended', 'st.live': 'Ongoing', 'st.closed': 'Closed', 'st.tba': 'No deadline listed yet', 'st.tba.line': 'No deadline listed yet',
    'site': 'Website', 'online': 'Online', 'venue.tba': 'Venue TBA', 'dates.tba': 'Dates TBA', 'hybrid': 'Hybrid',
    'place': (city, country) => `${city}, ${country}`,
    'official': (raw, tz) => `Official deadline: ${raw} ${tz}`.trim(),
    'official.unstated': raw => `Official deadline: ${raw}, no time zone given`, 'official.submitter': raw => `Official deadline: ${raw}, submitter's local time`,
    'zone.shown': z => `Deadlines are in ${z} (your time zone)`, 'zone.unstated': 'Organiser gives no time zone for the deadline', 'zone.submitter': "Closes in each submitter's local time",
    'summary': (n, c, o) => `<b>${n}</b> ${s(n, 'conference', 'conferences')} · <b>${c}</b> ${s(c, 'city', 'cities')} · <b>${o}</b> open`,
    'sep': n => `Closed or no deadline listed · ${n}, by conference date`,
    'empty': 'No conferences match these filters',
    'chip.q': q => `Search: ${q}`, 'chip.city': c => `City: ${c}`, 'clear': l => `Clear filter: ${l}`,
    'range': (sy, m1, d1, ey, m2, d2) => {
      const a = `${MON[m1 - 1]} ${d1}`;
      if (ey) return `${a}, ${sy} – ${MON[m2 - 1]} ${d2}, ${ey}`;
      const r = m1 === m2 ? (d1 === d2 ? a : `${a}–${d2}`) : `${a} – ${MON[m2 - 1]} ${d2}`;
      return sy ? `${r}, ${sy}` : r;
    },
    'md': (m, d) => `<small>${MON[m - 1]}</small> ${d}`,
    'dl': (y, m, d, hm) => `${MON[m - 1]} ${d}${y && ', ' + y}${hm && ', ' + hm}`,
    'month': m => MON[m - 1], 'ym': (y, m) => `${MON[m - 1]} ${y}`, 'ym.n': (y, m, n) => `${MON[m - 1]} ${y}: ${n} ${s(n, 'conference', 'conferences')}`,
    'search.more': n => `${n} more; type a few more letters`, 'search.none': 'No conference found',
    'cal': 'Subscribe', 'cal.title': t => `Calendar: ${t}`, 'cal.google': 'Google Calendar', 'cal.apple': 'Apple Calendar', 'cal.outlook': 'Outlook',
    'cal.url': 'Address for other calendars', 'cal.copy': 'Copy', 'cal.copied': 'Copied', 'cal.note': 'Deadlines and conference dates. The calendar updates itself when a date changes.',
    'conf.by': 'Organised by', 'conf.next': 'Upcoming', 'conf.none': 'No information on the next edition yet.', 'conf.past': 'Past editions', 'conf.map': 'Host cities',
    'conf.year': 'Year', 'conf.place': 'Place', 'conf.dates': 'Dates', 'conf.ddl': 'Deadlines', 'conf.cancelled': 'Cancelled', 'conf.over': n => `${n} closed`,
    'sep.list': '; ', 'conf.source': 'Source', 'conf.where': 'Source for dates and place', 'conf.checked': d => `Checked against the official site on ${d}`, 'conf.times': (n, a, b) => `${n} between ${a} and ${b}`,
    'conf.show': 'Show on the map', 'conf.edit': 'Edit this data', 'conf.report': 'Report or suggest', 'conf.data': 'Data file',
    'conf.cs': 'Data from ccf-deadlines, synced daily. Please report mistakes there; this site picks up their changes automatically.',
    'conf.curated': 'Compiled from the official websites. Check the official site before submitting.', 'conf.before': 'Deadlines of past editions are shown as published, without converting the time zone.',
    'list.title': 'All conferences', 'list.intro': (n, d) => `${n} conference series in ${d} disciplines.`,
    'gone.title': 'Page not found', 'gone.text': 'The address may be mistyped, or the conference has a new name. Try the search box above, or see all conferences.',
    'foot.cs': 'Conference data from <a href="https://github.com/ccfddl/ccf-deadlines">ccf-deadlines</a>, synced daily.',
    'foot.curated': `The main conferences of each field (<a href="${CRITERIA.en}">what is listed</a>), compiled from their official websites. Where the organiser gives no time zone, the deadline keeps its published date and is counted in the first time zone on Earth to reach it (UTC+14).`,
    'foot.common': 'City coordinates from <a href="https://www.geonames.org/">GeoNames</a> (CC BY 4.0). Check the official site before submitting.',
    'foot.gen': (d, all) => `Updated ${d} · <a href="${all}">All conferences</a> · <a href="${REPO}">GitHub</a> · <a href="${REPORT}">Report or suggest</a>`,
  },
};

const ok = l => l === 'zh' || l === 'en';
function initial(){
  const q = new URLSearchParams(location.search).get('lang');
  if (ok(q)) return q;
  try { const v = localStorage.getItem(STORE); if (ok(v)) return v; } catch {}
  const pref = (navigator.languages && navigator.languages[0]) || navigator.language || 'zh';
  return /^zh\b/i.test(pref) ? 'zh' : 'en';
}
let lang = initial();

function t(key, ...args){
  const v = S[lang][key] ?? S.zh[key];
  if (v === undefined) return key;
  return typeof v === 'function' ? v(...args) : v;
}
/* A data label: a plain string, or {zh, en}. */
const L = x => x && typeof x === 'object' ? (x[lang] ?? x.zh ?? x.en ?? '') : (x ?? '');

/* A language given in the address (?lang=en) travels along to the other pages of the site. */
function link(href){
  const u = new URL(href, location.href);
  if (new URLSearchParams(location.search).has('lang')) u.searchParams.set('lang', lang); else u.searchParams.delete('lang');
  return u.pathname + u.search + u.hash;
}
/* `root`: the whole page, or a part that has been put into it later. */
function apply(root = document){
  document.documentElement.lang = lang === 'zh' ? 'zh-CN' : 'en';
  root.querySelectorAll('[data-t]').forEach(el => { el.textContent = t(el.dataset.t, ...(el.dataset.tArg?.split('|') || [])); });
  root.querySelectorAll('[data-t-ph]').forEach(el => { el.placeholder = t(el.dataset.tPh); });
  root.querySelectorAll('[data-t-aria]').forEach(el => { el.setAttribute('aria-label', t(el.dataset.tAria)); });
  root.querySelectorAll('[data-t-title]').forEach(el => { el.title = t(el.dataset.tTitle); });
  root.querySelectorAll('[data-zh]').forEach(el => { el.textContent = el.dataset[lang] ?? el.dataset.zh; });
  const b = document.getElementById('lang');
  if (b) b.lang = lang === 'zh' ? 'en' : 'zh-CN';  // the button names the other language
  root.querySelectorAll('a.brand, nav.disc a, a[data-in]').forEach(a => { a.setAttribute('href', link(a.getAttribute('href'))); });
}
function set(next){
  if (!ok(next) || next === lang) return;
  lang = next;
  let stored = true;
  try { localStorage.setItem(STORE, lang); } catch { stored = false; }
  const u = new URL(location.href);
  if (u.searchParams.has('lang') || !stored){ u.searchParams.set('lang', lang); history.replaceState(history.state, '', u); }
  apply();
  document.dispatchEvent(new CustomEvent('langchange', {detail: lang}));
}
document.addEventListener('click', e => { if (e.target.closest('#lang')) set(lang === 'zh' ? 'en' : 'zh'); });
document.documentElement.lang = lang === 'zh' ? 'zh-CN' : 'en';

window.I18N = {get lang(){ return lang; }, t, L, apply, set, link};
})();
