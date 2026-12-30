/* Travel Booking : annonce animée des sponsors officiels.
   Apparaît 3 s après l'ouverture de la page, fait défiler les sponsors (retournement 3D toutes les 7 s,
   pause au survol), et se réduit en petite pastille « ✨ Annonce » ; ce choix est gardé pendant la session. */
(function () {
  var ad = document.getElementById("magicAd"), pill = document.getElementById("magicPill");
  if (!ad) return;
  var slides = ad.querySelectorAll(".magic-slide"), dots = ad.querySelectorAll(".magic-dot"), bar = document.getElementById("magicBar");
  var i = 0, DUREE = 7000, t0 = 0, paused = false, elapsed = 0, raf = null;
  function get(k) { try { return sessionStorage.getItem(k); } catch (e) { return null; } }
  function set(k, v) { try { sessionStorage.setItem(k, v); } catch (e) {} }

  function show(n) {
    slides.forEach(function (s, k) { s.classList.toggle("on", k === n); s.setAttribute("tabindex", k === n ? "0" : "-1"); s.setAttribute("aria-hidden", k === n ? "false" : "true"); });
    dots.forEach(function (d, k) { d.classList.toggle("on", k === n); });
    i = n; elapsed = 0; t0 = performance.now();
    ad.classList.remove("burst"); void ad.offsetWidth; ad.classList.add("burst");      /* petite explosion d'étincelles */
  }
  function loop(now) {
    if (!paused) elapsed = now - t0;
    else t0 = now - elapsed;
    if (bar) bar.style.transform = "scaleX(" + Math.min(elapsed / DUREE, 1) + ")";
    if (elapsed >= DUREE && slides.length > 1) show((i + 1) % slides.length);
    raf = requestAnimationFrame(loop);
  }
  function open() {
    ad.hidden = false; pill.hidden = true; set("tb_ad", "open");
    requestAnimationFrame(function () { ad.classList.add("visible"); });
    show(i); if (!raf) raf = requestAnimationFrame(loop);
  }
  function close() {
    ad.classList.remove("visible"); set("tb_ad", "min");
    setTimeout(function () { ad.hidden = true; pill.hidden = false; }, 450);
    cancelAnimationFrame(raf); raf = null;
  }
  ad.addEventListener("mouseenter", function () { paused = true; });
  ad.addEventListener("mouseleave", function () { paused = false; });
  dots.forEach(function (d) { d.addEventListener("click", function () { show(+d.dataset.i); }); });
  document.getElementById("magicClose").addEventListener("click", close);
  pill.addEventListener("click", open);

  /* effet de lumière qui suit la souris sur la carte */
  ad.addEventListener("mousemove", function (e) {
    var r = ad.getBoundingClientRect();
    ad.style.setProperty("--mx", ((e.clientX - r.left) / r.width * 100) + "%");
    ad.style.setProperty("--my", ((e.clientY - r.top) / r.height * 100) + "%");
  });

  if (get("tb_ad") === "min") { pill.hidden = false; }
  else setTimeout(open, 3000);
})();
