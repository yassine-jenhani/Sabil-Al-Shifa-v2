"""Tests de l'API avec un FAUX modèle : aucune clé, aucun réseau."""
from datetime import datetime

from fastapi.testclient import TestClient

from app import repository as base
from app.config import TAILLE_MAX
from app.domain.lecture import Lecture
from app.main import creer_app
from app.domain.carnet_repond import Question
from app.repository.demo import semer

NOW = datetime(2026, 12, 1, 20, 0)


def client(lire=None, modele=None, modele_texte=None):
    db = base.connexion(":memory:")
    lire = lire or (lambda img, mime: Lecture(lisible=True, valeur=0.62, unite="g/L", confiance="haute"))
    app = creer_app(db, lire=lire, modele=modele, modele_texte=modele_texte, maintenant=lambda: NOW)
    return TestClient(app), db

def photo():
    return {"photo": ("lecteur.jpg", b"fake-bytes", "image/jpeg")}

def test_question_sans_modele_est_indisponible():
    c, db = client()
    pid = semer(db, NOW)
    assert c.post(f"/question/{pid}", json={"texte": "combien de valeurs basses ?"}).status_code == 503


def test_synthese_sans_modele_rend_les_faits_sans_texte():
    c, db = client()
    pid = semer(db, NOW)
    j = c.get(f"/synthese/{pid}").json()
    assert j["synthese"] is None and "faits" in j