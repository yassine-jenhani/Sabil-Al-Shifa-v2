"""Comptes, sessions et contrôle d'accès hors démo : chaque route vérifie qui appelle."""
from datetime import datetime

from fastapi.testclient import TestClient

from app.repository import acces as depot_acces
from app.repository import patients as depot_patients
from app.security.acces import COOKIE
from app.security.hachage import hacher, verifier
from app.security.identifiants import email_normalise, pin_valide, telephone_normalise
from tests.conftest import MAINTENANT, PLAN

PATIENT = {"prenom": "Hédi", "annee_naissance": 1956, "telephone": "22 123 456", "pin": "482913", "pin2": "482913"}
MEDECIN = {"nom": "Dr Fictif", "specialite": "Endocrinologie", "email": "dr@exemple.invalid",
           "mot_de_passe": "un-long-mot-de-passe"}


def inscrire(client: TestClient) -> int:
    r = client.post("/api/inscription", json=PATIENT)
    assert r.status_code == 200, r.text
    return int(r.json()["redirection"].split("/")[-1])


def test_secrets_haches_et_identifiants():
    h = hacher("482913")
    assert h.startswith("scrypt$") and "482913" not in h and verifier("482913", h) and not verifier("482914", h)
    assert not verifier("482913", "md5$x$y") and not verifier("482913", "n'importe quoi")
    assert telephone_normalise("+216 22 123 456") == "22123456" and telephone_normalise("12") is None
    assert not pin_valide("111111") and not pin_valide("123456") and pin_valide("482913")
    assert email_normalise(" Dr@Exemple.Invalid ") == "dr@exemple.invalid" and email_normalise("pas-un-mail") is None


def test_inscription_connexion_deconnexion(banc):
    c = banc(demo=False).client
    r = c.post("/api/inscription", json=PATIENT)
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie
    pid = int(r.json()["redirection"].split("/")[-1])
    assert c.get(f"/app/{pid}").status_code == 200
    assert c.post("/api/inscription", json=PATIENT).status_code == 409             # même numéro : refusé
    c.post("/api/deconnexion")
    assert c.get(f"/app/{pid}", follow_redirects=False).status_code == 303
    assert c.get(f"/aujourdhui/{pid}").status_code == 401
    assert c.post("/api/connexion", json={"telephone": "22123456", "pin": "482913"}).status_code == 200
    assert c.get(f"/aujourdhui/{pid}").status_code == 200


def test_la_deconnexion_invalide_la_session_cote_serveur(banc):
    c = banc(demo=False).client
    pid = inscrire(c)
    jeton = c.cookies.get(COOKIE)
    c.post("/api/deconnexion")
    c.cookies.set(COOKIE, jeton)                                     # un jeton volé et rejoué ne sert plus à rien
    assert c.get(f"/aujourdhui/{pid}").status_code == 401


def test_session_expiree(banc, tmp_path):
    b = banc(demo=False)
    pid = inscrire(b.client)
    b.app.state.horloge = lambda: datetime(2027, 2, 1, 9, 0)          # 61 jours plus tard (sessions de 30 jours)
    assert b.client.get(f"/aujourdhui/{pid}").status_code == 401


def test_mauvais_code_bloque_apres_5_essais(banc):
    c = banc(demo=False).client
    inscrire(c)
    c.post("/api/deconnexion")
    for _ in range(5):
        assert c.post("/api/connexion", json={"telephone": "22123456", "pin": "000001"}).status_code == 401
    assert c.post("/api/connexion", json={"telephone": "22123456", "pin": "482913"}).status_code == 429


def test_numero_inconnu_meme_reponse(banc):
    c = banc(demo=False).client
    r = c.post("/api/connexion", json={"telephone": "29999999", "pin": "482913"})
    assert r.status_code == 401 and r.json()["detail"] == "Numéro ou code secret incorrect."


