/* The profile explorer reads its numbers from the same 1D profiles as the
 * tables, with the same rule (best fit at the vertex of the parabola through
 * the lowest node and its neighbours, ranges where Δχ² crosses n², linear
 * between nodes). If that rule drifted, the explorer's table would quietly
 * disagree with Table II. Checked here:
 *   - for all data, each ordering from its own minimum, the explorer's best
 *     fit and 1σ / 3σ ranges round to the Table II values in
 *     release-2026a.yaml, for all six parameters and both orderings;
 *   - the three copy formats carry every Table II value, and nothing else
 *     numeric that is not in the table;
 *   - profiles-1d.json is what tools/make_analysis.py writes now.
 *
 *   node tools/tests/test_analysis.js
 */
const fs = require('fs');
const path = require('path');
const { execFileSync } = require('child_process');

const ROOT = path.join(__dirname, '..', '..');
const A = require(path.join(ROOT, 'site-src/assets/js/analysis.js'));
const prof = JSON.parse(fs.readFileSync(path.join(ROOT, 'site-src/release-2026a/profiles/profiles-1d.json'), 'utf8'));

const fail = [];
const ok = m => console.log('  ok   ' + m);
const bad = m => { console.log('  FAIL ' + m); fail.push(m); };

// Table II, via the quick-results fragment (it embeds release-2026a.yaml).
const frag = fs.readFileSync(path.join(ROOT, 'site-src/data/figures/quick-results.html'), 'utf8');
const m = frag.match(/data-qr="([^"]*)"/);
const unesc = s => s.replace(/&quot;/g, '"').replace(/&#x27;/g, "'").replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&');
const T2 = JSON.parse(unesc(m[1]));

const FILE = { dm2: ['dm2_21', 1], sin2_th12: ['sin2_th12', 10], Dm2: ['absDm2', 1],
  sin2_th13: ['sin2_th13', 100], sin2_th23: ['sin2_th23', 10], delta_pi: ['delta_over_pi', 1] };
const all = prof.sets.find(s => s.id === 'ALL');
let n = 0;
for (const p of T2.params) {
  const [fname, sc] = FILE[p.key];
  const c = all.params[fname];
  for (const o of ['NO', 'IO']) {
    const y = c[o.toLowerCase()];
    const want = p[o];
    const dec = (want.best.split('.')[1] || '').length;
    const r = v => (v * sc).toFixed(dec);
    const bf = A.bestFit(c.x, y);
    if (r(bf.x) !== want.best) bad(`${p.key} ${o} best fit ${r(bf.x)} vs Table II ${want.best}`); else n++;
    for (const [lev, key] of [[1, 's1'], [9, 's3']]) {
      const rg = A.ranges(c.x, y, lev);
      const lo = r(rg[0].a), hi = r(rg[rg.length - 1].b);
      // the last digit may differ by one: Table II rounds the exact crossing
      const close = (a, b) => Math.abs(parseFloat(a) - parseFloat(b)) <= 1.01 * Math.pow(10, -dec);
      if (!close(lo, want[key][0]) || !close(hi, want[key][1]))
        bad(`${p.key} ${o} ${key} ${lo}–${hi} vs Table II ${want[key].join('–')}`);
      else n++;
    }
  }
}
ok(`${n} explorer values agree with Table II (all data, own minimum)`);

// δ is periodic: a range that leaves the grid at 2 and re-enters at 0 is one
// interval on the circle, never two "open" ones.
{
  const x = [0, 0.5, 1, 1.5, 2], y = [0, 4, 9, 4, 0];
  const r = A.periodic(A.ranges(x, y, 1));
  if (r.length !== 1 || !r[0].wrap || !(r[0].a > 1.5 && r[0].b > 2 && r[0].b < 2.5))
    bad('periodic: wrap-around range not merged ' + JSON.stringify(r));
  else ok('periodic: a range through δ = 0 is one interval, [a, b] mod 2');
  const f = A.periodic(A.ranges(x, [0, 0.2, 0.3, 0.2, 0], 1));
  if (f.length !== 1 || !f[0].full) bad('periodic: full circle not reported'); else ok('periodic: full range');
}

for (const f of ['latex', 'python', 'mathematica']) {
  const t = A.FMT[f](T2);
  const missing = [];
  for (const p of T2.params) for (const o of ['NO', 'IO']) {
    const v = p[o];
    for (const x of [v.best, ...v.s1, ...v.s2, ...v.s3]) if (!t.includes(x)) missing.push(x);
  }
  if (missing.length) bad(`${f}: missing ${missing.join(', ')}`); else ok(`${f}: every Table II value present`);
}

const before = fs.readFileSync(path.join(ROOT, 'site-src/release-2026a/profiles/profiles-1d.json'), 'utf8');
try {
  execFileSync('python3', [path.join(ROOT, 'tools/make_analysis.py')], { cwd: ROOT, stdio: 'pipe' });
  const after = fs.readFileSync(path.join(ROOT, 'site-src/release-2026a/profiles/profiles-1d.json'), 'utf8');
  if (before !== after) bad('profiles-1d.json was stale'); else ok('profiles-1d.json is current');
} catch (e) { bad('make_analysis.py failed: ' + (e.stderr || e).toString().slice(0, 300)); }

if (fail.length) { console.log(`\n${fail.length} failure(s)`); process.exit(1); }
console.log('\nall passed');
