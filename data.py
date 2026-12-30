"""Couche de données MONGODB (PyMongo).

Mêmes fonctions que la version à données fictives : app.py et les templates n'ont pas changé.
Les documents sortent avec  id (str de l'ObjectId)  et, pour réservations/paiements, un  number  lisible (B001, P001).
"""
import re
from datetime import date, datetime, timedelta

from bson import ObjectId
from bson.errors import InvalidId
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError
from werkzeug.security import check_password_hash, generate_password_hash

from db import db


# ------------------------------- Outils --------------------------------------

def _oid(value):
    if isinstance(value, ObjectId):
        return value
    try:
        return ObjectId(str(value))
    except (InvalidId, TypeError):
        return None


def _view(doc):
    """Document MongoDB -> dict pour les templates (ObjectId en texte, jamais de mot de passe)."""
    if doc is None:
        return None
    v = {k: x for k, x in doc.items() if k != "password_hash"}
    v["id"] = str(v.pop("_id"))
    for k, x in list(v.items()):
        if isinstance(x, ObjectId):
            v[k] = str(x)
    return v


def _next(name):
    """Numéro séquentiel lisible (collection counters)."""
    r = db.counters.find_one_and_update({"_id": name}, {"$inc": {"seq": 1}}, upsert=True,
                                        return_document=ReturnDocument.AFTER)
    return r["seq"]


def _hotel_view(doc):
    v = _view(doc)
    if v is not None:
        v["min_price"] = min((r["price"] for r in v["rooms"]), default=0)
        v["total_stock"] = sum(r["stock"] for r in v["rooms"])
    return v


# ------------------------------- Catalogue -----------------------------------

# Destinations tendance : photo de la ville et drapeau du pays
TREND_PHOTOS = {"Paris": "1502602898657-3e91760cbb34", "London": "1486299267070-83823f5448dd",
                "Barcelona": "1583422409516-2895a77efded", "Milan": "1610016302534-6f67f1c968d8",
                "Vienna": "1516550893923-42d28e5677af", "Amsterdam": "1534351590666-13e3e96b5017"}
COUNTRY_FLAGS = {"France": "fr", "Royaume-Uni": "gb", "Espagne": "es", "Italie": "it", "Autriche": "at",
                 "Pays-Bas": "nl", "Maroc": "ma"}


def get_trending(limit=5, days=30):
    """Villes classées par réservations d'hôtel des 30 derniers jours (hors annulées),
    puis par nombre d'avis de leurs hôtels : deux agrégations $group, fusionnées en Python."""
    since = (date.today() - timedelta(days=days)).isoformat()
    recent = {d["_id"]: d["n"] for d in db.bookings.aggregate([
        {"$match": {"kind": "hotel", "status": {"$ne": "Annulée"}, "created": {"$gte": since}}},
        {"$group": {"_id": "$city", "n": {"$sum": 1}}}])}
    stats = list(db.hotels.aggregate([
        {"$group": {"_id": "$city", "hotels": {"$sum": 1}, "reviews": {"$sum": "$review_count"},
                    "score": {"$avg": "$avg_score"}}}]))
    dests = {d["city"]: d for d in db.destinations.find({}, {"city": 1, "country": 1, "img": 1})}
    countries = {c: d.get("country", "") for c, d in dests.items()}
    out = []
    for s in stats:
        city = s["_id"]
        out.append({"city": city, "country": countries.get(city, ""), "flag": COUNTRY_FLAGS.get(countries.get(city, "")),
                    "hotels": s["hotels"], "bookings": recent.get(city, 0), "score": round(s["score"] or 0, 1),
                    "img": (dests.get(city) or {}).get("img") or
                           (f"https://images.unsplash.com/photo-{TREND_PHOTOS[city]}?auto=format&fit=crop&w=900&q=65"
                            if city in TREND_PHOTOS else "")})
    out.sort(key=lambda d: (d["bookings"], s_reviews(stats, d["city"])), reverse=True)
    return out[:limit]


def s_reviews(stats, city):
    return next((s["reviews"] for s in stats if s["_id"] == city), 0)


# ---------- Sponsors et demandes de contact (collection « demandes ») ----------
DEMANDE_TYPES = {"sponsor": "Devenir sponsor", "site": "Un site comme celui-ci", "autre": "Autre demande"}
DEMANDE_STATUTS = ["Nouvelle", "En cours", "Traitée"]
SPONSOR_SLOTS = [("✈️", "Compagnie aérienne"), ("🏨", "Chaîne d'hôtels"), ("🧳", "Agence de voyage"), ("🚗", "Location de voitures"),
                 ("🛡️", "Assurance voyage"), ("📱", "Opérateur mobile"), ("💳", "Banque"), ("🍽️", "Restaurant")]
SPONSOR_OFFRES = [
    {"code": "bronze", "nom": "Bronze", "icone": "🥉", "avantages": ["Logo dans le bandeau des sponsors", "Lien vers votre site"]},
    {"code": "argent", "nom": "Argent", "icone": "🥈", "avantages": ["Logo dans le bandeau des sponsors", "Lien vers votre site",
                                                                  "Offre mise en avant dans les notifications"]},
    {"code": "or", "nom": "Or", "icone": "🥇", "avantages": ["Logo dans le bandeau des sponsors", "Lien vers votre site",
                                                          "Offre mise en avant dans les notifications", "Carte dédiée sur la page d'accueil"]},
]


