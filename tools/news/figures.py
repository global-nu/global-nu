"""Illustrations for the news pages, drawn from the data the run already has.

Why drawn and not photographed: the site makes no request to an external host
at runtime, and a conference's own banner image is somebody else's to
republish. So a figure here is generated straight from the records that also
produce the text beside it — it cannot disagree with them, because there is
only one source.

Inline SVG, not a file under images-src/: inline markup inherits the page's
CSS custom properties, so a figure follows the theme toggle in both
directions the way an <img> never could, and build.py's image pipeline is
never involved.

Ported from ~/Documents/My Home Page - Claude/tools/news/figures.py, whose
`conference_timeline` draws the same shape from the same record fields
(`extra.opening`/`closing`/`acronym`/`place`/`upcoming`/`in_progress`, which
this site's fetchers already fill in identically — see conferences.py). Only
the styling changes here: that site paints with `--gold`/`--cyan`, tokens this
site does not have.

WHAT A TIMELINE BAR'S COLOUR MEANS, AND WHAT IT USED TO MEAN. It used to carry
three things at once: `--no` "ahead", `--io` "running right now",
`--text-mute` "concluded". It now carries ONE — how close the meeting's
subject is to this site's field, from tools/news/affinity.py, the same scale
the chips in the listing and the legend above the figure use. One meaning, one
colour, decided in one place.

Nothing was lost in the move. "Concluded" was ALREADY said by the .55 opacity
below, which is unchanged and applies to the name and the place as well; and
"under way" moved from the fill to the OUTLINE, a different channel, so it
cannot argue with the fill: a bar under way is visibly ringed whatever tier
colour it wears. The ring is `--text`, which tools/tests/test_theme.js already
measures against every background at the 4.5:1 body-text threshold —
comfortably past the 3:1 WCAG 1.4.11 asks of a graphical object like this.

"Today" stays `--accent`: it rules the axis, it is not a meeting, and it
belongs to the frame rather than to the scale.
"""

from __future__ import annotations

import datetime as _dt
import html
import logging

from . import affinity, photos
from . import worldmap as wm


def _e(text: str) -> str:
    return html.escape(str(text or ""), quote=True)


def conf_attrs(conf: dict) -> str:
    """The attributes confmap.js builds ONE conference's card from.

    The same names a map `<g class="conf-item">` carries (data-conf,
    data-name, data-dates, data-url, data-tier, data-tier-label), plus
    data-place, which on the map sits on the marker. The timeline's bars and
    the conference lists carry them, so a click on either opens the same card
    the map does — and one place decides what goes into it.

    The URL passes only if it is http(s): the card puts it in an href built in
    script, where a `javascript:` URL would run.
    """
    extra = conf.get("extra") or {}
    url = (conf.get("url") or "").strip()
    if not url.lower().startswith(("http://", "https://")):
        url = ""
    return (f' data-conf="{_e(conf.get("id", ""))}"'
            f' data-name="{_e(conf.get("title", ""))}"'
            f' data-dates="{_e(extra.get("span", ""))}"'
            f' data-place="{_e(extra.get("place", ""))}"'
            f' data-url="{_e(url)}"'
            f' data-tier="{_e(_tier_of(conf))}"'
            f' data-tier-label="{_e(_tier_label(conf))}"')


# --------------------------------------------------------------------------- #
# the conference timeline
# --------------------------------------------------------------------------- #
# Small on purpose: this sits above the two lists that are the point of the
# page, and a reader who scrolled here for "what's next" should not have to
# scroll past a tall figure to reach it.
#
# The figure is WIDER than the space it is given, and scrolls sideways inside
# it (.figure .timeline-scroll in site.css). That is the whole geometry here:
# a year squeezed into one screenful put every September meeting inside the
# same four pixels, and no amount of choosing which rows to draw fixes a
# scale that coarse. So the scale is fixed instead — VIEW units to the next
# MONTHS_VISIBLE months — and the drawing simply runs off the right edge for
# as long as the calendar does. What a reader sees without touching anything
# is the next four months, ruled every month; the rest of the year is one
# swipe away.
#
# Only the TIME axis is stretched, never the drawing as a whole. Rows, text
# and bar heights are in the same units they always were and render at the
# same px; what changed is that four months now take 875 units instead of a
# whole 520-unit figure. The distinction matters: making the svg itself wider
# on screen (a percentage width, say, so a card of any size shows exactly four
# months) scales the type and the row pitch with it, and a 14-row strip on a
# 1064px card came back 666px tall — the full-screen figure this page has
# fought twice already. A fixed unit scale cannot do that: the figure is
# ~390px tall on every screen, and a wider card simply shows more calendar.
#
# 875 units at UNIT_PX puts four months in ~1050px, which is about the card
# width on a 1280px screen. A narrower card therefore shows less than four
# months rather than shrinking the type to fit — the same trade .table-scroll
# makes, and the reason the drawing scrolls at all.
ROW = 20
PAD_TOP = 26
PAD_BOTTOM = 20
VIEW = 875             # viewBox units to MONTHS_VISIBLE months
MONTHS_VISIBLE = 4
LEAD_DAYS = 5          # air to the left of today, so the TODAY label fits
UNIT_PX = 1.2          # px per viewBox unit — constant, whatever the card


