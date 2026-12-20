(function(){
/* gallery built from a list, so adding a figure is one line */
const F2=[["s23_s13","sin&sup2;&theta;<sub>23</sub> &ndash; sin&sup2;&theta;<sub>13</sub>"],
          ["s23_dm2atm","sin&sup2;&theta;<sub>23</sub> &ndash; |&Delta;m&sup2;|"],
          ["s23_delta","sin&sup2;&theta;<sub>23</sub> &ndash; &delta;/&pi;"],
          ["dm2ee_dm2sol","&Delta;m&sup2;<sub>ee</sub> &ndash; &delta;m&sup2;"],
          ["s12_dm2sol","sin&sup2;&theta;<sub>12</sub> &ndash; &delta;m&sup2;"]];
const card=(src,tit,pdf)=>`<figure><a href="${src}" target="_blank" rel="noopener">
  <img src="${src}" width="2524" height="1670" alt="${tit.replace(/<[^>]*>/g,'')}" loading="lazy"></a>
  <figcaption><b>${tit}</b><a href="${pdf}">PDF</a></figcaption></figure>`;
document.getElementById('gal2').innerHTML = F2.map(([k,t])=>
  card(`release-2026a/figures/2D/bari2026_2D_${k}.png`,t,`release-2026a/figures/2D/bari2026_2D_${k}.pdf`)).join('');

/* The "run online" buttons only make sense if the page is served from a
   reachable host: from file:// there is nothing for Binder or Colab to fetch,
   and a dead link is worse than an absent one. */
(function(){
  /* ------------------------------------------------------------------
     PUBLIC_REPO — the only line to touch.

     Empty  -> the Binder and Colab buttons DO NOT appear. This is the current
               state: these results sit behind authentication (.htaccess), and
               Binder and Colab only work by fetching notebook and data from a
               PUBLIC repository. Making them work would put the same data in
               the clear on GitHub, i.e. undo the protection. That is not an
               implementation choice: it is a choice about who may see the
               results, and it belongs upstream.

     Set to "user/repo" -> the two buttons appear on their own, with nothing
               else to change. Do this when the results become public
               (typically when the paper comes out) -- and at that point the
               .htaccess should be revisited too, because keeping the site
               protected while the data sit on GitHub is protection in
               appearance only.

     NOTEBOOK_IN_REPO: path of the .ipynb inside that repository.
     ------------------------------------------------------------------ */
  const PUBLIC_REPO = "";
  const NOTEBOOK_IN_REPO = "Bari_Group_Results/notebook/bari2026_figures.ipynb";

  const el = document.getElementById('online');
  const host = location.hostname;
  const servita = location.protocol === 'http:' || location.protocol === 'https:';
  const pubblica = servita && host && host !== 'localhost' && host !== '127.0.0.1';

  /* JupyterLite is STATIC: any server will do, even a local one, and from there
     it already works -- notebook and data are inside the build. Binder and Colab
     instead must FETCH from a reachable host. The conditions are distinct. */
  let html = servita
    ? `<a class="file" target="_blank" rel="noopener"
        href="release-2026a/lite/lab/index.html?path=bari2026_figures.ipynb">
        <span class="ext">LITE</span><span><span class="n">JupyterLite</span>
        <span class="d">opens in a new tab; runs in this browser, nothing installed, no account</span></span></a>`
    : `<div class="file" style="opacity:.55;cursor:default"><span class="ext">&mdash;</span>
        <span><span class="n">Open this page through a web server</span>
        <span class="d">from file:// the in-browser notebook cannot load</span></span></div>`;

  if (PUBLIC_REPO && pubblica) {
    const nb = encodeURIComponent(NOTEBOOK_IN_REPO);
    html += `<a class="file" href="https://mybinder.org/v2/gh/${PUBLIC_REPO}/HEAD?labpath=${nb}" target="_blank" rel="noopener noreferrer">
        <span class="ext">BINDER</span><span><span class="n">Binder</span>
        <span class="d">full environment, a minute to start</span></span></a>
       <a class="file" href="https://colab.research.google.com/github/${PUBLIC_REPO}/blob/main/${NOTEBOOK_IN_REPO}" target="_blank" rel="noopener noreferrer">
        <span class="ext">COLAB</span><span><span class="n">Google Colab</span>
        <span class="d">needs a Google account</span></span></a>`;
  }
  /* If PUBLIC_REPO is empty nothing is added: no greyed-out buttons, no
     promises. JupyterLite already covers online execution in full, and
     announcing two routes that do not exist only confuses. */
  el.innerHTML = html;
})();

})();

