"""Pages et en-têtes : aucun script en ligne, politique de contenu stricte, rien de médical en cache."""
import re

from tests.conftest import MAINTENANT


def test_en_tetes_de_securite_et_cache(banc):
    c = banc().client
    r = c.get("/")
    csp = r.headers["content-security-policy"]
    assert "script-src 'self'" in csp and "unsafe-inline" not in csp.split("script-src")[1].split(";")[0]
    assert "frame-ancestors 'none'" in csp and r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["cache-control"] == "no-store"
    assert "no-store" not in c.get("/static/css/app.css").headers.get("cache-control", "")


def test_aucune_page_n_a_de_script_ni_de_gestionnaire_en_ligne(banc):
    b = banc()
    pid = b.client.post("/patients").json()["id"]
    for chemin in ("/", "/connexion", "/inscription", "/inscription-proche", "/medecin/connexion",
                   "/medecin/inscription", "/medecin", f"/app/{pid}", "/aidant", f"/rapport/{pid}"):
        page = b.client.get(chemin).text
        assert not re.search(r"<script(?![^>]*\bsrc=)", page), chemin
        assert not re.search(r"\son[a-z]+=", page), chemin


def test_requete_d_un_autre_site_refusee(banc):
    c = banc().client
    refus = c.post("/patients", headers={"Origin": "https://pirate.exemple"})
    assert refus.status_code == 403 and "content-security-policy" in refus.headers
    assert c.post("/patients", headers={"Origin": "http://testserver"}).status_code == 200
    assert c.post("/patients", headers={"Origin": "https://testserver"}).status_code == 200   # derrière un tunnel HTTPS
    assert c.post("/patients", headers={"Origin": "null"}).status_code == 403
    assert c.post("/patients", headers={"Origin": "https://testserver.pirate.exemple"}).status_code == 403
    assert c.post("/patients").status_code == 200                              # sans Origin (outil, test) : accepté


def test_documentation_de_l_api_seulement_en_demo(banc):
    assert banc(demo=True).client.get("/docs").status_code == 200
    assert banc(demo=False).client.get("/docs").status_code == 404
    assert banc(demo=False).client.get("/openapi.json").status_code == 404


def test_application_installable(banc):
    b = banc()
    pid = b.client.post("/patients").json()["id"]
    m = b.client.get(f"/manifest/{pid}").json()
    assert m["start_url"] == f"/app/{pid}" and m["display"] == "standalone" and len(m["icons"]) == 3
    assert b.client.get("/manifest/aidant").json()["start_url"] == "/aidant"
    assert b.client.get("/manifest/999").status_code == 200          # ne révèle pas si le patient existe
    assert b.client.get("/manifest/x").status_code == 404
    sw = b.client.get("/sw.js")
    assert sw.headers["service-worker-allowed"] == "/" and "showNotification" in sw.text
    page = b.client.get(f"/app/{pid}").text
    assert f'href="/manifest/{pid}"' in page and f'data-pid="{pid}"' in page
    assert "Activer les notifications" in b.client.get("/static/js/commun.js").text
    assert b.client.get("/static/icone-512.png").status_code == 200


def test_pages_accueil_connexion_et_medecin(banc):
    c = banc(demo=False).client
    accueil = c.get("/").text
    assert 'href="/manifest/accueil"' in accueil and "/static/js/accueil.js" in accueil
    for chemin, api in (("/connexion", "/api/connexion"), ("/inscription", "/api/inscription"),
                        ("/medecin/connexion", "/api/medecin/connexion"), ("/medecin/inscription", "/api/medecin/inscription")):
        page = c.get(chemin)
        assert page.status_code == 200 and f'data-api="{api}"' in page.text
    assert c.get("/connexion", params={"_s": "medecin_inscription"}).text.count("/api/connexion") == 1
    assert "Créer un compte" in c.get("/medecin").text
    assert c.get("/medecin/tableau", follow_redirects=False).status_code == 303


def test_un_prenom_piege_est_echappe(banc):
    b = banc()
    from app.repository import patients as depot
    with b.conn() as conn:
        pid = depot.creer(conn, "<img src=x onerror=alert(1)>", MAINTENANT)
    page = b.client.get(f"/rapport/{pid}").text
    assert "<img src=x" not in page and "&lt;img src=x onerror=alert(1)&gt;" in page


def test_erreurs_lisibles(banc):
    c = banc().client
    r = c.get("/plan/999")
    assert r.status_code == 404 and r.json() == {"detail": "Patient inconnu"}


def test_envoi_trop_lourd_refuse_avant_lecture(banc):
    b = banc(taille_max_photo=1000, taille_max_audio=1000)
    pid = b.client.post("/patients").json()["id"]
    r = b.client.post(f"/lire-photo/{pid}", content=b"x" * 200_000, headers={"content-type": "application/octet-stream"})
    assert r.status_code == 413 and b.ia.appels == []


def test_le_limiteur_oublie_les_entrees_perimees():
    from datetime import datetime, timedelta

    from app.security.limiteur import Limiteur
    lim = Limiteur()
    lim.TAILLE_MAX = 3
    t0 = datetime(2026, 12, 1, 8, 0)
    for i in range(3):
        lim.echec(f"ip{i}", t0)
    lim.echec("nouvelle", t0 + timedelta(hours=1))
    assert set(lim._echecs) == {"nouvelle"}
