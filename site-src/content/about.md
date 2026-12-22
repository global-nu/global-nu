---
title: About
head_title: About the Bari global analysis, and how to cite it — global-nu
url: about.html
description: >-
  Who publishes global-nu.org, what a global analysis is, and how to cite the
  releases.
katex: false
---

<section class="hero">
  <div class="wrap hero__in">
    <p class="kicker">About</p>
    <h1>About this site</h1>
    <p class="lede">A site of the Bari group, built to put our global analyses
    of neutrino oscillation data — and the material around them — where the
    community can actually use them.</p>
  </div>
</section>

::: section

::: split

::: prose

## The group

<!-- This list is the group, not a paper's author list, and the two are not
     the same thing: a release may be written with collaborators from outside
     Bari, and those belong in the paragraph below, named with the paper they
     joined. Add someone to the list only when they sign a release with a Bari
     affiliation — Università di Bari or INFN Bari. Checked by
     tools/tests/test_group_membership.py, which also holds the rule. -->
The global analyses published here are the work of the Bari group:

<p class="group-list"><strong>Francesco Capozzi</strong> (L’Aquila and INFN
LNGS), <strong>Eligio Lisi</strong> (INFN Bari), <strong>Francesco
Marcone</strong> (Università di Bari and INFN Bari) and <strong><a
href="https://home.ba.infn.it/~marrone/">Antonio Marrone</a></strong> (Università di Bari and INFN Bari).</p>

Antonio Palazzo (Università di Bari and INFN Bari) was a member of the group
and collaborated on its earlier global analyses, up to the 2026 update of the
(1, 2) sector.

The most recent release, Bari Release 2026.a, @@arxiv-2026a@@, is a full
release by the four members listed above. The update before it,
<a href="https://doi.org/10.1103/cxqw-1bty">Phys. Rev. D 114, 016026
(2026)</a>, revises the (1, 2) sector alone and is by those four with Antonio
Palazzo. The previous full release,
<a href="https://doi.org/10.1103/PhysRevD.111.093006">Phys. Rev. D 111, 093006
(2025)</a>, was written with Antonio Palazzo and the cosmologists
<strong>William Giarè</strong> (Sheffield) and <strong>Alessandro
Melchiorri</strong> (Roma “La Sapienza” and INFN Roma I). What to cite is
always the author list of the paper the numbers come from; the list above is
the group.

The series of analyses goes back to the early 2000s; the
[parameter history](history.html) page traces it release by release.

## What a global analysis is

Every oscillation experiment measures a projection of the same six-parameter
space, and each is blind to directions the others constrain. A global analysis
combines them into a single χ² — solar, atmospheric, reactor and accelerator
data, with cosmological constraints where relevant — and reports the parameters
with the correlations intact. That combination is what this site publishes.

:::

<div>

