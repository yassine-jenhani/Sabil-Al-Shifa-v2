"""Assemblage de l'API. Lancer : uvicorn app.main:creer_app_prod --factory"""
import sqlite3
from collections.abc import Callable
from datetime import datetime

from fastapi import FastAPI

from app.api import aidants, carnet, controle, fiches, lecture, mesures, papier, patients, plan, profil, sante
from app.config import Settings
from app.domain.fiches import CODES
from app.repository import connexion
from app.services.lecture import Lecteur, lecteur_gemini
from app.services.question import Modele, modele_question_gemini
from app.services.relectures import charger_relectures
from app.services.synthese import Texte

ROUTEURS = (sante, patients, lecture, mesures, carnet, profil, plan, aidants, controle, papier, fiches)


def creer_app(db: sqlite3.Connection, *, lire: Lecteur, modele: Modele | None = None,
              modele_texte: Texte | None = None,
              relectures: Callable[[], dict[str, str]] | None = None,
              exiger_relecture: bool = True,
              maintenant: Callable[[], datetime] = datetime.now) -> FastAPI:
    """Assemble l'API. Tout ce qui touche au monde extérieur (base, modèles, fichiers, horloge) est injecté."""
    app = FastAPI(title="Shifa AI API")
    app.state.db = db
    app.state.lire = lire
    app.state.modele = modele
    app.state.modele_texte = modele_texte
    app.state.relectures = relectures or (lambda: {})
    app.state.exiger_relecture = exiger_relecture
    app.state.maintenant = maintenant
    for module in ROUTEURS:
        app.include_router(module.router)
    return app


def creer_app_prod() -> FastAPI:
    """Application de production : lit les réglages (.env) et construit les vrais modèles Gemini."""
    reglages = Settings()
    app = creer_app(connexion(reglages.db_path),
                    lire=lecteur_gemini(reglages.gemini_api_key, reglages.gemini_model),
                    modele=modele_question_gemini(reglages.gemini_api_key, reglages.gemini_model),
                    relectures=lambda: charger_relectures(reglages.fichier_relectures, CODES),
                    exiger_relecture=reglages.exiger_relecture)
    app.state.settings = reglages
    return app