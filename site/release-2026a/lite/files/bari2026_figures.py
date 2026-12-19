#!/usr/bin/env python
"""Source of the notebook cells: turned into .ipynb by make_notebook.py.

Kept as a .py because a notebook is JSON and does not read back in a diff. This
file is the SOURCE; the .ipynb is a product.

It reproduces the 1D and 2D figures of the release READING ONLY the published
files in data/, never the internal grids: this is the test that the release is
self-contained. If a figure here does not come out as in the paper, something is
missing from the published data.
"""

# %% [markdown]
# # Bari Group 2026.a
#
# *After the second JUNO data release.*
# ## Reproducing the figures from the published $\Delta\chi^2$
#
# This notebook uses **only** the files in `data/`. It has no dependency on the
# internal analysis code: if it runs, the release is complete.
#
# **Data sets.** Five, in the order of the analysis: each one adds data to the
# previous one. SolRea = solar + long-baseline reactors (LBrea: KamLAND, SNO+,
# SK-Gd) + short-baseline reactors (SBrea: Daya Bay, RENO, Double Chooz), the
# ordering-blind starting point; then JUNO; the accelerators T2K, NOvA, MINOS
# (ACdis: muon-neutrino disappearance, ACapp: electron-neutrino appearance,
# AC: both); finally the atmospheric data (Atmos: Super-Kamiokande,
# IceCube-DeepCore, KM3NeT/ORCA6), which gives **All data**. SolRea and
# SolRea + JUNO do not constrain $\theta_{23}$ and $\delta$: their files leave
# them out.
#
# **Convention.** Each ordering is referred to its own minimum, so both curves
# start from zero. The ordering preference is the `offset` written in the header
# of every file:
#
# $$\Delta\chi^2_{\rm congiunto,\,IO} = \Delta\chi^2_{\rm IO} + \max(0,\ {\rm offset}),
#   \qquad {\rm offset} = J_{\rm IO}-J_{\rm NO}$$
#
# and $N\sigma=\sqrt{\Delta\chi^2}$ with one degree of freedom.

# %%
import pathlib
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator

# The data live in ../data when working inside the repository, but next to the
# notebook when running under JupyterLite (whose virtual filesystem puts the
# notebook at the root). We try one and fall back to the other rather than
# hardcoding either: otherwise the notebook only runs in one place.
DATA = next((p for p in (pathlib.Path("../data"), pathlib.Path("data"))
             if (p / "bari2026_1D_ALL.npz").exists()), None)
if DATA is None:
    raise SystemExit("data not found: expected in ../data or data/")
_base = DATA.parent if DATA.name == "data" and DATA.parent.name else pathlib.Path("..")
OUT1 = pathlib.Path("figures/1D") if DATA == pathlib.Path("data") else pathlib.Path("../figures/1D")
OUT2 = pathlib.Path("figures/2D") if DATA == pathlib.Path("data") else pathlib.Path("../figures/2D")
OUT1.mkdir(parents=True, exist_ok=True); OUT2.mkdir(parents=True, exist_ok=True)
print(f"data: {DATA}   figures: {OUT1.parent}")

# style of the papers: serif, ticks inward on all sides
plt.rcParams.update({
    "font.family": "serif", "mathtext.fontset": "cm", "font.size": 12,
    "axes.linewidth": 1.0, "xtick.direction": "in", "ytick.direction": "in",
    "xtick.top": True, "ytick.right": True, "figure.dpi": 110,
})
COLOR_NO, COLOR_IO = "#1f4dbf", "#c81919"

# file name -> title, in the order of the analysis
CASES = {"SolRea": "SolRea",
         "SolRea_JUNO": "SolRea + JUNO",
         "SolRea_JUNO_ACdis": "SolRea + JUNO + ACdis",
         "SolRea_JUNO_AC": "SolRea + JUNO + AC",
         "ALL": "All data"}

