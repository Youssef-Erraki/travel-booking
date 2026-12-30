"""Test automatique de bout en bout CONTRE MongoDB (lancer après `python seed.py`).
   Usage :  python smoke_test.py
Il réserve, paie, annule et vérifie le stock ; il remet le stock comme avant."""
import data
from app import app

c = app.test_client()
ok = 0


def check(cond, msg):
    global ok
    assert cond, "ÉCHEC : " + msg
    ok += 1
    print("  OK  ", msg)


def get(url, code=200):
    r = c.get(url)
    check(r.status_code == code, f"GET {url} -> {code}")
    return r


for u in ["/", "/hotels", "/hotels?city=paris&sort=price_asc&min_stars=3", "/hotels?page=5", "/hotels?available=on", "/flights", "/login", "/register"]:
    get(u)
from db import db
hotels, total = data.get_hotels(city="paris")
check(total > 100 and all(h["city"] == "Paris" for h in hotels), f"recherche par ville (regex insensible à la casse) : {total} hôtels à Paris")
check(db.hotels.count_documents({}) >= 1492 and db.flights.count_documents({}) == 5052, "données Kaggle chargées : 1492 hôtels, 5052 vols")
check(len(data.get_flights(origin="delhi", destination="mumbai")) > 0 and data.count_flights() == 5052, "recherche de vols + comptage")
check(len(data.get_reviews(str(db.reviews.find_one()["hotelId"]))) > 0, "avis (collection séparée, référence hotelId)")
get("/history", 302); get("/admin", 302)

# mauvais mot de passe puis bon
c.post("/login", data={"email": "sara@example.com", "password": "faux"})
get("/history", 302)
c.post("/login", data={"email": "sara@example.com", "password": "sara123"})
get("/history"); get("/admin", 403)

hotel = next(h for h in data.get_hotels(city="paris", per_page=50)[0] if any(r["type"] == "Double" and r["stock"] >= 3 for r in h["rooms"]))
price = next(r["price"] for r in hotel["rooms"] if r["type"] == "Double")
get(f"/hotel/{hotel['id']}"); get("/hotel/pas-un-id", 404)
stock = lambda: next(r["stock"] for r in data.get_hotel(hotel["id"])["rooms"] if r["type"] == "Double")
s0 = stock()

r = c.post(f"/book/hotel/{hotel['id']}", data={"room_type": "Double", "qty": 2, "date_from": "2027-01-10", "date_to": "2027-01-13"})
bid = r.headers["Location"].split("/")[-1]
b = data.get_booking(bid)
check(b["amount"] == price * 2 * 3 and b["status"] == "En attente", f"montant recalculé par le serveur ({price} x 2 x 3 nuits)")
check(stock() == s0, "le stock ne change pas avant le paiement")
CARTE = {"holder": "SARA EL AMRANI", "exp": "12/29", "cvv": "123", "email": "sara@example.com",
         "phone": "+212 612345678", "address": "12 avenue Mohammed V", "city": "Rabat", "zip": "10000", "country": "Maroc"}
n_pay = data.db.payments.count_documents({})
c.post(f"/payment/{bid}", data={**CARTE, "card": "4242 4242 4242 4243"})
check(data.get_booking(bid)["status"] == "En attente" and data.db.payments.count_documents({}) == n_pay,
      "numéro de carte invalide (clé de Luhn) refusé AVANT tout paiement")
c.post(f"/payment/{bid}", data={**CARTE, "card": "4242 4242 4242 4242", "exp": "01/20"})
check(data.db.payments.count_documents({}) == n_pay, "carte expirée refusée")
c.post(f"/payment/{bid}", data={**CARTE, "card": "4111 0002 1111 0000"})
check(data.get_booking(bid)["status"] == "En attente", "carte finissant par 0000 : paiement refusé")
c.post(f"/payment/{bid}", data={**CARTE, "card": "4242 4242 4242 4242"})
check(data.get_booking(bid)["status"] == "Confirmée" and stock() == s0 - 2, "paiement accepté : réservation confirmée et stock décrémenté")
pay = data.get_payment_for_booking(bid)
check(pay and pay["method"].startswith("Visa •••• 4242") and "4242424242424242" not in str(pay) and "cvv" not in pay,
      "paiement : seuls la marque et les 4 derniers chiffres sont enregistrés")
