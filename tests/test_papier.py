from datetime import date, datetime

from app.domain.papier import (
    CaseLue,
    FeuilleLue,
    MedicamentLu,
    OrdonnanceLue,
    date_future,
    date_passee,
    heures_par_colonne,
    interpreter_feuille,
    interpreter_ordonnance,
    valeur,
)
from app.domain.plan import Plan, Prise

AUJ = date(2026, 12, 2)


def une_case(valeur_ecrite, jour="01/12", colonne="a_jeun", lisible=True):
    return CaseLue(jour_ecrit=jour, colonne=colonne, valeur_ecrite=valeur_ecrite, lisible=lisible)


# --- Dates et valeurs écrites à la main -------------------------------------------------------------------------
def test_dates_ecrites_a_la_main():
    assert date_passee("30/11", AUJ) == date(2026, 11, 30)
    assert date_passee("le 5.12", AUJ) == date(2025, 12, 5)          # pas dans le futur : l'année d'avant
    assert date_passee("31/02", AUJ) is None and date_passee("", AUJ) is None
    assert date_future("10/03", AUJ) == date(2027, 3, 10) and date_future("03/12/2026", AUJ) == date(2026, 12, 3)


def test_dates_limites_et_annees_ecrites():
    assert date_passee("02/12", AUJ) == AUJ                          # le jour même compte
    assert date_passee("03/12", AUJ) == date(2025, 12, 3)
    assert date_passee("30/11/25", AUJ) == date(2025, 11, 30)        # année à deux chiffres
    assert date_passee("30/11/2027", AUJ) is None                    # année écrite dans le futur : refusée
    assert date_future("02/12", AUJ) == AUJ
    assert date_future("03/12/26", AUJ) == date(2026, 12, 3)
    assert date_future("01/12/2026", AUJ) is None                    # année écrite dans le passé : refusée
    assert date_future("31/02", AUJ) is None and date_future(None, AUJ) is None


def test_valeurs_ecrites():
    assert valeur("1,32") == 1.32 and valeur(" 145 ") == 145 and valeur("1,3x") is None and valeur("") is None
    assert valeur("0,5") == 0.5 and valeur("12.5") == 12.5
    assert valeur("1000") is None and valeur("1,234") is None and valeur(None) is None


# --- Feuille du médecin -----------------------------------------------------------------------------------------
def test_feuille_propositions_coches_et_raisons():
    f = FeuilleLue(lisible=True, unite_ecrite=None, cases=[
        CaseLue(jour_ecrit="30/11", colonne="a_jeun", valeur_ecrite="1,67", lisible=True),
        CaseLue(jour_ecrit="30/11", colonne="avant_dejeuner", valeur_ecrite="1,2?", lisible=False),
        CaseLue(jour_ecrit="01/12", colonne="inconnue", valeur_ecrite="1,40", lisible=True),
        CaseLue(jour_ecrit="01/12", colonne="apres_diner", valeur_ecrite="", lisible=True),           # case vide : ignorée
        CaseLue(jour_ecrit="01/12", colonne="a_jeun", valeur_ecrite="9,5", lisible=True),            # 950 mg/dL : douteux
    ])
    deja = [{"date": datetime(2026, 11, 30, 7, 5), "moment": "a_jeun", "mg": 160}]
    r = interpreter_feuille(f, "g/L", AUJ, deja)
    p = r["propositions"]
    assert len(p) == 4
    assert p[0]["mg"] == 167 and p[0]["deja_dans_le_carnet"] and not p[0]["coche"]
    assert "écriture peu lisible" in p[1]["raisons"] and "valeur à vérifier" in p[1]["raisons"]
    assert p[2]["raisons"] == ["moment inconnu"] and not p[2]["coche"]
    assert "valeur à vérifier" in p[3]["raisons"]


def test_feuille_case_propre_est_cochee_et_convertie():
    f = FeuilleLue(lisible=True, cases=[une_case("1,32", colonne="avant_diner")])
    p = interpreter_feuille(f, "g/L", AUJ)["propositions"][0]
    assert (p["jour"], p["mg"], p["g_l"], p["libelle"]) == ("2026-12-01", 132, 1.32, "Avant le dîner")
    assert p["raisons"] == [] and p["a_confirmer"] is False and p["coche"] is True and p["deja_dans_le_carnet"] is False


def test_feuille_date_illisible():
    f = FeuilleLue(lisible=True, cases=[une_case("1,2", jour="??")])
    p = interpreter_feuille(f, "g/L", AUJ)["propositions"][0]
    assert p["jour"] is None and p["raisons"] == ["date illisible"] and p["coche"] is False


def test_feuille_unite_ecrite_prime_sur_le_profil():
    f = FeuilleLue(lisible=True, unite_ecrite="mg/dL", cases=[une_case("110")])
    r = interpreter_feuille(f, "g/L", AUJ)
    assert r["unite"] == "mg/dL" and r["unite_supposee"] is False and r["note"] is None
    assert r["propositions"][0]["mg"] == 110


