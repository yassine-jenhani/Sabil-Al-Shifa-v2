"""Parcours du patient par l'API (mode démo : pas de connexion), avec la fausse IA."""
from datetime import datetime

from app.demo import semer_am_hedi, semer_hedi
from app.domain.lecture import Lecture
from app.repository import patients as depot_patients
from tests.conftest import JPEG, MAINTENANT, PHOTO, PLAN, FausseIA


def nouveau(b) -> int:
    return b.client.post("/patients").json()["id"]


def test_lecture_nette(banc):
    b = banc()
    pid = nouveau(b)
    r = b.client.post(f"/lire-photo/{pid}", files=PHOTO).json()
    assert r["valeur"] == 1.32 and r["unite"] == "g/L" and r["a_confirmer"] is False
    assert r["heure"]["source"] == "telephone" and r["heure"]["a_confirmer"] is False


def test_lecture_illisible_lo_et_unite_differente(banc):
    for lecture in (Lecture(lisible=False, probleme="reflet"),
                    Lecture(lisible=True, hors_plage="LO", unite="mg/dL", confiance="haute"),
                    Lecture(lisible=True, valeur=3.4, unite="mmol/L", confiance="haute")):
        b = banc(ia=FausseIA(lecture=lecture))
        assert b.client.post(f"/lire-photo/{nouveau(b)}", files=PHOTO).json()["a_confirmer"] is True


def test_date_ambigue_du_lecteur(banc):
    b = banc(ia=FausseIA(lecture=Lecture(lisible=True, valeur=1.1, unite="g/L", confiance="haute",
                                         date_heure_brute="11/10 07:42")))
    h = b.client.post(f"/lire-photo/{nouveau(b)}", files=PHOTO).json()["heure"]
    assert h["a_confirmer"] is True and len(h["propositions"]) == 3 and h["source"] == "telephone"


def test_photo_trop_lourde_ou_qui_n_est_pas_une_photo(banc):
    b = banc(taille_max_photo=1000)
    pid = nouveau(b)
    gros = {"photo": ("x.jpg", JPEG + b"0" * 2000, "image/jpeg")}
    assert b.client.post(f"/lire-photo/{pid}", files=gros).status_code == 413
    faux = {"photo": ("x.jpg", b"<html>pas une photo</html>", "image/jpeg")}
    assert b.client.post(f"/lire-photo/{pid}", files=faux).status_code == 415
    assert b.ia.appels == []                                  # l'IA n'a jamais reçu ces fichiers


def test_mesure_basse_consigne_fixe_et_unite_memorisee(banc):
    b = banc()
    pid = nouveau(b)
    r = b.client.post(f"/mesures/{pid}", json={"valeur": 62, "unite": "mg/dL", "moment": "a_jeun",
                                               "contexte": ["tremblements_sueurs"]}).json()
    assert r["ok"] and r["mg"] == 62 and len(r["alertes"]) == 1 and "15 à 20 g" in r["alertes"][0]
    with b.conn() as conn:
        assert depot_patients.lire(conn, pid).unite == "mg/dL"


def test_valeur_aberrante_ou_sans_unite_a_verifier(banc):
    b = banc()
    pid = nouveau(b)
    assert b.client.post(f"/mesures/{pid}", json={"valeur": 9.5, "unite": "g/L", "moment": "a_jeun"}).json()["ok"] is False
    assert b.client.post(f"/mesures/{pid}", json={"valeur": 1, "unite": "g/L", "moment": "matin"}).status_code == 422


def test_tres_haute_message_fixe_et_lo_hi(banc):
    b = banc()
    pid = nouveau(b)
    r = b.client.post(f"/mesures/{pid}", json={"valeur": 3.4, "unite": "g/L", "moment": "apres_repas"}).json()
    assert "très élevée" in r["alertes"][0]
    r = b.client.post(f"/mesures/{pid}", json={"borne": "LO", "moment": "autre"}).json()
    assert r["ok"] and r["mg"] == 20


def test_mesure_jamais_dans_le_futur_et_heure_avec_fuseau(banc):
    b = banc()
    pid = nouveau(b)
    b.client.post(f"/mesures/{pid}", json={"valeur": 1.2, "unite": "g/L", "moment": "a_jeun",
                                           "heure": "2026-12-05T07:00"})
    b.client.post(f"/mesures/{pid}", json={"valeur": 1.3, "unite": "g/L", "moment": "a_jeun",
                                           "heure": "2026-12-02T06:00:00Z"})   # 7 h à Tunis
    with b.conn() as conn:
        dates = [r[0] for r in conn.execute("SELECT date FROM mesure ORDER BY id")]
    assert dates[0].startswith(MAINTENANT.isoformat(timespec="minutes")) and dates[1].startswith("2026-12-02T07:00")


