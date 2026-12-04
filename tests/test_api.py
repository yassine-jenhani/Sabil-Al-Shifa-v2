"""Tests de l'API avec un FAUX modèle : aucune clé, aucun réseau."""
from datetime import datetime

from fastapi.testclient import TestClient

from app import repository as base
from app.config import TAILLE_MAX
from app.domain.lecture import Lecture
from app.domain.fiches import FICHES
from app.main import creer_app
from app.domain.carnet_repond import Question
from app.repository.demo import semer
from datetime import timedelta

from app.repository import mesures_de, prises_de
NOW = datetime(2026, 12, 1, 20, 0)


def client(lire=None, modele=None, modele_texte=None, relectures=None):
    db = base.connexion(":memory:")
    lire = lire or (lambda img, mime: Lecture(lisible=True, valeur=0.62, unite="g/L", confiance="haute"))
    app = creer_app(db, lire=lire, modele=modele, modele_texte=modele_texte, relectures=relectures,
                    maintenant=lambda: NOW)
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

PLAN = {"prises": [{"code": "insuline_soir", "medicament": "Lantus", "heures": ["20:00"],
                    "consigne": "10 unités le soir"}],
        "controles": [(NOW + timedelta(days=10)).date().isoformat()]}


def test_plan_patient_inconnu_et_plan_absent():
    c, db = client()
    assert c.put("/plan/999", json=PLAN).status_code == 404
    assert c.get("/plan/999").status_code == 404
    pid = semer(db, NOW)
    assert c.get(f"/plan/{pid}").status_code == 404          # patient connu, pas encore de plan


def test_plan_enregistre_et_relu():
    c, db = client()
    pid = semer(db, NOW)
    r = c.put(f"/plan/{pid}", json=PLAN).json()
    assert r["ok"] and r["avertissement"]
    j = c.get(f"/plan/{pid}").json()
    assert j["prises"][0]["code"] == "insuline_soir" and j["depuis"] == NOW.date().isoformat()
    assert c.put(f"/plan/{pid}", json=j).status_code == 200  # le front renvoie ce que GET a rendu


def test_plan_garde_la_date_de_saisie_initiale():
    c, db = client()
    pid = semer(db, NOW)
    c.put(f"/plan/{pid}", json=PLAN)
    c.app.state.maintenant = lambda: NOW + timedelta(days=3)
    c.put(f"/plan/{pid}", json=PLAN)
    assert c.get(f"/plan/{pid}").json()["depuis"] == NOW.date().isoformat()


def test_plan_mal_forme_refuse():
    c, db = client()
    pid = semer(db, NOW)
    mauvaise_heure = {"prises": [{"code": "x", "medicament": "Y", "heures": ["8h"]}]}
    doublon = {"prises": [{"code": "a", "medicament": "X", "heures": ["08:00"]},
                          {"code": "a", "medicament": "Y", "heures": ["09:00"]}]}
    assert c.put(f"/plan/{pid}", json=mauvaise_heure).status_code == 422
    assert c.put(f"/plan/{pid}", json=doublon).status_code == 422
    assert c.put(f"/plan/{pid}", json={"jours_cycle": 9}).status_code == 422
    assert c.get(f"/plan/{pid}").status_code == 404          # rien n'a été enregistré

def cle_du_jour(jour):
    return f"prise:insuline_soir:{jour.isoformat()}:20:00"


def test_prise_enregistree_et_rejouable():
    c, db = client()
    pid = semer(db, NOW)
    c.put(f"/plan/{pid}", json=PLAN)
    cle = cle_du_jour(NOW.date())
    assert c.post(f"/prises/{pid}", json={"cle": cle, "statut": "pris"}).json() == {"ok": True}
    assert prises_de(db, pid) == {cle: "pris"}
    c.post(f"/prises/{pid}", json={"cle": cle, "statut": "non_pris"})     # même clé : mise à jour, pas de doublon
    assert prises_de(db, pid) == {cle: "non_pris"}


def test_prise_refusee_hors_plan_ou_future():
    c, db = client()
    pid = semer(db, NOW)
    assert c.post(f"/prises/{pid}", json={"cle": cle_du_jour(NOW.date()), "statut": "pris"}).status_code == 404   # pas de plan
    c.put(f"/plan/{pid}", json=PLAN)
    assert c.post(f"/prises/{pid}", json={"cle": "prise:inconnue:2026-01-01:08:00", "statut": "pris"}).status_code == 422
    assert c.post(f"/prises/{pid}", json={"cle": f"prise:insuline_soir:{NOW.date().isoformat()}:09:00", "statut": "pris"}).status_code == 422
    demain = cle_du_jour(NOW.date() + timedelta(days=1))
    assert c.post(f"/prises/{pid}", json={"cle": demain, "statut": "pris"}).status_code == 422
    assert c.post("/prises/999", json={"cle": demain, "statut": "pris"}).status_code == 404
    assert prises_de(db, pid) == {}

