"""Transforme les CSV Kaggle en petits fichiers JSON prêts à importer (data/*.json).
Sources : 515K Hotel Reviews Data in Europe (Booking.com) et Flight Price Prediction (EaseMyTrip).
Le dataset hôtels n'a ni prix, ni étoiles, ni chambres : ces champs sont SIMULÉS (déterministes) et marqués 'simulated'."""
import hashlib, json, re, sys
import pandas as pd

HOTELS_CSV, FLIGHTS_CSV, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
CITY = {"France": "Paris", "Kingdom": "London", "Spain": "Barcelona", "Italy": "Milan", "Austria": "Vienna", "Netherlands": "Amsterdam"}
COUNTRY = {"Paris": "France", "London": "Royaume-Uni", "Barcelona": "Espagne", "Milan": "Italie", "Vienna": "Autriche", "Amsterdam": "Pays-Bas"}
BASE = {"Paris": 1.15, "London": 1.2, "Barcelona": 0.9, "Milan": 1.0, "Vienna": 0.9, "Amsterdam": 1.0}


def h(s, mod):  # nombre pseudo-aléatoire stable
    return int(hashlib.md5(s.encode()).hexdigest(), 16) % mod


df = pd.read_csv(HOTELS_CSV)
df["city"] = df.Hotel_Address.str.strip().str.split().str[-1].map(CITY)
df["Review_Date"] = pd.to_datetime(df.Review_Date, format="%m/%d/%Y")
g = df.groupby("Hotel_Name")
hotels, reviews = [], []
for name, sub in g:
    first = sub.iloc[0]
    score = float(first.Average_Score)
    stars = 5 if score >= 9.0 else 4 if score >= 8.3 else 3
    city = first.city
    amen = ["Wi-Fi"]
    for tag, label in (("Petit-déjeuner", 0), ("Climatisation", 1), ("Terrasse", 2)):
        if h(name + tag, 3) == 0 or tag == "Wi-Fi":
            amen.append(tag)
    base = int((350 + 350 * (stars - 3) + h(name, 300)) * BASE[city] * 10.5 / 10)  # prix simulé en MAD
    rooms = [{"type": "Simple", "price": int(base * 0.75), "stock": 2 + h(name + "s", 7)},
             {"type": "Double", "price": base, "stock": h(name + "d", 9)},
             {"type": "Suite", "price": int(base * 1.8), "stock": h(name + "u", 3)}]
    if stars == 3:
        rooms = rooms[:2]
    hotels.append({
        "name": name.strip(), "city": city, "country": COUNTRY[city], "stars": stars, "active": True, "img": "",
        "address": re.sub(r"\s+", " ", first.Hotel_Address.strip()),
        "avg_score": score, "review_count": int(first.Total_Number_of_Reviews),
        "lat": None if pd.isna(first.lat) else float(first.lat), "lng": None if pd.isna(first.lng) else float(first.lng),
        "description": f"Hôtel {stars}★ à {city}. Note moyenne {score}/10 sur {int(first.Total_Number_of_Reviews)} avis (Booking.com).",
        "amenities": amen, "rooms": rooms, "source": "kaggle:515k-hotel-reviews", "simulated": ["stars", "rooms", "amenities"]})
    recent = sub.sort_values("Review_Date", ascending=False).head(8)
    for _, r in recent.iterrows():
        reviews.append({"hotel_name": name.strip(), "city": city, "nationality": str(r.Reviewer_Nationality).strip(),
                        "score": float(r.Reviewer_Score), "date": r.Review_Date.strftime("%Y-%m-%d"),
                        "positive": str(r.Positive_Review).strip()[:400], "negative": str(r.Negative_Review).strip()[:400]})

f = pd.read_csv(FLIGHTS_CSV, index_col=0)
TIME = {"Early_Morning": "05:30", "Morning": "09:00", "Afternoon": "14:00", "Evening": "18:30", "Night": "22:30", "Late_Night": "01:00"}
INR_MAD = 0.11
STOPS = {"zero": 0, "one": 1, "two_or_more": 2}
flights = []
for (code, src, dst, cls), sub in f.groupby(["flight", "source_city", "destination_city", "class"]):
    r = sub.iloc[0]
    key = f"{code}{src}{dst}{cls}"
    dep = TIME[r.departure_time]
    mins = int(float(sub.duration.median()) * 60)
    hh, mm = map(int, dep.split(":"))
    arr_min = (hh * 60 + mm + mins) % 1440
    day = pd.Timestamp("2026-12-16") + pd.Timedelta(days=h(key, 60))
    flights.append({"from": src, "to": dst, "date": day.strftime("%Y-%m-%d"), "departure": dep,
                    "arrival": f"{arr_min // 60:02d}:{arr_min % 60:02d}", "price": int(sub.price.median() * INR_MAD),
                    "price_inr": int(sub.price.median()), "seats": 0 if h(key + "z", 8) == 0 else 5 + h(key + "s", 30),
                    "active": True, "airline": r.airline.replace("_", " "), "flight": code, "class": cls,
                    "stops": STOPS[r.stops], "duration_h": round(float(sub.duration.median()), 2),
                    "source": "kaggle:flight-price-prediction", "simulated": ["date", "seats", "departure", "arrival"]})

dest = [{"city": c, "country": COUNTRY[c], "active": True, "img": "",
         "description": f"{(df.city == c).groupby(df.Hotel_Name).first().sum()} hôtels à {c}."} for c in COUNTRY]
for name, obj in (("hotels", hotels), ("reviews", reviews), ("flights", flights), ("destinations", dest)):
    with open(f"{OUT}/{name}.json", "w", encoding="utf-8") as fp:
        json.dump(obj, fp, ensure_ascii=False, separators=(",", ":"))
    print(name, len(obj))
