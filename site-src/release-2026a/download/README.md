# Bari Group 2026.a — Δχ² tables of the global neutrino oscillation analysis

Release **2026.a**, after the second JUNO data release.

**Everything is plain text, one row per point**: the values of the parameters, then
Δχ² for normal ordering (NO) and for inverted ordering (IO). Every file begins with a
header (lines starting with `#`) that says what each column is.

## 1. Which file

The analysis is presented as five data sets, each one adding data to the previous one,
from the ordering-blind starting point SolRea to the final combination, all data.
Choose the data set (row) and how many parameters you need (column). The full 6D table
is given for the final combination and for all data except JUNO (see below).

| data set | contains | 1D profiles | 2D profiles | 6D Δχ² |
|---|---|---|---|---|
| **All data** (final combination) | SolRea + JUNO + ACdis + ACapp + Atmos | `bari2026_1D_ALL.txt.gz` | `bari2026_2D_ALL.txt.gz` | `bari2026_6D_ALL_Dm2.txt.xz` (or `.gz`) |
| **All data − JUNO** | SolRea + ACdis + ACapp + Atmos | — | — | `bari2026_6D_ALLnoJUNO_Dm2.txt.xz` (or `.gz`) |
| **SolRea + JUNO + AC** | SolRea + JUNO + ACdis + ACapp | `bari2026_1D_SolRea_JUNO_AC.txt.gz` | `bari2026_2D_SolRea_JUNO_AC.txt.gz` | — |
| **SolRea + JUNO + ACdis** | SolRea + JUNO + ACdis | `bari2026_1D_SolRea_JUNO_ACdis.txt.gz` | `bari2026_2D_SolRea_JUNO_ACdis.txt.gz` | — |
| **SolRea + JUNO** | SolRea + JUNO | `bari2026_1D_SolRea_JUNO.txt.gz` | `bari2026_2D_SolRea_JUNO.txt.gz` | — |
| **SolRea** | Solar + LBrea + SBrea | `bari2026_1D_SolRea.txt.gz` | `bari2026_2D_SolRea.txt.gz` | — |

**Choose the atmospheric splitting.** The 2D and 6D files above use our variable |Δm²|.
Each also exists with |Δm²₃₁| or |Δm²₃₂| in its place: add `_Dm2_31` or `_Dm2_32` to the
name, e.g. `bari2026_2D_ALL_Dm2_31.txt.gz`, `bari2026_6D_ALL_Dm2_32.txt.xz` (the 6D file
in our variable is `bari2026_6D_ALL_Dm2.txt.xz`). The 1D files contain all of them.
See section 4 for how the variables are related.

**All data − JUNO** is the final combination with JUNO left out, given only as a 6D table
so that a JUNO likelihood of your own can be added to it (section 5).

What the tags mean:

| tag | experiments |
|---|---|
| Solar | solar neutrinos: Cl, Ga, Super-Kamiokande, SNO, Borexino |
| LBrea | long-baseline reactors: KamLAND, SNO+, SKrea (reactor antineutrinos in Super-Kamiokande with gadolinium) |
| SBrea | short-baseline reactors: Daya Bay, RENO, Double Chooz |
| SolRea | Solar + LBrea + SBrea: the starting point, which does not distinguish the two orderings |
| JUNO | JUNO, second data release |
| ACdis, ACapp, AC | accelerators T2K, NOvA, MINOS: muon-neutrino disappearance, electron-neutrino appearance, both |
| Atmos | atmospheric: Super-Kamiokande, IceCube-DeepCore, KM3NeT/ORCA6 |

**Parameters not constrained.** SolRea and SolRea + JUNO do not constrain sin²θ₂₃ and δ_CP:
their 1D files leave them out, and their 2D files contain only the 9 planes without them.
In SolRea + JUNO + ACdis, δ_CP stays below Δχ² = 4 over the whole circle in both orderings:
its profile is in the file, but the summary table reports it as not constrained.

## 2. Read a file

Python (pandas reads `.gz` and `.xz` directly):

```python
import pandas as pd
t = pd.read_csv("bari2026_6D_ALL_Dm2.txt.xz", sep=r"\s+", comment="#")
t.columns            # sin2_th12 dm2_21 sin2_th13 absDm2 sin2_th23 delta_over_pi Dchi2_NO Dchi2_IO
t[t.Dchi2_NO < 1]    # the points with Delta chi^2 < 1 from the NO best fit
```