def _date(value: str) -> _dt.date | None:
    try:
        return _dt.date.fromisoformat(value)
    except (ValueError, TypeError):
        return None


def _trim(text: str, limit: int) -> str:
    """Cut on a word boundary — 'Santa Barbara, United Stat' reads as a bug."""
    text = (text or "").strip()
    if len(text) <= limit:
        return text
    cut = text[:limit].rsplit(" ", 1)[0].rstrip(" ,;")
    return (cut or text[:limit]) + "…"


def _short(conf: dict, limit: int = 20) -> str:
    """The acronym if a source gave one, otherwise a trimmed title."""
    extra = conf.get("extra", {})
    return _trim(extra.get("acronym") or conf.get("title", ""), limit)


def _plus_year(d: _dt.date) -> _dt.date:
    """The same calendar day a year on — 29 Feb lands on 28 Feb."""
    try:
        return d.replace(year=d.year + 1)
    except ValueError:
        return d.replace(year=d.year + 1, day=28)


def _plus_months(d: _dt.date, months: int) -> _dt.date:
    """`d` shifted by whole months, clamped to the end of a shorter month."""
    total = d.month - 1 + months
    year, month = d.year + total // 12, total % 12 + 1
    day = min(d.day, [31, 29 if year % 4 == 0 and (year % 100 or not year % 400)
                      else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][month - 1])
    return _dt.date(year, month, day)


def _text_w(text: str, size: float) -> float:
    """Roughly how wide `text` will set, in viewBox units.

    Only ever used to decide whether a label has room to its right, where
    being a few units out costs nothing — the alternative is measuring text
    the build cannot measure, since the font is the reader's own.
    """
    return len(text) * size * 0.52


def _parse(rows: list[dict]) -> tuple[list[tuple[dict, _dt.date, _dt.date]], int]:
    """(conference, start, end) per record, plus a count of the unusable ones."""
    entries, dropped = [], 0
    for c in rows:
        extra = c.get("extra", {})
        start = _date(extra.get("opening", ""))
        if start is None:
            dropped += 1
            continue
        end = _date(extra.get("closing", "")) or start
        if end < start:
            end = start
        entries.append((c, start, end))
    return entries, dropped


def _spread(entries: list[tuple[dict, _dt.date, _dt.date]], limit: int,
            today: _dt.date, horizon: _dt.date
            ) -> list[tuple[dict, _dt.date, _dt.date]]:
    """At most `limit` entries, chosen to cover today..horizon rather than
    just its first weeks.

    The window is cut into `limit` equal slots and each slot offers up its
    soonest meeting; slots nobody is meeting in give their row back, and the
    rows left over go to the soonest meetings not already taken. So a quiet
    spring costs the figure nothing, and a crowded September still shows more
    than one September meeting — while a reader who scans the rows top to
    bottom is looking at the whole year rather than at four weeks of it.

    What this deliberately is not: a claim to completeness. Fourteen rows out
    of thirty-five upcoming meetings never was one, and the caption
    render.conferences writes beside the figure says which fourteen these are.
    Entries are returned in the input's order (soonest-first), never resorted.
    """
    if len(entries) <= limit:
        return entries
    span = max((horizon - today).days, 1)
    slot = span / limit
    picked: list[int] = []
    taken: set[int] = set()
    seen_slots: set[int] = set()
    for i, (_c, start, _e) in enumerate(entries):
        # Anything already begun, and anything past the horizon, belongs to
        # the nearest slot rather than to no slot at all: the axis still draws
        # it, so the selection must still be able to reach it.
        k = min(max(int((start - today).days / slot), 0), limit - 1)
        if k not in seen_slots:
            seen_slots.add(k)
            picked.append(i)
            taken.add(i)
    for i in range(len(entries)):        # soonest-first, by construction
        if len(picked) >= limit:
            break
        if i not in taken:
            picked.append(i)
            taken.add(i)
    return [entries[i] for i in sorted(picked[:limit])]