# sponsors officiels (collection « sponsors », créés au démarrage par upsert)
SPONSORS_INIT = [
    {"_id": "location-erraki", "name": "Location Erraki", "monogram": "LE", "category": "Location", "icon": "🔑",
     "color": "#0b5d8a", "order": 1, "active": True, "link": "", "logo": "img/sponsors/location-erraki.svg",
     "word_top": "LOCATION", "word_main": "ERRAKI",
     "slogan": "Partez l'esprit libre : votre voiture vous attend à l'arrivée.", "cta": "Découvrir l'offre"},
    {"_id": "immobilier-frikicha", "name": "Immobilier Frikicha", "monogram": "IF", "category": "Immobilier", "icon": "🏠",
     "color": "#b5651d", "order": 2, "active": True, "link": "", "logo": "img/sponsors/immobilier-frikicha.svg",
     "word_top": "IMMOBILIER", "word_main": "FRIKICHA",
     "slogan": "Achetez ou louez le bien qui vous ressemble, en toute confiance.", "cta": "Découvrir l'offre"},
]


def get_sponsors():
    return list(db.sponsors.find({"active": True}).sort("order", 1))


def add_demande(form, user_email=None):
    """Valide et enregistre une demande (sponsor, site ou autre). Renvoie (erreurs, valeurs)."""
    v = {k: (form.get(k) or "").strip() for k in ("name", "email", "company", "phone", "type", "offre", "message")}
    err = {}
    if not 2 <= len(v["name"]) <= 60:
        err["name"] = "Indiquez votre nom (2 à 60 caractères)."
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[A-Za-z]{2,}", v["email"]):
        err["email"] = "Adresse email invalide."
    if v["phone"] and not re.fullmatch(r"\+?[\d ]{8,18}", v["phone"]):
        err["phone"] = "Téléphone invalide (8 à 15 chiffres)."
    if len(v["company"]) > 80:
        err["company"] = "Nom d'entreprise trop long."
    if v["type"] not in DEMANDE_TYPES:
        err["type"] = "Choisissez le type de demande."
    if v["type"] == "sponsor" and v["offre"] not in [o["code"] for o in SPONSOR_OFFRES]:
        err["offre"] = "Choisissez une formule de sponsoring."
    if not 10 <= len(v["message"]) <= 1500:
        err["message"] = "Le message doit contenir 10 à 1500 caractères."
    if form.get("website"):                       # champ caché : rempli seulement par les robots
        err["message"] = "Demande refusée."
    if err:
        return err, v
    doc = {"name": v["name"], "email": v["email"].lower(), "company": v["company"], "phone": v["phone"],
           "type": v["type"], "offre": v["offre"] if v["type"] == "sponsor" else "", "message": v["message"],
           "status": "Nouvelle", "created": datetime.now(), "user_email": user_email}
    db.demandes.insert_one(doc)
    quoi = DEMANDE_TYPES[v["type"]] + (f" ({v['offre']})" if doc["offre"] else "")
    notify_admins("admin", f"Nouvelle demande « {quoi} » de {v['name']}" + (f" ({v['company']})" if v["company"] else "") + ".",
                  "/admin/demandes")
    return {}, v


def get_demandes():
    out = []
    for d in db.demandes.find().sort("created", -1):
        d = _view(d)
        d["when"] = d["created"].strftime("%d/%m/%Y %H:%M") if isinstance(d.get("created"), datetime) else ""
        d["type_label"] = DEMANDE_TYPES.get(d.get("type"), d.get("type"))
        out.append(d)
    return out


def set_demande_status(demande_id, status):
    if status not in DEMANDE_STATUTS:
        return False
    return db.demandes.update_one({"_id": _oid(demande_id)}, {"$set": {"status": status}}).matched_count == 1


def get_destinations(only_active=True):
    q = {"active": True} if only_active else {}
    return [_view(d) for d in db.destinations.find(q).sort("city", 1)]


def get_hotels(city="", max_price=None, min_stars=None, available_only=False,
               sort="", page=1, per_page=6, only_active=True):
    """Recherche : filtre ($regex, $lte, $gte, $gt) + pipeline d'agrégation pour trier sur le prix minimum."""
    match = {}
    if only_active:
        match["active"] = True
    if city:
        rx = {"$regex": re.escape(city), "$options": "i"}
        match["$or"] = [{"city": rx}, {"name": rx}]
    if max_price:
        match["rooms.price"] = {"$lte": max_price}
    if min_stars:
        match["stars"] = {"$gte": min_stars}
    if available_only:
        match["rooms.stock"] = {"$gt": 0}
    order = {"price_asc": {"min_price": 1}, "price_desc": {"min_price": -1}, "stars": {"stars": -1}}.get(sort, {"name": 1})
    order = {"_id": -1} if sort == "recent" else dict(order, _id=1)      # recent : derniers ajoutés d'abord
    pipeline = [
        {"$match": match},
        {"$addFields": {"min_price": {"$min": "$rooms.price"}, "total_stock": {"$sum": "$rooms.stock"}}},
        {"$sort": order},
        {"$skip": (page - 1) * per_page},
        {"$limit": per_page},
    ]
    items = [_view(h) for h in db.hotels.aggregate(pipeline)]
    return items, db.hotels.count_documents(match)


def get_hotel(hotel_id):
    oid = _oid(hotel_id)
    return _hotel_view(db.hotels.find_one({"_id": oid})) if oid else None


def _flight_query(origin, destination, max_price, available_only, only_active):
    q = {}
    if only_active:
        q["active"] = True
    if origin:
        q["from"] = {"$regex": re.escape(origin), "$options": "i"}
    if destination:
        q["to"] = {"$regex": re.escape(destination), "$options": "i"}
    if max_price:
        q["price"] = {"$lte": max_price}
    if available_only:
        q["seats"] = {"$gt": 0}
    return q