/* Indice della pagina (v2): riquadri "Contents" sotto l'intestazione + barra fissa che
   compare dopo. Voci dalle <section> con un <h2>, anche quelle aggiunte dal sito. */
(function () {
  var ICON = {
    download: '<path d="M12 4v11"/><path d="m7 10 5 5 5-5"/><path d="M5 20h14"/>',
    key: '<path d="M4 19V9"/><path d="M10 19V5"/><path d="M16 19v-7"/><path d="M22 19H2"/>',
    sets: '<rect x="3" y="4" width="18" height="5" rx="1.5"/><rect x="3" y="10.5" width="18" height="5" rx="1.5"/><rect x="3" y="17" width="18" height="3" rx="1.5"/>',
    best: '<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3"/>',
    read: '<path d="M4 5h7a3 3 0 0 1 3 3v12a2 2 0 0 0-2-2H4z"/><path d="M20 5h-5a3 3 0 0 0-3 3"/>',
    nota: '<path d="M5 7h14M5 12h10M5 17h6"/><path d="m17 15 3 3-3 3"/>',
    run: '<path d="M8 5v14l11-7z"/>',
    fig: '<path d="M3 20 9 9l5 7 3-4 4 8z"/><circle cx="17" cy="6" r="2"/>',
    plane: '<ellipse cx="12" cy="12" rx="9" ry="5" transform="rotate(-25 12 12)"/><ellipse cx="12" cy="12" rx="4.5" ry="2.3" transform="rotate(-25 12 12)"/>',
    code: '<path d="m9 8-5 4 5 4"/><path d="m15 8 5 4-5 4"/>',
    news: '<path d="M12 3v3M12 18v3M3 12h3M18 12h3M5.6 5.6l2.1 2.1M16.3 16.3l2.1 2.1M5.6 18.4l2.1-2.1M16.3 7.7l2.1-2.1"/>',
    six: '<path d="M12 3 20 7.5v9L12 21l-8-4.5v-9z"/><path d="M12 12 20 7.5M12 12v9M12 12 4 7.5"/>',
    paths: '<path d="M3 18 8 13l4 3 9-10"/><path d="M3 18l6-9 5 4 7-7"/>'
  };
  /* parola chiave nel titolo -> [etichetta, descrizione, icona, gruppo] */
  var MAPPA = [
    [/six parameters, all data/i, "The six parameters", "Best fits and 1, 2, 3σ ranges, both orderings; copy as LaTeX, Python, Mathematica", "best", 0],
    [/key numbers/i, "Key numbers", "Mass ordering, octant, CP: the headline answers", "key", 0],
    [/where the preference/i, "Where the NO preference comes from", "JUNO and atmospheric data together; the data removed in turn", "paths", 1],
    [/four paths/i, "Four paths to the same answer", "Table III: the data added in four orders", "paths", 1],
    [/compare the data sets: the/i, "Compare the profiles", "Overlay the data sets, NO and IO side by side", "fig", 1],
    [/allowed regions/i, "Compare the 2D regions", "Pick a pair of parameters; overlay the data sets", "plane", 1],
    [/five data sets/i, "The five data sets", "What each combination contains, and its verdict", "sets", 1],
    [/what each data set/i, "What each data set measures", "Table I: sensitivity of each data set", "sets", 1],
    [/best fits/i, "Best fits, every data set", "1, 2, 3σ ranges for the five steps of the combination", "best", 1],
    [/synopsis/i, "Synopsis figures", "The 1D profiles of all six parameters", "fig", 1],
    [/two-dimensional/i, "2D planes", "Allowed regions, both orderings", "plane", 1],
    [/figures from the paper/i, "Figures from the paper", "Figs. 1–14, with short captions", "fig", 1],
    [/get the data/i, "Download the tables", "1D, 2D and the full 6D Δχ², plain text", "download", 2],
    [/6d/i, "6D explorer", "Δχ² at any point; export your own table", "six", 2],
    [/how to read/i, "How to read the tables", "Baselines, offsets, degrees of freedom", "read", 2],
    [/notation/i, "Notation & conversions", "|Δm²|, Δm²₃₁, Δm²₃₂: definitions and converter", "nota", 2],
    [/run it/i, "Notebook in the browser", "Redraw every figure, nothing to install", "run", 2],
    [/quick start/i, "Quick start", "Three lines of Python to read a file", "code", 2],
    [/what.s new/i, "What’s new & how to cite", "New data, BibTeX, contact", "news", 2]];
  var GRUPPI = ["Quick results", "Physics & interpretation", "Data & tools"];
  /* un dato VERO, letto dalla pagina stessa: se non si trova, nessuna etichetta */
  function etichetta(v) {
    var s = v.sec, x;
    try {
      if (/key numbers/i.test(v.titolo)) {
        x = s.querySelector("tbody td");
        var t = x && x.textContent.match(/(NO|IO) at ([\d.]+)\u03c3/);
        return t ? t[1] + " " + t[2] + "\u03c3" : "";
      }
      if (/get the data/i.test(v.titolo)) { x = s.querySelectorAll("a.gd-f").length; return x ? x + " files" : ""; }
      if (/synopsis|two-dimensional/i.test(v.titolo)) { x = s.querySelectorAll("figure").length; return x ? x + " figures" : ""; }
      if (/six parameters, all data/i.test(v.titolo)) return "all data";
      if (/best fits/i.test(v.titolo)) return "5 data sets";
      if (/where the preference/i.test(v.titolo)) { x = s.querySelector(".anv-v"); return x ? x.firstChild.textContent.replace("\u03c3", "\u03c3").trim() : ""; }
      if (/compare the data sets|allowed regions/i.test(v.titolo)) return "interactive";
      if (/five data sets/i.test(v.titolo)) return "SolRea \u2192 all data";
      if (/6d/i.test(v.titolo)) return "interactive";
      if (/run it/i.test(v.titolo)) return "no install";
      if (/quick start/i.test(v.titolo)) return "Python \u00b7 pandas";
      if (/how to read/i.test(v.titolo)) return "read first";
      if (/what.s new/i.test(v.titolo)) {
        x = [].map.call(s.querySelectorAll(".nv-d"), function (e) { return e.textContent.trim(); });
        return x.join(" \u00b7 ");
      }
    } catch (e) {}
    return "";
  }
  function slug(t) { return t.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, ""); }
  function riquadro(v, k, anima) {
    var a = document.createElement("a");
    a.className = "toc-a"; a.href = "#" + v.sec.id; a.dataset.k = k;
    if (anima) a.style.animationDelay = (40 * k) + "ms";
    a.innerHTML = '<span class="toc-i"><svg viewBox="0 0 24 24" aria-hidden="true">' + ICON[v.ic] +
      '</svg></span><span class="toc-x"><b>' + v.lab + "</b><small>" + v.desc + "</small>" +
      '<span class="toc-tag">' + (v.tag || "") + '</span></span><span class="toc-bar"></span>' +
      '<span class="toc-n">' + String(v.num).padStart(2, "0") + "</span>";
    a.style.setProperty("--gc", "var(--g" + v.g + ")");
    return a;
  }
  function avvia() {
    var voci = [];
    document.querySelectorAll("section").forEach(function (sec) {
      var h = sec.querySelector("h2"); if (!h) return;
      var t = h.textContent.trim(), m = null;
      for (var i = 0; i < MAPPA.length; i++) if (MAPPA[i][0].test(t)) { m = MAPPA[i]; break; }
      var ord = m ? MAPPA.indexOf(m) : 99;
      if (!m) m = [null, t, "", "nota", 2];
      if (!sec.id) sec.id = "s-" + slug(t);
      voci.push({ sec: sec, lab: m[1], desc: m[2], ic: m[3], g: m[4], titolo: t, ord: ord });
    });
    voci.forEach(function (v, i) { v.num = i + 1; v.tag = etichetta(v); });            // numerazione = ordine nella pagina
    function riempi(dove, anima) {
      var g = document.getElementById(dove); if (!g) return [];
      var col = GRUPPI.map(function (n) {
        var d = document.createElement("div");
        var nn = voci.filter(function (v) { return v.g === GRUPPI.indexOf(n); }).length;
        d.innerHTML = '<div class="toc-gt">' + n + ' <b>' + nn + '</b></div><div class="toc-c"></div>';
        g.appendChild(d); return d.querySelector(".toc-c");
      });
      var k = 0, link = [];
      [0, 1, 2].forEach(function (gr) {
        voci.filter(function (v) { return v.g === gr; })
            .sort(function (a, b) { return a.ord - b.ord; })        // per importanza, non per pagina
            .forEach(function (v) { var a = riquadro(v, k++, anima); col[gr].appendChild(a); link.push(a); });
      });
      return link;
    }
    riempi("toc-g", true);
    var tutti = riempi("tb-g", false);
    var tb = document.getElementById("tb"), toc = document.getElementById("contents");
    var tn = document.getElementById("tb-n"), tt = document.getElementById("tb-t");
    var bar = document.getElementById("tb-bar"), bt = document.getElementById("tb-b");
    var cur = -1, seg = document.createElement("div");
    seg.className = "tb-seg";
    voci.forEach(function (v, i) {
      var b = document.createElement("i");
      b.title = v.titolo; b.style.setProperty("--sc", "var(--g" + v.g + ")");
      b.addEventListener("click", function () { vai(i); });
      seg.appendChild(b);
    });
    tb.insertBefore(seg, document.getElementById("tb-d"));
    var segs = seg.querySelectorAll("i");
    function vai(i) {
      if (i < 0 || i >= voci.length) return;
      tb.classList.remove("tb--open"); bt.setAttribute("aria-expanded", "false");
      var lento = !matchMedia("(prefers-reduced-motion: reduce)").matches;
      voci[i].sec.scrollIntoView({ block: "start", behavior: lento ? "smooth" : "auto" });
      history.replaceState(null, "", "#" + voci[i].sec.id);
    }
    function aggiorna() {
      var fuori = toc.getBoundingClientRect().bottom < 0;
      tb.classList.toggle("tb--su", fuori);
      if (!fuori) tb.classList.remove("tb--open");
      var y = window.scrollY + (parseFloat(getComputedStyle(voci[0].sec).scrollMarginTop) || 90) + 20, c = -1;
      voci.forEach(function (v, i) { if (v.sec.offsetTop <= y) c = i; });
      if (c !== cur) {
        cur = c;
        tn.textContent = c >= 0 ? String(voci[c].num).padStart(2, "0") + " / " + String(voci.length).padStart(2, "0") : "";
        tt.textContent = c >= 0 ? voci[c].titolo : "";
        tutti.forEach(function (a) { a.classList.toggle("on", c >= 0 && a.getAttribute("href") === "#" + voci[c].sec.id); });
        segs.forEach(function (b, i) { b.classList.toggle("on", i === c); b.classList.toggle("fatto", i < c); });
        tn.style.setProperty("--sc", c >= 0 ? "var(--g" + voci[c].g + ")" : "var(--accent)");
      }
      var h = document.documentElement;
      bar.style.width = (100 * h.scrollTop / Math.max(1, h.scrollHeight - h.clientHeight)) + "%";
    }
    document.addEventListener("click", function (e) {
      var a = e.target.closest("a.toc-a"); if (!a) return;
      var i = voci.findIndex(function (v) { return "#" + v.sec.id === a.getAttribute("href"); });
      if (i >= 0) { e.preventDefault(); vai(i); }
    });
    bt.addEventListener("click", function () {
      var o = tb.classList.toggle("tb--open"); bt.setAttribute("aria-expanded", o ? "true" : "false");
    });
    document.getElementById("tb-p").addEventListener("click", function () { vai(Math.max(0, cur - 1)); });
    document.getElementById("tb-x").addEventListener("click", function () { vai(Math.min(voci.length - 1, cur + 1)); });
    document.addEventListener("keydown", function (e) { if (e.key === "Escape") tb.classList.remove("tb--open"); });
    window.addEventListener("scroll", aggiorna, { passive: true });
    window.addEventListener("resize", aggiorna);
    aggiorna();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", avvia);
  else avvia();
})();