Any other language: decompress (`gunzip -k file.gz`, `xz -dk file.xz`; on Windows,
7-Zip), skip the lines starting with `#`, read the columns.

**.gz or .xz?** Both are compressed plain text. `.gz` opens everywhere, with a double
click. `.xz` is about half the size. The 6D tables come in both.

## 3. The columns

| column | parameter | unit |
|---|---|---|
| `sin2_th12`, `sin2_th13`, `sin2_th23` | sin²θ₁₂, sin²θ₁₃, sin²θ₂₃ | — |
| `dm2_21` | δm² = m₂² − m₁² | 10⁻⁵ eV² |
| `absDm2` | \|Δm²\| = \|Δm²₃₁ + Δm²₃₂\| / 2, **our** variable | 10⁻³ eV² |
| `absDm2_31` | \|Δm²₃₁\| = \|m₃² − m₁²\| | 10⁻³ eV² |
| `absDm2_32` | \|Δm²₃₂\| = \|m₃² − m₂²\| | 10⁻³ eV² |
| `absDm2_ee` | \|Δm²_ee\| (1D and three 2D planes) | 10⁻³ eV² |
| `delta_over_pi` | δ_CP / π, periodic (2 ≡ 0) | — |
| `Dchi2_NO`, `Dchi2_IO` | Δχ² for normal and for inverted ordering | — |

## 4. Two things to know before using the numbers

**Baseline.** `Dchi2_NO` is 0 at the NO best fit, `Dchi2_IO` is 0 at the IO best fit:
each ordering is referred to its own minimum. How much one ordering is preferred over
the other is the **offset**, written in every header:

    offset = χ²_min(IO) − χ²_min(NO)        positive: NO favoured

To put NO and IO on one scale (Δχ² from the overall best fit), add `max(0, −offset)` to
`Dchi2_NO` and `max(0, offset)` to `Dchi2_IO`. The header gives the two numbers to add.

**|Δm²|, |Δm²₃₁| or |Δm²₃₂|.** With their signs (positive in NO, negative in IO),

    Δm² = m₃² − (m₁² + m₂²)/2        Δm²₃₁ = Δm² + δm²/2        Δm²₃₂ = Δm² − δm²/2

in both orderings. The files give magnitudes, so the relation depends on the ordering:

    NO:  |Δm²₃₁| = |Δm²| + δm²/2      |Δm²₃₂| = |Δm²| − δm²/2
    IO:  |Δm²₃₁| = |Δm²| − δm²/2      |Δm²₃₂| = |Δm²| + δm²/2

with δm² in the same units, i.e. `dm2_21/100` in 10⁻³ eV². Example, all data, IO best fit:
|Δm²| = 2.4810 and δm² = 7.439 × 10⁻⁵ eV² give |Δm²₃₁| = 2.4810 − 0.0372 = 2.4438 and
|Δm²₃₂| = 2.4810 + 0.0372 = 2.5182 (10⁻³ eV²).
The variables carry the same information, but their **profiles are computed exactly in
each variable**: at every value of |Δm²₃₁| (or |Δm²₃₂|) the χ² is minimised over all
the other parameters, δm² included. The 2D files in |Δm²₃₁| and |Δm²₃₂| are such
profiles, not shifted copies; the 6D tables are the same χ² read in the other variable.

## 5. What is in each file

**1D** (`bari2026_1D_<set>.txt.gz`). One row per node: `parameter value unit Dchi2_NO
Dchi2_IO`, for the six parameters (four for SolRea and SolRea + JUNO) and for |Δm²₃₁|, |Δm²₃₂| and |Δm²_ee|. These are exactly the
nodes our 1D figures are drawn from. Each row is a **profile**: all other parameters and
all nuisance parameters are minimised. One degree of freedom: Δχ² = 1, 4, 9 for 1, 2, 3σ.

**2D** (`bari2026_2D_<set>.txt.gz`; `bari2026_2D_<set>_Dm2_31.txt.gz` and
`bari2026_2D_<set>_Dm2_32.txt.gz` with |Δm²₃₁| or |Δm²₃₂| in place of |Δm²|: planes
`dm231_*` / `dm232_*` instead of `dm2atm_*`, the other planes identical). All 18 planes in one file, one row per node:
`plane x y Dchi2_NO Dchi2_IO`. The header lists, for each plane, which parameters are x
and y. These are exactly the nodes our 2D figures are drawn from. Profiles: our figures
draw the contours at Δχ² = 1, 4, 9, whose projections on either axis are the 1, 2, 3σ
ranges of the 1D profiles; joint two-parameter regions (two degrees of freedom) would be
Δχ² = 2.30, 6.18, 11.83. SolRea and SolRea + JUNO: 9 planes (no θ₂₃, no δ_CP).

