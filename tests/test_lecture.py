"""Tests de la lecture de photo : faux modèle, aucune clé, aucun réseau."""
import json

from app.domain.lecture import Lecture, controler
from app.services.lecture import lecteur_gemini, lire_avec


def reponse(**champs):
    return lambda image, mime: json.dumps({"lisible": True, "confiance": "haute", **champs})


def test_lecture_nette():
    lec = lire_avec(reponse(valeur=0.62, unite="g/L"), b"x")
    assert lec.lisible and lec.valeur == 0.62 and lec.unite == "g/L"


def test_lisible_false_devient_illisible_sans_valeur():
    lec = lire_avec(reponse(lisible=False, valeur=1.2, probleme="reflet"), b"x")
    assert lec.lisible is False and lec.valeur is None and lec.probleme == "reflet"


def test_ni_valeur_ni_lo_hi_est_illisible():
    assert lire_avec(reponse(unite="g/L"), b"x").lisible is False


def test_lo_hi_garde_sans_valeur():
    lec = lire_avec(reponse(hors_plage="LO", unite="mg/dL"), b"x")
    assert lec.lisible and lec.hors_plage == "LO" and lec.valeur is None


def test_valeur_et_lo_ensemble_contradictoire():
    assert controler(Lecture(lisible=True, valeur=0.5, hors_plage="LO")).lisible is False


def test_json_invalide_ou_unite_inconnue_est_illisible():
    assert lire_avec(lambda i, m: "pas du json", b"x").lisible is False
    assert lire_avec(reponse(valeur=1.0, unite="kg"), b"x").lisible is False


def test_panne_du_modele_est_illisible():
    def panne(image, mime):
        raise TimeoutError("réseau")
    assert lire_avec(panne, b"x").lisible is False


def test_sans_cle_tout_est_illisible():
    assert lecteur_gemini(None, "modele")(b"x", "image/jpeg").lisible is False