#!/usr/bin/env python3
"""The analysis views of release 2026.a: what the results page and the home
page show beyond the tables.

    python3 tools/make_analysis.py      (also run by build.py on every build)

Writes, from the release's own files and nothing typed here:

  site-src/data/figures/ordering-paths.svg    Table III as four trajectories
  site-src/data/figures/ordering-combos.svg   NO preference for every
                                              combination of JUNO, Accel, Atmos
  site-src/data/figures/ordering-home.html    the same, five rows, for the home
  site-src/data/figures/quick-results.html    all-data table (Table II), with
                                              copy as LaTeX / Python / Mathematica
  site-src/release-2026a/profiles/profiles-1d.json
                                              the five 1D downloads, for the
                                              in-page profile explorer

Inputs:
  site-src/data/release-2026a.yaml            Table II (best fits and ranges)
  site-src/data/release-2026a/ordering-paths.yaml   Table III (the four paths)
  site-src/release-2026a/download/bari2026_1D_*.txt.gz   the 1D profiles

Checks, which stop the build if they fail: the Table III steps that are data
sets of this page equal the offsets in the headers of their 1D files; the
all-data best fits of Table II are where the ALL profiles have their minimum;
the CP-conservation figure is computed from the ALL profile of δ.
"""

from __future__ import annotations

import gzip
import html
import json
import math
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
REL = ROOT / "site-src" / "data" / "release-2026a.yaml"
PATHS = ROOT / "site-src" / "data" / "release-2026a" / "ordering-paths.yaml"
DOWNLOAD = ROOT / "site-src" / "release-2026a" / "download"
FIG = ROOT / "site-src" / "data" / "figures"
PROFILES_OUT = ROOT / "site-src" / "release-2026a" / "profiles" / "profiles-1d.json"
# The 2D explorer: one small file per data set and plane, loaded on demand.
PLANES_OUT = ROOT / "site-src" / "release-2026a" / "profiles" / "2d"
# Δχ² is stored as uint16 in units of 1e-3, capped: enough for every contour
# the explorer draws (at most 11.83 above the minimum of the favoured
# ordering, plus the ordering offset, 15.34 for all data).
CAP_2D = 60.0

# The five data sets of the page, in order; file stem, label, what was added.
SETS = [
    ("SolRea", "SolRea", "starting point"),
    ("SolRea_JUNO", "SolRea + JUNO", "+ JUNO"),
    ("SolRea_JUNO_ACdis", "SolRea + JUNO + ACdis", "+ ACdis"),
    ("SolRea_JUNO_AC", "SolRea + JUNO + AC", "+ ACapp"),
    ("ALL", "All data", "+ Atmos"),
]
# Components of each data set beyond SolRea, as in ordering-paths.yaml.
SET_PARTS = [set(), {"JUNO"}, {"JUNO", "ACdis"}, {"JUNO", "ACdis", "ACapp"},
             {"JUNO", "ACdis", "ACapp", "Atmos"}]

# Parameters in the order of Table II. key in release-2026a.yaml, name in the
# 1D files, symbol (HTML), unit factor of Table II, LaTeX, Python, Mathematica.
PARAMS = [
    ("dm2", "dm2_21", "&delta;m&sup2;", "10<sup>&minus;5</sup> eV&sup2;",
     r"\delta m^2/10^{-5}\,\mathrm{eV}^2", "dm2_1e-5eV2", "dm2"),
    ("sin2_th12", "sin2_th12", "sin&sup2;&theta;<sub>12</sub>", "10<sup>&minus;1</sup>",
     r"\sin^2\theta_{12}/10^{-1}", "sin2_th12_1e-1", "s12sq"),
    ("Dm2", "absDm2", "|&Delta;m&sup2;|", "10<sup>&minus;3</sup> eV&sup2;",
     r"|\Delta m^2|/10^{-3}\,\mathrm{eV}^2", "absDm2_1e-3eV2", "Dm2"),
    ("sin2_th13", "sin2_th13", "sin&sup2;&theta;<sub>13</sub>", "10<sup>&minus;2</sup>",
     r"\sin^2\theta_{13}/10^{-2}", "sin2_th13_1e-2", "s13sq"),
    ("sin2_th23", "sin2_th23", "sin&sup2;&theta;<sub>23</sub>", "10<sup>&minus;1</sup>",
     r"\sin^2\theta_{23}/10^{-1}", "sin2_th23_1e-1", "s23sq"),
    ("delta_pi", "delta_over_pi", "&delta;/&pi;", "",
     r"\delta/\pi", "delta_over_pi", "deltaOverPi"),
]
# Table II prints sin²θ in units of 10⁻¹/10⁻²; the files carry plain values.
FILE_SCALE = {"sin2_th12": 10.0, "sin2_th13": 100.0, "sin2_th23": 10.0}