# label -> (x axis, limits) in the units of the files
PANELS = [
    ("dm2_21",     r"$\delta m^{2}\ [10^{-5}\,\mathrm{eV}^{2}]$", (6.6, 8.4)),
    ("absDm2",     r"$|\Delta m^{2}|\ [10^{-3}\,\mathrm{eV}^{2}]$", (2.30, 2.70)),
    ("delta_over_pi", r"$\delta/\pi$", (0.0, 2.0)),
    ("sin2_th12",  r"$\sin^{2}\theta_{12}$", (0.24, 0.38)),
    ("sin2_th13",  r"$\sin^{2}\theta_{13}$", (0.01, 0.04)),
    ("sin2_th23",  r"$\sin^{2}\theta_{23}$", (0.35, 0.65)),
]

# %% [markdown]
# ### Reading the published data

# %%
def load_1d(caso):
    """{parameter: (values, dchi2_NO, dchi2_IO)}, offset. From the .npz."""
    z = np.load(DATA / f"bari2026_1D_{caso}.npz", allow_pickle=True)
    par = sorted({k.split("__")[0] for k in z.files if "__" in k})
    out = {p: (z[f"{p}__value"], z[f"{p}__dchi2_NO"], z[f"{p}__dchi2_IO"])
           for p in par}
    return out, float(z["offset_IO_minus_NO"])


def load_1d_txt(caso):
    """Same, but from the .txt, for those not using .npz. Same result."""
    import collections
    acc = collections.defaultdict(lambda: ([], [], []))
    off = None
    for line in (DATA / f"bari2026_1D_{caso}.txt").read_text().splitlines():
        if line.startswith("#"):
            if "offset (IO - NO)" in line:
                off = float(line.split("=")[1].split()[0])
            continue
        c = line.split()
        if len(c) != 5 or c[0] == "parameter":
            continue
        v, dn, di = acc[c[0]]
        v.append(float(c[1])); dn.append(float(c[3])); di.append(float(c[4]))
    return {k: (np.array(v), np.array(a), np.array(b))
            for k, (v, a, b) in acc.items()}, off


# check: the two routes must give the same result
_n, _o1 = load_1d("ALL")
_t, _o2 = load_1d_txt("ALL")
# tolerance matched to the 6 digits with which the .txt writes the offset:
# text cannot carry the double precision of the .npz
assert abs(_o1 - _o2) < 1e-5, (_o1, _o2)
for k in _n:
    assert np.allclose(_n[k][0], _t[k][0]) and np.allclose(_n[k][1], _t[k][1], atol=1e-4)
print("npz and txt agree")

# %% [markdown]
# ### Interpolation
#
# The curves in the papers are interpolated with **PCHIP on the $\chi^2$**,
# never on $\sqrt{\Delta\chi^2}$: the square root has infinite derivative at
# the minimum, so interpolating $N\sigma$ would round off the cusp of the V
# exactly where it must stay sharp. PCHIP rather than a cubic spline because it
# is piecewise monotone and cannot overshoot.
#
# $\delta_{CP}$ is **cyclic**: one period is tiled on each side before
# interpolating, otherwise the curve has free slopes at the endpoints and
# allowed regions crossing $2\pi$ get truncated instead of closing.

# %%
def smooth(x, y, n=600, period=None):
    from scipy.interpolate import PchipInterpolator
    x = np.asarray(x, float); y = np.asarray(y, float)
    o = np.argsort(x); x, y = x[o], y[o]
    if len(x) < 4:
        return x, y
    if period:
        if abs((x[-1] - x[0]) - period) < 1e-9:      # duplicated node
            y = y.copy(); y[0] = 0.5 * (y[0] + y[-1]); x, y = x[:-1], y[:-1]
        xx = np.concatenate([x - period, x, x + period])
        yy = np.concatenate([y, y, y])
        xf = np.linspace(x[0], x[0] + period, n)
        return xf, np.clip(PchipInterpolator(xx, yy)(xf), 0, None)
    xf = np.linspace(x[0], x[-1], n)
    return xf, np.clip(PchipInterpolator(x, y)(xf), 0, None)


# %% [markdown]
# ## 1D figures — six-panel synopses

