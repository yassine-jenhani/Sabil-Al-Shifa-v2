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

def test_profil_inconnu_404():
    c, _ = client()
    assert c.get("/profil/999").status_code == 404
    assert c.put("/profil/999", json={"objectif": "strict"}).status_code == 404


def test_objectif_applique_les_bornes_du_medecin():
    c, db = client()
    pid = semer(db, NOW)
    j = c.put(f"/profil/{pid}", json={"objectif": "strict", "traitements": ["sulfamides", "insuline"]}).json()
    assert j["cible_a_jeun"] == [80, 120] and j["cible_apres_repas_max"] == 160
    assert j["traitements"] == ["insuline", "sulfamides"]
    assert c.get(f"/profil/{pid}").json()["objectif"] == "strict"


def test_bornes_explicites_priment_sur_l_objectif():
    c, db = client()
    pid = semer(db, NOW)
    j = c.put(f"/profil/{pid}", json={"objectif": "allege", "cible_max": 140}).json()
    assert j["cible_a_jeun"] == [80, 140] and j["cible_apres_repas_max"] == 200


def test_profil_refuse_les_valeurs_invalides():
    c, db = client()
    pid = semer(db, NOW)
    assert c.put(f"/profil/{pid}", json={"objectif": "inconnu"}).status_code == 422
    assert c.put(f"/profil/{pid}", json={"cible_min": 130, "cible_max": 100}).status_code == 422
    assert c.put(f"/profil/{pid}", json={"traitements": ["magie"]}).status_code == 422


def test_profil_personnalisation_selon_l_age():
    c, db = client()
    pid = semer(db, NOW)
    j = c.put(f"/profil/{pid}", json={"annee_naissance": NOW.year - 70}).json()
    assert j["personnalisation"]["affichage"] == "grand"


def test_suivi_enregistre_et_relit():
    c, db = client()
    pid = semer(db, NOW)
    assert c.put(f"/suivi/{pid}", json={"element": "hba1c"}).status_code == 200
    assert c.get(f"/suivi/{pid}").status_code == 200
    assert c.put(f"/suivi/{pid}", json={"element": "hba1c", "jour": "2999-01-01"}).status_code == 422
    assert c.get("/suivi/999").status_code == 404


def test_classer_medicaments_rend_les_inconnus():
    c, _ = client()
    j = c.post("/medicaments/classer", json={"noms": ["xyzzy"]}).json()
    assert "xyzzy" in j["inconnus"] and j["reconnus"] == []
    assert c.post("/medicaments/classer", json={"noms": []}).status_code == 422