def nsig(d: float) -> float:
    return math.copysign(math.sqrt(abs(d)), d)


def _put(path: Path, text: str) -> None:
    """Write only when the content changes (see make_release._put)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists() or path.read_text(encoding="utf-8") != text:
        path.write_text(text, encoding="utf-8")


# --------------------------------------------------------------------------- #
# 1D profiles
# --------------------------------------------------------------------------- #
def read_profile(stem: str) -> dict:
    path = DOWNLOAD / f"bari2026_1D_{stem}.txt.gz"
    text = gzip.open(path, "rt", encoding="utf-8").read()
    m = re.search(r"offset \(IO - NO\) = ([+-][\d.]+)", text)
    if not m:
        sys.exit(f"make_analysis: no offset in {path.name}")
    out = {"offset": float(m.group(1)), "params": {}}
    for line in text.splitlines():
        if line.startswith("#") or line.startswith("parameter") or not line.strip():
            continue
        name, x, _unit, dno, dio = line.split()
        p = out["params"].setdefault(name, {"x": [], "no": [], "io": []})
        p["x"].append(float(x))
        p["no"].append(float(dno))
        p["io"].append(float(dio))
    return out


def interp(xs: list[float], ys: list[float], x0: float) -> float:
    for i in range(len(xs) - 1):
        if xs[i] <= x0 <= xs[i + 1]:
            t = (x0 - xs[i]) / (xs[i + 1] - xs[i])
            return ys[i] + t * (ys[i + 1] - ys[i])
    raise ValueError(f"{x0} outside the grid")


def write_profiles(profiles: list[dict]) -> None:
    sets = []
    for (stem, label, added), prof in zip(SETS, profiles):
        params = {}
        for name, p in prof["params"].items():
            # NaN-free; 4 decimals in Δχ² are below anything a plot can show
            params[name] = {"x": [round(v, 7) for v in p["x"]],
                            "no": [round(v, 4) for v in p["no"]],
                            "io": [round(v, 4) for v in p["io"]]}
        sets.append({"id": stem, "label": label, "added": added,
                     "offset": prof["offset"], "params": params})
    doc = {
        "release": "2026.a",
        "source": "bari2026_1D_*.txt.gz of the release downloads",
        "baseline": "Dchi2 of each ordering from its own minimum; "
                    "offset = chi2min(IO) - chi2min(NO)",
        "licence": "CC BY 4.0",
        "sets": sets,
    }
    _put(PROFILES_OUT, json.dumps(doc, separators=(",", ":")) + "\n")


# --------------------------------------------------------------------------- #
# 2D planes
# --------------------------------------------------------------------------- #
def write_planes(profiles: list[dict]) -> None:
    import base64
    import struct
    index = {"release": "2026.a", "scale": 0.001, "cap": CAP_2D,
             "baseline": "Dchi2 of each ordering from its own minimum; "
                         "offset = chi2min(IO) - chi2min(NO), from the 1D files",
             "sets": []}
    for (stem, label, _a), prof in zip(SETS, profiles):
        path = DOWNLOAD / f"bari2026_2D_{stem}.txt.gz"
        text = gzip.open(path, "rt", encoding="utf-8").read()
        meta = {m[0]: (m[1], m[2]) for m in re.findall(
            r"^#\s+([a-z0-9_]+)\s+x = (\S+).*?y = (\S+)", text, re.M)}
        planes: dict[str, dict] = {}
        for line in text.splitlines():
            if line.startswith("#") or line.startswith("plane") or not line.strip():
                continue
            pl, x, y, dno, dio = line.split()
            d = planes.setdefault(pl, {"pts": {}})
            d["pts"][(float(x), float(y))] = (float(dno), float(dio))
        have = []
        for pl, d in planes.items():
            xs = sorted({k[0] for k in d["pts"]})
            ys = sorted({k[1] for k in d["pts"]})
            if len(xs) * len(ys) != len(d["pts"]):
                sys.exit(f"make_analysis: plane {pl} of {stem} is not a full grid")
            out = {}
            for col, k in (("no", 0), ("io", 1)):
                vals = []
                for y in ys:            # row-major: y outer, x inner
                    for x in xs:
                        v = d["pts"][(x, y)][k]
                        vals.append(int(round(min(max(v, 0.0), CAP_2D) * 1000)))
                out[col] = base64.b64encode(struct.pack(f"<{len(vals)}H", *vals)).decode()
            doc = {"set": stem, "plane": pl, "xvar": meta[pl][0], "yvar": meta[pl][1],
                   "offset": prof["offset"], "x": [round(v, 7) for v in xs],
                   "y": [round(v, 7) for v in ys], **out}
            _put(PLANES_OUT / stem / f"{pl}.json", json.dumps(doc, separators=(",", ":")) + "\n")
            have.append(pl)
        index["sets"].append({"id": stem, "label": label, "offset": prof["offset"],
                              "planes": sorted(have)})
    _put(PLANES_OUT / "index.json", json.dumps(index, separators=(",", ":")) + "\n")


# --------------------------------------------------------------------------- #
# Table III: four paths, and every combination of JUNO / Accel / Atmos
# --------------------------------------------------------------------------- #
def load_paths() -> tuple[list[list[tuple[str, frozenset, float, str]]], dict]:
    y = yaml.safe_load(PATHS.read_text(encoding="utf-8"))
    nodes = {frozenset(): (float(y["start_dchi2"]), y["start_dchi2"], float(y["start_nsigma"]))}
    paths = []
    for steps in y["paths"]:
        have: set[str] = set()
        row = [(y["start"], frozenset(), float(y["start_dchi2"]), y["start_dchi2"], float(y["start_nsigma"]))]
        for tag, val, ns in steps:
            # Nσ printed from the unrounded Δχ², which lies within ±0.005
            v0 = float(val)
            if not (min(nsig(v0 - 0.005), nsig(v0 + 0.005)) - 0.05
                    <= float(ns) <= max(nsig(v0 - 0.005), nsig(v0 + 0.005)) + 0.05):
                sys.exit(f"make_analysis: Table III Nσ {ns} does not go with Δχ² {val}")
            have.add(tag)
            key = frozenset(have)
            if key in nodes and abs(nodes[key][0] - float(val)) > 1e-9:
                sys.exit(f"make_analysis: {sorted(key)} has two values in Table III")
            nodes[key] = (float(val), val, float(ns))
            row.append((tag, key, float(val), val, float(ns)))
        paths.append(row)
    return paths, nodes


GROUPS = (("JUNO", {"JUNO"}), ("Accel", {"ACdis", "ACapp"}), ("Atmos", {"Atmos"}))
ALL = frozenset({"JUNO", "ACdis", "ACapp", "Atmos"})
# Rows of the combination chart: the groups left out of all data.
COMBOS = [
    ((), "All data"),
    (("Accel",), "without accelerators"),
    (("JUNO",), "without JUNO"),
    (("Atmos",), "without atmospherics"),
    (("JUNO", "Atmos"), "without JUNO and atmospherics"),
    (("Accel", "Atmos"), "without accelerators and atmospherics"),
    (("Accel", "JUNO"), "without accelerators and JUNO"),
    (("Accel", "JUNO", "Atmos"), "SolRea alone"),
]


def combos(nodes: dict) -> list[dict]:
    rows = []
    for out, label in COMBOS:
        parts = set(ALL)
        for g in out:
            parts -= dict(GROUPS)[g]
        val, printed, ns = nodes[frozenset(parts)]
        rows.append({"label": label, "out": out,
                     "has": [g for g, s in GROUPS if s <= parts],
                     "d": val, "printed": printed, "n": ns})
    return rows


def fmt_sigma(n: float) -> str:
    return f"{abs(n):.1f}&sigma;"


def svg_combos(rows: list[dict], compact: bool = False) -> str:
    """Horizontal bars of signed Nσ, with a dot matrix of the data included."""
    W, rowh, top = 720, 34, 46
    lab_w, dot_x0, dot_dx = 250 if not compact else 230, 0, 46
    dot_x0 = lab_w + 10
    bar_x0 = dot_x0 + 3 * dot_dx + 18
    bar_w = W - bar_x0 - 130
    lo, hi = (-1.0 if any(r["n"] < 0 for r in rows) else -0.2), 4.3
    sx = lambda v: bar_x0 + (v - lo) / (hi - lo) * bar_w  # noqa: E731
    H = top + rowh * len(rows) + 30
    o = [f'<svg class="anv-svg" viewBox="0 0 {W} {H}" role="img" '
         f'aria-labelledby="{"oh" if compact else "oc"}-t" '
         f'style="width:100%;height:auto;max-width:{W}px">',
         f'<title id="{"oh" if compact else "oc"}-t">Preference for normal ordering '
         f'(Nσ) with all data and with groups of data removed</title>']
    # column heads
    for i, (g, _s) in enumerate(GROUPS):
        o.append(f'<text x="{dot_x0 + i * dot_dx + dot_dx / 2:.0f}" y="{top - 14}" '
                 f'class="anv-h" text-anchor="middle">{g}</text>')
    o.append(f'<text x="{sx(0):.0f}" y="{top - 30}" class="anv-h" text-anchor="middle">'
             'IO &#8592; favoured &#8594; NO</text>')
    # grid
    for k in range(-1 if lo < 0 else 0, 5):
        if k == -1 and lo > -1:
            continue
        x = sx(k)
        cls = "anv-zero" if k == 0 else "anv-grid"
        o.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{top - 6}" '
                 f'y2="{top + rowh * len(rows)}" class="{cls}"/>')
        o.append(f'<text x="{x:.1f}" y="{top + rowh * len(rows) + 18}" class="anv-t" '
                 f'text-anchor="middle">{"IO " if k < 0 else ""}{abs(k)}&sigma;</text>')
    for r, row in enumerate(rows):
        y = top + r * rowh
        cy = y + rowh / 2
        strong = ' anv-strong' if not row["out"] else ''
        o.append(f'<text x="{lab_w}" y="{cy + 4:.1f}" class="anv-l{strong}" '
                 f'text-anchor="end">{html.escape(row["label"])}</text>')
        for i, (g, _s) in enumerate(GROUPS):
            on = g in row["has"]
            o.append(f'<circle cx="{dot_x0 + i * dot_dx + dot_dx / 2:.0f}" cy="{cy:.1f}" r="5.5" '
                     f'class="{"anv-on" if on else "anv-off"}"><title>{g}: '
                     f'{"included" if on else "left out"}</title></circle>')
        n = row["n"]
        x0, x1 = sorted((sx(0), sx(n)))
        cls = "anv-no" if n >= 0 else "anv-io"
        side = "NO" if n >= 0 else "IO"
        tip = (f'{html.escape(row["label"])}: Δχ²(IO−NO) = {row["printed"]}, '
               f'{side} favoured at {abs(n):.1f}σ')
        o.append(f'<g class="anv-row"><title>{tip}</title>'
                 f'<rect x="{x0:.1f}" y="{cy - 9:.1f}" width="{max(x1 - x0, 1.5):.1f}" '
                 f'height="18" rx="4" class="{cls}"/>'
                 f'<rect x="{bar_x0 - 4}" y="{y + 1}" width="{bar_w + 130}" height="{rowh - 2}" '
                 f'fill="transparent"/></g>')
        if abs(row["d"]) < 0.005:
            txt = "no preference"
        else:
            txt = f'{side} {fmt_sigma(n)}'
        tx = (x1 + 8) if n >= 0 else (x1 + 8)
        o.append(f'<text x="{tx:.1f}" y="{cy + 4:.1f}" class="anv-v">{txt}'
                 f'<tspan class="anv-t" dx="6">&Delta;&chi;&sup2; {row["printed"]}</tspan></text>')
    o.append("</svg>")
    return "".join(o)


def svg_combos_narrow(rows: list[dict]) -> str:
    """The same bars for a phone: each label on its own line above its bar, so
    the text keeps a readable size at 340px. The dot matrix is left out: the
    labels say the same thing."""
    W, rowh, top = 340, 46, 4
    x0, scale = 2, 46.0                    # 46 units per σ: 3.9σ leaves room for Δχ²
    H = top + rowh * len(rows) + 2
    o = [f'<svg class="anv-svg fig-narrow" viewBox="0 0 {W} {H}" role="img" '
         'aria-label="Preference for normal ordering (Nσ) with all data and with groups of '
         'data removed" style="width:100%;height:auto">']
    for r, row in enumerate(rows):
        y, n = top + r * rowh, row["n"]
        if n < 0:
            raise SystemExit("svg_combos_narrow draws NO preferences only")
        strong = "" if row["out"] else " anv-strong"
        w = max(n * scale, 1.5)
        o.append(f'<text x="{x0}" y="{y + 13}" class="anv-l{strong}">{html.escape(row["label"])}</text>'
                 f'<rect x="{x0}" y="{y + 20}" width="{w:.1f}" height="16" rx="4" class="anv-no"/>'
                 f'<text x="{x0 + w + 8:.1f}" y="{y + 32.5}" class="anv-v">NO {fmt_sigma(n)}'
                 f'<tspan class="anv-t" dx="6">&Delta;&chi;&sup2; {row["printed"]}</tspan></text>')
    o.append("</svg>")
    return "".join(o)


def svg_paths(paths) -> str:
    """Δχ²(IO−NO) after each step of the four paths of Table III."""
    W, H = 720, 360
    L, R, T, B = 56, 64, 18, 96
    pw, ph = W - L - R, H - T - B
    lo, hi = -2.0, 18.0
    sx = lambda i: L + i * pw / 4  # noqa: E731
    sy = lambda v: T + (hi - v) / (hi - lo) * ph  # noqa: E731
    o = [f'<svg class="anv-svg" viewBox="0 0 {W} {H}" role="img" aria-labelledby="op-t" '
         f'style="width:100%;height:auto;max-width:{W}px">',
         '<title id="op-t">Δχ²(IO−NO) after each data set is added, along the four '
         'paths of Table III</title>']
    for v in (0, 5, 10, 15):
        o.append(f'<line x1="{L}" x2="{L + pw}" y1="{sy(v):.1f}" y2="{sy(v):.1f}" '
                 f'class="{"anv-zero" if v == 0 else "anv-grid"}"/>'
                 f'<text x="{L - 8}" y="{sy(v) + 4:.1f}" class="anv-t" text-anchor="end">{v}</text>')
    for k in (1, 2, 3, 4):
        ya, yb = sy(k * k), sy(min((k + 1) ** 2, hi) if k < 4 else hi)
        o.append(f'<rect x="{L}" y="{yb:.1f}" width="{pw}" height="{ya - yb:.1f}" class="anv-zone" '
                 f'style="opacity:{0.03 + 0.025 * k:.3f}"/>')
    for k in (1, 2, 3, 4):
        y = sy(k * k)
        o.append(f'<line x1="{L}" x2="{L + pw}" y1="{y:.1f}" y2="{y:.1f}" class="anv-sig"/>'
                 f'<text x="{L + pw + 8}" y="{y + 4:.1f}" class="anv-t">{k}&sigma; NO</text>')
    o.append(f'<text x="{L + pw + 8}" y="{sy(-1) + 4:.1f}" class="anv-t">IO</text>')
    o.append(f'<text transform="translate(16 {T + ph / 2:.0f}) rotate(-90)" class="anv-h" '
             f'text-anchor="middle">&Delta;&chi;&sup2;(IO&minus;NO)</text>')
    for i in range(5):
        lab = "SolRea" if i == 0 else f"step {i}"
        o.append(f'<text x="{sx(i):.1f}" y="{T + ph + 18}" class="anv-t" '
                 f'text-anchor="middle">{lab}</text>')
    jit = (-4.5, -1.5, 1.5, 4.5)
    pcol = lambda p: f"var(--ds{(4, 3, 2, 5)[p]})"  # noqa: E731  blue, green, gold, ink
    for p, row in enumerate(paths):
        pts = [(sx(i) + (jit[p] if 0 < i < 4 else 0), sy(v)) for i, (_t, _k, v, _s, _n) in enumerate(row)]
        o.append(f'<g class="anv-path" data-path="{p + 1}">')
        o.append(f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" '
                 f'class="anv-line" style="stroke:{pcol(p)}"/>')
        for i, ((tag, _k, v, s, ns), (x, y)) in enumerate(zip(row, pts)):
            if i == 0:
                continue
            name = "all data" if i == 4 else f"+ {tag}"
            o.append(f'<g><title>Path {p + 1}, step {i} ({name}, + {tag}): Δχ² = {s}, '
                     f'{"NO" if v >= 0 else "IO"} at {abs(ns):.1f}σ</title>'
                     f'<circle cx="{x:.1f}" cy="{y:.1f}" r="12" fill="transparent"/>'
                     f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5.5" class="anv-pt" '
                     f'style="fill:{pcol(p)}"/></g>')
        o.append('</g>')
    o.append(f'<circle cx="{sx(0):.1f}" cy="{sy(0):.1f}" r="4.5" class="anv-pt anv-pt0"/>')
    # legend: each path's sequence, under the plot
    ly = T + ph + 42
    for p, row in enumerate(paths):
        col, rr = p % 2, p // 2
        x, y = L + col * (pw / 2 + 10), ly + rr * 22
        seq = " &#8594; ".join(f"+{t}" for t, *_ in row[1:])
        o.append(f'<g class="anv-leg" data-path="{p + 1}">'
                 f'<rect x="{x - 4}" y="{y - 15}" width="{pw / 2}" height="20" fill="transparent"/>'
                 f'<line x1="{x}" x2="{x + 22}" y1="{y - 4}" y2="{y - 4}" class="anv-line" '
                 f'style="stroke:{pcol(p)}"/>'
                 f'<circle cx="{x + 11}" cy="{y - 4}" r="4.5" class="anv-pt" style="fill:{pcol(p)}"/>'
                 f'<text x="{x + 30}" y="{y}" class="anv-t"><tspan class="anv-strong">'
                 f'Path {p + 1}</tspan> {seq}</text></g>')
    o.append("</svg>")
    return "".join(o)


def home_ordering(rows: list[dict]) -> str:
    by = {r["out"]: r for r in rows}
    s = lambda out: f'{abs(by[out]["n"]):.1f}&sigma;'  # noqa: E731
    return f"""<div class="home-ordering">