def _label(c: dict, x1: float, w: float, width: float
           ) -> tuple[str, str, str, float, tuple[float, float]]:
    """Name, place, text anchor, text x and the horizontal extent of the bar
    together with its label."""
    name = _short(c, 30)
    place = _trim(c.get("extra", {}).get("place", ""), 24)
    room = _text_w(name, 10.5) + (_text_w(place, 9) + 6 if place else 0)
    if x1 + w + 8 + room <= width:
        return name, place, "start", x1 + w + 8, (x1, x1 + w + 8 + room)
    # No room to the right (a meeting at the very end of the span): the label
    # reads back towards the bar instead of off the edge.
    return name, place, "end", x1 - 8, (x1 - 8 - room, x1 + w)


def _pack(extents: list[tuple[float, float]], gap: float = 14) -> list[int]:
    """A row for each extent: the first one where it overlaps nothing.

    One row per meeting made a figure as tall as the list is long, and left
    most of every screenful empty: the bars run down a diagonal. Meetings
    months apart can share a row.
    """
    rows: list[list[tuple[float, float]]] = []
    out = []
    for a, b in extents:
        for i, row in enumerate(rows):
            if all(b + gap <= lo or a >= hi + gap for lo, hi in row):
                break
        else:
            i = len(rows)
            rows.append([])
        rows[i].append((a, b))
        out.append(i)
    return out


