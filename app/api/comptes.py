from datetime import timedelta

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from app.config import Settings
from app.deps import Config, Conn, LimiteurDep, Maintenant
from app.schemas.comptes import ConnexionIn, ConnexionMedecinIn, InscriptionIn, InscriptionMedecinIn
from app.security.acces import COOKIE
from app.services import comptes as service
from app.services.comptes import SessionOuverte

router = APIRouter(prefix="/api", tags=["comptes"])


def _duree(settings: Settings) -> timedelta:
    return timedelta(days=settings.duree_session_jours)


def _avec_cookie(s: SessionOuverte, settings: Settings) -> JSONResponse:
    """Cookie HttpOnly (illisible par les scripts), SameSite=Strict (pas envoyé depuis un autre site)."""
    reponse = JSONResponse({"ok": True, "redirection": s.redirection})
    reponse.set_cookie(COOKIE, s.jeton, max_age=int(_duree(settings).total_seconds()), httponly=True, samesite="strict",
                       secure=settings.cookie_secure, path="/")
    return reponse


@router.post("/inscription")
def inscription(i: InscriptionIn, conn: Conn, maintenant: Maintenant, settings: Config):
    resultat = service.inscrire_patient(conn, i, _duree(settings), maintenant)
    return _avec_cookie(resultat, settings) if isinstance(resultat, SessionOuverte) else resultat


@router.post("/connexion")
def connexion(c: ConnexionIn, conn: Conn, limiteur: LimiteurDep, maintenant: Maintenant, settings: Config):
    return _avec_cookie(service.connecter_patient(conn, c, limiteur, _duree(settings), maintenant), settings)


@router.post("/medecin/inscription")
def inscription_medecin(i: InscriptionMedecinIn, conn: Conn, maintenant: Maintenant, settings: Config):
    return _avec_cookie(service.inscrire_medecin(conn, i, _duree(settings), maintenant), settings)


@router.post("/medecin/connexion")
def connexion_medecin(c: ConnexionMedecinIn, conn: Conn, limiteur: LimiteurDep, maintenant: Maintenant,
                      settings: Config):
    return _avec_cookie(service.connecter_medecin(conn, c, limiteur, _duree(settings), maintenant), settings)


@router.post("/deconnexion")
def deconnexion(request: Request, conn: Conn) -> JSONResponse:
    service.deconnecter(conn, request.cookies.get(COOKIE))
    reponse = JSONResponse({"ok": True})
    reponse.delete_cookie(COOKIE, path="/")
    return reponse