**6D** (`bari2026_6D_<ALL|ALLnoJUNO>_<Dm2|Dm2_31|Dm2_32>.txt.xz`, all data and all data
− JUNO). The whole χ², not a projection: one row
per point of a six-dimensional grid,
`sin2_th12 dm2_21 sin2_th13 absDm2 sin2_th23 delta_over_pi Dchi2_NO Dchi2_IO`
(or `absDm2_31`, `absDm2_32` in the 4th column). Only the nuisance parameters are minimised.

* The grid is centred on the NO best fit. For sin²θ₁₂, δm², sin²θ₁₃ and the atmospheric
  splitting: 21 values, the best fit and 10 below and 10 above it, out to where the 1D
  profile reaches Δχ² = 25 (5σ) in NO or in IO (for |Δm²₃₁| and |Δm²₃₂|, which must also
  reach the IO region, the same step on both sides: more than 10 values below for
  |Δm²₃₁|, more than 10 above for |Δm²₃₂|). sin²θ₂₃: 38 evenly
  spaced values over its 5σ range (both octants). δ_CP: 40 values over the whole circle,
  in steps of 0.05π. Every axis passes through the NO best fit rounded to the printed
  digits, so **that point is a row of the table, with `Dchi2_NO` ≈ 0.01** (the rounding;
  the exact minimum is 0). The IO best fit is not a grid point: the smallest `Dchi2_IO` in
  the table is about 0.2. The header gives both numbers.
* Only the points with `Dchi2_NO ≤ 25` or `Dchi2_IO ≤ 25` are kept (the rest of the box is
  far outside any allowed region), so near the edges of the box some grid values appear in
  no row. The exact ranges and the number of rows are in the header.
* Where a point lies outside the region we tabulate for one ordering (always beyond 6σ
  for that ordering; the row is there because of the other one), its Δχ² is extrapolated
  linearly in √Δχ². There is no `nan` and no `inf` anywhere.
* The values are interpolated (multilinearly) from our full 6D χ², accurate to about
  0.01 in Δχ². The coordinates are printed with the digits needed to tell grid points
  apart, and Δχ² is computed at exactly the printed point.
* **All data − JUNO** (`bari2026_6D_ALLnoJUNO_*`): the same construction for the final
  combination without the JUNO term, with its own grid and best fits. In our analysis
  JUNO shares no nuisance parameter with the other data, so a JUNO χ² is simply added,
  for each ordering h: χ²_h = `Dchi2_h` + base_h + χ²_JUNO,h, with base_NO = 0 and
  base_IO = the offset in the header. The JUNO χ² depends on the first four columns only;
  use it in the atmospheric variable of the file. The grid step is about half a standard
  deviation of this data set: where the JUNO likelihood is narrower (sin²θ₁₂, δm²),
  interpolate the table rather than using its grid points only. Without JUNO the δm²
  range stops at the upper edge of our scan, 8.498 × 10⁻⁵ eV², where Δχ² ≈ 22 (stated in
  the header).

## 6. Other files

| file | what |
|---|---|
| `bari2026_summary.csv` | best fit, 1σ errors and 1/2/3σ ranges: 5 data sets × 2 orderings × 8 quantities (the six parameters, \|Δm²₃₁\| and \|Δm²₃₂\|), one row each (empty values and a note where a parameter is not constrained) |
| `bari2026_summary_tables.pdf` | the same numbers as typeset tables |
| `bari2026_figures.zip` | all the figures of the release page, PNG and PDF |
| `bari2026_2026a_complete.zip` | the 1D and 2D tables also as numpy `.npz` and one text file per 2D plane, the notebook that redraws every figure, the tables of best fits and ranges (PDF, JSON), this README |
| `SHA256SUMS.txt` | checksums: `sha256sum -c --ignore-missing SHA256SUMS.txt` (macOS: `shasum -a 256 -c`) |

## Citation

If you use these tables, please cite the paper of this release:

F. Capozzi, E. Lisi, F. Marcone, A. Marrone, *Global analysis of neutrino oscillations
and mass ordering in the light of JUNO*, [arXiv:2612.34662](https://arxiv.org/abs/2612.34662) [hep-ph].

The release page, with figures, updates and the BibTeX entry, is
https://global-nu.org/results.html