def conference_timeline(upcoming: list[dict], recent: list[dict],
                        today: _dt.date | None = None,
                        max_rows: int = 14,
                        log: logging.Logger | None = None) -> str:
    """A Gantt-style strip: one bar per conference, with a line for today.

    Reading a list of date ranges is work; seeing which one is next, which is
    running and which has just finished is immediate. That is the whole point
    of putting it here, above the lists that spell the same thing out in text.

    `upcoming` and `recent` are expected pre-sorted the way conferences.py
    already sorts them for the page: soonest-first and most-recent-first
    respectively. Rows fill from `upcoming` first — the meetings a reader can
    still act on — and only the room `upcoming` leaves goes to `recent`. With
    more upcoming meetings than `max_rows`, `recent` gets none at all; that is
    the correct trade, not an accident of the slicing, because a meeting
    already over is the one thing on this page nobody needs to plan around.

    Which `max_rows` of the upcoming ones is _spread's job, not a plain
    head-slice: the axis now always runs a year forward, and the soonest
    fourteen meetings are routinely all inside one month, which drew fourteen
    bars stacked in the leftmost 4% of the plot with eleven empty months
    beside them. Picking across the window instead makes every row's position
    carry information.
    """
    today = today or _dt.date.today()
    up, dropped = _parse(upcoming)
    rec, dropped_rec = _parse(recent)
    dropped += dropped_rec
    if dropped and log is not None:
        # A missing/unparseable extra.opening is a fetcher-side date
        # regression, not an expected shape — the record still appears in the
        # text lists below (they don't need a parsed date), so this figure is
        # the only place it would otherwise vanish silently. Aggregated, one
        # line, same level fetch_nu_unbound.fetch() already uses for the
        # identical situation ("N dropped for an unreadable date").
        log.info("conference timeline: %d of %d record(s) dropped for a "
                 "missing/unreadable opening date",
                 dropped, len(upcoming) + len(recent))

    entries = _spread(up, max_rows, today, _plus_year(today))
    entries = entries + rec[:max(0, max_rows - len(entries))]
    if not entries:
        return ""

    lo = min(s for _, s, _ in entries)
    hi = max(e for _, _, e in entries)
    lo = min(lo, today)
    # Always a full year of runway to the right of today, whether or not any
    # meeting is scheduled that far out. A window that stops at the last known
    # conference silently rescales every time a fetcher adds or drops a distant
    # entry, so the same bar sits in a different place from one day to the
    # next; a fixed horizon makes "how far off is this" mean the same thing on
    # every rebuild, and leaves visible empty space where nothing is announced
    # yet — which is itself the honest reading of the calendar.
    hi = max(hi, _plus_year(today))
    lo -= _dt.timedelta(days=LEAD_DAYS)
    hi += _dt.timedelta(days=LEAD_DAYS)

    # The scale is set by the visible window, not by the total span: VIEW
    # units carry the next MONTHS_VISIBLE months, and the drawing is however
    # many units wide the rest of the calendar needs. This is what stops a
    # busy September from collapsing — adding a meeting in 2027 lengthens the
    # figure now, it does not shrink the bars already drawn.
    per_day = VIEW / max((_plus_months(today, MONTHS_VISIBLE) - today).days, 1)
    width = round((hi - lo).days * per_day)

    def x_of(d: _dt.date) -> float:
        return (d - lo).days * per_day

    # A one-day meeting still needs a mark, hence the 4 units.
    spans = [(x_of(s), max(x_of(e) - x_of(s), 4.0)) for _, s, e in entries]
    labels = [_label(c, x1, w, width)
              for (c, _s, _e2), (x1, w) in zip(entries, spans)]
    rows = _pack([lab[4] for lab in labels])
    height = PAD_TOP + ROW * (max(rows) + 1) + PAD_BOTTOM

    parts = [
        # The width/height attributes ARE the size this figure renders at: the
        # CSS hands it back its intrinsic size instead of stretching it to the
        # card (see .figure .timeline-scroll svg in site.css), because a
        # drawing scaled to fit cannot scroll, and fitting is precisely what
        # this one must not do.
        f'<svg viewBox="0 0 {width} {height}" '
        f'role="img" width="{width * UNIT_PX:.0f}" height="{height * UNIT_PX:.0f}" '
        f'aria-label="Timeline of upcoming and recently concluded neutrino '
        f'conferences, scrollable sideways from today to a year ahead" '
        f'xmlns="http://www.w3.org/2000/svg">',
        '<title>Conference timeline</title>',
    ]

    # Month gridlines, labelled at the top. One a month is legible again now
    # that a month is ~128 units wide rather than ~30: the two-monthly step
    # this figure briefly used was a symptom of the squashed scale, not
    # something worth keeping once the scale stopped squashing.
    def month_label(x: float, month: _dt.date) -> str:
        label = month.strftime("%b")
        if month.month == 1:
            # The drawing spans more than a year, so a bare "Jan" would not
            # say which January: the year rides along on that one label.
            label += month.strftime(" '%y")
        return (f'<text x="{x:.1f}" y="{PAD_TOP - 15}" '
                f'style="fill:var(--text-mute);font-size:9.5px;'
                f'font-family:var(--display,sans-serif)">{_e(label)}</text>')

    # The window opens a few days into a month, so that month's own gridline
    # is behind the left edge and the first thing a reader sees would be an
    # unnamed stretch of calendar ending at a line labelled "Oct". Its name
    # goes at the edge instead, gridline or no gridline.
    if lo.day != 1:
        parts.append(month_label(2, lo))

    month = _dt.date(lo.year, lo.month, 1)
    while month <= hi:
        if month >= lo:
            x = x_of(month)
            parts.append(
                f'<line x1="{x:.1f}" y1="{PAD_TOP - 12}" x2="{x:.1f}" '
                f'y2="{height - PAD_BOTTOM + 5}" '
                f'style="stroke:var(--line);stroke-width:1"/>')
            parts.append(month_label(x + 3, month))
        month = _dt.date(month.year + (month.month == 12),
                         month.month % 12 + 1, 1)

    # Today.
    tx = x_of(today)
    parts.append(
        f'<line x1="{tx:.1f}" y1="{PAD_TOP - 18}" x2="{tx:.1f}" '
        f'y2="{height - PAD_BOTTOM + 5}" '
        f'style="stroke:var(--accent);stroke-width:1.5;stroke-dasharray:3 3"/>')
    parts.append(
        f'<text x="{tx:.1f}" y="{height - PAD_BOTTOM + 17}" text-anchor="middle" '
        f'style="fill:var(--accent);font-size:9px;letter-spacing:.08em;'
        f'font-family:var(--display,sans-serif)">TODAY</text>')

    for i, (c, start, end) in enumerate(entries):
        y = PAD_TOP + rows[i] * ROW
        extra = c.get("extra", {})
        ahead = bool(extra.get("upcoming"))
        running = bool(extra.get("in_progress"))
        # The FILL carries the subject affinity, the same scale as the chips
        # in the listing and the legend above — see the module docstring for
        # why the fill stopped carrying the tense and what carries it instead.
        # An untagged record (nothing ran affinity.tag over it) falls back to
        # the `unknown` grey rather than to a tier it did not earn.
        aff = extra.get("affinity") or {}
        tier = aff.get("tier") or "unknown"
        colour = affinity.TIER_COLOUR.get(tier, affinity.TIER_COLOUR["unknown"])
        x1, w = spans[i]
        opacity = "1" if ahead else ".55"
        ring = ";stroke:var(--text);stroke-width:2" if running else ""
        # The tooltip names the tier and the signal that decided it: the
        # colour is never an assertion with no explanation within reach.
        state = " · under way" if running else ("" if ahead else " · concluded")
        tail = ((f" — {aff['label']}" if aff.get("label") else "")
                + (f" ({aff['why']})" if aff.get("why") else ""))

        # The bar and its label sit in one <g class="conf-bar"> carrying the
        # card's data (conf_attrs): a click on either opens the same card the
        # map does (confmap.js, wireRows).
        parts.append(f'<g class="conf-bar"{conf_attrs(c)}>')
        parts.append(
            f'<rect x="{x1:.1f}" y="{y + 4}" width="{w:.1f}" height="10" rx="5" '
            f'style="fill:{colour};opacity:{opacity}{ring}"><title>'
            f'{_e(_short(c, 40))}: {start.isoformat()} → {end.isoformat()}'
            f'{_e(state)}{_e(tail)}</title></rect>')

        # The name travels WITH the bar, rather than sitting in a fixed column
        # down the left. In a drawing that scrolls, that column is the first
        # thing to leave the screen — a reader who swipes to next spring would
        # be looking at unlabelled bars — and it was never legible for long
        # names anyway: at 122 units it clipped "CZ+SK HEP Workshop" to
        # "Z+SK HEP Workshop". Beside the bar there is as much room as the
        # calendar leaves.
        name, place, anchor, text_x, _extent = labels[i]
        label = (f'<tspan style="fill:var(--text-soft);font-size:10.5px">'
                 f'{_e(name)}</tspan>')
        if place:
            label += (f'<tspan dx="6" style="fill:var(--text-mute);'
                      f'font-size:9px">{_e(place)}</tspan>')
        parts.append(
            f'<text x="{text_x:.1f}" y="{y + 12.5}" text-anchor="{anchor}" '
            f'style="opacity:{opacity};font-family:var(--body,sans-serif)">'
            f'{label}</text>')
        parts.append('</g>')

    parts.append("</svg>")
    return "\n".join(parts)


