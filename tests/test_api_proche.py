"""Le proche gestionnaire : le patient n'a pas de smartphone ; son proche saisit pour lui avec le code que le patient
lui a donné. Tout ce que le proche saisit est marqué comme tel dans le rapport du médecin."""
from datetime import datetime

from app.domain.aidant import empreinte, nouveau_code
from app.repository import acces as depot_acces
from app.repository import comptes as depot_comptes
from app.repository import mesures as depot_mesures
from app.repository import patients as depot_patients
from app.repository import plans as depot_plans
from app.security.hachage import hacher
from tests.conftest import MAINTENANT, PHOTO, PLAN


def patient_et_proche(b) -> tuple[int, str]:
    with b.conn() as conn:
        pid = depot_patients.creer(conn, "Am Hédi (fictif)", MAINTENANT)
        code = nouveau_code()
        depot_acces.ajouter(conn, pid, "aidant", "Leïla", empreinte(code), MAINTENANT)
    return pid, code


def test_le_proche_saisit_et_c_est_marque(banc):
    b = banc()
    pid, code = patient_et_proche(b)
    h = {"X-Code-Proche": code}
    assert b.client.put("/proche/plan", json=PLAN, headers=h).json()["ok"]
    assert b.client.get("/proche/plan", headers=h).json()["saisi_par"] == "proche"
    assert b.client.post("/proche/lire-photo", files=PHOTO, headers=h).json()["valeur"] == 1.32
    r = b.client.post("/proche/mesures", json={"valeur": 1.32, "unite": "g/L", "moment": "a_jeun",
                                                "heure": "2026-12-02T07:10"}, headers=h).json()
    assert r["ok"] and r["mg"] == 132
    lue = b.client.post("/proche/papier/feuille", files=PHOTO, headers=h).json()
    assert lue["propositions"][0]["mg"] == 145
    r = b.client.post("/proche/papier/feuille/enregistrer",
                      json={"lignes": [{"jour": "2026-12-01", "colonne": "a_jeun", "g_l": 1.45}]}, headers=h).json()
    assert len(r["ajoutees"]) == 1
    with b.conn() as conn:
        assert {m["saisi_par"] for m in depot_mesures.lister(conn, pid)} == {"proche"}
    assert b.client.post("/proche/papier/ordonnance", files=PHOTO, headers=h).json()["prises"][0]["classe"] == "metformine"
    assert b.client.put("/proche/pre-controle", json={"reponses": {"malaise": "oui", "pieds": "non"}}, headers=h).json()["ok"]
    assert b.client.post("/proche/questions", json={"texte": "Faut-il changer l'heure du comprimé du soir ?"},
                         headers=h).json()["ok"]
    d = b.client.get(f"/controle/{pid}").json()
    assert d["reponses_par_proche"] and d["plan_saisi_par"] == "proche" and d["questions"][0]["origine"] == "proche"
    page = b.client.get(f"/rapport/{pid}").text
    assert "1,32 •" in page and "• : saisie par le proche" in page
    assert "2 mesure(s) du cycle saisie(s) par le proche" in page
    assert "Réponses données par le proche" in page and "posée par le proche" in page
    assert "Plan de traitement saisi par le proche" in page


def test_ce_que_saisit_le_patient_reste_au_nom_du_patient(banc):
    b = banc()
    pid, code = patient_et_proche(b)
    b.client.put("/proche/plan", json=PLAN, headers={"X-Code-Proche": code})
    b.client.put(f"/plan/{pid}", json=PLAN)                       # le patient enregistre à nouveau : le plan est à lui
    b.client.post(f"/mesures/{pid}", json={"valeur": 1.1, "unite": "g/L", "moment": "a_jeun", "heure": "2026-12-02T07:00"})
    with b.conn() as conn:
        assert depot_plans.lire(conn, pid).saisi_par == "patient"
        assert depot_mesures.lister(conn, pid)[0]["saisi_par"] == "patient"
    page = b.client.get(f"/rapport/{pid}").text
    assert "1,10 •" not in page and "Réponses du patient avant le contrôle" in page


def test_code_absent_faux_ou_revoque(banc):
    b = banc()
    pid, code = patient_et_proche(b)
    mesure = {"valeur": 1.2, "unite": "g/L", "moment": "a_jeun"}
    assert b.client.post("/proche/mesures", json=mesure).status_code == 403
    assert b.client.post("/proche/mesures", json=mesure, headers={"X-Code-Proche": "PASLEBONCODE"}).status_code == 403
    aid = b.client.get(f"/aidants/{pid}").json()[0]["id"]
    assert b.client.post(f"/aidants/{pid}/{aid}/revoquer").json()["ok"]
    assert b.client.post("/proche/mesures", json=mesure, headers={"X-Code-Proche": code}).status_code == 403
    with b.conn() as conn:
        assert depot_mesures.lister(conn, pid) == []


def test_essais_de_code_limites_par_adresse(banc):
    b = banc()
    _, code = patient_et_proche(b)
    for i in range(5):
        assert b.client.post("/aidant/alertes", json={"code": f"FAUX{i:06d}"}).status_code == 403
    # bloqué, même avec le bon code : on ne peut pas chercher un code à l'aveugle
    assert b.client.post("/aidant/alertes", json={"code": code}).status_code == 429
    assert b.client.post("/proche/mesures", json={"valeur": 1.2, "unite": "g/L", "moment": "a_jeun"},
                         headers={"X-Code-Proche": code}).status_code == 429


