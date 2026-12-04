"""Qui peut faire quoi. Chaque route déclare explicitement son contrôle d'accès (pas de liste de chemins à tenir à
jour à côté des routes) :
- écriture sur un patient : le patient connecté lui-même (ou le mode démo) ;
- lecture : aussi un médecin à qui le patient a donné un code encore valide ;
- proche : un code de proche actif, envoyé dans l'en-tête X-Code-Proche, avec un nombre d'essais limité par adresse ;
- médecin : une session médecin."""
from typing import Annotated

from fastapi import Depends, Header, Request

from app.deps import Config, Conn, LimiteurDep, Maintenant
from app.repository.acces import CodeAcces
from app.repository.comptes import Session
from app.services import comptes
from app.services.acces import code_valide
from app.services.erreurs import NonAutorise, Refuse, TropDEssais
from app.services.medecin import a_acces

COOKIE = "shifa_session"
CONNEXION_REQUISE = "Connexion requise"


def adresse(request: Request) -> str:
    return request.client.host if request.client else "inconnue"


def session_courante(request: Request, conn: Conn, maintenant: Maintenant) -> Session | None:
    return comptes.session_du_jeton(conn, request.cookies.get(COOKIE), maintenant)


SessionDep = Annotated[Session | None, Depends(session_courante)]


def patient_ecriture(pid: int, sess: SessionDep, settings: Config) -> int:
    """Le patient connecté agit sur SON dossier. -> pid."""
    if settings.demo:
        return pid
    if sess is None:
        raise NonAutorise(CONNEXION_REQUISE)
    if sess.role == "patient" and sess.ref_id == pid:
        return pid
    raise Refuse("Accès refusé à ce dossier.")


def patient_lecture(pid: int, sess: SessionDep, settings: Config, conn: Conn, maintenant: Maintenant) -> int:
    """Le patient, ou un médecin à qui il a donné accès (code de 30 jours encore valide). -> pid."""
    if settings.demo:
        return pid
    if sess is None:
        raise NonAutorise(CONNEXION_REQUISE)
    if (sess.role == "patient" and sess.ref_id == pid) or (
            sess.role == "medecin" and a_acces(conn, sess.ref_id, pid, maintenant)):
        return pid
    raise Refuse("Accès refusé à ce dossier.")


def verifier_code_proche(conn: Conn, code: str, ip: str, limiteur: LimiteurDep, maintenant: Maintenant) -> CodeAcces:
    """Code de proche valide, sinon 403. Les essais ratés sont comptés par adresse : pas de recherche du code à l'aveugle."""
    cle = f"proche:{ip}"
    if limiteur.bloque(cle, maintenant):
        raise TropDEssais("Trop d'essais. Réessayez dans 15 minutes.")
    if not 6 <= len(code.strip()) <= 20:
        limiteur.echec(cle, maintenant)
        raise Refuse("Code du proche manquant ou invalide.")
    try:
        trouve = code_valide(conn, code, "aidant", maintenant)
    except Refuse:
        limiteur.echec(cle, maintenant)
        raise
    return trouve


def proche_courant(request: Request, conn: Conn, limiteur: LimiteurDep, maintenant: Maintenant,
                   x_code_proche: Annotated[str, Header()] = "") -> CodeAcces:
    return verifier_code_proche(conn, x_code_proche, adresse(request), limiteur, maintenant)


def medecin_courant(sess: SessionDep) -> int:
    if sess is None or sess.role != "medecin":
        raise NonAutorise("Connexion médecin requise")
    return sess.ref_id


def demo_seulement(settings: Config) -> None:
    if not settings.demo:
        raise Refuse("Créez un compte sur /inscription.")


PatientEcriture = Annotated[int, Depends(patient_ecriture)]
PatientLecture = Annotated[int, Depends(patient_lecture)]
Proche = Annotated[CodeAcces, Depends(proche_courant)]
Medecin = Annotated[int, Depends(medecin_courant)]
