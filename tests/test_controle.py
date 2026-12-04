from datetime import date, datetime

from app.domain.controle import (
    CODES_QUESTIONS,
    QUESTIONS,
    REPONSES,
    TEXTE_QUESTIONNAIRE,
    evolution,
    grille_cycle,
    malaises_entre_controles,
    observance,
    reponses_lisibles,
)
from app.domain.plan import COLONNES, Prise, cle_prise
from tests.helpers import CONTROLE, PRECEDENT, cycle_complet, mesure, plan_demo


def plan_metformine(**kw):
    return plan_demo(prises=[Prise("comprime_matin", "Metformine", ["08:00"])], **kw)


# --- Tableau du contrôle -------------------------------------------------------------------------------------
def test_grille_du_controle_remplie_et_valeurs_basses():
    p = plan_demo()
    mesures = cycle_complet(CONTROLE)
    mesures[0]["mg"] = 62
    g = grille_cycle(p, mesures, CONTROLE)
    assert g["remplies"] == 15 and g["attendues"] == 15
    assert g["jours"][0]["cases"]["a_jeun"]["bas"] is True and g["jours"][0]["cases"]["a_jeun"]["g_l"] == 0.62


def test_grille_structure_et_seuil_de_la_valeur_basse():
    g = grille_cycle(plan_demo(), [mesure(1, datetime(2026, 12, 7, 7, 0), 69, "a_jeun"),
                                   mesure(2, datetime(2026, 12, 7, 12, 0), 70, "avant_repas", "dejeuner")], CONTROLE)
    assert [c for c, _ in g["colonnes"]] == list(COLONNES) and g["controle"] == "2026-12-10"
    assert [j["date"] for j in g["jours"]] == ["2026-12-07", "2026-12-08", "2026-12-09"]
    cases = g["jours"][0]["cases"]
    assert cases["a_jeun"]["bas"] is True and cases["avant_dejeuner"]["bas"] is False
    assert cases["avant_dejeuner"]["heure"] == "12:00" and g["remplies"] == 2


def test_grille_garde_la_derniere_mesure_d_une_case_et_ignore_le_hors_tableau():
    mesures = [mesure(1, datetime(2026, 12, 7, 7, 0), 100, "a_jeun"), mesure(2, datetime(2026, 12, 7, 8, 0), 120, "a_jeun"),
               mesure(3, datetime(2026, 12, 7, 3, 0), 90, "nuit"),                  # pas de colonne pour la nuit
               mesure(4, datetime(2026, 12, 5, 7, 0), 110, "a_jeun")]               # hors des jours du cycle
    g = grille_cycle(plan_demo(), mesures, CONTROLE)
    case = g["jours"][0]["cases"]["a_jeun"]
    assert (case["id"], case["g_l"], case["heure"]) == ("m2", 1.2, "08:00") and g["remplies"] == 1


def test_grille_marque_les_valeurs_recopiees_du_papier():
    papier = mesure(1, datetime(2026, 12, 8, 7, 0), 110, "a_jeun")
    papier["source_heure"] = "feuille"
    g = grille_cycle(plan_demo(), [papier, mesure(2, datetime(2026, 12, 9, 7, 0), 110, "a_jeun")], CONTROLE)
    assert g["jours"][1]["cases"]["a_jeun"]["papier"] is True and g["jours"][2]["cases"]["a_jeun"]["papier"] is False


def test_grille_sans_controle():
    g = grille_cycle(plan_demo(), [], None)
    assert g["controle"] is None and g["jours"] == [] and g["attendues"] == 0


