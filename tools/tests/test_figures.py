#!/usr/bin/env python3
"""figures.conference_timeline, and the caption render.conferences() builds
around it: a pure function over two lists and a date, tested directly rather
than only by prose reasoning.

    ./.venv/bin/python3 tools/tests/test_figures.py

Covered: a record starting today, one that ended yesterday, a missing `end`,
an unparseable `end`, `end` before `start`, a record with no readable `start`
at all (dropped, and logged — see figures.conference_timeline's `log`
argument), the max_rows slicing arithmetic render.conferences() turns into
the caption's numbers, including the n_up == 0 edge (every fetcher fails but
stale `recent` records remain) — and, separately, the (lon, lat) coordinate
order figures.conference_map and render.conferences() both have to get
right, at both hops: conference_map's own projection, and render.py's
`lon, lat = spot` unpacking of venue.locate_record's return value. Neither
hop is exercised by tools/tests/test_confmap.js, which only ever sees
numbers already burned into a hand-written SVG fixture.
"""
from __future__ import annotations

import datetime as _dt
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tools.news import figures, render, venue        # noqa: E402

problems: list[str] = []
checks = 0


def check(label: str, ok: bool, detail: str = "") -> None:
    global checks
    checks += 1
    if ok:
        print(f"  ok   {label}")
    else:
        problems.append(label)
        print(f"  FAIL {label}" + (f"\n         {detail}" if detail else ""))


class _Log:
    def __init__(self):
        self.calls = []

    def info(self, msg, *a):
        self.calls.append(msg % a if a else msg)

    def warning(self, *a, **k): pass
    def error(self, *a, **k): pass
    def debug(self, *a, **k): pass


TODAY = _dt.date(2026, 8, 14)


def rec(title, opening, closing=None, *, upcoming=True, in_progress=False,
       acronym=None, place=""):
    extra = {"opening": opening, "upcoming": upcoming,
             "in_progress": in_progress, "place": place}
    if closing is not None:
        extra["closing"] = closing
    if acronym:
        extra["acronym"] = acronym
    return {"id": title, "title": title, "url": "", "extra": extra}


def rects(svg: str) -> list[str]:
    """Every <rect ...> element as its raw attribute string, in order.

    Not `<rect …/>` any more: a bar now carries a <title> child holding its
    dates, its tense and its affinity tier, so the element has an end tag. The
    pattern stops at the first `>` and takes the optional slash with it, which
    reads both shapes.
    """
    return re.findall(r"<rect ([^>]*?)/?>", svg)


def view_w(svg: str) -> float:
    """The drawing's own width, in viewBox units — no longer a constant: the
    figure is as wide as the calendar it covers (see figures.VIEW)."""
    return float(re.search(r'viewBox="0 0 ([\d.]+)', svg).group(1))


# --------------------------------------------------------------------- #
# date handling
# --------------------------------------------------------------------- #

# A record starting today must appear, drawn as an upcoming (ahead) bar, at
# the same x position as the TODAY line (start == today).
starts_today = rec("Starts Today", "2026-08-14", "2026-08-16")
svg = figures.conference_timeline([starts_today], [], today=TODAY)
row = rects(svg)
bar_x = re.search(r'x="([\d.]+)"', row[0]).group(1) if row else None
today_x = re.search(r'x1="([\d.]+)" y1="[^"]+" x2="[\d.]+" y2="[^"]+"\s*'
                    r'style="stroke:var\(--accent\)', svg)
# The FILL no longer says "ahead": it carries the meeting's subject affinity
# (tools/news/affinity.py), and the tense moved to channels that cannot argue
# with a hue — full opacity for "still ahead", .55 for concluded, an outline
# for "under way". These records are untagged, so the fill is the `unknown`
# grey; what is checked here is the tense, which is this section's subject.
# The tier colours themselves are checked on real records in
# tools/tests/test_conf_affinity.py.
check("a record starting today appears in the figure, at full opacity "
      "because it is still ahead",
      row and "opacity:1" in row[0] and "stroke:var(--text)" not in row[0], row)
