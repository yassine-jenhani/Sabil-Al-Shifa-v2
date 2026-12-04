"""Tests de l'API avec un FAUX modèle : aucune clé, aucun réseau."""
from datetime import datetime

from fastapi.testclient import TestClient

from app import repository as base
from app.config import TAILLE_MAX
from app.domain.lecture import Lecture
from app.main import creer_app

NOW = datetime(2026, 12, 1, 20, 0)


def client(lire=None):
    db = base.connexion(":memory:")
    lire = lire or (lambda img, mime: Lecture(lisible=True, valeur=0.62, unite="g/L", confiance="haute"))
    return TestClient(creer_app(db, lire=lire, maintenant=lambda: NOW)), db


def photo():
    return {"photo": ("lecteur.jpg", b"fake-bytes", "image/jpeg")}