# --- Évolution depuis le contrôle précédent ----------------------------------------------------------------
def test_evolution_par_moment_avec_sources():
    p = plan_demo()
    mesures = cycle_complet(PRECEDENT, mg=180) + cycle_complet(CONTROLE, mg=140, debut=100)
    ev = evolution(p, mesures, date(2026, 12, 9))
    assert ev["comparable"] and (ev["precedent"], ev["actuel"]) == ("2026-09-10", "2026-12-10") and len(ev["lignes"]) == 5
    a_jeun = next(x for x in ev["lignes"] if x["colonne"] == "a_jeun")
    assert (a_jeun["avant_g_l"], a_jeun["maintenant_g_l"], a_jeun["nb_avant"], a_jeun["nb_maintenant"]) == (1.8, 1.4, 3, 3)
    assert len(a_jeun["ids"]) == 6


def test_evolution_sans_controle_precedent_ou_a_venir():
    attendu = "Pas encore de contrôle précédent à comparer."
    sans_precedent = evolution(plan_demo(controles=[CONTROLE]), [], date(2026, 12, 9))
    assert sans_precedent == {"comparable": False, "texte": attendu, "lignes": []}
    assert evolution(plan_demo(controles=[PRECEDENT]), [], date(2026, 12, 9))["texte"] == attendu


def test_evolution_ne_compare_que_les_moments_mesures_aux_deux_cycles():
    mesures = [mesure(1, datetime(2026, 9, 8, 7, 0), 160, "a_jeun"),
               mesure(2, datetime(2026, 12, 8, 7, 0), 120, "a_jeun"),
               mesure(3, datetime(2026, 12, 5, 7, 0), 300, "a_jeun")]               # hors des jours du cycle : ignorée
    ev = evolution(plan_demo(), mesures, date(2026, 12, 9))
    assert len(ev["lignes"]) == 1 and ev["lignes"][0]["colonne"] == "a_jeun"
    assert (ev["lignes"][0]["avant_g_l"], ev["lignes"][0]["maintenant_g_l"]) == (1.6, 1.2)
    assert ev["lignes"][0]["ids"] == ["m1", "m2"]
    seul = evolution(plan_demo(), cycle_complet(CONTROLE), date(2026, 12, 9))
    assert seul["comparable"] is False and seul["lignes"] == []
    assert seul["texte"] == "Aucun moment mesuré lors des deux cycles : pas de comparaison."


# --- Malaises entre deux contrôles -------------------------------------------------------------------------
def test_malaises_entre_deux_controles():
    p = plan_demo()
    mesures = [mesure(1, datetime(2026, 10, 3, 13), 64, "avant_repas"),
               mesure(2, datetime(2026, 10, 9, 11), 150, "autre", contexte=["tremblements_sueurs"], symptomes=True),
               mesure(3, datetime(2026, 11, 2, 8), 130, "a_jeun"),
               mesure(4, datetime(2026, 8, 1, 8), 60, "a_jeun")]                    # avant le contrôle précédent
    mal = malaises_entre_controles(p, mesures, date(2026, 12, 9))
    assert [x["id"] for x in mal] == ["m1", "m2"]
    assert mal[0]["raisons"] == ["valeur basse"] and "signes signalés" in mal[1]["raisons"]


def test_malaises_raisons_malade_et_aide_d_un_tiers():
    m = mesure(1, datetime(2026, 11, 5, 9, 0), 120, "a_jeun", contexte=["malade", "aide_tierce"])
    assert malaises_entre_controles(plan_demo(), [m], date(2026, 12, 9)) == [
        {"id": "m1", "date": "05/11 09:00", "g_l": 1.2, "raisons": ["malade", "aide d'un tiers"], "par_proche": False}]


def test_malaises_bornes_de_la_fenetre():
    jours = ((9, 9), (9, 10), (12, 10), (12, 11))                                   # veille du précédent, précédent, contrôle, lendemain
    mesures = [mesure(i, datetime(2026, mois, jour, 8, 0), 60, "a_jeun") for i, (mois, jour) in enumerate(jours, start=1)]
    assert [x["id"] for x in malaises_entre_controles(plan_demo(), mesures, date(2026, 12, 9))] == ["m2", "m3"]


