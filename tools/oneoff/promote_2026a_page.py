"""One-off, 2026-12-19: release 2026.a leaves PRELIMINARY and becomes the
full public release. Takes the release page and its two companion fragments
from the draft tree (drafts/, git-ignored) and writes the tracked sources:

  drafts/figures/relpage.html        -> site-src/data/figures/relpage.html
  drafts/data/glance.json            -> site-src/data/release-2026a/glance.json
  drafts/build/data-release-cards.html -> site-src/data/release-2026a/data-cards.html

with the paper's conventions (Table II of Capozzi, Lisi, Marcone, Marrone):
1σ accuracy = 3σ range / 6 / best fit for every parameter; δ/π with three
decimals; the Super-Kamiokande reactor data called SKrea. It adds the
sections taken from the paper (Table I, where the ordering preference comes
from, the paper's figures), points the 6D tables at the release-assets host
(token @@6d-2026a@@, filled by build.py from site.yaml) and the arXiv
reference at @@arxiv-2026a@@ / @@bibtex-2026a@@ (filled from
site-src/data/release-2026a.yaml). Every replacement is asserted, so a
changed input stops the script instead of producing a half-edited page.

δ/π values: bari2026_summary.csv rounded to three decimals, except the
all-data NO 2σ lower edge, 0.920 as printed in Table II (0.920501 in the
csv, 0.921 by plain rounding).
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools import accuracy as acc_rule  # noqa: E402

SRC = ROOT / "drafts" / "figures" / "relpage.html"
OUT = ROOT / "site-src" / "data" / "figures" / "relpage.html"
OWN = ROOT / "site-src" / "data" / "release-2026a"


def rep(s, old, new, count=1):
    n = s.count(old)
    assert n == count, (old[:90], n, count)
    return s.replace(old, new)


s = SRC.read_text(encoding="utf-8")

# ---------------------------------------------------------------- hero
s = rep(s, '<!-- VERSIONE:inizio -->Version of 2026-11-15<!-- VERSIONE:fine -->',
        'Values as in Table II of F. Capozzi, E. Lisi, F. Marcone and A. Marrone, '
        '<em>Global analysis of neutrino oscillations and mass ordering in the light of JUNO</em>, '
        '@@arxiv-2026a@@.')

# ---------------------------------------------------------------- glance
s = rep(s, '<div class="gp">1&sigma; accuracy 0.5%</div>', '<div class="gp">1&sigma; accuracy 0.6%</div>')
s = rep(s, '<div class="gp">1&sigma; accuracy 12.3%</div>', '<div class="gp">1&sigma; accuracy 16.3%</div>')
s = rep(s, '<div class="gv">1.19<span class="ge">&plusmn;0.15</span></div>',
        '<div class="gv">1.186<span class="ge">&plusmn;0.146</span></div>')
s = rep(s, '<div class="gv">0.491<span class="ge"><span class="ae"><sup>+0.047</sup><sub>&minus;0.021</sub></span></span></div>',
        '<div class="gv">0.4908<span class="ge"><span class="ae"><sup>+0.0475</sup><sub>&minus;0.0205</sub></span></span></div>')
i = s.index("1&sigma; accuracy, in percent. Bari Release 2026.a:")
j = s.index(' <a href="#results">All numbers', i)
s = s[:i] + acc_rule.NOTE_HTML + s[j:]

# ---------------------------------------------------------------- SKrea
s = rep(s, '<div class="gl-k">LBrea</div><div class="gl-v">KamLAND, SNO+, SK-Gd</div>',
        '<div class="gl-k">LBrea</div><div class="gl-v">KamLAND, SNO+, SKrea (reactor antineutrinos in Super-Kamiokande with gadolinium)</div>')
s = rep(s, "the long-baseline reactors KamLAND, SNO+ and SK-Gd,",
        "the long-baseline reactors KamLAND, SNO+ and SKrea (Super-Kamiokande with gadolinium),")

# ---------------------------------------------------------------- rq cards (all data)
s = rep(s, '<span class="rq-u">1σ accuracy 0.5% · NO</span>', '<span class="rq-u">1σ accuracy 0.6% · NO</span>')
s = rep(s, '<span class="rq-v">1.19</span><span class="rq-u">1σ accuracy 12.3% · NO</span>',
        '<span class="rq-v">1.186</span><span class="rq-u">1σ accuracy 16.3% · NO</span>')
for old, new in [("NO 3σ: 0.79 – 1.95", "NO 3σ: 0.790 – 1.951"), ("NO 1σ: 1.05 – 1.34", "NO 1σ: 1.052 – 1.343"),
                 ("NO best fit 1.19<", "NO best fit 1.186<"), ("IO 3σ: 1.16 – 1.84", "IO 3σ: 1.157 – 1.838"),
                 ("IO 1σ: 1.40 – 1.63", "IO 1σ: 1.399 – 1.632"), ("IO best fit 1.52<", "IO best fit 1.517<")]:
    s = rep(s, old, new)

# ---------------------------------------------------------------- δ/π, three decimals
# (data set, ordering) -> best, +err, -err, 1σ, 2σ, 3σ
D3 = {
    ("AC", "NO"): ("1.167", "0.144", "0.132", ("1.035", "1.311"), ("0.886", "1.670"), ("0.736", "2.091")),
    ("AC", "IO"): ("1.565", "0.122", "0.135", ("1.430", "1.687"), ("1.291", "1.798"), ("1.157", "1.902")),
    ("ALL", "NO"): ("1.186", "0.157", "0.134", ("1.052", "1.343"), ("0.920", "1.647"), ("0.790", "1.951")),
    ("ALL", "IO"): ("1.517", "0.115", "0.118", ("1.399", "1.632"), ("1.277", "1.737"), ("1.157", "1.838")),
}
D2 = {  # what the draft page printed
    ("AC", "NO"): ("1.17", "0.14", "0.13", ("1.04", "1.31"), ("0.89", "1.67"), ("0.74", "2.09")),
    ("AC", "IO"): ("1.57", "0.12", "0.13", ("1.43", "1.69"), ("1.29", "1.80"), ("1.16", "1.90")),
    ("ALL", "NO"): ("1.19", "0.16", "0.13", ("1.05", "1.34"), ("0.92", "1.65"), ("0.79", "1.95")),
    ("ALL", "IO"): ("1.52", "0.12", "0.12", ("1.40", "1.63"), ("1.28", "1.74"), ("1.16", "1.84")),
}


def row(v, head, o):
    b, ep, em, r1, r2, r3 = v
    return (f'<tr class="row-alt"><th scope="row">{head}</th><td class="ord ord--{o.lower()}">{o}</td>'
            f'<td class="rs-bf">{b}<span class="rs-err"><span>+{ep}</span><span>−{em}</span></span></td>'
            f'<td>{r1[0]} – {r1[1]}</td><td>{r2[0]} – {r2[1]}</td><td>{r3[0]} – {r3[1]}</td></tr>')


for ds in ("AC", "ALL"):
    s = rep(s, row(D2[ds, "NO"], "δ/π", "NO"), row(D3[ds, "NO"], "δ/π", "NO"))
    s = rep(s, row(D2[ds, "IO"], "", "IO"), row(D3[ds, "IO"], "", "IO"))

# the per-panel range charts: the δ/π rows, from its label to the end of the svg
panel_of = {"AC": 'id="rp-bf-p3"', "ALL": 'id="rp-bf-p4"'}
for ds, pid in panel_of.items():
    a = s.index(pid)
    k = s.index('fill="currentColor">δ/π</text>', a)
    e = s.index("</svg>", k)
    blk = s[k:e]
    for o in ("NO", "IO"):
        old, new = D2[ds, o], D3[ds, o]
        for lvl, (r_old, r_new) in (("3σ", (old[5], new[5])), ("1σ", (old[3], new[3]))):
            blk = rep(blk, f"<title>{lvl}: {r_old[0]} – {r_old[1]}  (",
                      f"<title>{lvl}: {r_new[0]} – {r_new[1]}  (")
        blk = rep(blk, f"<title>best fit {old[0]}</title>", f"<title>best fit {new[0]}</title>")
        blk = rep(blk, f">{old[0]}</text>", f">{new[0]}</text>")
    s = s[:k] + blk + s[e:]

# "Our results" table, all data
for o in ("NO", "IO"):
    old, new = D2["ALL", o], D3["ALL", o]
    head = "&delta;/&pi;" if o == "NO" else ""
    acc = "16.3%" if o == "NO" else "7.5%"

    def our(v):
        b, ep, em, r1, r2, r3 = v
        return (f"<tr><td>{head}</td><td>{o}</td><td class='num'>{b}<sup>+{ep}</sup><sub>&minus;{em}</sub></td>"
                f"<td class='num'>{acc}</td><td class='num'>{r1[0]}&ndash;{r1[1]}</td>"
                f"<td class='num'>{r2[0]}&ndash;{r2[1]}</td><td class='num'>{r3[0]}&ndash;{r3[1]}</td></tr>")
    s = rep(s, our(old), our(new))

# ---------------------------------------------------------------- table PDFs: names that say what they hold
for old, new, what in [
    ("osc_table_full_fit_standalone.pdf?v=eab544ee", "bari2026_tables_five_data_sets.pdf?v=eab544ee", "The five data sets, side by side"),
    ("osc_table_combined_fit_standalone.pdf?v=5e539f46", "bari2026_table_all_data.pdf?v=5e539f46", "The final combination alone"),
    ("osc_table_octant_fit_standalone.pdf?v=83d6136c", "bari2026_table_octant.pdf?v=83d6136c", "Octant of θ₂₃"),
    ("osc_tables_all_fit_standalone.pdf?v=d58c2267", "bari2026_tables_complete.pdf?v=d58c2267", "All of the above in one file"),
]:
    s = rep(s, f'<li><a href="release-2026a/tables/{old}">{old.split("?")[0]}</a> — {what}</li>',
            f'<li><a href="release-2026a/tables/{new}">{new.split("?")[0]}</a> — {what}</li>')

# ---------------------------------------------------------------- 6D tables: release assets
n6 = s.count('href="release-2026a/download/bari2026_6D_')
assert n6 == 12, n6
s = s.replace('href="release-2026a/download/bari2026_6D_', 'href="@@6d-2026a@@bari2026_6D_')

# ---------------------------------------------------------------- paths = Table III
s = rep(s, "The first path is the sequence of the data sets on this page.</p>",
        "The first path is the sequence of the data sets on this page. The four paths are Table III of the paper.</p>")

# ---------------------------------------------------------------- what's new, how to cite
s = rep(s, '<div class="nv-d">SK-Gd reactors</div><ul><li>Reactor antineutrinos in Super-Kamiokande with gadolinium',
        '<div class="nv-d">SKrea</div><ul><li>Reactor antineutrinos in Super-Kamiokande with gadolinium')
s = rep(s, '<div class="nv-v"><div class="nv-d">T2K</div><ul><li>The new T2K oscillation results, appearance and disappearance, presented by S. King for the T2K Collaboration, &ldquo;Recent results and perspectives from the T2K experiment&rdquo;, Neutrino 2026, 4 June 2026.</li></ul></div>',
        '<div class="nv-v"><div class="nv-d">SNO+</div><ul><li>Reactor antineutrinos in SNO+, 1.46 kilotonne-years, from the collaboration&rsquo;s paper (Phys. Rev. Lett. 137 (2026) 101807, <a href="https://arxiv.org/abs/2511.11856">arXiv:2511.11856</a>), using directly its &chi;&sup2; maps in (&delta;m&sup2;, &theta;<sub>12</sub>).</li></ul></div>\n'
        '    <div class="nv-v"><div class="nv-d">T2K</div><ul><li>The new T2K oscillation results, appearance and disappearance, presented by S. King for the T2K Collaboration, &ldquo;Recent results and perspectives from the T2K experiment&rdquo;, Neutrino 2026, 4 June 2026, and the first data with the gadolinium-loaded far detector (<a href="https://arxiv.org/abs/2611.32106">arXiv:2611.32106</a>).</li></ul></div>\n'
        '    <div class="nv-v"><div class="nv-d">NO&nu;A</div><ul><li>The NO&nu;A oscillation results presented by Z. Vallari for the NO&nu;A Collaboration, &ldquo;Probing the 3-Flavor paradigm with NOvA&rdquo;, Neutrino 2026.</li></ul></div>')
s = rep(s, '<div class="nv-v"><div class="nv-d">KM3NeT/ORCA6</div>',
        '<div class="nv-v"><div class="nv-d">KM3NeT/ORCA6</div>')
s = rep(s, "JHEP 10 (2024) 206, <a href=\"https://arxiv.org/abs/2408.07015\">arXiv:2408.07015</a>).</li></ul></div>\n  </div>",
        "JHEP 10 (2024) 206, <a href=\"https://arxiv.org/abs/2408.07015\">arXiv:2408.07015</a>; addendum JHEP 10 (2025) 041).</li></ul></div>\n  </div>\n"
        "  <p class=\"lede\" style=\"font-size:14px\">Not included: the MINOS reanalysis with improved beam and interaction models, "
        "and the preliminary updates of the IceCube, Super-Kamiokande atmospheric and KM3NeT data, whose public information is not yet "
        "sufficient for independent fits. Solar model (B23, version MB22m) and gallium cross section (Haxton and Rule) as in our previous analysis.</p>")
i = s.index("<p class=\"lede\">Please cite the paper that accompanies this release; its reference will appear here.")
j = s.index("</code></pre>", i) + len("</code></pre>")
s = (s[:i] + '<p class="lede">Please cite the paper that accompanies this release, '
     'F. Capozzi, E. Lisi, F. Marcone and A. Marrone, <em>Global analysis of neutrino oscillations and mass ordering in the light of JUNO</em>, '
     '@@arxiv-2026a@@:</p>\n  <pre><code>@@bibtex-2026a@@</code></pre>' + s[j:])

# ---------------------------------------------------------------- sections from the paper
S, W, N = "■", "▼", "&ndash;"
rows = [
    ("Solar", "Solar", [S, S, S, N, N, N, N], "|Δm²| averaged away"),
    ("Long-baseline reactor", "LBrea", [S, S, S, N, N, N, N], "|Δm²| averaged away"),
    ("Short-baseline reactor", "SBrea", [W, W, S, S, N, N, N], "Degenerate |Δm²| best fits for α = ±1"),
    ("Medium-baseline reactor", "JUNO", [S, S, S, S, S, N, N], "Non-degenerate |Δm²| best fits for α = ±1"),
    ("Accelerator, disappearance", "ACdis", [W, W, S, S, S, S, S], "Sensitive to cos δ only"),
    ("Accelerator, appearance", "ACapp", [W, W, S, S, S, S, S], "Sensitive to both cos δ and sin δ"),
    ("Accelerator, app. + disapp.", "Accel", [W, W, S, S, S, S, S], "Sensitive to δ (Accel = ACdis + ACapp)"),
    ("Atmospheric", "Atmos", [W, W, S, S, S, S, S], "Sensitive to δ (appearance and disappearance not separable)"),
    ("Solar + LBrea + SBrea", "SolRea", [S, S, S, S, N, N, N], "1st step of every fit sequence"),
    ("SolRea + JUNO", "", [S, S, S, S, S, N, N], "2nd step"),
    ("SolRea + JUNO + ACdis", "", [S, S, S, S, S, S, S], "3rd step, sensitive to cos δ"),
    ("SolRea + JUNO + ACdis + ACapp", "", [S, S, S, S, S, S, S], "4th step, sensitive to δ"),
    ("SolRea + JUNO + Accel + Atmos", "ALL", [S, S, S, S, S, S, S], "5th step: all data"),
]
th = "".join(f'<th scope="col">{h}</th>' for h in
             ["Data set", "Acronym"]
             + [f'<span class="sym">{x}</span>' for x in ("sin²θ₁₂", "δm²", "sin²θ₁₃", "|Δm²|", "α", "sin²θ₂₃", "δ")]
             + ["Comment"])
tb = "".join("<tr>" + f"<td>{a}</td><td>{b}</td>" + "".join(f'<td style="text-align:center">{x}</td>' for x in c)
             + f"<td>{d}</td></tr>" for a, b, c, d in rows)
TABLE_I = f'''<section id="s-sensitivities"><div class="wrap">
  <h2>What each data set can measure</h2>
  <p class="lede">Table I of the paper: &#9632; sensitive, &#9660; weakly sensitive (needs an input for the parameter), &ndash; insensitive; &alpha; = +1 for normal and &minus;1 for inverted ordering. The last five rows are the five data sets of this page. SolRea is the largest combination that cannot tell the two orderings apart.</p>
  <div class="table-scroll" tabindex="0"><table class="data"><thead><tr>{th}</tr></thead><tbody>{tb}</tbody></table></div>
</div></section>
'''


def fig(n, title, sub, cap):
    return f'''<figure class="figure figure--wide" style="margin:1.6rem 0">
<div class="figure__head"><h3>{title}</h3><p>Fig. {int(n)} of the paper &middot; {sub}</p></div>
<img src="release-2026a/figures/paper/fig{n}.png" width="2184" height="1664" alt="Fig. {int(n)} of the paper: {title}" loading="lazy" style="width:100%;height:auto;background:#fff;border-radius:6px">
<p class="cap">{cap}</p></figure>
'''


def pair(a, b, title, cap):
    return f'''<figure class="figure figure--wide" style="margin:1.6rem 0">
<div class="figure__head"><h3>{title}</h3><p>Figs. {int(a)} and {int(b)} of the paper &middot; normal ordering left, inverted right</p></div>
<div style="display:grid;grid-template-columns:1fr 1fr;gap:10px">
<img src="release-2026a/figures/paper/fig{a}.png" width="2184" height="1664" alt="Fig. {int(a)} of the paper: {title}, normal ordering" loading="lazy" style="width:100%;height:auto;background:#fff;border-radius:6px">
<img src="release-2026a/figures/paper/fig{b}.png" width="2184" height="1664" alt="Fig. {int(b)} of the paper: {title}, inverted ordering" loading="lazy" style="width:100%;height:auto;background:#fff;border-radius:6px"></div>
<p class="cap">{cap}</p></figure>
'''


DECON = ('''<section id="s-where-the-ordering-comes-from"><div class="wrap">
  <h2>Where the preference for normal ordering comes from</h2>
  <p class="lede">The 3.9&sigma; of all data comes mostly from the atmospheric data combined with JUNO. Without JUNO the preference drops to 2.7&sigma;; without the atmospheric data, to 2.0&sigma;; without both, to 1.0&sigma;. Without the accelerator data it is still 3.7&sigma; (Table III of the paper and the paths above).</p>
''' + fig("08", "JUNO against the rest of the world", "(&delta;m&sup2;, |&Delta;m&sup2;|) at 1&sigma;",
          "Left: JUNO alone, which favours normal ordering at 0.6&sigma; (&Delta;&chi;&sup2; &asymp; 0.4), and all the other data (ALL&minus;JUNO), which favour it at 2.7&sigma; (&Delta;&chi;&sup2; = 7.37). "
          "The two |&Delta;m&sup2;| determinations are aligned in normal ordering and apart in inverted ordering, so together they disfavour inverted ordering by &Delta;&chi;&sup2; = 15.34, "
          "about twice the sum of the two. Right: all data. The offset in &delta;m&sup2; between JUNO and ALL&minus;JUNO, nearly the same in both orderings, "
          "suggests fluctuations at the 2&sigma; level; one of similar size in |&Delta;m&sup2;| would change the strength of the preference.")
         + fig("05", "JUNO on its own", "no external input, |&Delta;m&sup2;| in [2.3, 2.6]&times;10<sup>&minus;3</sup> eV&sup2;",
               "Left: |&Delta;m&sup2;| against &alpha; taken as a continuous parameter: both physical values, &alpha; = &plusmn;1, are allowed within 1&sigma;. "
               "Middle and right: |&Delta;m&sup2;| and sin&sup2;&theta;<sub>13</sub> for &alpha; = &plusmn;1. JUNO alone sees &theta;<sub>13</sub> &gt; 0 at 3.1&sigma;, "
               "with a best fit sin&sup2;&theta;<sub>13</sub> = 2.8&times;10<sup>&minus;2</sup>, in agreement with the short-baseline reactors.")
         + "</div></section>\n")

FIGS = ('''<section id="s-figures-from-the-paper"><div class="wrap">
  <h2>Figures from the paper</h2>
  <p class="lede">The figures of the paper, with short captions. The synopsis and two-dimensional figures above are drawn from the tables of this release.</p>
''' + fig("01", "The default fit sequence", "N&sigma; for each parameter, the five data sets from top to bottom",
          "From the top: SolRea (N&sigma;<sub>&alpha;</sub> = 0.0), + JUNO (&minus;0.7), + ACdis (+2.0), + ACapp (+2.0), + Atmos (+3.9, all data). "
          "Normal ordering in blue, inverted in red, separated by the offset N&sigma;<sub>&alpha;</sub>.")
        + pair("02", "03", "All data: every pair of parameters",
               "Regions allowed at N&sigma; = 1, 2, 3 for each pair of parameters, with the profiles of the single parameters.")
        + fig("04", "Solar against long-baseline reactors", "(sin&sup2;&theta;<sub>12</sub>, &delta;m&sup2;, sin&sup2;&theta;<sub>13</sub>) at 2&sigma;",
              "Solar and LBrea data, separately and combined. The new SNO+ and SKrea data strengthen the long-standing tension on &delta;m&sup2;: "
              "the combination has an offset N&sigma; &asymp; 2.3. The regions do not depend on the ordering.")
        + pair("06", "07", "SolRea against JUNO",
               "SolRea and JUNO, separately and combined, at 2&sigma;. They agree on &theta;<sub>13</sub>, &theta;<sub>12</sub> and |&Delta;m&sup2;|; "
               "on &delta;m&sup2; they are in tension at N&sigma; &asymp; 2.3 in normal ordering (2.1 in inverted).")
        + pair("09", "10", "JUNO against atmospheric and accelerator data",
               "SolRea + Atmos, SolRea + Accel and JUNO alone, at 2&sigma;, in the planes of (|&Delta;m&sup2;|, sin&sup2;&theta;<sub>23</sub>, &delta;). "
               "The |&Delta;m&sup2;| displacement with respect to JUNO grows from normal to inverted ordering, more for the atmospheric data.")
        + pair("11", "12", "JUNO against single atmospheric experiments",
               "As above, for Super-Kamiokande and IceCube separately.")
        + pair("13", "14", "JUNO against single accelerator experiments",
               "As above, for T2K and NO&nu;A separately. In |&Delta;m&sup2;|, IceCube and NO&nu;A are closer to JUNO in normal ordering, "
               "T2K and, less, Super-Kamiokande in inverted ordering: the ordering cannot be read from the agreement of a single experiment with JUNO.")
        + '''  <p class="cap">Figures from F. Capozzi, E. Lisi, F. Marcone and A. Marrone, <em>Global analysis of neutrino oscillations and mass ordering in the light of JUNO</em>, @@arxiv-2026a@@.</p>
</div></section>
''')

s = rep(s, '<section id="key-numbers"', TABLE_I + '<section id="key-numbers"')
s = rep(s, '<section id="sinossi-sezione"', DECON + '<section id="sinossi-sezione"')
s = rep(s, '<section id="chi2-6d-sezione"', FIGS + '<section id="chi2-6d-sezione"')

assert "SK-Gd" not in s and "12.3%" not in s and "home.ba.infn.it" not in s
OUT.write_text(s, encoding="utf-8")

# ---------------------------------------------------------------- glance.json
g = json.loads((ROOT / "drafts" / "data" / "glance.json").read_text(encoding="utf-8"))
assert g["delta_pi"]["val"] == "1.19" and g["sin2_th23"]["val"] == "0.491"
g["delta_pi"].update(val="1.186", err="&plusmn;0.146")
g["sin2_th23"].update(val="0.4908", err='<span class="ae"><sup>+0.0475</sup><sub>&minus;0.0205</sub></span>')
assert [g[p]["acc"].split("%")[0] for p in ("sin2_th12", "dm2", "sin2_th13", "Dm2", "sin2_th23", "delta_pi")] == \
    ["1.8", "1.0", "2.5", "0.6", "4.4", "16.3"]
OWN.mkdir(parents=True, exist_ok=True)
(OWN / "glance.json").write_text(json.dumps(g, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

# ---------------------------------------------------------------- data cards
c = (ROOT / "drafts" / "build" / "data-release-cards.html").read_text(encoding="utf-8")
assert c.count('href="release-2026a/download/bari2026_6D_') == 12
c = c.replace('href="release-2026a/download/bari2026_6D_', 'href="@@6d-2026a@@bari2026_6D_')
(OWN / "data-cards.html").write_text(c, encoding="utf-8")
print("ok", OUT.relative_to(ROOT), len(s))
