import hashlib
import hmac
import os
import uuid
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, session, abort
import json
import re
import time
import data
import i18n
import photos

app = Flask(__name__)
# Clé des sessions et des billets signés : à fixer avec la variable SECRET_KEY, sinon une clé aléatoire à chaque démarrage
app.secret_key = os.environ.get("SECRET_KEY") or os.urandom(32).hex()
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024  # refuse les envois de plus de 8 Mo
UPLOAD_DIR = os.path.join(app.static_folder, "uploads")  # les photos envoyées par l'admin sont rangées ici


def save_image(file, url=""):
    """Enregistre la photo envoyée par l'admin (fichier) ou accepte un lien http(s).
    Renvoie (chemin_ou_lien, erreur). Le type est vérifié sur le CONTENU du fichier (pas sur son nom)
    et le fichier reçoit un nom aléatoire : impossible d'envoyer un script déguisé en image."""
    if file and file.filename:
        head = file.stream.read(12)
        file.stream.seek(0)
        if head[:3] == b"\xff\xd8\xff":
            ext = "jpg"
        elif head[:4] == b"\x89PNG":
            ext = "png"
        elif head[:4] == b"GIF8":
            ext = "gif"
        elif head[:4] == b"RIFF" and head[8:12] == b"WEBP":
            ext = "webp"
        else:
            return None, "Format non accepté : envoyez une image JPG, PNG, GIF ou WEBP."
        os.makedirs(UPLOAD_DIR, exist_ok=True)
        name = uuid.uuid4().hex + "." + ext
        file.save(os.path.join(UPLOAD_DIR, name))
        return "/static/uploads/" + name, None
    url = (url or "").strip()
    if url:
        if not url.lower().startswith(("http://", "https://")):
            return None, "Le lien doit commencer par http:// ou https://"
        return url[:500], None
    return None, None


@app.template_global()
def photo_default(item, kind):
    """Illustration de secours (fichier local) : ville de l'hôtel, ou ville d'arrivée du vol."""
    city = (item.get("city") if kind == "hotel" else item.get("to")) or ""
    slug = "".join(ch for ch in city.lower() if ch.isalpha())
    name = f"{kind}_{slug}.svg"
    if not os.path.exists(os.path.join(app.static_folder, "img", name)):
        name = f"{kind}_{kind}.svg"
    return url_for("static", filename="img/" + name)


def resize_url(url, w):
    """Demande au serveur d'images une version à la bonne largeur (Unsplash : w= ; Wikimedia : /NNNpx-)."""
    if not url or not w:
        return url
    if "images.unsplash.com" in url:
        url = re.sub(r"([?&])w=\d+", r"\g<1>w=" + str(w), url) if re.search(r"[?&]w=\d+", url) else url + ("&" if "?" in url else "?") + f"w={w}"
        return url if "auto=format" in url else url + "&auto=format"
    if "wikimedia.org/wikipedia/commons/" in url:
        std = next((s for s in (120, 250, 330, 500, 960, 1280) if s >= w), 1280)   # largeurs standard de Wikimedia
        if "/thumb/" in url:
            return re.sub(r"/(\d+)px-", f"/{std}px-", url)
        m = re.match(r"(https://[^/]+/wikipedia/commons/)([0-9a-f]/[0-9a-f]{2}/)([^/?]+)$", url)
        if m and not m.group(3).lower().endswith((".svg", ".tif", ".tiff")):   # photo originale (souvent plusieurs Mo) -> miniature
            return f"{m.group(1)}thumb/{m.group(2)}{m.group(3)}/{std}px-{m.group(3)}"
    return url


@app.template_global()
def photo(item, kind, w=None):
    return resize_url(_photo(item, kind), w)


def _photo(item, kind):
    """Photo à afficher : celle enregistrée dans la base (champ img : envoyée par l'admin ou photo par défaut
    générée à l'import) ; à défaut, la photo calculée par photos.py ; en dernier recours, l'illustration locale."""
    if item.get("img"):
        return item["img"]
    if kind == "hotel":
        if "stars" in item:
            return photos.hotel_photo(item.get("name", ""), item["stars"])
        return photos.destination_photo(item.get("city", "")) or photo_default(item, kind)
    return photos.flight_photo(item)