# --------------------------------------------------------------------------- #
# the conference map
# --------------------------------------------------------------------------- #
# Cropped rather than compressed. In an equirectangular projection Antarctica
# smears into a band the width of the world, and the empty Arctic wasted a
# third of the height; no conference has ever been held in either. Cropping
# them away still leaves a taller frame than the old scale(1,.5) squash did —
# 280 units against 162, since .figure svg{height:auto} sizes the card by
# this viewBox's own aspect ratio — a real ~73% more vertical space on the
# page. That is the accepted cost of undistorted shapes, paid deliberately,
# not a trade this crop avoids.
MAP_TOP_LAT = 82.0
MAP_BOTTOM_LAT = -58.0

# Venues are grouped by IDENTICAL position, to this many decimal places of a
# degree — about 1 km, far below anything the map can draw, so in practice
# this means "the same geocoded city". Deliberately not a distance merge:
# a marker asserts a place (its <title>, its data-place, the hover heading,
# the Google Maps link, the photograph and its alt text all come from its
# first conference), so anything folded into it must genuinely BE there.
MAP_KEY_DP = 2


def _map_title(name: str, place: str, dates: str) -> str:
    title = f"{name} — {place}" if place else name
    return f"{title} · {dates}" if dates else title


def _photo_city(conf: dict) -> tuple[str, str] | None:
    """The (city, ISO2 country code) to ask photos.for_city for, or None
    when the record does not carry enough structure to ask cleanly.

    Only `extra.city` and `extra.country_code` are trusted — both are
    already-parsed fields a fetcher set (fetch_inspire.py, fetch_nu_unbound.py
    — see conferences.py), never derived here by splitting `extra.place` or
    `extra.address` on a comma. Guessing a city out of an address string
    risks exactly the "venue, not city" mistake this whole feature exists to
    avoid — Indico's own address field can read "Sede Afundación, Cantón
    Grande 8, A Coruña, 15003, Spain", and a naive split would hand Commons
    "Sede Afundación" to search on, not "A Coruña". Indico never sets
    extra.city/country_code (see fetch_indico.py), so its records simply get
    no photo — no photo beats a wrong one, same as everywhere else here.
    """
    extra = conf.get("extra") or {}
    city = (extra.get("city") or "").strip()
    code = (extra.get("country_code") or "").strip().upper()
    if city and len(code) == 2:
        return city, code
    return None


def _lookup_photo(conf: dict, log: logging.Logger) -> dict | None:
    city_code = _photo_city(conf)
    if not city_code:
        return None
    return photos.for_city(city_code[0], city_code[1], log)


# ONE COLOUR SCALE ON THE PAGE, and it is topical affinity.
#
# Until 12 September 2026 the map painted its dots by SCOPE — which block of
# the Conferences section a meeting came from: the neutrino calendar
# (var(--no)) or the general particle-physics one (var(--accent-2)) — while
# the timeline immediately above it already coloured by affinity. Antonio
# asked for the map to answer the same question as everything else around it,
# so a reader meets one scale instead of two.
#
# What is lost: scope is no longer carried by colour. It has not left the
# page — the general meetings are listed under their own heading, which is
# where that fact reads better than it ever read from a violet dot.
#
# `_marker_scope` and the two inline scope->colour literals went with this
# change; nothing else read them. The --dec-4 note that used to live on the
# marker's colour line went too: the tier tokens come from
# affinity.TIER_COLOUR now, and that module's own docstring already records
# why --dec-4 is not among them.