# %%
def synopsis(caso, save=True):
    prof, off = load_1d(caso)
    fig, axes = plt.subplots(2, 3, figsize=(13.5, 8.2), gridspec_kw=dict(
        left=.07, right=.98, bottom=.09, top=.93, wspace=.26, hspace=.30))
    for ax, (par, xlab, xlim) in zip(axes.flat, PANELS):
        if par not in prof:                       # theta23, delta in SolRea, SolRea + JUNO
            ax.set_xlim(*xlim); ax.set_ylim(0, 5); ax.set_yticks([])
            ax.set_xlabel(xlab)
            ax.text(.5, .5, "not constrained\nby this data set", ha="center", va="center",
                    transform=ax.transAxes, color="0.4", fontsize=12)
            continue
        x, dn, di = prof[par]
        per = 2.0 if par == "delta_over_pi" else None
        # The published data are chi2 - J, with J the ABSOLUTE minimum over all
        # parameters. A 1D profile along a 25-41 node grid does not reach it
        # exactly: the true minimum falls BETWEEN nodes, leaving a floor of
        # ~0.02-0.09 in Dchi2 that the square root turns into a visible
        # 0.1-0.3 sigma. The figures in the papers remove that gap by rebasing
        # each panel to its own node minimum and adding the ordering offset back,
        # so the favoured ordering touches exactly zero and the disfavoured one
        # rests on sqrt(offset). We do the same here, to reproduce them faithfully.
        shape_no = dn - np.nanmin(dn) + max(0.0, -off)
        shape_io = di - np.nanmin(di) + max(0.0, off)
        for d, col, lab in ((shape_no, COLOR_NO, "NO"),
                            (shape_io, COLOR_IO, "IO")):
            xs, cs = smooth(x, d, period=per)
            ax.plot(xs, np.sqrt(np.clip(cs, 0, None)), color=col, lw=1.8, label=lab)
        for yv in (1, 2, 3, 4):
            ax.axhline(yv, ls="--", lw=.8, color="0.4")
        ax.set_xlim(*xlim); ax.set_ylim(0, 5)
        ax.set_xlabel(xlab); ax.set_ylabel(r"N$\sigma$")
    axes.flat[0].legend(loc="upper right", fontsize=10)
    fig.suptitle(CASES[caso], fontsize=15, y=.985)
    if save:
        for ext in ("pdf", "png"):
            fig.savefig(OUT1 / f"bari2026_1D_{caso}.{ext}", dpi=200,
                        bbox_inches="tight")
    return fig


for _c in CASES:
    synopsis(_c)
    print(f"saved 1D synopsis {_c}")

# %% [markdown]
# ## 2D figures — contours in the planes of the papers
#
# Contours at $\Delta\chi^2=1,4,9$, i.e. $N\sigma=1,2,3$ with one degree of
# freedom: $1\sigma$ magenta dashed, $2\sigma$ blue solid, $3\sigma$ black
# dotted. Each ordering is minimised to its own minimum.

# %%
LEVELS = [(1.0, "#d02090", "--"), (4.0, "#1f4dbf", "-"), (9.0, "#111111", ":")]
# plane -> (x label, y label, x limits, y limits, x ticks, y ticks)
# Limits COMMON to all the columns of a figure, so that the data sets can be
# compared by eye.
# The ticks are FIXED, not automatic: with a tight wspace MaxNLocator puts a tick
# on the right edge of one panel and one on the left edge of the next, and the
# two labels overlap ("0.65" and "0.35" become "0.6535").
PLANES = {
    "s23_s13":      (r"$\sin^{2}\theta_{23}$", r"$\sin^{2}\theta_{13}$",
                     (0.30, 0.70), (0.010, 0.040),
                     [0.4, 0.5, 0.6], [0.015, 0.025, 0.035]),
    "s23_dm2atm":   (r"$\sin^{2}\theta_{23}$", r"$|\Delta m^{2}|\ [10^{-3}\,\mathrm{eV}^{2}]$",
                     (0.30, 0.70), (2.20, 2.70),
                     [0.4, 0.5, 0.6], [2.3, 2.4, 2.5, 2.6]),
    "s23_delta":    (r"$\sin^{2}\theta_{23}$", r"$\delta/\pi$",
                     (0.30, 0.70), (0.0, 2.0),
                     [0.4, 0.5, 0.6], [0.5, 1.0, 1.5]),
    "dm2ee_dm2sol": (r"$\Delta m^{2}_{ee}\ [10^{-3}\,\mathrm{eV}^{2}]$",
                     r"$\delta m^{2}\ [10^{-5}\,\mathrm{eV}^{2}]$",
                     (2.30, 2.70), (6.6, 8.4),
                     [2.4, 2.5, 2.6], [7.0, 7.5, 8.0]),
    "s12_dm2sol":   (r"$\sin^{2}\theta_{12}$", r"$\delta m^{2}\ [10^{-5}\,\mathrm{eV}^{2}]$",
                     (0.24, 0.38), (6.6, 8.4),
                     [0.28, 0.32, 0.36], [7.0, 7.5, 8.0]),
}