def get_flights(origin="", destination="", max_price=None, available_only=False, only_active=True, limit=60):
    """Le dataset contient ~5000 vols : on limite l'affichage (limit) et on trie par date."""
    q = _flight_query(origin, destination, max_price, available_only, only_active)
    cur = db.flights.find(q).sort([("date", 1), ("departure", 1), ("price", 1)]).limit(limit)
    return [_view(f) for f in cur]


def count_flights(origin="", destination="", max_price=None, available_only=False, only_active=True):
    return db.flights.count_documents(_flight_query(origin, destination, max_price, available_only, only_active))


def get_reviews(hotel_id, limit=10):
    """Avis dans une collection SÉPARÉE (référence hotelId) : il y en a trop pour les imbriquer dans l'hôtel."""
    oid = _oid(hotel_id)
    if not oid:
        return []
    return [_view(r) for r in db.reviews.find({"hotelId": oid}).sort([("date", -1), ("_id", -1)]).limit(limit)]


def get_user_review(hotel_id, user_email):
    """L'avis (unique) d'un utilisateur sur un hôtel, ou None."""
    oid = _oid(hotel_id)
    return _view(db.reviews.find_one({"hotelId": oid, "user_email": user_email})) if oid else None


def _hotel_stats(hotel_oid, d_sum, d_n):
    """Met à jour la note moyenne et le nombre d'avis de l'hôtel en UNE opération atomique
    (update avec pipeline d'agrégation : le calcul se fait côté MongoDB).
    d_sum = variation de la somme des notes ; d_n = variation du nombre d'avis (+1 ajout, 0 modif, -1 suppression)."""
    n = {"$add": ["$review_count", d_n]}
    db.hotels.update_one({"_id": hotel_oid}, [{"$set": {
        "avg_score": {"$cond": [{"$gt": [n, 0]},
                                {"$divide": [{"$add": [{"$multiply": ["$avg_score", "$review_count"]}, d_sum]}, n]}, 0]},
        "review_count": n}}])


def _clean_review(stars, positive, negative):
    try:
        stars = int(stars)
    except (TypeError, ValueError):
        return None, None, None, "Choisissez une note de 1 à 5 étoiles."
    positive, negative = (positive or "").strip()[:500], (negative or "").strip()[:500]
    if not 1 <= stars <= 5:
        return None, None, None, "La note doit être comprise entre 1 et 5 étoiles."
    return stars, positive, negative, None


def add_review(user, hotel_id, stars, positive, negative):
    """Un utilisateur connecté ajoute UN avis par hôtel. La note /10 = étoiles x 2 (même échelle que Booking)."""
    h = get_hotel(hotel_id)
    if not h or not h["active"]:
        return False, "Hôtel introuvable."
    stars, positive, negative, err = _clean_review(stars, positive, negative)
    if err:
        return False, err
    if get_user_review(hotel_id, user["email"]):
        return False, "Vous avez déjà noté cet hôtel : modifiez votre note."
    try:
        db.reviews.insert_one({"hotelId": _oid(hotel_id), "hotel_name": h["name"], "city": h["city"],
                               "nationality": user["name"], "user_email": user["email"], "stars": stars,
                               "score": float(stars * 2), "date": date.today().isoformat(),
                               "positive": positive, "negative": negative})
    except DuplicateKeyError:  # index unique (hotelId, user_email)
        return False, "Vous avez déjà noté cet hôtel : modifiez votre note."
    _hotel_stats(_oid(hotel_id), stars * 2, +1)
    return True, "Merci, votre avis a été publié."


def edit_review(user, review_id, stars, positive, negative):
    """Seul l'auteur peut modifier son avis ; la note moyenne de l'hôtel est recalculée."""
    oid = _oid(review_id)
    old = db.reviews.find_one({"_id": oid, "user_email": user["email"]}) if oid else None
    if not old:
        return False, "Avis introuvable."
    stars, positive, negative, err = _clean_review(stars, positive, negative)
    if err:
        return False, err
    db.reviews.update_one({"_id": oid}, {"$set": {"stars": stars, "score": float(stars * 2), "positive": positive,
                                                   "negative": negative, "edited": date.today().isoformat()}})
    _hotel_stats(old["hotelId"], stars * 2 - old["score"], 0)
    return True, "Votre avis a été modifié."


def delete_review(user, review_id):
    """L'auteur ou un administrateur peut supprimer un avis (les avis importés de Kaggle ne sont pas supprimables)."""
    oid = _oid(review_id)
    rv = db.reviews.find_one({"_id": oid}) if oid else None
    if not rv or not rv.get("user_email") or (rv["user_email"] != user["email"] and user["role"] != "admin"):
        return False, "Suppression impossible."
    db.reviews.delete_one({"_id": oid})
    _hotel_stats(rv["hotelId"], -rv["score"], -1)
    return True, "Avis supprimé."


# ------------------------------- Notes des vols -------------------------------
# Collection flight_ratings : UNE note (1 à 5 étoiles) par utilisateur et par vol.
# La moyenne et le nombre de notes sont stockés dans le vol (avg_rating, rating_count).

def get_user_flight_rating(flight_id, user_email):
    oid = _oid(flight_id)
    return _view(db.flight_ratings.find_one({"flightId": oid, "user_email": user_email})) if oid else None


def _flight_stats(flight_oid, d_sum, d_n):
    """Moyenne des notes du vol recalculée côté MongoDB en une opération atomique."""
    cnt = {"$ifNull": ["$rating_count", 0]}
    avg = {"$ifNull": ["$avg_rating", 0]}
    n = {"$add": [cnt, d_n]}
    db.flights.update_one({"_id": flight_oid}, [{"$set": {
        "avg_rating": {"$cond": [{"$gt": [n, 0]}, {"$divide": [{"$add": [{"$multiply": [avg, cnt]}, d_sum]}, n]}, 0]},
        "rating_count": n}}])


