/* Downloads are counted, one GoatCounter event per file, named after it.
 *
 * Checked on the BUILT pages, because that is where the links are: every link
 * to one of our files must report its own name; ordinary links must report
 * nothing; and a missing or broken counter must not stop a download.
 *
 *   node tools/tests/test_downloads.js
 */
const fs = require('fs');
const path = require('path');
const { JSDOM } = require('jsdom');

const ROOT = path.join(__dirname, '..', '..');
const js = fs.readFileSync(path.join(ROOT, 'site-src/assets/js/site.js'), 'utf8');

const fail = [];
const check = (cond, m) => {
  if (!cond) fail.push(m);
  console.log((cond ? '  ok   ' : '  FAIL ') + m);
};

function boot(html, url) {
  const dom = new JSDOM(html, { url, runScripts: 'outside-only', pretendToBeVisual: true });
  const w = dom.window;
  w.matchMedia = () => ({ matches: false });
  w.hits = [];
  w.goatcounter = { count: v => w.hits.push(v) };
  w.eval(js);
  // jsdom cannot navigate; this runs after the counting listener.
  w.document.addEventListener('click', e => e.preventDefault());
  return w;
}
function click(w, a, type = 'click', button = 0) {
  w.hits.length = 0;
  a.dispatchEvent(new w.MouseEvent(type, { bubbles: true, cancelable: true, button }));
  return w.hits.map(h => h.path);
}

for (const page of ['data.html', 'results.html', 'conferences.html']) {
  const w = boot(fs.readFileSync(path.join(ROOT, 'site', page), 'utf8'), 'https://global-nu.org/' + page);
  let files = 0;
  const wrong = [];
  for (const a of w.document.querySelectorAll('a[href]')) {
    const href = a.getAttribute('href').split(/[?#]/)[0];
    const ours = !/^[a-z]+:/i.test(href) || href.includes('/global-nu/releases/download/');
    const isFile = ours && /\.(gz|xz|zip|csv|json|txt|md|pdf|ipynb|ics)$/.test(href);
    const want = isFile ? href.split('/').pop() : '';
    if (isFile) files++;
    const got = click(w, a).join();
    if (got !== want) wrong.push(`${href}: "${got}"`);
  }
  check(files > 0 && !wrong.length, `${page}: ${files} file links counted by name, no other link counted ${wrong.slice(0, 3)}`);
}

const w = boot('<a id="f" href="x/a.csv"><b>file</b></a><a id="b" href="blob:https://global-nu.org/1" download="fig.svg">b</a>' +
  '<a id="o" href="https://example.org/paper.pdf">o</a>', 'https://global-nu.org/');
const $ = id => w.document.getElementById(id);
check(click(w, $('f').firstChild).join() === 'a.csv', 'a click on an element inside the link counts');
check(click(w, $('f'), 'auxclick', 1).join() === 'a.csv', 'a middle click counts');
check(!click(w, $('f'), 'auxclick', 2).length, 'a right click does not');
check(click(w, $('b')).join() === 'fig.svg', 'a file built in the browser counts under its name');
check(!click(w, $('o')).length, "somebody else's PDF does not count");
click(w, $('f'));
check(w.hits[0].event === true, 'it is sent as an event, not as a pageview');
let threw = 0;
w.addEventListener('error', () => threw++);
w.goatcounter.count = () => { throw new Error('blocked'); };
click(w, $('f'));
delete w.goatcounter;
click(w, $('f'));
check(!threw, 'a broken or missing counter does not disturb the click');

if (fail.length) { console.log(`\n${fail.length} failed`); process.exit(1); }
console.log('\nall passed');
