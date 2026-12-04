"""Assemblage de l'API. Lancer : uvicorn app.main:creer_app_prod --factory"""
import sqlite3
from collections.abc import Callable
from datetime import datetime

from fastapi import FastAPI

from app.api import lecture, mesures, patients, sante
from app.config import Settings
from app.repository import connexion
from app.services.lecture import Lecteur, lecteur_gemini

ROUTEURS = (sante, patients, lecture, mesures)      # une ligne de plus à chaque nouveau routeur


def creer_app(db: sqlite3.Connection, *, lire: Lecteur,
              maintenant: Callable[[], datetime] = datetime.now) -> FastAPI:
    """Assemble l'API. Tout ce qui touche au monde extérieur (base, modèle, horloge) est injecté."""
    app = FastAPI(title="Shifa AI API")
    app.state.db = db
    app.state.lire = lire
    app.state.maintenant = maintenant
    for module in ROUTEURS:
        app.include_router(module.router)
    return app


def creer_app_prod() -> FastAPI:
    """Application de production : lit les réglages (.env) et construit le vrai lecteur Gemini."""
    reglages = Settings()
    app = creer_app(connexion(reglages.db_path),
                    lire=lecteur_gemini(reglages.gemini_api_key, reglages.gemini_model))
    app.state.settings = reglages
    return app