def load_2d(caso):
    return np.load(DATA / f"bari2026_2D_{caso}.npz", allow_pickle=True)


def plane_2d(nome, save=True):
    """One figure per plane: one column per data set that constrains the plane
    (five, or three for the planes with theta23 or delta), two rows (orderings)."""
    casi = [c for c in CASES if f"{nome}__NO__dchi2" in load_2d(c).files]
    n = len(casi)
    fig, axes = plt.subplots(2, n, figsize=(4.6 * n, 8.8), squeeze=False,
                             gridspec_kw=dict(left=.08, right=.92, bottom=.08,
                                              top=.93, wspace=.05, hspace=.05))
    xlab, ylab, xlim, ylim, xt, yt = PLANES[nome]
    for c, caso in enumerate(casi):
        z = load_2d(caso)
        for r, h in enumerate(("NO", "IO")):
            ax = axes[r][c]
            k = f"{nome}__{h}__"
            if f"{k}dchi2" not in z.files:
                ax.set_visible(False); continue
            x, y, Z = z[f"{k}x"], z[f"{k}y"], z[f"{k}dchi2"]
            Z = Z - np.nanmin(Z)
            Zt = Z if Z.shape == (len(y), len(x)) else Z.T
            X, Y = np.meshgrid(x, y)
            for lev, col, ls in LEVELS:
                ax.contour(X, Y, Zt, levels=[lev], colors=col,
                           linestyles=ls, linewidths=1.4)
            iy, ix = np.unravel_index(int(np.nanargmin(Zt)), Zt.shape)
            ax.plot(x[ix], y[iy], "kx", ms=6, mew=1.3)
            ax.set_xlim(*xlim); ax.set_ylim(*ylim)
            ax.set_xticks(xt); ax.set_yticks(yt)
            ax.tick_params(direction="in", top=True, right=True)
            if r == 0:
                ax.set_title(CASES[caso], fontsize=11)
            if r == 1:
                ax.set_xlabel(xlab)
            else:
                ax.set_xticklabels([])
            if c == 0:
                ax.set_ylabel(ylab)
            else:
                ax.set_yticklabels([])
            if c == n - 1:
                ax.text(1.03, .5, "Normal Ordering" if h == "NO" else "Inverted Ordering",
                        transform=ax.transAxes, rotation=270, va="center", fontsize=10)
    if save:
        for ext in ("pdf", "png"):
            fig.savefig(OUT2 / f"bari2026_2D_{nome}.{ext}", dpi=200,
                        bbox_inches="tight")
    return fig


for _p in PLANES:
    plane_2d(_p)
    print(f"saved 2D plane {_p}")

# %% [markdown]
# ## The mass ordering
#
# It is the one number that **cannot** be read off the curves, because both start
# from zero: it lives in the offset.

# %%
print(f"{'data set':<40s} {'offset (IO-NO)':>15s} {'preference':>14s}")
for _c in CASES:
    _, _o = load_1d(_c)
    print(f"{CASES[_c]:<40s} {_o:>+15.3f} "
          f"{('NO' if _o > 0 else 'IO') + f' {abs(_o) ** 0.5:.2f}σ':>14s}")
