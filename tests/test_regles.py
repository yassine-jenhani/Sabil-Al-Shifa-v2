from datetime import datetime, timedelta

from app.domain.regles import carnet, faits_periode, niveau_hypo, unite_a_utiliser, vers_mg_dl

NOW = datetime(2026, 12, 1, 20, 0)


def mk(i, jours_avant, h, mg, moment, **kw):
    d = (NOW - timedelta(days=jours_avant)).replace(hour=h, minute=0)
    return {"id": f"m{i}", "date": d, "mg": mg, "moment": moment, **kw}


def test_vers_mg_dl_convertit_les_trois_unites():
    assert vers_mg_dl(1.32, "g/L", None) == (132, False)
    assert vers_mg_dl(110, "mg/dL", None) == (110, False)
    assert vers_mg_dl(5.0, "mmol/L", None) == (90, False)


def test_vers_mg_dl_unite_lue_prime_sinon_profil():
    assert vers_mg_dl(0.62, None, "g/L") == (62, False)
    assert vers_mg_dl(110, "mg/dL", "g/L") == (110, False)       # l'unité lue prime sur le profil


def test_vers_mg_dl_valeurs_a_confirmer():
    assert vers_mg_dl(None, "g/L", None) == (None, True)          # pas de valeur
    assert vers_mg_dl(1.2, None, None) == (None, True)            # aucune unité connue
    assert vers_mg_dl(0.1, "g/L", None) == (10, True)             # trop bas : erreur probable
    assert vers_mg_dl(700, "mg/dL", None) == (700, True)          # trop haut : erreur probable


def test_unite_a_utiliser():
    assert unite_a_utiliser("g/L", "g/L") == ("g/L", False)
    assert unite_a_utiliser("mg/dL", "g/L") == ("mg/dL", True)    # le lecteur a changé d'unité : on demande
    assert unite_a_utiliser(None, "g/L") == ("g/L", False)
    assert unite_a_utiliser("g/L", None) == ("g/L", False)
    assert unite_a_utiliser(None, None) == (None, True)


def test_niveau_hypo():
    assert [niveau_hypo(x) for x in (20, 53, 54, 69, 70, 130)] == [2, 2, 1, 1, 0, 0]


def test_carnet_garde_la_derniere_valeur_et_ignore_l_ancien():
    m = [mk(1, 1, 7, 130, "a_jeun"), mk(2, 1, 8, 140, "a_jeun"),      # même moment, même jour : la dernière gagne
         mk(3, 1, 21, 180, "apres_repas"), mk(4, 20, 7, 99, "a_jeun")]   # 20 jours : hors période
    assert carnet(m, 14, NOW) == {"30/11": {"a_jeun": 1.4, "apres_repas": 1.8}}


def test_faits_periode():
    m = [mk(1, 1, 7, 100, "a_jeun"), mk(2, 2, 8, 60, "a_jeun"), mk(3, 1, 21, 180, "apres_repas")]
    f = faits_periode(m, 14, NOW)
    assert f["nb_mesures"] == 3
    assert f["par_moment"]["a_jeun"] == {"nb": 2, "moyenne_g_l": 0.8, "min_g_l": 0.6, "max_g_l": 1.0, "ids": ["m1", "m2"]}
    assert f["nb_hypos"] == 1
    assert f["hypos"] == [{"id": "m2", "date": "29/11 08:00", "valeur_g_l": 0.6, "niveau": 1, "contexte": []}]


def test_faits_periode_sans_mesure():
    f = faits_periode([], 14, NOW)
    assert (f["nb_mesures"], f["par_moment"], f["nb_hypos"]) == (0, {}, 0)
