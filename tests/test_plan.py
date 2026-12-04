import json
from datetime import date, datetime, timedelta

from app.domain.plan import (
    Plan,
    Prise,
    cle_prise,
    colonne_de,
    heures_cycle,
    jours_du_cycle,
    lire_cle_prise,
    rappels_du_jour,
    repas_probable,
    verifier,
)
from tests.helpers import CONTROLE, PRECEDENT, mesure, plan_demo


def test_cycle_trois_jours_avant_le_controle_et_heures():
    p = plan_demo()
    assert jours_du_cycle(p, CONTROLE) == [date(2026, 12, 7), date(2026, 12, 8), date(2026, 12, 9)]
    assert heures_cycle(p) == {"a_jeun": "07:00", "avant_dejeuner": "12:30", "apres_dejeuner": "15:00",
                               "avant_diner": "19:30", "apres_diner": "22:00"}


def test_heures_cycle_passe_minuit():
    h = heures_cycle(plan_demo(diner="23:00"))
    assert (h["avant_diner"], h["apres_diner"]) == ("22:30", "01:00")


def test_prochain_et_precedent_controle():
    p = plan_demo()
    assert p.prochain_controle(CONTROLE) == CONTROLE                    # le jour même compte
    assert p.prochain_controle(date(2026, 9, 11)) == CONTROLE
    assert p.prochain_controle(date(2026, 12, 11)) is None
    assert p.controle_precedent(CONTROLE) == PRECEDENT
    assert p.controle_precedent(PRECEDENT) is None


def test_plan_aller_retour_dict_et_json():
    p = plan_demo()
    assert Plan.depuis_dict(json.loads(json.dumps(p.en_dict()))) == p   # ce qui est stocké se relit à l'identique


def test_colonne_repas_explicite_ou_deduit_de_l_heure():
    assert colonne_de(mesure(1, datetime(2026, 12, 7, 13, 0), 120, "avant_repas", "diner")) == "avant_diner"   # le patient a précisé
    assert colonne_de(mesure(2, datetime(2026, 12, 7, 15, 0), 120, "apres_repas")) == "apres_dejeuner"         # déduit (avant 17 h)
    assert colonne_de(mesure(3, datetime(2026, 12, 7, 3, 0), 120, "nuit")) is None
    assert colonne_de(mesure(4, datetime(2026, 12, 7, 7, 0), 120, "a_jeun")) == "a_jeun"
    assert colonne_de(mesure(5, datetime(2026, 12, 7, 8, 0), 120, "avant_repas")) is None    # avant le petit-déjeuner : hors tableau


def test_repas_probable_aux_limites():
    def h(x):
        return repas_probable(datetime(2026, 12, 7, x, 0))
    assert [h(10), h(11), h(16), h(17)] == ["petit_dejeuner", "dejeuner", "dejeuner", "diner"]


def test_plan_mal_forme_refuse_mais_contenu_medical_jamais_juge():
    assert verifier(plan_demo(prises=[Prise("a", "X", ["25:00"])]))
    assert verifier(plan_demo(prises=[Prise("a", "X", ["08:00"]), Prise("a", "Y", ["09:00"])]))
    assert verifier(plan_demo(prises=[Prise("ok", "N'importe quel nom", ["08:00"], "2 comprimés")])) == []


def test_verifier_signale_chaque_defaut():
    def erreurs(**kw):
        return " | ".join(verifier(plan_demo(**kw)))
    assert "Heures invalides" in erreurs(prises=[Prise("a", "X", [])])
    assert "Code de prise invalide" in erreurs(prises=[Prise("Bad Code", "X", ["08:00"])])
    assert "Heure de repas invalide" in erreurs(dejeuner="1pm")
    assert "dure de 1 à 7 jours" in erreurs(jours_cycle=0) and "dure de 1 à 7 jours" in erreurs(jours_cycle=8)
    assert "Rythme de mesures inconnu" in erreurs(rythme_mesures="hebdo")
    assert "Valeur Ramadan inconnue" in erreurs(ramadan="peut_etre")
    assert erreurs() == ""


