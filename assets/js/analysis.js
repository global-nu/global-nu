/* Release 2026.a, analysis views of the results page:
     - "Copy this table as" LaTeX / Python / Mathematica (quick results);
     - the profile explorer: the 1D Δχ² of the five data sets, overlaid,
       normal and inverted ordering side by side, on either baseline.
   Data: release-2026a/profiles/profiles-1d.json, written by
   tools/make_analysis.py from the 1D downloads; nothing here is typed in.
   The profile arithmetic (best fit, crossings) follows the tables: best fit
   at the vertex of the parabola through the lowest node and its neighbours,
   ranges where the profile crosses Δχ² = n², linear between nodes. */
(function () {
  "use strict";

  /* ------------------------------------------------------------------ */
  /* copy buttons                                                        */
  /* ------------------------------------------------------------------ */
  function fmtLatex(d) {
    var r = ["% Bari release 2026.a, all data (Table II). Each ordering from its own minimum;",
      "% Delta chi^2(IO-NO) = " + d.offset,
      "\\begin{tabular}{lcccc|cccc}", "\\hline",
      "Parameter & \\multicolumn{4}{c|}{NO} & \\multicolumn{4}{c}{IO} \\\\",
      " & best fit & $1\\sigma$ & $2\\sigma$ & $3\\sigma$ & best fit & $1\\sigma$ & $2\\sigma$ & $3\\sigma$ \\\\",
      "\\hline"];
    d.params.forEach(function (p) {
      var c = ["$" + p.tex + "$"];
      ["NO", "IO"].forEach(function (o) {
        var v = p[o];
        c.push(v.best, v.s1.join("--"), v.s2.join("--"), v.s3.join("--"));
      });
      r.push(c.join(" & ") + " \\\\");
    });
    r.push("\\hline", "\\end{tabular}");
    return r.join("\n");
  }
  function fmtPython(d) {
    var r = ["# Bari release 2026.a, all data (Table II); global-nu.org, CC BY 4.0",
      "# units as in the keys; each ordering from its own minimum",
      "DCHI2_IO_MINUS_NO = " + d.offset.replace("+", ""),
      "BARI_2026A = {"];
    ["NO", "IO"].forEach(function (o) {
      r.push('    "' + o + '": {');
      d.params.forEach(function (p) {
        var v = p[o];
        r.push('        "' + p.py + '": {"best": ' + v.best + ', "1sigma": (' + v.s1.join(", ") +
          '), "2sigma": (' + v.s2.join(", ") + '), "3sigma": (' + v.s3.join(", ") + ")},");
      });
      r.push("    },");
    });
    r.push("}");
    return r.join("\n");
  }
  function fmtMma(d) {
    var r = ["(* Bari release 2026.a, all data (Table II); global-nu.org, CC BY 4.0 *)",
      "(* units as in Table II; each ordering from its own minimum *)",
      "dchi2IOminusNO = " + d.offset.replace("+", "") + ";",
      "bari2026a = <|"];
    ["NO", "IO"].forEach(function (o, k) {
      var rows = d.params.map(function (p) {
        var v = p[o];
        return '    "' + p.mma + '" -> <|"best" -> ' + v.best + ', "1sigma" -> {' + v.s1.join(", ") +
          '}, "2sigma" -> {' + v.s2.join(", ") + '}, "3sigma" -> {' + v.s3.join(", ") + "}|>";
      });
      r.push('  "' + o + '" -> <|', rows.join(",\n"), "  |>" + (k === 0 ? "," : ""));
    });
    r.push("|>;");
    return r.join("\n");
  }
  var FMT = { latex: fmtLatex, python: fmtPython, mathematica: fmtMma };

  function copyText(t) {
    if (navigator.clipboard && window.isSecureContext) return navigator.clipboard.writeText(t);
    return new Promise(function (ok, ko) {
      var a = document.createElement("textarea");
      a.value = t; a.setAttribute("readonly", ""); a.style.position = "fixed"; a.style.opacity = "0";
      document.body.appendChild(a); a.select();
      try { document.execCommand("copy") ? ok() : ko(); } catch (e) { ko(e); }
      document.body.removeChild(a);
    });
  }
  function initCopy() { document.querySelectorAll(".qr-copy[data-qr]").forEach(function (box) {
    var d = JSON.parse(box.getAttribute("data-qr")), st = box.querySelector(".qr-copy-s");
    box.querySelectorAll("button[data-fmt]").forEach(function (b) {
      b.addEventListener("click", function () {
        var t = FMT[b.dataset.fmt](d);
        copyText(t).then(function () { st.textContent = b.textContent + " copied to the clipboard"; },
          function () { st.textContent = "Copy failed: select the text below"; showText(box, t); });
      });
    });
  }); }
  function showText(box, t) {
    var pre = box.parentNode.querySelector(".qr-pre") || document.createElement("pre");
    pre.className = "qr-pre"; pre.textContent = t;
    box.parentNode.insertBefore(pre, box.nextSibling);
  }

  /* ------------------------------------------------------------------ */
  /* profile arithmetic (exported for the tests)                         */
  /* ------------------------------------------------------------------ */
  function bestFit(x, y) {
    var i = 0;
    for (var k = 1; k < y.length; k++) if (y[k] < y[i]) i = k;
    if (i === 0 || i === y.length - 1) return { x: x[i], y: y[i] };
    var x0 = x[i - 1], x1 = x[i], x2 = x[i + 1], y0 = y[i - 1], y1 = y[i], y2 = y[i + 1];
    var den = (x0 - x1) * (x0 - x2) * (x1 - x2);
    var A = (x2 * (y1 - y0) + x1 * (y0 - y2) + x0 * (y2 - y1)) / den;
    var B = (x2 * x2 * (y0 - y1) + x1 * x1 * (y2 - y0) + x0 * x0 * (y1 - y2)) / den;
    var C = (x1 * x2 * (x1 - x2) * y0 + x2 * x0 * (x2 - x0) * y1 + x0 * x1 * (x0 - x1) * y2) / den;
    if (A <= 0) return { x: x1, y: y1 };
    var xv = -B / (2 * A);
    return { x: xv, y: C - B * B / (4 * A) };
  }
  /* intervals where y <= lev, ends linear between nodes; open ends flagged */
  function ranges(x, y, lev) {
    var out = [], cur = null;
    for (var k = 0; k < y.length; k++) {
      var inn = y[k] <= lev;
      if (inn && !cur) {
        cur = k === 0 ? { a: x[0], openA: true }
          : { a: x[k - 1] + (lev - y[k - 1]) * (x[k] - x[k - 1]) / (y[k] - y[k - 1]) };
      } else if (!inn && cur) {
        cur.b = x[k - 1] + (lev - y[k - 1]) * (x[k] - x[k - 1]) / (y[k] - y[k - 1]);
        out.push(cur); cur = null;
      }
    }
    if (cur) { cur.b = x[x.length - 1]; cur.openB = true; out.push(cur); }
    return out;
  }
  var API = { bestFit: bestFit, ranges: ranges, FMT: FMT };
  if (typeof module !== "undefined" && module.exports) module.exports = API;
  if (typeof document === "undefined") return;
  initCopy();

  /* ------------------------------------------------------------------ */
  /* profile explorer                                                    */
  /* ------------------------------------------------------------------ */
  var PARAMS = [
    { k: "dm2_21", lab: "δm²", unit: "10⁻⁵ eV²", d: 3 },
    { k: "sin2_th12", lab: "sin²θ₁₂", unit: "", d: 4 },
    { k: "absDm2", lab: "|Δm²|", unit: "10⁻³ eV²", d: 4 },
    { k: "sin2_th13", lab: "sin²θ₁₃", unit: "", d: 5 },
    { k: "sin2_th23", lab: "sin²θ₂₃", unit: "", d: 3 },
    { k: "delta_over_pi", lab: "δ/π", unit: "", d: 3 },
    { k: "absDm2_31", lab: "|Δm²₃₁|", unit: "10⁻³ eV²", d: 4, alt: 1 },
    { k: "absDm2_32", lab: "|Δm²₃₂|", unit: "10⁻³ eV²", d: 4, alt: 1 },
    { k: "absDm2_ee", lab: "|Δm²ₑₑ|", unit: "10⁻³ eV²", d: 4, alt: 1 }
  ];
  var DASH = ["", "7 4", "2 3", "10 3 2 3", "4 2"];
  var NS = "http://www.w3.org/2000/svg";

  function el(tag, attrs, parent) {
    var e = document.createElementNS(NS, tag);
    for (var a in attrs) e.setAttribute(a, attrs[a]);
    if (parent) parent.appendChild(e);
    return e;
  }
  function fx(v, d) { return v.toFixed(d); }

  function start(box, data) {
    var st = { p: "dm2_21", sets: [0, 1, 4], base: "global", y: "n" };
    var hashP = (location.hash.match(/pe=([a-z0-9_]+)/) || [])[1];
    if (hashP && PARAMS.some(function (p) { return p.k === hashP; })) st.p = hashP;
    box.innerHTML = "";
    var bar = document.createElement("div"); bar.className = "pe-bar"; box.appendChild(bar);

    /* parameter */
    var lp = document.createElement("label"); lp.className = "pe-f";
    lp.innerHTML = "<span>Parameter</span>";
    var sel = document.createElement("select");
    sel.innerHTML = '<optgroup label="The six parameters">' + PARAMS.filter(function (p) { return !p.alt; })
      .map(function (p) { return '<option value="' + p.k + '">' + p.lab + "</option>"; }).join("") +
      '</optgroup><optgroup label="|Δm²| in other variables">' + PARAMS.filter(function (p) { return p.alt; })
      .map(function (p) { return '<option value="' + p.k + '">' + p.lab + "</option>"; }).join("") + "</optgroup>";
    sel.value = st.p; lp.appendChild(sel); bar.appendChild(lp);
    sel.addEventListener("change", function () { st.p = sel.value; draw(); });

    /* data sets: the chips are the legend */
    var fs = document.createElement("fieldset"); fs.className = "pe-f pe-sets";
    fs.innerHTML = "<legend>Data sets</legend>";
    data.sets.forEach(function (s, i) {
      var l = document.createElement("label"); l.className = "pe-chip";
      l.style.setProperty("--c", "var(--ds" + (i + 1) + ")");
      l.innerHTML = '<input type="checkbox" value="' + i + '"' + (st.sets.indexOf(i) >= 0 ? " checked" : "") + ">" +
        '<svg viewBox="0 0 26 8" aria-hidden="true"><line x1="1" x2="25" y1="4" y2="4" stroke-dasharray="' + DASH[i] + '"/></svg>' +
        "<span>" + s.label + "</span>";
      l.querySelector("input").addEventListener("change", function () {
        st.sets = [].slice.call(fs.querySelectorAll("input:checked")).map(function (c) { return +c.value; });
        draw();
      });
      fs.appendChild(l);
    });
    bar.appendChild(fs);

    function radios(name, legend, opts, key) {
      var f = document.createElement("fieldset"); f.className = "pe-f pe-seg";
      f.innerHTML = "<legend>" + legend + "</legend>" + opts.map(function (o) {
        return '<label><input type="radio" name="' + name + '" value="' + o[0] + '"' +
          (st[key] === o[0] ? " checked" : "") + "><span>" + o[1] + "</span></label>";
      }).join("");
      f.addEventListener("change", function (e) { st[key] = e.target.value; draw(); });
      bar.appendChild(f);
    }
    radios("pe-base", "Δχ² measured from", [["global", "the global minimum"], ["own", "the minimum of each ordering"]], "base");
    radios("pe-y", "Vertical axis", [["n", "Nσ"], ["d", "Δχ²"]], "y");

    var note = document.createElement("p"); note.className = "pe-note"; box.appendChild(note);
    var panes = document.createElement("div"); panes.className = "pe-panes"; box.appendChild(panes);
    var tabWrap = document.createElement("div"); tabWrap.className = "table-scroll pe-tw"; tabWrap.tabIndex = 0;
    box.appendChild(tabWrap);

    function curve(s, ord) {
      var p = s.params[st.p]; if (!p) return null;
      var shift = 0;
      if (st.base === "global") shift = ord === "no" ? Math.max(0, -s.offset) : Math.max(0, s.offset);
      return { x: p.x, y: p[ord].map(function (v) { return v + shift; }), shift: shift };
    }

    function draw() {
      if (location.hash.indexOf("pe=") >= 0 || st.p !== "dm2_21")
        history.replaceState(null, "", "#pe=" + st.p);
      var P = PARAMS.filter(function (p) { return p.k === st.p; })[0];
      var sets = st.sets.map(function (i) { return { i: i, s: data.sets[i] }; });
      var miss = sets.filter(function (o) { return !o.s.params[st.p]; }).map(function (o) { return o.s.label; });
      var have = sets.filter(function (o) { return o.s.params[st.p]; });
      var txt = [];
      if (miss.length) txt.push("Not constrained by " + miss.join(", ") + ", so not drawn.");
      if (st.base === "global") txt.push("Both orderings on one scale: every curve is measured from the overall minimum of its data set, so the disfavoured ordering starts above zero, at its offset.");
      else txt.push("Each ordering measured from its own minimum: the shape of the fit within inverted ordering, with the ordering penalty removed (for all data the penalty is Δχ² = " + fx(data.sets[4].offset, 2) + ").");
      note.textContent = txt.join(" ");

      /* x range: where any selected curve is below 5σ */
      var lo = Infinity, hi = -Infinity, cap = 25;
      have.forEach(function (o) {
        ["no", "io"].forEach(function (ord) {
          var c = curve(o.s, ord);
          c.x.forEach(function (x, k) { if (c.y[k] <= cap) { lo = Math.min(lo, x); hi = Math.max(hi, x); } });
        });
      });
      if (st.p === "delta_over_pi") { lo = 0; hi = 2; }
      if (st.p === "sin2_th23" && lo < Infinity) { lo = Math.min(lo, 0.5); hi = Math.max(hi, 0.5); }
      if (lo === Infinity) { panes.innerHTML = ""; tabWrap.innerHTML = ""; return; }
      var pad = (hi - lo) * 0.04; if (st.p !== "delta_over_pi") { lo -= pad; hi += pad; }

      panes.innerHTML = "";
      [["no", "Normal ordering"], ["io", "Inverted ordering"]].forEach(function (oo) {
        panes.appendChild(pane(oo[0], oo[1], P, have, lo, hi));
      });
      table(P, have);
    }

    function pane(ord, title, P, have, lo, hi) {
      var W = 460, H = 300, L = 44, R = 12, T = 26, B = 40, pw = W - L - R, ph = H - T - B;
      var ymax = st.y === "n" ? 5 : 25;
      var sx = function (x) { return L + (x - lo) / (hi - lo) * pw; };
      var yv = function (d) { return st.y === "n" ? Math.sqrt(Math.max(0, d)) : d; };
      var sy = function (v) { return T + ph - v / ymax * ph; };
      var fig = document.createElement("figure"); fig.className = "pe-pane";
      var cap = document.createElement("figcaption");
      cap.innerHTML = title + (st.base === "global" && have.length ? " <small>from the global minimum</small>" : " <small>from its own minimum</small>");
      fig.appendChild(cap);
      var svg = el("svg", { viewBox: "0 0 " + W + " " + H, role: "img", "aria-label": title + ", " + P.lab });
      fig.appendChild(svg);
      var g0 = el("g", {}, svg);
      /* axes and σ lines */
      for (var n = 1; n <= 5; n++) {
        var v = st.y === "n" ? n : n * n;
        if (v > ymax) continue;
        el("line", { x1: L, x2: L + pw, y1: sy(v), y2: sy(v), "class": "anv-sig" }, g0);
        var t = el("text", { x: L - 6, y: sy(v) + 4, "class": "anv-t", "text-anchor": "end" }, g0);
        t.textContent = st.y === "n" ? n + "σ" : String(v);
      }
      el("line", { x1: L, x2: L + pw, y1: sy(0), y2: sy(0), "class": "anv-zero" }, g0);
      /* x ticks */
      var ticks = [], lab = {};
      if (st.p === "delta_over_pi") {
        ticks = [0, 0.5, 1, 1.5, 2];
        lab = { 0: "0", 0.5: "½", 1: "1", 1.5: "3⁄2", 2: "2" };
      } else {
        var span = hi - lo, step = Math.pow(10, Math.floor(Math.log10(span / 4)));
        if (span / step > 10) step *= 2; if (span / step > 10) step *= 2.5;
        for (var x = Math.ceil(lo / step) * step; x <= hi + 1e-12; x += step) ticks.push(+x.toFixed(10));
      }
      ticks.forEach(function (x) {
        el("line", { x1: sx(x), x2: sx(x), y1: T + ph, y2: T + ph + 4, "class": "anv-axis" }, g0);
        var t = el("text", { x: sx(x), y: T + ph + 16, "class": "anv-t", "text-anchor": "middle" }, g0);
        var dd = Math.max(0, -Math.floor(Math.log10(Math.abs(ticks[1] - ticks[0]) || 1)));
        t.textContent = lab[x] !== undefined ? lab[x] : x.toFixed(Math.min(dd, 5));
      });
      var xl = el("text", { x: L + pw / 2, y: H - 6, "class": "anv-h", "text-anchor": "middle" }, g0);
      xl.textContent = P.lab + (P.unit ? " [" + P.unit + "]" : "");
      /* references: maximal mixing, CP-conserving and maximally violating δ */
      function vref(x, text, cls) {
        el("line", { x1: sx(x), x2: sx(x), y1: T, y2: T + ph, "class": cls }, g0);
        if (text) {
          var t = el("text", { x: sx(x), y: T - 6, "class": "anv-t", "text-anchor": x <= lo ? "start" : x >= hi ? "end" : "middle" }, g0);
          t.textContent = text;
        }
      }
      if (st.p === "sin2_th23") vref(0.5, "maximal mixing · octant boundary", "anv-ref");
      if (st.p === "delta_over_pi") {
        vref(0, "CP cons.", "anv-ref"); vref(1, "CP cons.", "anv-ref"); vref(2, "CP cons.", "anv-ref");
        vref(0.5, "max. CPV", "anv-ref2"); vref(1.5, "max. CPV", "anv-ref2");
      }
      /* clip */
      var cid = "pec-" + ord + "-" + Math.random().toString(36).slice(2, 7);
      var cp = el("clipPath", { id: cid }, svg);
      el("rect", { x: L, y: T - 1, width: pw, height: ph + 2 }, cp);
      var gc = el("g", { "clip-path": "url(#" + cid + ")" }, svg);
      var cs = [];
      have.forEach(function (o) {
        var c = curve(o.s, ord); cs.push({ o: o, c: c });
        var pts = c.x.map(function (x, k) { return sx(x).toFixed(1) + "," + sy(yv(c.y[k])).toFixed(1); }).join(" ");
        el("polyline", { points: pts, "class": "anv-line pe-l", style: "stroke:var(--ds" + (o.i + 1) + ")", "stroke-dasharray": DASH[o.i] }, gc);
      });
      /* hover: crosshair + readout */
      var cross = el("line", { y1: T, y2: T + ph, "class": "pe-cross", visibility: "hidden" }, svg);
      var tip = document.createElement("div"); tip.className = "pe-tip"; tip.hidden = true; fig.appendChild(tip);
      var hit = el("rect", { x: L, y: T, width: pw, height: ph, fill: "transparent" }, svg);
      function move(ev) {
        var r = svg.getBoundingClientRect(), px = (ev.clientX - r.left) / r.width * W;
        if (px < L || px > L + pw) return hide();
        var x = lo + (px - L) / pw * (hi - lo);
        cross.setAttribute("x1", px); cross.setAttribute("x2", px); cross.setAttribute("visibility", "visible");
        var rows = cs.map(function (z) {
          var c = z.c, y = null;
          for (var k = 0; k < c.x.length - 1; k++) if (c.x[k] <= x && x <= c.x[k + 1]) {
            y = c.y[k] + (x - c.x[k]) / (c.x[k + 1] - c.x[k]) * (c.y[k + 1] - c.y[k]); break;
          }
          return '<div><i style="background:var(--ds' + (z.o.i + 1) + ')"></i>' + z.o.s.label + ": <b>" +
            (y === null ? "outside the grid" : (Math.sqrt(Math.max(0, y)).toFixed(2) + "σ</b> <small>Δχ² " + y.toFixed(2) + "</small>")) + "</div>";
        });
        tip.innerHTML = "<div class='pe-tx'>" + P.lab + " = " + x.toFixed(P.d) + "</div>" + rows.join("");
        tip.hidden = false;
        var fr = fig.getBoundingClientRect(), left = ev.clientX - fr.left + 14;
        var top0 = r.top - fr.top;
        if (left + 230 > fr.width) left = ev.clientX - fr.left - 244;
        tip.style.left = Math.max(0, left) + "px"; tip.style.top = (top0 + T / H * r.height + 4) + "px";
      }
      function hide() { cross.setAttribute("visibility", "hidden"); tip.hidden = true; }
      hit.addEventListener("pointermove", move);
      hit.addEventListener("pointerleave", hide);
      return fig;
    }

    function table(P, have) {
      if (!have.length) { tabWrap.innerHTML = ""; return; }
      var head = "<thead><tr><th scope='col'>Data set</th><th scope='col'>Ordering</th><th scope='col'>Minimum<span>Δχ² from " +
        (st.base === "global" ? "the global minimum" : "its own ordering") + "</span></th><th scope='col'>Best fit</th>" +
        "<th scope='col'>1σ range</th><th scope='col'>3σ range</th></tr></thead>";
      function rr(list) {
        if (!list.length) return "<span class='pe-none'>none</span>";
        return list.map(function (r) {
          return (r.openA ? "≤ " : "") + fx(r.a, P.d) + (r.openB && !r.openA ? " – ≥ " : " – ") + fx(r.b, P.d) + (r.openB ? "+" : "");
        }).join(" ∪ ");
      }
      var body = "";
      have.forEach(function (o) {
        ["no", "io"].forEach(function (ord) {
          var c = curve(o.s, ord), bf = bestFit(c.x, c.y);
          body += "<tr><th scope='row'><i class='pe-sw' style='background:var(--ds" + (o.i + 1) + ")'></i>" + o.s.label + "</th><td>" +
            ord.toUpperCase() + "</td><td>" + fx(Math.max(0, bf.y), 2) + "</td><td>" + fx(bf.x, P.d) + "</td><td>" +
            rr(ranges(c.x, c.y, 1)) + "</td><td>" + rr(ranges(c.x, c.y, 9)) + "</td></tr>";
        });
      });
      tabWrap.innerHTML = "<table class='data pe-tab'><caption>Read from the profiles drawn above, on the chosen baseline: best fit at the vertex of the parabola through the lowest node and its neighbours, ranges where Δχ² crosses 1 and 9. With the global minimum as baseline a disfavoured ordering can have no 1σ or 3σ range at all.</caption>" + head + "<tbody>" + body + "</tbody></table>";
    }

    draw();
  }

  var box = document.getElementById("pe");
  if (box) {
    fetch(box.getAttribute("data-src")).then(function (r) {
      if (!r.ok) throw new Error(r.status); return r.json();
    }).then(function (d) { start(box, d); }, function () {
      box.textContent = "The profiles could not be loaded. They are in the 1D downloads below.";
    });
  }
})();