c.post(f"/cancel/{bid}"); c.post(f"/cancel/{bid}")
check(data.get_booking(bid)["status"] == "Annulée" and stock() == s0, "annulation : stock restitué UNE SEULE FOIS")

c.post(f"/book/hotel/{hotel['id']}", data={"room_type": "Double", "qty": 1, "date_from": "2020-01-01", "date_to": "2020-01-02"})
check(data.get_bookings("sara@example.com")[0]["id"] == bid, "dates passées refusées")
full = data.get_hotels(city="paris", per_page=50)[0][-1]
saved = db.hotels.find_one({"_id": __import__("bson").ObjectId(full["id"])})["rooms"]
db.hotels.update_one({"_id": __import__("bson").ObjectId(full["id"])}, {"$set": {"rooms.$[].stock": 0}})
c.post(f"/book/hotel/{full['id']}", data={"room_type": "Double", "qty": 1, "date_from": "2027-01-10", "date_to": "2027-01-11"})
check(data.get_bookings("sara@example.com")[0]["id"] == bid, "hôtel complet refusé")
db.hotels.update_one({"_id": __import__("bson").ObjectId(full["id"])}, {"$set": {"rooms": saved}})

# avis : ajout, modification, suppression + note moyenne de l'hôtel recalculée
c.get("/logout")
c.post("/login", data={"email": "omar@example.com", "password": "omar123"})
hid = hotel["id"]
h0 = data.get_hotel(hid)
n0, avg0 = h0["review_count"], h0["avg_score"]
c.post(f"/hotel/{hid}/review", data={"stars": "9", "positive": "x"})
check(data.get_user_review(hid, "omar@example.com") is None, "note invalide (9 étoiles) refusée")
c.post(f"/hotel/{hid}/review", data={"stars": "5", "positive": "Super séjour", "negative": ""})
rv = data.get_user_review(hid, "omar@example.com")
h1 = data.get_hotel(hid)
check(rv and rv["stars"] == 5 and rv["score"] == 10.0 and h1["review_count"] == n0 + 1, "avis ajouté (5 étoiles = 10/10), compteur +1")
check(abs(h1["avg_score"] - (avg0 * n0 + 10) / (n0 + 1)) < 1e-6, "note moyenne de l'hôtel recalculée (update avec pipeline)")
c.post(f"/hotel/{hid}/review", data={"stars": "1", "positive": "doublon"})
check(data.get_hotel(hid)["review_count"] == n0 + 1, "un seul avis par utilisateur et par hôtel")
get(f"/hotel/{hid}")
c.post(f"/review/{rv['id']}/edit", data={"stars": "2", "positive": "", "negative": "Bruyant"})
rv2, h2 = data.get_user_review(hid, "omar@example.com"), data.get_hotel(hid)
check(rv2["stars"] == 2 and rv2["negative"] == "Bruyant" and h2["review_count"] == n0 + 1, "avis modifié (étoiles et texte)")
check(abs(h2["avg_score"] - (avg0 * n0 + 4) / (n0 + 1)) < 1e-6, "note moyenne recalculée après modification")
c.get("/logout")
c.post("/login", data={"email": "sara@example.com", "password": "sara123"})
c.post(f"/review/{rv['id']}/edit", data={"stars": "5", "positive": "piratage"})
c.post(f"/review/{rv['id']}/delete")
check(data.get_user_review(hid, "omar@example.com")["stars"] == 2, "un autre utilisateur ne peut ni modifier ni supprimer cet avis")
c.get("/logout")
c.post("/login", data={"email": "omar@example.com", "password": "omar123"})
c.post(f"/review/{rv['id']}/delete")
h3 = data.get_hotel(hid)
check(data.get_user_review(hid, "omar@example.com") is None and h3["review_count"] == n0 and abs(h3["avg_score"] - avg0) < 1e-6,
      "avis supprimé : compteur et note moyenne restaurés")
c.post(f"/hotel/{hid}/review", data={"stars": "3"})
rv3 = data.get_user_review(hid, "omar@example.com")
check(rv3 and rv3["stars"] == 3, "note seule (sans texte) acceptée : les commentaires sont à part")
c.post(f"/review/{rv3['id']}/delete")

