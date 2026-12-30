"""Connexion MongoDB (PyMongo). Réglable par variables d'environnement :
   MONGO_URI (défaut : mongodb://localhost:27017)  et  MONGO_DB (défaut : travel_booking)
"""
import os
from pymongo import MongoClient

MONGO_URI = os.environ.get("MONGO_URI", "mongodb://localhost:27017")
MONGO_DB = os.environ.get("MONGO_DB", "travel_booking")

client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=3000)
db = client[MONGO_DB]


def ping():
    """Lève une exception si MongoDB n'est pas joignable."""
    client.admin.command("ping")