def test_hors_demo_un_patient_ne_voit_ni_ne_modifie_un_autre(banc):
    b = banc(demo=False)
    with b.conn() as conn:
        autre = depot_patients.creer(conn, "Autre (fictif)", MAINTENANT)
    pid = inscrire(b.client)
    mesure = {"valeur": 1.2, "unite": "g/L", "moment": "a_jeun"}
    assert b.client.get(f"/aujourdhui/{autre}").status_code == 403
    assert b.client.get(f"/rapport/{autre}").status_code == 403
    assert b.client.post(f"/mesures/{autre}", json=mesure).status_code == 403
    assert b.client.post(f"/aidants/{autre}", json={"nom": "Intrus"}).status_code == 403
    assert b.client.get(f"/app/{autre}", follow_redirects=False).status_code == 303
    assert b.client.post(f"/mesures/{pid}", json=mesure).json()["ok"]
    assert b.client.post("/patients").status_code == 403                 # hors démo : création par l'inscription seulement


def test_medecin_ne_voit_que_les_patients_qui_lui_ont_donne_un_code(banc):
    b = banc(demo=False)
    pid = inscrire(b.client)
    code = b.client.post(f"/medecins/{pid}", json={"nom": "Mon médecin"}).json()["code"]
    b.client.post("/api/deconnexion")
    medecin = TestClient(b.app, base_url="http://testserver")
    assert medecin.post("/api/medecin/inscription", json=MEDECIN).json()["redirection"] == "/medecin/tableau"
    assert medecin.get("/api/medecin/patients").json()["patients"] == []      # un compte seul ne donne accès à personne
    assert medecin.get(f"/rapport/{pid}").status_code == 403
    assert medecin.post("/api/medecin/ajouter-patient", json={"code": "FAUXCODE12"}).status_code == 403
    assert medecin.post("/api/medecin/ajouter-patient", json={"code": code}).json()["ok"]
    liste = medecin.get("/api/medecin/patients").json()
    assert liste["medecin"]["nom"] == "Dr Fictif" and liste["patients"][0]["prenom"] == "Hédi"
    assert liste["patients"][0]["age"] == 70
    page = medecin.get(f"/medecin/patient/{pid}").text
    assert "Hédi" in page and "← Mes patients" in page and "Imprimer" in page
    assert medecin.get(f"/rapport/{pid}").status_code == 200                   # lecture autorisée
    assert medecin.put(f"/plan/{pid}", json=PLAN).status_code == 403           # écriture refusée
    assert medecin.get(f"/aidants/{pid}").status_code == 403                   # les codes du patient ne le regardent pas
    with b.conn() as conn:                                                     # le patient retire l'accès
        cid = next(x.id for x in depot_acces.lister(conn, pid) if x.role == "medecin")
        depot_acces.revoquer(conn, pid, cid)
    assert medecin.get("/api/medecin/patients").json()["patients"] == []
    assert medecin.get(f"/medecin/patient/{pid}").status_code == 403


def test_inscription_medecin_validee(banc):
    c = banc(demo=False).client
    assert c.post("/api/medecin/inscription", json={**MEDECIN, "mot_de_passe": "court"}).status_code == 422
    assert c.post("/api/medecin/inscription", json={**MEDECIN, "email": "pas-un-mail"}).status_code == 422
    assert c.post("/api/medecin/inscription", json=MEDECIN).status_code == 200
    assert c.post("/api/medecin/inscription", json=MEDECIN).status_code == 409


def test_code_medecin_sans_compte_ouvre_le_rapport_en_lecture(banc):
    b = banc(demo=False)
    pid = inscrire(b.client)
    code = b.client.post(f"/medecins/{pid}", json={"nom": "Mon médecin"}).json()["code"]
    anonyme = TestClient(b.app, base_url="http://testserver")
    page = anonyme.post("/medecin/rapport", data={"code": code})
    assert page.status_code == 200 and "Hédi" in page.text and "Question sur le carnet" not in page.text
    refus = anonyme.post("/medecin/rapport", data={"code": "FAUXCODE12"})
    assert refus.status_code == 403 and "Code invalide" in refus.text
    b.app.state.horloge = lambda: datetime(2027, 1, 15, 9, 0)                  # plus de 30 jours : expiré
    assert anonyme.post("/medecin/rapport", data={"code": code}).status_code == 403
