#!/usr/bin/env python3
"""Export the parameter-history register as citable data.

    ./.venv/bin/python3 tools/make_history_data.py

Writes data-exports/history.json and data-exports/history.csv. build.py
already copies everything under data-exports/ into site/data/ (the same step
tools/make_chi2_data.py uses for chi2.json) — see DATA_EXPORTS in build.py —
so nothing else needs to change for these two files to become
https://global-nu.org/data/history.json and .../data/history.csv.

Every row carries the value twice, under names that cannot be confused:

    value_as_published    exactly what the paper printed, in the paper's own
                           convention and normalisation
    value_our_convention   the same quantity converted to this site's
                           convention by tools.make_history.to_our_Dm2()

Two quantities are converted. delta, which NuFit prints in degrees
(history.yaml key delta_deg), is exported under "delta_pi" with
value_our_convention = delta[deg]/180 (make_history.deg_to_pi), its rows
carrying unit_as_published "deg". And "Dm2" (Delta m^2 = m3^2 - (m1^2 + m2^2)/2,
our convention), the one quantity the three groups define differently: NuFit prints Dm2_3l (Dm2_31 for normal ordering, Dm2_32 for
inverted) and Valencia prints |Dm2_31| for both orderings; both are stored in
history.yaml under those names and exported here under the canonical
parameter "Dm2", converted via to_our_Dm2(). Bari already publishes in our
convention, so its own Dm2 rows carry the same number in both columns — as do
all rows of the other parameters (dm2, sin2_th12, sin2_th13, sin2_th23,
and delta_pi from Bari and Valencia), which every group reports the same way. That repetition is the
correct output: a downloader gets a directly comparable column across all six
parameters without first having to know which one needed work.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools import history                              # noqa: E402

sys.path.insert(0, str(ROOT / "tools"))
import make_history                                     # noqa: E402

OUT_DIR = ROOT / "data-exports"

# The YAML keys that all record the same physical quantity — Delta m^2 —
# under whichever name the group that reported it uses.
DM2_KEYS = {"Dm2", "Dm2_3l", "abs_Dm2_31"}
# The same for delta: NuFit's delta_deg is delta/pi times 180.
DELTA_KEYS = {"delta_pi", "delta_deg"}

FIELDS = ["group", "year", "arxiv", "journal", "table", "parameter", "ordering",
          "convention", "kind", "value_as_published", "value_our_convention",
          "unit", "unit_as_published", "level",
          "s1_lo_as_published", "s1_hi_as_published",
          "s3_lo_as_published", "s3_hi_as_published",
          "s1_lo_our_convention", "s1_hi_our_convention",
          "s3_lo_our_convention", "s3_hi_our_convention",
          "interval_method", "year_label"]

# The field documentation, kept here beside FIELDS so the published table and
# the exported columns cannot drift apart — it used to live as hand-written
# HTML on a separate page, where nothing checked it against this list.
FIELD_DOCS = [
    ("group", "<code>bari</code>, <code>nufit</code> or <code>valencia</code>"),
    ("year", "Publication year of the release, as used on this page"),
    ("arxiv", "arXiv identifier of the source paper"),
    ("journal", "Full journal citation"),
    ("table", "The table or equation, inside that paper, the value is "
              "transcribed from and checked against"),
    ("parameter", "One of <code>dm2</code> (δm²), <code>Dm2</code> (Δm²), "
                  "<code>sin2_th12</code>, <code>sin2_th13</code>, "
                  "<code>sin2_th23</code>, <code>delta_pi</code> (δ/π)"),
    ("ordering", "<code>no</code> (normal), <code>io</code> (inverted) or "
                 "<code>any</code> (the paper quotes one value for both, or "
                 "does not split by ordering)"),
    ("convention", "The release's own stated mass-splitting convention, "
                   "verbatim from <code>history.yaml</code>"),
    ("kind", "<code>measurement</code> (a best fit) or <code>limit</code> "
             "(a bound with no measured central value)"),
    ("value_as_published", "The number as printed in the paper — see the two "
                           "value columns, above"),
    ("value_our_convention", "The same quantity in this group's convention — "
                             "see the two value columns, above. For Δm² it is "
                             "the modulus |Δm²| in both orderings"),
    ("unit", "The normalisation <code>value_our_convention</code> is written "
             "in: <code>1e-2</code> means the printed digits are hundredths"),
    ("unit_as_published", "The unit of <code>value_as_published</code>: the "
                          "same as <code>unit</code>, except <code>deg</code> "
                          "on NuFit's δ rows, printed in degrees and converted "
                          "to δ/π = δ[°]/180"),
    ("level", "For a <code>limit</code> row only: the confidence level the "
              "bound holds at (<code>3sigma</code>, <code>2sigma</code>, "
              "<code>90%CL</code> or <code>95%CL</code>). A "
              "<code>measurement</code> row has none, and each format says so "
              "in its own way: <code>null</code> in JSON, an empty field in CSV"),
    ("s1_lo_as_published", "Lower end of the 1&sigma; interval exactly as the "
                           "paper printed it, in that paper's own convention"),
    ("s1_hi_as_published", "Upper end of the same 1&sigma; interval"),
    ("s3_lo_as_published", "Lower end of the 3&sigma; interval, as printed"),
    ("s3_hi_as_published", "Upper end of the 3&sigma; interval, as printed"),
    ("s1_lo_our_convention", "Lower end of the 1&sigma; interval in this "
                             "group's convention &mdash; see "
                             "<code>interval_method</code> for how it got there"),
    ("s1_hi_our_convention", "Upper end of the same converted 1&sigma; interval"),
    ("s3_lo_our_convention", "Lower end of the converted 3&sigma; interval"),
    ("s3_hi_our_convention", "Upper end of the converted 3&sigma; interval"),
    # Deliberately short. The propagation formula, the sign convention and
    # what omitting rho costs all live in the prose on history.html, where
    # there is room for them; a column description that runs five times longer
    # than every other row stops being a table anyone reads.
    ("interval_method", "How the converted interval was obtained. "
                        "<code>identical</code>: not converted. "
                        "<code>propagated</code>: centre shifted by "
                        "&delta;m&sup2;/2, and &sigma;(&delta;m&sup2;/2) added "
                        "in quadrature to each half-width. "
                        "<code>propagated_rho</code>: the same "
                        "with the &delta;m&sup2;&ndash;&Delta;m&sup2; correlation "
                        "included, which no release here carries yet. "
                        "<code>rescaled</code>: degrees divided by 180 (NuFit's "
                        "&delta;), exact. The formula "
                        "is on the parameter-history page. Empty for a "
                        "<code>limit</code> row"),
    ("year_label", "How this page names the release: its year, or its own name "
                   "where a group has two in one year (<code>2026.a</code>)"),
]

assert [name for name, _ in FIELD_DOCS] == FIELDS, (
    "FIELD_DOCS and FIELDS disagree — the published table would describe "
    "columns the export does not emit, or miss ones it does")

NOTE = (
    "The Bari/NuFit/Valencia parameter-history register. value_as_published "
    "is exactly what the cited paper printed, in its own convention and "
    "normalisation (see the `convention` and `unit` fields of each row). "
    "value_our_convention is the same quantity in this group's convention, "
    "delta m^2 = m2^2 - m1^2 > 0 and Dm2 = m3^2 - (m1^2 + m2^2)/2, given as "
    "its modulus |Dm2| in both orderings, as the Bari papers print it: identical "
    "to value_as_published for every parameter except Dm2, where NuFit and "
    "Valencia report a different quantity (Dm2_3l, |Dm2_31|) and the "
    "conversion is performed by tools/make_history.py's to_our_Dm2(), and "
    "delta_pi from NuFit, printed in degrees (unit_as_published deg) and "
    "rescaled to delta/pi = delta[deg]/180 by deg_to_pi(). See "
    "history.html#data for the full field-by-field documentation."
)


def _intervals(rel: dict, ordering: str, entry: dict,
               needs_conversion: bool, rescale_deg: bool = False) -> dict:
    """The 1s and 3s intervals, as published and in our convention.

    Converting Dm2 between conventions is a constant offset of dm2/2, so the
    two endpoints move together and the WIDTH of the interval is unchanged.
    That is the useful half of the answer to "what happens to the errors":
    almost nothing. The other half is that the central value moves by far more
    than the error bar — on the 2025 Bari release the offset is 1.8 sigma of
    Dm2 — which is why two groups' numbers must never be compared raw.

    What this cannot do is reproject rigorously. Shifting by dm2/2 evaluated at
    its own best fit neglects the dm2-Dm2 correlation; the published papers do
    not carry the joint information that would take. `interval_method` records
    which treatment produced each converted interval precisely so that, when a
    release does carry it, a reprojected interval and a shifted one cannot be
    mistaken for one another in this file.
    """
    out: dict[str, float | str | None] = {}
    method = None
    for level in ("s1", "s3"):
        pub = entry.get(level)
        lo_pub, hi_pub = (pub[0], pub[1]) if pub else (None, None)
        out[f"{level}_lo_as_published"] = lo_pub
        out[f"{level}_hi_as_published"] = hi_pub
        if pub is None:
            out[f"{level}_lo_our_convention"] = None
            out[f"{level}_hi_our_convention"] = None
            continue
        if rescale_deg:
            lo, hi = make_history.deg_to_pi(lo_pub), make_history.deg_to_pi(hi_pub)
            method = "rescaled"
        elif needs_conversion:
            got = make_history.converted_interval(rel, ordering, entry, level)
            if got is None:
                out[f"{level}_lo_our_convention"] = None
                out[f"{level}_hi_our_convention"] = None
                continue
            lo, hi = (history.round_value(got[0]), history.round_value(got[1]))
            method = "propagated"
        else:
            lo, hi = lo_pub, hi_pub
            method = method or "identical"
        out[f"{level}_lo_our_convention"] = lo
        out[f"{level}_hi_our_convention"] = hi
    out["interval_method"] = method
    return out


def build_rows(doc: dict) -> list[dict]:
    units = {k: v["unit"] for k, v in doc["meta"]["parameters"].items()}
    units_pub = {**units, **{k: v["unit"] for k, v in
                             doc["meta"].get("reported", {}).items()}}
    releases = sorted(doc["releases"], key=lambda r: (r["year"], r["group"]))

    rows: list[dict] = []
    for rel in releases:
        for pname, by_ordering in (rel.get("values") or {}).items():
            canonical = ("Dm2" if pname in DM2_KEYS
                         else "delta_pi" if pname in DELTA_KEYS else pname)
            for ordering, entry in by_ordering.items():
                kind = history.kind_of(entry)
                published = (entry["best"] if kind == "measurement"
                             else entry.get("upper", entry.get("lower")))
                if pname in ("Dm2_3l", "abs_Dm2_31"):
                    # Rounded, because the conversion is a subtraction of two
                    # decimal fractions in binary floating point and leaves
                    # sixteen digits of IEEE artefact on a number the paper
                    # printed to four: 2.4355 comes out as 2.4354999999999998.
                    # A citable export must not publish that. See
                    # history.VALUE_DP for why the rounding cannot reach a
                    # digit any source actually printed. value_as_published
                    # is never rounded — it is not computed.
                    converted = history.round_value(
                        make_history.to_our_Dm2(rel, ordering, published))
                elif pname == "delta_deg":
                    converted = make_history.deg_to_pi(published)
                else:
                    converted = published
                rows.append({
                    "group": rel["group"],
                    "year": rel["year"],
                    "arxiv": rel["arxiv"],
                    "journal": rel["journal"],
                    "table": rel["table"],
                    "parameter": canonical,
                    "ordering": ordering,
                    "convention": rel["convention"],
                    "kind": kind,
                    "value_as_published": published,
                    "value_our_convention": converted,
                    "unit": units[canonical],
                    "unit_as_published": units_pub[pname],
                    "level": entry.get("level") if kind == "limit" else None,
                    **_intervals(rel, ordering, entry,
                                 pname in ("Dm2_3l", "abs_Dm2_31"),
                                 pname == "delta_deg"),
                    "year_label": history.year_label(rel),
                })
    return rows


def main() -> None:
    doc = history.load()
    rows = build_rows(doc)

    OUT_DIR.mkdir(parents=True, exist_ok=True)

    json_path = OUT_DIR / "history.json"
    json_path.write_text(
        json.dumps({"note": NOTE, "rows": rows}, separators=(",", ":")),
        encoding="utf-8")

    csv_path = OUT_DIR / "history.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDS)
        writer.writeheader()
        for row in rows:
            out = dict(row)
            out["level"] = out["level"] or ""
            writer.writerow(out)

    n_limits = sum(1 for r in rows if r["kind"] == "limit")
    n_releases = len({(r["group"], r["year_label"]) for r in rows})
    print(f"wrote {json_path.relative_to(ROOT)} and {csv_path.relative_to(ROOT)}: "
          f"{len(rows)} rows ({n_limits} limits) across {n_releases} releases")


if __name__ == "__main__":
    main()