def set_flight_rating(user, flight_id, stars):
    """Crée la note de l'utilisateur, ou la remplace s'il a déjà noté ce vol (jamais deux notes)."""
    fl = get_flight(flight_id)
    if not fl or not fl["active"]:
        return False, "Vol introuvable."
    try:
        stars = int(stars)
    except (TypeError, ValueError):
        return False, "Choisissez une note de 1 à 5 étoiles."
    if not 1 <= stars <= 5:
        return False, "La note doit être comprise entre 1 et 5 étoiles."
    oid = _oid(flight_id)
    old = db.flight_ratings.find_one({"flightId": oid, "user_email": user["email"]})
    if old:
        db.flight_ratings.update_one({"_id": old["_id"]}, {"$set": {"stars": stars, "edited": date.today().isoformat()}})
        _flight_stats(oid, stars - old["stars"], 0)
        return True, "Votre note a été modifiée."
    try:
        db.flight_ratings.insert_one({"flightId": oid, "user_email": user["email"], "user_name": user["name"],
                                      "stars": stars, "date": date.today().isoformat()})
    except DuplicateKeyError:  # index unique (flightId, user_email)
        return False, "Vous avez déjà noté ce vol."
    _flight_stats(oid, stars, +1)
    return True, "Merci pour votre note."


def delete_flight_rating(user, flight_id):
    oid = _oid(flight_id)
    old = db.flight_ratings.find_one_and_delete({"flightId": oid, "user_email": user["email"]}) if oid else None
    if not old:
        return False, "Aucune note à supprimer."
    _flight_stats(oid, -old["stars"], -1)
    return True, "Note supprimée."


# ------------------------------- Commentaires --------------------------------
# Collection comments : un utilisateur peut écrire AUTANT de commentaires qu'il veut
# (hôtel ou vol). Seuls l'auteur et l'administrateur peuvent supprimer un commentaire.

def get_comments(kind, target_id, limit=50):
    oid = _oid(target_id)
    if kind not in ("hotel", "flight") or not oid:
        return []
    return [_view(c) for c in db.comments.find({"kind": kind, "targetId": oid}).sort("created", -1).limit(limit)]


def add_comment(user, kind, target_id, text):
    if kind not in ("hotel", "flight"):
        return False, "Élément introuvable."
    item = get_hotel(target_id) if kind == "hotel" else get_flight(target_id)
    if not item or not item["active"]:
        return False, "Élément introuvable."
    text = (text or "").strip()[:1000]
    if len(text) < 2:
        return False, "Le commentaire est vide."
    now = datetime.now()
    db.comments.insert_one({"kind": kind, "targetId": _oid(target_id), "user_email": user["email"],
                            "user_name": user["name"], "text": text, "created": now,
                            "date": now.strftime("%Y-%m-%d %H:%M")})
    # les autres personnes qui ont commenté le même hôtel ou vol sont prévenues (une notification chacune)
    titre = item["name"] if kind == "hotel" else f"vol {item['from']} → {item['to']}"
    lien = (f"/hotel/{target_id}" if kind == "hotel" else f"/flight/{target_id}") + "#commentaires"
    autres = db.comments.distinct("user_email", {"kind": kind, "targetId": _oid(target_id),
                                                 "user_email": {"$ne": user["email"]}})
    for email in autres:
        notify(email, "commentaire", f"{user['name']} a répondu sur {titre} : « {text[:80]} »", lien)
    return True, "Commentaire publié."


def delete_comment(user, comment_id):
    oid = _oid(comment_id)
    c = db.comments.find_one({"_id": oid}) if oid else None
    if not c or (c["user_email"] != user["email"] and user["role"] != "admin"):
        return False, "Suppression impossible."
    db.comments.delete_one({"_id": oid})
    return True, "Commentaire supprimé."


# ------------------------------- Localisation (requêtes géospatiales) ---------
# Chaque hôtel a un champ GeoJSON  location = {type: "Point", coordinates: [lng, lat]}
# indexé en 2dsphere : MongoDB calcule lui-même les distances ($geoNear).

def get_hotels_near(lat, lng, city="", max_price=None, min_stars=None, available_only=False,
                    page=1, per_page=6, max_km=None):
    """Hôtels triés du plus proche au plus loin d'un point (pipeline $geoNear)."""
    match = {"active": True, "location": {"$exists": True}}
    if city:
        rx = {"$regex": re.escape(city), "$options": "i"}
        match["$or"] = [{"city": rx}, {"name": rx}]
    if max_price:
        match["rooms.price"] = {"$lte": max_price}
    if min_stars:
        match["stars"] = {"$gte": min_stars}
    if available_only:
        match["rooms.stock"] = {"$gt": 0}
    geo = {"near": {"type": "Point", "coordinates": [float(lng), float(lat)]},
           "distanceField": "distance_m", "spherical": True, "query": match}
    if max_km:
        geo["maxDistance"] = float(max_km) * 1000
    pipeline = [{"$geoNear": geo},
                {"$addFields": {"min_price": {"$min": "$rooms.price"}, "total_stock": {"$sum": "$rooms.stock"}}},
                {"$skip": (page - 1) * per_page}, {"$limit": per_page}]
    items = [_view(h) for h in db.hotels.aggregate(pipeline)]
    count = list(db.hotels.aggregate([{"$geoNear": geo}, {"$count": "n"}]))
    return items, (count[0]["n"] if count else 0)