# notes des vols : UNE note par utilisateur et par vol (index unique), modifiable
fid = data.get_flights()[0]["id"]
f0 = data.get_flight(fid)
c.post(f"/flight/{fid}/rating", data={"stars": "4"})
c.post(f"/flight/{fid}/rating", data={"stars": "2"})
fr, f1 = data.get_user_flight_rating(fid, "omar@example.com"), data.get_flight(fid)
check(fr["stars"] == 2 and f1["rating_count"] == f0.get("rating_count", 0) + 1, "vol : une seule note par utilisateur (la 2e remplace la 1re)")
check(data.db.flight_ratings.count_documents({"flightId": __import__("bson").ObjectId(fid), "user_email": "omar@example.com"}) == 1, "vol : un seul document de note en base")
c.post(f"/flight/{fid}/rating/delete")
check(data.get_user_flight_rating(fid, "omar@example.com") is None and data.get_flight(fid)["rating_count"] == f0.get("rating_count", 0), "vol : note supprimée, compteur restauré")

# commentaires : AUTANT qu'on veut (hôtel et vol) ; seul l'auteur ou l'admin supprime
nh = len(data.get_comments("hotel", hid))
for t in ["Premier commentaire", "Deuxième commentaire", "Troisième commentaire"]:
    c.post(f"/comment/hotel/{hid}", data={"text": t})
c.post(f"/comment/flight/{fid}", data={"text": "Vol à l'heure"})
c.post(f"/comment/hotel/{hid}", data={"text": " "})
mine = [x for x in data.get_comments("hotel", hid) if x["user_email"] == "omar@example.com"]
check(len(data.get_comments("hotel", hid)) == nh + 3 and len(mine) >= 3, "plusieurs commentaires par utilisateur, commentaire vide refusé")
check(any(x["text"] == "Vol à l'heure" for x in data.get_comments("flight", fid)), "commentaire sur un vol")
get(f"/flight/{fid}")
c.get("/logout")
c.post("/login", data={"email": "sara@example.com", "password": "sara123"})
c.post(f"/comment/{mine[0]['id']}/delete")
check(len(data.get_comments("hotel", hid)) == nh + 3, "un autre utilisateur ne peut pas supprimer le commentaire")
c.get("/logout")
c.post("/login", data={"email": "omar@example.com", "password": "omar123"})
for x in mine + [x for x in data.get_comments("flight", fid) if x["user_email"] == "omar@example.com"]:
    c.post(f"/comment/{x['id']}/delete")
check(len(data.get_comments("hotel", hid)) == nh, "commentaires supprimés par leur auteur")

# notifications : réservation/paiement, réponse à un commentaire, tout marquer comme lu
check(any(n["kind"] == "paiement" for n in data.get_notifications("sara@example.com")), "notification de paiement envoyée au client")
n0 = data.count_unread("omar@example.com")
c.post(f"/comment/hotel/{hid}", data={"text": "Question d'Omar pour le test"})
c.get("/logout")
c.post("/login", data={"email": "sara@example.com", "password": "sara123"})
c.post(f"/comment/hotel/{hid}", data={"text": "Réponse de Sara pour le test"})
check(data.count_unread("omar@example.com") == n0 + 1, "notification : Omar est prévenu de la réponse de Sara")
r = c.get("/notifications/data")
check(r.status_code == 200 and "unread" in r.get_json(), "GET /notifications/data -> JSON (compteur de la cloche)")
get("/notifications")
c.post("/notifications/read-all")
check(data.count_unread("sara@example.com") == 0, "notifications marquées comme lues")
for x in data.get_comments("hotel", hid):
    if x["text"].endswith("pour le test"):
        c.post(f"/comment/{x['id']}/delete")
c.get("/logout")
c.post("/login", data={"email": "omar@example.com", "password": "omar123"})
for x in data.get_comments("hotel", hid):
    if x["text"].endswith("pour le test"):
        c.post(f"/comment/{x['id']}/delete")

