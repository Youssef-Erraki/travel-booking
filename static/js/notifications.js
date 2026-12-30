/* Travel Booking : cloche de notifications.
   Interroge /notifications/data toutes les 20 secondes, met à jour le compteur
   et affiche une petite bulle quand une nouvelle notification arrive. */
(function () {
  var badge = document.getElementById("notifBadge");
  var list = document.getElementById("notifList");
  var toasts = document.getElementById("notifToasts");
  var lastSeen = null;
  try { lastSeen = sessionStorage.getItem("tb_notif_last"); } catch (e) {}

  function item(n) {
    var a = document.createElement("a");
    a.className = "dropdown-item notif-item" + (n.read ? "" : " unread");
    a.href = "/notifications/" + n.id + "/open";
    var m = document.createElement("div"); m.className = "notif-msg"; m.textContent = n.message;
    var w = document.createElement("div"); w.className = "notif-when"; w.textContent = n.when;
    a.appendChild(m); a.appendChild(w);
    return a;
  }
  function toast(n) {
    if (!toasts) return;
    var t = document.createElement("a");
    t.className = "notif-toast"; t.href = "/notifications/" + n.id + "/open";
    t.textContent = n.message;
    toasts.appendChild(t);
    setTimeout(function () { t.classList.add("show"); }, 30);
    setTimeout(function () { t.classList.remove("show"); setTimeout(function () { t.remove(); }, 400); }, 6000);
  }
  function refresh(first) {
    fetch("/notifications/data", { headers: { "Accept": "application/json" } })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (d) {
        if (!d) return;
        if (badge) { badge.textContent = d.unread > 99 ? "99+" : d.unread; badge.hidden = d.unread === 0; }
        if (list) {
          list.innerHTML = "";
          if (!d.items.length) {
            var e = document.createElement("div"); e.className = "px-3 py-2 small text-muted";
            e.textContent = (window.tbT || String)("Aucune notification pour l'instant."); list.appendChild(e);
          }
          d.items.forEach(function (n) { list.appendChild(item(n)); });
        }
        var newest = d.items.length ? d.items[0].id : null;
        if (!first && newest && newest !== lastSeen && !d.items[0].read) toast(d.items[0]);
        if (first && newest && lastSeen && newest !== lastSeen && !d.items[0].read) toast(d.items[0]);
        if (newest) { lastSeen = newest; try { sessionStorage.setItem("tb_notif_last", newest); } catch (e) {} }
      })
      .catch(function () {});
  }
  refresh(true);
  setInterval(function () { if (!document.hidden) refresh(false); }, 20000);
})();