def get_nearby_hotels(hotel, limit=3, max_km=3):
    """Hôtels voisins d'un hôtel (à moins de max_km), sans l'hôtel lui-même."""
    loc = hotel.get("location")
    if not loc:
        return []
    lng, lat = loc["coordinates"]
    items, _ = get_hotels_near(lat, lng, per_page=limit + 1, max_km=max_km)
    return [h for h in items if h["id"] != hotel["id"]][:limit]


def get_map_points(city="", limit=600):
    """Points à afficher sur la carte (projection : seulement les champs utiles)."""
    match = {"active": True, "location": {"$exists": True}}
    if city:
        rx = {"$regex": re.escape(city), "$options": "i"}
        match["$or"] = [{"city": rx}, {"name": rx}]
    cur = db.hotels.find(match, {"name": 1, "city": 1, "stars": 1, "location": 1, "avg_score": 1,
                                 "rooms.price": 1}).limit(limit)
    return [{"id": str(h["_id"]), "name": h["name"], "city": h["city"], "stars": h["stars"],
             "score": h.get("avg_score", 0), "price": min((r["price"] for r in h.get("rooms", [])), default=0),
             "lat": h["location"]["coordinates"][1], "lng": h["location"]["coordinates"][0]} for h in cur]


# ------------------------------- Notifications --------------------------------
# Collection notifications : une notification par destinataire,
# {user_email, kind, message, link, read, created}.

def notify(user_email, kind, message, link=""):
    db.notifications.insert_one({"user_email": user_email, "kind": kind, "message": message[:300],
                                 "link": link, "read": False, "created": datetime.now()})


def notify_admins(kind, message, link=""):
    for a in db.users.find({"role": "admin", "active": {"$ne": False}}, {"email": 1}):
        notify(a["email"], kind, message, link)


def get_notifications(user_email, limit=30):
    out = []
    for n in db.notifications.find({"user_email": user_email}).sort("created", -1).limit(limit):
        v = _view(n)
        v["when"] = n["created"].strftime("%d/%m/%Y %H:%M")
        out.append(v)
    return out


def count_unread(user_email):
    return db.notifications.count_documents({"user_email": user_email, "read": False})


def mark_read(user_email, notification_id=None):
    """Marque une notification (ou toutes) comme lue ; renvoie le lien de la notification."""
    if notification_id is None:
        db.notifications.update_many({"user_email": user_email, "read": False}, {"$set": {"read": True}})
        return ""
    n = db.notifications.find_one_and_update({"_id": _oid(notification_id), "user_email": user_email},
                                             {"$set": {"read": True}})
    return n["link"] if n else ""


# ------------------------------- Devises --------------------------------------
# Collection rates : un document par devise, {_id: "EUR", label, symbol, mad_per_unit, updated}.
# Les prix restent stockés et facturés en MAD ; la conversion ne sert qu'à l'affichage.
DEFAULT_RATES = [
    {"_id": "MAD", "label": "Dirham marocain", "symbol": "MAD", "mad_per_unit": 1.0, "order": 1},
    {"_id": "EUR", "label": "Euro", "symbol": "€", "mad_per_unit": 10.90, "order": 2},
    {"_id": "USD", "label": "Dollar américain", "symbol": "$", "mad_per_unit": 9.90, "order": 3},
]


def get_rates():
    return {r["_id"]: r for r in db.rates.find().sort("order", 1)}


def set_rate(code, mad_per_unit):
    """Mise à jour d'un taux par l'administrateur (le MAD reste fixé à 1)."""
    try:
        v = round(float(str(mad_per_unit).replace(",", ".")), 4)
    except ValueError:
        return False, "Taux invalide."
    if code == "MAD" or not 0.01 <= v <= 1000:
        return False, "Taux invalide."
    r = db.rates.update_one({"_id": code}, {"$set": {"mad_per_unit": v, "updated": date.today().isoformat()}})
    return (r.matched_count == 1), ("Taux mis à jour." if r.matched_count else "Devise inconnue.")


# ------------------------------- Facture -----------------------------------------

def get_payment_for_booking(booking_id):
    """Dernier paiement accepté d'une réservation (pour la facture)."""
    oid = _oid(booking_id)
    p = db.payments.find_one({"bookingId": oid, "result": "Succès"}, sort=[("number", -1)]) if oid else None
    return _view(p)


# ------------------------------- Contrôle du formulaire de paiement --------------------
PAYS = ["Maroc", "France", "Espagne", "Belgique", "Suisse", "Canada", "Royaume-Uni", "Italie", "Allemagne",
        "Pays-Bas", "Autriche", "États-Unis", "Inde", "Autre"]


def luhn_ok(digits):
    """Clé de Luhn : le contrôle utilisé par toutes les cartes bancaires (détecte une faute de frappe)."""
    total = 0
    for i, ch in enumerate(reversed(digits)):
        d = int(ch)
        if i % 2:
            d = d * 2 - 9 if d * 2 > 9 else d * 2
        total += d
    return total % 10 == 0


def card_brand(digits):
    if digits.startswith("4"):
        return "Visa"
    if digits[:2] in ("51", "52", "53", "54", "55") or 2221 <= int(digits[:4] or 0) <= 2720:
        return "Mastercard"
    if digits[:2] in ("34", "37"):
        return "American Express"
    return "Carte"


