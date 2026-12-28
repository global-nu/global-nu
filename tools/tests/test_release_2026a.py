#!/usr/bin/env python3
"""Release 2026.a on the built site: the paper's numbers, its conventions, and
no link to a file that is not there.

    ./.venv/bin/python3 tools/tests/test_release_2026a.py

  1. site-src/data/release-2026a.yaml carries Table II of the paper, row by
     row (best fit, 1σ, 2σ, 3σ, accuracy, both orderings), read from the PDF
     when it is on this machine;
  2. the same values agree with bari2026_summary.csv, the distributed table
     (ALL), once rounded to the paper's digits; the one place where they do
     not (δ/π NO, 2σ lower edge: 0.920501 in the csv, 0.920 in the paper) is
     named here, and the paper's value is the one shown;
  3. results.html prints, for all data, every value of Table II (δ/π with
     three decimals, |Δm²| with its sign in IO), the accuracies of the paper's
     definition, Δχ²(IO−NO) = 15.34 and the four paths of Table III;
  4. the arXiv reference and the BibTeX entry come from release-2026a.yaml:
     no token is left, no arXiv number is invented;
  5. the 6D tables are linked only on the release-assets host of site.yaml,
     all twelve of them, with names that exist in the release's SHA256SUMS;
     every other release file linked from the page exists in site/;
  6. no page says preliminary or draft about 2026.a, and the old names are
     gone (SK-Gd, the osc_table_* PDFs, 2612.xxxxx).
"""

from __future__ import annotations

import csv
import html
import re
import sys
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
SITE = ROOT / "site"
PAPER = ROOT / "var" / "history-sources" / "bari-2026-2612.34662.pdf"
DL = ROOT / "site-src" / "release-2026a" / "download"

problems: list[str] = []
checks = 0


def check(label: str, ok: bool, detail: str = "") -> None:
    global checks
    checks += 1
    print(f"  {'ok  ' if ok else 'FAIL'} {label}")
    if not ok:
        problems.append(f"{label}{': ' + detail if detail else ''}")


REL = next(r for r in yaml.safe_load((ROOT / "site-src/data/release-2026a.yaml")
                                     .read_text(encoding="utf-8"))["releases"]
           if r["version"] == "2026.a")
V = REL["values"]
# Table II rows: label in the PDF text -> key
ROWS = [("δm2", "dm2"), ("|∆m2|", "Dm2"), ("sin2 θ12", "sin2_th12"), ("sin2 θ13", "sin2_th13"),
        ("sin2 θ23", "sin2_th23"), ("δ/π", "delta_pi")]
# yaml value = csv value / SCALE (the csv has the mixing angles in plain units)
SCALE = {"dm2": "1", "Dm2": "1", "sin2_th12": "0.1", "sin2_th13": "0.01",
         "sin2_th23": "0.1", "delta_pi": "1"}
CSV_KEY = {"dm2": "dm2_21", "Dm2": "absDm2", "sin2_th12": "sin2_th12", "sin2_th13": "sin2_th13",
           "sin2_th23": "sin2_th23", "delta_pi": "delta_over_pi"}
KNOWN_ROUNDING = {("delta_pi", "NO", "s2", 0): ("0.920", "0.921")}


def row_values(p: str, o: str) -> list[str]:
    e = V[p][o]
    return [e["best"], *e["s1"], *e["s2"], *e["s3"], f"{e['acc']}%"]


def paper_table() -> None:
    if not PAPER.exists():
        print(f"  (paper PDF not on this machine, {PAPER}: Table II not re-read)")
        return
    from pypdf import PdfReader
    t = "".join((pg.extract_text() or "") for pg in PdfReader(str(PAPER)).pages)
    t = t.replace("\u2212", "-")
    i = t.index("TABLE II")
    block = t[i:i + 3000]
    for label, p in ROWS:
        nums = []
        for o in ("NO", "IO"):
            e = V[p][o]
            nums += [e["best"], f"{e['s1'][0]}–{e['s1'][1]}", f"{e['s2'][0]}–{e['s2'][1]}",
                     f"{e['s3'][0]}–{e['s3'][1]}", f"{e['acc']}%"]
        line = next((ln for ln in block.splitlines() if " ".join(nums[:2]) in ln), "")
        found = " ".join(line.split())
        ok = all(n in found for n in nums)
        check(f"Table II, {label}: release-2026a.yaml as the paper prints it", ok,
              f"{nums} vs {found!r}")


