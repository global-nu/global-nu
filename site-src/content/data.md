---
title: Data
head_title: Data — Δχ² tables and neutrino oscillation parameters — global-nu
url: data.html
description: >-
  Data files of the Bari global analysis of neutrino oscillation data: the
  Δχ² tables of the current release and the register of published global
  fits, as plain text, CSV and JSON. CC BY 4.0.
katex: false
---

<section class="hero hero--compact">
  <div class="wrap hero__in">
    <p class="kicker">Data</p>
    <h1>Data files</h1>
    <p class="lede">Everything behind the Bari global analysis, free to
    download: the Δχ² of every data set, from one-parameter profiles to the
    full six-dimensional tables, and every global fit published since 2001.
    Plain files, documented line by line, ready to load. CC&nbsp;BY&nbsp;4.0.</p>
  </div>
</section>

::: section #what

<div class="section-head">
  <h2>What you can download</h2>
  <p>not just our best fits: the χ² itself, so you can redo, combine and extend the analysis</p>
</div>

<div class="cards cards--2">
  <a class="card" href="#current">
    <span class="card__tag">Release 2026.a</span>
    <h3>Five data sets, step by step</h3>
    <p>From solar and reactor data alone up to all data, adding JUNO, the
    accelerators and the atmospheric data in turn: see what each group of
    experiments does to every parameter and to the mass ordering.</p>
    <ul class="card__list">
      <li>1D Δχ² profiles of up to 9 parameters</li>
      <li>2D Δχ² maps on up to 18 planes of two parameters</li>
      <li>both orderings, with the offset between them</li>
    </ul>
  </a>
  <a class="card card--2" href="#current">
    <span class="card__tag">Full tables</span>
    <h3>The six-dimensional tables</h3>
    <p>Δχ² on the whole grid of the six oscillation parameters, for all data
    and for all data except JUNO, ready to be combined with a JUNO likelihood
    of your own or with any new measurement.</p>
    <ul class="card__list">
      <li>in three variables for the large splitting: Δm², Δm²₃₁, Δm²₃₂</li>
      <li>compressed as .xz or .gz</li>
      <li>no profiling done for you: every correlation is kept</li>
    </ul>
  </a>
  <a class="card card--3" href="#current">
    <span class="card__tag">Ready to use</span>
    <h3>Open, documented, plain</h3>
    <p>Plain text, one row per point, and every file opens with a header that
    says what each column is. A short guide explains how the files are laid
    out.</p>
    <ul class="card__list">
      <li>pandas and NumPy read the compressed files directly</li>
      <li>best fits and ranges as CSV, the tables as PDF</li>
      <li>the figures, and all 1D and 2D files, as archives</li>
    </ul>
  </a>
  <a class="card card--4" href="#register">
    <span class="card__tag">Since 2001</span>
    <h3>Every published global fit</h3>
    <p>The register of the Bari, NuFit and Valencia analyses: each value as
    its paper printed it, the same value in one common convention, and the
    table it comes from.</p>
    <ul class="card__list">
      <li>CSV and JSON, one row per value</li>
      <li>conversions between conventions stated row by row</li>
      <li>the same data drawn on the Parameter history page</li>
    </ul>
  </a>
</div>

:::

::: section alt glow #current

<div class="section-head">
  <h2>Current release</h2>
</div>

<!--include:data-main-->

:::

::: section #register

<div class="section-head">
  <h2>Parameter register</h2>
  <p>every published global fit — Bari, NuFit, Valencia — with its source</p>
</div>

<div class="dset__files">
  <a class="dfile" href="data/history.csv" download><span class="dfile__l">All published fits</span><span class="dfile__m">.csv</span></a>
  <a class="dfile" href="data/history.json" download><span class="dfile__l">All published fits</span><span class="dfile__m">.json</span></a>
  <a class="dfile dfile--doc" href="history.html#data"><span class="dfile__l">What each column means</span><span class="dfile__m">→</span></a>
</div>

:::

::: section alt #releases

<div class="section-head">
  <h2>Earlier releases</h2>
  <p>their tables are in the papers</p>
</div>

<!--include:data-releases-->

:::