def test_resume_rapport_question_sur_donnees_de_demo(banc):
    b = banc()
    with b.conn() as conn:
        pid = semer_hedi(conn, MAINTENANT)
    obs = b.client.get(f"/resume/{pid}").json()
    assert obs[0]["code"] == "hypos" and obs[0]["gravite"] == "important"
    assert len(b.client.get(f"/carnet/{pid}").json()) >= 10
    page = b.client.get(f"/rapport/{pid}").text
    assert "IMPORTANT" in page and "▼" in page and "Aucun diagnostic" in page and "Question sur le carnet" in page
    assert "<script>" not in page and 'src="/static/js/rapport.js"' in page          # aucun script en ligne
    q = b.client.post(f"/question/{pid}", json={"texte": "Combien de valeurs basses ?"}).json()
    assert "Valeurs sous 0,70 g/L" in q["reponse"] and len(q["sources"]) == 2


def test_question_interdite_ne_touche_pas_le_modele(banc):
    b = banc()
    with b.conn() as conn:
        pid = semer_hedi(conn, MAINTENANT)
    r = b.client.post(f"/question/{pid}", json={"texte": "Dois-je augmenter ma dose ?"}).json()
    assert r["sources"] == [] and "comprendre_question" not in b.ia.appels


def test_patient_inconnu(banc):
    assert banc().client.get("/resume/999").status_code == 404


def test_synthese_verifiee_et_rejet_d_un_chiffre_invente(banc):
    for texte, attendu in (("Il y a 2 valeurs basses.", "Il y a 2 valeurs basses."), ("Il y a 99 valeurs basses.", None)):
        b = banc(ia=FausseIA(texte=texte))
        with b.conn() as conn:
            pid = semer_hedi(conn, MAINTENANT)
        assert b.client.get(f"/synthese/{pid}").json()["synthese"] == attendu


def test_plan_aujourdhui_prises_et_controle(banc):
    b = banc()
    pid = nouveau(b)
    assert b.client.get(f"/plan/{pid}").status_code == 404
    assert b.client.put(f"/plan/{pid}", json=PLAN).json()["ok"]
    j = b.client.get(f"/aujourdhui/{pid}").json()
    assert j["controle"] == "2026-12-03" and j["questions_avant_controle"] is True
    cle = next(r["cle"] for r in j["rappels"] if r["type"] == "prise")
    assert b.client.post(f"/prises/{pid}", json={"cle": cle, "statut": "pris"}).json()["ok"]
    assert b.client.post(f"/prises/{pid}", json={"cle": "prise:inconnue:2026-12-02:08:00", "statut": "pris"}).status_code == 422
    assert b.client.post(f"/prises/{pid}", json={"cle": "prise:metformine:2026-12-09:08:00", "statut": "pris"}).status_code == 422
    q = b.client.get("/pre-controle/questions").json()["questions"]
    reponses = {x["code"]: "non" for x in q}
    assert b.client.put(f"/pre-controle/{pid}", json={"reponses": reponses}).json()["controle"] == "2026-12-03"
    d = b.client.get(f"/controle/{pid}").json()
    assert d["controle"] == "2026-12-03" and d["tableau"]["attendues"] == 15


def test_plan_mal_forme_refuse(banc):
    b = banc()
    pid = nouveau(b)
    mauvais = {"prises": [{"code": "x", "medicament": "M", "heures": ["25:00"]}]}
    assert b.client.put(f"/plan/{pid}", json=mauvais).status_code == 422


def test_profil_objectif_et_suivi(banc):
    b = banc()
    pid = nouveau(b)
    assert b.client.put(f"/profil/{pid}", json={"objectif": "allege", "annee_naissance": 1950}).json()["ok"]
    p = b.client.get(f"/profil/{pid}").json()
    assert p["annee_naissance"] == 1950 and p["personnalisation"]["affichage"] == "grand"
    assert b.client.put(f"/profil/{pid}", json={"cible_min": 150, "cible_max": 120}).status_code == 422
    assert b.client.put(f"/suivi/{pid}", json={"element": "hba1c", "date": "2026-11-01"}).json()["ok"]
    assert b.client.put(f"/suivi/{pid}", json={"element": "hba1c", "date": "2027-01-01"}).status_code == 422
    assert any(e["dernier"] for e in b.client.get(f"/suivi/{pid}").json())


def test_rapport_de_controle_commence_par_les_points_a_verifier(banc):
    b = banc()
    with b.conn() as conn:
        pid, _ = semer_am_hedi(conn, MAINTENANT)
    page = b.client.get(f"/rapport/{pid}").text
    assert page.index("Points à vérifier") < page.index("Observations")
    assert "mesure(s) du cycle manquante(s)" in page


def test_l_heure_du_serveur_est_celle_du_patient():
    from app.domain.horodatage import FUSEAU, maintenant_local
    assert abs((datetime.now(FUSEAU).replace(tzinfo=None) - maintenant_local()).total_seconds()) < 5