<div class="callout" id="cite">
<h4>How to cite</h4>
<p>If you use the numbers or the files of Bari Release 2026.a, please cite
its paper, @@arxiv-2026a@@:</p>
<pre style="overflow-x:auto;font-family:var(--mono);font-size:.78rem;line-height:1.5;margin:.6rem 0 0"><code>@@bibtex-2026a@@</code></pre>
<p>For the numbers of an earlier release, cite the paper they come from; for
the 2025 full release:</p>
<pre style="overflow-x:auto;font-family:var(--mono);font-size:.78rem;line-height:1.5;margin:.6rem 0 0"><code>@article{Capozzi:2025wyn,
  author  = {Capozzi, Francesco and Giar\`e, William
             and Lisi, Eligio and Marrone, Antonio
             and Melchiorri, Alessandro and Palazzo, Antonio},
  title   = {{Neutrino masses and mixing:
             Entering the era of subpercent precision}},
  journal = {Phys. Rev. D},
  volume  = {111},
  number  = {9},
  pages   = {093006},
  year    = {2025},
  doi     = {10.1103/PhysRevD.111.093006},
  eprint  = {2503.07752},
  archivePrefix = {arXiv},
  primaryClass  = {hep-ph}
}</code></pre>
<p class="small" style="margin-top:.7rem">The INSPIRE record carries the
authoritative key and an always-current BibTeX entry:
<a href="https://inspirehep.net/literature?q=arxiv:2503.07752">look it up on
INSPIRE</a> (2025 release).</p>
</div>

<div class="callout" style="margin-top:1.3rem">
<h4>Automatically generated pages</h4>
<p>Three pages are rebuilt every morning by a job on our own machine, and each
one carries a notice saying so. The <a href="digest.html">arXiv digest</a> and
the <a href="conferences.html">conference calendar</a> are produced by a script
from the arXiv and Indico APIs, with no model involved at any point. The
<a href="news.html">news</a> page is different: its summaries are written by a
language model from fetched records, and every citation in them is checked
against those records before the page is written. All three may contain
errors, and none is a substitute for the sources it links to.</p>
<p>The <a href="results.html">results</a> and the
<a href="history.html">parameter history</a> are not part of that job. The
numbers of the current release are read from the output of the analysis; those
of the earlier releases and of the other groups are transcribed from the
published tables and checked against the papers.</p>
</div>

</div>

:::

:::

::: section alt glow

::: split
::: prose

## Contact

Dipartimento Interuniversitario di Fisica “Michelangelo Merlin”, Via Amendola 173,
<!-- Postcode 70126, confirmed by Antonio on 2026-08-14. A pre-launch audit
     could not source it: UniBa serves crawlers a stub, INFN Bari publishes a
     different street (Via Orabona 4, 70125), and OpenStreetMap returns 70121
     and 74126 for Via Amendola. It is what the group's own papers print, and
     it is the address of the person who works there. Do not "correct" it from
     a web search. -->
70126 Bari, Italy — Università degli Studi di Bari “Aldo Moro” and INFN Sezione
di Bari.

Write to <a href="mailto:antonio.marrone@ba.infn.it">antonio.marrone@ba.infn.it</a>.

:::
::: prose

## How this site is built

Static pages, no server-side code. Every font, stylesheet and script needed to
read them is served from this domain. The literature [search](search.html) runs
entirely in your browser: what you type goes directly from you to the
databases, and never to this site.

## Privacy and cookies {: #privacy }

Visits and downloads are counted with GoatCounter, without cookies and without
tracking individuals: one counting request per pageview, and one with the
file's name when you download a file, to <code>global-nu.goatcounter.com</code>.

If you accept the cookie notice, and only then, the pages also load Google
Analytics, which tells us how many people use the site, from which countries,
and which pages they read. It sets two cookies, <code>_ga</code> and
<code>_ga_P7FR0VKTZ6</code>, which last up to six months, and sends Google the
address and title of the page, the site you came from, the links and files you
open, and technical data about your browser and connection. Google may process
these data outside the European Union. Advertising features are switched off.
Google explains its side in its
<a href="https://policies.google.com/technologies/partner-sites">privacy
information</a>.

Your choice is remembered in your browser for six months. To change it, use
“Cookie settings” at the bottom of any page: rejecting stops Google Analytics
and deletes its cookies. The site works the same either way. For questions, or
to exercise your data protection rights, write to the address above.

## Licensing {: #licence }

Not one licence for everything. The parameter register and the data files it
is exported to are published under
<a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>: use them,
crediting this site and citing the paper each number came from. The text of
these pages and the code that builds them are all rights reserved. Figures
reproduced from published papers, and the photographs on the map, travel under
their own terms, credited beside each one — a figure from
<a href="https://doi.org/10.1103/PhysRevD.111.093006">Phys. Rev. D 111,
093006</a> is here under the CC BY 4.0 licence of the paper, and a CC BY-SA
photograph stays CC BY-SA.

:::
:::

:::