def remove_upload(path):
    """Supprime l'ancien fichier uniquement s'il a été envoyé par l'admin (jamais un lien externe)."""
    if path and path.startswith("/static/uploads/"):
        try:
            os.remove(os.path.join(UPLOAD_DIR, os.path.basename(path)))
        except OSError:
            pass


# ----------------------------- Outils / sécurité -----------------------------

try:
    data.ensure_indexes()   # index uniques : une seule note par utilisateur (hôtel et vol)
except Exception as e:
    print("Index non créés (MongoDB indisponible ?) :", e)


@app.context_processor
def inject_user():
    u = session.get("user")
    unread = 0
    if u:
        try:
            unread = data.count_unread(u["email"])
        except Exception:
            unread = 0
    rates = _rates()
    code = session.get("currency", "MAD")
    cur = rates.get(code) or rates.get("MAD") or {"_id": "MAD", "symbol": "MAD", "mad_per_unit": 1.0}
    return {"current_user": u, "unread_notifications": unread, "rates": rates, "currency": cur,
            "theme_2027": theme_2027_active(), "lang": current_lang(), "langs": i18n.LANGS,
            "ads": [] if request.path.startswith(("/admin", "/invoice", "/billet", "/payment")) else _ads(),
            "lang_info": i18n.LANGS[current_lang()], "js_i18n": json.dumps(i18n.js_dict(current_lang()), ensure_ascii=False)}


_CACHE = {}


def cached(key, fn, ttl=60):
    """Petit cache mémoire : évite de relancer les mêmes agrégations MongoDB à chaque page."""
    hit = _CACHE.get(key)
    if hit and time.time() - hit[0] < ttl:
        return hit[1]
    val = fn()
    _CACHE[key] = (time.time(), val)
    return val


def _ads():
    """Sponsors affichés dans l'annonce animée (une requête par page, ignorée si MongoDB ne répond pas)."""
    try:
        return cached("sponsors", data.get_sponsors)
    except Exception:
        return []


def current_lang():
    return i18n.get_lang(session.get("lang", i18n.DEFAULT))


# fichiers statiques : gardés en cache par le navigateur (1 an) ; ?v=<date de modification> change dès qu'on modifie le fichier
app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 31536000


@app.url_defaults
def static_version(endpoint, values):
    if endpoint == "static" and "filename" in values and "v" not in values:
        path = os.path.join(app.static_folder, values["filename"])
        try:
            values["v"] = int(os.path.getmtime(path))
        except OSError:
            pass


@app.route("/langue/<code>")
def set_lang(code):
    session["lang"] = i18n.get_lang(code)
    nxt = request.referrer or url_for("index")
    return redirect(nxt if nxt.startswith(request.host_url) else url_for("index"))


@app.after_request
def translate_page(resp):
    """Traduit la page HTML avant l'envoi si le visiteur a choisi une autre langue que le français."""
    lang = current_lang()
    if lang != i18n.DEFAULT and resp.mimetype == "text/html" and not resp.direct_passthrough and resp.status_code < 300:
        resp.set_data(i18n.translate_html(resp.get_data(as_text=True), lang))
    return resp


def theme_2027_active():
    """Thème Nouvel An : automatique du 15 décembre 2026 au 15 janvier 2027 ; le visiteur peut le couper ou le forcer."""
    from datetime import date as _d
    choix = session.get("theme")
    if choix in ("on", "off"):
        return choix == "on"
    return _d(2026, 12, 15) <= _d.today() <= _d(2027, 1, 15)


@app.route("/theme/<mode>")
def set_theme(mode):
    if mode in ("on", "off", "auto"):
        if mode == "auto":
            session.pop("theme", None)
        else:
            session["theme"] = mode
    nxt = request.referrer or url_for("index")
    return redirect(nxt if nxt.startswith(request.host_url) or nxt.startswith("/") else url_for("index"))


# ----------------------------- Devises -----------------------------------------

def _rates():
    from flask import g
    if "rates" not in g:
        try:
            g.rates = data.get_rates()
        except Exception:
            g.rates = {}
    return g.rates


