/* Travel Booking (admin) : bouton « 🎲 Remplir au hasard (test) » dans les fenêtres d'ajout
   (nouvel hôtel, nouveau vol, nouvelle destination). Données inventées, cohérentes avec la base :
   hôtels dans les villes du jeu de données Kaggle, vols entre villes indiennes. */
(function () {
  var R = function (t) { return t[Math.floor(Math.random() * t.length)]; };
  var N = function (a, b) { return a + Math.floor(Math.random() * (b - a + 1)); };
  var pad = function (n) { return String(n).padStart(2, "0"); };

  var VILLES_HOTEL = ["Paris", "London", "Barcelona", "Milan", "Vienna", "Amsterdam"];
  var DEBUT = ["Hôtel", "Grand Hôtel", "Résidence", "Le Petit", "Boutique Hôtel", "Palais"];
  var FIN = ["des Arts", "Lumière", "du Parc", "Royal", "Riviera", "Bellevue", "Horizon", "Étoile", "des Jardins", "Central"];
  var DESC = ["Hôtel moderne à deux pas du centre, chambres lumineuses et petit-déjeuner inclus.",
              "Adresse calme et élégante, idéale pour un séjour en couple ou entre amis.",
              "Établissement rénové avec terrasse, Wi-Fi gratuit et accueil 24 h/24.",
              "Proche des transports et des monuments, parfait pour visiter la ville à pied."];
  var VILLES_VOL = ["Delhi", "Mumbai", "Bangalore", "Kolkata", "Hyderabad", "Chennai"];
  var DESTS = [["Marrakech", "Maroc"], ["Chefchaouen", "Maroc"], ["Lisbonne", "Portugal"], ["Rome", "Italie"],
               ["Istanbul", "Turquie"], ["Séville", "Espagne"], ["Prague", "Tchéquie"], ["Dubaï", "Émirats arabes unis"]];

  function set(form, name, value) {
    var el = form.querySelector('[name="' + name + '"]');
    if (!el) return;
    el.value = value;
    el.dispatchEvent(new Event("input", { bubbles: true })); el.dispatchEvent(new Event("change", { bubbles: true }));
  }
  function has(form, name) { return !!form.querySelector('[name="' + name + '"]'); }

  function fill(form) {
    if (has(form, "origin")) {                                  /* nouveau vol */
      var o = R(VILLES_VOL), d = R(VILLES_VOL.filter(function (v) { return v !== o; }));
      var j = new Date(); j.setDate(j.getDate() + N(3, 60));
      var h = N(5, 21), m = R([0, 10, 15, 25, 30, 40, 45, 55]), duree = N(75, 190);
      var arr = new Date(2000, 0, 1, h, m + duree);
      set(form, "origin", o); set(form, "dest", d);
      set(form, "date", j.getFullYear() + "-" + pad(j.getMonth() + 1) + "-" + pad(j.getDate()));
      set(form, "departure", pad(h) + ":" + pad(m)); set(form, "arrival", pad(arr.getHours()) + ":" + pad(arr.getMinutes()));
      set(form, "price", N(25, 90) * 10); set(form, "seats", N(20, 180));
    } else if (has(form, "country")) {                          /* nouvelle destination */
      var dc = R(DESTS);
      set(form, "city", dc[0]); set(form, "country", dc[1]);
      set(form, "description", "Découvrez " + dc[0] + " : ses quartiers, sa cuisine et ses meilleurs hôtels.");
    } else if (has(form, "stock")) {                            /* nouvel hôtel */
      var etoiles = R(["3", "4", "5"]);
      set(form, "name", R(DEBUT) + " " + R(FIN)); set(form, "city", R(VILLES_HOTEL)); set(form, "stars", etoiles);
      set(form, "price", ({ "3": N(30, 60), "4": N(55, 110), "5": N(100, 250) })[etoiles] * 10);
      set(form, "stock", N(3, 25)); set(form, "description", R(DESC));
      var cc = (window.TB_CITY_CENTRES || {})[form.querySelector('[name="city"]').value.toLowerCase()];
      if (cc && window.tbMapPlace) window.tbMapPlace(form, cc[0] + (Math.random() - .5) * .04, cc[1] + (Math.random() - .5) * .06);
    }
    form.querySelectorAll(".is-invalid").forEach(function (e) { e.classList.remove("is-invalid"); });
  }

  document.querySelectorAll("#addModal form, form#addModal, #addModal .modal-content").forEach(function (form) {
    if (form.tagName !== "FORM" || form.querySelector(".admin-fill")) return;
    var body = form.querySelector(".modal-body");
    if (!body) return;
    var wrap = document.createElement("div"); wrap.className = "col-12";
    var b = document.createElement("button"); b.type = "button"; b.className = "btn btn-sm btn-tb admin-fill";
    b.textContent = (window.tbT || String)("🎲 Remplir au hasard (test)");
    b.addEventListener("click", function () { fill(form); });
    wrap.appendChild(b); body.insertBefore(wrap, body.firstChild);
  });
})();