check("a record starting today's bar left edge aligns with the TODAY line",
      bar_x is not None and today_x is not None
      and abs(float(bar_x) - float(today_x.group(1))) < 0.15,
      f"bar x={bar_x}, TODAY line x={today_x and today_x.group(1)}")

# One row per meeting, however far apart, and the rows run in date order with
# the concluded ones first: time goes right and down (Antonio, December 2026).
apart = rec("Far Ahead", "2027-03-01", "2027-03-05")
near = rec("Also Starts Today", "2026-08-14", "2026-08-16")
over = rec("Over", "2026-08-01", "2026-08-03", upcoming=False)
stair = figures.conference_timeline([starts_today, near, apart], [over], today=TODAY)
xy = [(float(re.search(r'x="([\d.]+)"', r).group(1)),
       float(re.search(r'y="([\d.]+)"', r).group(1))) for r in rects(stair)]
check("every meeting has a row of its own, one row pitch below the last",
      [b[1] - a[1] for a, b in zip(xy, xy[1:])] == [figures.ROW] * 3, xy)
check("later meetings are never above or left of earlier ones",
      xy == sorted(xy), xy)
names = re.findall(r'<div class="conf-tl__n"[^>]*>([^<]+)</div>', stair)
check("the names column lists the same meetings in the same order",
      names == ["Over", "Starts Today", "Also Starts Today", "Far Ahead"], names)

# A record that ended yesterday (closing < today) is drawn muted, not as
# "ahead" — this is what `recent` records look like once they reach the
# figure via render.conferences()'s split.
ended_yesterday = rec("Ended Yesterday", "2026-08-10", "2026-08-13",
                      upcoming=False)
svg = figures.conference_timeline([], [ended_yesterday], today=TODAY)
row = rects(svg)
check("a record that ended yesterday still appears in the figure",
      len(row) == 1, svg)
check("a concluded record is drawn faded, which is how the figure says "
      "«already over» now that the fill carries the subject instead",
      row and "opacity:.55" in row[0], row)

# And a meeting UNDER WAY gets an outline rather than a third fill colour —
# the fill is spoken for, so the tense needs a channel of its own.
running = rec("Running Now", "2026-08-13", "2026-08-16", in_progress=True)
row_running = rects(figures.conference_timeline([running], [], today=TODAY))
check("a meeting under way is ringed, not given a colour of its own",
      row_running and "stroke:var(--text)" in row_running[0], row_running)

# A missing `end` falls back to `end = start` — a one-day meeting still gets
# a mark, at the minimum bar width the code guarantees (4.0).
no_end = rec("No End Date", "2026-08-20")
svg = figures.conference_timeline([no_end], [], today=TODAY)
row = rects(svg)
check("a record with no closing date still appears, one-day-wide",
      row and 'width="4.0"' in row[0], row)

# An unparseable `end` is treated exactly like a missing one: `_date()`
# returns None either way, so this is the same fallback exercised through a
# different input shape (garbage text rather than an absent key).
bad_end = rec("Bad End Date", "2026-08-20", "not-a-date")
svg = figures.conference_timeline([bad_end], [], today=TODAY)
row = rects(svg)
check("a record with an unparseable closing date falls back the same way "
      "a missing one does",
      row and 'width="4.0"' in row[0], row)

# `end` before `start` (a fetcher-side date swap) is corrected to `end = start`
# rather than drawing a bar with negative width. The width alone does not
# prove this — `w = max(x2 - x1, 4.0)` floors a negative width to 4.0 either
# way, so a broken correction and a working one produce the same width. What
# an uncorrected end<start actually breaks is the plot's own date span (`lo`/
# `hi`, derived from entries' starts and ends): with `end` left at 2026-08-10
# (before `start`, and before `today`) while `start` is 2026-08-20 (after
# `today`), the span collapses to zero days before padding and the bar's x
# position is extrapolated far outside the plot — checked directly below.
end_before_start = rec("Backwards Dates", "2026-08-20", "2026-08-10")
svg = figures.conference_timeline([end_before_start], [], today=TODAY)
row = rects(svg)
check("a closing date before the opening date is corrected to a one-day bar",
      row and 'width="4.0"' in row[0], row)
