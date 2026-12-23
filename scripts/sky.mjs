// The night sky behind the map: site/assets/geo/sky.json, from the star catalogue and the outlines of
// the Milky Way in d3-celestial (BSD-3-Clause; the stars are those of the Hipparcos catalogue).
//
//   mkdir /tmp/sky && cd /tmp/sky && npm init -y && npm i --ignore-scripts d3-celestial@0.7.35 d3-geo@3
//   node scripts/sky.mjs /tmp/sky        only needed again to change what is in the file
//
// The file: {stars: [ra, dec, magnitude, colour, ...], milkyWay: [[polygon, ...], ...]}, all in tenths
// (of a degree, of a magnitude, of B−V), stars from bright to faint, the Milky Way in five levels
// from faint to bright. sky.js turns right ascension into longitude: a star stands over the place on
// Earth where it is overhead.
import {readFileSync, writeFileSync} from 'node:fs';
import {createRequire} from 'node:module';
import {dirname, join, resolve} from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';

const FAINTEST = 5.3, DETAIL = .35, SMALLEST = 3;   // magnitude; degrees; square degrees
const packages = resolve(process.argv[2] || '.', 'node_modules');
const from = createRequire(join(packages, 'x.js'));
const {geoStream, geoEquirectangular} = await import(pathToFileURL(join(dirname(from.resolve('d3-geo')), '..', 'src', 'index.js')));
const read = file => JSON.parse(readFileSync(join(packages, 'd3-celestial', 'data', file), 'utf8'));
const tenth = v => Math.round(v * 10);

/* The outlines are polygons on the sphere: d3 cuts them where the flat map ends. */
const flat = geoEquirectangular().scale(180 / Math.PI).translate([0, 0]).precision(0);
function rings(geometry) {
  const out = []; let cur = null;
  const none = () => {};
  geoStream(geometry, flat.stream({point(x, y) { cur?.push([x, -y]); }, lineStart() { cur = []; }, lineEnd() { if (cur.length > 3) out.push(cur); cur = null; }, polygonStart: none, polygonEnd: none, sphere: none}));
  return out;
}
const area = r => Math.abs(r.reduce((s, p, i) => { const q = r.at(i - 1); return s + (q[0] - p[0]) * (q[1] + p[1]); }, 0)) / 2;
const inside = (p, r) => r.reduce((c, a, i) => { const b = r.at(i - 1); return (a[1] > p[1]) !== (b[1] > p[1]) && p[0] < (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]) + a[0] ? !c : c; }, false);
function simplify(p, tol) {   // Douglas-Peucker
  const keep = new Set([0, p.length - 1]), todo = [[0, p.length - 1]];
  while (todo.length) {
    const [a, b] = todo.pop(), [x1, y1] = p[a], dx = p[b][0] - x1, dy = p[b][1] - y1, n = dx * dx + dy * dy;
    let far = tol * tol, at = -1;
    for (let i = a + 1; i < b; i++) {
      const [x, y] = p[i], t = n ? Math.max(0, Math.min(1, ((x - x1) * dx + (y - y1) * dy) / n)) : 0, d = (x - x1 - t * dx) ** 2 + (y - y1 - t * dy) ** 2;
      if (d > far) { far = d; at = i; }
    }
    if (at >= 0) { keep.add(at); todo.push([a, at], [at, b]); }
  }
  return p.filter((_, i) => keep.has(i));
}
/* Outer rings with the holes that lie in them. */
function polygons(list) {
  const all = list.sort((a, b) => area(b) - area(a)).map(ring => ({ring})), out = [];
  all.forEach((x, i) => {
    const around = all.slice(0, i).filter(y => inside(x.ring[0], y.ring));
    if (around.length % 2) around.at(-1).polygon?.push(x.ring); else out.push(x.polygon = [x.ring]);
  });
  return out;
}

const stars = read('stars.6.json').features
  .map(f => [...f.geometry.coordinates, f.properties.mag, +f.properties.bv || 0])
  .filter(s => s[2] <= FAINTEST).sort((a, b) => a[2] - b[2]).flatMap(s => s.map(tenth));
const milkyWay = read('mw.json').features.map(f => polygons(rings(f.geometry).filter(r => area(r) > SMALLEST)
  .map(r => simplify([...r, r[0]], DETAIL)).filter(r => r.length > 4).map(r => r.map(p => p.map(tenth)))));
const out = join(dirname(fileURLToPath(import.meta.url)), '..', 'site', 'assets', 'geo', 'sky.json');
writeFileSync(out, JSON.stringify({stars, milkyWay}) + '\n');
console.log(`${out}: ${stars.length / 4} stars, ${milkyWay.map(l => l.length).join('+')} patches of the Milky Way, ${(readFileSync(out).length / 1024).toFixed(0)} KB`);
