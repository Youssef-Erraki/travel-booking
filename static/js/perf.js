/* Travel Booking : fluidité.
   - met en pause les animations des blocs qui ne sont pas à l'écran (bandeau des sponsors, cartes...) ;
   - pendant le défilement, met en pause les petites animations décoratives (logo, annonce) pour garder 60 images/s ;
   - précharge la page visée quand la souris survole un lien interne (la page s'ouvre presque instantanément). */
(function () {
  if ("IntersectionObserver" in window) {
    var io = new IntersectionObserver(function (es) {
      es.forEach(function (e) { e.target.classList.toggle("anim-off", !e.isIntersecting); });
    }, { rootMargin: "120px" });
    document.querySelectorAll(".sponsors, .trending, .sp-marquee, .ny-banner").forEach(function (el) { io.observe(el); });
  }
  var root = document.documentElement, timer = null;
  window.addEventListener("scroll", function () {
    if (!timer) root.classList.add("is-scrolling");
    clearTimeout(timer);
    timer = setTimeout(function () { root.classList.remove("is-scrolling"); timer = null; }, 160);
  }, { passive: true });

  var done = {};
  function prefetch(a) {
    var u = a.href;
    if (!u || done[u] || a.target || a.hasAttribute("download") || u.indexOf(location.origin) !== 0) return;
    var path = u.slice(location.origin.length).split("#")[0];
    /* uniquement des pages de consultation (aucune action déclenchée par un simple GET) */
    if (!/^\/(\?.*)?$|^\/(hotels|flights|hotels\/carte|history|profile|contact-dev|login|register)(\?.*)?$|^\/(hotel|flight)\/[0-9a-f]{24}$/.test(path)) return;
    if (path === location.pathname + location.search) return;
    done[u] = 1;
    var l = document.createElement("link"); l.rel = "prefetch"; l.href = u; document.head.appendChild(l);
  }
  document.addEventListener("mouseover", function (e) { var a = e.target.closest && e.target.closest("a[href]"); if (a) prefetch(a); }, { passive: true });
  document.addEventListener("touchstart", function (e) { var a = e.target.closest && e.target.closest("a[href]"); if (a) prefetch(a); }, { passive: true });
})();