(function(){
var D={"order":["SolRea","SolRea_JUNO","SolRea_JUNO_ACdis","SolRea_JUNO_AC","ALL"],"label":{"SolRea":"SolRea","SolRea_JUNO":"SolRea + JUNO","SolRea_JUNO_ACdis":"SolRea + JUNO + ACdis","SolRea_JUNO_AC":"SolRea + JUNO + AC","ALL":"All data"},"final":"ALL","sets":{"SolRea":{"NO":{"dsol":7.7439230846236375,"atm":{"bf":2.509086965544133,"ep":0.053624436283104204,"em":0.05371746505659046,"r":[[[2.4553695004875427,2.5627114018272374]],[[2.4011511186979653,2.616155040987676]],[[2.346247936841904,2.6691329714916736]]],"o":[false,false,false]},"d31":{"bf":2.547816029921645,"ep":0.05371777435821991,"em":0.05355067005610856,"r":[[[2.494265359865536,2.6015338042798644]],[[2.43978535125219,2.6548253909884076]],[[2.384997691023566,2.7078974679233534]]],"o":[false,false,false]},"d32":{"bf":2.4703908063795175,"ep":0.053573896862347314,"em":0.053541990793448416,"r":[[[2.4168488155860692,2.523964703241865]],[[2.3623683122408723,2.5773820498291755]],[[2.3075390319965328,2.6304895171334475]]],"o":[false,false,false]}},"IO":{"dsol":7.743922931434905,"atm":{"bf":-2.538301872166576,"ep":0.05395993862746494,"em":0.053219749040667785,"r":[[[-2.591521621207244,-2.484341933539111]],[[-2.64520720776122,-2.4300223454970036]],[[-2.695,-2.375094812469937]]],"o":[false,false,true]},"d31":{"bf":-2.499540289230364,"ep":0.05373576415701551,"em":0.05332128585378752,"r":[[[-2.552861575084152,-2.4458045250733487]],[[-2.6064763741867902,-2.3911947968370164]],[[-2.6508374999999997,-2.336426424614439]]],"o":[false,false,true]},"d32":{"bf":-2.5770366110723577,"ep":0.053858161445724355,"em":0.05335865038959406,"r":[[[-2.6303952614619517,-2.5231784496266334]],[[-2.683928546704965,-2.4687046900305605]],[[-2.7208375,-2.4138713110586987]]],"o":[false,false,true]}}},"SolRea_JUNO":{"NO":{"dsol":7.465856692885599,"atm":{"bf":2.4750399594623995,"ep":0.018701760631514245,"em":0.016366907126690033,"r":[[[2.458673052335709,2.4937417200939134]],[[2.4422222770841464,2.517572328227739]],[[2.4236608807336695,2.5414037191452294]]],"o":[false,false,false]},"d31":{"bf":2.512344813578899,"ep":0.01871016889338703,"em":0.01638099209063,"r":[[[2.495963821488269,2.5310549824722863]],[[2.479473285963004,2.554965686893603]],[[2.4608823125740846,2.578825297169516]]],"o":[false,false,false]},"d32":{"bf":2.437692669645699,"ep":0.018670212449598423,"em":0.016348469457402436,"r":[[[2.4213442001882965,2.4563628820952976]],[[2.4049418636648454,2.4801895324143834]],[[2.386421929776117,2.5040085060348085]]],"o":[false,false,false]}},"IO":{"dsol":7.470455263143886,"atm":{"bf":-2.527616402923717,"ep":0.017336933671942452,"em":0.015562294588036037,"r":[[[-2.5431786975117534,-2.510279469251775]],[[-2.558747251588696,-2.4889467144292508]],[[-2.5766410290595614,-2.4667456520571016]]],"o":[false,false,false]},"d31":{"bf":-2.490279184236067,"ep":0.01732176949807056,"em":0.015455369040706136,"r":[[[-2.505734553276773,-2.4729574147379965]],[[-2.521325434889767,-2.451717396952399]],[[-2.5392139847354627,-2.429558441644073]]],"o":[false,false,false]},"d32":{"bf":-2.564972104918126,"ep":0.017402158619192563,"em":0.015544374466613681,"r":[[[-2.58051647938474,-2.5475699462989336]],[[-2.596149554233769,-2.526138723379314]],[[-2.6141043866482834,-2.5039065126102513]]],"o":[false,false,false]}}},"SolRea_JUNO_ACdis":{"NO":{"dsol":7.466493735331622,"atm":{"bf":2.478313554528094,"ep":0.016275509782339662,"em":0.016587266250134552,"r":[[[2.46172628827796,2.494589064310434]],[[2.4459821888300044,2.5132979251560594]],[[2.4304155436824266,2.5323027632534663]]],"o":[false,false,false]},"d31":{"bf":2.5156485038491216,"ep":0.016311248870384126,"em":0.016637790054739848,"r":[[[2.499010713794382,2.531959752719506]],[[2.483235381582096,2.5506928751647906]],[[2.467646893856856,2.5697105012460892]]],"o":[false,false,false]},"d32":{"bf":2.440962895455949,"ep":0.016324049898799355,"em":0.01661551160440011,"r":[[[2.4243473838515484,2.457286945354748]],[[2.408698096772761,2.4759229633729665]],[[2.3931688904124844,2.4949003148592346]]],"o":[false,false,false]}},"IO":{"dsol":7.457885659996283,"atm":{"bf":-2.507261118341163,"ep":0.018583371061647955,"em":0.016698971552773882,"r":[[[-2.523960089893937,-2.488677747279515]],[[-2.5388881632104687,-2.4707203006973697]],[[-2.552958310779674,-2.452276720360231]]],"o":[false,false,false]},"d31":{"bf":-2.4699653280710785,"ep":0.0184680883460798,"em":0.016727859189091636,"r":[[[-2.48669318726017,-2.4514972397249983]],[[-2.501502387033359,-2.4335220831254127]],[[-2.5155743654186007,-2.4150924152622673]]],"o":[false,false,false]},"d32":{"bf":-2.544545042292067,"ep":0.018686503158420274,"em":0.01678330430549468,"r":[[[-2.561328346597562,-2.5258585391336466]],[[-2.5762819412036593,-2.507890493162352]],[[-2.5903839769512285,-2.489434736875426]]],"o":[false,false,false]}}},"SolRea_JUNO_AC":{"NO":{"dsol":7.4662814435749825,"atm":{"bf":2.477325169399062,"ep":0.015543956699102558,"em":0.014213488929267198,"r":[[[2.463111680469795,2.4928691260981646]],[[2.4492773948429596,2.510790512640455]],[[2.4349789707051506,2.5295456828676888]]],"o":[false,false,false]},"d31":{"bf":2.514652034211952,"ep":0.015608142942149725,"em":0.0142132832140064,"r":[[[2.5004387509979455,2.530260177154102]],[[2.4865669125539713,2.548177655925918]],[[2.4722199446909694,2.566971569906554]]],"o":[false,false,false]},"d32":{"bf":2.4399788442427686,"ep":0.015539692652065656,"em":0.014219729136133626,"r":[[[2.425759115106635,2.4555185368948345]],[[2.4119735523952657,2.473417092113434]],[[2.397700013249875,2.492148164683123]]],"o":[false,false,false]}},"IO":{"dsol":7.452566913326597,"atm":{"bf":-2.5020007871546515,"ep":0.01858736826410674,"em":0.0178778860872586,"r":[[[-2.51987867324191,-2.483413418890545]],[[-2.53540298337154,-2.4660176522482886]],[[-2.549746852093449,-2.4485617635729837]]],"o":[false,false,false]},"d31":{"bf":-2.4647282074387595,"ep":0.018480496718411166,"em":0.017808364625846677,"r":[[[-2.4825365720646064,-2.4462477107203484]],[[-2.4980423401700587,-2.42882363864044]],[[-2.512355304457543,-2.411370886006224]]],"o":[false,false,false]},"d32":{"bf":-2.539251200083073,"ep":0.018589191033473607,"em":0.017918553501009796,"r":[[[-2.5571697535840827,-2.5206620090495995]],[[-2.57281639370258,-2.5031896066303925]],[[-2.587170316843026,-2.4857230843370584]]],"o":[false,false,false]}}},"ALL":{"NO":{"dsol":7.465273416155019,"atm":{"bf":2.4720156525591332,"ep":0.013246764343008768,"em":0.013455209476531498,"r":[[[2.4585604430826016,2.485262416902142]],[[2.445396590732081,2.5006508760499924]],[[2.431728941096937,2.5174112850139876]]],"o":[false,false,false]},"d31":{"bf":2.509353950271789,"ep":0.013262745704225795,"em":0.013535391124272576,"r":[[[2.4958185591475166,2.5226166959760152]],[[2.4826503170652674,2.5380399284433532]],[[2.4689499415938787,2.5548057188471565]]],"o":[false,false,false]},"d32":{"bf":2.4346916509580647,"ep":0.013251972702015002,"em":0.013467480106603858,"r":[[[2.421224170851461,2.44794362366008]],[[2.408098867918749,2.463295988539084]],[[2.3944578196153503,2.4800258586372714]]],"o":[false,false,false]}},"IO":{"dsol":7.438941895287646,"atm":{"bf":-2.481000557962893,"ep":0.016199488121641792,"em":0.015548611185374223,"r":[[[-2.4965491691482673,-2.464801069841251]],[[-2.5133911907520443,-2.448688696271667]],[[-2.52930391703626,-2.429091636075954]]],"o":[false,false,false]},"d31":{"bf":-2.4438117735117144,"ep":0.016167138267385046,"em":0.015498011573287108,"r":[[[-2.4593097850850016,-2.4276446352443295]],[[-2.4760817485102717,-2.4115125626112506]],[[-2.4919591739087408,-2.3918586243784237]]],"o":[false,false,false]},"d32":{"bf":-2.5182007709779812,"ep":0.016220490607337257,"em":0.015578234527094826,"r":[[[-2.533779005505076,-2.5019802803706437]],[[-2.5507205600421514,-2.4858608342482893]],[[-2.5666755344350114,-2.466304237088853]]],"o":[false,false,false]}}}}};
var q=function(i){return document.getElementById(i);};
if(!q('cv-ds'))return;
function m(v,n){return (v<0?'−':'')+Math.abs(v).toFixed(n);}
function ms(v,n){return (v<0?'−':'+')+Math.abs(v).toFixed(n);}
function iv(a){return a.map(function(x){return '['+m(x[0],4)+', '+m(x[1],4)+']';}).join(' ⊕ ');}
D.order.forEach(function(id){var o=document.createElement('option');o.value=id;o.textContent=D.label[id];
  if(id===D.final)o.selected=true;q('cv-ds').appendChild(o);});
function e(){return D.sets[q('cv-ds').value][q('cv-h').value];}
function fill(){var x=e();q('cv-a').value=x.atm.bf.toFixed(5);q('cv-s').value=x.dsol.toFixed(4);run();}
function run(){
  var x=e(),h=q('cv-h').value,A=parseFloat(q('cv-a').value),s=parseFloat(q('cv-s').value),o=[];
  if(!isFinite(A)||!isFinite(s)){q('cv-out').textContent='Enter two numbers.';return;}
  var sg=(A<0?'IO':'NO');
  // somme a precisione piena; dm2/2 a 6 cifre, risultati a 5: cosi' il controllo
  // Dm2_31 - Dm2_32 = dm2 torna anche a vista (con dm2/2 arrotondato a 5 cifre non tornava)
  var half=s/200, a31=A+half, a32=A-half;
  o.push('δm²/2   = '+s.toFixed(4)+'×10⁻⁵ / 2 = '+half.toFixed(6)+'×10⁻³ eV²');
  o.push('Δm²₃₁ = Δm² + δm²/2 = '+m(A,5)+' + '+half.toFixed(6)+' = <b>'+m(a31,5)+'</b>');
  o.push('Δm²₃₂ = Δm² − δm²/2 = '+m(A,5)+' − '+half.toFixed(6)+' = <b>'+m(a32,5)+'</b>');
  o.push('check: Δm²₃₁ − Δm²₃₂ = '+m(a31-a32,6)+' = δm² = '+(s/100).toFixed(6)+'  (×10⁻³ eV²)');
  o.push('magnitudes: |Δm²₃₁| = '+Math.abs(a31).toFixed(5)+',  |Δm²₃₂| = '+Math.abs(a32).toFixed(5)+
         (sg==='IO'?'   (IO: |Δm²₃₂| > |Δm²₃₁|)':'   (NO: |Δm²₃₁| > |Δm²₃₂|)'));
  if(sg!==h)o.push('note: Δm² '+(A<0?'< 0 is inverted':'> 0 is normal')+' ordering, but the ranges below are those of '+h+'.');
  q('cv-out').innerHTML=o.join('\n');
  var L=['1σ','2σ','3σ'],t=[];
  [['d31','Δm²₃₁',+1],['d32','Δm²₃₂',-1]].forEach(function(k){
    var X=x[k[0]];
    t.push('<tr><td>'+k[1]+'</td><td class="num"><b>'+m(X.bf,4)+'</b><sup>+'+X.ep.toFixed(4)+'</sup><sub>−'+X.em.toFixed(4)+'</sub></td>'+
      L.map(function(l,i){
        var ex=X.r[i], sh=x.atm.r[i].map(function(y){return [y[0]+k[2]*x.dsol/200, y[1]+k[2]*x.dsol/200];});
        var d=(ex.length===sh.length)?ex.map(function(y,j){return Math.max(Math.abs(y[0]-sh[j][0]),Math.abs(y[1]-sh[j][1]));}):[NaN];
        var dm=Math.max.apply(null,d);
        // al bordo della scansione la regione e' aperta: niente confronto, lo si dice
        if(X.o[i]||x.atm.o[i])return '<td class="num">'+iv(ex)+'<br><span style="opacity:.65;font-size:.85em">open: reaches the edge of the scanned range</span></td>';
        return '<td class="num">'+iv(ex)+'<br><span style="opacity:.65;font-size:.85em">shifted '+iv(sh)+
               ' &middot; differ by '+(isFinite(dm)?dm.toFixed(4):'n/a')+'</span></td>';}).join('')+'</tr>');});
  q('cv-tab').innerHTML=t.join('');
}
q('cv-ds').addEventListener('change',fill);q('cv-h').addEventListener('change',fill);
q('cv-a').addEventListener('input',run);q('cv-s').addEventListener('input',run);
q('cv-reset').addEventListener('click',fill);
fill();
})();