# localisation : GeoJSON + index 2dsphere + $geoNear
hh = data.get_hotel(hid)
check(hh.get("location", {}).get("type") == "Point", "hôtel avec un point GeoJSON (location)")
proches, total_geo = data.get_hotels_near(48.8566, 2.3522, per_page=5)
dist = [x["distance_m"] for x in proches]
check(dist == sorted(dist) and proches[0]["city"] == "Paris" and total_geo > 1000, "$geoNear : hôtels triés par distance depuis le centre de Paris")
get("/hotels?lat=48.8566&lng=2.3522")
get("/hotels/carte?city=Paris")

# devises : conversion à l'affichage (collection rates)
from app import ticket_signature
c.get("/logout")
c.post("/login", data={"email": "sara@example.com", "password": "sara123"})
c.get("/devise/EUR")
check("€" in c.get("/hotels?city=Paris").get_data(as_text=True), "devise EUR : prix affichés en euros")
c.get("/devise/MAD")
check("MAD" in c.get("/hotels?city=Paris").get_data(as_text=True), "retour à la devise MAD")
check(data.set_rate("EUR", "abc")[0] is False and data.set_rate("MAD", "2")[0] is False, "taux invalides refusés (MAD fixé à 1)")

# facture PDF et billet QR code (lien signé)
r = c.get(f"/invoice/{bid}")
check(r.status_code == 200 and "FACTURE" in r.get_data(as_text=True), "facture d'une réservation payée")
check(c.get(f"/billet/{bid}/{ticket_signature(bid)}").status_code == 200, "billet ouvert par le QR code (signature valide)")
check(c.get(f"/billet/{bid}/{'0' * 20}").status_code == 404, "billet refusé si la signature est fausse")
c.get("/logout")
c.post("/login", data={"email": "omar@example.com", "password": "omar123"})
check(c.get(f"/invoice/{bid}").status_code == 404, "un autre client ne peut pas voir la facture")

# espace admin
c.get("/logout")
c.post("/login", data={"email": "admin@travel.ma", "password": "admin123"})
for u in ["/admin", "/admin/hotels", "/admin/flights", "/admin/destinations", "/admin/bookings", "/admin/users", "/admin/payments"]:
    get(u)
import io, os, app as appmod
img0 = data.get_hotel(hid)["img"]
png = b"\x89PNG\r\n\x1a\n" + b"0" * 50
c.post(f"/admin/hotels/{hid}/photo", data={"photo": (io.BytesIO(png), "a.png")}, content_type="multipart/form-data")
img1 = data.get_hotel(hid)["img"]
check(img1.startswith("/static/uploads/") and os.path.exists(os.path.join(appmod.UPLOAD_DIR, os.path.basename(img1))), "admin : photo d'hôtel envoyée et enregistrée")
get(img1)
c.post(f"/admin/hotels/{hid}/photo", data={"photo": (io.BytesIO(b"<?php evil ?>"), "x.php")}, content_type="multipart/form-data")
check(data.get_hotel(hid)["img"] == img1, "fichier qui n'est pas une image refusé")
fid = data.get_flights()[0]["id"]
c.post(f"/admin/flights/{fid}/photo", data={"photo_url": "https://example.com/vol.jpg"})
check(data.get_flight(fid)["img"] == "https://example.com/vol.jpg", "admin : photo de vol par lien")
c.post(f"/admin/flights/{fid}/photo", data={"remove": "1"})
c.post(f"/admin/hotels/{hid}/photo", data={"remove": "1"})
check(data.get_flight(fid)["img"] == "" and data.get_hotel(hid)["img"] == "" and not os.path.exists(os.path.join(appmod.UPLOAD_DIR, os.path.basename(img1))), "photos supprimées (fichier effacé du disque)")
db.hotels.update_one({"_id": __import__("bson").ObjectId(hid)}, {"$set": {"img": img0}})
stars0 = data.get_hotel(hid)["stars"]
c.post(f"/admin/hotels/{hid}/edit", data={"stars": "2" if stars0 != 2 else "3", "price": "", "description": "Description modifiée"})
check(data.get_hotel(hid)["stars"] != stars0 and data.get_hotel(hid)["description"] == "Description modifiée", "admin : modification des étoiles et de la description")
db.hotels.update_one({"_id": __import__("bson").ObjectId(hid)}, {"$set": {"stars": stars0, "description": hotel["description"]}})
st = data.get_stats()
check(st["confirmed"] >= 2 and "Paris" in st["popular"], "dashboard : agrégations $group")

