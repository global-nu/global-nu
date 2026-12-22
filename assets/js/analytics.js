/* Google Analytics 4, only for readers who agree to it.
 *
 * Until a reader presses "Accept", nothing on this page contacts Google and no
 * cookie is set: this file only shows the notice. The choice is kept in the
 * browser (localStorage) for six months, then asked again, and the "Cookie
 * settings" button in the footer reopens the notice at any time. Withdrawing
 * consent stops the measurement and deletes the cookies.
 *
 * The script tag carries the settings, written by build.py from site.yaml:
 *   data-ga     the measurement ID (G-...)
 *   data-path   the path the cookies are limited to
 *   data-host   the only host that is measured (not localhost, not previews)
 *   data-about  the page that explains all this
 */
(function () {
  "use strict";
  var me = document.currentScript;
  if (!me) return;
  var ID = me.getAttribute("data-ga");
  var PATH = me.getAttribute("data-path") || "/";
  var HOST = me.getAttribute("data-host");
  var ABOUT = me.getAttribute("data-about");
  var KEY = "ga-consent:" + ID;
  var MONTHS_6 = 180 * 24 * 3600;           /* seconds */
  var loaded = false;
  var box = null;

  function read() {
    try {
      var c = JSON.parse(localStorage.getItem(KEY));
      if (c && Date.now() - c.at < MONTHS_6 * 1000) return c.ok === true;
    } catch (e) { /* unreadable: ask again */ }
    return null;
  }

  function save(ok) {
    try { localStorage.setItem(KEY, JSON.stringify({ ok: ok, at: Date.now() })); }
    catch (e) { /* private mode: the choice holds for this page only */ }
  }

  function start() {
    if (location.hostname !== HOST) return;
    window["ga-disable-" + ID] = false;
    if (loaded) return;
    loaded = true;
    window.dataLayer = window.dataLayer || [];
    window.gtag = function () { window.dataLayer.push(arguments); };
    window.gtag("consent", "default", {
      analytics_storage: "granted", ad_storage: "denied",
      ad_user_data: "denied", ad_personalization: "denied"
    });
    window.gtag("js", new Date());
    window.gtag("config", ID, {
      cookie_domain: "none",                /* this host, no sibling hosts */
      cookie_path: PATH,
      cookie_expires: MONTHS_6,
      allow_google_signals: false,
      allow_ad_personalization_signals: false,
      page_location: location.origin + location.pathname   /* no query, no # */
    });
    var s = document.createElement("script");
    s.async = true;
    s.src = "https://www.googletagmanager.com/gtag/js?id=" + encodeURIComponent(ID);
    document.head.appendChild(s);
  }

  function stop() {
    window["ga-disable-" + ID] = true;
    ["_ga", "_ga_" + ID.replace(/^G-/, "")].forEach(function (n) {
      document.cookie = n + "=; Max-Age=0; path=" + PATH;
    });
  }

  function choose(ok) {
    save(ok);
    if (ok) start(); else stop();
    box.hidden = true;
  }

  function button(label, cls, onClick) {
    var b = document.createElement("button");
    b.type = "button";
    b.className = cls;
    b.textContent = label;
    b.addEventListener("click", onClick);
    return b;
  }

  function ask(focus) {
    if (!box) {
      box = document.createElement("div");
      box.className = "consent";
      box.setAttribute("role", "region");
      box.setAttribute("aria-label", "Cookie notice");
      box.tabIndex = -1;
      var p = document.createElement("p");
      p.textContent = "May we use Google Analytics cookies to see how this site is used? " +
        "Nothing is sent to Google unless you accept. ";
      var a = document.createElement("a");
      a.href = ABOUT;
      a.textContent = "Details";
      p.appendChild(a);
      var row = document.createElement("div");
      row.className = "consent__row";
      /* The two answers look the same on purpose. */
      row.appendChild(button("Reject", "btn btn--ghost btn--sm", function () { choose(false); }));
      row.appendChild(button("Accept", "btn btn--ghost btn--sm", function () { choose(true); }));
      box.appendChild(p);
      box.appendChild(row);
      document.body.appendChild(box);
    }
    box.hidden = false;
    if (focus) box.focus();
  }

  var foot = document.querySelector(".site-footer__base");
  if (foot) {
    foot.appendChild(document.createTextNode(" "));
    foot.appendChild(button("Cookie settings", "consent-open", function () { ask(true); }));
  }

  var choice = read();
  if (choice === null) ask(false);
  else if (choice) start();
})();
