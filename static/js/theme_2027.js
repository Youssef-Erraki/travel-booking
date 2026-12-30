/* Travel Booking : thème Nouvel An 2027.
   - compte à rebours jusqu'au 1er janvier 2027 à 00:00 (heure du visiteur) ;
   - feux d'artifice dessinés sur un <canvas> : une salve à l'ouverture de la page, une fusée de temps en temps,
     un grand spectacle au bouton « Feu d'artifice » et à minuit ;
   - l'animation s'arrête quand il n'y a plus rien à dessiner, en onglet caché, ou si le visiteur
     préfère réduire les animations (prefers-reduced-motion). */
(function () {
  var NEW_YEAR = new Date(2027, 0, 1, 0, 0, 0);
  /* les animations tournent même si Windows a « Effets d'animation » désactivé (prefers-reduced-motion) */
  var reduce = false;

  /* ---------------- compte à rebours ---------------- */
  var $ = function (id) { return document.getElementById(id); };
  var celebrated = false;
  function pad(n) { return String(n).padStart(2, "0"); }
  function tick() {
    var ms = NEW_YEAR - new Date();
    if (ms > 0) {
      var s = Math.floor(ms / 1000);
      $("nyText").innerHTML = tbT("Plus que quelques jours avant <b>2027</b> !");
      $("nyCount").hidden = false;
      $("nyD").textContent = Math.floor(s / 86400);
      $("nyH").textContent = pad(Math.floor(s / 3600) % 24);
      $("nyM").textContent = pad(Math.floor(s / 60) % 60);
      $("nyS").textContent = pad(s % 60);
    } else {
      $("nyCount").hidden = true;
      $("nyText").innerHTML = tbT("🎉 Bonne année <b>2027</b> ! Toute l'équipe Travel Booking vous souhaite de beaux voyages.");
      if (!celebrated && ms > -60000) { celebrated = true; show(14); }   /* minuit pile : grand spectacle */
    }
  }
  if ($("nyText")) { tick(); setInterval(tick, 1000); }

  /* ---------------- feux d'artifice ---------------- */
  var cv = $("ny-fireworks");
  if (!cv || reduce) { if ($("nyFire")) $("nyFire").hidden = reduce; return; }
  var ctx = cv.getContext("2d", { alpha: true, desynchronized: true }), W = 0, H = 0, dpr = 0.5;   /* demi-résolution : 4x moins de pixels, invisible sur des lueurs */
  function resize() { W = window.innerWidth; H = window.innerHeight; cv.width = W * dpr; cv.height = H * dpr; ctx.setTransform(dpr, 0, 0, dpr, 0, 0); }
  resize(); window.addEventListener("resize", resize);

  var COLORS = ["#f6c453", "#ffe9a8", "#ff9a3d", "#ff6b6b", "#5fd3e6", "#ffffff", "#c78bff"];
  var rockets = [], sparks = [], running = false, MAX_SPARKS = 520;

  function launch() {
    var x = W * (0.15 + Math.random() * 0.7);
    rockets.push({ x: x, y: H + 10, vx: (Math.random() - 0.5) * 1.2, vy: -(H * 0.012 + Math.random() * 3.2),
                   target: H * (0.12 + Math.random() * 0.33), color: COLORS[Math.floor(Math.random() * COLORS.length)] });
    start();
  }
  function explode(r) {
    var n = 48 + Math.floor(Math.random() * 30), speed = 2.2 + Math.random() * 2.2;
    var two = Math.random() < 0.35 ? COLORS[Math.floor(Math.random() * COLORS.length)] : null;
    for (var i = 0; i < n && sparks.length < MAX_SPARKS; i++) {
      var a = (Math.PI * 2 * i) / n + Math.random() * 0.08, v = speed * (0.55 + Math.random() * 0.45);
      sparks.push({ x: r.x, y: r.y, vx: Math.cos(a) * v, vy: Math.sin(a) * v, life: 1, decay: 0.010 + Math.random() * 0.012,
                    color: two && i % 2 ? two : r.color, glitter: Math.random() < 0.25 });
    }
  }
  function frame() {
    ctx.globalCompositeOperation = "destination-out";
    ctx.fillStyle = "rgba(0,0,0,0.22)";                  /* efface progressivement : traînées lumineuses */
    ctx.fillRect(0, 0, W, H);
    ctx.globalCompositeOperation = "lighter";
    for (var i = rockets.length - 1; i >= 0; i--) {
      var r = rockets[i];
      r.x += r.vx; r.y += r.vy; r.vy += 0.045;
      ctx.fillStyle = r.color; ctx.fillRect(r.x - 2, r.y - 2, 4, 4);
      if (r.y <= r.target || r.vy >= -0.5) { explode(r); rockets.splice(i, 1); }
    }
    for (var j = sparks.length - 1; j >= 0; j--) {
      var s = sparks[j];
      s.vx *= 0.985; s.vy = s.vy * 0.985 + 0.035; s.x += s.vx; s.y += s.vy; s.life -= s.decay;
      if (s.life <= 0) { sparks.splice(j, 1); continue; }
      if (s.glitter && Math.random() < 0.4) continue;
      ctx.globalAlpha = Math.max(s.life, 0);
      ctx.fillStyle = s.color; ctx.fillRect(s.x - 1.6, s.y - 1.6, 3.2, 3.2);
    }
    ctx.globalAlpha = 1;
    if (rockets.length || sparks.length) requestAnimationFrame(frame);
    else { running = false; ctx.clearRect(0, 0, W, H); }
  }
  function start() { if (!running) { running = true; requestAnimationFrame(frame); } }
  function show(n) { for (var k = 0; k < n; k++) setTimeout(launch, k * 320 + Math.random() * 200); }

  setTimeout(function () { show(4); }, 700);                                  /* petite salve à l'ouverture */
  setInterval(function () { if (!document.hidden && window.scrollY < 400 && Math.random() < 0.5) launch(); }, 12000);   /* seulement en haut de page */   /* une fusée de temps en temps */
  if ($("nyFire")) $("nyFire").addEventListener("click", function () { show(10); });
})();