def test_resume_utilise_le_rythme_du_plan():
    c, db = client()
    pid = semer(db, NOW)
    sans_plan = c.get(f"/resume/{pid}").json()
    c.put(f"/plan/{pid}", json={**PLAN, "rythme_mesures": "cycle_controle"})
    avec_plan = c.get(f"/resume/{pid}")
    assert avec_plan.status_code == 200 and isinstance(sans_plan, list)

def test_aujourdhui_patient_inconnu():
    c, _ = client()
    assert c.get("/aujourdhui/999").status_code == 404


def test_aujourdhui_sans_plan():
    c, db = client()
    pid = semer(db, NOW)
    j = c.get(f"/aujourdhui/{pid}").json()
    assert j["rappels"] == [] and j["controle"] is None and j["questions_avant_controle"] is False
    assert j["jour"] == NOW.date().isoformat() and "avertissement" in j


def test_aujourdhui_rappel_de_prise_puis_confirmee():
    c, db = client()
    pid = semer(db, NOW)
    c.put(f"/plan/{pid}", json=PLAN)
    cle = cle_du_jour(NOW.date())
    rappels = {r["cle"]: r for r in c.get(f"/aujourdhui/{pid}").json()["rappels"]}
    assert cle in rappels and rappels[cle]["fait"] is False
    c.post(f"/prises/{pid}", json={"cle": cle, "statut": "pris"})
    rappels = {r["cle"]: r for r in c.get(f"/aujourdhui/{pid}").json()["rappels"]}
    assert rappels[cle]["fait"] is True


def test_aujourdhui_veille_de_controle():
    c, db = client()
    pid = semer(db, NOW)
    demain = (NOW + timedelta(days=1)).date().isoformat()
    c.put(f"/plan/{pid}", json={**PLAN, "controles": [demain]})
    j = c.get(f"/aujourdhui/{pid}").json()
    assert j["controle"] == demain and j["questions_avant_controle"] is True

def nouvel_aidant(c, pid, nom="Sara"):
    return c.post(f"/aidants/{pid}", json={"nom": nom}).json()


def test_aidant_code_affiche_une_fois_et_liste_sans_secret():
    c, db = client()
    pid = semer(db, NOW)
    a = nouvel_aidant(c, pid)
    assert a["code"] and a["avertissement"]
    liste = c.get(f"/aidants/{pid}").json()
    assert [x["nom"] for x in liste] == ["Sara"] and a["code"] not in str(liste) and "empreinte" not in str(liste)
    assert c.post("/aidants/999", json={"nom": "X"}).status_code == 404


def test_aidant_alertes_et_revocation():
    c, db = client()
    pid = semer(db, NOW)
    a = nouvel_aidant(c, pid)
    j = c.post("/aidant/alertes", json={"code": a["code"]}).json()
    assert "alertes" in j and "rappels" in j and j["patient"]
    assert c.post("/aidant/alertes", json={"code": "faux"}).status_code == 403
    assert c.post(f"/aidants/{pid}/{a['id']}/revoquer").json() == {"ok": True}
    assert c.post("/aidant/alertes", json={"code": a["code"]}).status_code == 403
    assert c.post(f"/aidants/{pid}/999/revoquer").status_code == 404


def test_aidant_confirme_une_prise():
    c, db = client()
    pid = semer(db, NOW)
    c.put(f"/plan/{pid}", json=PLAN)
    a = nouvel_aidant(c, pid)
    cle = cle_du_jour(NOW.date())
    assert c.post("/aidant/prise", json={"code": a["code"], "cle": cle, "statut": "pris"}).json() == {"ok": True}
    assert prises_de(db, pid) == {cle: "pris"}
    assert c.post("/aidant/prise", json={"code": "faux", "cle": cle, "statut": "pris"}).status_code == 403


def test_nombre_d_aidants_retire_le_conseil_ajouter_un_proche():
    c, db = client()
    pid = semer(db, NOW)
    c.put(f"/profil/{pid}", json={"vit_seul": True, "annee_naissance": NOW.year - 40})
    codes = lambda: [x["code"] for x in c.get(f"/profil/{pid}").json()["personnalisation"]["conseils"]]
    assert codes() == ["ajouter_proche"]
    nouvel_aidant(c, pid)
    assert codes() == []

def test_questions_avant_controle_listees():
    c, _ = client()
    j = c.get("/pre-controle/questions").json()
    assert len(j["questions"]) == 10 and j["questions"][0]["code"] == "malaise" and j["texte"]


