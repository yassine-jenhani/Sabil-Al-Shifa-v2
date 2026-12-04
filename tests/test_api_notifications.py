"""Notifications : le patient reçoit ses rappels, le proche ses alertes ; chacune une seule fois, au bon rôle."""
from datetime import date, datetime

from app.domain.notifications import a_envoyer
from app.domain.plan import Plan, Prise, cle_prise
from app.repository import push as depot_push

ABO = {"endpoint": "https://push.exemple.invalid/abc", "keys": {"p256dh": "cle-publique-du-navigateur", "auth": "secret-auth"}}
MAINTENANT = datetime(2026, 12, 9, 22, 30)
PLAN = {"prises": [{"code": "insuline_soir", "medicament": "Insuline lente", "heures": ["21:00"]}],
        "controles": ["2026-09-10", "2026-12-10"]}


def test_patient_recoit_les_rappels_dus_et_non_faits():
    p = Plan(prises=[Prise("insuline_soir", "Insuline lente", ["21:00"]), Prise("matin", "Metformine", ["08:00"])],
             controles=[date(2026, 12, 10)], depuis=date(2026, 12, 1))
    faites = {cle_prise("insuline_soir", date(2026, 12, 9), "21:00"): "pris"}
    titres = [c["titre"] for _, _, c in a_envoyer(p, "Hédi", [], faites, MAINTENANT, roles=("patient",))]
    assert any("2 h après le dîner" in t for t in titres)
    assert not any("Insuline" in t for t in titres) and not any("Metformine" in t for t in titres)


def test_notifications_une_seule_fois_et_au_bon_role(banc):
    b = banc(maintenant=MAINTENANT)
    pid = b.client.post("/patients", params={"prenom": "Hédi (fictif)"}).json()["id"]
    b.client.put(f"/plan/{pid}", json=PLAN)
    assert b.client.post(f"/push/abonner/{pid}", json={"abonnement": ABO}).json()["ok"]
    code = b.client.post(f"/aidants/{pid}", json={"nom": "Sonia"}).json()["code"]
    abo2 = dict(ABO, endpoint="https://push.exemple.invalid/aidant")
    assert b.client.post("/aidant/abonner", json={"code": code, "abonnement": abo2}).json()["ok"]
    assert b.app.state.tour() > 0
    vers_aidant = [ch for ab, ch in b.envois if ab["endpoint"].endswith("/aidant")]
    assert any("prise non confirmée" in ch["titre"] for ch in vers_aidant) and all(ch["url"] == "/aidant" for ch in vers_aidant)
    assert not any("(fictif)" in ch["titre"] for _, ch in b.envois)
    avant = len(b.envois)
    assert b.app.state.tour() == 0 and len(b.envois) == avant                  # pas de doublon


def test_abonnement_invalide_et_code_aidant_revoque(banc):
    b = banc(maintenant=MAINTENANT)
    pid = b.client.post("/patients").json()["id"]
    assert b.client.post(f"/push/abonner/{pid}", json={"abonnement": {"endpoint": "http://pas-https"}}).status_code == 422
    r = b.client.post(f"/aidants/{pid}", json={"nom": "Sonia"}).json()
    b.client.post("/aidant/abonner", json={"code": r["code"], "abonnement": ABO})
    b.client.post(f"/aidants/{pid}/{r['id']}/revoquer")
    with b.conn() as conn:
        assert depot_push.abonnements(conn, pid, "aidant") == []              # un proche retiré ne reçoit plus rien


def test_abonnement_expire_supprime(banc):
    b = banc(maintenant=MAINTENANT)
    pid = b.client.post("/patients").json()["id"]
    b.client.post(f"/push/abonner/{pid}", json={"abonnement": ABO})
    b.app.state.envoyer = lambda abonnement, charge: False                     # le service répond « n'existe plus »
    b.client.post(f"/push/essai/{pid}")
    with b.conn() as conn:
        assert depot_push.abonnements(conn, pid, "patient") == []


def test_cle_publique_creee_une_fois_et_privee_protegee(banc, tmp_path):
    b = banc()
    cle = b.client.get("/push/cle").json()["cle"]
    assert len(cle) > 80 and b.client.get("/push/cle").json()["cle"] == cle
    prive = tmp_path / "vapid_prive.pem"
    assert prive.exists() and oct(prive.stat().st_mode & 0o777) == "0o600"
