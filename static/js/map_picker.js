/* Travel Booking (admin) : choisir la position d'un hôtel sur une carte (Leaflet + OpenStreetMap).
   Un clic place le repère, on le glisse pour ajuster ; latitude et longitude se remplissent toutes seules
   (et le repère suit si on les tape à la main). La carte n'est créée qu'à l'ouverture de la fenêtre. */
(function () {
  var CENTRES = { paris: [48.8566, 2.3522], london: [51.5072, -0.1276], barcelona: [41.3874, 2.1686],
                  milan: [45.4642, 9.19], vienna: [48.2082, 16.3738], amsterdam: [52.3676, 4.9041] };
  window.TB_CITY_CENTRES = CENTRES;

  function centreVille(nom) { return CENTRES[(nom || "").trim().toLowerCase()]; }

  function init(box) {
    if (box._map) { box._map.invalidateSize(); return; }
    var form = box.closest("form"), inLat = form.querySelector("[name=lat]"), inLng = form.querySelector("[name=lng]");
    var inCity = form.querySelector("[name=city]");
    var lat = parseFloat(box.dataset.lat), lng = parseFloat(box.dataset.lng), marker = null;
    var c = centreVille(box.dataset.city || (inCity && inCity.value));
    var map = L.map(box, { scrollWheelZoom: true }).setView(!isNaN(lat) ? [lat, lng] : (c || [48.5, 6]), !isNaN(lat) ? 16 : (c ? 12 : 4));
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 19, attribution: "© OpenStreetMap" }).addTo(map);
    box._map = map;

    function ecrire(p) { inLat.value = p.lat.toFixed(6); inLng.value = p.lng.toFixed(6); }
    function placer(p, centrer) {
      if (!marker) {
        marker = L.marker(p, { draggable: true, autoPan: true }).addTo(map);
        marker.on("dragend", function () { ecrire(marker.getLatLng()); });
      } else marker.setLatLng(p);
      ecrire(marker.getLatLng());
      if (centrer) map.setView(p, Math.max(map.getZoom(), 15));
    }
    box._placer = placer;
    if (!isNaN(lat)) placer(L.latLng(lat, lng));
    map.on("click", function (e) { placer(e.latlng); });

    function depuisChamps() {
      var a = parseFloat(inLat.value), b = parseFloat(inLng.value);
      if (!isNaN(a) && !isNaN(b) && a >= -90 && a <= 90 && b >= -180 && b <= 180) placer(L.latLng(a, b), true);
    }
    inLat.addEventListener("change", depuisChamps); inLng.addEventListener("change", depuisChamps);
    if (inCity) inCity.addEventListener("change", function () {        /* nouvelle ville : la carte s'y déplace */
      var cc = centreVille(inCity.value); if (cc && !marker) map.setView(cc, 12);
    });
    var clear = form.querySelector(".map-clear");
    if (clear) clear.addEventListener("click", function () {
      if (marker) { map.removeLayer(marker); marker = null; } inLat.value = ""; inLng.value = "";
    });
    setTimeout(function () { map.invalidateSize(); }, 50);
  }

  /* utilisé par le bouton « Remplir au hasard » */
  window.tbMapPlace = function (form, lat, lng) {
    var box = form.querySelector(".map-pick"); if (!box || !window.L) return;
    init(box); box._placer(L.latLng(lat, lng), true);
  };

  document.addEventListener("shown.bs.modal", function (e) {
    e.target.querySelectorAll(".map-pick").forEach(init);
  });
})();
