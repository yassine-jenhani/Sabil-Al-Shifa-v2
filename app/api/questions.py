from typing import Annotated

from fastapi import APIRouter, File, UploadFile

from app.deps import Config, Conn, IADep, Maintenant
from app.schemas.mesures import QuestionIn
from app.schemas.papier import QuestionPatientIn
from app.security.acces import PatientEcriture
from app.security.fichiers import lire_audio
from app.services import questions as service

router = APIRouter(tags=["questions et voix"])


@router.post("/voix/{pid}")
def message_vocal(pid: PatientEcriture, audio: Annotated[UploadFile, File()], conn: Conn, ia: IADep,
                  settings: Config) -> dict:
    """L'IA transcrit et traduit ; une règle repère les signes graves ; le patient confirme. Le son n'est pas gardé."""
    son, mime = lire_audio(audio, settings.taille_max_audio)
    return service.ecouter(conn, ia, pid, son, mime)


@router.post("/questions-patient/{pid}")
def question_du_patient(pid: PatientEcriture, q: QuestionPatientIn, conn: Conn, maintenant: Maintenant) -> dict:
    return service.ajouter_question(conn, pid, q.texte, q.original, q.origine, maintenant)


@router.get("/fiches")
def les_fiches(settings: Config) -> list[dict]:
    return service.fiches(service.relectures(settings.fichier_relectures))


@router.post("/fiches/question/{pid}")
def question_sur_une_fiche(pid: PatientEcriture, q: QuestionIn, conn: Conn, ia: IADep, settings: Config) -> dict:
    """Filtre (doses, traitement : refus), puis l'IA CHOISIT une fiche relue ; le texte montré est celui de la fiche."""
    return service.question_sur_une_fiche(conn, ia, pid, q.texte, service.relectures(settings.fichier_relectures),
                                          settings.exiger_relecture)
