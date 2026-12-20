/* Release page layout (variant A): tab sets, collapsible rows, rail highlight,
   and hash links that reach inside closed rows or tabs. Everything is also
   reachable without this script (panels stack, rows are plain <details>). */
(function () {
  var reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* ---- tab sets: a tablist followed by panels (aria-controls) ---- */
  function select(tabs, i, focus) {
    tabs.forEach(function (t, j) {
      var on = i === j, p = document.getElementById(t.getAttribute("aria-controls"));
      t.setAttribute("aria-selected", on ? "true" : "false");
      t.tabIndex = on ? 0 : -1;
      if (p) p.hidden = !on;
    });
    if (focus) tabs[i].focus();
  }
  document.querySelectorAll(".rp-tabs").forEach(function (list) {
    var tabs = [].slice.call(list.querySelectorAll('[role="tab"]'));
    var host = document.getElementById(tabs[0].getAttribute("aria-controls")).parentNode;
    host.classList.add("rp-tabbed");
    list.hidden = false;
    select(tabs, parseInt(list.dataset.default || "0", 10), false);
    tabs.forEach(function (t, i) {
      t.addEventListener("click", function () { select(tabs, i, false); });
      t.addEventListener("keydown", function (e) {
        var n = tabs.length, k = e.key, j = -1;
        if (k === "ArrowRight" || k === "ArrowDown") j = (i + 1) % n;
        else if (k === "ArrowLeft" || k === "ArrowUp") j = (i + n - 1) % n;
        else if (k === "Home") j = 0;
        else if (k === "End") j = n - 1;
        if (j < 0) return;
        e.preventDefault(); select(tabs, j, true);
      });
    });
  });

  /* ---- hash targets inside a closed row or a hidden tab ---- */
  function reveal(el) {
    if (!el) return;
    var p = el.closest("[data-rp-panel][hidden]");
    if (p) {
      var t = document.querySelector('[role="tab"][aria-controls="' + p.id + '"]');
      if (t) t.click();
    }
    for (var d = el.closest("details"); d; d = d.parentElement && d.parentElement.closest("details"))
      d.open = true;
    if (el.matches("section")) {
      var own = el.querySelector(".rp-d");
      if (own) own.open = true;
    }
  }
  function target(hash) {
    if (!hash || hash.length < 2) return null;
    try { return document.getElementById(decodeURIComponent(hash.slice(1))); } catch (e) { return null; }
  }
  /* capture phase: the row is open before the browser scrolls to the anchor */
  document.addEventListener("click", function (e) {
    var a = e.target.closest && e.target.closest('a[href^="#"]');
    if (a) reveal(target(a.getAttribute("href")));
  }, true);
  function go() {
    var el = target(location.hash);
    if (!el) return;
    reveal(el);
    requestAnimationFrame(function () { el.scrollIntoView({ block: "start" }); });
  }
  window.addEventListener("hashchange", go);
  if (location.hash) {
    go();
    window.addEventListener("load", function () { setTimeout(go, 150); });
  }

  /* ---- rail: built from the sections present (the public build drops some),
     with the section being read highlighted ---- */
  var MAP = [
    [/six parameters, all data/i, "The six parameters", 0], [/key numbers/i, "Key numbers", 0],
    [/where the preference/i, "Mass ordering: where from", 1], [/four paths/i, "Four paths", 1],
    [/compare the data sets: the/i, "Compare the profiles", 1],
    [/allowed regions/i, "Compare the 2D regions", 1],
    [/five data sets/i, "Data sets", 1], [/what each data set/i, "What each data set measures", 1],
    [/best fits/i, "Best fits, every data set", 1],
    [/synopsis/i, "Synopsis figures", 1], [/two-dimensional/i, "2D planes", 1],
    [/figures from the paper/i, "Figures from the paper", 1],
    [/6d/i, "6D explorer", 2], [/get the data|data files/i, "Get the data", 2],
    [/how to read/i, "How to read the tables", 2], [/notation/i, "Notation and conversions", 2],
    [/run it/i, "Run in the browser", 2], [/quick start/i, "Quick start", 2],
    [/what.s new/i, "What\u2019s new and how to cite", 2]];
  var GROUPS = ["Quick results", "Physics and interpretation", "Data and tools"];
  var rail = document.querySelector(".rp-rail");
  if (!rail) return;
  var entries = [];
  document.querySelectorAll(".rp-main > section").forEach(function (sec) {
    var h = sec.querySelector("h2"), t = h && h.textContent.trim();
    if (!t || !sec.id) return;
    for (var i = 0; i < MAP.length; i++)
      if (MAP[i][0].test(t)) { entries.push({ sec: sec, lab: MAP[i][1], g: MAP[i][2] }); return; }
  });
  if (!entries.length) return;
  var html = '<p class="rp-rail-t">On this page</p>';
  GROUPS.forEach(function (name, g) {
    var li = entries.filter(function (e) { return e.g === g; });
    if (!li.length) return;
    html += '<p class="rp-rail-g">' + name + "</p><ul>" + li.map(function (e) {
      return '<li><a href="#' + e.sec.id + '">' + e.lab + "</a></li>";
    }).join("") + "</ul>";
  });
  rail.innerHTML = html;
  rail.parentNode.classList.add("rp-railed");
  var links = [].slice.call(rail.querySelectorAll("a"));
  var secs = links.map(function (a) { return document.getElementById(a.getAttribute("href").slice(1)); });
  var ticking = false;
  function mark() {
    ticking = false;
    var y = window.scrollY + 140, cur = -1;
    secs.forEach(function (s, i) { if (s.getBoundingClientRect().top + window.scrollY <= y) cur = i; });
    links.forEach(function (a, i) {
      a.classList.toggle("on", i === cur);
      if (i === cur) a.setAttribute("aria-current", "location"); else a.removeAttribute("aria-current");
    });
  }
  window.addEventListener("scroll", function () {
    if (!ticking) { ticking = true; requestAnimationFrame(mark); }
  }, { passive: true });
  window.addEventListener("resize", mark);
  mark();
})();
