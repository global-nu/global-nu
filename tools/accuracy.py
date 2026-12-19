"""The "1σ accuracy" the site prints, defined once.

One definition for every release, as in the tables of our papers: one sixth of
the 3σ range divided by the best fit, in percent (Phys. Rev. D 111, 093006,
Table I; Table II of the paper of release 2026.a). The papers' printed values
are shown as published, never recomputed. Until 2026-12-19 release 2026.a used
a rule of its own (the 1σ error over the best fit); Antonio, 2026-12-19: use
the paper's convention for every parameter.

Every generator imports this module; tools/tests/test_accuracy.py checks the
built pages against it.
"""

from __future__ import annotations

NOTE_PAPERS = ("one sixth of the 3σ range divided by the best fit, in percent, "
               "as in the tables of our papers")
NOTE = ("1σ accuracy, in percent: one sixth of the 3σ range divided by the best fit, "
        "as in the tables of our papers (Table II for release 2026.a).")
NOTE_HTML = ("1&sigma; accuracy, in percent: one sixth of the 3&sigma; range divided by the "
             "best fit, as in the tables of our papers (Table II for release 2026.a).")


def accuracy(param: str, best, s1, s3, rule: str = "papers") -> float | None:
    """Percent, or None if the 3σ range is missing. `param`, `s1` and `rule`
    are kept for the callers' signature; the rule is the same for every
    release and parameter. Ranges are [lo, hi] pairs; for a range split in
    pieces pass its two ends."""
    if not s3 or best in (None, "") or not float(best):
        return None
    width = abs(float(s3[1]) - float(s3[0]))
    return width / 6.0 / abs(float(best)) * 100.0


def text(param: str, best, s1, s3, rule: str = "papers", nd: int = 1) -> str:
    a = accuracy(param, best, s1, s3, rule)
    return "" if a is None else f"{a:.{nd}f}"