def _tier_of(conf: dict) -> str:
    """A record's affinity tier, `unknown` when it has not been tagged.

    Tagging is pipeline.py's job (`affinity.tag(events, cfg)`), so in a real
    run every record reaching this module already carries one. The fallback
    is for a caller that draws the map from raw records — a test, a script:
    a declared grey dot beats a colour picked at random.
    """
    return ((conf.get("extra") or {}).get("affinity") or {}).get("tier") or "unknown"


def _tier_label(conf: dict) -> str:
    """The tier's label as the RECORD carries it, not as this module guesses.

    `affinity.tag` writes the label produced by `affinity.scheme_from(cfg)`,
    so if config.yaml ever grows an `affinity:` block with its own wording the
    map's legend follows it without this file knowing anything about it — and
    the map and the listing chips can never word one tier two ways, because
    they read the same field.
    """
    aff = (conf.get("extra") or {}).get("affinity") or {}
    return aff.get("label") or affinity.DEFAULT_LABELS.get(_tier_of(conf), "")


def _marker_tier(confs: list[dict]) -> str:
    """A marker's tier: the STRONGEST (closest) one present at that venue.

    A marker holds every conference at one coordinate, and those can sit in
    different tiers. It takes the closest rather than the first, because the
    question a reader asks the map is "is there anything here for me?", and at
    a city hosting one neutrino conference and one QCD workshop the answer is
    yes. Taking the first — which is what `_marker_scope` did, and said so —
    made the colour depend on list order.

    The cost is that one colour stands for several subjects, so the marker's
    <title> and the hover card name the tier of EVERY meeting rather than
    letting the dot speak for all of them.
    """
    tiers = {_tier_of(c) for c in confs}
    for tier in affinity.TIERS:              # closest first
        if tier in tiers:
            return tier
    return "unknown"


def _conf_marker(confs: list[dict], lon: float, lat: float,
                 x: float, y: float, photo: dict | None = None) -> str:
    """One <g class="conf-pin"> for a venue, holding every conference at it.

    A marker used to be one conference, and a city with two fanned them into
    two dots a few units apart. It is now one dot with the count on it — what
    makes the home page's map legible across a crowded Europe — so the
    conferences have to live inside it. `map.js` already does exactly this
    with `.map-exp` children inside one experiment pin; this follows that
    pattern rather than inventing a second one.

    Each `<g class="conf-item">` draws nothing. It carries one conference's
    name, dates and URL for confmap.js to read, on hover and on click.

    data-lat/data-lon are the venue's REAL coordinates: confmap.js builds the
    Google Maps link from them, and a link is only as honest as the numbers
    that produced it.

    `photo`, when given, is the dict photos.for_city returns — file, page,
    author, licence, licence_url — carried as five data-photo* attributes so
    confmap.js can render the image and its full credit without a second
    lookup. It sits on the marker, not on a conference, because it is a
    photograph of the CITY: photos.for_city caches by city, and every
    conference here shares one.
    """
    first = confs[0]
    extra = first.get("extra") or {}
    place = extra.get("place") or extra.get("city") or ""
    city = extra.get("city") or place
    n = len(confs)
    r = 3.2 + 1.5 * min(n - 1, 4)
    colour = affinity.TIER_COLOUR.get(_marker_tier(confs),
                                      affinity.TIER_COLOUR["unknown"])

    # The <title> names EVERY meeting's own tier, not the marker's: it is the
    # only reading available without a pointer (and to a screen reader), and a
    # mixed venue has to be able to say it holds more than one subject even
    # though its dot shows one colour.
    title = "; ".join(
        _map_title(c.get("title", ""), place,
                   (c.get("extra") or {}).get("span", ""))
        + (f" [{_tier_label(c)}]" if _tier_label(c) else "")
        for c in confs)

    attrs = (
        f' data-place="{_e(place)}"'
        f' data-lat="{lat:.4f}"'
        f' data-lon="{lon:.4f}"'
    )
    if photo:
        attrs += (
            f' data-photo="{_e(photo["file"])}"'
            f' data-photo-author="{_e(photo["author"])}"'
            f' data-photo-licence="{_e(photo["licence"])}"'
            f' data-photo-licence-url="{_e(photo.get("licence_url") or "")}"'
            f' data-photo-page="{_e(photo["page"])}"'
        )

    # data-tier / data-tier-label: confmap.js chips each meeting in the hover
    # card separately, so a venue whose dot is blue because ONE of its three
    # meetings is `core` does not silently present the other two as core too.
    items = "".join(
        f'<g class="conf-item" data-conf="{_e(c.get("id", ""))}"'
        f' data-name="{_e(c.get("title", ""))}"'
        f' data-dates="{_e((c.get("extra") or {}).get("span", ""))}"'
        f' data-tier="{_e(_tier_of(c))}"'
        f' data-tier-label="{_e(_tier_label(c))}"'
        f' data-url="{_e(c.get("url", ""))}"></g>'
        for c in confs)

    # The shapes sit at the origin inside a translated group, and data-fixed
    # holds the anchor: svgzoom.js counter-scales every [data-fixed] group so
    # a dot keeps its on-screen size as the map is zoomed, and a crowd comes
    # apart instead of growing into one blob.
    #
    # No tabindex here, deliberately: a marker only DOES anything once
    # confmap.js has wired its click and Enter handlers, and confmap.js sets
    # role="button" and tabindex="0" together at that moment. Marking it
    # focusable in the static markup would hand a keyboard user, on a page
    # whose JS never ran, a tab stop that answers no key — focusable but not
    # operable, which is worse than not being a stop at all. The <title> is
    # still read out either way.
    count = (f'<text y="2.4" text-anchor="middle" '
             f'style="fill:var(--on-accent);font-size:6px;font-weight:700;'
             f'font-family:var(--display,sans-serif)">{n}</text>'
             if n > 1 else "")

    return (
        f'<g class="conf-pin"{attrs} data-fixed="{x:.1f} {y:.1f}" '
        f'transform="translate({x:.1f} {y:.1f})">'
        f'<title>{_e(title)}</title>'
        f'<circle r="{r:.1f}" fill="{colour}" stroke="var(--bg)" '
        f'stroke-width="1.1" paint-order="stroke"/>'
        f'{count}'
        f'<text y="{-r - 3:.1f}" text-anchor="middle" class="map-name" '
        f'style="fill:var(--text-mute);font-size:8px;'
        f'font-family:var(--body,sans-serif)">{_e(_trim(city, 18))}</text>'
        f'{items}</g>'
    )


