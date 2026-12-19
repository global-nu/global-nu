# Bari 2026.a: cosa resta da fare quando l'articolo esce su arXiv

Stato al 19 dicembre 2026. La release 2026.a è pubblica su global-nu.org come
release completa: pagina dei risultati (`results.html`), file in
`site-src/release-2026a/`, tabelle 6D come asset della release GitHub
`bari-2026a`. Manca solo il numero arXiv dell'articolo, atteso il 21 dicembre
2026: finché non c'è, la release non entra nel registro storico
(`site-src/data/history.yaml`), perché `tools/tests/test_history_numbers.py`
cerca ogni valore nel PDF dell'articolo, e il PDF si trova dal numero arXiv.

Articolo: F. Capozzi, E. Lisi, F. Marcone, A. Marrone, "Global analysis of
neutrino oscillations and mass ordering in the light of JUNO". I valori sono
quelli della sua Table II (tutti i dati), trascritti in
`site-src/data/release-2026a.yaml` e controllati contro il PDF da
`tools/tests/test_release_2026a.py`.

## Dove sta il numero arXiv

In un solo posto: il campo `arxiv:` di `site-src/data/release-2026a.yaml`
(oggi `null`, con `arxiv_expected: "21 December 2026"`). Da lì lo prendono la
riga "to appear on arXiv" delle pagine (token `@@arxiv-2026a@@`), il BibTeX
provvisorio (`@@bibtex-2026a@@`, da `tools/make_release.py: bibtex_of`), il
CSV/JSON e il feed.

## Passi, nell'ordine

1. In `site-src/data/release-2026a.yaml`: `arxiv: "26xx.xxxxx"` con il numero
   vero; se si vuole il BibTeX di INSPIRE, incollarlo in `bibtex:` (con `null`
   resta quello generato, senza più la nota "to appear").
2. Scaricare il PDF nella cache di `test_history_numbers.py`
   (`pdf_for()`: `<cache>/bari-2026-<arxiv>.pdf`) e controllare a mano che
   sia l'articolo giusto.
3. Aggiungere la voce qui sotto a `site-src/data/history.yaml`, con il numero
   arXiv, dopo la voce `bari 2026` di arXiv:2511.21650.
4. `./.venv/bin/python3 tools/make_history_pending.py` ora si ferma da solo
   (vede 2026.a nel registro, o il numero arXiv): al suo posto
   `./.venv/bin/python3 tools/make_history.py` e
   `./.venv/bin/python3 tools/make_figures.py`. `var/history-with-2026a.yaml`
   non serve più.
5. `./.venv/bin/python3 tools/tests/test_history_numbers.py`: deve passare.
6. Se la voce può passare in `releases.yaml` (lo dice il commento in testa a
   `release-2026a.yaml`), spostarla e lanciare
   `tools/tests/test_releases_data.py`.
7. In `build.py`, `DRAFT_SUPERSEDED` elenca le pagine e i frammenti di
   `drafts/` che le versioni pubblicate sostituiscono: si può svuotare quando
   `drafts/` non ha più le versioni di anteprima di 2026.a.
8. `./.venv/bin/python3 build.py`, poi `tools/check_all.sh`.

## La voce per `site-src/data/history.yaml`

Unità del registro (`meta.parameters`): δm² in 1e-5 eV², |Δm²| in 1e-3 eV²,
sin²θ₁₂ e sin²θ₂₃ in 1e-1, sin²θ₁₃ in 1e-2, δ/π adimensionale. Valori come li
stampa la Table II.

```yaml
  - group: bari
    year: 2026
    arxiv: "DA COMPILARE"           # senza, il test non passa
    journal: null
    title: "Global analysis of neutrino oscillations and mass ordering in the light of JUNO"
    convention: "Dm2 = m3^2 - (m1^2 + m2^2)/2"
    table: "Table II"
    note: >-
      Bari Release 2026.a: global analysis after the second JUNO data release.
      All data (SolRea + JUNO + ACdis + ACapp + Atmos); normal ordering
      favoured at 3.9σ, Δχ²(IO−NO) = 15.34.
    values:
      dm2:       {"no": {best: 7.465, s1: [7.386, 7.538], s3: [7.239, 7.681]}, "io": {best: 7.439, s1: [7.364, 7.516], s3: [7.218, 7.662]}}
      sin2_th12: {"no": {best: 3.047, s1: [2.993, 3.104], s3: [2.888, 3.217]}, "io": {best: 3.036, s1: [2.981, 3.092], s3: [2.876, 3.208]}}
      Dm2:       {"no": {best: 2.472, s1: [2.459, 2.485], s3: [2.432, 2.517]}, "io": {best: 2.481, s1: [2.465, 2.497], s3: [2.429, 2.529]}}
      sin2_th13: {"no": {best: 2.218, s1: [2.162, 2.273], s3: [2.049, 2.384]}, "io": {best: 2.228, s1: [2.173, 2.283], s3: [2.063, 2.393]}}
      sin2_th23: {"no": {best: 4.908, s1: [4.703, 5.383], s3: [4.439, 5.735]}, "io": {best: 5.446, s1: [5.188, 5.592], s3: [4.408, 5.819]}}
      delta_pi:  {"no": {best: 1.186, s1: [1.052, 1.343], s3: [0.790, 1.951]}, "io": {best: 1.517, s1: [1.399, 1.632], s3: [1.157, 1.838]}}
```

Controllare chiavi e forma (`"no"`/`"io"`, eventuale `s2`, `chi2_io_minus_no`)
sulle altre voci del registro prima di incollare: `tools/make_history_pending.py`
costruisce oggi una voce equivalente in `var/history-with-2026a.yaml`, che si
può usare come confronto.

Δm² ha segno nel registro? No: i valori sono moduli, come nella Table II; il
segno in IO lo mettono le pagine.

## Da ricordare

- La Table II stampa δ/π NO 2σ inferiore 0.920; `bari2026_summary.csv` ha
  0.920501. Si usa il valore dell'articolo.
- Il sito usa Δχ²(IO−NO) = 15.34, dai file; l'articolo stampa 15.2 in un punto
  (da segnalare a Elio).
- Verifica dei file distribuiti contro articolo e sito:
  `~/Desktop/DownloadsAll/_anteprima_global-nu/verifica-file-2026a/README.md`.
