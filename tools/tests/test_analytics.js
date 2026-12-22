/* Google Analytics is asked for, never assumed.
 *
 * Before the reader answers, and after "Reject", no script from Google may be
 * requested and no cookie set. "Accept" loads it, on the live host only.
 * Withdrawing deletes the cookies. Checked on the BUILT home page, so the
 * script tag written by build.py is part of the test.
 *
 *   node tools/tests/test_analytics.js
 */
const fs = require('fs');
const path = require('path');
const { JSDOM } = require('jsdom');

const ROOT = path.join(__dirname, '..', '..');
const src = fs.readFileSync(path.join(ROOT, 'site-src/assets/js/analytics.js'), 'utf8');
const html = fs.readFileSync(path.join(ROOT, 'site/index.html'), 'utf8');

const fail = [];
const check = (cond, m) => {
  if (!cond) fail.push(m);
  console.log((cond ? '  ok   ' : '  FAIL ') + m);
};

function boot({ url = 'https://global-nu.org/search.html?q=secret', saved } = {}) {
  const w = new JSDOM(html, { url, runScripts: 'outside-only' }).window;
  const tag = w.document.querySelector('script[data-ga]');
  Object.defineProperty(w.document, 'currentScript', { value: tag });
  const key = 'ga-consent:' + tag.getAttribute('data-ga');
  if (saved) w.localStorage.setItem(key, JSON.stringify(saved));
  w.eval(src);
  return {
    w, key,
    google: () => w.document.querySelectorAll('script[src*="googletagmanager"]').length,
    shown: () => !!w.document.querySelector('.consent:not([hidden])'),
    press: t => [...w.document.querySelectorAll('button')].find(b => b.textContent === t).click(),
  };
}

check(!/<script[^>]+src="https?:/.test(html), 'the built page references no script on another host');

let p = boot();
check(p.shown() && !p.google(), 'first visit: the notice, nothing from Google');
p.press('Reject');
check(!p.shown() && !p.google() && !p.w.document.cookie, 'Reject: nothing loaded, no cookie');

p = boot({ saved: { ok: false, at: Date.now() } });
check(!p.shown() && !p.google(), 'the refusal is remembered');

p = boot();
p.press('Accept');
check(p.google() === 1 && !p.shown(), 'Accept: Google Analytics is loaded');
const cfg = [...p.w.dataLayer].map(a => [...a]).find(a => a[0] === 'config');
check(cfg[2].page_location === 'https://global-nu.org/search.html', 'the query string is not sent');
check(cfg[2].allow_google_signals === false, 'advertising signals are off');

const id = cfg[1];
const c = '_ga_' + id.slice(2);
p.w.document.cookie = '_ga=1; path=/';
p.w.document.cookie = c + '=1; path=/';
p.press('Cookie settings');
check(p.shown(), '"Cookie settings" reopens the notice');
p.press('Reject');
check(!p.w.document.cookie && p.w['ga-disable-' + id] === true, 'withdrawing deletes the cookies and stops');
p.press('Cookie settings');
p.press('Accept');
check(p.google() === 1 && p.w['ga-disable-' + id] === false, 'accepting again resumes, without a second script');

p = boot({ saved: { ok: true, at: Date.now() } });
check(!p.shown() && p.google() === 1, 'the consent is remembered');
p = boot({ saved: { ok: true, at: Date.now() - 181 * 864e5 } });
check(p.shown() && !p.google(), 'after six months the reader is asked again');
p = boot({ url: 'http://localhost:8000/', saved: { ok: true, at: Date.now() } });
check(!p.google(), 'a local preview is never measured');

const about = fs.readFileSync(path.join(ROOT, 'site/about.html'), 'utf8');
check(about.includes('id="privacy"') && about.includes(c), 'about.html#privacy names the cookies');

console.log(fail.length ? `\n${fail.length} failed` : '\nall ok');
process.exit(fail.length ? 1 : 0);