bar_x = float(re.search(r'x="([\d.]+)"', row[0]).group(1)) if row else None
check("the corrected bar is positioned inside the drawing, not "
     "extrapolated off-canvas by an uncorrected end<start",
      bar_x is not None and 0 <= bar_x <= view_w(svg),
      f"bar x={bar_x}, drawing 0..{view_w(svg)}")

# A record with no readable `start` at all (missing or unparseable) is
# dropped from the figure — but the drop is now logged, once, aggregated,
# rather than silently. This is the fix for the "silent record drop" finding:
# a fetcher-side date regression on `extra.opening` would otherwise vanish
# from the figure with no trace, on a page that rebuilds unattended.
good = rec("Has A Date", "2026-08-20", "2026-08-22")
missing_start = rec("Missing Opening", "")
del missing_start["extra"]["opening"]
unparseable_start = rec("Bad Opening", "not-a-date")
log = _Log()
svg = figures.conference_timeline([good, missing_start, unparseable_start], [],
                                  today=TODAY, log=log)
check("records with no readable opening date are dropped from the figure",
      len(rects(svg)) == 1, svg)
check("the drop is logged exactly once, aggregated (not once per record)",
      len(log.calls) == 1, log.calls)
check("the log line names how many of how many rows were dropped",
      log.calls and "2 of 3" in log.calls[0], log.calls)

# Proof the log call is not simply unconditional: with nothing dropped, no
# call is made at all.
log2 = _Log()
figures.conference_timeline([good], [], today=TODAY, log=log2)
check("nothing is logged when nothing is dropped",
      log2.calls == [], log2.calls)


# --------------------------------------------------------------------- #
# the axis: a year of runway at a fixed scale, ruled every month
# --------------------------------------------------------------------- #
# The window used to end at the last conference it drew, which made the same
# bar sit somewhere different every time a fetcher added or dropped a distant
# meeting. It now always reaches a year past today — and that year is drawn at
# a fixed scale (figures.VIEW units to figures.MONTHS_VISIBLE months) rather
# than squeezed into one screenful, so the drawing runs off the right edge and
# the card scrolls. These checks are the reason the squeeze cannot come back:
# a fitted drawing would put a month in ~30 units and every September meeting
# in the same four pixels, which is what the width assertions below rule out.


def gridlines(svg: str) -> list[float]:
    return [float(x) for x in
            re.findall(r'<line x1="([\d.]+)"[^>]*stroke:var\(--line\)', svg)]


def month_labels(svg: str) -> list[str]:
    return re.findall(r'font-family:var\(--display,sans-serif\)">([^<]+)<', svg)


# One meeting, next week: without the fixed horizon the whole axis would be
# that one week wide.
near = figures.conference_timeline([rec("Near", "2026-08-20", "2026-08-22")],
                                   [], today=TODAY)
labels = [l for l in month_labels(near) if l != "TODAY"]
check("the axis runs a year forward even when the only meeting is next week",
      len(labels) >= 6, labels)
_rules = gridlines(near)
_gaps = [b - a for a, b in zip(_rules, _rules[1:])]
check("the year is ruled every month: twelve or thirteen lines, each with a "
      "label of its own",
      12 <= len(_rules) <= 13 and len(labels) == len(_rules) + 1,
      f"{len(_rules)} lines, {len(labels)} labels: {labels}")
check("consecutive rules are one month apart, not two",
      bool(_gaps) and all(figures.VIEW / 4.6 < g < figures.VIEW / 3.6
                          for g in _gaps),
      f"gaps={[round(g) for g in _gaps]}, a month is ~{figures.VIEW / 4:.0f}")
check("the month the window opens in is named at the left edge, even though "
      "its own rule falls before it",
      labels[0] == TODAY.strftime("%b") and float(
          re.search(r'<text x="([\d.]+)"', near).group(1)) < _rules[0],
      labels[:2])
check("a screenful of the drawing carries MONTHS_VISIBLE months, so the whole "
      "drawing is about three screenfuls wide and has to scroll",
      view_w(near) > 2.5 * figures.VIEW,
      f"viewBox width={view_w(near)}, screenful={figures.VIEW}")
