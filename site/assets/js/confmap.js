/* global-nu — the conference map's card.
 *
 * This file owns what a marker SAYS: a hover panel listing the conferences
 * at it, and a click card with the full detail — which conference, when,
 * where, a photograph of the city and a link out. It does not own how the
 * map moves. Pan, zoom and pinch belong to svgzoom.js, which is wired to
 * the same SVG (`data-zoomable="1"`) by conferences.md; the legend is drawn
 * into the SVG by tools/news/figures.py. Read the drag note above the click
 * listener before assuming this script can ignore pointer events: the
 * surface IS draggable, and two guards in wireTip exist for exactly that.
 *
 * Same conventions as site.js: an
 * IIFE, "use strict", var, no build step, no dependency, and every
 * enhancement guarded so a missing API disables the one thing that needs it
 * rather than taking the rest down. It touches the map (`.confmap-figure`),
 * the conference timeline (`.conf-tl`) and the conference lists
 * (`.conf-list`) — all three open the same card, see wireRows — and does
 * nothing at all if the page has none of them, because this file is loaded
 * only by conferences.md but must survive being loaded anywhere else too.
 *
 * The SVG itself (figures.conference_map) is content: every marker carries a
 * <title>, and with this script never running the map still draws and still
 * reads on hover. What follows only adds the card on top of that.
 *
 * The Google Maps link is built from the marker's own data-lat/data-lon, not
 * from data-place: a text search for "Old Trafford" lands in Manchester, not
 * at the stadium's actual coordinates, and the whole point of this map is
 * that every dot on it came from a real (lon, lat) via venue.locate_record —
 * throwing that away for a text query would make the link less precise than
 * the data already on the marker.
 *
 * A marker whose city has a licence-clean, fully-credited photograph
 * (tools/news/photos.py) carries five extra data-photo* attributes; the card
 * renders the image AND its full credit — author, licence, a link to the
 * file's own page on Commons — because a photograph without its credit is a
 * licence violation, not a cosmetic slip. A marker with no such photograph
 * (most conferences: Commons rarely has one, or the record's city could not
 * be established cleanly — see figures.py's _photo_city) simply carries none
 * of the five attributes, and the card renders exactly as it did before this
 * feature existed. A marker holding several conferences carries ONE photo
 * for all of them, which is correct because figures.py groups a marker's
 * conferences by identical coordinate: they are all in the same city, and
 * photos.for_city caches by city. Nothing here needs to special-case that.
 */
