"""Remplit MongoDB avec les données Kaggle : collections, validation de schéma, index.
   Usage :  python seed.py        (efface et recrée la base travel_booking)
Sources (voir data/ et prepare_data.py) :
   - hotels, reviews, destinations : "515K Hotel Reviews Data in Europe" (Booking.com)
   - flights : "Flight Price Prediction" (EaseMyTrip)
Mots de passe de démonstration (hachés dans la base) :
   sara@example.com / sara123 · omar@example.com / omar123 · admin@travel.ma / admin123
"""
import json
import os
from bson import ObjectId
from werkzeug.security import generate_password_hash

import photos
import seed_data as S
from db import db, MONGO_DB

HERE = os.path.dirname(os.path.abspath(__file__))
PASSWORDS = {"sara@example.com": "sara123", "omar@example.com": "omar123", "admin@travel.ma": "admin123"}


def load(name):
    with open(os.path.join(HERE, "data", name + ".json"), encoding="utf-8") as f:
        return json.load(f)


for name in ("users", "destinations", "hotels", "reviews", "flights", "bookings", "payments", "counters"):
    db.drop_collection(name)

# --- Validation de schéma (JSON Schema), comme la question 18 du TP -----------
db.create_collection("bookings", validator={"$jsonSchema": {
    "bsonType": "object",
    "required": ["number", "userId", "kind", "serviceId", "qty", "amount", "status", "created"],
    "properties": {
        "kind": {"enum": ["hotel", "flight"]},
        "qty": {"bsonType": "int", "minimum": 1},
        "amount": {"bsonType": ["int", "long", "double"], "minimum": 0},
        "status": {"enum": ["En attente", "Confirmée", "Annulée"]}}}})
db.create_collection("hotels", validator={"$jsonSchema": {
    "bsonType": "object", "required": ["name", "city", "stars", "rooms"],
    "properties": {"stars": {"bsonType": "int", "minimum": 1, "maximum": 5},
                   "rooms": {"bsonType": "array", "items": {"bsonType": "object", "required": ["type", "price", "stock"],
                             "properties": {"price": {"bsonType": ["int", "long", "double"], "minimum": 0},
                                            "stock": {"bsonType": "int", "minimum": 0}}}}}}})

# --- Index sur les recherches fréquentes ---------------------------------------
db.users.create_index("email", unique=True)
db.hotels.create_index([("city", 1), ("stars", -1)])
db.hotels.create_index("rooms.price")
db.hotels.create_index("name")
db.hotels.create_index([("avg_score", -1)])
db.reviews.create_index([("hotelId", 1), ("date", -1)])
db.flights.create_index([("from", 1), ("to", 1), ("date", 1)])
db.flights.create_index("price")
db.bookings.create_index([("user_email", 1), ("number", -1)])
db.bookings.create_index([("status", 1), ("created", -1)])
db.payments.create_index("bookingId")

# --- Données Kaggle ---------------------------------------------------------------
user_ids = {}
for u in S.USERS:
    _id = ObjectId(); user_ids[u["email"]] = _id
    db.users.insert_one(dict(u, _id=_id, password_hash=generate_password_hash(PASSWORDS[u["email"]])))

dest_ids = {d["city"]: db.destinations.insert_one(dict(d, img=photos.destination_photo(d["city"]))).inserted_id
            for d in load("destinations")}

hotels = load("hotels")
for h in hotels:
    h["destinationId"] = dest_ids.get(h["city"])
    h["img"] = photos.hotel_photo(h["name"], h["stars"])
res = db.hotels.insert_many(hotels)
hotel_by_name = {h["name"]: hid for h, hid in zip(hotels, res.inserted_ids)}

reviews = load("reviews")
for r in reviews:
    r["hotelId"] = hotel_by_name[r["hotel_name"]]
db.reviews.insert_many(reviews)

flights = load("flights")
for f in flights:
    f["img"] = photos.flight_photo(f)
db.flights.insert_many(flights)

# --- Réservations de démonstration (construites à partir des vraies données) -------
h1 = db.hotels.find_one({"city": "Paris", "stars": 5}, sort=[("avg_score", -1)])
h2 = db.hotels.find_one({"city": "Barcelona", "stars": 4}, sort=[("avg_score", -1)])
f1 = db.flights.find_one({"from": "Delhi", "to": "Mumbai", "class": "Economy", "seats": {"$gt": 5}}, sort=[("date", 1)])
f2 = db.flights.find_one({"from": "Bangalore", "to": "Chennai", "class": "Economy", "seats": {"$gt": 5}}, sort=[("date", 1)])
dbl = lambda h: next(r for r in h["rooms"] if r["type"] == "Double")

demo = [
    ("sara@example.com", "Sara El Amrani", "hotel", h1, f"{h1['name']}", h1["city"], "Double", 1, "2026-10-10", "2026-10-12", dbl(h1)["price"], 2, "Confirmée", "2026-10-02"),
    ("omar@example.com", "Omar Benali", "flight", f1, f"{f1['from']} → {f1['to']}", f1["to"], f1["class"], 1, f1["date"], "", f1["price"], 1, "Confirmée", "2026-11-01"),
    ("sara@example.com", "Sara El Amrani", "flight", f2, f"{f2['from']} → {f2['to']}", f2["to"], f2["class"], 2, f2["date"], "", f2["price"], 1, "Annulée", "2026-11-03"),
    ("omar@example.com", "Omar Benali", "hotel", h2, f"{h2['name']}", h2["city"], "Double", 1, "2026-12-01", "2026-12-03", dbl(h2)["price"], 2, "En attente", "2026-11-28"),
]
booking_ids = {}
for n, (email, uname, kind, svc, label, city, detail, qty, d1, d2, unit, mult, status, created) in enumerate(demo, 1):
    booking_ids[n] = db.bookings.insert_one({
        "number": n, "userId": user_ids[email], "user_email": email, "user_name": uname, "kind": kind, "serviceId": svc["_id"],
        "label": label, "city": city, "detail": detail, "qty": qty, "date_from": d1, "date_to": d2, "unit_price": unit,
        "amount": unit * qty * mult, "status": status, "created": created, "stock_restored": status == "Annulée"}).inserted_id
for n, bn in enumerate((1, 2), 1):
    b = db.bookings.find_one({"_id": booking_ids[bn]})
    db.payments.insert_one({"number": n, "bookingId": b["_id"], "booking_number": bn, "amount": b["amount"],
                            "method": "Carte (simulée)", "result": "Succès", "date": b["created"]})
db.counters.insert_one({"_id": "bookings", "seq": len(demo)})
db.counters.insert_one({"_id": "payments", "seq": 2})

print(f"Base '{MONGO_DB}' prête (données Kaggle) :")
for name in ("users", "destinations", "hotels", "reviews", "flights", "bookings", "payments"):
    print(f"  {name:13} {db[name].count_documents({})} documents")