def test_rappels_un_jour_du_cycle():
    p = plan_demo()
    jour = date(2026, 12, 8)
    mesures = [mesure(1, datetime(2026, 12, 8, 7, 5), 140, "a_jeun")]
    faites = {cle_prise("comprime_matin", jour, "08:00"): "pris"}
    r = rappels_du_jour(p, jour, mesures, faites, maintenant=datetime(2026, 12, 8, 23, 0))
    types = [x["type"] for x in r]
    assert types.count("mesure") == 5 and types.count("prise") == 2
    assert [x["fait"] for x in r if x["type"] == "mesure" and x["colonne"] == "a_jeun"] == [True]
    insuline = next(x for x in r if x["titre"] == "Insuline lente")
    assert insuline["en_retard"] and "recopiée, non vérifiée par le médecin" in insuline["texte"]
    assert all("dose" not in x["texte"].lower() or "aucune" in x["texte"].lower() for x in r)
    assert [x["heure"] for x in r] == sorted(x["heure"] for x in r)


def test_rappel_de_prise_en_retard_a_la_limite_du_delai():
    p = plan_demo()
    jour = date(2026, 11, 20)

    def insuline(h, m, faites=None):
        r = rappels_du_jour(p, jour, [], faites or {}, maintenant=datetime(2026, 11, 20, h, m))
        return next(x for x in r if x["titre"] == "Insuline lente")

    assert insuline(21, 59)["en_retard"] is False                       # délai de 60 min après 21:00
    assert insuline(22, 0)["en_retard"] is True
    pris = insuline(23, 0, {cle_prise("insuline_soir", jour, "21:00"): "pris"})
    assert pris["fait"] is True and pris["en_retard"] is False
    pas_encore = insuline(23, 0, {cle_prise("insuline_soir", jour, "21:00"): "pas_encore"})
    assert pas_encore["fait"] is False and pas_encore["en_retard"] is True


def test_aucun_rappel_avant_la_saisie_du_plan():
    assert rappels_du_jour(plan_demo(), date(2026, 8, 31), [], {}, maintenant=datetime(2026, 8, 31, 12)) == []


def test_rappels_controle_j7_veille_et_debut_du_cycle():
    p = plan_demo()
    suivi = [{"libelle": "Examen du fond d'œil", "statut": "a_prevoir"}]
    j7 = rappels_du_jour(p, CONTROLE - timedelta(days=7), [], {}, suivi, maintenant=datetime(2026, 12, 3, 9))
    assert any(x["type"] == "controle" and "fond d'œil" in x["texte"] for x in j7)
    veille_cycle = rappels_du_jour(p, date(2026, 12, 6), [], {}, (), maintenant=datetime(2026, 12, 6, 9))
    assert any(x["type"] == "info" and "Demain commencent vos 3 jours" in x["texte"] for x in veille_cycle)
    hors_cycle = rappels_du_jour(p, date(2026, 11, 20), [], {}, (), maintenant=datetime(2026, 11, 20, 9))
    assert {x["type"] for x in hors_cycle} == {"prise"}                 # hors cycle : pas de mesure imposée


def test_rappels_la_veille_et_le_jour_du_controle():
    p = plan_demo()

    def texte_controle(jour):
        r = rappels_du_jour(p, jour, [], {}, maintenant=datetime.combine(jour, datetime.min.time()))
        return next(x["texte"] for x in r if x["type"] == "controle")

    assert texte_controle(date(2026, 12, 9)).startswith("Demain : contrôle.")
    assert texte_controle(CONTROLE) == "Aujourd'hui : contrôle. Montrez votre rapport Shifa AI au médecin."


def test_cle_de_prise_verifiee_contre_le_plan():
    p = plan_demo()
    assert cle_prise("insuline_soir", date(2026, 12, 8), "21:00") == "prise:insuline_soir:2026-12-08:21:00"
    assert lire_cle_prise(p, "prise:insuline_soir:2026-12-08:21:00")[2] == "21:00"
    assert lire_cle_prise(p, "prise:insuline_soir:2026-12-08:09:00") is None     # heure absente du plan
    assert lire_cle_prise(p, "prise:inconnu:2026-12-08:21:00") is None
    assert lire_cle_prise(p, "prise:insuline_soir:2026-13-40:21:00") is None
    assert lire_cle_prise(p, None) is None
