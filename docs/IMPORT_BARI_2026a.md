# Bari 2026.a: articolo su arXiv, voce nel registro

L'articolo è uscito il 21 dicembre 2026: F. Capozzi, E. Lisi, F. Marcone,
A. Marrone, "Global analysis of neutrino oscillations and mass ordering in the
light of JUNO", arXiv:2612.34662 [hep-ph].

- Il numero arXiv sta nel campo `arxiv:` di `site-src/data/release-2026a.yaml`:
  da lì lo prendono le pagine (token `@@arxiv-2026a@@`), il BibTeX
  (`@@bibtex-2026a@@`, da `tools/make_release.py: bibtex_of`), CSV, JSON e feed.
- La voce del registro è in `site-src/data/history.yaml`, con i valori della
  Table II. È la seconda voce Bari del 2026: `label: "2026.a"` è il nome che si
  legge sulle pagine, `plot_year: 2026.5` la posizione nei pannelli.
- `chi2_io_minus_no` nel registro è 15.3, come stampa l'articolo (Sec. V); il
  sito mostra 15.34, dai file della release. La v1 dice in nota che il testo
  arrotonda a una cifra decimale e rimanda al sito per le altre.
- La Table II stampa δ/π NO 2σ inferiore 0.920; `bari2026_summary.csv` ha
  0.920501. Si usa il valore dell'articolo.

## Quando cambia qualcosa

- Record INSPIRE disponibile: incollare il suo BibTeX in `bibtex:` di
  `release-2026a.yaml` (con `null` resta quello generato dai campi).
- Pubblicazione su rivista: `journal:` e `doi:` in `release-2026a.yaml`,
  `journal:` in `history.yaml`.
- Poi: `tools/make_history.py`, `tools/make_history_data.py`,
  `tools/make_figures.py`, `build.py`, `tools/check_all.sh`.
