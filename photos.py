"""Photos par défaut des hôtels, vols et destinations (images libres de droits d'Unsplash).

Chaque élément reçoit toujours la MÊME photo (choisie avec un hash de son nom) :
  - hôtels      : selon les étoiles (luxe pour 5★, plus simple pour 3★ et moins, mélange pour 4★)
  - vols        : photo d'avion / d'aéroport
  - destinations : photo de la ville
Utilisé par seed.py (à l'import) et apply_photos.py (pour compléter une base existante)."""
import hashlib

_U = "https://images.unsplash.com/photo-"


def _urls(*ids):
    return [f"{_U}{i}?w=600" for i in ids]


LUXE = _urls("1551882547-ff40c63fe5fa", "1582719508461-905c673771fd", "1520250497591-112f2f40a3f4",
             "1571896349842-33c89424de2d", "1542314831-068cd1dbfeeb", "1590490360182-c33d57733427",
             "1578683010236-d716f9a3f461")
SIMPLE = _urls("1564501049412-61c2a3083791", "1496417263034-38ec4f0b665a", "1566073771259-6a8506099945",
               "1455587734955-081b22074882", "1611892440504-42a792e24d32")
PLANES = _urls("1436491865332-7a61a109cc05", "1464037866556-6812c9d1c72e", "1540962351504-03099e0a754b",
               "1556388158-158ea5ccacbd")
CITIES = dict(zip(["paris", "london", "barcelona", "milan", "vienna", "amsterdam"],
                  _urls("1502602898657-3e91760cbb34", "1513635269975-59663e0ac1ad", "1583422409516-2895a77efded",
                        "1513581166391-887a96ddeafd", "1516550893923-42d28e5677af", "1534351590666-13e3e96b5017")))


def _h(text):
    return int(hashlib.md5(text.encode("utf-8")).hexdigest(), 16)


def hotel_photo(name, stars):
    pool = LUXE if stars >= 5 else SIMPLE if stars <= 3 else LUXE + SIMPLE
    return pool[_h(name) % len(pool)]


def flight_photo(flight):
    key = f"{flight.get('airline', '')}{flight.get('flight', '')}{flight.get('from', '')}{flight.get('to', '')}"
    return PLANES[_h(key) % len(PLANES)]


def destination_photo(city):
    return CITIES.get("".join(ch for ch in city.lower() if ch.isalpha()), "")