(function () {
  "use strict";

  function init() {
    // One card for the whole page: the map, the timeline and the list all
    // open it, and opening it from one closes it wherever it was.
    var card = makeCard();

    var fig = document.querySelector(".confmap-figure");
    var svg = fig ? fig.querySelector("svg") : null;
    var pins = svg ? svg.querySelectorAll(".conf-pin") : [];
    if (pins.length) {
      // The card is positioned against the map, not the whole figure (which
      // also carries a heading above it and a caption below) — so the SVG is
      // wrapped in its own positioning box first, the same idea as map.js's
      // ensureStage, just without anything to zoom or pan.
      var stage = ensureStage(svg);
      wireCard(card, stage, svg, pins);
      wireTip(fig, stage, svg, pins);
    }
    wireRows(card, svg);
    showToday();
  }

  /* On a phone the first weeks of the timeline are all it can show, and they
   * belong to the meetings just concluded. Where today's line would start out
   * past the middle of the box, the view opens on it instead, with a strip of
   * the past left in sight. The position comes from figures.py. */
  function showToday() {
    var box = document.querySelector(".conf-tl .timeline-scroll");
    var x = box ? parseFloat(box.getAttribute("data-today-x")) : NaN;
    if (box && x > box.clientWidth / 2) box.scrollLeft = x - 26;
  }

  function ensureStage(svg) {
    var parent = svg.parentElement;
    if (parent && parent.classList.contains("confmap-stage")) return parent;
    var stage = document.createElement("div");
    stage.className = "confmap-stage";
    parent.insertBefore(stage, svg);
    stage.appendChild(svg);
    return stage;
  }

  function gmapsUrl(lat, lon) {
    return "https://www.google.com/maps/search/?api=1&query=" + lat + "," + lon;
  }

  // One entry per <g class="conf-item"> inside a marker — a marker now holds
  // every conference at that venue, not just one (figures.py's _conf_marker).
  // Top-level, not nested in wireCard: the hover panel a later task adds is a
  // sibling function that needs this same reading, and a helper buried inside
  // wireCard would be invisible to it.
  function items(pin) {
    var out = [], els = pin.querySelectorAll(".conf-item"), i;
    for (i = 0; i < els.length; i++) {
      out.push({
        name: els[i].getAttribute("data-name") || "",
        dates: els[i].getAttribute("data-dates") || "",
        url: els[i].getAttribute("data-url") || "",
        // The meeting's own affinity tier. A marker is painted with the
        // STRONGEST tier at its venue (figures.py's _marker_tier), so at a
        // mixed venue the dot's colour is true of one meeting and not of the
        // others — these two attributes are what lets the card and the hover
        // panel say which is which, instead of letting one colour stand
        // silently for several subjects.
        tier: els[i].getAttribute("data-tier") || "",
        tierLabel: els[i].getAttribute("data-tier-label") || ""
      });
    }
    return out;
  }

  /* The card itself, independent of what opened it. show(spec, host, anchor)
   * takes a plain description — the conferences to list, the venue, the
   * element carrying the data-photo* attributes — so the map, the timeline
   * and the list all build the same card from their own markup. `host` is
   * where the card is appended; with `anchor` given, the card floats in the
   * document just under that element (the timeline and the list have no
   * positioned stage of their own, and the timeline's scroll box would clip
   * a card placed inside it). */
  function makeCard() {
    var current = null;
    // Whatever was focused at the moment the open card was opened — normally
    // the marker itself, reached either by a click (which focuses a
    // tabindex'd element by default) or, for a keyboard user, by Tab landing
    // on it beforehand. Escape and the close button both return focus here.
    var lastFocus = null;

    function remove() {
      if (current && current.parentNode) current.parentNode.removeChild(current);
      current = null;
    }

    function close() {
      if (!current) return;
      remove();
      if (lastFocus && typeof lastFocus.focus === "function") lastFocus.focus();
      lastFocus = null;
    }

    function link(href, text, className) {
      var a = document.createElement("a");
      a.href = href;
      a.target = "_blank";
      a.rel = "noopener noreferrer";
      a.textContent = text;
      if (className) a.className = className;
      return a;
    }

    function photoBlock(pin, photo, name, place) {
      var figure = document.createElement("figure");
      figure.className = "conf-card__photo";

      var img = document.createElement("img");
      img.src = photo;
      img.loading = "lazy";
      img.alt = "Photograph of " + (place || name);
      figure.appendChild(img);

      var credit = document.createElement("figcaption");
      credit.className = "conf-card__credit";
      var author = pin.getAttribute("data-photo-author") || "";
      if (author) credit.appendChild(document.createTextNode(author));
      var lic = pin.getAttribute("data-photo-licence") || "";
      if (lic) {
        if (author) credit.appendChild(document.createTextNode(" · "));
        var licUrl = pin.getAttribute("data-photo-licence-url") || "";
        credit.appendChild(licUrl ? link(licUrl, lic) : document.createTextNode(lic));
      }
      var page = pin.getAttribute("data-photo-page") || "";
      if (page) {
        if (author || lic) credit.appendChild(document.createTextNode(" · "));
        credit.appendChild(link(page, "Wikimedia Commons"));
      }
      figure.appendChild(credit);
      return figure;
    }

    function show(spec, host, anchor) {
      remove();
      lastFocus = document.activeElement;

      var confs = spec.confs;
      var place = spec.place || "";
      var lat = spec.lat || "";
      var lon = spec.lon || "";
      var pin = spec.photoEl;
      var photo = pin ? (pin.getAttribute("data-photo") || "") : "";

      var names = [], ci;
      for (ci = 0; ci < confs.length; ci++) {
        if (confs[ci].name) names.push(confs[ci].name);
      }

      var card = document.createElement("div");
      card.className = "conf-card";
      card.setAttribute("role", "dialog");
      card.setAttribute("aria-label", names.join("; ") || place);

      var closeBtn = document.createElement("button");
      closeBtn.type = "button";
      closeBtn.className = "conf-card__close";
      closeBtn.setAttribute("aria-label", "Close");
      closeBtn.textContent = "×";
      closeBtn.addEventListener("click", close);
      card.appendChild(closeBtn);

      // The place line is shared by every conference on this marker, so it
      // is shown once, ahead of the list rather than repeated per entry —
      // alongside a count ("5 conferences"), because a card capped at
      // 20rem/60vh (see .conf-card in site.css) can scroll past two or
      // three headings of a five-conference marker with nothing else on
      // screen saying there are more. The count is the reader's first
      // signal of that before they ever need to notice the scrollbar.
      var placeBits = [];
      if (place) placeBits.push(place);
      if (confs.length && spec.count) {
        placeBits.push(confs.length + " conference" + (confs.length === 1 ? "" : "s"));
      }
      if (placeBits.length) {
        var placeMeta = document.createElement("p");
        placeMeta.className = "conf-card__meta";
        placeMeta.textContent = placeBits.join(" · ");
        card.appendChild(placeMeta);
      }

      // A photograph of the host city, when photos.for_city found one — and
      // its credit, which is not decoration: author, licence and a link to
      // the file's own page on Commons are the terms under which the
      // picture may be here at all (see tools/news/photos.py). It is
      // rendered once, here, ABOVE the list built below: this is a
      // photograph of the CITY (photos.for_city caches by city), so every
      // conference on this marker shares the identical image — repeating it
      // per conference would be wrong and would multiply the card's height.
      // Keeping it (and its credit) this close to the top also keeps the
      // credit inside .conf-card's max-height/overflow-y:auto box even when
      // the list below grows long, instead of being pushed past the card's
      // visible bottom edge the way Task 4/the 2026-08-14 fix found it —
      // see tools/tests/test_confcard_credit.py.
      if (photo) card.appendChild(photoBlock(pin, photo, names.join("; ") || place, place));

      // One heading block per conference at this venue — a link when the
      // conference has a URL, plain text when it does not — followed by its
      // own dates. All links here go through link() above, which always
      // sets target="_blank" rel="noopener noreferrer": this whole card is
      // built in script, so build.py's own externalize_links() never gets a
      // chance to add them itself.
      for (ci = 0; ci < confs.length; ci++) {
        var c = confs[ci];
        var h = document.createElement("h4");
        h.className = "conf-card__title";
        if (c.url) {
          h.appendChild(link(c.url, c.name));
        } else {
          h.textContent = c.name;
        }
        card.appendChild(h);

        if (c.dates || c.tierLabel) {
          var meta = document.createElement("p");
          meta.className = "conf-card__meta";
          if (c.dates) meta.appendChild(document.createTextNode(c.dates));
          // The same chip the listing uses, with the same class, so the map
          // and the list cannot word or colour a tier differently. Appended
          // as an element: nothing here is ever built from a string of HTML.
          if (c.tier && c.tierLabel) {
            var chip = document.createElement("span");
            chip.className = "conf-aff conf-aff--" + c.tier;
            chip.textContent = c.tierLabel;
            if (c.dates) meta.appendChild(document.createTextNode(" "));
            meta.appendChild(chip);
          }
          card.appendChild(meta);
        }
      }

      var actions = document.createElement("div");
      actions.className = "conf-card__actions";
      if (lat && lon) {
        actions.appendChild(link(gmapsUrl(lat, lon), "Open in Google Maps",
          "conf-card__gmaps"));
      }
      if (actions.childNodes.length) card.appendChild(actions);

      if (anchor) card.classList.add("conf-card--float");
      host.appendChild(card);
      current = card;
      if (anchor) place_(card, anchor);

      // .conf-card--scrollable turns on the fade site.css paints at the
      // bottom of the card (see the rule there) — only when this card's own
      // content actually overflows its box, so a short, single-conference
      // card (still the common case) never shows a "there is more" cue that
      // would be a lie. scrollHeight/clientHeight only report real numbers
      // once the card is in the document with layout run, which is why this
      // reads them here rather than before the appendChild above; jsdom (no
      // layout engine) reports 0 for both, so this is a no-op there, not a
      // false positive.
      //
      // The 20rem CSS cap is for short viewports. On a desktop the stage is
      // taller, and one conference with its photo (~360px) was cut at the
      // cap with its dates under the fade. A card anchored in the stage may
      // grow upward to the stage's top (same margin as at the bottom), never
      // past it, so it still cannot reach the sticky header.
      if (!anchor && card.offsetParent === host && card.scrollHeight > card.clientHeight) {
        var gap = host.clientHeight - card.offsetTop - card.offsetHeight;
        var room = card.offsetTop + card.offsetHeight - gap;
        if (room > card.offsetHeight) {
          card.style.maxHeight = Math.min(room, card.scrollHeight + 2) + "px";
        }
      }
      if (card.scrollHeight > card.clientHeight) {
        card.classList.add("conf-card--scrollable");
      }

      // A role="dialog" that never receives focus is announced as a dialog
      // but does not behave like one; move focus onto its close button so a
      // keyboard or screen-reader user lands inside it immediately.
      closeBtn.focus();
    }

    // Just under the element that opened it, left edges aligned, and
    // pulled back inside the viewport when the element sits near its right
    // edge (a timeline bar far along the scroll box). Coordinates are the
    // document's, because the card is appended to <body>.
    function place_(card, anchor) {
      var r = anchor.getBoundingClientRect();
      var sx = window.pageXOffset || 0, sy = window.pageYOffset || 0;
      var vw = document.documentElement.clientWidth || window.innerWidth || 0;
      var left = r.left;
      var w = card.offsetWidth;
      if (vw && left + w > vw - 12) left = vw - 12 - w;
      if (left < 12) left = 12;
      card.style.left = (left + sx) + "px";
      card.style.top = (r.bottom + sy + 6) + "px";
      if (typeof card.scrollIntoView === "function") {
        try { card.scrollIntoView({ block: "nearest" }); } catch (e) { /* old API */ }
      }
    }

    document.addEventListener("click", function (e) {
      if (current && !current.contains(e.target)) close();
    });

    // A minimal Tab trap: while the card is open, Tab and Shift+Tab cycle
    // among its own focusable elements instead of walking out into the rest
    // of the page behind it.
    function trapFocus(e) {
      var focusable = current.querySelectorAll(
        'button, a[href], [tabindex]:not([tabindex="-1"])');
      if (!focusable.length) return;
      var first = focusable[0], last = focusable[focusable.length - 1];
      if (e.shiftKey && document.activeElement === first) {
        e.preventDefault();
        last.focus();
      } else if (!e.shiftKey && document.activeElement === last) {
        e.preventDefault();
        first.focus();
      }
    }

    document.addEventListener("keydown", function (e) {
      if (!current) return;
      if (e.key === "Escape") { close(); return; }
      if (e.key === "Tab") trapFocus(e);
    });

    return { show: show };
  }

  function wireCard(card, stage, svg, pins) {
    // data-place/data-lat/data-lon and the five data-photo* attributes are
    // per VENUE, not per conference — they stay on the pin. The name, dates
    // and URL live one per <g class="conf-item"> child, because a marker can
    // hold several conferences at the same venue (figures.py's _conf_marker).
    function open(pin) {
      card.show({
        confs: items(pin),
        count: true,
        place: pin.getAttribute("data-place") || "",
        lat: pin.getAttribute("data-lat") || "",
        lon: pin.getAttribute("data-lon") || "",
        photoEl: pin
      }, stage, null);
    }

    // Every marker becomes a keyboard target HERE, and only here: figures.py
    // ships the marker with neither role nor tabindex, so without this script
    // it is inert content readable through its <title> rather than a tab stop
    // that swallows a keypress and answers nothing. role and tabindex are set
    // unconditionally and together — the pair is this script's to own, and a
    // "keep what's already there" guard on either would only ever be reading
    // back an attribute a previous run of this same loop had set.
    for (var pi = 0; pi < pins.length; pi++) {
      var pinEl = pins[pi];
      pinEl.setAttribute("role", "button");
      pinEl.setAttribute("tabindex", "0");
      if (!pinEl.hasAttribute("aria-label")) {
        // data-name lived on the pin itself before a marker could hold more
        // than one conference; now it is only on the .conf-item children,
        // so this reads all of them and joins them "; " — the same
        // separator figures.py already uses for the pin's own <title>.
        var pinConfs = items(pinEl), pinNames = [], pj;
        for (pj = 0; pj < pinConfs.length; pj++) {
          if (pinConfs[pj].name) pinNames.push(pinConfs[pj].name);
        }
        if (pinNames.length) pinEl.setAttribute("aria-label", pinNames.join("; "));
      }
      pinEl.addEventListener("keydown", function (e) {
        if (e.key === "Enter" || e.key === " " || e.key === "Spacebar") {
          // "Spacebar" is IE11's legacy key name; harmless to keep alongside
          // " ", the modern one, since browsers only ever send one of them.
          e.preventDefault();
          open(this);
        }
      });
    }

    // Click delegation on the SVG, not one listener per marker: markers never
    // move or get replaced, but this mirrors map.js's own pattern and stays
    // correct if a future revision redraws the SVG in place.
    //
    // A plain `click` is enough here, but NOT because the surface is static —
    // svgzoom.js pans and pinches this very SVG. It is enough only because
    // svgzoom.js deliberately does not call setPointerCapture on it: capture
    // would retarget the browser's own mouseup and no `click` would ever be
    // synthesized, so a marker would stop opening its card even without a
    // drag. map.js's wireInteractions documents the identical bug on the
    // experiments map. If that decision is ever revisited in svgzoom.js, this
    // listener breaks with it — see the comment at the head of its pointer
    // block. The other half of the drag hazard, a pan sweeping the pointer
    // across markers, is real and is guarded in wireTip below (an e.buttons
    // check on enter, and a re-check on pointerup).
    svg.addEventListener("click", function (e) {
      if (!e.target.closest) return;
      var pin = e.target.closest(".conf-pin");
      if (!pin) return;
      e.stopPropagation();
      open(pin);
    });
  }

  /* The timeline (its bars and its names) and the conference lists open the
   * same card as the map. Each of those elements carries the one conference's
   * own data-* attributes (figures.conf_attrs): the same names a map
   * .conf-item carries, plus data-place. When the map has a marker for that
   * conference, the card also takes the marker's coordinates and city photo,
   * so it reads exactly as the map's does — the Google Maps link and the
   * photo are never guessed for a meeting the map could not place.
   *
   * In the lists "Details" is still a plain link: with this script never
   * running it goes straight to the conference site. With it, a plain click
   * anywhere on the row opens the card (whose title is that same link); a
   * middle- or modifier-click on the link is left alone, so "open in a new
   * tab" still works. */
  function wireRows(card, svg) {
    var hosts = document.querySelectorAll(".conf-tl, .conf-list");
    if (!hosts.length) return;
    var SEL = ".conf-bar[data-name], .conf-tl__n[data-name], li[data-name]";

    function pinFor(id) {
      if (!svg || !id) return null;
      var its = svg.querySelectorAll(".conf-item"), i;
      for (i = 0; i < its.length; i++) {
        if (its[i].getAttribute("data-conf") === id) {
          return its[i].closest ? its[i].closest(".conf-pin") : its[i].parentNode;
        }
      }
      return null;
    }

    function open(el) {
      var pin = pinFor(el.getAttribute("data-conf"));
      card.show({
        confs: [{
          name: el.getAttribute("data-name") || "",
          dates: el.getAttribute("data-dates") || "",
          url: el.getAttribute("data-url") || "",
          tier: el.getAttribute("data-tier") || "",
          tierLabel: el.getAttribute("data-tier-label") || ""
        }],
        count: false,
        place: el.getAttribute("data-place") ||
               (pin ? pin.getAttribute("data-place") || "" : ""),
        lat: pin ? pin.getAttribute("data-lat") || "" : "",
        lon: pin ? pin.getAttribute("data-lon") || "" : "",
        photoEl: pin
      }, document.body, el);
    }

    function onClick(e) {
      if (!e.target.closest) return;
      var el = e.target.closest(SEL);
      if (!el || !this.contains(el)) return;
      var a = e.target.closest("a");
      if (a && (e.button > 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey)) return;
      if (a) e.preventDefault();
      e.stopPropagation();       // or the document listener closes it at once
      open(el);
    }

    function onKey(e) {
      if (e.key === "Enter" || e.key === " " || e.key === "Spacebar") {
        e.preventDefault();
        open(this);
      }
    }

    var i, j, els;
    for (i = 0; i < hosts.length; i++) {
      hosts[i].addEventListener("click", onClick);
      // Keyboard: a list row with a "Details" link is already reachable, and
      // Enter on the link fires the click above. A timeline bar and a row with
      // no URL are not, so they become buttons here (the timeline's names
      // repeat their bars, and would only double the tab stops) — and only here, for the same reason the
      // map's markers do (see wireCard).
      els = hosts[i].querySelectorAll(".conf-bar[data-name], li[data-name]");
      for (j = 0; j < els.length; j++) {
        if (els[j].querySelector("a")) continue;
        els[j].setAttribute("role", "button");
        els[j].setAttribute("tabindex", "0");
        els[j].addEventListener("keydown", onKey);
      }
    }
  }

  /* A light panel: the place, then one line per conference with its name
   * and dates. No image, so crossing a crowded Europe loads nothing. The
   * full card, with the photograph, stays on click — two weights of
   * answer for two weights of gesture.
   *
   * `fig` (the .confmap-figure element itself, same as init()'s own `fig`)
   * is what the sizing check below measures room against — see there for
   * why the stage alone is not enough. `svg` is what the top-offset check
   * right below measures the panel's default position against. */
  function wireTip(fig, stage, svg, pins) {
    var tip = document.createElement("div");
    tip.className = "conf-tip";
    tip.hidden = true;
    stage.appendChild(tip);

    function show(pin) {
      var place = pin.getAttribute("data-place") || "";
      var confs = items(pin), i;
      tip.textContent = "";
      tip.style.maxHeight = "";           // drop any earlier marker's clamp
      if (place) {
        var head = document.createElement("b");
        head.textContent = place;
        tip.appendChild(head);
      }
      for (i = 0; i < confs.length; i++) {
        var line = document.createElement("p");
        line.textContent = confs[i].dates
          ? confs[i].name + " · " + confs[i].dates
          : confs[i].name;
        // Per-meeting tier here too: the hover panel is what most readers
        // see, and a mixed venue must not present several subjects under one
        // colour.
        if (confs[i].tier && confs[i].tierLabel) {
          var tchip = document.createElement("span");
          tchip.className = "conf-aff conf-aff--" + confs[i].tier;
          tchip.textContent = confs[i].tierLabel;
          line.appendChild(document.createTextNode(" "));
          line.appendChild(tchip);
        }
        tip.appendChild(line);
      }
      // top:2.9rem in CSS used to be a hand-derived constant (the zoom
      // bar's fixed 2.3rem plus the original .6rem gap) — fragile, because
      // the day either of those two numbers changes, the constant goes
      // stale silently. site.css now sets no top at all for exactly this
      // reason: measured live here instead, the same way the flip check
      // just below already measures pin/tip rects rather than trusting a
      // number written down in advance. svgRect.top - stageRect.top is the
      // bar's rendered height regardless of what it is this week (zero if
      // the bar were ever removed), so this keeps working even if a future
      // change resizes the buttons or the bar's margin. getBoundingClientRect
      // is all zero in jsdom, so this collapses to the plain .6rem gap
      // there — harmless, since test_confmap.js never checks the panel's
      // exact position, only that it opens and names the right things.
      var svgRect = svg.getBoundingClientRect();
      var stageRect = stage.getBoundingClientRect();
      var topCalc = "calc(" + (svgRect.top - stageRect.top) + "px + .6rem)";
      tip.style.top = topCalc;

      // Default corner first, then measure both corners and keep whichever
      // overlaps the marker less. This map's markers are not uniformly
      // spread (Vancouver, near the map's own top-left, sits right under
      // the panel's default top/left spot computed just above — found by
      // hovering it in a real browser, not by the jsdom suite, which has no
      // layout engine to catch it), so a straight "flip once" is not a
      // guarantee: on a small enough map with long enough text, BOTH
      // corners can still touch a centrally-placed marker (verified at
      // 375px — see .conf-tip's hidden-below-520px rule below, which is
      // what actually disposes of that residual case rather than this
      // comparison alone).
      // getBoundingClientRect is all zero in jsdom, so both overlap areas
      // come out 0 there and this is a no-op for test_confmap.js, same
      // treatment as .conf-card--scrollable above gives its own
      // post-layout measurement.
      tip.hidden = false;
      tip.classList.remove("conf-tip--br");
      var pr = pin.getBoundingClientRect();
      var trDefault = tip.getBoundingClientRect();
      var areaDefault = overlapArea(trDefault, pr);
      if (areaDefault > 0) {
        // .conf-tip--br sets top:auto in site.css to switch corners, but an
        // inline style always beats a stylesheet rule for the same
        // property regardless of selector — topCalc above would otherwise
        // pin the panel to its top-left math even with the class applied,
        // silently defeating the flip. Clearing the inline value lets the
        // class's top:auto (and its own right/bottom) take over; if the
        // flip turns out not to help, the inline value is put straight
        // back below.
        tip.classList.add("conf-tip--br");
        tip.style.top = "";
        var trFlipped = tip.getBoundingClientRect();
        if (overlapArea(trFlipped, pr) >= areaDefault) {
          tip.classList.remove("conf-tip--br");   // flipping didn't help
          tip.style.top = topCalc;
        }
      }

      // The CSS max-height (min(60vh,20rem), .conf-card's own cap) assumes
      // a figure tall enough to hold it; .confmap-stage is only as tall as
      // the svgzoom bar row plus the SVG itself (a wide, short map — ~85px
      // of SVG at 375px wide, plus the bar's own ~37px), so a
      // crowded marker (Milano: five conferences) can still overflow past
      // the FIGURE's bottom edge even with that cap, because a panel
      // anchored to the stage's top corner isn't limited by the stage's
      // own short height. Verified in a real browser at 375x700, not
      // assumed. This only ever TIGHTENS the CSS cap, never loosens it: an
      // earlier version set the inline max-height unconditionally whenever
      // `room > 0`, which on a ~430px-tall desktop figure actually
      // INCREASED the effective cap from 320px to ~370px — review caught
      // that the "only tightens" comment was false for that version. Now
      // the inline value is set only when the panel, at its current
      // (already CSS-capped) size, genuinely runs past the figure's edge;
      // a figure with room to spare leaves tip.style.maxHeight unset and
      // the stylesheet cap applies untouched. fr is all-zero in jsdom, so
      // `overflowsFigure` is always false there and this stays a no-op for
      // test_confmap.js.
      var tr = tip.getBoundingClientRect();     // re-measure: the flip may have moved it
      var fr = fig.getBoundingClientRect();
      var flipped = tip.classList.contains("conf-tip--br");
      var overflowsFigure = flipped ? tr.top < fr.top : tr.bottom > fr.bottom;
      if (overflowsFigure) {
        var room = flipped ? tr.bottom - fr.top : fr.bottom - tr.top;
        if (room > 0) tip.style.maxHeight = room + "px";
      }
    }

    function overlapArea(a, b) {
      var w = Math.max(0, Math.min(a.right, b.right) - Math.max(a.left, b.left));
      var h = Math.max(0, Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top));
      return w * h;
    }

    function hide() { tip.hidden = true; }

    for (var i = 0; i < pins.length; i++) {
      pins[i].addEventListener("mouseenter", (function (p) {
        // svgzoom.js pans this very SVG by tracking pointermove on the
        // whole document without ever calling setPointerCapture (its own
        // header explains why: capture broke confmap.js's click). Without
        // capture, the browser keeps hit-testing normally during a mouse
        // drag, so panning across the map fires real mouseenter/mouseleave
        // on every marker the pointer sweeps over. Left unguarded, that
        // pops this panel open and shut under the pointer for the whole
        // drag — a nuisance, not a feature. e.buttons is nonzero exactly
        // while a mouse button is held (i.e. mid-drag); it is 0 for an
        // actual, button-up hover, so this only suppresses the drag case.
        // Deliberately blunt: it suppresses a hover while ANY button is
        // held, not only the one svgzoom.js pans with (e.g. a right-click
        // held down over a marker also won't open the panel). Accepted —
        // there is no ordinary reason to hold a button down over a map
        // marker other than panning it. Touch panning is not a concern
        // here: sliding a finger does not synthesize mouseenter on the
        // elements it crosses, only a single pointer/touchmove stream, so
        // there is nothing to sweep-trigger.
        return function (e) { if (!e.buttons) show(p); };
      })(pins[i]));
      pins[i].addEventListener("mouseleave", hide);
      pins[i].addEventListener("focus", (function (p) {
        return function () { show(p); };
      })(pins[i]));
      pins[i].addEventListener("blur", hide);
    }

    // The guard above has a gap: if a pan ends with the pointer resting on
    // a marker, no further mouseenter ever fires (the one and only
    // mouseenter for that marker already happened, and was suppressed,
    // when the drag first swept onto it) — the panel would then stay
    // suppressed until the pointer actually leaves and re-enters, even
    // though the drag is over and this is now, at that point, an entirely
    // ordinary hover. mouseup's own target is whatever element the
    // pointer is currently over at release, so re-checking there recovers
    // that case without tracking pointer position separately. Same
    // e.buttons guard for consistency, though by "mouseup" it has already
    // dropped the button this very event released.
    document.addEventListener("mouseup", function (e) {
      var pin = e.target.closest && e.target.closest(".conf-pin");
      if (pin && !e.buttons) show(pin);
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