# --- destinations tendance, sponsors / demandes, langues ---
tr = data.get_trending()
check(len(tr) == 5 and all(t["img"] and t["flag"] for t in tr), "destinations tendance : 5 villes avec photo et drapeau")
anon = app.test_client()
r = anon.get("/contact-dev?type=sponsor")
check(r.status_code == 302 and "/login" in r.headers["Location"], "formulaire des développeurs : connexion obligatoire")
r = anon.post("/contact-dev", data={"type": "site", "name": "Anonyme", "email": "anon@test.ma", "message": "Demande sans compte."})
check(r.status_code == 302 and db.demandes.count_documents({"email": "anon@test.ma"}) == 0, "demande sans connexion refusée")
cl = app.test_client()
cl.post("/login", data={"email": "sara@example.com", "password": "sara123"})
r = cl.post("/contact-dev", data={"type": "sponsor", "offre": "", "name": "A", "message": "court"})
check(r.status_code == 200 and db.demandes.count_documents({"name": "A"}) == 0, "demande invalide refusée (rien enregistré)")
r = cl.post("/contact-dev", data={"type": "sponsor", "offre": "or", "name": "Test Sponsor", "email": "pirate@test.ma",
                                  "company": "Test SARL", "message": "Nous voulons être sponsor Or du site."})
dem = db.demandes.find_one({"name": "Test Sponsor"})
check(dem and dem["email"] == "sara@example.com" and dem["user_email"] == "sara@example.com", "demande liée au compte connecté (email imposé)")
check(r.status_code == 302 and dem and dem["status"] == "Nouvelle" and dem["offre"] == "or", "demande de sponsoring enregistrée")
r = cl.post("/contact-dev", data={"type": "site", "name": "Robot", "message": "spam spam spam", "website": "x"})
check(db.demandes.count_documents({"name": "Robot"}) == 0, "champ piège anti-robot : demande refusée")
check(c.get("/admin/demandes").status_code == 200 and data.set_demande_status(str(dem["_id"]), "Traitée"), "admin : demandes listées et statut modifié")
check(not data.set_demande_status(str(dem["_id"]), "Bidon"), "statut de demande invalide refusé")
db.demandes.delete_many({"name": {"$in": ["Test Sponsor", "Robot", "A", "Anonyme"]}})
db.notifications.delete_many({"message": {"$regex": "Test Sponsor"}})
# --- position d'un hôtel choisie sur la carte de l'admin ---
hid2 = data.add_hotel("Test Carte Admin", "Paris", 3, 400, 5, "test", lat="48.8584", lng="2.2945")
doc2 = db.hotels.find_one({"_id": hid2})
check(doc2 and doc2["location"]["coordinates"] == [2.2945, 48.8584], "admin : position de l'hôtel enregistrée (GeoJSON)")
near2 = [d["_id"] for d in db.hotels.aggregate([{"$geoNear": {"near": {"type": "Point", "coordinates": [2.2945, 48.8584]},
                                                             "distanceField": "d", "maxDistance": 50}}])]
check(hid2 in near2, "nouvel hôtel trouvé par $geoNear (carte et « près de moi »)")
data.update_hotel(str(hid2), 3, 0, "test", lat="48.86", lng="2.35")
check(db.hotels.find_one({"_id": hid2})["location"]["coordinates"] == [2.35, 48.86], "admin : repère déplacé, position mise à jour")
check(data.geo_fields("abc", "1") is None and data.geo_fields(95, 0) is None, "position invalide ignorée")
db.hotels.delete_one({"_id": hid2})
anon.get("/langue/ar")
r = anon.get("/")
page = r.get_data(as_text=True)
check('dir="rtl"' in page and "الفنادق" in page and "bootstrap.rtl" in page, "langue arabe : page traduite et en droite-à-gauche")
anon.get("/langue/en")
check("Trending destinations" in anon.get("/").get_data(as_text=True), "langue anglaise : page traduite")
anon.get("/langue/fr")
print(f"\n{ok} vérifications réussies.")