check("the svg states that width in px too — a drawing scaled to fit its "
      "card cannot scroll",
      float(re.search(r'width="([\d.]+)"', near).group(1))
      > view_w(near) * 0.9, near[:200])
check("the January label carries its year, since the window spans more than "
      "one January",
      all(len(l.split()) == 2 for l in labels if l.startswith("Jan")), labels)

# The rows themselves: 30 meetings, one every ten days from today, is exactly
# the shape that used to stack every drawn bar in the first month.
_dense = [rec(f"D {i}", (TODAY + _dt.timedelta(days=10 * i)).isoformat(),
              (TODAY + _dt.timedelta(days=10 * i + 2)).isoformat())
          for i in range(30)]
dense = figures.conference_timeline(_dense, [], today=TODAY, max_rows=14)
_bars = [float(re.search(r'x="([\d.]+)"', r).group(1)) for r in rects(dense)]
check("with 30 meetings across the year, 14 rows are drawn",
      len(_bars) == 14, _bars)
check("those 14 rows cover the year rather than crowding its first weeks "
      "(the last bar sits past the middle of the drawing)",
      bool(_bars) and _bars[-1] > view_w(dense) / 2,
      f"last bar x={_bars[-1] if _bars else None}, width={view_w(dense)}")
check("the first screenful is not squashed: two meetings ten days apart are "
      "drawn at least 30 units apart, not on top of each other",
      len(_bars) > 1 and _bars[1] - _bars[0] > 30, _bars[:2])
check("the rows stay in date order, soonest at the top",
      _bars == sorted(_bars), _bars)

# Fewer meetings than rows: nothing is selected away, and nothing is
# reordered — _spread must be a no-op here.
few = figures.conference_timeline(_dense[:5], [], today=TODAY, max_rows=14)
check("with fewer meetings than rows, every one of them is still drawn",
      len(rects(few)) == 5, rects(few))


# --------------------------------------------------------------------- #
# max_rows slicing arithmetic and the caption's numbers
# --------------------------------------------------------------------- #

render.CONFERENCES_PAGE = Path(tempfile.mkdtemp()) / "conferences.md"
# the calendar and feeds the renderer writes beside the page: never the real ones
render.ICS_PATH = render.CONFERENCES_PAGE.parent / "conferences.ics"
render.FEEDS_DIR = render.CONFERENCES_PAGE.parent / "feeds"


def _upcoming_recs(n, start=_dt.date(2026, 8, 15)):
    return [rec(f"Up {i}", (start + _dt.timedelta(days=i)).isoformat(),
               (start + _dt.timedelta(days=i + 1)).isoformat())
           for i in range(n)]


def _recent_recs(n, end=_dt.date(2026, 8, 10)):
    return [rec(f"Rec {i}", (end - _dt.timedelta(days=i + 1)).isoformat(),
               (end - _dt.timedelta(days=i)).isoformat(), upcoming=False)
           for i in range(n)]


def _caption(records) -> str:
    render.conferences(records, _Log(), stamp="test")
    text = render.CONFERENCES_PAGE.read_text(encoding="utf-8")
    m = re.search(r'<p class="cap">(.*?)</p>', text, re.S)
    return m.group(1) if m else ""

# Every upcoming meeting gets a row; the recently concluded at most four.
cap = _caption(_upcoming_recs(5) + _recent_recs(20))
check("with 5 upcoming (all of them shown), the caption says so plainly and "
      "does not claim a selection it did not make",
      "The 5 upcoming meetings" in cap and "spread across" not in cap, cap)
check("with 20 recent, only the 4 most recent get a row",
      "the 4 most recently concluded" in cap, cap)
check("the caption's totals match the full record counts (5 upcoming, 20 recent)",
      "5 upcoming and 20 recent meetings are tracked in full below" in cap, cap)

# Many upcoming: all of them are drawn, not a selection (the 14-row cap left
# NNN26, Patras and DISCRETE out of the figure on 19 October 2026).
recs20 = _upcoming_recs(20) + _recent_recs(10)
cap = _caption(recs20)
check("with 20 upcoming, all 20 are shown and no selection is claimed",
      "The 20 upcoming meetings and the 4 most recently concluded" in cap
      and "spread across" not in cap, cap)