def check_payment_form(form):
    """Vérifie TOUTES les données côté serveur. Renvoie (erreurs, infos). Le numéro complet et le CVV
    ne sont jamais conservés : seuls la marque, les 4 derniers chiffres et l'adresse de facturation le sont."""
    err = {}
    g = lambda k: (form.get(k) or "").strip()
    holder = g("holder")
    if not re.fullmatch(r"[A-Za-zÀ-ÿ' .-]{3,60}", holder):
        err["holder"] = "Nom du titulaire invalide (lettres uniquement, 3 à 60 caractères)."
    digits = re.sub(r"[ -]", "", g("card"))
    brand = card_brand(digits) if digits.isdigit() and digits else "Carte"
    if not digits.isdigit() or not 13 <= len(digits) <= 19:
        err["card"] = "Le numéro de carte doit contenir 13 à 19 chiffres."
    elif not luhn_ok(digits):
        err["card"] = "Numéro de carte invalide (clé de contrôle de Luhn incorrecte)."
    m = re.fullmatch(r"(\d{2})\s*/\s*(\d{2})", g("exp"))
    if not m or not 1 <= int(m.group(1)) <= 12:
        err["exp"] = "Date d'expiration au format MM/AA."
    else:
        mois, an = int(m.group(1)), 2000 + int(m.group(2))
        today = date.today()
        if (an, mois) < (today.year, today.month):
            err["exp"] = "Cette carte est expirée."
        elif an > today.year + 15:
            err["exp"] = "Date d'expiration trop lointaine."
    cvv = g("cvv")
    attendu = 4 if brand == "American Express" else 3
    if not (cvv.isdigit() and len(cvv) == attendu):
        err["cvv"] = f"Le CVV doit contenir {attendu} chiffres."
    email = g("email").lower()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[a-z]{2,}", email):
        err["email"] = "Adresse email invalide."
    phone = re.sub(r"[ .-]", "", g("phone"))
    if not re.fullmatch(r"\+?\d{8,15}", phone):
        err["phone"] = "Téléphone invalide (8 à 15 chiffres)."
    if len(g("address")) < 5:
        err["address"] = "Adresse trop courte."
    if len(g("city")) < 2:
        err["city"] = "Ville manquante."
    if not re.fullmatch(r"[A-Za-z0-9 -]{3,10}", g("zip")):
        err["zip"] = "Code postal invalide."
    if g("country") not in PAYS:
        err["country"] = "Choisissez un pays."
    info = {"card_brand": brand, "card_last4": digits[-4:] if digits else "", "holder": holder.upper(),
            "billing": {"email": email, "phone": g("phone"), "address": g("address"), "city": g("city"),
                        "zip": g("zip"), "country": g("country")}}
    return err, info


def ensure_indexes():
    db.demandes.create_index([("status", 1), ("created", -1)])
    # seuls Location Erraki et Immobilier Frikicha restent sponsors
    db.sponsors.delete_many({"_id": {"$nin": [sp["_id"] for sp in SPONSORS_INIT]}})
    for sp in SPONSORS_INIT:
        db.sponsors.update_one({"_id": sp["_id"]}, {"$setOnInsert": {k: v for k, v in sp.items() if k not in ("_id", "logo", "word_top", "word_main", "slogan", "cta", "photo")},
                                                     "$set": {k: sp[k] for k in ("logo", "word_top", "word_main", "photo") if k in sp}}, upsert=True)
        db.sponsors.update_one({"_id": sp["_id"], "slogan": {"$exists": False}}, {"$set": {"slogan": sp["slogan"], "cta": sp["cta"]}})
    """Index créés au démarrage (idempotent). Les index UNIQUES garantissent une seule note par utilisateur."""
    try:
        db.reviews.create_index([("hotelId", 1), ("user_email", 1)], unique=True, name="une_note_par_client",
                                partialFilterExpression={"user_email": {"$exists": True}})
    except Exception as e:  # doublons déjà présents : l'application garde quand même la vérification
        print("Index unique des avis non créé :", e)
    db.flight_ratings.create_index([("flightId", 1), ("user_email", 1)], unique=True, name="une_note_par_client")
    db.comments.create_index([("kind", 1), ("targetId", 1), ("created", -1)])
    db.notifications.create_index([("user_email", 1), ("read", 1), ("created", -1)])
    # localisation : champ GeoJSON calculé à partir de lat/lng (une seule fois), puis index 2dsphere
    db.hotels.update_many({"location": {"$exists": False}, "lat": {"$type": "number"}, "lng": {"$type": "number"}},
                          [{"$set": {"location": {"type": "Point", "coordinates": ["$lng", "$lat"]}}}])
    db.hotels.create_index([("location", "2dsphere")])
    # devises : taux par défaut créés une seule fois ($setOnInsert ne touche pas aux taux modifiés par l'admin)
    for r in DEFAULT_RATES:
        db.rates.update_one({"_id": r["_id"]}, {"$setOnInsert": {**{k: v for k, v in r.items() if k != "_id"}, "updated": date.today().isoformat()}}, upsert=True)


def get_flight(flight_id):
    oid = _oid(flight_id)
    return _view(db.flights.find_one({"_id": oid})) if oid else None


# ------------------------------- Utilisateurs --------------------------------

def authenticate(email, password):
    """Vérifie le mot de passe HACHÉ (werkzeug). Renvoie l'utilisateur ou None."""
    u = db.users.find_one({"email": email.strip().lower()})
    if not u or not u.get("active", True) or not check_password_hash(u["password_hash"], password):
        return None
    return _view(u)


def create_user(name, email, password):
    doc = {"name": name.strip(), "email": email.strip().lower(), "password_hash": generate_password_hash(password),
           "role": "client", "active": True}
    try:
        db.users.insert_one(doc)  # index unique sur email
    except DuplicateKeyError:
        return None
    notify(doc["email"], "bienvenue", f"Bienvenue {doc['name']} ! Votre compte est créé.", "/hotels")
    notify_admins("admin", f"Nouvel utilisateur inscrit : {doc['name']} ({doc['email']}).", "/admin/users")
    return _view(doc)


