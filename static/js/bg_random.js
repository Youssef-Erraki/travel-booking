/* Travel Booking : photo de fond aleatoire a chaque chargement de page.
   Photos libres de droits (licence Unsplash), chargees depuis images.unsplash.com.
   - La photo de la PROCHAINE visite est choisie et prechargee a l'avance (cache du navigateur),
     donc au rafraichissement elle apparait presque tout de suite.
   - Pendant le chargement on affiche un simple degrade de ciel (aucune image fixe).
   - Les 8 dernieres photos vues ne reviennent pas tout de suite.
   - Sans internet : le fond dessine bg_summer.svg s'affiche. */
(function () {
  var PHOTOS = [
    { id: "1507525428034-b723cf961d3e", moment: "Lever du soleil" },
    { id: "1471922694854-ff1b63b20054", moment: "Matin" },
    { id: "1503803548695-c2a7b4a5b875", moment: "Coucher du soleil" },
    { id: "1475924156734-496f6cac6ec1", moment: "Fin d'après-midi" },
    { id: "1758747878870-6f2626c93a10", moment: "Coucher du soleil" },
    { id: "1533371452382-d45a9da51ad9", dark: true, moment: "Crépuscule" },
    { id: "1501619951397-5ba40d0f75da", dark: true, moment: "Crépuscule" },
    { id: "1603477849227-705c424d1d80", moment: "Journée" },
    { id: "1535262412227-85541e910204", moment: "Journée" },
    { id: "1541417904950-b855846fe074", moment: "Journée" },
    { id: "1468413253725-0d5181091126", moment: "Journée" },
    { id: "1439130490301-25e322d88054", moment: "Hôtel en bord de mer" },
    { id: "1515404929826-76fff9fef6fe", moment: "Hôtel au coucher du soleil" },
    { id: "1729615220879-5391fcfae406", moment: "Resort en bord de mer" },
    { id: "1637576308588-6647bf80944d", moment: "Bungalows sur l'eau" },
    { id: "1774859524660-d26a3742d04b", moment: "Bungalow sur l'eau" },
    { id: "1566342088293-38debd381c63", dark: true, moment: "Nuit" },
    { id: "1571043281665-9debfed10719", moment: "Coucher du soleil" },
    { id: "1417052800325-788e0eaf22c6", moment: "Aube" },
    { id: "1573843981267-be1999ff37cd", moment: "Resort aux Maldives" },
    { id: "1590523277543-a94d2e4eb00b", moment: "Bungalow sur l'eau" },
    { id: "1620065487644-1080510335f5", moment: "Ponton vers l'hôtel" },
    { id: "1540541338287-41700207dee6", moment: "Piscine face à la mer" },
    { id: "1602002418816-5c0aeef426aa", moment: "Après-midi" },
    { id: "1581609836630-9007630f7a7b", dark: true, moment: "Coucher du soleil" },
    { id: "1622587334235-2707306491bc", dark: true, moment: "Coucher du soleil" },
    { id: "1771749372379-bcd819a6c94b", dark: true, moment: "Soirée sur la plage" }
  ];

  /* Thème Nouvel An 2027 : feux d'artifice au-dessus de l'eau ajoutés à la liste (une photo sur deux environ) */
  var NY = document.documentElement.classList.contains("theme-2027");
  var FIREWORKS = [
    { id: "1690763367559-d63c891dc409", dark: true, moment: "Feu d'artifice sur la baie" },
    { id: "1753614982374-07f89c5024a7", dark: true, moment: "Feu d'artifice sur la mer" },
    { id: "1785510379885-eac1583e734e", dark: true, moment: "Feu d'artifice sur la plage" },
    { id: "1757059016731-7197a7b452c0", dark: true, moment: "Feu d'artifice sur le port" },
    { id: "1548386135-b47fa5a79ae6", dark: true, moment: "Feu d'artifice sur l'eau" },
    { id: "1498931299472-f7a63a5a1cfa", dark: true, moment: "Feu d'artifice du Nouvel An" },
    { id: "1532290082932-ad87f0fae36f", dark: true, moment: "Feu d'artifice au bord de l'eau" }
  ];
  var NB_FW = NY ? FIREWORKS.length : 0;
  if (NY) PHOTOS = FIREWORKS.concat(PHOTOS);
  var SUFFIX = NY ? "_2027" : "";

  function store(k, v) { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch (e) { return null; } }
  function urlOf(p) {
    var w = Math.min(1920, Math.round(Math.max(window.innerWidth, 1024) * Math.min(window.devicePixelRatio || 1, 1.5)));   /* le fond est flouté : inutile d'aller au-delà */
    w = Math.ceil(w / 400) * 400;                 /* largeur arrondie : meme URL d'une visite a l'autre = cache */
    return "https://images.unsplash.com/photo-" + p.id + "?auto=format&fit=crop&w=" + w + "&q=72";
  }
  var recent = []; try { recent = JSON.parse(store("tb_bg_recent" + SUFFIX) || "[]"); } catch (e) {}
  var MEMO = Math.min(8, PHOTOS.length - 2);
  function pick(exclude) {
    var pool = [];
    var fw = NB_FW && Math.random() < 0.5;            /* thème 2027 : une chance sur deux d'avoir un feu d'artifice */
    for (var k = fw ? 0 : 0; k < (fw ? NB_FW : PHOTOS.length); k++) if (exclude.indexOf(k) < 0) pool.push(k);
    if (!pool.length && fw) for (k = 0; k < PHOTOS.length; k++) if (exclude.indexOf(k) < 0) pool.push(k);
    if (!pool.length) pool = PHOTOS.map(function (_, k) { return k; });
    return pool[Math.floor(Math.random() * pool.length)];
  }

  /* 1) photo de cette visite : celle preparee lors de la visite precedente, sinon tirage */
  var i = parseInt(store("tb_bg_next" + SUFFIX), 10);
  if (isNaN(i) || i < 0 || i >= PHOTOS.length || recent.indexOf(i) >= 0) i = pick(recent);
  recent.push(i); while (recent.length > MEMO) recent.shift();
  store("tb_bg_recent" + SUFFIX, JSON.stringify(recent));

  /* 2) photo de la prochaine visite : choisie maintenant, prechargee quand la page est prete */
  var next = pick(recent);
  store("tb_bg_next" + SUFFIX, String(next));

  var p = PHOTOS[i], url = urlOf(p);
  var root = document.documentElement, layer = document.getElementById("tb-bg");
  if (p.dark) root.classList.add("bg-dark");
  root.classList.add("bg-loading");

  var img = new Image();
  img.crossOrigin = "anonymous";
  img.onload = function () {
    try {
      var c = document.createElement("canvas"); c.width = 48; c.height = 27;
      var g = c.getContext("2d"); g.drawImage(img, 0, 0, 48, 27);
      var d = g.getImageData(0, 0, 48, 27).data, s = 0;
      for (var k = 0; k < d.length; k += 4) s += 0.2126 * d[k] + 0.7152 * d[k + 1] + 0.0722 * d[k + 2];
      if (s / (d.length / 4) < 128) root.classList.add("bg-dark");
    } catch (e) {}
    if (layer) { layer.style.backgroundImage = 'url("' + url + '")'; layer.classList.add("on"); }
    root.classList.remove("bg-loading");
    var label = document.getElementById("tb-bg-label");
    if (label) { var T = window.tbT || String; label.textContent = T(p.moment) + " \u00b7 " + T("Photo Unsplash"); }
  };
  img.onerror = function () { root.classList.remove("bg-loading"); root.classList.add("bg-offline"); };
  img.src = url;

  window.addEventListener("load", function () {
    setTimeout(function () { var n = new Image(); n.crossOrigin = "anonymous"; n.src = urlOf(PHOTOS[next]); }, 400);
  });
})();