def csv_agrees() -> None:
    rows = list(csv.DictReader(l for l in (DL / "bari2026_summary.csv").read_text(encoding="utf-8")
                               .splitlines() if not l.startswith("#")))
    for p in V:
        for o in ("NO", "IO"):
            r = next(x for x in rows if x["data_set"] == "ALL" and x["ordering"] == o
                     and x["parameter"] == CSV_KEY[p])
            e = V[p][o]
            scale = Decimal(SCALE[p])
            bad = []
            for lvl in ("s1", "s2", "s3"):
                lo, hi = [Decimal(x) for x in r[f"range_{lvl[1]}sigma"].strip("[]").split(",")]
                for k, (paper, raw) in enumerate(zip(e[lvl], (lo, hi))):
                    q = Decimal(paper).as_tuple().exponent
                    mine = (raw / scale).quantize(Decimal(1).scaleb(q), ROUND_HALF_UP)
                    known = KNOWN_ROUNDING.get((p, o, lvl, k))
                    if str(mine) != paper and not (known and (paper, str(mine)) == known):
                        bad.append(f"{lvl}[{k}] {paper} vs csv {raw}")
            check(f"summary.csv ALL {p} {o} agrees with Table II", not bad, "; ".join(bad))


def visible(page: str) -> str:
    page = re.sub(r"<(script|style)\b.*?</\1>", " ", page, flags=re.S)
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", page)).split())


def results_page() -> None:
    res = (SITE / "results.html").read_text(encoding="utf-8")
    our = res[res.index('id="results"'):]
    our = our[:our.index("</table>")]
    # the table's rows, the parameter's label carried down to its IO row
    label_of = {"δm²": "dm2", "sin²θ12": "sin2_th12", "Δm²": "Dm2", "sin²θ13": "sin2_th13",
                "sin²θ23": "sin2_th23", "δ/π": "delta_pi"}
    rows, cur = {}, None
    for tr in re.findall(r"<tr>(.*?)</tr>", our, re.S):
        cells = [visible(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)]
        if len(cells) != 7:
            continue
        lab = cells[0].split("[")[0].replace(" ", "")
        cur = label_of.get(lab, cur if not lab else None)
        if cur:
            rows[cur, cells[1]] = " ".join(cells[2:])
    for p in V:
        for o in ("NO", "IO"):
            text = rows.get((p, o), "")
            nums = re.findall(r"−?\d+\.\d+%?", text)
            miss = []
            for v in row_values(p, o):
                if v.endswith("%"):
                    if v not in nums:
                        miss.append(v)
                    continue
                # Table II: sin² in units of 0.1 or 0.01, |Δm²| with three
                # decimals; the page: plain decimals, |Δm²| signed with four.
                want = Decimal(v) * Decimal(SCALE[p]) * (-1 if (p == "Dm2" and o == "IO") else 1)
                q = Decimal(1).scaleb(Decimal(v).as_tuple().exponent
                                      + Decimal(SCALE[p]).adjusted())
                ok = any(Decimal(n.replace("−", "-")).quantize(q, ROUND_HALF_UP) == want.quantize(q)
                         for n in nums if not n.endswith("%"))
                if not ok:
                    miss.append(v)
            check(f"results.html, all data: {p} {o} as in Table II", bool(text) and not miss,
                  ", ".join(miss) or "row not found")
    t = visible(res)
    check("results.html: Δχ²(IO−NO) = +15.34 and 3.9σ", "+15.34" in t and "3.9σ" in t)
    check("results.html: no Δχ² = 15.2", not re.search(r"(?<![\d.])15\.2(?![\d])", t))
    paths = res[res.index('<section id="paths"'):]
    paths = visible(paths[:paths.index("</section>")])
    seq = re.findall(r"([+-]\d\.\d)σ", paths)
    check("results.html: the four paths are Table III",
          seq == ["+0.0"] * 4 + ["-0.7", "-0.7", "+1.4", "+3.0", "+2.0", "+3.7", "+1.0", "+3.0",
                                 "+2.0", "+4.1", "+2.7", "+2.7"] + ["+3.9"] * 4, " ".join(seq))
    check("results.html: ALL−JUNO at 2.7σ (Δχ² = 7.37)", "2.7σ" in t and "7.37" in t)
    check("results.html: δ/π best fits with three decimals (1.186 NO, 1.517 IO)",
          "1.186" in t and "1.517" in t and not re.search(r"δ/π\s+1\.19\b", t))


