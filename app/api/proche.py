"""Le proche gestionnaire (patient sans smartphone). Il s'identifie avec le code que le patient lui a donné (en-tête
X-Code-Proche). Tout ce qu'il saisit est marqué « proche » et apparaît comme tel dans le rapport du médecin."""
from typing import Annotated

from fastapi import APIRouter, File, UploadFile

from app.deps import Config, Conn, IADep, Maintenant
from app.schemas.mesures import MesureIn
from app.schemas.papier import FeuilleIn, QuestionPatientIn
from app.schemas.plan import PlanIn, ReponsesIn
from app.security.acces import Proche
from app.security.fichiers import lire_image
from app.services import controle, mesures, papier, plan, questions

router = APIRouter(prefix="/proche", tags=["proche"])
Photo = Annotated[UploadFile, File()]


@router.post("/lire-photo")
def lire_photo(proche: Proche, photo: Photo, conn: Conn, ia: IADep, maintenant: Maintenant, settings: Config) -> dict:
    image, mime = lire_image(photo, settings.taille_max_photo)
    return mesures.lire_photo(conn, ia, proche.patient_id, image, mime, maintenant, pour_proche=True)


@router.post("/mesures")
def enregistrer_mesure(proche: Proche, m: MesureIn, conn: Conn, maintenant: Maintenant) -> dict:
    return mesures.enregistrer(conn, proche.patient_id, m, maintenant, saisi_par="proche")


@router.post("/papier/feuille")
def lire_feuille(proche: Proche, photo: Photo, conn: Conn, ia: IADep, maintenant: Maintenant, settings: Config) -> dict:
    image, mime = lire_image(photo, settings.taille_max_photo)
    return papier.lire_feuille(conn, ia, proche.patient_id, image, mime, maintenant)


@router.post("/papier/feuille/enregistrer")
def enregistrer_feuille(proche: Proche, f: FeuilleIn, conn: Conn, maintenant: Maintenant) -> dict:
    return papier.enregistrer_feuille(conn, proche.patient_id, f, maintenant, saisi_par="proche")


@router.post("/papier/ordonnance")
def lire_ordonnance(proche: Proche, photo: Photo, conn: Conn, ia: IADep, maintenant: Maintenant,
                    settings: Config) -> dict:
    image, mime = lire_image(photo, settings.taille_max_photo)
    return papier.lire_ordonnance(conn, ia, proche.patient_id, image, mime, maintenant)


@router.get("/plan")
def le_plan(proche: Proche, conn: Conn) -> dict:
    return plan.plan_du_patient(conn, proche.patient_id)


@router.put("/plan")
def maj_plan(proche: Proche, p: PlanIn, conn: Conn, maintenant: Maintenant) -> dict:
    return plan.enregistrer_plan(conn, proche.patient_id, p, maintenant, saisi_par="proche")


@router.put("/pre-controle")
def reponses(proche: Proche, r: ReponsesIn, conn: Conn, maintenant: Maintenant) -> dict:
    return controle.noter_reponses(conn, proche.patient_id, r.reponses, maintenant, "proche")


@router.post("/questions")
def question(proche: Proche, q: QuestionPatientIn, conn: Conn, maintenant: Maintenant) -> dict:
    return questions.ajouter_question(conn, proche.patient_id, q.texte, q.original, "proche", maintenant)
