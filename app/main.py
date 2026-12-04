"""Point d'entrée : create_app assemble la configuration, la base, l'IA, l'horloge et les routes.
Lancer : uvicorn app.main:app --reload   (ou : python -m app)"""
import asyncio
import contextlib
import logging
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api import (
    acces,
    comptes,
    controle,
    medecin,
    mesures,
    pages,
    papier,
    patients,
    plan,
    proche,
    push,
    questions,
    systeme,
)
from app.config import Settings
from app.domain.horodatage import maintenant_local
from app.ia import IA, creer_ia
from app.repository.comptes import purger_sessions
from app.repository.database import Database
from app.security.en_tetes import EnTetesSecurite, MemeOrigine, TailleMaximale
from app.security.limiteur import Limiteur
from app.services.erreurs import ErreurMetier
from app.services.notifications import ClesVapid, Envoyeur, envoyeur_webpush, tour
from app.web import STATIQUE

journal = logging.getLogger("shifa")
PERIODE_NOTIFICATIONS = 60          # secondes entre deux tours d'envoi


async def _boucle_notifications(app: FastAPI) -> None:
    while True:
        await asyncio.sleep(PERIODE_NOTIFICATIONS)
        try:
            await asyncio.to_thread(_un_tour, app)
        except Exception:  # noqa: BLE001 - la boucle ne doit jamais s'arrêter ; l'erreur est journalisée
            journal.exception("Tour de notifications échoué")


def _un_tour(app: FastAPI) -> int:
    maintenant = app.state.horloge()
    with app.state.db.connexion() as conn:
        purger_sessions(conn, maintenant)
        return tour(conn, maintenant, app.state.envoyer)


def create_app(settings: Settings | None = None, ia: IA | None = None, horloge: Callable[[], datetime] | None = None,
               envoyer: Envoyeur | None = None) -> FastAPI:
    settings = settings or Settings()

    @asynccontextmanager
    async def cycle_de_vie(app: FastAPI) -> AsyncIterator[None]:
        tache = asyncio.create_task(_boucle_notifications(app)) if settings.notifications else None
        yield
        if tache:
            tache.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await tache

    app = FastAPI(title="Shifa AI API", version="2.0.0", lifespan=cycle_de_vie,
                  docs_url="/docs" if settings.demo else None, redoc_url=None,
                  openapi_url="/openapi.json" if settings.demo else None)

    db = Database(settings.db_path)
    db.migrer()
    cles = ClesVapid(settings.dossier_cles)
    app.state.settings = settings
    app.state.db = db
    app.state.ia = ia or creer_ia(settings)
    app.state.horloge = horloge or maintenant_local
    app.state.limiteur = Limiteur()
    app.state.cles_vapid = cles
    app.state.envoyer = envoyer or envoyeur_webpush(cles, settings.vapid_contact)
    app.state.tour = lambda pid=None: _tour_immediat(app, pid)

    @app.exception_handler(ErreurMetier)
    async def erreur_metier(_request: Request, e: ErreurMetier) -> JSONResponse:
        return JSONResponse({"detail": e.message}, status_code=e.statut)

    # Le dernier ajouté est le plus extérieur : les en-têtes de sécurité couvrent aussi les refus des deux autres.
    app.add_middleware(TailleMaximale, octets_max=max(settings.taille_max_photo, settings.taille_max_audio) + 64 * 1024)
    app.add_middleware(MemeOrigine)
    app.add_middleware(EnTetesSecurite)
    app.mount("/static", StaticFiles(directory=STATIQUE), name="static")
    for module in (systeme, pages, comptes, patients, mesures, plan, controle, papier, questions, acces, proche,
                   medecin, push):
        app.include_router(module.router)
    return app


def _tour_immediat(app: FastAPI, patient_id: int | None = None) -> int:
    """Pour les tests et la démo : un tour d'envoi tout de suite, éventuellement pour un seul patient."""
    maintenant = app.state.horloge()
    with app.state.db.connexion() as conn:
        return tour(conn, maintenant, app.state.envoyer, patient_id)


def __getattr__(nom: str):
    """« app » est créée au premier accès (uvicorn app.main:app), pas à l'import : les tests n'ouvrent pas shifa.db."""
    if nom == "app":
        globals()["app"] = application = create_app()
        return application
    raise AttributeError(nom)