def format_money(amount_mad, code=None):
    """Montant stocké en MAD -> texte dans la devise choisie (« 327 MAD », « 30,00 € », « 33,03 $ »)."""
    rates = _rates()
    code = code or session.get("currency", "MAD")
    r = rates.get(code)
    try:
        amount_mad = float(amount_mad or 0)
    except (TypeError, ValueError):
        return str(amount_mad)
    if not r or code == "MAD":
        return f"{amount_mad:,.0f}".replace(",", "\u202f") + " MAD"
    v = amount_mad / r["mad_per_unit"]
    return f"{v:,.2f}".replace(",", "\u202f").replace(".", ",") + " " + r["symbol"]


app.jinja_env.filters["money"] = format_money


@app.route("/devise/<code>")
def set_currency(code):
    if code in _rates():
        session["currency"] = code
    nxt = request.referrer or url_for("index")
    return redirect(nxt if nxt.startswith(request.host_url) or nxt.startswith("/") else url_for("index"))


def login_required(f):
    @wraps(f)
    def wrapper(*a, **kw):
        if not session.get("user"):
            flash("Veuillez vous connecter.", "warning")
            return redirect(url_for("login", next=request.path))
        return f(*a, **kw)
    return wrapper


def admin_required(f):
    """Accès selon le rôle (exigence non fonctionnelle du cahier)."""
    @wraps(f)
    def wrapper(*a, **kw):
        u = session.get("user")
        if not u:
            return redirect(url_for("login", next=request.path))
        if u["role"] != "admin":
            abort(403)
        return f(*a, **kw)
    return wrapper


@app.errorhandler(403)
def forbidden(e):
    return render_template("error.html", code=403, msg="Accès réservé aux gestionnaires."), 403


@app.errorhandler(413)
def too_big(e):
    return render_template("error.html", code=413, msg="Fichier trop lourd (8 Mo maximum)."), 413


@app.errorhandler(404)
def not_found(e):
    return render_template("error.html", code=404, msg="Page introuvable."), 404


# ----------------------------- Espace client ---------------------------------

@app.route("/")
def index():
    hotels, _ = data.get_hotels(sort="stars", per_page=3)
    return render_template("index.html", destinations=data.get_destinations(), hotels=hotels, trending=cached("trending", data.get_trending),
                           sponsor_slots=data.SPONSOR_SLOTS, offres=data.SPONSOR_OFFRES, sponsors=cached("sponsors", data.get_sponsors))


