from typing import Annotated

from fastapi import APIRouter, Query, Request
from fastapi.responses import HTMLResponse

from app.deps import Conn, Maintenant
from app.schemas.plan import ReponsesIn
from app.security.acces import PatientEcriture, PatientLecture, SessionDep
from app.services import controle as service
from app.web import gabarits

router = APIRouter(tags=["contrôle"])
MOMENTS = (("a_jeun", "À jeun"), ("avant_repas", "Avant repas"), ("apres_repas", "Après repas"), ("coucher", "Coucher"),
           ("nuit", "Nuit"), ("autre", "Autre"))


@router.get("/pre-controle/questions")
def questions_avant_controle() -> dict:
    return service.questions_avant_controle()


@router.put("/pre-controle/{pid}")
def reponses_avant_controle(pid: PatientEcriture, r: ReponsesIn, conn: Conn, maintenant: Maintenant) -> dict:
    return service.noter_reponses(conn, pid, r.reponses, maintenant, "patient")


@router.get("/controle/{pid}")
def le_controle(pid: PatientLecture, conn: Conn, maintenant: Maintenant) -> dict:
    return service.dossier_controle(conn, pid, maintenant)


def page_rapport(request: Request, conn, pid: int, jours: int, maintenant, retour: tuple[str, str] | None,
                 question_possible: bool) -> HTMLResponse:
    """Le lien « retour » est choisi par le serveur (jamais lu dans l'URL : pas de lien piégé)."""
    return gabarits.TemplateResponse(request, "rapport.html", {
        "r": service.donnees_rapport(conn, pid, jours, maintenant), "moments": MOMENTS, "retour": retour,
        "question_possible": question_possible})


@router.get("/rapport/{pid}", response_class=HTMLResponse)
def rapport(request: Request, pid: PatientLecture, conn: Conn, maintenant: Maintenant, sess: SessionDep,
            jours: Annotated[int, Query(ge=1, le=120)] = 14) -> HTMLResponse:
    retour = ("/medecin/tableau", "Mes patients") if sess and sess.role == "medecin" else None
    return page_rapport(request, conn, pid, jours, maintenant, retour, question_possible=True)