def conference_map(located: list[tuple[dict, float, float]],
                   log: logging.Logger | None = None) -> str:
    """A world map of upcoming conferences, one dot per venue.

    `located` holds only conferences the caller already ran through
    venue.locate_record — recently-concluded conferences and ones the cascade
    could not place are never passed in, per the spec ("a dot in roughly the
    right country is worse than no dot"); this function draws exactly what it
    is given and invents nothing.

    Each element is (record, lon, lat) — the same (lon, lat) order
    venue.locate_record and worldmap.project both use, LONGITUDE FIRST.
    Getting this order backwards would put every conference in the wrong
    hemisphere while still producing a map that looks plausible at a glance —
    the worst kind of wrong for a public scientific page — so callers and
    tests should assert the order explicitly rather than trust a reading of
    it.

    Every marker is also offered a photograph of its city, via
    photos.for_city (see _photo_city/_lookup_photo above) — `log` is passed
    through for that lookup's own reporting and defaults to this module's
    own logger so an existing caller (render.conferences()) need not change
    to keep working.
    """
    if not located:
        return ""
    log = log or logging.getLogger(__name__)

    # Step 1: project, and group by identical coordinate — the same
    # (round(lon, 2), round(lat, 2)) tally the home page's map uses.
    #
    # NOT geocluster.cluster_by_distance, which this function briefly used
    # and which is right for make_map.py's experiments map, where a merged
    # pin is only a drawing convenience and claims to be no particular
    # place. Here a marker speaks for a venue: its place, its city label,
    # its coordinates, its Google Maps link and its city photograph are all
    # taken from the first conference in the group and asserted for all of
    # them. Single-linkage over a few degrees put Otranto and Corfu, Milano
    # and L'Aquila, Amsterdam and Leiden in one "cluster" and then told the
    # reader the second was the first. Identity cannot do that.
    #
    # Two consequences, accepted: genuinely nearby cities are two dots
    # again and may overlap at rest — that is what the zoom is for, and
    # what the home page's map has always lived with; and the count badges
    # fall, because a badge now counts conferences at one venue and nothing
    # else.
    points = [(conf, lon, lat, wm.project(lon, lat)) for conf, lon, lat in located]
    venues: dict[tuple[float, float], list[int]] = {}
    for i, (_, lon, lat, _xy) in enumerate(points):
        venues.setdefault((round(lon, MAP_KEY_DP), round(lat, MAP_KEY_DP)),
                          []).append(i)

    top = wm.project(0.0, MAP_TOP_LAT)[1]
    bottom = wm.project(0.0, MAP_BOTTOM_LAT)[1]
    height = bottom - top

    parts = [
        f'<svg data-zoomable="1" viewBox="0 {top:.0f} {wm.WIDTH:.0f} '
        f'{height:.0f}" role="img" '
        'aria-label="World map of upcoming neutrino conferences" '
        'xmlns="http://www.w3.org/2000/svg">',
        "<title>Where the upcoming conferences are</title>",
        f'<path d="{wm.LAND_PATH}" fill="var(--surface-2)" '
        'stroke="var(--line-strong)" stroke-width="0.6" '
        'vector-effect="non-scaling-stroke"/>',
    ]

    # Step 2: draw one marker per venue. A venue with one conference is a
    # plain dot; a venue with several is one dot with the count on it,
    # instead of fanning them into separate ones.
    #
    # Sorted by size, smallest first, so the biggest dot is painted last and
    # a small neighbour is not hidden underneath it; then by coordinate key,
    # so the byte order of the output never depends on dict iteration order
    # among same-sized venues (the daily refresh commits this file, and a
    # reshuffle would show up as noise in the diff).
    #
    # `present` is built here, from each venue's OWN marker tier — the one the
    # dot is actually painted with — rather than from every raw point
    # afterwards: a mixed venue draws ONE dot in ONE colour, so a legend built
    # from every point's tier could list a colour that never appears on the
    # map, which is the "a key to something the reader cannot see is noise"
    # rule failing on exactly that case. Asking `_marker_tier` here, the same
    # call `_conf_marker` makes, keeps the key and the dots in agreement by
    # construction instead of by afterwards comparing colour strings.
    present: set[str] = set()
    # tier -> the wording the records themselves carry for it. See _tier_label.
    labels: dict[str, str] = {}
    for key in sorted(venues, key=lambda k: (len(venues[k]), k)):
        members = venues[key]
        confs = [points[i][0] for i in members]
        # Position, coordinates, place and photograph all come from the same
        # first conference — everything the marker asserts is true of every
        # member because they are all at this one point.
        _, lon, lat, (x, y) = points[members[0]]
        tier = _marker_tier(confs)
        present.add(tier)
        # The label has to come from a record that really carries THIS tier:
        # confs[0] may be the adjacent meeting at a venue whose dot is core.
        for c in confs:
            if _tier_of(c) == tier and _tier_label(c):
                labels.setdefault(tier, _tier_label(c))
                break
        parts.append(_conf_marker(confs, lon, lat, x, y,
                                  _lookup_photo(confs[0], log)))

    # A legend, worded exactly as render.py's `affinity_legend` above the
    # timeline, so the reader sees ONE scale and not two. The map keeps its
    # own copy rather than relying on that one because this figure is zoomable
    # and gets looked at on its own, with nothing else in view.
    #
    # Only tiers actually on the map are listed: a key to something the reader
    # cannot see is noise.
    #
    # AND IT WRAPS. The scope legend this replaced had two short labels and
    # always fitted on one line; the five tier labels are much longer
    # ("Astroparticle & underground" alone is 27 characters) and on a single
    # row they run off the right edge of the map. So entries are flowed into
    # rows anchored to the BOTTOM: the last row sits where the single row used
    # to, and extra rows grow upward into the empty South Atlantic.
    # ~6 units per character at font-size 9 is an estimate, and deliberately a
    # generous one — it only decides where to break, so erring wide costs an
    # early wrap where erring narrow costs an overflow.
    CH = 6.0
    LEAD = "Closeness of the subject:"
    entries = [(tier, labels.get(tier) or affinity.DEFAULT_LABELS.get(tier, tier))
               for tier in affinity.TIERS if tier in present]
    right = wm.WIDTH - 12.0
    rows: list[list[tuple[str, str]]] = [[]]
    x = 12.0 + CH * len(LEAD) + 8.0
    for tier, label in entries:
        w = 15 + CH * len(label)
        if rows[-1] and x + w > right:
            rows.append([])
            x = 12.0
        rows[-1].append((tier, label))
        x += w

    ly0 = top + height - 8.0 - 12.0 * (len(rows) - 1)
    parts.append(
        f'<text x="12.0" y="{ly0:.1f}" style="fill:var(--text-mute);'
        f'font-size:9px;font-weight:600;'
        f'font-family:var(--body,sans-serif)">{LEAD}</text>')
    for ri, row in enumerate(rows):
        ly = ly0 + 12.0 * ri
        lx = (12.0 + CH * len(LEAD) + 8.0) if ri == 0 else 12.0
        for tier, label in row:
            parts.append(f'<circle cx="{lx + 4:.1f}" cy="{ly - 3:.1f}" r="4" '
                         f'fill="{affinity.TIER_COLOUR[tier]}"/>')
            parts.append(
                f'<text x="{lx + 13:.1f}" y="{ly:.1f}" style="fill:var(--text-mute);'
                f'font-size:9px;font-family:var(--body,sans-serif)">'
                f'{_e(label)}</text>')
            lx += 15 + CH * len(label)

    parts.append("</svg>")
    return "\n".join(parts)
