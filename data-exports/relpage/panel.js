/* Interfaccia del modulo Delta chi2 6D. Il calcolo sta in engine.js; qui c'e'
   solo la parte che si vede. Nessuna dipendenza esterna: la pagina sta dietro
   autenticazione e deve funzionare anche senza rete.

   TRE COSE CHE L'INTERFACCIA DEVE DIRE, NON NASCONDERE
   1. SEZIONE non e' PROFILO. La sezione tiene gli altri cinque parametri fermi
      dove li hai messi; il profilo li minimizza a ogni nodo. Le tabelle
      pubblicate sono profili. Confondere le due cose fa leggere come "2 sigma"
      un punto che sul profilo ne vale 0.5, ed e' un errore che non si vede.
   2. FUORI TABELLA: NON SI PUO'. Dal 2026-09-25 cursori, caselle numeriche e
      intervalli di export sono limitati alla zona coperta da entrambe le griglie
      (NO e IO, v. assePieno in engine.js): ogni valore chiesto e' interpolato.
      La colonna "fuori_tabella" dell'export e la nota in pagina sono state tolte;
      l'avviso "OFF THE GRID" della lettura resta solo come rete di sicurezza.
   3. COSA C'E' DENTRO. Dalla versione 2 (release 2026.a) i blocchi dei casi b) e
      c) contengono JUNO (tabella 4D intera) e i profili riproducono le tabelle
      pubblicate; il caso a) non ha JUNO per definizione. Lo si dice sotto il
      titolo (#c6-contenuto), caso per caso.
*/
(function () {
  "use strict";
  // Fuori dal browser (i test in node) c'e' solo la funzione pura qui
  // sopra: questa parte tocca il DOM e non avrebbe nulla su cui girare.
  if (typeof window === "undefined") return;
  var E = window.Chi26D;
  var BASE = "release-2026a/chi2_6d";                 // relativo alla cartella, mai "../"
  /* Il tetto e' sulla DIMENSIONE del file, non sul numero di righe: e' quello
     che conta per chi scarica. 50 MB sono ~2.55 milioni di righe compresse.
     BYTE_RIGA sono misurati su un export reale di 400 000 righe del caso a):
     114.12 byte/riga in chiaro, 20.54 compressi (5.6x), a 330 000 righe/s. */
  var MAX_BYTE = 50 * 1048576;          // tetto del file prodotto
  var BYTE_RIGA = { chiaro: 114.12, gz: 20.54 };
  var RIGHE_AL_SEC = 330000;
  var SOGLIA_GZ = 50000;                // oltre, il file esce compresso
  var BLOCCO = 20000;                   // righe per blocco: v. esporta()
  var MAX_PUNTI = 1000;                 // tetto dei punti per parametro

  var man = null, caso = null, corrente = null, cache = {};
  /* Convenzione di dm2_atm (dal 2026-09-30): "bari" = |Dm2| = |Dm2_31+Dm2_32|/2,
     "dm2_31" = |Dm2_31|. Il motore converte per ciascun ordinamento (engine.js,
     Caso.conv); qui cambiano solo etichette, asse del cursore e nomi nell'export. */
  var conv = "bari";
  var val = {};                          // valori correnti, in unita' NATIVE

  // nomi e unita' per i file esportati: ASCII e SENZA SPAZI, gli stessi delle
  // tabelle 1D del rilascio, cosi' una lettura con split() trova le colonne giuste
  var NOME_ASCII = { delta: "delta_over_pi", s23: "sin2_th23", s13: "sin2_th13",
                     dm2_atm: "absDm2", s12: "sin2_th12", dm2_sol: "dm2_21" };
  var UNITA_ASCII = { delta: "pi", s23: "", s13: "",
                      dm2_atm: "1e-3eV^2", s12: "", dm2_sol: "1e-5eV^2" };

  function tex(p) {
    return p === "dm2_atm" && conv === "dm2_31" ? "|Δm²₃₁|" : E.INFO[p].tex;
  }
  function nomeAscii(p) {
    return p === "dm2_atm" && conv === "dm2_31" ? "absDm2_31" : NOME_ASCII[p];
  }

  function $(sel, root) { return (root || document).querySelector(sel); }
  function el(tag, attr, testo) {
    var n = document.createElement(tag);
    if (attr) Object.keys(attr).forEach(function (k) {
      if (k === "class") n.className = attr[k]; else n.setAttribute(k, attr[k]);
    });
    if (testo !== undefined) n.textContent = testo;
    return n;
  }
  function num(v, n) {
    var t = Number(v).toFixed(n === undefined ? 4 : n);
    // "-0.0000": nel best fit il Delta chi2 e' zero a meno del rumore di
    // virgola mobile, e il segno meno lo faceva leggere come un valore
    // negativo -- cosa impossibile per un Delta chi2 riferito al proprio
    // minimo, quindi come un difetto del calcolo.
    return /^-0(\.0*)?$/.test(t) ? t.slice(1) : t;
  }

  /* Best fit dei sei parametri, nell'ordinamento favorito: per ciascuno il
     minimo del PROPRIO profilo, cioe' lo stesso numero che le tabelle di questa
     pagina riportano come best fit. E' lo stato a cui riporta il tasto Reset.

     All'apertura il pannello parte invece dal punto MEDIO di ogni intervallo,
     che non e' un punto notevole: senza un modo per tornare a un riferimento,
     dopo qualche spostamento non si sa piu' dove si e'. */
  function bestFit(h) {
    // il best fit della release, che e' un NODO della griglia 6D (versione 2).
    // Senza argomento: l'ordinamento favorito; con "NO"/"IO": il minimo di quello.
    var hFav = h || (corrente.J.NO <= corrente.J.IO ? "NO" : "IO");
    var fuori = {};
    E.PARAMETRI.forEach(function (p) { fuori[p] = corrente.bf[hFav][p]; });
    if (conv === "dm2_31") fuori.dm2_atm += E.SEGNO[hFav] * fuori.dm2_sol / 2;
    return fuori;
  }

  function riporta(valori) {
    E.PARAMETRI.forEach(function (p) {
      var a = asse(p);
      val[p] = Math.min(a.max, Math.max(a.min, valori[p]));
      var n = $("#c6-n-" + p), sl = $("#c6-s-" + p);
      if (n) n.value = num(pub(p, val[p]), 5);
      if (sl) sl.value = Math.round(1000 * (val[p] - a.min) / (a.max - a.min));
    });
    aggiorna();
  }

  // asse di un parametro nel caso corrente (s13 e' ritagliato nei casi b, c)
  function asse(p) {
    if (p === "dm2_atm" && conv === "dm2_31") return corrente.asse31();
    return p === "s13" ? corrente.s13c : corrente.assePieno[p];
  }
  // dentro la griglia: un valore nativo viene portato nell'asse (delta e'
  // periodico e il motore lo richiude da solo)
  function dentro(p, v) {
    var a = asse(p);
    return a.periodico ? v : Math.min(a.max, Math.max(a.min, v));
  }
  function pub(p, v) { return v * E.INFO[p].scala; }          // nativo -> pubblicato
  function nat(p, v) { return v / E.INFO[p].scala; }          // pubblicato -> nativo

  // ------------------------------------------------------------------ struttura

  function costruisci(radice) {
    radice.innerHTML = "";
    var w = el("div", { class: "c6-wrap" });

    var testa = el("div", { class: "c6-testa" });
    var sel = el("select", { class: "c6-caso", id: "c6-caso" });
    Object.keys(man.casi).forEach(function (k) {
      if (!man.casi[k]) return;
      var o = el("option", { value: k }, man.casi[k].etichetta);
      sel.appendChild(o);
    });
    sel.value = caso;
    sel.addEventListener("change", function () { apri(sel.value); });
    testa.appendChild(el("label", { for: "c6-caso" }, "Data set"));
    /* Dal 2026-09-25 il sito serve solo il chi2 totale (caso c): con un solo
       caso nel manifest il menu non serve e si scrive il nome. */
    if (Object.keys(man.casi).length > 1) testa.appendChild(sel);
    else testa.appendChild(el("span", { class: "c6-nome", id: "c6-caso-nome" },
                              man.casi[caso].etichetta));
    /* La convenzione di dm2_atm: la nostra (|Dm2|) o |Dm2_31|, quella di JUNO e
       di altri fit globali. Il valore corrente viene convertito, non azzerato. */
    var sc = el("select", { class: "c6-caso", id: "c6-conv" });
    [["bari", "|Δm²| = |Δm²₃₁ + Δm²₃₂|/2  (ours)"],
     ["dm2_31", "|Δm²₃₁|  (JUNO, other global fits)"]].forEach(function (o) {
      sc.appendChild(el("option", { value: o[0] }, o[1]));
    });
    sc.value = conv;
    sc.addEventListener("change", function () { cambiaConv(sc.value); });
    testa.appendChild(el("label", { for: "c6-conv" }, "Atmospheric splitting"));
    testa.appendChild(sc);
    testa.appendChild(el("div", { class: "c6-stato", id: "c6-stato" }, ""));
    w.appendChild(testa);
    if (conv === "dm2_31")
      w.appendChild(el("p", { class: "c6-nota", id: "c6-conv-nota" },
        "|Δm²₃₁| = |Δm²| + δm²/2 in NO and |Δm²| − δm²/2 in IO: the same |Δm²₃₁| is a " +
        "different |Δm²| in the two rows below, and moving δm² at fixed |Δm²₃₁| moves |Δm²|. " +
        "The χ² is the same function read in another variable — nothing is approximated. " +
        "The slider range is where both orderings stay inside the grid for every δm²."));

    w.appendChild(el("p", { class: "c6-avviso", id: "c6-contenuto" }, ""));

    // --- i sei parametri ---
    var griglia = el("div", { class: "c6-par" });
    E.PARAMETRI.forEach(function (p) {
      var a = asse(p), i = E.INFO[p];
      var riga = el("div", { class: "c6-riga" });
      riga.appendChild(el("span", { class: "c6-nome" }, tex(p)));
      var s = el("input", { type: "range", class: "c6-slider", id: "c6-s-" + p,
                            min: 0, max: 1000, step: 1 });
      var n = el("input", { type: "number", class: "c6-num", id: "c6-n-" + p,
                            step: "any" });
      riga.appendChild(s);
      riga.appendChild(n);
      riga.appendChild(el("span", { class: "c6-unita" }, i.unita));
      griglia.appendChild(riga);

      function daSlider() {
        var t = +s.value / 1000;
        val[p] = a.min + (a.max - a.min) * t;
        n.value = num(pub(p, val[p]), 5);
        aggiorna();
      }
      function daNumero() {
        var v = parseFloat(n.value);
        if (!isFinite(v)) return;
        val[p] = dentro(p, nat(p, v));
        n.value = num(pub(p, val[p]), 5);
        var t = (val[p] - a.min) / (a.max - a.min);
        s.value = Math.round(1000 * Math.min(1, Math.max(0, t)));
        aggiorna();
      }
      s.addEventListener("input", daSlider);
      n.addEventListener("change", daNumero);
    });
    w.appendChild(griglia);

    /* Due tasti, uno per ordinamento (dal 2026-09-25): portano i sei parametri
       nel minimo di NO o di IO. Quello dell'ordinamento favorito conserva l'id
       c6-reset, che usano i controlli automatici. */
    var rip = el("div", { class: "c6-barra" });
    var hFav = corrente.J.NO <= corrente.J.IO ? "NO" : "IO";
    ["NO", "IO"].forEach(function (h) {
      var b = el("button", { class: "c6-btn", id: h === hFav ? "c6-reset" : "c6-bf-" + h },
                 "↺  Best fit " + h);
      b.addEventListener("click", function () { riporta(bestFit(h)); });
      rip.appendChild(b);
    });
    rip.appendChild(el("span", { class: "c6-nota" },
      "set the six parameters to the minimum of NO or of IO (favoured: " + hFav +
      ") — the same best-fit values as the tables above"));
    w.appendChild(rip);

    // --- lettura del punto ---
    w.appendChild(el("div", { class: "c6-lettura", id: "c6-lettura" }));

    /* Il grafico e' stato tolto il 6 settembre 2026, su richiesta.
       In modo "profilo" ridisegnava le curve gia' pubblicate come figure poco
       piu' su e non rispondeva a nessun comando; in modo "sezione" mostrava una
       cosa in piu' (quanto costa tenere gli altri cinque fuori dal loro ottimo)
       ma non abbastanza da giustificarsi. Restano la lettura numerica in
       qualunque punto e l'esportazione, che erano la richiesta originale.
       La versione con la figura e' in git, e panel.js non e' versionato: se
       serve, si recupera dal backup /tmp/panel_con_figura.js del giorno. */

    // --- esportazione ---
    // il data set nel titolo: l'export e' sempre quello scelto nel menu in alto
    w.appendChild(el("h3", {}, "Export a table — " +
                  man.casi[caso].etichetta));
    if (Object.keys(man.casi).length > 1)
      w.appendChild(el("p", { class: "c6-nota" },
        "The table is computed for the data set selected in the menu at the top of " +
        "this panel; change it there to export another one."));
    w.appendChild(el("p", { class: "c6-nota" },
      "For each parameter: FIXED at the value set here, or MARGINALISED (the " +
      "chi2 is minimised over it), or scanned over a range with as many points " +
      "as you like. Values are interpolated from the nodes of the 6D grid. " +
      "Limits: " + MAX_PUNTI + " points per parameter and " +
      (MAX_BYTE / 1048576) + " MB of file. Above " +
      SOGLIA_GZ.toLocaleString("en") + " rows the file comes out compressed " +
      "(.txt.gz): read it with  zcat,  pandas.read_csv(...),  " +
      "numpy.loadtxt(gzip.open(...))."));
    var exp = el("div", { class: "c6-exp", id: "c6-exp" });
    E.PARAMETRI.forEach(function (p) {
      var a = asse(p), i = E.INFO[p];
      var r = el("div", { class: "c6-riga" });
      var ck = el("input", { type: "checkbox", id: "c6-v-" + p });
      r.appendChild(ck);
      r.appendChild(el("span", { class: "c6-nome" }, tex(p)));
      var da = el("input", { type: "number", class: "c6-num", id: "c6-da-" + p,
                             step: "any", value: num(pub(p, a.min), 5) });
      var aa = el("input", { type: "number", class: "c6-num", id: "c6-a-" + p,
                             step: "any", value: num(pub(p, a.max), 5) });
      var np = el("input", { type: "number", class: "c6-num", id: "c6-np-" + p,
                             min: 1, max: MAX_PUNTI, step: 1, value: 21 });
      /* IL VALORE DEL PARAMETRO FISSO SI DECIDE QUI, non con i cursori in alto.
         Quelli servono alla lettura del punto, che e' un'altra funzione: usarli
         anche per l'export significava che per cambiare una costante della
         tabella bisognava muovere un comando che nel frattempo cambiava anche
         la lettura. Due lavori diversi, due comandi. */
      var vs = el("input", { type: "range", class: "c6-slider", id: "c6-xs-" + p,
                             min: 0, max: 1000, step: 1 });
      var vn = el("input", { type: "number", class: "c6-num", id: "c6-xn-" + p,
                             step: "any", value: num(pub(p, val[p]), 5) });
      vs.value = Math.round(1000 * (val[p] - a.min) / (a.max - a.min));
      r.appendChild(el("span", { class: "c6-unita" }, "fixed at"));
      r.appendChild(vs); r.appendChild(vn);
      vs.addEventListener("input", function () {
        vn.value = num(pub(p, a.min + (a.max - a.min) * (+vs.value / 1000)), 5);
      });
      vn.addEventListener("change", function () {
        var v = parseFloat(vn.value);
        if (!isFinite(v)) return;
        var x = dentro(p, nat(p, v));
        vn.value = num(pub(p, x), 5);
        var t = (x - a.min) / (a.max - a.min);
        vs.value = Math.round(1000 * Math.min(1, Math.max(0, t)));
      });
      // gli estremi dell'intervallo si riportano dentro la griglia appena scritti
      [da, aa].forEach(function (x) {
        x.addEventListener("change", function () {
          var v = parseFloat(x.value);
          if (isFinite(v)) x.value = num(pub(p, dentro(p, nat(p, v))), 5);
          stimaRighe();
        });
      });
      r.appendChild(el("span", { class: "c6-unita" }, "or"));
      [da, aa, np].forEach(function (x) { x.disabled = true; r.appendChild(x); });
      /* Tre stati, non due: SCANDITO (intervallo), MARGINALIZZATO (minimizzato)
         o — se nessuna delle due — FISSO al valore del cursore qui sopra.
         Le due caselle si escludono a vicenda: un parametro non puo' essere
         percorso e minimizzato insieme. */
      var mg = el("input", { type: "checkbox", id: "c6-m-" + p });
      var etm = el("label", { class: "c6-unita", for: "c6-m-" + p }, "marginalise");
      r.appendChild(mg); r.appendChild(etm);
      function stati() {
        var scand = ck.checked, marg = mg.checked;
        [da, aa, np].forEach(function (x) { x.disabled = !scand; });
        [vs, vn].forEach(function (x) { x.disabled = scand || marg; });
        stimaRighe();
      }
      ck.addEventListener("change", function () {
        if (ck.checked) mg.checked = false;
        stati();
      });
      mg.addEventListener("change", function () {
        if (mg.checked) ck.checked = false;
        stati();
      });
      np.addEventListener("input", stimaRighe);
      exp.appendChild(r);
    });
    w.appendChild(exp);
    var azioni = el("div", { class: "c6-barra" });
    var btn = el("button", { class: "c6-btn", id: "c6-scarica" }, "Generate and download");
    azioni.appendChild(btn);
    azioni.appendChild(el("span", { class: "c6-nota", id: "c6-righe" }, ""));
    w.appendChild(azioni);
    btn.addEventListener("click", esporta);

    radice.appendChild(w);
  }

  // ------------------------------------------------------------------ lettura

  function aggiorna() {
    var q = corrente.punto(val);
    var L = $("#c6-lettura");
    L.innerHTML = "";
    /* Intestazioni esplicite (dal 2026-09-25): "own minimum" / "joint minimum"
       non si capivano. Sinistra: rispetto al best fit dello STESSO ordinamento
       (la domanda "dentro quell'ordinamento, quanto e' lontano questo punto?").
       Destra: rispetto al best fit ASSOLUTO, quello dell'ordinamento favorito. */
    var fav = q.offset > 0 ? "NO" : "IO";
    var t = el("table", { class: "c6-tab" });
    var hd = el("tr");
    ["", "Δχ² from the best fit of the same ordering", "Nσ = √Δχ²",
     "Δχ² from the absolute best fit (" + fav + ")", "Nσ = √Δχ²"]
      .forEach(function (s) { hd.appendChild(el("th", {}, s)); });
    t.appendChild(hd);
    ["NO", "IO"].forEach(function (h) {
      var r = el("tr", { class: "c6-" + h.toLowerCase() });
      r.appendChild(el("td", {}, h));
      r.appendChild(el("td", {}, num(q[h].dchi2)));
      r.appendChild(el("td", {}, num(q[h].nsigma, 2)));
      r.appendChild(el("td", {}, num(q[h].dchi2_cong)));
      r.appendChild(el("td", {}, num(q[h].nsigma_cong, 2)));
      t.appendChild(r);
    });
    var sc = el("div", { class: "c6-scorre" });
    sc.appendChild(t);
    L.appendChild(sc);
    /* Come si legge la tabella: riquadro esplicito (dal 2026-09-25, su richiesta,
       perche' la riga di nota non bastava). I numeri dell'esempio sono quelli del
       caso aperto, non scritti a mano. */
    var alt = fav === "NO" ? "IO" : "NO";
    var off = Math.abs(q.offset);
    var box = el("div", { class: "c6-avviso", id: "c6-come-leggere" });
    box.appendChild(el("strong", {}, "How to read this table"));
    var ul = el("ul", { style: "margin:6px 0 0 18px;padding:0" });
    [
      "The χ² of the point you set above is computed twice: in the row NO assuming " +
      "normal ordering, in the row IO assuming inverted ordering.",
      "LEFT column — \"is this point allowed IF the ordering is this one?\" " +
      "Δχ² = χ²(point) − χ²(best fit of the SAME ordering). It is 0 at the best fit " +
      "of that ordering (buttons above). This is how the tables and figures above " +
      "draw the allowed ranges of each ordering: Δχ² = 1, 4, 9 are 1σ, 2σ, 3σ.",
      "RIGHT column — \"is this point allowed at all, comparing the two orderings?\" " +
      "Δχ² = χ²(point) − χ²(overall best fit, which is " + fav + "). For " + fav +
      " it equals the left column. For " + alt + " it adds the penalty of that " +
      "ordering, χ²(" + alt + " best fit) − χ²(" + fav + " best fit) = " + num(off, 2) +
      ": so no " + alt + " point is ever closer than " + num(Math.sqrt(off), 2) +
      "σ to the best fit.",
      "Nσ = √Δχ²: the same distance in standard deviations (one parameter, " +
      "one degree of freedom)."
    ].forEach(function (s) { ul.appendChild(el("li", { style: "margin:3px 0" }, s)); });
    box.appendChild(ul);
    L.appendChild(box);
    if (q.fuori.length)
      L.appendChild(el("p", { class: "c6-fuori" },
        "OFF THE GRID: " + q.fuori.map(function (p) { return tex(p); })
          .join(", ") + " — the value is extrapolated at the edge of the grid, " +
        "not computed."));
  }

  // ------------------------------------------------------------------ grafico

  /* Curve riferite al minimo CONGIUNTO, come nelle figure del rilascio: cosi'
     la gerarchia sfavorita poggia su un pavimento pari a sqrt(offset) e la
     preferenza di ordinamento si vede nel grafico. Riferendo ciascuna al
     proprio minimo partirebbero entrambe da zero e l'ordinamento sparirebbe. */
  // -------------------------------------------------------------- esportazione

  function pianoExport() {
    /* {p: [valori nativi]} secondo le caselle. Un parametro non spuntato ha un
       valore solo, quello corrente. */
    var piano = {}, righe = 1, errore = null, marg = [];
    E.PARAMETRI.forEach(function (p) {
      var m = $("#c6-m-" + p), cv = $("#c6-v-" + p), cx = $("#c6-xn-" + p);
      if (!m || !cv || !cx) { piano[p] = [val[p]]; return; }   // riga non ancora costruita
      if (m.checked) {
        // marginalizzato: non ha un valore proprio, ma occupa una colonna
        // (scritta come "marg") e non moltiplica le righe
        marg.push(p); piano[p] = [null]; return;
      }
      if (!cv.checked) {
        var vv = parseFloat(cx.value);
        if (!isFinite(vv)) { errore = "invalid value for " + tex(p); return; }
        piano[p] = [dentro(p, nat(p, vv))];
        return;
      }
      /* dentro(): i valori nelle caselle sono arrotondati a 5 cifre e l'estremo
         arrotondato puo' cadere appena oltre l'ultimo nodo */
      var da = dentro(p, nat(p, parseFloat($("#c6-da-" + p).value)));
      var a = dentro(p, nat(p, parseFloat($("#c6-a-" + p).value)));
      var n = Math.round(parseFloat($("#c6-np-" + p).value));
      if (!isFinite(da) || !isFinite(a) || !isFinite(n) || n < 1) {
        errore = "invalid range for " + tex(p); return;
      }
      if (n > MAX_PUNTI) { errore = tex(p) + ": more than " + MAX_PUNTI + " points"; return; }
      var v = [];
      for (var i = 0; i < n; i++) v.push(n === 1 ? da : da + (a - da) * i / (n - 1));
      piano[p] = v;
      righe *= n;
    });
    return { piano: piano, righe: righe, errore: errore, marg: marg };
  }

  function taglia(righe) {
    var gz = righe >= SOGLIA_GZ;
    var br = gz ? BYTE_RIGA.gz : BYTE_RIGA.chiaro;
    var byte = righe * br, sec = righe / RIGHE_AL_SEC;
    return {
      gz: gz, byte: byte,
      max: Math.floor(MAX_BYTE / br),
      dim: byte >= 1073741824 ? (byte / 1073741824).toFixed(1) + " GB"
         : byte >= 1048576 ? (byte / 1048576).toFixed(1) + " MB"
         : byte >= 1024 ? (byte / 1024).toFixed(0) + " kB" : "",
      tempo: sec >= 20 ? ",  ~" + Math.round(sec) + " s to generate" : ""
    };
  }

  function stimaRighe() {
    var r = pianoExport(), s = $("#c6-righe");
    if (r.errore) { s.textContent = r.errore; s.className = "c6-fuori"; return; }
    s.className = "c6-nota";
    /* Costanti MISURATE su un export reale di 400 000 righe del caso a):
       114.12 byte/riga in chiaro, 20.54 compressi (5.6x), 330 000 righe/s.
       Sono stime, e la riga le scrive con "~": dipendono dal contenuto. */
    var q = taglia(r.righe);
    s.textContent = r.righe.toLocaleString("en") + " rows" +
      (q.byte > MAX_BYTE
        ? "  — the file would be ~" + q.dim + ", above the " +
          (MAX_BYTE / 1048576) + " MB limit.  About " +
          q.max.toLocaleString("en") + " rows fit."
        : "  →  " + (q.gz ? ".txt.gz (compresso)" : ".txt") +
          (q.dim ? ",  ~" + q.dim : "") + q.tempo);
  }

  async function esporta() {
    var r = pianoExport();
    if (r.errore) { alert(r.errore); return; }
    var q = taglia(r.righe);
    if (q.byte > MAX_BYTE) {
      alert("That is " + r.righe.toLocaleString("en") + " rows: the file would be " +
            "about " + q.dim + ", above the " + (MAX_BYTE / 1048576) +
            " MB limit.\n\nReduce the points: about " +
            q.max.toLocaleString("en") + " rows fit in this format.");
      return;
    }
    var P = E.PARAMETRI, piano = r.piano;
    var J0 = Math.min(corrente.J.NO, corrente.J.IO);
    var righe = [];
    righe.push("# " + "=".repeat(74));
    righe.push("# BARI GROUP " + man.rilascio + " -- Delta chi2 from the 6D chi2");
    righe.push("# Data set: " + corrente.etichetta);
    righe.push("# " + (corrente.contieneJuno
      ? "The JUNO term (4D table: sin2_th13, sin2_th12, dm2_sol, |Dm2|) is included."
      : "Data set without JUNO."));
    righe.push("#");
    righe.push("# The 6D chi2 of release 2026.a: exact sum of the global and JUNO terms on");
    righe.push("# grids with the best fit on a node (step ~0.28 sigma). Between nodes the");
    righe.push("# values are multilinearly interpolated; profiled parameters are minimised");
    righe.push("# as in the release (parabolic vertex around the lowest node). Profiles agree");
    righe.push("# with the published ones to <=0.02 in Delta chi2 (<=0.14 on one kink of");
    righe.push("# data set a); quantisation <=0.016. Scan ranges are limited to the grids");
    righe.push("# of both orderings: every value is interpolated, none extrapolated.");
    righe.push("#");
    righe.push("# BASELINE: each ordering is referred to ITS OWN minimum,");
    righe.push("#   J_NO = " + num(corrente.J.NO, 6) + "   J_IO = " + num(corrente.J.IO, 6));
    righe.push("#   offset (IO - NO) = " + num(corrente.offset, 6));
    righe.push("# The Dchi2_NO and Dchi2_IO columns are NOT comparable with one another.");
    righe.push("# Dchi2_joint_* brings both onto the joint minimum.");
    righe.push("#");
    /* COSA SONO I PARAMETRI NON SCANDITI. Restano FISSI al valore del cursore:
       il chi2 non viene minimizzato su di loro. Quindi questa tabella e' una
       SEZIONE, non un profilo -- e le tabelle 1D e 2D pubblicate su questa
       pagina sono profili. A parita' di punto una sezione sta sempre piu' in
       alto, e leggere una sezione come se fosse un profilo sovrastima la
       significativita'. Il file deve dirlo da solo: senza questa riga, chi lo
       riceve non ha modo di distinguere i due casi. */
    if (r.marg.length) {
      righe.push("# MARGINALISED PARAMETERS: the chi2 is MINIMISED over them");
      righe.push("#   " + r.marg.map(function (p) { return nomeAscii(p); }).join("   "));
      righe.push("# Their column holds the word 'marg', not a value.");
      righe.push("# With all the others marginalised this reproduces exactly the 1D");
      righe.push("# PROFILE published on this page (checked to 1e-13).");
      righe.push("#");
    }
    var fissi = P.filter(function (p) {
      return piano[p].length === 1 && r.marg.indexOf(p) < 0;
    });
    if (fissi.length) {
      righe.push("# PARAMETERS NOT SCANNED: held FIXED at the value below,");
      righe.push("#   NOT minimised and NOT marginalised.");
      righe.push("#   " + fissi.map(function (p) {
        return nomeAscii(p) + " = " + pub(p, piano[p][0]).toPrecision(8);
      }).join("   "));
      righe.push("# This table is therefore a SECTION of the 6D chi2. The 1D and 2D");
      righe.push("# tables published on this page are PROFILES (minimised over the");
      righe.push("# other parameters) and lie lower.");
    } else if (!r.marg.length) {
      righe.push("# All six parameters are scanned: none is held fixed.");
    }
    righe.push("#");
    /* Nomi ASCII senza spazi, gli stessi delle tabelle 1D pubblicate. Le unita'
       vanno su una riga a parte: scritte accanto al nome porterebbero uno spazio
       dentro il campo ("10^-3 eV^2") e ogni lettura con split() troverebbe piu'
       colonne di quante ce ne sono. E' gia' successo su questo rilascio. */
    righe.push(conv === "dm2_31"
      ? "# CONVENTION: absDm2_31 = |Dm2_31| = absDm2 + s*dm2_21/2, s = +1 NO, -1 IO."
      : "# CONVENTION: absDm2 = |Dm2| = |Dm2_31 + Dm2_32|/2 (Bari).");
    if (conv === "dm2_31") {
      righe.push("#   The same absDm2_31 is a different |Dm2| in the NO and IO columns;");
      righe.push("#   dm2_21 marginalised at fixed absDm2_31 is minimised along that line.");
    }
    righe.push("# units:  " + P.map(function (p) {
      return nomeAscii(p) + "=" + (UNITA_ASCII[p] || "dimensionless");
    }).join(", "));
    righe.push("#");
    righe.push("# " + P.map(function (p) { return nomeAscii(p); }).join("  ") +
      "  Dchi2_NO  Dchi2_IO  Dchi2_joint_NO  Dchi2_joint_IO");

    /* A BLOCCHI, NON IN UNA STRINGA SOLA. Al tetto di 10 milioni di righe il
       testo e' dell'ordine del gigabyte: costruirlo tutto in un array e poi
       join() lo farebbe esistere due volte in memoria e la scheda morirebbe.
       Qui le righe si generano a blocchi di BLOCCO, si spingono in un
       ReadableStream e (sopra SOGLIA_GZ) attraversano CompressionStream: in
       memoria non sta mai piu' di un blocco piu' l'uscita compressa.

       Fra un blocco e l'altro si cede il controllo al browser, altrimenti la
       pagina resta bloccata per tutta la generazione e sembra piantata: con
       milioni di righe sono decine di secondi. */
    var comprimi = r.righe >= SOGLIA_GZ && typeof CompressionStream === "function";
    var nomeFile = "bari2026_chi2_6d_" + caso + ".txt" + (comprimi ? ".gz" : "");
    var btn = $("#c6-scarica"), stato = $("#c6-righe");
    btn.disabled = true;
    var enc = new TextEncoder();
    var idx = P.map(function () { return 0; }), q = {}, fatte = 0;
    var testa = righe.join("\n") + "\n";

    var sorgente = new ReadableStream({
      pull: async function (c) {
        if (fatte === 0 && testa) { c.enqueue(enc.encode(testa)); testa = null; }
        var buf = [], n = 0;
        while (fatte < r.righe && n < BLOCCO) {
          P.forEach(function (p, i) { q[p] = piano[p][idx[i]]; });
          var pt = corrente.punto(q, r.marg);
          buf.push(P.map(function (p) {
            return q[p] === null ? "marg" : pub(p, q[p]).toPrecision(8);
          }).join("  ") +
            "  " + num(pt.NO.dchi2, 5) + "  " + num(pt.IO.dchi2, 5) +
            "  " + num(pt.NO.dchi2_cong, 5) + "  " + num(pt.IO.dchi2_cong, 5));
          for (var i = P.length - 1; i >= 0; i--) {
            if (++idx[i] < piano[P[i]].length) break;
            idx[i] = 0;
          }
          fatte++; n++;
        }
        if (buf.length) c.enqueue(enc.encode(buf.join("\n") + "\n"));
        if (fatte >= r.righe) { c.close(); return; }
        stato.textContent = fatte.toLocaleString("en") + " of " +
          r.righe.toLocaleString("en") + " rows…";
        await new Promise(function (ok) { setTimeout(ok, 0); });
      }
    });

    try {
      var flusso = comprimi
        ? sorgente.pipeThrough(new CompressionStream("gzip")) : sorgente;
      {
          var blob = await new Response(flusso).blob();
        var url = URL.createObjectURL(blob);
        var a = document.createElement("a");
        a.href = url;
        a.download = nomeFile;
        document.body.appendChild(a); a.click(); a.remove();
        setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
        stato.textContent = r.righe.toLocaleString("en") + " rows, " +
          (blob.size / 1048576).toFixed(1) + " MB" + (comprimi ? " compressed" : "");
      }
      stato.className = "c6-nota";
    } catch (e) {
      stato.textContent = "export failed: " + e.message;
      stato.className = "c6-fuori";
    } finally {
      btn.disabled = false;
    }
  }

  // ------------------------------------------------------------------- avvio

  async function apri(k) {
    caso = k;
    var st = $("#c6-stato");
    if (st) st.textContent = "loading…";
    if (!cache[k]) cache[k] = await E.carica(man, k, BASE);
    corrente = cache[k];
    ridisegna();
  }

  /* Da |Dm2| a |Dm2_31| e ritorno, nell'ordinamento favorito: il punto resta lo
     stesso punto fisico di quell'ordinamento. */
  function cambiaConv(nuova) {
    if (nuova === conv) return;
    var hFav = corrente.J.NO <= corrente.J.IO ? "NO" : "IO";
    var sh = E.SEGNO[hFav] * val.dm2_sol / 2;
    if (val.dm2_atm !== undefined) val.dm2_atm += nuova === "dm2_31" ? sh : -sh;
    conv = nuova;
    ridisegna();
  }

  function ridisegna() {
    corrente.conv = conv;
    E.PARAMETRI.forEach(function (p) {
      var a = asse(p);
      if (val[p] === undefined || val[p] < a.min || val[p] > a.max)
        val[p] = val[p] === undefined ? 0.5 * (a.min + a.max)
                                      : Math.min(a.max, Math.max(a.min, val[p]));
    });
    costruisci(document.getElementById("chi2-6d"));
    E.PARAMETRI.forEach(function (p) {
      var a = asse(p);
      $("#c6-n-" + p).value = num(pub(p, val[p]), 5);
      $("#c6-s-" + p).value = Math.round(1000 * (val[p] - a.min) / (a.max - a.min));
    });
    $("#c6-contenuto").textContent = (corrente.contieneJuno
      ? "The 6D chi2 of this data set includes the JUNO term (its full 4D table). "
      : "Data set without JUNO. ") +
      "Its profiles reproduce the 1D and 2D tables published above.";
    $("#c6-contenuto").className = "c6-nota";
    $("#c6-stato").textContent = "";
    stimaRighe();
    aggiorna();
  }

  async function avvia() {
    var radice = document.getElementById("chi2-6d");
    if (!radice) return;
    if (location.protocol === "file:") {
      radice.innerHTML = "<p class='c6-avviso'>The module fetches the chi2 blocks with fetch(): " +
        "browsers forbid that from file://. Open the page through a web " +
        "server.</p>";
      return;
    }
    radice.textContent = "loading the manifest…";
    try {
      var r = await fetch(BASE + "/manifest.json");
      if (!r.ok) throw new Error("manifest: HTTP " + r.status);
      man = await r.json();
      await apri(Object.keys(man.casi)[0]);
    } catch (e) {
      radice.innerHTML = "";
      radice.appendChild(el("p", { class: "c6-fuori" },
        "The module did not start: " + e.message));
    }
  }

  if (document.readyState === "loading")
    document.addEventListener("DOMContentLoaded", avvia);
  else avvia();
})();