<div>
<h2>Where the preference for normal ordering comes from</h2>
<p>With all data, release 2026.a favours normal ordering at <b>{s(())}</b>. Most of it comes from JUNO and the atmospheric data <em>together</em>: without JUNO the preference drops to {s(("JUNO",))}, without the atmospheric data to {s(("Atmos",))}, without both to {s(("JUNO", "Atmos"))}. Without the accelerator data it is still {s(("Accel",))}.</p>
<p class="small muted">Every row includes SolRea (solar and reactor data). The bars are not contributions that add up: what a data set brings depends on what is already in the fit, since all of them share |&Delta;m&sup2;|. From Table III of the paper.</p>
<p><a class="btn btn--ghost" href="results.html#s-where-the-ordering-comes-from">The four paths, and every combination &rarr;</a></p>
</div>
<figure class="figure" style="margin:0">
{svg_combos(rows[:5], compact=True).replace('class="anv-svg"', 'class="anv-svg fig-wide"', 1)}
{svg_combos_narrow(rows[:5])}
</figure>
</div>
"""


# --------------------------------------------------------------------------- #
# Quick results: Table II, all data, with copy formats
# --------------------------------------------------------------------------- #
def quick_results(rel: dict, all_prof: dict, offset: float) -> str:
    vals = rel["values"]
    # CP conservation: δ = 0 and δ = π on the common scale of both orderings
    d = all_prof["params"]["delta_over_pi"]
    j_no = max(0.0, -offset)
    j_io = max(0.0, offset)
    cp = {}
    for x0 in (0.0, 1.0):
        cp[x0] = min(interp(d["x"], d["no"], x0) + j_no, interp(d["x"], d["io"], x0) + j_io)
    cp_min = min(cp.values())
    # θ23 octant: the lowest point of the other octant, common scale
    t = all_prof["params"]["sin2_th23"]
    joint = [min(a + j_no, b + j_io) for a, b in zip(t["no"], t["io"])]
    lo_oct = min(v for x, v in zip(t["x"], joint) if x <= 0.5)
    hi_oct = min(v for x, v in zip(t["x"], joint) if x >= 0.5)
    fav, other = ("first", hi_oct) if lo_oct <= hi_oct else ("second", lo_oct)
    # best fits of Table II against the minima of the profiles
    for key, fname, *_ in PARAMS:
        p = all_prof["params"][fname]
        sc = FILE_SCALE.get(fname, 1.0)
        for o, col in (("NO", "no"), ("IO", "io")):
            i = min(range(len(p["x"])), key=lambda k: p[col][k])
            step = abs(p["x"][1] - p["x"][0]) * sc
            best = float(vals[key][o]["best"])
            if abs(p["x"][i] * sc - best) > 1.5 * step:
                sys.exit(f"make_analysis: Table II best fit of {key} {o} = {best} is not "
                         f"at the minimum of the ALL profile ({p['x'][i] * sc})")
    data = {"offset": rel["chi2_io_minus_no"], "params": []}
    rows = []
    for key, fname, sym, unit, tex, py, mma in PARAMS:
        entry = {"key": key, "tex": tex, "py": py, "mma": mma}
        cells = []
        for o in ("NO", "IO"):
            v = vals[key][o]
            entry[o] = {"best": v["best"], "s1": v["s1"], "s2": v["s2"], "s3": v["s3"]}
            # θ23: show the octant split if the 1σ range does not contain 0.5
            cells.append(
                f'<td class="qr-b">{v["best"]}</td>'
                f'<td>{v["s1"][0]}&ndash;{v["s1"][1]}</td>'
                f'<td>{v["s2"][0]}&ndash;{v["s2"][1]}</td>'
                f'<td>{v["s3"][0]}&ndash;{v["s3"][1]}</td>')
        data["params"].append(entry)
        u = f' <span class="qr-u">[{unit}]</span>' if unit else ""
        rows.append((sym + u, cells))
    head = ('<tr><th scope="col" rowspan="2">Parameter</th>'
            '<th scope="colgroup" colspan="4" class="qr-no">Normal ordering</th>'
            '<th scope="colgroup" colspan="4" class="qr-io">Inverted ordering'
            '<span> &Delta;&chi;&sup2; = ' + rel["chi2_io_minus_no"] + '</span></th></tr>'
            '<tr>' + ('<th scope="col">best fit</th><th scope="col">1&sigma;</th>'
                      '<th scope="col">2&sigma;</th><th scope="col">3&sigma;</th>') * 2 + '</tr>')
    body = "".join(f'<tr><th scope="row">{s}</th>{c[0]}{c[1]}</tr>' for s, c in rows)
    n_ord = nsig(offset)
    js = html.escape(json.dumps(data, ensure_ascii=False, separators=(",", ":")), quote=True)
    return f"""<section id="quick-results"><div class="wrap">
  <h2>The six parameters, all data</h2>
  <p class="lede">All data, both orderings: best fits and the ranges at 1&sigma;, 2&sigma; and 3&sigma; (&Delta;&chi;&sup2; = 1, 4, 9, one parameter at a time). The values of Table II of the paper. Each ordering is referred to its own minimum; inverted ordering lies &Delta;&chi;&sup2; = {rel["chi2_io_minus_no"]} above normal ordering.</p>
  <div class="qr-heads">
    <div class="qr-k"><span>Mass ordering</span><b class="qr-no">NO at {abs(n_ord):.1f}&sigma;</b><small>&Delta;&chi;&sup2;(IO&minus;NO) = {rel["chi2_io_minus_no"]}</small></div>
    <div class="qr-k"><span>CP conservation</span><b>disfavoured at {math.sqrt(cp_min):.1f}&sigma;</b><small>&delta; = &pi;: &Delta;&chi;&sup2; = {cp[1.0]:.2f}; &delta; = 0: &Delta;&chi;&sup2; = {cp[0.0]:.2f}, from the overall minimum</small></div>
    <div class="qr-k"><span>&theta;<sub>23</sub> octant</span><b>{"undetermined" if other < 1 else fav + " octant favoured"}</b><small>{fav} octant favoured; the other at {math.sqrt(other):.1f}&sigma; (&Delta;&chi;&sup2; = {other:.2f})</small></div>
  </div>
  <div class="table-scroll" tabindex="0"><table class="data qr-tab">
    <thead>{head}</thead>
    <tbody>{body}</tbody>
  </table></div>
  <div class="qr-copy" data-qr="{js}">
    <span class="qr-copy-l">Copy this table as</span>
    <button type="button" class="btn btn--ghost" data-fmt="latex">LaTeX</button>
    <button type="button" class="btn btn--ghost" data-fmt="python">Python</button>
    <button type="button" class="btn btn--ghost" data-fmt="mathematica">Mathematica</button>
    <span class="qr-copy-s" role="status" aria-live="polite"></span>
  </div>
  <p class="small muted">Same numbers as CSV: <a href="release-2026a/download/bari2026_summary.csv">bari2026_summary.csv</a>. Every data set, the profiles and the tables: below.</p>