def test_reponses_avant_controle():
    c, db = client()
    pid = semer(db, NOW)
    assert c.put("/pre-controle/999", json={"reponses": {"malaise": "oui"}}).status_code == 404
    assert c.put(f"/pre-controle/{pid}", json={"reponses": {"malaise": "oui"}}).status_code == 404   # pas de plan
    c.put(f"/plan/{pid}", json={**PLAN, "controles": []})
    assert c.put(f"/pre-controle/{pid}", json={"reponses": {"malaise": "oui"}}).status_code == 422    # pas de contrôle à venir
    c.put(f"/plan/{pid}", json=PLAN)
    r = c.put(f"/pre-controle/{pid}", json={"reponses": {"malaise": "oui", "vue": "non"}}).json()
    assert r["ok"] and r["controle"] == PLAN["controles"][0]
    assert c.get(f"/aujourdhui/{pid}").json()["reponses_deja"] == {"malaise": "oui", "vue": "non"}


def test_reponses_refusees_si_invalides():
    c, db = client()
    pid = semer(db, NOW)
    c.put(f"/plan/{pid}", json=PLAN)
    assert c.put(f"/pre-controle/{pid}", json={"reponses": {"inconnue": "oui"}}).status_code == 422
    assert c.put(f"/pre-controle/{pid}", json={"reponses": {"malaise": "peut-etre"}}).status_code == 422
    assert c.put(f"/pre-controle/{pid}", json={"reponses": {}}).status_code == 422


def test_controle_sans_plan_et_avec_plan():
    c, db = client()
    pid = semer(db, NOW)
    assert c.get("/controle/999").status_code == 404
    j = c.get(f"/controle/{pid}").json()
    assert j["controle"] is None and j["tableau"] is None
    c.put(f"/plan/{pid}", json=PLAN)
    c.put(f"/pre-controle/{pid}", json={"reponses": {"malaise": "non"}})
    j = c.get(f"/controle/{pid}").json()
    assert j["controle"] == PLAN["controles"][0] and j["tableau"] is not None
    assert len(j["reponses"]) == 1 and j["questions"] == []

def test_question_du_patient_enregistree_et_montree_au_controle():
    c, db = client()
    pid = semer(db, NOW)
    r = c.post(f"/questions-patient/{pid}", json={"texte": "  Puis-je manger des dattes ?  "}).json()
    assert r["ok"] and r["id"] and r["message"]
    q = c.get(f"/controle/{pid}").json()["questions"]
    assert [x["texte"] for x in q] == ["Puis-je manger des dattes ?"] and q[0]["origine"] == "ecrit"

def test_question_du_patient_refusee_si_invalide():
    c, db = client()
    pid = semer(db, NOW)
    assert c.post("/questions-patient/999", json={"texte": "Bonjour"}).status_code == 404
    assert c.post(f"/questions-patient/{pid}", json={"texte": ""}).status_code == 422
    assert c.post(f"/questions-patient/{pid}", json={"texte": "   "}).status_code == 422
    assert c.get(f"/controle/{pid}").json()["questions"] == []

def test_fiches_non_relues_par_defaut_puis_relue():
    c, _ = client()
    liste = c.get("/fiches").json()
    assert [f["code"] for f in liste] == list(FICHES) and not any(f["relue"] for f in liste)
    code = liste[0]["code"]
    c2, _ = client(relectures=lambda: {code: "Dr X, le 01/12/2026"})
    j = {f["code"]: f for f in c2.get("/fiches").json()}
    assert j[code]["relue"] is True and j[code]["valide_par"] == "Dr X, le 01/12/2026"


def test_feuille_enregistre_les_lignes_valides():
    c, db = client()
    pid = semer(db, NOW)
    avant = len(mesures_de(db, pid))
    jour = (NOW - timedelta(days=60)).date().isoformat()
    corps = {"lignes": [{"jour": jour, "colonne": "a_jeun", "g_l": 0.95},
                        {"jour": jour, "colonne": "avant_diner", "g_l": 0.1},                       # 10 mg/dL : refusée
                        {"jour": (NOW + timedelta(days=1)).date().isoformat(), "colonne": "a_jeun", "g_l": 1.0}]}   # futur
    j = c.post(f"/papier/feuille/{pid}/enregistrer", json=corps).json()
    assert j["ok"] and len(j["ajoutees"]) == 1 and len(j["ignorees"]) == 2
    assert len(mesures_de(db, pid)) == avant + 1
    j2 = c.post(f"/papier/feuille/{pid}/enregistrer", json={"lignes": corps["lignes"][:1]}).json()
    assert j2["ajoutees"] == [] and len(j2["ignorees"]) == 1                                        # déjà saisie


def test_feuille_refusee_si_invalide():
    c, db = client()
    pid = semer(db, NOW)
    ligne = {"jour": NOW.date().isoformat(), "colonne": "a_jeun", "g_l": 1.0}
    assert c.post("/papier/feuille/999/enregistrer", json={"lignes": [ligne]}).status_code == 404
    assert c.post(f"/papier/feuille/{pid}/enregistrer", json={"lignes": []}).status_code == 422
    assert c.post(f"/papier/feuille/{pid}/enregistrer",
                  json={"lignes": [{**ligne, "colonne": "minuit"}]}).status_code == 422