def reference() -> None:
    for name in ("results.html", "index.html", "data.html", "history.html"):
        page = (SITE / name).read_text(encoding="utf-8")
        check(f"{name}: no unresolved @@token@@", not re.search(r"@@[a-z0-9-]+@@", page))
    res = (SITE / "results.html").read_text(encoding="utf-8")
    link = f'<a href="https://arxiv.org/abs/{REL["arxiv"]}">arXiv:{REL["arxiv"]}</a>'
    for name in ("results.html", "about.html", "history.html"):
        page = (SITE / name).read_text(encoding="utf-8")
        check(f"{name} links the paper on arXiv",
              link in page or f'https://arxiv.org/abs/{REL["arxiv"]}' in page)
    record = (REL["bibtex"] or "").strip()
    check("release-2026a.yaml holds the INSPIRE record of the paper",
          record.startswith("@article{Capozzi:2026uaf,") and all(x in record for x in (
              f'eprint = "{REL["arxiv"]}"', 'archivePrefix = "arXiv"', 'primaryClass = "hep-ph"')))
    for name in ("index.html", "results.html", "about.html", "data/current/citation.bib",
                 "data/releases/2026.a/citation.bib", "data/releases/latest/citation.bib"):
        text = html.unescape((SITE / name).read_text(encoding="utf-8"))
        check(f"{name}: carries the INSPIRE BibTeX, no provisional key",
              bool(record) and record in text and "BariRelease2026a" not in text)
    check("no page or data file still says 'to appear on arXiv'",
          not [p for p in SITE.rglob("*") if p.suffix in (".html", ".bib", ".md", ".atom", ".json", ".csv")
               and "lite" not in p.parts
               and "to appear on arxiv" in p.read_text(encoding="utf-8", errors="ignore").lower()])
    check("no invented arXiv number anywhere in site/",
          not any("2612.xxxxx" in p.read_text(encoding="utf-8", errors="ignore")
                  for p in SITE.rglob("*.html")))


def links() -> None:
    cfg = yaml.safe_load((ROOT / "site-src/site.yaml").read_text(encoding="utf-8"))
    host = str(cfg.get("release_assets_2026a") or "")
    sums = {l.split()[-1] for l in (DL / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines() if l.strip()}
    six = {n for n in sums if n.startswith("bari2026_6D_")}
    check("SHA256SUMS lists twelve 6D tables", len(six) == 12, str(sorted(six)))
    for name in ("results.html", "data.html"):
        page = (SITE / name).read_text(encoding="utf-8")
        hrefs = re.findall(r'href="([^"]+)"', page)
        sixd = {h for h in hrefs if "bari2026_6D_" in h}
        if not host:
            check(f"{name}: no 6D link while no host is set", not sixd, str(sorted(sixd)[:3]))
            continue
        check(f"{name}: the twelve 6D tables, on {host}",
              {h.removeprefix(host) for h in sixd} == six and all(h.startswith(host) for h in sixd),
              str(sorted(sixd)[:3]))
        local = [h.split("?")[0] for h in hrefs if h.startswith("release-2026a/")]
        missing = [h for h in local if not (SITE / h).is_file()]
        check(f"{name}: every release-2026a/ file it links is in site/ ({len(local)})",
              not missing, ", ".join(missing[:5]))
    check("no 6D table is in site/ (too large: release assets)",
          not list((SITE / "release-2026a").rglob("bari2026_6D_*")))


def wording() -> None:
    bad = []
    for p in sorted(SITE.rglob("*.html")):
        if p.is_relative_to(SITE / "release-2026a" / "lite"):
            continue
        t = visible(p.read_text(encoding="utf-8"))
        for pat in (r"\bpreliminary\b", r"\bPRELIMINARY\b", r"\bin preparation\b", r"SK-Gd",
                    r"osc_tables?_\w+_standalone", r"\(draft\)", r"Draft\b"):
            for m in re.finditer(pat, t):
                ctx = t[max(0, m.start() - 60):m.end() + 60]
                if "2026.a" in ctx or "release" in ctx.lower() or pat in ("SK-Gd", r"osc_tables?_\w+_standalone"):
                    bad.append(f"{p.relative_to(SITE)}: …{ctx}…")
    check("no page calls 2026.a preliminary or draft; no SK-Gd, no osc_table_* names",
          not bad, " | ".join(bad[:4]))


def main() -> None:
    if not (SITE / "results.html").exists():
        sys.exit("site/ not built: run ./.venv/bin/python3 build.py first")
    paper_table()
    csv_agrees()
    results_page()
    reference()
    links()
    wording()
    print()
    if problems:
        print("  ! release 2026.a:")
        for p in problems:
            print("      " + p)
        sys.exit(1)
    print(f"all {checks} checks pass — release 2026.a as in its paper, every link resolves")


if __name__ == "__main__":
    main()
