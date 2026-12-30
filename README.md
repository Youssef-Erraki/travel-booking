# ✈️ Travel Booking

Application web de réservation d'hôtels et de vols, construite avec **Flask** et **MongoDB**.
Projet NoSQL réalisé en binôme à l'EMSI Rabat (4IIR, 2026-2027).

> *Hotel and flight booking web app built with Flask and MongoDB: geospatial search, simulated payment, PDF invoices, 4 languages and a full admin area.*

![Page d'accueil](docs/captures/accueil.jpg)

## Fonctionnalités

**Voyageur**
- Recherche d'hôtels et de vols avec filtres, tri et pagination
- Carte interactive, hôtels « près de moi » et itinéraire Google Maps
- Réservation avec contrôle du stock et paiement simulé
- Facture PDF et billet vérifiable par QR code signé
- Notes (une par client), commentaires et notifications
- 3 devises (MAD, EUR, USD) et 4 langues (français, anglais, espagnol, arabe de droite à gauche)

**Administration**
- Tableau de bord, gestion des hôtels, vols, destinations, réservations et clients
- Photos, et position d'un hôtel choisie sur une carte
- Taux de change et demandes de contact

| Recherche | Fiche d'un hôtel |
|---|---|
| ![Recherche](docs/captures/hotels.jpg) | ![Hôtel](docs/captures/detail.jpg) |
| **Destinations tendance** | **Version arabe** |
| ![Tendances](docs/captures/tendances.jpg) | ![Arabe](docs/captures/arabe.jpg) |
| **Tableau de bord** | |
| ![Dashboard](docs/captures/dashboard.jpg) | |

## MongoDB dans le projet

| Besoin | Solution |
|---|---|
| Chambres toujours lues avec l'hôtel | documents imbriqués |
| Hôtels les plus proches | point GeoJSON, index `2dsphere`, `$geoNear` |
| Pas de surréservation | `$inc` conditionnel et atomique sur le stock |
| Une seule note par client | index unique partiel |
| Tendances et tableau de bord | agrégations `$group` |
| Note moyenne à jour | update avec pipeline d'agrégation |

```mermaid
flowchart LR
  A[Navigateur<br/>Bootstrap, Leaflet] -->|HTTP| B[Flask<br/>app.py]
  B --> C[Couche données<br/>data.py]
  C -->|PyMongo| D[(MongoDB)]
```

## Installation

Prérequis : Python 3 et MongoDB en local (port 27017).

**Windows :** double-clic sur `setup.bat`, puis sur `run.bat`.

**Autres systèmes :**

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python seed.py     # attention : efface et recrée la base travel_booking
python app.py
```

Le site s'ouvre sur http://127.0.0.1:5000

| Variable (facultative) | Rôle |
|---|---|
| `MONGO_URI`, `MONGO_DB` | connexion à MongoDB |
| `SECRET_KEY` | clé des sessions et des billets signés (aléatoire à chaque démarrage si absente) |
| `FLASK_DEBUG=1` | mode développement |

**Comptes de démonstration**, créés en local par `seed.py` : `sara@example.com` / `sara123` (voyageur) et `admin@travel.ma` / `admin123` (administrateur). À changer avant toute mise en ligne.

**Tests**, avec MongoDB lancé et la base créée : `python smoke_test.py`

## Structure

```
app.py          routes, sessions et rôles
data.py         requêtes MongoDB et règles métier
i18n.py         traductions
seed.py         création de la base, validation de schéma, index
templates/      pages Jinja2
static/         CSS, JavaScript, images
docs/           captures et présentation
```

## Données

- Hôtels et avis : *515K Hotel Reviews Data in Europe* (Kaggle), 1 492 hôtels et une sélection de 100 avis
- Vols : *Flight Price Prediction* (Kaggle), 5 052 vols
- Prix, chambres, étoiles et stocks des hôtels sont **simulés**, tout comme le paiement
- Photos : Unsplash et Wikimedia Commons. Cartes : OpenStreetMap

## Auteurs

**Youssef Erraki** ([@Youssef-Erraki](https://github.com/Youssef-Erraki)) et **Abderrahmane Frikicha**
