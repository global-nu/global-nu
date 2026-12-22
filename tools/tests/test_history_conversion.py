#!/usr/bin/env python3
"""Check the convention conversion used on the comparison panels.

The other groups do not report our Δm². Converting their number is one
subtraction — and getting its sign wrong would put another group's analysis on
our page under our label, which is the single worst failure this site can have.
So the rule is not trusted to a comment: it is recomputed here from the
identity, independently of the implementation, and the two must agree.

    ./.venv/bin/python3 tools/tests/test_history_conversion.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from make_history import our_Dm2                        # noqa: E402

DATA = ROOT / "site-src" / "data" / "history.yaml"


def expected(rel: dict, ordering: str) -> float | None:
    """Δm² = Δm²₃₁ − δm²/2, worked out from scratch for each report style.

    Splittings are in 1e-3 eV², δm² in 1e-5 eV², so δm²/2 is dm2/200 here.
    """
    v = rel.get("values") or {}
    kind = rel.get("reported_splitting")
    if kind not in ("Dm2_3l", "abs_Dm2_31"):
        # Nothing to convert — e.g. hep-ph/0009350, which reports no Dm2 of
        # any kind (see that release's own "note" field). dm2 itself may be
        # absent too in that case, so it must not be looked up below.
        return None
    dm2 = v["dm2"].get(ordering) or v["dm2"]["any"]     # NuFIT 6.1: one per ordering
    dm2_half = dm2["best"] / 200.0

    if kind == "Dm2_3l":
        # Dm2_31 (>0) for NO; Dm2_32 (<0) for IO, and Dm2_31 = Dm2_32 + dm2.
        # Some predecessor releases (e.g. hep-ph/0405172) fit only NO, so the
        # requested ordering may simply be absent — that is not a conversion
        # error, just nothing to compare for this release.
        entry = v.get("Dm2_3l", {}).get(ordering)
        if entry is None:
            return None
        signed = (entry["best"] - dm2_half) if ordering == "no" else (entry["best"] + dm2_half)
        return abs(signed)
    if kind == "abs_Dm2_31":
        # |Dm2_31| for both orderings: signed value is -|Dm2_31| in IO.
        entry = v.get("abs_Dm2_31", {}).get(ordering)
        if entry is None:
            return None
        return (entry["best"] - dm2_half) if ordering == "no" else (entry["best"] + dm2_half)
    return None


def main() -> None:
    doc = yaml.safe_load(DATA.read_text(encoding="utf-8"))
    bad, checked = [], 0
    for rel in doc["releases"]:
        if rel["group"] == "bari":
            # Nothing to convert: verify the code says so rather than inventing.
            for ordering in ("no", "io"):
                got = our_Dm2(rel, ordering)
                published = ((rel.get("values") or {}).get("Dm2") or {}).get(ordering)
                if got is not published:
                    bad.append(f"{rel['arxiv']} {ordering}: Bari values must be passed through unchanged")
            continue
        for ordering in ("no", "io"):
            want = expected(rel, ordering)
            if want is None:
                continue
            got = our_Dm2(rel, ordering)
            checked += 1
            if got is None or abs(got["best"] - want) > 1e-9:
                bad.append(f"{rel['group']} {rel['year']} {ordering}: "
                           f"code {got and got['best']!r} vs identity {want!r}")
            else:
                print(f"  ok   {rel['group']:<9} {rel['year']} {ordering.upper()}  "
                      f"{rel['reported_splitting']} → Δm² = {want:.4f} (1e-3 eV²)")

    # The δm²/2 shift must go the right way in each ordering, which follows
    # from the definitions and not from any fit: |Δm²| < |Δm²₃₁| in NO and
    # |Δm²| > |Δm²₃₁| in IO; |Δm²| < |Δm²₃ℓ| in both (Δm²₃ℓ is Δm²₃₂ in IO).
    # A sign slip flips it. (An earlier check required |Δm²|(IO) < |Δm²|(NO);
    # that is empirical and fails for Valencia 2026, arXiv:2612.18488.)
    for rel in doc["releases"]:
        if rel["group"] == "bari":
            continue
        kind = rel.get("reported_splitting")
        for ordering in ("no", "io"):
            got = our_Dm2(rel, ordering)
            rep = ((rel.get("values") or {}).get(kind) or {}).get(ordering)
            if not got or not rep:
                continue
            above = kind == "abs_Dm2_31" and ordering == "io"
            ok = got["best"] > abs(rep["best"]) if above else got["best"] < abs(rep["best"])
            if not ok:
                bad.append(f"{rel['group']} {rel['year']} {ordering.upper()}: |Δm²| "
                           f"{got['best']:.4f} on the wrong side of reported "
                           f"{rep['best']:.4f} — check the sign of the shift")

    if bad:
        print("\n  ! conversion problems:")
        for b in bad:
            print("      " + b)
        sys.exit(1)
    print(f"\nall {checked} conversions agree with the identity, with the shift on the right side")

    _check_quantified_scale()
    _check_delta()


def _check_delta() -> None:
    """NuFit prints delta in degrees; the page shows delta/pi = delta[deg]/180.

    Fixed points first (180 degrees is 1, 360 is 2, 0 is 0), then every NuFit
    entry against the division done here from scratch: the range is kept as
    printed, so a 3σ end past 360 degrees must come out above 2, not wrapped.
    """
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import make_history                                   # noqa: PLC0415

    bad = [f"deg_to_pi({d}) = {make_history.deg_to_pi(d)}, expected {want}"
           for d, want in ((0, 0.0), (90, 0.5), (180, 1.0), (270, 1.5), (360, 2.0))
           if make_history.deg_to_pi(d) != want]
    doc = yaml.safe_load(DATA.read_text(encoding="utf-8"))
    n = 0
    for rel in doc["releases"]:
        deg = (rel.get("values") or {}).get("delta_deg")
        if not deg:
            continue
        if rel["group"] != "nufit" or "delta_pi" in rel["values"]:
            bad.append(f"{rel['group']} {rel['year']}: delta_deg is NuFit's, and alone")
        got = make_history.our_delta(rel)
        for ordering, e in deg.items():
            g = got.get(ordering) or {}
            n += 1
            if g.get("best") != round(e["best"] / 180.0, 3):
                bad.append(f"nufit {rel['year']} {ordering}: best {g.get('best')}")
            want = [round(x / 180.0, 3) for x in e.get("s3", [])]
            if g.get("s3", []) != want:
                bad.append(f"nufit {rel['year']} {ordering}: 3σ {g.get('s3')} vs {want}")
            if e.get("s3") and e["s3"][1] > 360 and not g["s3"][1] > 2:
                bad.append(f"nufit {rel['year']} {ordering}: a range past 360° was wrapped")
    if bad:
        print("\n  ! delta conversion problems:")
        for b in bad:
            print("      " + b)
        sys.exit(1)
    print(f"  ok   δ: 180° → 1 and {n} NuFit entries as δ[°]/180, ranges past 360° kept")


def _check_quantified_scale() -> None:
    """The page says how big the conversion is. Those numbers must be computed.

    Antonio asked, on 2026-08-16, that the effect of the conversion on the
    *errors* be stated wherever the conversion is. The honest way to state it
    is with numbers — the offset is δm²/2, which on the most recent Bari
    release is a sizeable fraction of Δm² while the uncertainty it adds is
    almost nothing — and the moment those numbers are typed into the prose
    they begin to rot: the next global fit changes both. So the page computes
    them from the register, and this checks that what it printed is what the
    register currently says.
    """
    import math
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import make_history                                   # noqa: PLC0415

    doc = yaml.safe_load(DATA.read_text(encoding="utf-8"))
    got = make_history.conversion_scale(doc)

    rel = [r for r in doc["releases"]
           if r["group"] == "bari" and "Dm2" in (r.get("values") or {})][-1]
    by = rel["values"]["dm2"]
    dm2 = by.get("no") or by["any"]
    Dm2 = rel["values"]["Dm2"]["no"]
    off = dm2["best"] / 2 / 100.0                       # 1e-5 → 1e-3 eV²
    sig_dm2 = (dm2["s1"][1] - dm2["s1"][0]) / 2 / 2 / 100.0
    sig_Dm2 = (Dm2["s1"][1] - Dm2["s1"][0]) / 2

    want_sigma = off / sig_Dm2
    want_infl = 100.0 * (math.hypot(sig_Dm2, sig_dm2) / sig_Dm2 - 1.0)

    bad = []
    if got["arxiv"] != rel["arxiv"]:
        bad.append(f"release: page {got['arxiv']}, register {rel['arxiv']}")
    if abs(got["offset_sigma"] - want_sigma) > 0.05:
        bad.append(f"offset in sigma: page {got['offset_sigma']:.2f}, "
                   f"recomputed {want_sigma:.2f}")
    if abs(got["error_inflation_pct"] - want_infl) > 0.005:
        bad.append(f"error inflation: page {got['error_inflation_pct']:.3f}%, "
                   f"recomputed {want_infl:.3f}%")

    if bad:
        print("\n  ! the quantified conversion scale does not match the register:")
        for b in bad:
            print("      " + b)
        sys.exit(1)
    print(f"  and the quantified scale matches the register: the offset is "
          f"{got['offset_sigma']:.1f}σ of Δm² while the error grows "
          f"{got['error_inflation_pct']:.2f}% ({got['year']} Bari release)")


if __name__ == "__main__":
    main()