def test_hors_demo_le_code_suffit_mais_pas_pour_les_routes_du_patient(banc):
    b = banc(demo=False)
    pid, code = patient_et_proche(b)
    mesure = {"valeur": 1.2, "unite": "g/L", "moment": "a_jeun"}
    assert b.client.post("/proche/mesures", json=mesure, headers={"X-Code-Proche": code}).json()["ok"]
    assert b.client.post(f"/mesures/{pid}", json=mesure).status_code == 401
    assert b.client.put(f"/plan/{pid}", json=PLAN, headers={"X-Code-Proche": code}).status_code == 401


def test_l_espace_du_proche_sait_ce_qu_il_peut_gerer(banc):
    b = banc()
    _, code = patient_et_proche(b)
    g = b.client.post("/aidant/alertes", json={"code": code}).json()["gestion"]
    assert g == {"controle": None, "questions_avant_controle": False, "reponses_deja": {}, "plan": False, "unite": "g/L"}
    b.client.put("/proche/plan", json=PLAN, headers={"X-Code-Proche": code})
    g = b.client.post("/aidant/alertes", json={"code": code}).json()["gestion"]
    assert g["plan"] and g["controle"] == "2026-12-03" and g["questions_avant_controle"]


def test_le_proche_confirme_une_prise(banc):
    b = banc()
    pid, code = patient_et_proche(b)
    b.client.put("/proche/plan", json=PLAN, headers={"X-Code-Proche": code})
    cle = "prise:metformine:2026-12-02:08:00"
    assert b.client.post("/aidant/prise", json={"code": code, "cle": cle, "statut": "pris"}).json()["ok"]
    with b.conn() as conn:
        assert depot_plans.prises(conn, pid)[cle] == "pris"


def test_valeur_basse_saisie_par_le_proche_consigne_pour_le_proche(banc):
    b = banc()
    pid, code = patient_et_proche(b)
    h = {"X-Code-Proche": code}
    r = b.client.post("/proche/mesures", json={"valeur": 0.58, "unite": "g/L", "moment": "autre",
                                                "heure": "2026-12-02T16:40"}, headers=h).json()
    assert r["alertes"][0].startswith("Glycémie basse pour Am Hédi à 16:40 (0,58 g/L)")
    assert "ne lui donnez rien à boire ni à manger" in r["alertes"][0]
    r = b.client.post("/proche/mesures", json={"borne": "LO", "unite": "g/L", "moment": "autre"}, headers=h).json()
    assert "(le lecteur affichait LO)" in r["alertes"][0]
    r = b.client.post("/proche/mesures", json={"valeur": 3.2, "unite": "g/L", "moment": "apres_repas", "repas": "diner"},
                      headers=h).json()
    assert r["alertes"][0].startswith("À transmettre à Am Hédi : Votre valeur est très élevée")
    r = b.client.post(f"/mesures/{pid}", json={"valeur": 0.58, "unite": "g/L", "moment": "autre"}).json()
    assert r["alertes"][0].startswith("Votre glycémie est basse")


def test_le_proche_cree_le_compte_d_un_patient_sans_smartphone(banc):
    b = banc(demo=False)
    assert "Le compte de mon proche" in b.client.get("/inscription-proche").text
    corps = {"nom_proche": "Leïla", "prenom": "Hédi", "annee_naissance": 1948, "telephone": "20 123 456",
             "pin": "482913", "pin2": "482913"}
    assert b.client.post("/api/inscription", json=corps).status_code == 422       # sans l'accord du patient : refusé
    r = b.client.post("/api/inscription", json={**corps, "accord": True})
    assert r.status_code == 200 and "shifa_session" not in r.cookies               # pas de session patient chez le proche
    code = r.json()["code_proche"]
    assert b.client.post("/aidant/alertes", json={"code": code}).json()["patient"] == "Hédi"
    assert b.client.post("/proche/mesures", json={"valeur": 1.3, "unite": "g/L", "moment": "a_jeun"},
                         headers={"X-Code-Proche": code}).json()["ok"]
    assert b.client.post("/api/connexion", json={"telephone": "20123456", "pin": "482913"}).status_code == 200


def test_le_tableau_du_medecin_signale_un_patient_gere_par_un_proche(banc):
    b = banc(demo=False)
    pid, code = patient_et_proche(b)
    with b.conn() as conn:
        mid = depot_comptes.creer_medecin(conn, "Dr Test", "dr@test.invalid", hacher("mot-de-passe-long"), "", MAINTENANT)
        cid = depot_acces.ajouter(conn, pid, "medecin", "Dr Test", empreinte(nouveau_code()), MAINTENANT,
                                  expire=datetime(2027, 1, 1))
        depot_comptes.lier_medecin(conn, mid, pid, cid, MAINTENANT)
    b.client.post("/api/medecin/connexion", json={"email": "dr@test.invalid", "mot_de_passe": "mot-de-passe-long"})
    assert b.client.get("/api/medecin/patients").json()["patients"][0]["saisi_par_proche"] is False
    b.client.put("/proche/plan", json=PLAN, headers={"X-Code-Proche": code})
    assert b.client.get("/api/medecin/patients").json()["patients"][0]["saisi_par_proche"] is True