def get_users():
    return [_view(u) for u in db.users.find().sort("name", 1)]


def booking_counts():
    return {r["_id"]: r["n"] for r in db.bookings.aggregate([{"$group": {"_id": "$user_email", "n": {"$sum": 1}}}])}


# ------------------------------- Réservations --------------------------------

def get_booking(booking_id):
    oid = _oid(booking_id)
    return _view(db.bookings.find_one({"_id": oid})) if oid else None


def get_bookings(user_email=None):
    q = {"user_email": user_email} if user_email else {}
    return [_view(b) for b in db.bookings.find(q).sort("number", -1)]


def create_booking(user, kind, service_id, qty, room_type=None, date_from=None, date_to=None):
    """Le SERVEUR vérifie les dates et recalcule le montant (règle de gestion du cahier)."""
    if qty < 1:
        return None, "La quantité doit être au moins 1."
    if kind == "hotel":
        h = get_hotel(service_id)
        room = next((r for r in (h or {}).get("rooms", []) if r["type"] == room_type), None)
        if not h or not h["active"] or not room:
            return None, "Chambre introuvable."
        try:
            d1, d2 = datetime.strptime(date_from, "%Y-%m-%d").date(), datetime.strptime(date_to, "%Y-%m-%d").date()
        except (TypeError, ValueError):
            return None, "Dates invalides."
        if d1 < date.today() or d2 <= d1:
            return None, "Les dates sont incohérentes (arrivée future, départ après l'arrivée)."
        if room["stock"] < qty:
            return None, "Stock insuffisant pour cette chambre."
        b = {"label": h["name"], "city": h["city"], "detail": room_type, "unit_price": room["price"],
             "amount": room["price"] * qty * (d2 - d1).days, "date_from": date_from, "date_to": date_to}
    else:
        f = get_flight(service_id)
        if not f or not f["active"]:
            return None, "Vol introuvable."
        if f["seats"] < qty:
            return None, "Pas assez de places sur ce vol."
        b = {"label": f"{f['from']} → {f['to']}", "city": f["to"], "detail": "", "unit_price": f["price"],
             "amount": f["price"] * qty, "date_from": f["date"], "date_to": ""}
    b.update({"number": _next("bookings"), "userId": _oid(user["id"]), "user_email": user["email"],
              "user_name": user["name"], "kind": kind, "serviceId": _oid(service_id), "qty": qty,
              "status": "En attente", "created": date.today().isoformat(), "stock_restored": False})
    db.bookings.insert_one(b)
    v = _view(b)
    notify(user["email"], "reservation", f"Réservation n°{b['number']} créée ({b['label']}) : en attente de paiement.",
           f"/payment/{v['id']}")
    return v, None


def _stock_update(b, delta):
    """Mise à jour CONDITIONNELLE et atomique du stock (jamais de stock négatif, donc pas de surbooking).
    Hôtel : update_one({_id, rooms: {$elemMatch: {type, stock: {$gte: qty}}}}, {$inc: {"rooms.$.stock": -qty}})"""
    sid = _oid(b["serviceId"])
    if b["kind"] == "hotel":
        cond = {"type": b["detail"]}
        if delta < 0:
            cond["stock"] = {"$gte": -delta}
        r = db.hotels.update_one({"_id": sid, "rooms": {"$elemMatch": cond}}, {"$inc": {"rooms.$.stock": delta}})
    else:
        flt = {"_id": sid}
        if delta < 0:
            flt["seats"] = {"$gte": -delta}
        r = db.flights.update_one(flt, {"$inc": {"seats": delta}})
    return r.modified_count == 1


def pay_booking(booking_id, card_number, info=None):
    """Paiement SIMULÉ. Un numéro finissant par 0000 simule un refus. Le numéro n'est jamais stocké."""
    b = get_booking(booking_id)
    if not b or b["status"] != "En attente":
        return False, "Cette réservation ne peut pas être payée."
    digits = "".join(c for c in card_number if c.isdigit())
    ok = len(digits) >= 12 and not digits.endswith("0000")
    if ok:
        ok = _stock_update(b, -b["qty"])
    if ok:
        r = db.bookings.update_one({"_id": _oid(b["id"]), "status": "En attente"}, {"$set": {"status": "Confirmée"}})
        if r.modified_count != 1:  # quelqu'un a modifié la réservation entre-temps : on annule le décrément
            _stock_update(b, +b["qty"])
            ok = False
    db.payments.insert_one({"number": _next("payments"), "bookingId": _oid(b["id"]), "booking_number": b["number"],
                            "amount": b["amount"],
                            "method": f"{(info or {}).get('card_brand', 'Carte')} •••• {(info or {}).get('card_last4', digits[-4:])} (simulée)",
                            **({"holder": info["holder"], "billing": info["billing"]} if info else {}),
                            "result": "Succès" if ok else "Échec", "date": date.today().isoformat()})
    if ok:
        notify(b["user_email"], "paiement", f"Paiement accepté : réservation n°{b['number']} confirmée ({b['amount']} MAD).",
               f"/confirmation/{b['id']}")
        notify_admins("admin", f"Nouvelle réservation confirmée n°{b['number']} : {b['label']}, {b['amount']} MAD "
                      f"({b.get('user_name', b['user_email'])}).", "/admin/bookings")
        return True, "Paiement accepté, réservation confirmée."
    notify(b["user_email"], "paiement", f"Paiement refusé pour la réservation n°{b['number']}. Vous pouvez réessayer.",
           f"/payment/{b['id']}")
    return False, "Paiement refusé ou stock épuisé. Réessayez."


