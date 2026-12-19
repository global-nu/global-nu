/* Motore del modulo Delta chi2 6D (versione 2, Bari Group Release 2026.a).
   Nessuna dipendenza: gira nel browser e in Node (tools/tests/test_chi2_6d*.js).

   IL DATO
     Per ogni caso e ordinamento il chi2 6D (CON JUNO nei casi b e c) e' la somma
     ESATTA di due blocchi che condividono gli assi s13 e dm2_atm:

       chi2 = A(delta, s23, s13, dm2_atm) + B(s12, dm2_sol, s13, dm2_atm)

     A = settore 4D del globale; B = settore solare + JUNO 4D (nel caso a solo il
     solare, ripetuto lungo dm2_atm). Costruiti da costruisci_6d.py nella release.

   GLI ASSI sono PROPRI di ogni caso e ordinamento: uniformi, con il best fit della
     release su un nodo (nel best fit non si interpola), passo ~0.28 sigma. delta e'
     periodico: n nodi su [0, 2pi) e l'intervallo fra l'ultimo e il primo si chiude
     attraverso 2pi. Per i cursori del pannello `assePieno` e' l'intersezione dei
     due ordinamenti: il pannello non chiede mai punti fuori tabella.

   LA BASELINE e' J della release (minimo continuo), nel manifest.

   MINIMIZZAZIONE = quella della release: si elimina un asse alla volta e il minimo
     lungo l'asse e' il vertice della parabola sui 3 nodi attorno al minimo sui nodi
     (esatto per un andamento quadratico). Cosi' profili e proiezioni coincidono con
     le sinossi della release. Sui due assi condivisi (s13, dm2_atm) i blocchi non si
     possono ridurre separatamente: si somma nodo per nodo e si minimizza la somma.

   INTERPOLAZIONE fra i nodi: multilineare (niente sovraoscillazioni).
*/
(function (root) {
  "use strict";

  var PARAMETRI = ["delta", "s23", "s13", "dm2_atm", "s12", "dm2_sol"];
  var INFO = {
    delta:   { tex: "δ/π",          unita: "π",              scala: 1 / Math.PI },
    s23:     { tex: "sin²θ₂₃", unita: "",               scala: 1 },
    s13:     { tex: "sin²θ₁₃", unita: "",               scala: 1 },
    dm2_atm: { tex: "|Δm²|",        unita: "10⁻³ eV²", scala: 1e3 },
    s12:     { tex: "sin²θ₁₂", unita: "",               scala: 1 },
    dm2_sol: { tex: "δm²",          unita: "10⁻⁵ eV²", scala: 1e5 }
  };
  var ASSI_A = ["delta", "s23", "s13", "dm2_atm"];
  var ASSI_B = ["s12", "dm2_sol", "s13", "dm2_atm"];
  var CONDIVISI = ["s13", "dm2_atm"];
  var DUEPI = 2 * Math.PI;

  // ---------------------------------------------------------------- caricamento

  function assePieno(a) {
    return { min: a.min, max: a.max, n: a.n, periodico: !!a.periodico,
             passo: a.passo || (a.n > 1 ? (a.max - a.min) / (a.n - 1) : 0) };
  }

  /* I blocchi sono gzip ma si chiamano .bin (vedi versione 1): il controllo dei
     byte magici evita di decomprimere due volte se il server l'ha gia' fatto. */
  async function scarica(url) {
    var r = await fetch(url);
    if (!r.ok) throw new Error(url + ": HTTP " + r.status);
    var buf = await r.arrayBuffer();
    var b = new Uint8Array(buf);
    if (b.length < 2 || b[0] !== 0x1f || b[1] !== 0x8b) return buf;
    if (typeof DecompressionStream === "undefined")
      throw new Error("questo browser non ha DecompressionStream: il modulo " +
                      "non puo' decomprimere i blocchi");
    var s = new Blob([buf]).stream().pipeThrough(new DecompressionStream("gzip"));
    return await new Response(s).arrayBuffer();
  }

  /* differenze int32 -> somma cumulata lungo asseDiff -> Nsigma quantizzato ->
     Dchi2 = (q*passo)^2, IN PLACE sullo stesso ArrayBuffer. */
  function decodifica(buf, shape, asseDiff, passo) {
    var q = new Int32Array(buf), tot = q.length, k, i, j, o;
    var stride = 1;
    for (k = asseDiff + 1; k < shape.length; k++) stride *= shape[k];
    var n = shape[asseDiff], blocco = n * stride;
    for (o = 0; o < tot; o += blocco)
      for (i = 1; i < n; i++)
        for (j = 0; j < stride; j++)
          q[o + i * stride + j] += q[o + (i - 1) * stride + j];
    var f = new Float32Array(buf), v;
    for (i = 0; i < tot; i++) { v = q[i] * passo; f[i] = v * v; }
    return f;
  }

  function strides(shape) {
    var N = shape.length, s = new Array(N);
    s[N - 1] = 1;
    for (var k = N - 2; k >= 0; k--) s[k] = s[k + 1] * shape[k + 1];
    return s;
  }

  // ------------------------------------------------------------- interpolazione

  /* Multilineare su N assi uniformi; un asse periodico si chiude attraverso 2pi.
     Torna {v, fuori}: `fuori` elenca gli assi (indici) in cui il punto cade oltre la
     tabella -- il valore si calcola sul bordo, ma chi lo mostra deve dirlo. */
  function interpola(arr, shape, assi, x) {
    var N = assi.length, i0 = new Array(N), i1 = new Array(N), w = new Array(N), fuori = [];
    var k;
    for (k = 0; k < N; k++) {
      var a = assi[k], t, i;
      if (a.n === 1) { i0[k] = i1[k] = 0; w[k] = 0; if (x[k] !== a.min) fuori.push(k); continue; }
      if (a.periodico) {
        t = (((x[k] - a.min) % DUEPI) + DUEPI) % DUEPI / a.passo;
        i = Math.floor(t);
        if (i > a.n - 1) i = a.n - 1;
        i0[k] = i; i1[k] = (i + 1) % a.n; w[k] = t - i;
        continue;
      }
      t = (x[k] - a.min) / a.passo;
      if (t < -1e-9 || t > a.n - 1 + 1e-9) fuori.push(k);
      if (t < 0) t = 0;
      if (t > a.n - 1) t = a.n - 1;
      i = Math.floor(t);
      if (i > a.n - 2) i = a.n - 2;
      i0[k] = i; i1[k] = i + 1; w[k] = t - i;
    }
    var st = strides(shape), v = 0;
    for (var c = 0; c < (1 << N); c++) {
      var peso = 1, off = 0;
      for (k = 0; k < N; k++) {
        var su = (c >> k) & 1;
        peso *= su ? w[k] : 1 - w[k];
        off += (su ? i1[k] : i0[k]) * st[k];
      }
      if (peso !== 0) v += peso * arr[off];
    }
    return { v: v, fuori: fuori };
  }

  // --------------------------------------------------------------- minimizzazione

  /* Minimo lungo UN asse, con la correzione parabolica della release
     (bari/combinazione._min_parabolico): vertice della parabola sui 3 nodi attorno
     al minimo sui nodi, se interno (o se l'asse e' periodico) e a curvatura
     positiva. Torna {arr, shape} senza quell'asse. */
  function minParabolico(arr, shape, asse, periodico) {
    var N = shape.length, n = shape[asse], st = strides(shape), sa = st[asse];
    var fuoriShape = shape.filter(function (_, k) { return k !== asse; });
    var nOut = fuoriShape.reduce(function (a, b) { return a * b; }, 1);
    var out = new Float64Array(nOut);
    var dopo = sa, prima = nOut / dopo, o = 0;
    for (var p = 0; p < prima; p++)
      for (var q = 0; q < dopo; q++) {
        var base = p * n * sa + q, k = 0, c0 = arr[base];
        for (var i = 1; i < n; i++) { var v = arr[base + i * sa]; if (v < c0) { c0 = v; k = i; } }
        var km = k - 1, kp = k + 1, ok = k > 0 && k < n - 1;
        if (periodico && n > 2) { km = (k - 1 + n) % n; kp = (k + 1) % n; ok = true; }
        if (ok) {
          var cm = arr[base + km * sa], cp = arr[base + kp * sa], a = cp - 2 * c0 + cm;
          if (a > 0) c0 -= (cp - cm) * (cp - cm) / (8 * a);
        }
        out[o++] = c0;
      }
    return { arr: out, shape: fuoriShape };
  }

  /* min (vecchia versione, senza parabola) di arr su tutti gli assi NON in `tieni`.
     Tenuta per compatibilita' con chi la importa. */
  function minLungo(arr, shape, tieni) {
    var N = shape.length, stride = strides(shape), k;
    var formaOut = tieni.map(function (k) { return shape[k]; });
    var nOut = formaOut.reduce(function (a, b) { return a * b; }, 1);
    var out = new Float64Array(nOut).fill(Infinity);
    var strideOut = strides(formaOut.length ? formaOut : [1]);
    var tot = arr.length, idx = new Array(N).fill(0);
    for (var i = 0; i < tot; i++) {
      var o = 0;
      for (k = 0; k < tieni.length; k++) o += idx[tieni[k]] * strideOut[k];
      if (arr[i] < out[o]) out[o] = arr[i];
      for (k = N - 1; k >= 0; k--) { if (++idx[k] < shape[k]) break; idx[k] = 0; }
    }
    return { arr: out, shape: formaOut };
  }

  // ------------------------------------------------------------------- il caso

  function Caso(man, caso, blocchi) {
    this.man = man;
    this.caso = caso;
    this.voce = man.casi[caso];
    this.etichetta = this.voce.etichetta;
    this.J = this.voce.J;
    this.offset = this.voce.offset;
    this.contieneJuno = !!this.voce.contiene_juno;
    this.bf = { NO: this.voce.ordinamenti.NO.bf, IO: this.voce.ordinamenti.IO.bf };
    var self = this;
    this.assi = {};                 // assi[h][p]
    ["NO", "IO"].forEach(function (h) {
      self.assi[h] = {};
      PARAMETRI.forEach(function (p) { self.assi[h][p] = assePieno(self.voce.ordinamenti[h].assi[p]); });
    });
    /* Per i cursori e l'export: l'INTERSEZIONE dei due ordinamenti (dal
       2026-09-25; prima era l'unione). Ogni punto che il pannello puo' chiedere
       sta dentro entrambe le griglie, quindi si interpola sempre e non si
       finisce mai sul bordo. */
    this.assePieno = {};
    PARAMETRI.forEach(function (p) {
      var a = self.assi.NO[p], b = self.assi.IO[p];
      var lo = Math.max(a.min, b.min), hi = Math.min(a.max, b.max);
      if (a.periodico) { lo = 0; hi = DUEPI; }
      var passo = Math.min(a.passo, b.passo);
      self.assePieno[p] = { min: lo, max: hi, passo: passo, periodico: a.periodico,
                            n: Math.round((hi - lo) / passo) + 1 };
    });
    this.s13c = this.assePieno.s13;       // compatibilita' col pannello
    this.blk = blocchi;                   // {A: {NO, IO}, B: {NO, IO}} Float32Array
    this.min = { A: {}, B: {} };
    this.shape = { A: {}, B: {} };
    ["NO", "IO"].forEach(function (h) {
      ["A", "B"].forEach(function (b) {
        self.min[b][h] = self.voce.ordinamenti[h][b].min;
        self.shape[b][h] = self.voce.ordinamenti[h][b].shape;
      });
    });
    this._cache = {};
    /* ANCORAGGIO AL BEST FIT (dal 2026-09-25). Nel best fit della release, che e'
       un nodo, la griglia 6D ricostruita non vale esattamente J: la differenza e'
       di pochi 1e-3 (c: +0.0006 NO, -0.0014 IO), meta' quantizzazione dei due
       blocchi (ciascuno riferito al proprio minimo) e meta' interpolazione dei
       termini. Si sposta ogni ordinamento di quella costante, cosi' che nel best
       fit chi2 = J esattamente e quindi Delta chi2 = 0; l'offset IO - NO resta
       quello pubblicato. `ancora` conserva lo spostamento applicato. */
    this.ancora = {};
    ["NO", "IO"].forEach(function (h) {
      var d = self.J[h] - self.chi2(self.bf[h], h).chi2;
      self.min.A[h] += d;
      self.ancora[h] = d;
    });
  }

  Caso.prototype._assiBlocco = function (b, h, nomi) {
    var A = this.assi[h];
    return nomi.map(function (p) { return A[p]; });
  };

  Caso.prototype.chi2 = function (x, hier) {
    var rA = interpola(this.blk.A[hier], this.shape.A[hier], this._assiBlocco("A", hier, ASSI_A),
                       ASSI_A.map(function (p) { return x[p]; }));
    var rB = interpola(this.blk.B[hier], this.shape.B[hier], this._assiBlocco("B", hier, ASSI_B),
                       ASSI_B.map(function (p) { return x[p]; }));
    var fuori = [];
    rA.fuori.forEach(function (k) { if (fuori.indexOf(ASSI_A[k]) < 0) fuori.push(ASSI_A[k]); });
    rB.fuori.forEach(function (k) { if (fuori.indexOf(ASSI_B[k]) < 0) fuori.push(ASSI_B[k]); });
    var abs = rA.v + this.min.A[hier] + rB.v + this.min.B[hier];
    return { chi2: abs, dchi2: Math.max(0, abs - this.J[hier]), fuori: fuori };
  };

  /* CONVENZIONE di dm2_atm (dal 2026-09-30). "bari": x.dm2_atm e' |Dm2| =
     |Dm2_31 + Dm2_32|/2, la variabile delle griglie. "dm2_31": x.dm2_atm e'
     |Dm2_31|, e la variabile Bari dipende dall'ordinamento:
         |Dm2| = |Dm2_31| - s*dm2_sol/2,   s = +1 NO, -1 IO   (unita' native, eV^2)
     Stesso chi2, letto in un'altra variabile: nessuna approssimazione.
     UN SOLO CASO non e' un semplice cambio di punto: dm2_sol marginalizzato con
     |Dm2_31| fisso, perche' allora |Dm2| si muove con dm2_sol. Li' si scandiscono
     i nodi di dm2_sol (a ciascuno il suo |Dm2|) e si prende il vertice parabolico,
     come fa la release lungo ogni asse (_margSol31). */
  var SEGNO = { NO: 1, IO: -1 };
  Caso.prototype.conv = "bari";
  Caso.prototype.bari = function (x, h) {
    if (this.conv !== "dm2_31") return x;
    var y = {};
    PARAMETRI.forEach(function (p) { y[p] = x[p]; });
    y.dm2_atm = x.dm2_atm - SEGNO[h] * x.dm2_sol / 2;
    return y;
  };
  /* Asse di |Dm2_31| per i cursori: dentro la griglia Bari per ENTRAMBI gli
     ordinamenti e per ogni dm2_sol del cursore. */
  Caso.prototype.asse31 = function () {
    var a = this.assePieno.dm2_atm, d = this.assePieno.dm2_sol.max / 2;
    var lo = a.min + d, hi = a.max - d;
    return { min: lo, max: hi, passo: a.passo, periodico: false,
             n: Math.round((hi - lo) / a.passo) + 1 };
  };
  Caso.prototype._margSol31 = function (x, h, marg) {
    var a = this.assi[h].dm2_sol, am = this.assi[h].dm2_atm, s = SEGNO[h];
    var resto = marg.filter(function (p) { return p !== "dm2_sol"; });
    var T = new Float64Array(a.n), fuori = [], self = this, y = {};
    PARAMETRI.forEach(function (p) { y[p] = x[p]; });
    for (var j = 0; j < a.n; j++) {
      y.dm2_sol = a.min + j * a.passo;
      y.dm2_atm = x.dm2_atm - s * y.dm2_sol / 2;
      if (y.dm2_atm < am.min - 1e-15 || y.dm2_atm > am.max + 1e-15) { T[j] = Infinity; continue; }
      var r = resto.length ? self.chi2marg(y, h, resto) : self.chi2(y, h);
      T[j] = r.chi2;
      r.fuori.forEach(function (p) { if (p !== "dm2_atm" && fuori.indexOf(p) < 0) fuori.push(p); });
    }
    var k = 0;
    for (j = 1; j < a.n; j++) if (T[j] < T[k]) k = j;
    var v = T[k];
    if (k > 0 && k < a.n - 1 && isFinite(T[k - 1]) && isFinite(T[k + 1])) {
      var c = T[k + 1] - 2 * v + T[k - 1];
      if (c > 0) v -= (T[k + 1] - T[k - 1]) * (T[k + 1] - T[k - 1]) / (8 * c);
    }
    return { chi2: v, dchi2: Math.max(0, v - this.J[h]), fuori: fuori };
  };

  Caso.prototype.punto = function (x, marg) {
    var J0 = Math.min(this.J.NO, this.J.IO), out = { fuori: [] }, self = this;
    ["NO", "IO"].forEach(function (h) {
      var m = marg && marg.length;
      var r = (self.conv === "dm2_31" && m && marg.indexOf("dm2_sol") >= 0 &&
               marg.indexOf("dm2_atm") < 0)
        ? self._margSol31(x, h, marg)
        : m ? self.chi2marg(self.bari(x, h), h, marg) : self.chi2(self.bari(x, h), h);
      // scala congiunta = Delta chi2 proprio + distanza fra i due J (l'offset)
      var cong = r.dchi2 + (self.J[h] - J0);
      out[h] = { chi2: r.chi2, dchi2: r.dchi2, dchi2_cong: cong,
                 nsigma: Math.sqrt(r.dchi2),
                 nsigma_cong: Math.sqrt(cong) };
      r.fuori.forEach(function (p) { if (out.fuori.indexOf(p) < 0) out.fuori.push(p); });
    });
    out.offset = this.offset;
    return out;
  };

  /* Blocco ridotto: eliminati (con la parabola) gli assi marginalizzati che NON sono
     condivisi. In cache per (gerarchia, blocco, insieme marginalizzato). */
  Caso.prototype._riduci = function (b, h, marg) {
    var nomi = b === "A" ? ASSI_A : ASSI_B;
    var chiave = h + b + "|" + marg.slice().sort().join(",");
    if (this._cache[chiave]) return this._cache[chiave];
    var arr = this.blk[b][h], shape = this.shape[b][h].slice(), tenuti = nomi.slice();
    for (var i = nomi.length - 1; i >= 0; i--) {
      var p = nomi[i];
      if (marg.indexOf(p) >= 0 && CONDIVISI.indexOf(p) < 0) {
        var r = minParabolico(arr, shape, i, this.assi[h][p].periodico);
        arr = r.arr; shape = r.shape; tenuti.splice(i, 1);
      }
    }
    var self = this;
    var res = { arr: arr, shape: shape, nomi: tenuti,
                assi: tenuti.map(function (p) { return self.assi[h][p]; }) };
    this._cache[chiave] = res;
    return res;
  };

  Caso.prototype.chi2marg = function (x, hier, marg) {
    if (!marg || !marg.length) return this.chi2(x, hier);
    var RA = this._riduci("A", hier, marg), RB = this._riduci("B", hier, marg);
    var cm = CONDIVISI.filter(function (p) { return marg.indexOf(p) >= 0; });
    var fuori = [], y = {}, self = this;
    PARAMETRI.forEach(function (p) { y[p] = x[p]; });
    function segna(r, nomi) {
      r.fuori.forEach(function (k) {
        var p = nomi[k];
        if (marg.indexOf(p) < 0 && fuori.indexOf(p) < 0) fuori.push(p);
      });
    }
    function valuta() {
      var a = interpola(RA.arr, RA.shape, RA.assi, RA.nomi.map(function (p) { return y[p]; }));
      var b = interpola(RB.arr, RB.shape, RB.assi, RB.nomi.map(function (p) { return y[p]; }));
      segna(a, RA.nomi); segna(b, RB.nomi);
      return a.v + b.v;
    }
    var v;
    if (!cm.length) {
      v = valuta();
    } else {
      // assi condivisi marginalizzati: tabella della SOMMA sui loro nodi, poi
      // minimo con la parabola, un asse alla volta
      var ax = cm.map(function (p) { return self.assi[hier][p]; });
      var shape = ax.map(function (a) { return a.n; });
      var tot = shape.reduce(function (a, b) { return a * b; }, 1);
      var T = new Float64Array(tot), st = strides(shape);
      for (var i = 0; i < tot; i++) {
        for (var k = 0; k < ax.length; k++) {
          var j = Math.floor(i / st[k]) % shape[k];
          y[cm[k]] = ax[k].min + j * ax[k].passo;
        }
        T[i] = valuta();
      }
      var arr = T, sh = shape;
      for (var k2 = ax.length - 1; k2 >= 0; k2--) {
        var r = minParabolico(arr, sh, k2, ax[k2].periodico);
        arr = r.arr; sh = r.shape;
      }
      v = arr[0];
    }
    /* max(0, ...): un profilo col vertice parabolico puo' scendere di ~1e-3 sotto
       il nodo del best fit; un Delta chi2 negativo non ha significato */
    var abs = v + this.min.A[hier] + this.min.B[hier];
    return { chi2: abs, dchi2: Math.max(0, abs - this.J[hier]), fuori: fuori };
  };

  /* Profilo 1D sui nodi di `p` (assi dell'ordinamento): a ogni nodo gli altri cinque
     sono minimizzati come nella release. E' la quantita' delle sinossi. */
  Caso.prototype.profilo1d = function (p, hier) {
    var a = this.assi[hier][p], marg = PARAMETRI.filter(function (q) { return q !== p; });
    var x = new Float64Array(a.n), d = new Float64Array(a.n), q = {}, self = this;
    PARAMETRI.forEach(function (k) { q[k] = self.bf[hier][k]; });
    for (var i = 0; i < a.n; i++) {
      x[i] = a.min + i * a.passo;
      q[p] = x[i];
      d[i] = this.chi2marg(q, hier, marg).dchi2;
    }
    return { x: x, dchi2: d, asse: a };
  };

  /* Sezione 1D: `p` varia, gli altri cinque restano al valore dato. */
  Caso.prototype.sezione1d = function (p, hier, fisso, n) {
    var a = this.assePieno[p];
    n = n || a.n;
    var x = new Float64Array(n), d = new Float64Array(n), q = {};
    PARAMETRI.forEach(function (k) { q[k] = fisso[k]; });
    for (var i = 0; i < n; i++) {
      x[i] = n === 1 ? a.min : a.min + (a.max - a.min) * i / (n - 1);
      q[p] = x[i];
      d[i] = this.chi2(q, hier).dchi2;
    }
    return { x: x, dchi2: d, asse: a };
  };

  root.Chi26D = {
    PARAMETRI: PARAMETRI,
    INFO: INFO,
    SEGNO: SEGNO,
    ASSI_A: ASSI_A,
    ASSI_B: ASSI_B,
    CONDIVISI: CONDIVISI,
    interpola: interpola,
    decodifica: decodifica,
    minParabolico: minParabolico,
    minLungo: minLungo,
    Caso: Caso,
    /* Carica i quattro blocchi (A, B per NO e IO) di un caso. `leggi(nomeFile)` torna
       un ArrayBuffer gia' decompresso: nel browser e' `scarica`, nei test una lettura
       da disco -- cosi' il collaudo prova il codice che gira davvero. */
    async carica(man, caso, base, leggi) {
      if (man.versione !== 2) throw new Error("manifest di versione " + man.versione +
                                              ": questo motore legge la versione 2");
      leggi = leggi || function (f) { return scarica(base.replace(/\/$/, "") + "/" + f); };
      var passo = man.passo_nsigma, v = man.casi[caso], blk = { A: {}, B: {} };
      for (var h of ["NO", "IO"])
        for (var b of ["A", "B"]) {
          var o = v.ordinamenti[h][b];
          blk[b][h] = decodifica(await leggi(o.file), o.shape, man.diff_axis[b], passo);
        }
      return new Caso(man, caso, blk);
    },
    scarica: scarica
  };
})(typeof module !== "undefined" && module.exports ? module.exports : window);