@app.route("/hotels")
def hotels():
    page = max(request.args.get("page", 1, type=int), 1)
    f = {"city": request.args.get("city", "").strip(), "max_price": request.args.get("max_price", type=int),
         "min_stars": request.args.get("min_stars", type=int), "available_only": request.args.get("available") == "on",
         "sort": request.args.get("sort", "")}
    per_page = 6
    near = None
    lat, lng = request.args.get("lat", type=float), request.args.get("lng", type=float)
    if lat is not None and lng is not None and -90 <= lat <= 90 and -180 <= lng <= 180:
        near = (lat, lng)   # « Près de moi » : tri par distance ($geoNear)
        g = {k: v for k, v in f.items() if k != "sort"}
        items, total = data.get_hotels_near(lat, lng, page=page, per_page=per_page, **g)
    else:
        items, total = data.get_hotels(page=page, per_page=per_page, **f)
    pages = max((total + per_page - 1) // per_page, 1)
    args = {k: v for k, v in request.args.items() if k != "page"}
    return render_template("hotels.html", hotels=items, total=total, page=page, pages=pages, f=f, args=args, near=near)


@app.route("/hotels/carte")
def hotels_map():
    city = request.args.get("city", "").strip()
    return render_template("hotels_map.html", points=data.get_map_points(city), city=city)


@app.route("/flights")
def flights():
    f = {"origin": request.args.get("origin", "").strip(), "destination": request.args.get("destination", "").strip(),
         "max_price": request.args.get("max_price", type=int), "available_only": request.args.get("available") == "on"}
    return render_template("flights.html", flights=data.get_flights(**f), total=data.count_flights(**f), f=f)


@app.route("/hotel/<hotel_id>")
def hotel_detail(hotel_id):
    h = data.get_hotel(hotel_id)
    if not h or not h["active"]:
        abort(404)
    u = session.get("user")
    my_review = data.get_user_review(hotel_id, u["email"]) if u else None
    return render_template("hotel_detail.html", hotel=h, reviews=data.get_reviews(hotel_id), my_review=my_review,
                           comments=data.get_comments("hotel", hotel_id), nearby=data.get_nearby_hotels(h))


@app.route("/hotel/<hotel_id>/review", methods=["POST"])
@login_required
def add_review(hotel_id):
    f = request.form
    ok, msg = data.add_review(session["user"], hotel_id, f.get("stars"), f.get("positive"), f.get("negative"))
    flash(msg, "success" if ok else "danger")
    return redirect(url_for("hotel_detail", hotel_id=hotel_id) + "#avis")


@app.route("/review/<review_id>/edit", methods=["POST"])
@login_required
def edit_review(review_id):
    f = request.form
    ok, msg = data.edit_review(session["user"], review_id, f.get("stars"), f.get("positive"), f.get("negative"))
    flash(msg, "success" if ok else "danger")
    return redirect((request.referrer or url_for("index")).split("#")[0] + "#avis")


@app.route("/review/<review_id>/delete", methods=["POST"])
@login_required
def delete_review(review_id):
    ok, msg = data.delete_review(session["user"], review_id)
    flash(msg, "info" if ok else "danger")
    return redirect((request.referrer or url_for("index")).split("#")[0] + "#avis")


@app.route("/flight/<flight_id>")
def flight_detail(flight_id):
    fl = data.get_flight(flight_id)
    if not fl or not fl["active"]:
        abort(404)
    u = session.get("user")
    my_rating = data.get_user_flight_rating(flight_id, u["email"]) if u else None
    return render_template("flight_detail.html", flight=fl, my_rating=my_rating,
                           comments=data.get_comments("flight", flight_id))


@app.route("/flight/<flight_id>/rating", methods=["POST"])
@login_required
def rate_flight(flight_id):
    ok, msg = data.set_flight_rating(session["user"], flight_id, request.form.get("stars"))
    flash(msg, "success" if ok else "danger")
    return redirect(url_for("flight_detail", flight_id=flight_id) + "#avis")


@app.route("/flight/<flight_id>/rating/delete", methods=["POST"])
@login_required
def delete_flight_rating(flight_id):
    ok, msg = data.delete_flight_rating(session["user"], flight_id)
    flash(msg, "info" if ok else "danger")
    return redirect(url_for("flight_detail", flight_id=flight_id) + "#avis")


@app.route("/comment/<kind>/<target_id>", methods=["POST"])
@login_required
def add_comment(kind, target_id):
    if kind not in ("hotel", "flight"):
        abort(404)
    ok, msg = data.add_comment(session["user"], kind, target_id, request.form.get("text"))
    flash(msg, "success" if ok else "danger")
    page = url_for("hotel_detail", hotel_id=target_id) if kind == "hotel" else url_for("flight_detail", flight_id=target_id)
    return redirect(page + "#commentaires")


@app.route("/comment/<comment_id>/delete", methods=["POST"])
@login_required
def delete_comment(comment_id):
    ok, msg = data.delete_comment(session["user"], comment_id)
    flash(msg, "info" if ok else "danger")
    return redirect((request.referrer or url_for("index")).split("#")[0] + "#commentaires")


# ----------------------------- Notifications ----------------------------------

@app.route("/notifications")
@login_required
def notifications():
    return render_template("notifications.html", notes=data.get_notifications(session["user"]["email"], limit=100))


@app.route("/notifications/data")
@login_required
def notifications_data():
    """Utilisé par la cloche (JavaScript) : nombre de non lues et dernières notifications."""
    email = session["user"]["email"]
    notes = data.get_notifications(email, limit=6)
    return {"unread": data.count_unread(email),
            "items": [{"id": n["id"], "message": i18n.t(n["message"], current_lang()), "when": n["when"], "read": n["read"],
                       "kind": n["kind"]} for n in notes]}


@app.route("/notifications/<notification_id>/open")
@login_required
def notification_open(notification_id):
    link = data.mark_read(session["user"]["email"], notification_id)
    return redirect(link if link.startswith("/") else url_for("notifications"))


@app.route("/notifications/read-all", methods=["POST"])
@login_required
def notifications_read_all():
    data.mark_read(session["user"]["email"])
    return redirect(request.referrer or url_for("notifications"))


# ----------------------------- Facture et billet ---------------------------------

def ticket_signature(booking_id):
    """Signature HMAC du billet : le lien du QR code ne peut pas être deviné pour une autre réservation."""
    return hmac.new(app.secret_key.encode(), str(booking_id).encode(), hashlib.sha256).hexdigest()[:20]


@app.route("/invoice/<booking_id>")
@login_required
def invoice(booking_id):
    b = _own_booking(booking_id)
    if b["status"] == "En attente":
        flash("La facture est disponible après le paiement.", "warning")
        return redirect(url_for("payment", booking_id=booking_id))
    ticket_url = url_for("ticket", booking_id=b["id"], sig=ticket_signature(b["id"]), _external=True)
    nights = None
    if b["kind"] == "hotel" and b.get("date_from") and b.get("date_to"):
        from datetime import date as _d
        nights = (_d.fromisoformat(b["date_to"]) - _d.fromisoformat(b["date_from"])).days
    return render_template("invoice.html", b=b, pay=data.get_payment_for_booking(b["id"]),
                           ticket_url=ticket_url, nights=nights)


@app.route("/billet/<booking_id>/<sig>")
def ticket(booking_id, sig):
    """Page ouverte par le QR code : accessible sans connexion, mais seulement avec la bonne signature."""
    if not hmac.compare_digest(sig, ticket_signature(booking_id)):
        abort(404)
    b = data.get_booking(booking_id)
    if not b:
        abort(404)
    return render_template("ticket.html", b=b)


@app.route("/admin/devises", methods=["GET", "POST"])
@admin_required
def admin_rates():
    if request.method == "POST":
        ok, msg = data.set_rate(request.form.get("code", ""), request.form.get("rate", ""))
        flash(msg, "success" if ok else "danger")
        return redirect(url_for("admin_rates"))
    return render_template("admin/rates.html", rates=data.get_rates())


@app.route("/book/<kind>/<service_id>", methods=["POST"])
@login_required
def book(kind, service_id):
    if kind not in ("hotel", "flight"):
        abort(404)
    b, err = data.create_booking(session["user"], kind, service_id, request.form.get("qty", 1, type=int),
                                 request.form.get("room_type"), request.form.get("date_from"), request.form.get("date_to"))
    if err:
        flash(err, "danger")
        return redirect(request.referrer or url_for("index"))
    return redirect(url_for("payment", booking_id=b["id"]))


def _own_booking(booking_id):
    b = data.get_booking(booking_id)
    u = session["user"]
    if not b or (b["user_email"] != u["email"] and u["role"] != "admin"):
        abort(404)
    return b


@app.route("/payment/<booking_id>", methods=["GET", "POST"])
@login_required
def payment(booking_id):
    b = _own_booking(booking_id)
    u = session["user"]
    values = {"holder": u["name"], "email": u["email"], "country": "Maroc"}
    errors = {}
    if request.method == "POST":
        errors, info = data.check_payment_form(request.form)
        if not errors:
            ok, msg = data.pay_booking(booking_id, request.form.get("card", ""), info)
            flash(msg, "success" if ok else "danger")
            return redirect(url_for("confirmation", booking_id=booking_id) if ok else url_for("payment", booking_id=booking_id))
        flash("Vérifiez les champs signalés en rouge : aucun paiement n'a été tenté.", "warning")
        # on réaffiche le formulaire SANS le numéro de carte ni le CVV
        values = {k: v for k, v in request.form.items() if k not in ("card", "cvv")}
    return render_template("payment.html", b=b, values=values, errors=errors, pays=data.PAYS)


@app.route("/confirmation/<booking_id>")
@login_required
def confirmation(booking_id):
    return render_template("confirmation.html", b=_own_booking(booking_id))


@app.route("/history")
@login_required
def history():
    return render_template("history.html", bookings=data.get_bookings(session["user"]["email"]))


@app.route("/cancel/<booking_id>", methods=["POST"])
@login_required
def cancel(booking_id):
    _own_booking(booking_id)
    flash("Réservation annulée." if data.cancel_booking(booking_id) else "Annulation impossible.", "info")
    return redirect(url_for("history"))


@app.route("/profile")
@login_required
def profile():
    return render_template("profile.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        # Mot de passe vérifié sur le hash stocké dans MongoDB (werkzeug.security)
        u = data.authenticate(request.form.get("email", ""), request.form.get("password", ""))
        if not u:
            flash("Email ou mot de passe incorrect, ou compte désactivé.", "danger")
            return render_template("login.html")
        session["user"] = {"id": u["id"], "name": u["name"], "email": u["email"], "role": u["role"]}
        flash(f"Bienvenue {u['name']} !", "success")
        nxt = request.args.get("next")
        if nxt and nxt.startswith("/"):
            return redirect(nxt)
        return redirect(url_for("admin_dashboard") if u["role"] == "admin" else url_for("index"))
    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name, email = request.form.get("name", "").strip(), request.form.get("email", "").strip()
        if len(name) < 2 or "@" not in email or len(request.form.get("password", "")) < 6:
            flash("Vérifiez les champs (mot de passe : 6 caractères minimum).", "danger")
        elif not data.create_user(name, email, request.form.get("password", "")):
            flash("Cet email est déjà utilisé.", "danger")
        else:
            flash("Compte créé, connectez-vous.", "success")
            return redirect(url_for("login"))
    return render_template("register.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


# ----------------------------- Administration --------------------------------

@app.route("/admin")
@admin_required
def admin_dashboard():
    return render_template("admin/dashboard.html", s=data.get_stats(), recent=data.get_bookings()[:5])


@app.route("/admin/hotels", methods=["GET", "POST"])
@admin_required
def admin_hotels():
    if request.method == "POST":
        fm = request.form
        img, err = save_image(request.files.get("photo"), fm.get("photo_url"))
        if err:
            flash(err, "danger")
            return redirect(url_for("admin_hotels"))
        data.add_hotel(fm["name"], fm["city"], fm.get("stars", 3, type=int), fm.get("price", 0, type=int),
                       fm.get("stock", 0, type=int), fm.get("description", ""), img or "",
                       lat=fm.get("lat"), lng=fm.get("lng"))
        flash("Hôtel ajouté.", "success")
        return redirect(url_for("admin_hotels"))
    q, per_page = request.args.get("q", "").strip(), 25
    page = max(request.args.get("page", 1, type=int), 1)
    hotels, total = data.get_hotels(city=q, sort="recent", page=page, per_page=per_page, only_active=False)
    return render_template("admin/hotels.html", hotels=hotels, q=q, page=page, total=total,
                           pages=max((total + per_page - 1) // per_page, 1))


@app.route("/admin/hotels/<item_id>/edit", methods=["POST"])
@admin_required
def admin_edit_hotel(item_id):
    fm = request.form
    ok = data.update_hotel(item_id, fm.get("stars", 0, type=int), fm.get("price", 0, type=int), fm.get("description", ""),
                           lat=fm.get("lat"), lng=fm.get("lng"))
    flash("Hôtel modifié." if ok else "Modification impossible (étoiles de 1 à 5, prix positif).", "success" if ok else "danger")
    return redirect(url_for("admin_hotels"))


@app.route("/admin/<kind>/<item_id>/photo", methods=["POST"])
@admin_required
def admin_photo(kind, item_id):
    """Ajouter, remplacer ou supprimer la photo d'un hôtel, d'un vol ou d'une destination."""
    if kind not in ("hotels", "flights", "destinations"):
        abort(404)
    if request.form.get("remove"):
        img, err = "", None
    else:
        img, err = save_image(request.files.get("photo"), request.form.get("photo_url"))
        if not img and not err:
            err = "Choisissez une image sur votre ordinateur ou collez un lien."
    if err:
        flash(err, "danger")
        return redirect(url_for("admin_" + kind))
    old = data.set_image(kind, item_id, img)
    if old is None:
        remove_upload(img)  # élément introuvable : on ne garde pas le fichier
        abort(404)
    if old != img:
        remove_upload(old)
    if kind == "destinations":
        _CACHE.pop("trending", None)
    flash("Photo enregistrée." if img else "Photo supprimée.", "success")
    return redirect(url_for("admin_" + kind))


@app.route("/admin/hotels/<item_id>/toggle", methods=["POST"])
@admin_required
def admin_toggle_hotel(item_id):
    data.toggle_active("hotels", item_id)
    return redirect(url_for("admin_hotels"))


@app.route("/admin/flights", methods=["GET", "POST"])
@admin_required
def admin_flights():
    if request.method == "POST":
        fm = request.form
        img, err = save_image(request.files.get("photo"), fm.get("photo_url"))
        if err:
            flash(err, "danger")
            return redirect(url_for("admin_flights"))
        data.add_flight(fm["origin"], fm["dest"], fm["date"], fm["departure"], fm["arrival"],
                        fm.get("price", 0, type=int), fm.get("seats", 0, type=int), img or "")
        flash("Vol ajouté.", "success")
        return redirect(url_for("admin_flights"))
    return render_template("admin/flights.html", flights=data.get_flights(only_active=False, limit=100))


@app.route("/admin/flights/<item_id>/toggle", methods=["POST"])
@admin_required
def admin_toggle_flight(item_id):
    data.toggle_active("flights", item_id)
    return redirect(url_for("admin_flights"))


@app.route("/admin/destinations", methods=["GET", "POST"])
@admin_required
def admin_destinations():
    if request.method == "POST":
        fm = request.form
        img, err = save_image(request.files.get("photo"), fm.get("photo_url"))
        if err:
            flash(err, "danger")
            return redirect(url_for("admin_destinations"))
        data.add_destination(fm["city"], fm["country"], fm.get("description", ""), img or "")
        _CACHE.pop("trending", None)                 # l'accueil affiche tout de suite la nouvelle photo
        flash("Destination ajoutée.", "success")
        return redirect(url_for("admin_destinations"))
    return render_template("admin/destinations.html", destinations=data.get_destinations(only_active=False))


@app.route("/admin/destinations/<item_id>/toggle", methods=["POST"])
@admin_required
def admin_toggle_destination(item_id):
    data.toggle_active("destinations", item_id)
    return redirect(url_for("admin_destinations"))


@app.route("/admin/bookings")
@admin_required
def admin_bookings():
    return render_template("admin/bookings.html", bookings=data.get_bookings())


@app.route("/admin/bookings/<booking_id>/cancel", methods=["POST"])
@admin_required
def admin_cancel_booking(booking_id):
    flash("Réservation annulée (stock restitué une seule fois)." if data.cancel_booking(booking_id, by_admin=True) else "Statut non modifiable.", "info")
    return redirect(url_for("admin_bookings"))


@app.route("/contact-dev", methods=["GET", "POST"])
def contact_dev():
    """Devenir sponsor ou demander un site comme celui-ci : réservé aux utilisateurs connectés
    (on sait ainsi qui a envoyé chaque demande ; l'email du compte est imposé)."""
    u = session.get("user")
    if not u:
        flash("Connectez-vous pour envoyer une demande aux développeurs.", "warning")
        return redirect(url_for("login", next=request.full_path.rstrip("?")))
    errors, values = {}, {"type": request.args.get("type", "site"), "offre": request.args.get("offre", ""),
                          "name": u.get("name", ""), "email": u.get("email", "")}
    if request.method == "POST":
        form = request.form.to_dict()
        form["email"] = u["email"]                       # l'email est celui du compte connecté
        errors, values = data.add_demande(form, user_email=u["email"])
        if not errors:
            flash("Merci ! Votre demande a été envoyée à Youssef Erraki & Abderhman Frikicha, nous vous répondrons rapidement.", "success")
            return redirect(url_for("index") + "#sponsors")
        flash("Vérifiez les champs signalés en rouge.", "danger")
    return render_template("contact_dev.html", errors=errors, values=values, types=data.DEMANDE_TYPES, offres=data.SPONSOR_OFFRES)


@app.route("/admin/demandes", methods=["GET", "POST"])
@admin_required
def admin_demandes():
    if request.method == "POST":
        if data.set_demande_status(request.form.get("id", ""), request.form.get("status", "")):
            flash("Statut de la demande mis à jour.", "success")
        return redirect(url_for("admin_demandes"))
    return render_template("admin/demandes.html", demandes=data.get_demandes(), statuts=data.DEMANDE_STATUTS)


@app.route("/admin/users")
@admin_required
def admin_users():
    return render_template("admin/users.html", users=data.get_users(), counts=data.booking_counts())


@app.route("/admin/payments")
@admin_required
def admin_payments():
    return render_template("admin/payments.html", payments=data.get_payments())


if __name__ == "__main__":
    from db import ping
    try:
        ping()
    except Exception as e:
        raise SystemExit(f"MongoDB est injoignable ({e}).\nLancez setup.bat (ou démarrez MongoDB) puis relancez le site.")
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