svg20 = render.CONFERENCES_PAGE.read_text(encoding="utf-8")
check("and the figure really has 24 bars",
      len(re.findall(r'<g class="conf-bar"', svg20.split('<div class="timeline-scroll"')[1]
                     .split("</svg>")[0])) == 24)
check("the caption's totals still report the true 20 upcoming and 10 recent",
      "20 upcoming and 10 recent meetings are tracked in full below" in cap, cap)

# n_up == 0: every fetcher failed to produce an upcoming record but stale
# `recent` records remain. This is the "soonest 0 upcoming meetings" bug —
# the caption must read as a sentence, not print a "soonest 0" clause.
cap = _caption(_recent_recs(6))
check("with zero upcoming, the caption never says 'soonest 0'",
      "soonest 0" not in cap.lower(), cap)
check("with zero upcoming, the caption instead leads with what recent is shown",
      "The 4 most recently concluded meetings" in cap, cap)
check("the caption's totals still report 0 upcoming",
      "0 upcoming and 6 recent meetings are tracked in full below" in cap, cap)


# --------------------------------------------------------------------- #
# coordinate order: longitude first, at BOTH hops, proven with a fixture a
# swap cannot pass by accident
# --------------------------------------------------------------------- #
# Sydney, not an arbitrary city: (lon, lat) = (151.2093, -33.8688) is both a
# positive (eastern) longitude and a negative (southern) latitude, so a
# (lat, lon) swap moves the dot somewhere unmistakably wrong rather than a
# few pixels off within the same hemisphere — -33.8688 read as a longitude
# lands WEST of the prime meridian (the wrong half of the frame), and
# 151.2093 read as a latitude is not even a valid one.
SYDNEY_LON, SYDNEY_LAT = 151.2093, -33.8688


def _pin_block(svg: str, conf_id: str) -> str:
    """The whole <g class="conf-pin" ...>...</g> for the marker holding one
    conference, so the attribute and position checks below read from the SAME
    marker rather than (accidentally) the first one in the document.

    A marker is one <g class="conf-pin"> per venue, holding one
    <g class="conf-item" data-conf="..."> per conference there (see
    figures._conf_marker) — data-conf identifies the conference but sits on
    the inner item, not on the outer pin, so this matches inward to the item
    first and then reaches back out to the pin's own closing tag.

    The span between the two is a TEMPERED dot, not a plain `.*?`: with re.S
    a plain one can start at an EARLIER pin and run straight through that
    pin's closing </g> into the target's item, returning a block whose
    transform and data-* belong to the wrong marker — silently, and on
    exactly the multi-marker input the coordinate-order check below relies on
    this function to disambiguate. Refusing to cross another
    `<g class="conf-pin"` opening ties the match to the pin that really
    contains the item.
    """
    m = re.search(
        rf'<g class="conf-pin"(?:(?!<g class="conf-pin").)*?'
        rf'<g class="conf-item"[^>]*data-conf="{re.escape(conf_id)}"[^>]*>'
        r'</g>(?:<g class="conf-item"[^>]*></g>)*</g>',
        svg, re.S)
    return m.group(0) if m else ""


def _num(pattern: str, block: str) -> float | None:
    m = re.search(pattern, block)
    return float(m.group(1)) if m else None


def _xy(block: str) -> tuple[float | None, float | None]:
    """The marker's drawn (x, y), off the conf-pin's own transform.

    A marker's <circle> sits at the origin of a translated <g> now — no cx/cy
    of its own (see figures._conf_marker) — so the position a reader sees
    comes from the group's transform="translate(x y)", not a shape attribute.
    """
    m = re.search(r'transform="translate\((-?[\d.]+) (-?[\d.]+)\)"', block)
    return (float(m.group(1)), float(m.group(2))) if m else (None, None)


# Hop 1: figures.conference_map's own projection. A record is handed in
# already as (record, lon, lat) — conference_map's documented argument
# order — and the drawn marker must come back at the (lon, lat) it was
# given, not the transpose of it.
sydney_conf = {"id": "conf:sydney", "title": "Sydney Coordinate-Order Test",
              "url": "https://sydney.example.org/",
              "extra": {"place": "Sydney, Australia",
                       "span": "1-5 September 2026"}}
