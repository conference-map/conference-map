// The pictures that show the site itself: those of the READMEs, framed like the maps of an atlas, and the
// link preview (og:image). Needs Node 22+ (built-in WebSocket) and Google Chrome; no npm packages.
//
//   python3 -m http.server -d site 8766 &
//   node scripts/plates.mjs zh & node scripts/plates.mjs en
//
// writes docs/map.<lang>.jpg, conference.<lang>.jpg, search.<lang>.jpg, calendar.<lang>.jpg, page.<lang>.jpg,
// and with zh also site/assets/og.jpg. More arguments are the names of the only pictures to make; the last
// one may be the address of the site (http://localhost:8766 when left out).
//
// The star count is hidden, because in a picture it would go out of date. Everything is drawn at once
// (reduced motion). The times are in Beijing time in the Chinese pictures, in New York time in the English ones.
import {spawn} from 'node:child_process';
import {mkdtempSync, rmSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {dirname, join} from 'node:path';
import {fileURLToPath} from 'node:url';

const [lang, ...rest] = process.argv.slice(2);
if (lang !== 'zh' && lang !== 'en') { console.error('usage: node scripts/plates.mjs zh|en [names of pictures] [address of the site]'); process.exit(2); }
const BASE = rest.at(-1)?.startsWith('http') ? rest.pop().replace(/\/$/, '') : 'http://localhost:8766';
const ROOT = dirname(dirname(fileURLToPath(import.meta.url))), t = (zh, en) => lang === 'zh' ? zh : en;
const click = text => `[...document.querySelectorAll('button')].find(b => b.textContent.trim() === ${JSON.stringify(text)}).click()`;

const DESK = {w: 1024, h: t(640, 668), scale: 1.65}, PHONE = {w: 390, h: t(672, 652), scale: 2, phone: true};
const PLATES = {
  map: {...DESK, page: 'cs/', caption: t('计算机学科，未来 12 个月的 CCF-A 会议', 'Computer science: the CCF-A conferences of the next 12 months')},
  conference: {...DESK, page: 'life/?at=hgm-2027', caption: t('人类基因组大会，2014 年到 2027 年', 'The Human Genome Meeting, 2014 to 2027')},
  search: {...PHONE, page: 'cs/', type: t('日本', 'Japan'), caption: t('搜索', 'Search')},
  calendar: {...PHONE, page: 'physics/', run: click(t('订阅日历', 'Subscribe')), caption: t('订阅日历', 'Calendars')},
  page: {...PHONE, page: 'engineering/iac/', caption: t('会议页', 'A conference')},
  ...(lang === 'zh' && {og: {w: 1520, h: 798, scale: 2, page: 'cs/', file: 'site/assets/og.jpg'}}),
};

/* The border of a map: two lines with light and dark lengths between them, in the style of the site. */
function frame({w, h, caption}, png){
  const M = 20, W = w + 2 * M, H = h + 2 * M, line = (a, z, d) => { const n = 2 * Math.round((z - a) / 76) + 1, s = (z - a) / n; return Array.from({length: n}, (_, i) => i % 2 ? '' : d(a + i * s, s)).join(''); };
  const dark = line(14, W - 14, (x, s) => `M${x} 7h${s}v7h${-s}zM${x} ${H - 14}h${s}v7h${-s}z`) + line(14, H - 14, (y, s) => `M7 ${y}h7v${s}h-7zM${W - 14} ${y}h7v${s}h-7z`);
  return {W, H: H + 34, html: `<link rel="stylesheet" href="${BASE}/assets/fonts.css"><style>
    body{margin:0;background:#0c1433;color:#f4efe2;overflow:hidden}
    img{position:absolute;left:${M}px;top:${M}px;width:${w}px;height:${h}px}
    svg{position:absolute;left:0;top:0}
    p{position:absolute;left:${M}px;right:${M}px;top:${H - 3}px;margin:0;font:500 ${w > 600 ? 18 : 20}px/1.3 "Atlas Serif","Atlas Song",serif;text-align:${w > 600 ? 'left' : 'center'}}
    </style><img src="data:image/png;base64,${png}"><svg width="${W}" height="${H}"><path fill="#c3cdf2" fill-opacity=".4" d="${dark}"/>
    <g fill="none" stroke="#c3cdf2" stroke-opacity=".55"><path d="M6.5 6.5h${W - 13}v${H - 13}h${13 - W}zM14.5 14.5h${W - 29}v${H - 29}h${29 - W}z"/></g>
    <path fill="#c3cdf2" d="M5 5h10v10H5zM${W - 15} 5h10v10h-10zM5 ${H - 15}h10v10H5zM${W - 15} ${H - 15}h10v10h-10z"/></svg><p>${caption}</p>`};
}

const CHROME = process.env.CHROME || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const port = 9300 + process.pid % 600, profile = mkdtempSync(join(tmpdir(), 'conf-map-plates-'));
const chrome = spawn(CHROME, ['--headless=new', `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`, '--hide-scrollbars',
  '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--no-first-run', 'about:blank'], {stdio: 'ignore'});
const sleep = ms => new Promise(r => setTimeout(r, ms));
try {
  let page;
  for (let i = 0; i < 150 && !page; i++) {  // Chrome can take over 10 s to start
    await sleep(200);
    try { page = (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find(t => t.type === 'page'); } catch {}
  }
  const ws = new WebSocket(page.webSocketDebuggerUrl);
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
  let id = 0; const waiting = new Map();
  ws.onmessage = e => { const m = JSON.parse(e.data); waiting.get(m.id)?.(m); waiting.delete(m.id); };
  const send = (method, params = {}) => new Promise(res => { waiting.set(++id, m => { if (m.error) throw new Error(`${method}: ${m.error.message}`); res(m.result); }); ws.send(JSON.stringify({id, method, params})); });
  const evaluate = async expression => {
    const {result, exceptionDetails: e} = await send('Runtime.evaluate', {expression, returnByValue: true, awaitPromise: true});
    if (e) throw new Error(e.exception?.description || e.text);
    return result.value;
  };
  const size = (width, height, deviceScaleFactor, mobile = false) => send('Emulation.setDeviceMetricsOverride', {width, height, deviceScaleFactor, mobile});
  await send('Emulation.setTimezoneOverride', {timezoneId: t('Asia/Shanghai', 'America/New_York')});
  await send('Emulation.setEmulatedMedia', {features: [{name: 'prefers-reduced-motion', value: 'reduce'}]});
  for (const [name, p] of Object.entries(PLATES)) {
    if (rest.length && !rest.includes(name)) continue;
    await size(p.w, p.h, p.scale, !!p.phone);
    await send('Emulation.setTouchEmulationEnabled', {enabled: !!p.phone});
    await send('Page.navigate', {url: `${BASE}/${p.page}${p.page.includes('?') ? '&' : '?'}lang=${lang}`});
    let ready = false;
    for (let i = 0; i < 120 && !ready; i++) { await sleep(250); ready = await evaluate("location.href !== 'about:blank' && document.readyState === 'complete' && !document.getElementById('loading')"); }
    if (!ready) throw new Error(`${name}: the page did not load within 30 s`);
    await evaluate("document.getElementById('stars')?.setAttribute('hidden', '')");
    await sleep(2000);  // fonts and labels
    if (p.run) await evaluate(p.run);
    if (p.type) { await evaluate("document.getElementById('q').focus()"); await sleep(200); await send('Input.insertText', {text: p.type}); await sleep(900); }
    await evaluate(`document.querySelectorAll('.subs input').forEach(i => { i.value = i.value.replace(${JSON.stringify(BASE)}, 'https://confmap.xiangzi34.com'); })`);
    await sleep(500);
    const file = p.file || `docs/${name}.${lang}.jpg`;
    const {data} = await send('Page.captureScreenshot', {format: 'png'});
    // the link preview has the size that sites ask for; the others get their frame
    const {W, H, html} = p.file ? {W: 1200, H: 630, html: `<style>body{margin:0;overflow:hidden}img{display:block;width:1200px}</style><img src="data:image/png;base64,${data}">`} : frame(p, data);
    await size(W, H, p.file ? 1 : p.scale);
    await evaluate(`document.documentElement.className = ''; document.head.innerHTML = ''; document.body.className = ''; document.body.innerHTML = ${JSON.stringify(html)}; document.fonts.load('500 18px "Atlas Song"', ${JSON.stringify(p.caption || '')}).then(() => document.fonts.ready).then(() => 0)`);
    await sleep(500);
    const shot = await send('Page.captureScreenshot', {format: 'jpeg', quality: p.file ? 84 : 86});
    writeFileSync(join(ROOT, file), Buffer.from(shot.data, 'base64'));
    console.log(`${file}: ${Math.round(shot.data.length * .75 / 1024)} KB`);
  }
  ws.close();
} finally {
  const gone = new Promise(r => chrome.once('exit', r));
  chrome.kill();
  await gone;
  rmSync(profile, {recursive: true, force: true, maxRetries: 10, retryDelay: 200});  // its helpers may still be writing
}
