from fastapi.testclient import TestClient

from app.domain.lecture import illisible
from app.main import creer_app
from app.repository import connexion


def test_sante():
    app = creer_app(connexion(":memory:"), lire=lambda image, mime: illisible())
    assert TestClient(app).get("/sante").json() == {"ok": True}