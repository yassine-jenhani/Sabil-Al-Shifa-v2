from dataclasses import asdict
from typing import Annotated

from fastapi import APIRouter, File, Query, UploadFile

from app.deps import Config, Conn, IADep, Maintenant
from app.schemas.mesures import MesureIn, QuestionIn
from app.security.acces import PatientEcriture, PatientLecture
from app.security.fichiers import lire_image
from app.services import mesures as service

router = APIRouter(tags=["mesures"])
Jours = Annotated[int, Query(ge=1, le=120)]


@router.post("/lire-photo/{pid}")
def lire_photo(pid: PatientEcriture, photo: Annotated[UploadFile, File()], conn: Conn, ia: IADep,
               maintenant: Maintenant, settings: Config) -> dict:
    """L'IA recopie l'écran du lecteur ; rien n'est enregistré avant la confirmation du patient."""
    image, mime = lire_image(photo, settings.taille_max_photo)
    return service.lire_photo(conn, ia, pid, image, mime, maintenant)


@router.post("/mesures/{pid}")
def enregistrer(pid: PatientEcriture, m: MesureIn, conn: Conn, maintenant: Maintenant) -> dict:
    return service.enregistrer(conn, pid, m, maintenant)


@router.get("/carnet/{pid}")
def le_carnet(pid: PatientLecture, conn: Conn, maintenant: Maintenant, jours: Jours = 14) -> dict:
    return service.carnet_du_patient(conn, pid, jours, maintenant)


@router.get("/resume/{pid}")
def resume(pid: PatientLecture, conn: Conn, maintenant: Maintenant, jours: Jours = 14) -> list[dict]:
    return [asdict(o) for o in service.observations(conn, pid, jours, maintenant)]


@router.post("/question/{pid}")
def question(pid: PatientLecture, q: QuestionIn, conn: Conn, ia: IADep, maintenant: Maintenant) -> dict:
    """Le modèle comprend la question ; Python calcule la réponse et cite les mesures."""
    return service.question_sur_le_carnet(conn, ia, pid, q.texte, maintenant)


@router.get("/synthese/{pid}")
def synthese(pid: PatientLecture, conn: Conn, ia: IADep, maintenant: Maintenant, jours: Jours = 14) -> dict:
    return service.synthese(conn, ia, pid, jours, maintenant)