def test_feuille_unite_devinee_d_apres_l_ordre_de_grandeur():
    mg = interpreter_feuille(FeuilleLue(lisible=True, cases=[une_case("145"), une_case("110")]), None, AUJ)
    assert (mg["unite"], mg["unite_supposee"]) == ("mg/dL", True) and "Unité non écrite : mg/dL" in mg["note"]
    assert mg["propositions"][0]["g_l"] == 1.45
    gl = interpreter_feuille(FeuilleLue(lisible=True, cases=[une_case("1,32"), une_case("1,10")]), None, AUJ)
    assert (gl["unite"], gl["unite_supposee"]) == ("g/L", True)
    ambigu = interpreter_feuille(FeuilleLue(lisible=True, cases=[une_case("8,5")]), None, AUJ)
    assert ambigu["unite"] is None and ambigu["unite_supposee"] is False and ambigu["note"] is None
    assert ambigu["propositions"][0]["mg"] is None and "valeur à vérifier" in ambigu["propositions"][0]["raisons"]


def test_feuille_illisible_ne_propose_rien():
    assert interpreter_feuille(FeuilleLue(lisible=False), "g/L", AUJ)["propositions"] == []
    assert interpreter_feuille(FeuilleLue(lisible=False), "g/L", AUJ)["probleme"] == "Feuille illisible."
    r = interpreter_feuille(FeuilleLue(lisible=False, probleme="reflet"), "g/L", AUJ)
    assert r == {"lisible": False, "probleme": "reflet", "propositions": []}


# --- Ordonnance -------------------------------------------------------------------------------------------------
def test_ordonnance_noms_connus_inconnus_heures_et_controle():
    o = OrdonnanceLue(lisible=True, date_controle_ecrite="RDV le 3/3", medicaments=[
        MedicamentLu(nom_ecrit="Glucophage 850", moments=["matin", "soir"], consigne_ecrite="1 cp", lisible=True),
        MedicamentLu(nom_ecrit="Lantus", heures_ecrites=["21h"], consigne_ecrite="selon ordonnance", lisible=True),
        MedicamentLu(nom_ecrit="Xyzorine", lisible=False),
    ])
    r = interpreter_ordonnance(o, Plan(prises=[Prise("lantus", "Lantus", ["21:00"])], diner="19:30"), AUJ)
    a, b, c = r["prises"]
    assert a["heures"] == ["08:00", "19:30"] and a["classe"] == "metformine" and a["a_verifier"] == []
    assert b["heures"] == ["21:00"] and b["classe"] == "insuline" and b["code"] == "lantus_2"     # code unique
    assert c["classe"] is None and any("pharmacien" in x for x in c["a_verifier"]) and any("heure" in x for x in c["a_verifier"])
    assert r["controle"] == "2027-03-03" and "sans la modifier" in r["avertissement"]
    assert all(not p["verifie_par_medecin"] for p in r["prises"])


def test_ordonnance_illisible():
    r = interpreter_ordonnance(OrdonnanceLue(lisible=False), None, AUJ)
    assert r == {"lisible": False, "probleme": "Ordonnance illisible.", "prises": [], "controle": None}


def test_ordonnance_heures_ecrites_et_moments_par_defaut():
    o = OrdonnanceLue(lisible=True, medicaments=[
        MedicamentLu(nom_ecrit="Januvia", moments=["midi", "coucher"], lisible=True),
        MedicamentLu(nom_ecrit="Glucor", heures_ecrites=["8h", "20h30", "24h", "midi"], lisible=True),
        MedicamentLu(nom_ecrit="Lantus", heures_ecrites=["8h"], moments=["matin"], lisible=True),
    ])
    a, b, c = interpreter_ordonnance(o, None, AUJ)["prises"]
    assert a["heures"] == ["13:00", "22:00"] and a["classe"].startswith("gliptine")     # repas du plan par défaut
    assert b["heures"] == ["08:00", "20:30"]                          # « 24h » et « midi » ne sont pas des heures
    assert c["heures"] == ["08:00"]                                   # même heure écrite et déduite : une seule fois


def test_ordonnance_codes_uniques_et_longueurs_limitees():
    o = OrdonnanceLue(lisible=True, medicaments=[
        MedicamentLu(nom_ecrit="Lantus", moments=["soir"], lisible=True),
        MedicamentLu(nom_ecrit="Lantus", moments=["matin"], lisible=True),
        MedicamentLu(nom_ecrit="Z" * 100, moments=["matin"], consigne_ecrite="c" * 300, lisible=True),
    ])
    a, b, c = interpreter_ordonnance(o, None, AUJ)["prises"]
    assert (a["code"], b["code"]) == ("lantus", "lantus_2")
    assert c["code"] == "z" * 24 and c["medicament"] == "Z" * 60 and len(c["consigne"]) == 200


def test_ordonnance_sans_controle_ni_medicament():
    r = interpreter_ordonnance(OrdonnanceLue(lisible=True), None, AUJ)
    assert r["lisible"] is True and r["prises"] == [] and r["controle"] is None


def test_heures_par_colonne_sans_plan():
    assert heures_par_colonne(None)["avant_diner"] == "19:30"