def test_malaises_sans_controle_precedent_regardent_90_jours_en_arriere():
    mesures = [mesure(1, datetime(2026, 9, 1, 8, 0), 60, "a_jeun"), mesure(2, datetime(2026, 10, 1, 8, 0), 60, "a_jeun")]
    mal = malaises_entre_controles(plan_demo(controles=[CONTROLE]), mesures, date(2026, 12, 9))
    assert [x["id"] for x in mal] == ["m2"]


# --- Prises déclarées ------------------------------------------------------------------------------------------
FAITES = {cle_prise("comprime_matin", date(2026, 12, d), "08:00"): "pris" for d in (2, 3, 5)}


def test_observance_declaree_depuis_le_controle_precedent():
    p = plan_metformine(controles=[date(2026, 12, 1), CONTROLE])
    o = observance(p, FAITES, date(2026, 12, 5), datetime(2026, 12, 5, 12))
    assert (o[0]["prevues"], o[0]["declarees_prises"], o[0]["non_confirmees"]) == (5, 3, 2)
    assert o[0]["dernieres_non_confirmees"] == ["01/12 08:00", "04/12 08:00"]


def test_observance_ne_compte_pas_une_prise_pas_encore_arrivee():
    p = plan_metformine(controles=[date(2026, 12, 1), CONTROLE])
    o = observance(p, FAITES, date(2026, 12, 5), datetime(2026, 12, 5, 7, 0))[0]
    assert (o["prevues"], o["declarees_prises"], o["non_confirmees"]) == (4, 2, 2)
    sans_heure = observance(p, FAITES, date(2026, 12, 5))[0]                        # sans heure : toute la journée compte
    assert (sans_heure["prevues"], sans_heure["declarees_prises"]) == (5, 3)


def test_observance_garde_les_cinq_dernieres_non_confirmees_et_la_date_de_depart():
    p = plan_metformine(controles=[date(2026, 11, 20), CONTROLE])
    o = observance(p, {}, date(2026, 12, 9), datetime(2026, 12, 9, 12, 0))[0]
    assert (o["prevues"], o["non_confirmees"], o["depuis"]) == (20, 20, "2026-11-20")
    assert o["dernieres_non_confirmees"] == ["05/12 08:00", "06/12 08:00", "07/12 08:00", "08/12 08:00", "09/12 08:00"]
    tard = plan_metformine(controles=[date(2026, 12, 1), CONTROLE], depuis=date(2026, 12, 3))
    assert observance(tard, {}, date(2026, 12, 9), datetime(2026, 12, 9, 12, 0))[0]["depuis"] == "2026-12-03"


def test_observance_avant_le_debut_du_plan_ne_compte_rien():
    p = plan_metformine(depuis=date(2026, 12, 8))
    o = observance(p, {}, date(2026, 12, 5), datetime(2026, 12, 5, 12, 0))[0]
    assert (o["prevues"], o["non_confirmees"], o["dernieres_non_confirmees"]) == (0, 0, [])


def test_observance_sans_prise_dans_le_plan():
    assert observance(plan_demo(prises=[]), {}, date(2026, 12, 5)) == []


# --- Questions d'avant contrôle --------------------------------------------------------------------------------
def test_reponses_lisibles_oui_d_abord_et_codes_inconnus_ignores():
    r = reponses_lisibles({"pieds": "non", "vue": "oui", "oublis": "ne_sait_pas", "inconnu": "oui"})
    assert [x["code"] for x in r] == ["vue", "oublis", "pieds"]
    assert r[0] == {"code": "vue", "libelle": "Baisse de la vue ou vue floue", "reponse": "oui"}


def test_questions_du_controle():
    assert len(CODES_QUESTIONS) == len(set(CODES_QUESTIONS)) == len(QUESTIONS) == 10
    assert REPONSES == ("oui", "non", "ne_sait_pas")
    assert all(texte.endswith("?") and libelle for _, texte, libelle in QUESTIONS)
    assert "SAMU (190)" in TEXTE_QUESTIONNAIRE