</div></section>
"""


# --------------------------------------------------------------------------- #
def run() -> None:
    rel = yaml.safe_load(REL.read_text(encoding="utf-8"))["releases"][0]
    profiles = [read_profile(stem) for stem, *_ in SETS]
    paths, nodes = load_paths()
    # Table III against the 1D downloads, for the steps that are data sets here
    for parts, prof, (stem, *_r) in zip(SET_PARTS, profiles, SETS):
        val = nodes[frozenset(parts)][0]
        if abs(val - prof["offset"]) > 0.006:
            sys.exit(f"make_analysis: Table III gives {val} for {stem}, "
                     f"its 1D file {prof['offset']}")
    if abs(float(rel["chi2_io_minus_no"]) - profiles[-1]["offset"]) > 0.006:
        sys.exit("make_analysis: chi2_io_minus_no disagrees with the ALL profile")
    write_profiles(profiles)
    write_planes(profiles)
    rows = combos(nodes)
    _put(FIG / "ordering-paths.svg", svg_paths(paths) + "\n")
    _put(FIG / "ordering-combos.svg", svg_combos(rows) + "\n")
    _put(FIG / "ordering-home.html", home_ordering(rows))
    _put(FIG / "quick-results.html", quick_results(rel, profiles[-1], profiles[-1]["offset"]))


if __name__ == "__main__":
    run()
    print("make_analysis: ordering charts, quick results, profiles-1d.json")