def cancel_booking(booking_id, by_admin=False):
    """L'annulation restitue le stock UNE SEULE FOIS : le filtre stock_restored=False ne passe qu'une fois."""
    oid = _oid(booking_id)
    raw = db.bookings.find_one({"_id": oid}) if oid else None
    if not raw:
        return False
    r = db.bookings.update_one({"_id": oid, "status": "Confirmée", "stock_restored": False},
                               {"$set": {"status": "Annulée", "stock_restored": True}})
    done = r.modified_count == 1
    if done:
        _stock_update(_view(raw), +raw["qty"])
    else:
        done = db.bookings.update_one({"_id": oid, "status": "En attente"},
                                      {"$set": {"status": "Annulée"}}).modified_count == 1
    if done:
        qui = "par l'administrateur" if by_admin else "à votre demande"
        notify(raw["user_email"], "annulation", f"Réservation n°{raw['number']} ({raw.get('label', '')}) annulée {qui}.",
               "/history")
        if not by_admin:
            notify_admins("admin", f"Réservation n°{raw['number']} annulée par le client.", "/admin/bookings")
    return done


# ------------------------------- Administration ------------------------------

def get_payments():
    return [_view(p) for p in db.payments.find().sort("number", -1)]


def geo_fields(lat, lng):
    """Position choisie sur la carte de l'admin -> mêmes champs que les hôtels Kaggle
    (lat, lng + point GeoJSON indexé en 2dsphere pour $geoNear). None si absente ou invalide."""
    try:
        lat, lng = float(lat), float(lng)
    except (TypeError, ValueError):
        return None
    if not (-90 <= lat <= 90 and -180 <= lng <= 180):
        return None
    lat, lng = round(lat, 6), round(lng, 6)
    return {"lat": lat, "lng": lng, "location": {"type": "Point", "coordinates": [lng, lat]}}


def add_hotel(name, city, stars, price, stock, description, img="", lat=None, lng=None):
    dest = db.destinations.find_one({"city": {"$regex": f"^{re.escape(city)}$", "$options": "i"}})
    doc = {"name": name, "city": city, "stars": stars, "active": True, "img": img,
           "description": description, "amenities": ["Wi-Fi"],
           "destinationId": dest["_id"] if dest else None,
           "rooms": [{"type": "Double", "price": price, "stock": stock}]}
    doc.update(geo_fields(lat, lng) or {})
    return db.hotels.insert_one(doc).inserted_id


def update_hotel(hotel_id, stars, price, description, lat=None, lng=None):
    """L'administrateur modifie la catégorie (étoiles), le prix de base (1re chambre) et la description."""
    oid = _oid(hotel_id)
    if not oid or not 1 <= stars <= 5 or price < 0:
        return False
    upd = {"stars": stars, "description": description.strip()[:500]}
    if price:
        upd["rooms.0.price"] = price
    upd.update(geo_fields(lat, lng) or {})          # nouvelle position si l'admin a déplacé le repère
    return db.hotels.update_one({"_id": oid}, {"$set": upd}).matched_count == 1


def add_flight(origin, dest, day, dep, arr, price, seats, img=""):
    db.flights.insert_one({"from": origin, "to": dest, "date": day, "departure": dep, "arrival": arr,
                           "price": price, "seats": seats, "active": True, "img": img})


def set_image(collection, item_id, img):
    """Change la photo (champ img) d'un hôtel, d'un vol ou d'une destination. Renvoie l'ANCIENNE photo, ou None si l'élément n'existe pas."""
    if collection not in ("hotels", "flights", "destinations"):
        return None
    oid = _oid(item_id)
    old = db[collection].find_one_and_update({"_id": oid}, {"$set": {"img": img},
                                                      "$unset": {"img_credit": "", "img_license": "", "img_page": "", "img_source": ""}},
                                              projection={"img": 1}) if oid else None
    return None if old is None else old.get("img", "")


def add_destination(city, country, description, img=""):
    db.destinations.insert_one({"city": city, "country": country, "img": img, "description": description, "active": True})


def toggle_active(collection, item_id):
    if collection not in ("hotels", "flights", "destinations"):
        return
    oid = _oid(item_id)
    doc = db[collection].find_one({"_id": oid}) if oid else None
    if doc:
        db[collection].update_one({"_id": oid}, {"$set": {"active": not doc.get("active", True)}})


def get_stats():
    """Agrégations MongoDB : $match -> $group -> $sort (comme les questions 15 et 16 du TP)."""
    ok = {"status": "Confirmée"}
    tot = list(db.bookings.aggregate([{"$match": ok}, {"$group": {"_id": None, "revenue": {"$sum": "$amount"}, "n": {"$sum": 1}}}]))
    popular = {r["_id"]: r["n"] for r in db.bookings.aggregate(
        [{"$match": ok}, {"$group": {"_id": "$city", "n": {"$sum": 1}}}, {"$sort": {"n": -1, "_id": 1}}])}
    monthly = {r["_id"]: r["revenue"] for r in db.bookings.aggregate(
        [{"$match": ok}, {"$group": {"_id": {"$substr": ["$created", 0, 7]}, "revenue": {"$sum": "$amount"}}}, {"$sort": {"_id": 1}}])}
    return {"revenue": tot[0]["revenue"] if tot else 0, "confirmed": tot[0]["n"] if tot else 0,
            "total": db.bookings.count_documents({}), "clients": db.users.count_documents({"role": "client"}),
            "popular": popular, "monthly": monthly}