svg = figures.conference_map([(sydney_conf, SYDNEY_LON, SYDNEY_LAT)])
block = _pin_block(svg, "conf:sydney")
check("conference_map draws the marker svg carries a matching conf-pin block",
      bool(block), svg[:200])

lat_attr = _num(r'data-lat="(-?[\d.]+)"', block)
lon_attr = _num(r'data-lon="(-?[\d.]+)"', block)
check("the drawn marker's data-lat equals the (lon, lat) tuple's SECOND element",
      lat_attr is not None and abs(lat_attr - SYDNEY_LAT) < 1e-6,
      f"data-lat={lat_attr}")
check("the drawn marker's data-lon equals the (lon, lat) tuple's FIRST element",
      lon_attr is not None and abs(lon_attr - SYDNEY_LON) < 1e-6,
      f"data-lon={lon_attr}")

cx, cy = _xy(block)
equator_y = figures.wm.project(0.0, 0.0)[1]
centre_x = figures.wm.WIDTH / 2.0
check("a southern-hemisphere conference is drawn BELOW the equator line "
     "(larger y — a swapped lat/lon would place it far outside the frame "
     "instead, since 151.2 is not a valid latitude)",
      cy is not None and cy > equator_y,
      f"cy={cy}, equator_y={equator_y}")
check("an eastern-longitude conference is drawn EAST of the prime meridian "
     "(x > width/2 — a swapped lat/lon would put -33.87 in as a longitude "
     "and land WEST of it instead)",
      cx is not None and cx > centre_x,
      f"cx={cx}, centre_x={centre_x}")

# Hop 2: render.conferences()'s own `lon, lat = spot` unpacking of
# venue.locate_record's return value — the one line test_confmap.js cannot
# reach at all, because its fixture SVG already has numbers baked in and
# never runs venue.locate_record or render.py. venue.locate_record is
# monkeypatched (never touches the network — same insulation
# test_conferences.py uses for the identical reason) so the real
# render.conferences() -> figures.conference_map() path runs end to end,
# with a single Sydney-coordinate record standing in for whatever the
# cascade would actually have found.
sydney_rec = rec("Sydney Hop Test", "2026-09-01", "2026-09-05",
                 place="Sydney, Australia")
_orig_locate_record = venue.locate_record
venue.locate_record = lambda record, log: (SYDNEY_LON, SYDNEY_LAT)
try:
    render.conferences([sydney_rec], _Log(), stamp="test")
    hop_html = render.CONFERENCES_PAGE.read_text(encoding="utf-8")
finally:
    venue.locate_record = _orig_locate_record

hop_block = _pin_block(hop_html, "Sydney Hop Test")
check("render.conferences() draws a conf-pin for the mocked record",
      bool(hop_block), hop_html[:200])
hop_lat = _num(r'data-lat="(-?[\d.]+)"', hop_block)
hop_lon = _num(r'data-lon="(-?[\d.]+)"', hop_block)
check("through render.conferences()'s own lon,lat = spot unpacking, "
     "data-lat still matches locate_record's SECOND element",
      hop_lat is not None and abs(hop_lat - SYDNEY_LAT) < 1e-6,
      f"data-lat={hop_lat}")
check("through render.conferences()'s own lon,lat = spot unpacking, "
     "data-lon still matches locate_record's FIRST element",
      hop_lon is not None and abs(hop_lon - SYDNEY_LON) < 1e-6,
      f"data-lon={hop_lon}")
hop_cx, hop_cy = _xy(hop_block)
check("the same record, drawn via render.conferences(), still lands south "
     "of the equator line",
      hop_cy is not None and hop_cy > equator_y,
      f"cy={hop_cy}, equator_y={equator_y}")
check("the same record, drawn via render.conferences(), still lands east "
     "of the prime meridian",
      hop_cx is not None and hop_cx > centre_x,
      f"cx={hop_cx}, centre_x={centre_x}")


print()
if problems:
    print(f"  ! {len(problems)} of {checks} checks failed")
    sys.exit(1)
print(f"all {checks} checks pass — conference_timeline's date handling and "
     "render.conferences()'s caption arithmetic")