(function(){
  var boxes = document.querySelectorAll(".relpage .tw, .relpage .table-scroll, .relpage .c6-scorre");
  function edge(b){ b.classList.toggle("at-end", b.scrollLeft + b.clientWidth >= b.scrollWidth - 4); }
  function check(){
    boxes.forEach(function(b){
      var over = b.scrollWidth > b.clientWidth + 4;
      b.classList.toggle("is-scrollable", over);
      var h = b.previousElementSibling;
      var has = h && h.classList.contains("swipe-hint");
      if (over && !has) {
        h = document.createElement("p");
        h.className = "swipe-hint";
        h.textContent = "Swipe to see all columns \u2192";
        b.parentNode.insertBefore(h, b);
      } else if (!over && has) {
        h.remove();
      }
      edge(b);
    });
  }
  boxes.forEach(function(b){ b.addEventListener("scroll", function(){ edge(b); }, {passive:true}); });
  check();
  addEventListener("load", check);
  addEventListener("resize", check);
})();

(function(){
  /* A link to a section (results.html#chi2-6d-sezione) must land on it even
     though the page above keeps growing after the jump: figures, the tables'
     scripts and the fonts add some 2000 px. Keep the target in place on every
     resize until the page is settled -- loaded, fonts ready, every image above
     the target decoded, and one second without a resize -- or until the reader
     scrolls; at most 15 s. Again on hashchange and on pageshow (back/forward). */
  var timer = null, ro = null, moved = false, t0 = 0;
  function stop(){ moved = true; }
  ["wheel","touchstart","keydown","mousedown"].forEach(function(e){
    addEventListener(e, stop, {passive:true});
  });
  function target(){
    var id = decodeURIComponent(location.hash.slice(1));
    return id ? document.getElementById(id) : null;
  }
  function settled(t){
    if (document.readyState !== "complete") return false;
    if (document.fonts && document.fonts.status !== "loaded") return false;
    var y = t.getBoundingClientRect().top;
    return [].every.call(document.images, function(im){
      return im.complete || im.getBoundingClientRect().top > y;
    });
  }
  function finish(){
    if (ro) ro.disconnect(); ro = null; clearTimeout(timer);
    dispatchEvent(new Event("scroll"));
  }
  function go(){
    var t = target();
    if (!t || moved) return finish();
    t.scrollIntoView({block:"start"});
    clearTimeout(timer);
    timer = setTimeout(function(){
      if (settled(t) || Date.now() - t0 > 15000) { t.scrollIntoView({block:"start"}); finish(); }
      else go();
    }, 1000);
  }
  function start(){
    if (!target() || !window.ResizeObserver) return;
    moved = false; t0 = Date.now();
    /* images above the target: load them now, so they take their height
       before the reader arrives, not while reading */
    var y = target().getBoundingClientRect().top;
    [].forEach.call(document.images, function(im){
      if (im.getBoundingClientRect().top < y) im.loading = "eager";
    });
    if (ro) ro.disconnect();
    ro = new ResizeObserver(go); ro.observe(document.body);
    go();
  }
  start();
  addEventListener("hashchange", start);
  addEventListener("pageshow", function(e){ if (e.persisted) start(); });
})();
