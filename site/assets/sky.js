/* Conference Map · the map, drawn as a chart of the sky.
 *
 * MapLibre draws the ground: the sea with the stars that stand over it at this moment, the land as a
 * silhouette, and the names of the cities. The canvas over it (#chart) draws what moves: the host
 * cities as stars, the line of a conference from city to city, and the scales along the edges. So a
 * change of the filters never makes the whole map draw itself again, and nothing runs while nothing
 * changes.
 *
 *   const sky = await Sky.open({onHover, onPick, tip, projection});
 *   sky.show(cities)       host cities: {k, lat, lon, name, n, lv, color, soon}
 *   sky.follow(stops)      the line of one conference, oldest first: {lat, lon, name, year, next}; null: none
 *   sky.hover(k), sky.select(k), sky.home(), sky.around(places), sky.project(type), sky.zoom(±1)
 *
 * Every text put into a note comes from `tip` and is escaped there. */
const Sky = (() => {
const C = {sea: '#1b2a66', night: '#0c1433', coast: '#5f79cb', border: '#22306b', grid: '#33468d', milky: '#8fa6ea', ink: '#f4efe2', mute: '#aab6e0', line: '#dfe6ff', gold: '#ffe3a1'};
const FONT = 'Atlas Serif Medium';
const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
const fc = features => ({type: 'FeatureCollection', features});
const point = (o, properties) => ({type: 'Feature', properties, geometry: {type: 'Point', coordinates: [o.lon, o.lat]}});
const wrap = lon => ((lon + 540) % 360 + 360) % 360 - 180;
const ease = t => 1 - (1 - t) ** 3;

/* ---------- the ground ---------- */
/* world.json (scripts/worldmap.py) -> GeoJSON. */
function outlines({arcs, land, coast, borders}){
  const lines = arcs.map(a => {
    const out = []; let x = 0, y = 0;
    for (let i = 0; i < a.length; i += 2) out.push([(x += a[i]) / 100 - 180, (y += a[i + 1]) / 100 - 90]);
    return out;
  });
  const ring = ids => {
    const out = [];
    for (const i of ids){
      const a = i < 0 ? lines[~i].slice().reverse() : lines[i];
      for (let j = out.length ? 1 : 0; j < a.length; j++) out.push(a[j].slice());
    }
    // a ring that crosses 180 degrees goes on beyond it
    let lo = 180, hi = -180, sum = 0;
    for (const p of out){ lo = Math.min(lo, p[0]); hi = Math.max(hi, p[0]); sum += p[0]; }
    if (hi - lo > 180) for (const p of out) if (sum > 0 ? p[0] < 0 : p[0] > 0) p[0] += sum > 0 ? 360 : -360;
    return out;
  };
  /* Lines are split where they jump across 180 degrees, and lose the straight cuts that run along it (Chukotka, Fiji). */
  const open = ids => {
    const out = [];
    for (const i of ids){
      let cur = [];
      lines[i].forEach((p, n, a) => {
        const q = a[n - 1];
        if (q && (Math.abs(p[0] - q[0]) > 180 || Math.abs(p[0]) > 179.9 && Math.abs(q[0]) > 179.9)){ if (cur.length > 1) out.push(cur); cur = []; }
        cur.push(p);
      });
      if (cur.length > 1) out.push(cur);
    }
    return {type: 'MultiLineString', coordinates: out};
  };
  return {
    land: fc(land.map(([id, ...polys]) => ({type: 'Feature', id, properties: {}, geometry: {type: 'MultiPolygon', coordinates: polys.map(p => p.map(ring))}}))),
    coast: open(coast), borders: open(borders),
  };
}
/* sky.json (scripts/sky.mjs) -> GeoJSON. A star is over the place whose longitude is its right ascension
   less the sidereal time in Greenwich, and whose latitude is its declination. */
function heavens({stars, milkyWay}, now){
  const sidereal = (280.46061837 + 360.98564736629 * (now / 864e5 + 2440587.5 - 2451545)) % 360;
  const lon = ra => wrap(ra / 10 - sidereal), dots = [];
  for (let i = 0; i < stars.length; i += 4){
    const [ra, dec, mag, bv] = stars.slice(i, i + 4);
    dots.push(point({lon: lon(ra), lat: dec / 10}, {m: mag / 10, c: bv < 0 ? '#c9d6ff' : bv < 6 ? '#f4f4ff' : bv < 11 ? '#ffeec9' : '#ffd3a1'}));
  }
  return {stars: fc(dots), milky: fc(milkyWay.map(level => ({type: 'Feature', properties: {}, geometry: {type: 'MultiPolygon', coordinates: level.map(rings => {
    const shift = lon(rings[0][0][0]) - rings[0][0][0] / 10;
    return rings.map(r => r.map(([x, y]) => [x / 10 + shift, y / 10]));
  })}})))};
}
function graticule(){
  const lines = [];
  for (let lon = -180; lon <= 180; lon += 15){ const l = []; for (let lat = -84; lat <= 84; lat += 4) l.push([lon, lat]); lines.push(l); }
  for (let lat = -75; lat <= 75; lat += 15){ const l = []; for (let lon = -180; lon <= 180; lon += 4) l.push([lon, lat]); lines.push(l); }
  return {type: 'MultiLineString', coordinates: lines};
}
/* How strong the names of the cities are; the one a note is about is left out, because the note says it. */
const names = v => ['case', ['boolean', ['feature-state', 'told'], false], 0, v];
/* Where a name may stand, best place first: `gap` ems from its star, to the right of it, or with `turned`
   to the left. Only numbers and words survive in the data of the map, so the places are worked out here. */
const beside = () => {
  const at = (gap, turned) => { const p = [['left', [gap, 0]], ['right', [-gap, 0]], ['top', [0, gap]], ['bottom', [0, -gap]]]; if (turned) p.push(p.shift()); return ['literal', p.flat()]; };
  const places = turned => ['interpolate', ['linear'], ['get', 'gap'], 0, at(0, turned), 3, at(3, turned)];
  return ['case', ['==', ['get', 'turned'], 1], places(true), places(false)];
};
/* No `glyphs`: MapLibre then draws the labels with the font of that name in the style sheet. The layer
   `discs` is empty to the eye: it keeps the places of the stars free, so that no name is written over one. */
function style(world, above, projection){
  const geo = data => ({type: 'geojson', data}), at = (...stops) => ['interpolate', ['linear'], ['zoom'], ...stops];
  return {
    version: 8, projection: {type: projection}, sky: {'atmosphere-blend': 0},
    sources: {land: geo(world.land), coast: geo(world.coast), borders: geo(world.borders), grid: geo(graticule()),
      stars: geo(above.stars), milky: {...geo(above.milky), tolerance: .2}, cities: {...geo(fc([])), promoteId: 'k'}},
    layers: [
      {id: 'sea', type: 'background', paint: {'background-color': C.sea}},
      {id: 'milky', type: 'fill', source: 'milky', paint: {'fill-color': C.milky, 'fill-opacity': .085, 'fill-antialias': false}},
      {id: 'grid', type: 'line', source: 'grid', paint: {'line-color': C.grid, 'line-width': .6, 'line-opacity': .8}},
      {id: 'stars', type: 'circle', source: 'stars', paint: {'circle-color': ['get', 'c'], 'circle-opacity': ['interpolate', ['linear'], ['get', 'm'], 0, .95, 3, .75, 5.3, .4],
        'circle-radius': at(0, ['max', .35, ['-', 1.55, ['*', ['get', 'm'], .24]]], 4, ['max', .8, ['-', 3.4, ['*', ['get', 'm'], .5]]])}},
      {id: 'land', type: 'fill', source: 'land', paint: {'fill-color': C.night}},
      {id: 'borders', type: 'line', source: 'borders', paint: {'line-color': C.border, 'line-width': at(1, .5, 6, 1)}},
      {id: 'coast', type: 'line', source: 'coast', paint: {'line-color': C.coast, 'line-width': at(0, .45, 6, 1.2)}},
      {id: 'cities', type: 'symbol', source: 'cities', paint: {'text-color': C.ink, 'text-halo-color': C.night, 'text-halo-width': 1.3, 'text-halo-blur': .6, 'text-opacity': names(1)}, layout: {
        'text-font': [FONT], 'text-variable-anchor-offset': beside(), 'text-justify': 'auto', 'text-padding': 2, 'text-letter-spacing': .01,
        'text-field': ['format', ['get', 'name'], {}, ' ', {}, ['to-string', ['get', 'n']], {'text-color': C.mute}],
        'text-size': at(1, 15.5, 5, 19), 'symbol-sort-key': ['get', 'sort']}},
      {id: 'discs', type: 'symbol', source: 'cities', layout: {'icon-image': 'disc', 'icon-size': ['/', ['get', 'r'], 5], 'icon-allow-overlap': true, 'icon-padding': 0}},
    ],
  };
}

async function open({onHover, onPick, tip: note, projection}){
  const dome = document.querySelector('.dome'), box = document.querySelector('.sky'), holder = document.getElementById('map');
  const canvas = document.getElementById('chart'), g = canvas.getContext('2d');
  const json = url => fetch(url).then(r => r.ok ? r.json() : Promise.reject(new Error(`${url}: HTTP ${r.status}`)));
  const [world, above] = await Promise.all([json(holder.dataset.world), json(holder.dataset.sky)]);
  dome.dataset.proj = projection;
  const map = new maplibregl.Map({container: holder, style: style(outlines(world), heavens(above, Date.now()), projection), center: [11, 14], zoom: 1, minZoom: 0, maxZoom: 8,
    attributionControl: false, renderWorldCopies: false, dragRotate: false, pitchWithRotate: false, touchPitch: false, fadeDuration: still ? 0 : 250,
    locale: {'Map.Title': holder.parentElement.parentElement.getAttribute('aria-label')}});
  map.touchZoomRotate.disableRotation();
  map.on('error', e => console.warn('map:', e.error?.message || e));
  map.on('styleimagemissing', e => { if (e.id === 'disc' && !map.hasImage('disc')) map.addImage('disc', {width: 10, height: 10, data: new Uint8Array(400)}); });
  await new Promise(done => map.once('load', done));

  const globe = () => dome.dataset.proj === 'globe';
  let W = 0, H = 0, ratio = 1, foot = 0;     // foot: how much of the map the desk covers
  const stars = new Map();         // key -> the city, its size and brightness now (r, a) and where they are going (R, A)
  let trail = null, dim = 1;       // {stops, legs, t: how far it is drawn, a: brightness, names: that of the names, on}
  let hot = '', chosen = '', pinned = false, seen = [];   // seen: what is on screen, for the pointer

  /* ---------- stars ---------- */
  /* One picture per colour: a soft light, thin rays for the highest level, the disc. */
  const UNIT = 12, PIC = UNIT * 9, pictures = new Map();
  function picture(color, rays){
    const key = color + rays;
    if (!pictures.has(key)){
      const c = document.createElement('canvas'), x = c.getContext('2d'), m = PIC / 2 * 2;
      c.width = c.height = PIC * 2; x.translate(m, m); x.scale(2, 2);
      const light = x.createRadialGradient(0, 0, UNIT * .6, 0, 0, UNIT * 4.2);
      for (const [at, a] of [[0, '70'], [.25, '2e'], [.6, '0c'], [1, '00']]) light.addColorStop(at, color + a);
      x.fillStyle = light; x.beginPath(); x.arc(0, 0, UNIT * 4.2, 0, 7); x.fill();
      if (rays) for (const [dx, dy] of [[1, 0], [0, 1]]){
        const L = UNIT * 3.7, ray = x.createLinearGradient(-L * dx, -L * dy, L * dx, L * dy);
        ray.addColorStop(0, color + '00'); ray.addColorStop(.5, color + 'dd'); ray.addColorStop(1, color + '00');
        x.strokeStyle = ray; x.lineWidth = 2.6; x.beginPath(); x.moveTo(-L * dx, -L * dy); x.lineTo(L * dx, L * dy); x.stroke();
      }
      x.fillStyle = color; x.beginPath(); x.arc(0, 0, UNIT, 0, 7); x.fill();
      x.fillStyle = '#ffffff88'; x.beginPath(); x.arc(0, 0, UNIT * .55, 0, 7); x.fill();
      pictures.set(key, c);
    }
    return pictures.get(key);
  }
  const hidden = o => globe() && map.transform.isLocationOccluded(new maplibregl.LngLat(o.lon, o.lat));
  const size = o => (1.7 + 1.25 * Math.sqrt(o.n)) * [1, .94, .84, .76, .72][Math.min(o.lv, 4)];

  /* ---------- drawing ---------- */
  /* The outline of the globe on screen, seen from the camera. */
  function limb(){
    const {lat} = map.getCenter(), c = map.project(map.getCenter()), d = map.transform.cameraToCenterDistance;
    const R = 512 * 2 ** map.getZoom() / (2 * Math.PI) / Math.cos(lat * Math.PI / 180);
    return {x: c.x, y: c.y, r: R * d / Math.sqrt((d + R) ** 2 - R * R)};
  }
  function ring(){
    const {x, y, r} = limb();
    g.strokeStyle = '#8399e0'; g.lineWidth = .8;
    for (const R of [r, r + 13]){ g.beginPath(); g.arc(x, y, R, 0, 7); g.stroke(); }
    g.lineWidth = .7; g.beginPath();
    for (let a = 0; a < 360; a += 2){
      const c = Math.cos(a * Math.PI / 180), s = Math.sin(a * Math.PI / 180), l = a % 30 ? a % 10 ? 4 : 8 : 13;
      g.moveTo(x + c * r, y + s * r); g.lineTo(x + c * (r + l), y + s * (r + l));
    }
    g.stroke();
  }
  /* Degrees along the top and the left edge; on the left they make way for the names of cities. */
  let taken = new Set();
  map.on('movestart', () => { taken = new Set(); });
  map.on('idle', () => {
    if (globe() || trail?.on) return;
    const mid = map.getCenter().lng, now = new Set();
    for (let v = -60; v <= 75; v += 15){ const {y} = map.project([mid, v]); if (y > 0 && y < H && map.queryRenderedFeatures([[0, y - 7], [50, y + 7]], {layers: ['cities']}).length) now.add(v); }
    if ([...now].join() !== [...taken].join()){ taken = now; draw(); }
  });
  function scales(){
    const mid = map.getCenter(), px = 512 * 2 ** map.getZoom() / 360, step = [1, 2, 5, 10].find(s => s * px >= 8) || 10, text = [5, 10, 15, 30, 60].find(s => s * px >= 78) || 60;
    const from = map.unproject([0, H / 2]), to = map.unproject([W, 0]), low = map.unproject([0, H]).lat;
    g.strokeStyle = 'rgba(170,182,224,.5)'; g.fillStyle = 'rgba(170,182,224,.85)'; g.lineWidth = .8; g.font = '500 12.5px "Atlas Serif"'; g.textBaseline = 'middle';
    g.beginPath(); g.textAlign = 'center';
    for (let v = Math.ceil(from.lng / step) * step; v <= to.lng; v += step){
      const {x} = map.project([v, mid.lat]), big = v % text === 0;
      g.moveTo(x, 0); g.lineTo(x, big ? 9 : v % (step * 5) === 0 ? 6 : 3.5);
      if (big && x > 44 && x < W - 24) g.fillText(v ? `${Math.abs(v)}°${v < 0 ? 'W' : 'E'}` : '0°', x, 18);
    }
    g.textAlign = 'left';
    for (let v = Math.ceil(low / step) * step; v <= to.lat; v += step){
      const {y} = map.project([mid.lng, v]), big = v % text === 0;
      if (y > H - foot) continue;
      g.moveTo(0, y); g.lineTo(big ? 9 : v % (step * 5) === 0 ? 6 : 3.5, y);
      if (big && y > 34 && y < H - foot - 10 && !taken.has(v)) g.fillText(v ? `${Math.abs(v)}°${v < 0 ? 'S' : 'N'}` : '0°', 14, y);
    }
    g.stroke();
  }
  /* From one city to the next: straight on the flat map (over the edge when that is the shorter way), along the globe on the globe. */
  function leg(a, b){
    if (!globe()){
      const turn = b.lon - a.lon > 180 ? -360 : b.lon - a.lon < -180 ? 360 : 0, at = (o, t) => { const p = map.project([o.lon + t, o.lat]); return [p.x, p.y]; };
      return turn ? [[at(a, 0), at(b, turn)], [at(a, -turn), at(b, 0)]] : [[at(a, 0), at(b, 0)]];
    }
    const v = o => { const l = o.lon * Math.PI / 180, f = o.lat * Math.PI / 180; return [Math.cos(f) * Math.cos(l), Math.cos(f) * Math.sin(l), Math.sin(f)]; };
    const p = v(a), q = v(b), w = Math.acos(Math.max(-1, Math.min(1, p[0] * q[0] + p[1] * q[1] + p[2] * q[2]))), out = [[]];
    for (let i = 0, n = Math.max(2, Math.ceil(w * 24)); i <= n; i++){
      const t = i / n, s = w ? Math.sin((1 - t) * w) / Math.sin(w) : 1 - t, u = w ? Math.sin(t * w) / Math.sin(w) : t, [x, y, z] = p.map((c, k) => c * s + q[k] * u);
      const o = {lon: Math.atan2(y, x) * 180 / Math.PI, lat: Math.asin(Math.max(-1, Math.min(1, z))) * 180 / Math.PI};
      if (hidden(o)) out.push([]); else { const m = map.project([o.lon, o.lat]); out.at(-1).push([m.x, m.y]); }
    }
    return out.filter(l => l.length > 1);
  }
  function drawTrail(){
    const {stops, legs, a} = trail, t = trail.t * legs.length;
    g.strokeStyle = C.line; g.lineWidth = 1; g.globalAlpha = .62 * a;
    legs.slice(0, Math.ceil(t)).forEach(([p, q], i) => {
      const part = Math.min(1, t - i), lines = leg(p, q), length = l => l.reduce((n, c, k) => k ? n + Math.hypot(c[0] - l[k - 1][0], c[1] - l[k - 1][1]) : 0, 0);
      let left = part * lines.reduce((n, l) => n + length(l), 0);
      g.beginPath();
      for (const l of lines) l.forEach(([x, y], k) => {
        if (!k) return g.moveTo(x, y);
        const [u, w] = l[k - 1], d = Math.hypot(x - u, y - w), s = Math.min(1, left / (d || 1));
        if (left > 0) g.lineTo(u + (x - u) * s, w + (y - w) * s);
        left -= d;
      });
      g.stroke();
    });
    g.textAlign = 'left'; g.textBaseline = 'middle'; g.lineJoin = 'round';
    for (const o of stops){
      if (o.t > trail.t + .001 || hidden(o)) continue;
      const p = map.project([o.lon, o.lat]), r = o.next ? 5 : 3;
      g.globalAlpha = a;
      stamp(o.next ? C.gold : C.line, o.next, p.x, p.y, r);
      if (o.next){ g.globalAlpha = .75 * a; g.strokeStyle = C.gold; g.lineWidth = 1; g.beginPath(); g.arc(p.x, p.y, 11, 0, 7); g.stroke(); }
      seen.push({o, x: p.x, y: p.y, r: r + 3});
    }
    for (const o of stops){
      if (!o.at || !trail.names || o.t > trail.t + .001 || hidden(o)) continue;
      const p = map.project([o.lon, o.lat]), x = p.x + o.at[0], y = p.y + o.at[1];
      g.globalAlpha = a * trail.names; g.font = o.font;
      g.strokeStyle = 'rgba(12,20,51,.85)'; g.lineWidth = 4;
      g.strokeText(o.years, x, y); g.strokeText(o.name, x + o.gap, y);
      g.fillStyle = C.ink; g.fillText(o.years, x, y);
      g.fillStyle = o.next ? C.ink : C.mute; g.fillText(o.name, x + o.gap, y);
    }
    g.globalAlpha = 1;
  }
  /* The name of each stop goes beside its star, where it is clear of the lines, the other names, the
     stars and the edge: the best of eight places. The coming edition chooses first, then the latest. */
  function arrange(){
    if (!trail?.lettered) return;
    const at = trail.stops.filter(o => { o.at = null; return !hidden(o); }).map(o => ({o, ...map.project([o.lon, o.lat])}));
    const lines = trail.legs.flatMap(([a, b]) => leg(a, b)).flatMap(l => l.slice(1).map((q, i) => [l[i], q])), boxes = [];
    const meet = (a, b) => a[0] < b[2] && b[0] < a[2] && a[1] < b[3] && b[1] < a[3];
    const cross = ([[x1, y1], [x2, y2]], [l, t, r, b]) => {   // does the segment touch the box?
      let u = 0, v = 1;
      for (const [d, m, M] of [[x2 - x1, l - x1, r - x1], [y2 - y1, t - y1, b - y1]]){
        if (!d){ if (m > 0 || M < 0) return false; continue; }
        const [p, q] = d > 0 ? [m / d, M / d] : [M / d, m / d];
        u = Math.max(u, p); v = Math.min(v, q);
      }
      return u <= v;
    };
    for (const {o, x, y} of at.sort((a, b) => b.o.next - a.o.next || b.o.latest - a.o.latest)){
      const h = o.next ? 24 : 19, r = o.next ? 17 : 9, d = r * .72;
      let best = null, least = Infinity;
      [[r, 0], [-r - o.wide, 0], [-o.wide / 2, r + h / 2 - 3], [-o.wide / 2, -r - h / 2 + 3], [d, -d - h / 2 + 4], [d, d + h / 2 - 4], [-d - o.wide, -d - h / 2 + 4], [-d - o.wide, d + h / 2 - 4]].forEach(([dx, dy], i) => {
        const box = [x + dx - 2, y + dy - h / 2 + 2, x + dx + o.wide + 2, y + dy + h / 2 - 2];
        const out = Math.max(0, 5 - box[0]) + Math.max(0, box[2] - W + 5) + Math.max(0, (globe() ? 4 : 28) - box[1]) + Math.max(0, box[3] - H + foot);
        const cost = i + out * 40 + boxes.filter(b => meet(b, box)).length * 500 + at.filter(s => s.o !== o && meet([s.x - 5, s.y - 5, s.x + 5, s.y + 5], box)).length * 120 + lines.filter(l => cross(l, box)).length * 25;
        if (cost < least){ least = cost; best = {at: [dx, dy], box}; }
      });
      if (least < 500 || o.next){ o.at = best.at; boxes.push(best.box); }   // no room: the years are in the table
    }
    wake();
  }
  function stamp(color, rays, x, y, r){ const s = r / UNIT * PIC; g.drawImage(picture(color, rays), x - s / 2, y - s / 2, s, s); }
  function draw(){
    g.setTransform(ratio, 0, 0, ratio, 0, 0);
    g.clearRect(0, 0, W, H);
    if (globe()) ring(); else scales();
    seen = [];
    for (const o of [...stars.values()].sort((a, b) => (a.k === chosen) - (b.k === chosen) || b.lv - a.lv || a.n - b.n)){
      const p = map.project([o.lon, o.lat]), gone = hidden(o) || p.x < -40 || p.y < -40 || p.x > W + 40 || p.y > H + 40;
      if (o.near){ o.near.style.transform = `translate(${p.x.toFixed(1)}px,${p.y.toFixed(1)}px)`; o.near.style.opacity = gone || trail?.on ? 0 : 1; }
      if (gone || o.a < .01) continue;
      const r = o.r * (o.k === hot || o.k === chosen ? 1.25 : 1);
      g.globalAlpha = o.a * dim;
      stamp(o.color, o.lv === 0, p.x, p.y, r);
      if (o.k === chosen){ g.strokeStyle = C.ink; g.lineWidth = 1; g.beginPath(); g.arc(p.x, p.y, r + 7, 0, 7); g.stroke(); }
      if (!trail?.on && o.A) seen.push({o, x: p.x, y: p.y, r});
    }
    g.globalAlpha = 1;
    if (trail) drawTrail();
    placeTip();
  }
  /* One step of whatever is changing; false when all of it has arrived. */
  let raf = 0, last = 0;
  function tick(now){
    const dt = Math.min(50, now - last), f = still ? 1 : 1 - Math.exp(-dt / 95);
    last = now; raf = 0;
    let busy = false;
    for (const [k, o] of stars){
      if (o.wait > 0){ o.wait -= dt; busy = true; continue; }
      o.a += (o.A - o.a) * f; o.r += (o.R - o.r) * f;
      if (Math.abs(o.A - o.a) > .01 || Math.abs(o.R - o.r) > .02) busy = true; else { o.a = o.A; o.r = o.R; if (!o.A){ o.near?.remove(); stars.delete(k); } }
    }
    const to = trail?.on ? trail.alone ? 0 : .22 : 1;
    dim += (to - dim) * f; if (Math.abs(to - dim) > .01) busy = true; else dim = to;
    if (trail){
      if (trail.on){
        trail.clock = Math.min(1, trail.clock + (still ? 1 : dt / trail.time)); trail.t = ease(trail.clock);
        if (trail.stops.some(o => o.at) && trail.names < 1) trail.names = Math.min(1, trail.names + (still ? 1 : dt / 260));
        if (trail.clock < 1 || trail.names < 1 && trail.stops.some(o => o.at)) busy = true;
      }
      else { trail.a -= still ? 1 : dt / 200; if (trail.a <= 0) trail = null; else busy = true; }
    }
    draw();
    if (busy) raf = requestAnimationFrame(tick);
  }
  const wake = () => { if (!raf){ last = performance.now(); raf = requestAnimationFrame(tick); } };

  /* ---------- the note beside a star ---------- */
  const tip = document.createElement('div');
  tip.className = 'tip';
  box.append(tip);
  let about = null;         // what the note is about: a city or a stop
  function tell(o, pin = false){
    if (o === about && pin === pinned && o) return;
    if (about?.k !== o?.k) for (const [x, told] of [[about, false], [o, true]]) if (x?.k) map.setFeatureState({source: 'cities', id: x.k}, {told});
    about = o; pinned = pin;
    tip.classList.toggle('on', !!o);
    tip.classList.toggle('pinned', pin);
    if (o){ tip.innerHTML = note(o, pin); tip.w = tip.offsetWidth; tip.h = tip.offsetHeight; }
  }
  function placeTip(){
    if (!about) return;
    const p = map.project([about.lon, about.lat]), r = (about.k ? 8 : 11) + (about.R || 3) * .4, reach = 20;
    if (hidden(about)) return tip.classList.remove('on');
    tip.classList.add('on');
    const left = p.x + r + reach + tip.w + 8 > W && p.x - r - reach - tip.w > 4;
    const x = left ? p.x - r - reach - tip.w : Math.min(p.x + r + reach, W - tip.w - 6), y = Math.max(6, Math.min(p.y - 22, H - foot - tip.h - 8));
    tip.classList.toggle('left', left);
    tip.style.transform = `translate(${x.toFixed(1)}px,${y.toFixed(1)}px)`;
    tip.style.setProperty('--at', `${(p.y - y).toFixed(1)}px`);
  }

  /* ---------- pointer ---------- */
  const nearest = (p, reach) => {
    let best = null, d = Infinity;
    for (const s of seen){ const e = Math.hypot(s.x - p.x, s.y - p.y) - s.r; if (e < reach && e < d){ d = e; best = s.o; } }
    return best;
  };
  const surface = map.getCanvas();
  map.on('mousemove', e => {
    const o = nearest(e.point, 7);
    surface.style.cursor = o ? 'pointer' : '';
    if ((o?.k || '') !== hot){ hot = o?.k || ''; onHover(hot); wake(); }
    if (!pinned || o && o !== about) tell(o); else if (!o && chosen) tell(stars.get(chosen), true);
  });
  map.on('mouseout', () => { if (hot){ hot = ''; onHover(''); wake(); } tell(chosen ? stars.get(chosen) : null, !!chosen); });
  map.on('click', e => { const o = nearest(e.point, e.originalEvent.pointerType === 'touch' ? 20 : 8); if (o?.k || !trail?.on) onPick(o?.k || ''); else tell(o); });
  tip.addEventListener('click', e => { if (e.target.closest('.x')) onPick(''); });

  /* ---------- the view ---------- */
  let atHome = true, subject = null, fullest = [15, 26];   // subject: the places last brought into view; fullest: the middle of the host cities, for the globe
  map.on('movestart', e => { if (e.originalEvent) atHome = false; });
  map.on('moveend', () => { arrange(); letter(); });
  const move = (camera, animate) => animate && !still ? map.easeTo({...camera, duration: 900, easing: ease}) : map.jumpTo(camera);
  /* Flat: the world from edge to edge, with less of the Arctic and more of the southern sky. Globe: all of it, with room for its ring. */
  function home(animate = true, center){
    atHome = !center;
    if (!center) subject = null;
    if (!globe()){
      const zoom = Math.max(Math.log2(W / 512), Math.log2(H / 512) + .02), world = 512 * 2 ** zoom, top = .152 + H / 2 / world;
      const lat = (2 * Math.atan(Math.exp((.5 - Math.min(top, .97)) * 2 * Math.PI)) - Math.PI / 2) * 180 / Math.PI;
      return move({center: [11, lat], zoom}, animate);
    }
    const low = foot * .62, target = Math.min(W, H - low) / 2 - 24, d = map.transform.cameraToCenterDistance;
    // R d / sqrt((d + R)² − R²) = target, solved for R
    const R = (target * target + target * Math.sqrt(target * target + d * d)) / d;
    const at = center || fullest;
    move({center: at, zoom: Math.log2(R * 2 * Math.PI * Math.cos(at[1] * Math.PI / 180) / 512), padding: {bottom: low, top: 0, left: 0, right: 0}}, animate);
  }
  /* Bring these places into view: all of them when they are on one side of the world, else the first. */
  function around(places, animate = true, closest = 4.2){
    if (!places.length) return home(animate);
    subject = places;
    if (globe()) return home(animate, [places[0].lon, Math.max(-50, Math.min(58, places[0].lat))]);
    const lons = places.map(p => p.lon), lats = places.map(p => p.lat), span = Math.max(...lons) - Math.min(...lons);
    if (span > 190){ home(animate); subject = places; return; }
    atHome = false;
    const cam = map.cameraForBounds([[Math.min(...lons), Math.min(...lats)], [Math.max(...lons), Math.max(...lats)]],
      {padding: {top: 80, bottom: 50 + foot, left: Math.min(130, W * .16), right: Math.min(170, W * .2)}, maxZoom: closest});
    if (cam) move({center: cam.center, zoom: Math.max(cam.zoom, Math.log2(W / 512))}, animate);
  }
  function measure(){
    const desk = document.querySelector('.desk');
    W = box.clientWidth; H = box.clientHeight; ratio = Math.min(devicePixelRatio || 1, 2.5);
    foot = getComputedStyle(desk).position === 'absolute' ? desk.offsetHeight - 40 : 0;
    canvas.width = Math.round(W * ratio); canvas.height = Math.round(H * ratio);
  }
  map.on('resize', () => { measure(); if (atHome) home(false); arrange(); letter(); draw(); });
  map.on('render', draw);

  /* ---------- what the page asks for ---------- */
  let known = '', first = true, asked = 0;   // asked: how often show() has been called
  /* The labels are drawn once per letter, so the font has to be there before the first one. */
  async function letters(text){
    const fresh = [...new Set(text)].filter(c => !known.includes(c)).join('');
    if (!fresh) return;
    known += fresh;
    await Promise.race([document.fonts.load(`500 48px "${FONT}"`, fresh), new Promise(r => setTimeout(r, 4000))]).catch(() => {});
  }
  /* The name of a city goes to the right of its star, or where there is room; to the left of it first
     where the map ends before the name does. */
  let shown = [], turned = '';
  function letter(fresh = false){
    const em = 15.5 + 3.5 * Math.max(0, Math.min(1, (map.getZoom() - 1) / 4)), gap = o => .5 + size(o) * 1.6 / 14;
    g.font = `500 ${em}px "${FONT}"`;
    const left = new Set(shown.filter(o => { const {x} = map.project([o.lon, o.lat]); return x < W && x + gap(o) * em + g.measureText(`${o.name} ${o.n}`).width + 8 > W; }).map(o => o.k));
    if (!fresh && turned === [...left].join()) return;
    turned = [...left].join();
    map.getSource('cities').setData(fc(shown.map(o => point(o, {k: o.k, name: o.name, n: o.n, r: size(o) * 1.6, sort: o.lv * 3 - o.n, gap: gap(o), turned: +left.has(o.k)}))));
  }
  const sky = {
    async show(list){
      const now = new Set(list.map(o => o.k));
      list.forEach((c, i) => {
        const o = stars.get(c.k) || {a: 0, r: 0, wait: still ? 0 : first ? 250 + Math.random() * 900 : Math.random() * 120};
        Object.assign(o, c, {A: 1, R: size(c)});
        if (c.soon && !o.near){ o.near = document.createElement('i'); o.near.className = 'near'; o.near.style.setProperty('--r', o.R.toFixed(1)); box.insertBefore(o.near, tip); }
        else if (!c.soon && o.near){ o.near.remove(); o.near = null; }
        stars.set(c.k, o);
      });
      first = false;
      if (list.length){
        const [x, y, z] = list.reduce((v, o) => { const l = o.lon * Math.PI / 180, f = o.lat * Math.PI / 180, w = Math.sqrt(o.n); return [v[0] + w * Math.cos(f) * Math.cos(l), v[1] + w * Math.cos(f) * Math.sin(l), v[2] + w * Math.sin(f)]; }, [0, 0, 0]);
        fullest = [Math.atan2(y, x) * 180 / Math.PI, Math.max(12, Math.min(38, Math.atan2(z, Math.hypot(x, y)) * 180 / Math.PI))];
      }
      for (const [k, o] of stars) if (!now.has(k)) o.A = o.R = 0;
      if (chosen && !now.has(chosen)) sky.select('');
      if (about?.k && !now.has(about.k)) tell(null);
      wake();
      const mine = ++asked;
      await letters(list.map(o => o.name).join('') + '0123456789');
      if (mine !== asked) return;   // the filters have changed since
      shown = list;
      letter(true);
    },
    /* `alone`: nothing else stays on the map, and the view is about to move (see around()). */
    async follow(stops, alone = false){
      if (!stops?.length){
        if (trail?.on){ trail.on = false; about?.k || tell(null); map.setPaintProperty('cities', 'text-opacity', names(1)); wake(); }
        return;
      }
      const at = new Map(), years = new Map();
      for (const s of stops){
        const k = `${s.lat},${s.lon}`;
        if (!at.has(k)) at.set(k, {lat: s.lat, lon: s.lon, name: s.name, next: false, when: []});
        const o = at.get(k);
        o.when.push(s.year); o.next ||= !!s.next;
        if (!years.has(s.year)) years.set(s.year, o);
      }
      const way = [...years.keys()].sort((a, b) => a - b).map(y => years.get(y)), legs = [], places = [...at.values()];
      way.forEach((o, i) => { if (i && way[i - 1] !== o) legs.push([way[i - 1], o]); });
      for (const o of places){
        const i = legs.findIndex(l => l[1] === o), when = [...new Set(o.when)].sort((a, b) => b - a);
        o.t = i < 0 || legs[0][0] === o ? 0 : (i + 1) / legs.length;                        // when the line gets there
        o.latest = when[0]; o.years = when.slice(0, 3).join(', ') + (when.length > 3 ? '…' : '');
      }
      const mine = trail = {stops: places, legs, t: 0, clock: 0, a: 1, names: 0, on: true, alone, time: 260 + 130 * Math.min(8, legs.length)};
      tell(null);
      map.setPaintProperty('cities', 'text-opacity', 0);
      wake();
      await letters(places.map(o => o.name).join('') + '0123456789, …');
      if (trail !== mine) return;
      for (const o of places){
        o.font = `500 ${o.next ? 20 : 15.5}px "${FONT}"`; g.font = o.font;
        o.gap = g.measureText(o.years + ' ').width; o.wide = o.gap + g.measureText(o.name).width;
      }
      mine.lettered = true;
      if (!map.isMoving()) arrange();
    },
    hover(k){ if (k !== hot){ hot = k; wake(); } },
    select(k){
      chosen = k;
      tell(k ? stars.get(k) : null, !!k);
      wake();
    },
    retell(){ if (about){ const o = about, p = pinned; about = null; tell(o, p); draw(); } },   // after a change of language
    home, around,
    zoom: by => { atHome = false; map.easeTo({zoom: map.getZoom() + by, duration: still ? 0 : 320, easing: ease}); },
    project(type){
      if (type === dome.dataset.proj) return;
      const turn = () => { dome.dataset.proj = type; map.setProjection({type}); map.setPadding({top: 0, bottom: 0, left: 0, right: 0}); subject ? around(subject, false) : home(false); draw(); };
      if (still) return turn();
      dome.classList.add('dip');       // the lights go down for the change
      setTimeout(() => { turn(); arrange(); requestAnimationFrame(() => requestAnimationFrame(() => dome.classList.remove('dip'))); }, 240);
    },
    label: text => surface.setAttribute('aria-label', text),
  };
  measure();
  home(false);
  return sky;
}
return {open};
})();
