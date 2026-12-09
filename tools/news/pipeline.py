"""The daily run. One entry point for the LaunchAgent and for the CLI.

    python3 -m tools.news.pipeline [--dry-run] [--no-ai] [--no-build]

The automatic run and the manual one go through `run()`; there is no second
code path that could drift from the first.

Order matters and is not arbitrary:

    fetch -> synthesise -> link-check -> render -> build

Link-checking sits before rendering, so a dead link is dropped rather than
published. There is deliberately no publish step yet: this site is developed
locally and goes to GitHub Pages at launch (Phase 4), at which point a commit
and push are appended here and nowhere else.

A step that fails is logged and skipped; the pages it would have written keep
yesterday's content, with yesterday's timestamp visible on them. A half-built
page is worse than a stale one.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import os
import re
import subprocess
import sys
import time

from . import affinity
from . import cache, conferences as conf_mod, fetch_arxiv, fetch_feeds
from . import archive, eventdates, fetch_indico, fetch_inspire, fetch_nu_unbound, linkcheck, render
from . import state, synthesize
from .common import ROOT, get_logger, load_config, now_iso
from . import landmark
from .lock import LockBusy, run_lock

# What the Experiments narrative may be written from. Deliberately WIDER than
# render.EXPERIMENTAL_CATS, which splits the digest's two streams: a result
# worth writing about counts whichever list it was filed under, and
# astro-ph.HE is where neutrino-telescope results appear. The two constants
# used to be one, which is how every astro-ph.HE preprint — theory included —
# ended up filed as "Experimental" on the digest page.
EXPERIMENT_POOL_CATS = ("hep-ex", "nucl-ex", "physics.ins-det", "astro-ph.HE")


def _safe(step: str, fn, log, default):
    """Run a fetch step; never let one source take the whole run down."""
    try:
        return fn()
    except Exception as exc:                                  # noqa: BLE001
        log.warning("%s: failed (%s: %s)", step, exc.__class__.__name__, exc)
        return default


# How far back a conference source that is down may be recovered from. A week
# was not enough: nu.to.infn.it went down again on 22 October 2026 and on the
# 29th its last good day (the 21st) fell outside the window, so every event
# known only to it — DISCRETE 2026 among them — vanished from the page.
# Conference records carry their own dates and their upcoming/recent status
# is recomputed on every run, so a month-old record is still correct; 28 days
# stays inside cache.prune(keep_days=30).
CONF_FALLBACK_DAYS = 28

# How long a scheduled run waits for another run's lock before giving up.
LOCK_WAIT_SECONDS = 15 * 60
LOCK_POLL_SECONDS = 20


def _recover_conferences(source: str, records: list[dict], cfg: dict,
                         cfg_key: str, log) -> list[dict]:
    """Today's records, or the most recent cached day's if today came back empty.

    The four conference sources had no fallback of any kind. When
    nu.to.infn.it started answering ConnectTimeout on 9 September 2026 its
    records did not age — they VANISHED, and the merged listing went from 84
    events (var/news/cache/2026-09-08/indico.json) to 29
    (var/news/cache/2026-09-12/indico.json) with nothing on the page or in the
    log saying a source was missing.

    Two guards, both of which matter:

      * a source switched OFF in the config fetches nothing, which looks
        exactly like a failed fetch — restoring a week of its records would
        make disabling it do nothing at all;
      * the log must SAY when a section is running on an older day. A silent
        recovery is how a source can stay down for a week without anyone
        noticing, which is the failure this whole function exists to end. So
        the line names the source, the day and the count, at WARNING.
    """
    if records:
        return records
    if not bool((cfg.get(cfg_key) or {}).get("enabled", True)):
        log.info("%s: disabled — not restoring from cache", source)
        return records
    day = cache.latest_day_with(source, within_days=CONF_FALLBACK_DAYS)
    if not day:
        log.warning("%s: empty today and nothing cached within the last %d "
                    "days — this source contributes nothing to today's page",
                    source, CONF_FALLBACK_DAYS)
        return records
    recovered = cache.load_records(source, day)
    log.warning("%s: empty today — the Conferences page is running on the "
                "%d record(s) cached on %s, %d day(s) old. Their own dates are "
                "unchanged; nothing is presented as fresher than it is.",
                source, len(recovered), day, (_dt.date.today() - day).days)
    return recovered


def _experiment_pool(feeds: list[dict], arxiv: list[dict]) -> list[dict]:
    """What the Experiments section may be written from: laboratory and
    collaboration news first — that is what the section is about — then
    experimental preprints, which carry the results those items refer to."""
    # Deliberately "any category" here, unlike the digest's two streams: a
    # result worth writing about counts whichever list it was filed under.
    exp_arxiv = [r for r in arxiv
                 if any(c.startswith(EXPERIMENT_POOL_CATS)
                        for c in (r.get("extra") or {}).get("categories", []))]
    return feeds + exp_arxiv


def run(*, dry_run: bool = False, use_ai: bool = True, do_build: bool = True,
        verbose: bool = True, from_cache: bool = False) -> int:
    log = get_logger("news", verbose=verbose)
    cfg = load_config()
    log.info("=" * 62)
    log.info("run started (dry_run=%s, ai=%s, build=%s, from_cache=%s)",
             dry_run, use_ai, do_build, from_cache)

    # ------------------------------------------------------------ 1. fetch --
    no_announcement = False
    date_findings: list[dict] = []
    if from_cache:
        # Re-render the three pages from the records already on disk, calling
        # no API and no model. This exists because the pages are generated
        # files: correcting how one of them is *written* means editing the
        # renderer and regenerating, and a regeneration that had to re-fetch
        # would change what the page says at the same time as how it says it,
        # which makes the correction impossible to review.
        day = cache.latest_day_with("arxiv")          # None means today
        arxiv = cache.load_records("arxiv", day)
        feeds = cache.load_records("feeds", day)
        papers = cache.load_records("inspire", day)
        events = cache.load_records("indico", day)
        # These were merged and sorted by an earlier run, on an earlier day —
        # sort_for_page also re-derives extra.upcoming/in_progress from each
        # record's own dates against *today* (see conferences._refresh_tense),
        # which a cached record's frozen flags would otherwise get wrong the
        # same way a stale 304 replay does. Re-running it here is what makes
        # a re-render from cache see the same "is it still upcoming" answer a
        # fresh fetch would.
        eventdates.check(events, log, offline=True)
        events = conf_mod.sort_for_page(events)
        log.info("from cache (%s): %d arXiv, %d feed items, %d papers, %d events",
                 day or "today", len(arxiv), len(feeds), len(papers), len(events))
    else:
        arxiv = _safe("arxiv", lambda: fetch_arxiv.fetch(cfg, log), log, [])
        # Read now: the cache.store below rewrites the file without errors.
        no_announcement = (fetch_arxiv.NO_ANNOUNCEMENT
                           in cache.load("arxiv").get("errors", []))
        feeds = _safe("feeds", lambda: fetch_feeds.fetch(cfg, log), log, [])
        papers = _safe("inspire",
                       lambda: fetch_inspire.fetch_literature(cfg, log), log, [])
        events = _safe("indico", lambda: fetch_indico.fetch(cfg, log), log, [])
        nu_conf = _safe("nu-unbound",
                        lambda: fetch_nu_unbound.fetch(cfg, log), log, [])
        in_conf = _safe("inspire conferences",
                        lambda: fetch_inspire.fetch_conferences(cfg, log,
                                                                scope="neutrino"), log, [])
        gen_conf = _safe("inspire conferences (general)",
                         lambda: fetch_inspire.fetch_conferences(cfg, log,
                                                                 scope="general"), log, [])
        # A conference source that failed today falls back to its most recent
        # cached day rather than emptying its share of the page. BEFORE the
        # merge, so a recovered source is merged like any other — see
        # `_recover_conferences` for why this exists at all.
        events = _recover_conferences("indico-conf", events, cfg,
                                      "conferences_indico", log)
        nu_conf = _recover_conferences("nu-unbound", nu_conf, cfg,
                                       "conferences_nu_unbound", log)
        in_conf = _recover_conferences("inspire-conf", in_conf, cfg,
                                       "inspire", log)
        gen_conf = _recover_conferences("inspire-conf-general", gen_conf, cfg,
                                        "inspire", log)
        groups = [g for g in (events, nu_conf, in_conf, gen_conf) if g]
        if groups:
            events = conf_mod.merge(groups, log)
            # Before sort_for_page, which derives "upcoming" from the dates.
            date_findings = _safe("event dates",
                                  lambda: eventdates.check(events, log), log, [])
            events = conf_mod.sort_for_page(events)

        for name, records in (("arxiv", arxiv), ("feeds", feeds),
                              ("inspire", papers), ("indico", events)):
            if records:
                cache.store(name, records)
        log.info("fetched: %d arXiv, %d feed items, %d papers, %d events",
                 len(arxiv), len(feeds), len(papers), len(events))

    # ------------------------------------------------------- 2. synthesise --
    narrative = None
    if use_ai:
        narrative = _safe(
            "synthesis",
            lambda: synthesize.synthesize(cfg, _experiment_pool(feeds, arxiv),
                                          papers, log),
            log, None)
        if narrative:
            state.save_narrative(narrative)
    if narrative is None:
        narrative = state.previous_narrative()
        if narrative:
            log.info("synthesis: reusing the last good narrative")

    # ------------------------------------------------------- 3. link-check --
    all_records = arxiv + feeds + papers + events
    # Only "broken" is acted on. "unverified" means the host refused the
    # check — publishers answer 403 to anything that is not a browser — and
    # dropping a live DOI because a CDN was unfriendly would be worse than
    # leaving it in.
    # Records read back from the cache were link-checked by the run that
    # fetched them; re-checking them would put the network back in the path of
    # a re-render that is supposed to touch nothing but the wording.
    bad = {} if from_cache else _safe(
        "linkcheck",
        lambda: {u: v for u, v in
                 linkcheck.check(linkcheck.urls_of(all_records), cfg, log).items()
                 if v == "broken"},
        log, {})
    alive = linkcheck.filter_records(all_records, bad, log) if bad else all_records
    alive_ids = {r["id"] for r in alive}
    arxiv = [r for r in arxiv if r["id"] in alive_ids]
    events = [r for r in events if r["id"] in alive_ids]
    known = cache.index(alive)

    # A Nobel prize leads the page whatever the model wrote — and also when
    # the narrative is yesterday's. See landmark.py.
    landmarks = landmark.fresh(
        landmark.tag([r for r in feeds if r["id"] in alive_ids], cfg), cfg)
    narrative = landmark.enforce(narrative, landmarks, cfg,
                                 landmark_sections(cfg), log)

    # ----------------------------------------------------------- 4. render --
    # Topical affinity is written here, at the LAST possible moment, and not
    # one line earlier. Two things upstream would otherwise leave untagged
    # records on the page:
    #
    #   * the merge above runs only `if groups`. On a day when every
    #     conference source comes back empty, `events` is whatever the cache
    #     replay left, and anything tagged inside that `if` would have been
    #     tagged for nobody;
    #   * the link-check drops records, and the from_cache path never fetched
    #     at all — a record read back from an older day's cache has an `extra`
    #     that may predate the affinity field entirely.
    #
    # Tagging here means every record the renderer will see has been read by
    # the classifier, whichever path it arrived on. `tag` is idempotent, so a
    # record tagged on an earlier run is simply re-read.
    affinity.tag(events, cfg)

    if date_findings and not dry_run:
        _safe("event dates mail",
              lambda: eventdates.notify(date_findings, cfg, log), log, [])

    if dry_run:
        log.info("dry run: fetched and checked, nothing written")
        state.mark_run("dry-run", f"{len(alive)} live records")
        return 0

    # Through _safe like every fetch step, not called bare: render.conferences
    # now performs dozens of network requests (venue.locate_record,
    # photos.for_city), PIL decoding and several cache writes on top of what
    # used to be plain string formatting, so it can fail for reasons a fetch
    # step can. The module docstring's promise — a failing step is logged and
    # skipped, keeping yesterday's content — otherwise would not hold for the
    # step that now does the most work.
    wrote = []
    published = fetch_arxiv.top(arxiv, int(cfg["arxiv"].get("max_items", 12)))
    if _safe("render digest",
             lambda: render.digest(published, log, no_announcement=no_announcement),
             log, False):
        wrote.append("digest")
    if _safe("render conferences", lambda: render.conferences(events, log), log, False):
        wrote.append("conferences")
    if _safe("render news", lambda: render.news(narrative, known, log), log, False):
        wrote.append("news")
    if not wrote:
        log.warning("nothing was written — the pages keep their last content")

    # The archive keeps what the digest published, filed by each paper's own
    # announcement date. Inside _safe like every other step: an archive that
    # fails must cost the archive, not the day's digest.
    def _archive() -> list[str]:
        store = archive.merge(archive.load(), published)
        archive.save(store)
        pages = archive.write_pages(store)
        archive.update_index(store)
        return pages

    # The default is None, not []: _safe returns the default when the step
    # raised, so "wrote 0 page(s)" would read identically whether the archive
    # legitimately had nothing to write or the step crashed. _safe's own
    # warning names the exception, but the count line is what a reader scans
    # for, and the log is the only witness this step has.
    archived = _safe("archive digest", _archive, log, None)
    if archived is None:
        log.warning("archive: step failed — no pages written, index untouched")
    else:
        log.info("archive: wrote %d page(s)", len(archived))

    # ------------------------------------------------------------ 5. build --
    if do_build and wrote:
        python = ROOT / ".venv" / "bin" / "python3"
        exe = str(python) if python.exists() else sys.executable
        proc = subprocess.run([exe, str(ROOT / "build.py")],
                              capture_output=True, text=True, cwd=ROOT)
        if proc.returncode != 0:
            log.error("build failed:\n%s", proc.stdout[-2000:] + proc.stderr[-2000:])
            state.mark_run("error", "build failed")
            return 1
        log.info("build ok")

        # ------------------------------------------------------- 6. publish --
        # Until the site is live, the daily run stops at the build and the
        # pages sit on this machine. Once GitHub Pages serves global-nu.org,
        # a run that does not push means the published site freezes at
        # whatever was there on launch day while the digest keeps updating
        # locally — the failure would be silent and slow.
        #
        # Off by default. Turn it on by setting publish.push: true in
        # tools/news/config.yaml, at launch and not before.
        if (cfg.get("publish") or {}).get("push"):
            if not _push_generated(log):
                # Not "ok". mark_run only advances last_success on "ok", and
                # last_success is the single field the watchdog reads — so
                # recording this run as a success is what let the site sit
                # unpublished with nobody told. The pages ARE generated and
                # the local tree is fine; what failed is the one step that
                # makes any of it visible, and that is worth an alarm.
                state.mark_run("error", "pages generated but NOT published — "
                                        "the live site is not current")
                log.error("run finished at %s with the live site stale",
                          now_iso())
                return 1
            if landmarks:
                # What the hourly --if-landmark check compares against: a
                # landmark counts as handled only once a push carried it.
                state.save(landmark.mark_published(state.load(), landmarks, cfg))

    state.mark_run("ok", f"wrote {', '.join(wrote) or 'nothing'}")
    log.info("run finished at %s", now_iso())
    return 0


# Only these reach a commit. The daily job regenerates three pages and their
# built output; anything else in the tree is someone's work in progress and is
# not this job's to commit.
#
# "site-src/content/digest" and "site/digest" are directories, not files: the
# archive writes a page per day and per month, and which days and months
# exist is only known after today's records are filed, so the names cannot be
# enumerated here in advance the way the three fixed pages above are. The
# archive never deletes (see tools/news/archive.py), so a plain `git add` of
# each directory is enough to pick up everything it wrote; `git add -A` is
# deliberately not used anywhere in this list, since it would also stage
# anything else that happened to be removed elsewhere in the tree.
PUBLISHED_BY_JOB = [
    "site-src/content/digest.md", "site-src/content/news.md",
    "site-src/content/conferences.md",
    "site-src/content/digest", "site/digest",
    "site/digest.html", "site/news.html", "site/conferences.html",
    "site/sitemap.xml",
    # The calendar (and the feeds) the renderers write beside the data
    # exports, and their published copies.
    "data-exports/feeds", "site/data/feeds",
]

# tools.news.photos writes one photograph per city on the conference map,
# named from a slug of the city ("images/conf-shanghai.jpg") that this list
# cannot predict — which cities appear is only known after today's sources
# merge — so these are matched by glob rather than listed by name, in both
# trees: site-src/images-src (what build.py reads next time) and site/images
# (what the subtree push below actually deploys). Leaving these out of the
# commit would mean the map's photographs are drawn locally today and then
# never reach the live site, since `git subtree push` only ever pushes what
# was committed, not what merely exists in the working tree.
#
# These patterns are handed to `git add` as literal strings in
# _push_generated below, not expanded against the filesystem first (see the
# comment at that call site) — the same list, doing double duty as both a
# Python glob (to check whether anything on disk matches) and a git
# pathspec (to actually stage additions, modifications AND removals).
PHOTO_GLOBS = ["site-src/images-src/conf-*.jpg", "site/images/conf-*.jpg"]


def _push_generated(log) -> bool:
    """Commit the regenerated pages and push. Never fatal to the run.

    Returns True when the live site is current afterwards — pushed, or there
    was nothing to push — and False when it is not. The caller needs that
    answer: a run that generates pages it cannot publish is not a successful
    run, however well every other step went, and on 14 September 2026 it was
    recorded as one. A stray `refs/remotes/origin/main 2` (a filename with a
    space, the kind a syncing filesystem leaves behind) made every `git fetch`
    in this function fail with "bad object"; the run logged the error, marked
    itself ok, and the site simply stopped being deployed. state.json said the
    last success was that morning, so the watchdog — which reads exactly that
    field — had nothing to complain about.
    """
    def git(*args: str) -> subprocess.CompletedProcess:
        return subprocess.run(["git", *args], capture_output=True, text=True, cwd=ROOT)

    branch = git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    if branch != "main":
        log.warning("publish: on branch %r, not main — not pushing", branch)
        return False
    if not git("remote", "get-url", "origin").stdout.strip():
        log.warning("publish: no origin remote — not pushing")
        return False

    existing = [p for p in PUBLISHED_BY_JOB if (ROOT / p).exists()]
    if git("add", "--", *existing).returncode != 0:
        log.error("publish: git add failed")
        return False

    # PHOTO_GLOBS is staged separately, and NOT by expanding it with
    # ROOT.glob() first the way the code above used to: Python's glob only
    # ever sees files that still EXIST on disk, so a takedown (which, by
    # definition, just removed a file from disk — see
    # photos._delete_local_copies) vanishes from the add-list before git
    # ever sees it, and the deletion never reaches the index. The 31
    # conf-*.jpg files are git-tracked in both trees, so that silent gap
    # meant the taken-down photograph's bytes kept being served from the
    # already-committed tree, AND left the working tree dirty — which made
    # the "git pull --rebase" a few lines down fail even when the remote had
    # not diverged, halting every subsequent day's publish. See the finding:
    # .superpowers/sdd/2026-08-14-conferences/progress.md, "FINAL FIX ROUND 2".
    #
    # Handing the raw PATTERN STRING to `git add` instead — not a Python-
    # expanded list of paths — lets git do its own pathspec matching, which
    # is checked against the INDEX as well as the working tree: a file git
    # already tracks but that is now missing from disk is correctly staged
    # as a deletion, with no `-A` needed. Deliberately not `git add -A`
    # (repo-wide or otherwise): that would sweep in whatever else happens to
    # be sitting dirty elsewhere in the tree, which is exactly the "narrow,
    # not -A" contract PUBLISHED_BY_JOB above already keeps — a pathspec
    # restricted to PHOTO_GLOBS's own two patterns stages only what those
    # patterns match, nothing else in the repo.
    #
    # A pattern matching NOTHING at all — nothing tracked, nothing on disk —
    # makes `git add -- <pattern>` itself fail ("did not match any files"),
    # so each pattern is skipped when neither side has anything for it (a
    # city photo set that happens to be genuinely empty, e.g. day one).
    for pattern in PHOTO_GLOBS:
        tracked = git("ls-files", "--", pattern).stdout.strip()
        if not tracked and not any(ROOT.glob(pattern)):
            continue
        if git("add", "--", pattern).returncode != 0:
            log.error("publish: git add failed for %s", pattern)
            return False
    # UNA LISTA CHE ENUMERA TRE PAGINE NON REGGE UN BUILD CHE NE SCRIVE DIECI.
    # Il 21 settembre 2026 il sito non e' stato pubblicato. Il log diceva «the
    # remote has diverged and the rebase failed», e il remoto non era divergente
    # affatto — zero commit dietro. Sotto quella frase c'era git:
    #
    #     error: cannot pull with rebase: You have unstaged changes.
    #     error: Please commit or stash them.
    #
    # L'unica modifica rimasta fuori era site/history.html: una pagina che il
    # build rigenera e che PUBLISHED_BY_JOB non nomina, perche' quella lista
    # elenca le tre pagine che il job *intende* cambiare. Ma build.py riscrive
    # tutto site/, e una qualunque delle altre sette — 404, about, history,
    # index, resources, results, search — basta a bloccare il rebase. Non la
    # pagina dimenticata: TUTTO, perche' un albero sporco ferma il rebase prima
    # di guardare cosa c'e' dentro. E' la stessa trappola descritta trenta
    # righe piu' su per le fotografie, ripresentata da un file nuovo; finche' si
    # rattoppa aggiungendo un nome alla lista, tornera' col prossimo.
    #
    # Qui si mette in scena tutto quello che e' rimasto sporco in `site/`, e
    # soltanto li'. Non e' `git add -A`: `site/` e' output del build per intero,
    # non ci abita niente di scritto a mano. `site-src/` invece si', e resta
    # fuori — quello che ci mette Antonio e' suo, e la sua meta' generata
    # (digest.md, news.md, conferences.md, le foto) e' gia' nelle due liste
    # qui sopra, per nome.
    #
    # E i file NUOVI di site/ con loro. Il 9 dicembre 2026 la pagina della
    # release e' andata online senza le cinque sinossi e senza
    # release-layout.js: il build li aveva scritti, ma qui si saltavano i non
    # tracciati, e `git subtree push` pubblica solo cio' che e' nel commit. Per
    # lo stesso motivo detto sopra (site/ e' output, non c'e' niente di scritto
    # a mano) un file nuovo li' e' una pagina nuova. Restano fuori solo le
    # copie di conflitto di iCloud («index 2.html»): versioni vecchie.
    sporchi = []
    for riga in git("status", "--porcelain", "-uall", "--", "site").stdout.splitlines():
        if len(riga) < 4:
            continue
        stato, nome = riga[:2], riga[3:].strip()
        nome = nome.split(" -> ")[-1].strip('"')
        if stato != "??" and stato[1] == " ":   # gia' in scena
            continue
        if stato == "??" and re.search(r" \d+(\.[^/]+)?$", nome):
            log.warning("publish: %s looks like an iCloud conflict copy — not published", nome)
            continue
        sporchi.append(nome)
    if sporchi:
        log.info("publish: %d pagine rigenerate fuori dalle liste, messe in "
                 "scena qui (%s)", len(sporchi), ", ".join(sorted(sporchi)[:8]))
        if git("add", "--", *sporchi).returncode != 0:
            log.error("publish: git add delle pagine rigenerate e' fallito")
            return False

    # NIENTE DA METTERE IN SCENA NON VUOL DIRE NIENTE DA SPINGERE, e questo
    # ramo per un giorno ha detto le due cose come se fossero una. Il 21
    # settembre 2026, dopo due run finiti male al rebase, `main` era due commit
    # avanti a `origin/main` e il sito in rete era quello di ieri: l'indice
    # combaciava con HEAD, questa riga ha risposto «the site IS current» ed e'
    # uscita con True — prima del fetch, prima del push. Il chiamante l'ha
    # scritto come successo e il watchdog ha letto un last_success fresco.
    #
    # La domanda giusta non e' «ho qualcosa da committare» ma «e' online quello
    # che ho». Se ci sono commit non spinti si prosegue: il commit si salta, il
    # push no.
    da_committare = git("diff", "--cached", "--quiet").returncode != 0
    # Il fetch sta qui e non piu' in basso: la domanda «e' online quello che
    # ho» si risponde solo contro un origin/main aggiornato. Un ref di
    # tracciamento vecchio direbbe «zero commit indietro» e farebbe uscire di
    # nuovo con True.
    git("fetch", "origin", "main")
    avanti = git("rev-list", "--count", "origin/main..HEAD").stdout.strip()
    if not da_committare and avanti in ("", "0"):
        log.info("publish: the regenerated pages are unchanged — nothing to push")
        return True                       # nothing to publish: the site IS current
    if not da_committare:
        log.warning("publish: niente di nuovo da committare, ma %s commit non "
                    "sono mai arrivati su origin/main — il sito in rete e' "
                    "indietro. Li spingo.", avanti)

    if da_committare:
        msg = (f"Daily refresh — {now_iso()[:10]}\n\n"
               "Generated by tools/news/pipeline.py.")
        if git("commit", "-m", msg).returncode:
            log.error("publish: commit failed")
            return False

    # The remote moves without us: GitHub's own settings UI commits a CNAME to
    # the source branch when a custom domain is set, and that alone was enough
    # to make the first real run fail with "fetch first". An unattended job
    # that stops publishing because the remote is one commit ahead would go
    # unnoticed for as long as nobody happened to look, so it rebases first.
    # Generated pages rebase cleanly; anything that does not is a real conflict
    # and is left alone for a person to resolve.
    # (il fetch e' gia' stato fatto qualche riga piu' su, per decidere se
    # c'era qualcosa di non spinto)
    rebase = git("pull", "--rebase", "origin", "main")
    if rebase.returncode:
        git("rebase", "--abort")
        # DUE GUASTI DIVERSI VANNO DETTI CON PAROLE DIVERSE. Per un'intera
        # giornata questo ramo ha dato la colpa al remoto — «the remote has
        # diverged» — mentre il remoto era zero commit avanti e il vero motivo
        # stava nella riga sotto: «cannot pull with rebase: You have unstaged
        # changes». Chi legge il log va a cercare una divergenza che non c'e',
        # e il file sporco resta li' a bloccare anche il giorno dopo.
        testo = rebase.stdout + rebase.stderr
        dietro = git("rev-list", "--count", "main..origin/main").stdout.strip()
        if "unstaged changes" in testo or "cannot pull with rebase" in testo:
            motivo = ("l'albero di lavoro e' sporco fuori da site/ — nessuna "
                      "divergenza col remoto")
        elif dietro and dietro != "0":
            motivo = f"il remoto e' avanti di {dietro} commit e il rebase ha un conflitto"
        else:
            motivo = "il rebase e' fallito e il remoto non e' avanti"
        log.error("publish: %s — nothing pushed, resolve by hand:\n%s",
                  motivo, testo[-800:])
        return False

    push = git("push", "origin", "main")
    if push.returncode:
        log.error("publish: push failed:\n%s", (push.stdout + push.stderr)[-800:])
        return False
    log.info("publish: pushed the regenerated pages to origin/main")

    # main is the repository; gh-pages is the site. GitHub Pages serves the
    # root of a branch, and site/ is a subdirectory, so the built tree is
    # published as a subtree. Pushing main alone would update the repo and
    # leave the live site exactly as it was — the failure this whole step
    # exists to prevent, wearing a different hat.
    deploy = git("subtree", "push", "--prefix", "site", "origin", "gh-pages")
    if deploy.returncode:
        log.error("publish: the site was NOT deployed — main has the new pages "
                  "but gh-pages does not:\n%s",
                  (deploy.stdout + deploy.stderr)[-800:])
        return False
    log.info("publish: deployed site/ to gh-pages — the live site is current")
    return True


def landmark_sections(cfg: dict) -> list[dict]:
    conf = cfg.get("synthesis", {}) or {}
    return [{"key": "experiments", "kind": "news",
             "max": int(conf.get("max_experiments", 10))},
            {"key": "theory", "kind": "paper",
             "max": int(conf.get("max_theory", 6))}]


def landmark_check(args) -> int:
    """The hourly agent: is there a landmark the site does not carry yet?

    The daily run fires once, at a fixed hour, and the news of the year does
    not wait for it: the 2026 Nobel prize was announced four hours after that
    morning's run. This check fetches the feeds only — no AI call, no build —
    and starts a full run only when a fresh landmark is not among those a
    successful push has already carried. Every other hour it exits 0 without
    writing a line to the log: twenty-four checks a day are harmless only if
    the normal case is silent.
    """
    import logging
    cfg = load_config()
    if not landmark.enabled(cfg):
        return 0
    quiet = logging.getLogger("landmark-check-quiet")
    quiet.addHandler(logging.NullHandler())
    quiet.propagate = False
    try:
        with run_lock():
            try:
                feeds = fetch_feeds.fetch(cfg, quiet)
            except Exception:
                return 0            # the daily run and the watchdog cover it
            st = state.load()
            todo = landmark.pending(
                feeds, cfg, st.get("landmarks_published") or [],
                st.get("landmark_families_published") or {})
            if not todo:
                return 0
            log = get_logger("news", verbose=not args.quiet)
            for rec in todo:
                log.warning("landmark: not yet on the site — %s (%s, %s); "
                            "running the full pipeline now", rec["title"][:90],
                            rec["extra"].get("feed"), rec.get("date"))
            code = run(dry_run=args.dry_run, use_ai=not args.no_ai,
                       do_build=not args.no_build, verbose=not args.quiet)
            # run() returns 1 when the push failed, so 0 means the site is
            # current. Mark what triggered us too, even if the run's own fetch
            # lost it: a flickering feed item must cost one run, not one an
            # hour (7 October 2026, "CERN congratulates…"). The daily run
            # still pins it if it is really there.
            if code == 0 and not args.dry_run and not args.no_build:
                state.save(landmark.mark_published(state.load(), todo, cfg))
            return code
    except LockBusy:
        return 0                    # a run is already going; it will see it


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="global-nu daily update")
    ap.add_argument("--dry-run", action="store_true",
                    help="fetch and check, write nothing")
    ap.add_argument("--no-ai", action="store_true",
                    help="skip the synthesis call, keep the previous narrative")
    ap.add_argument("--no-build", action="store_true", help="skip build.py")
    ap.add_argument("--from-cache", action="store_true",
                    help="re-render from the last cached fetch: no API call, "
                         "no model call, no link check")
    ap.add_argument("--quiet", action="store_true", help="log to file only")
    ap.add_argument("--if-landmark", action="store_true",
                    help="fetch the feeds only; run the full pipeline only if "
                         "a fresh landmark (a Nobel prize…) is not yet "
                         "published. Silent otherwise. For the hourly agent.")
    args = ap.parse_args(argv)
    if args.if_landmark:
        return landmark_check(args)

    # The agents send stdout/stderr nowhere (a log redirect is what killed the
    # daily agent in August, see the launchd templates), so anything that is
    # only printed is lost. On 30 November and 2 December 2026 the 07:45 run
    # left no line at all and the watchdog had to publish at 12:30; this line
    # tells a run that never started from one that started and gave up.
    log = get_logger("news", verbose=not args.quiet)
    log.info("pipeline invoked (pid %d, args %s)", os.getpid(),
             " ".join(argv if argv is not None else sys.argv[1:]) or "-")
    deadline = time.monotonic() + LOCK_WAIT_SECONDS
    waited = False
    while True:
        try:
            with run_lock():
                if waited:
                    log.info("lock free, starting")
                return run(dry_run=args.dry_run,
                           use_ai=not args.no_ai and not args.from_cache,
                           do_build=not args.no_build, verbose=not args.quiet,
                           from_cache=args.from_cache)
        except LockBusy as exc:
            # The hourly landmark check takes the same lock for a few seconds
            # and longer if a feed hangs; giving up at once cost the site a
            # morning. Wait for it, but not past the point where the other
            # run is plausibly a whole pipeline that will publish anyway.
            if time.monotonic() >= deadline:
                log.error("another run still holds the lock after %d min "
                          "(%s) — nothing done", LOCK_WAIT_SECONDS // 60, exc)
                return 1
            if not waited:
                log.warning("another run holds the lock (%s) — waiting up to "
                            "%d min", exc, LOCK_WAIT_SECONDS // 60)
                waited = True
            time.sleep(LOCK_POLL_SECONDS)


if __name__ == "__main__":
    sys.exit(main())
