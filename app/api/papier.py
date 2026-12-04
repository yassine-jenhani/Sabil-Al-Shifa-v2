from typing import Annotated

from fastapi import APIRouter, File, UploadFile

from app.deps import Config, Conn, IADep, Maintenant
from app.schemas.papier import FeuilleIn
from app.security.acces import PatientEcriture
from app.security.fichiers import lire_image
from app.services import papier as service

router = APIRouter(prefix="/papier", tags=["papier"])
Photo = Annotated[UploadFile, File()]


@router.post("/feuille/{pid}")
def lire_la_feuille(pid: PatientEcriture, photo: Photo, conn: Conn, ia: IADep, maintenant: Maintenant,
                    settings: Config) -> dict:
    """L'IA recopie la feuille du contrôle ; le patient coche chaque ligne avant d'enregistrer."""
    image, mime = lire_image(photo, settings.taille_max_photo)
    return service.lire_feuille(conn, ia, pid, image, mime, maintenant)


@router.post("/feuille/{pid}/enregistrer")
def enregistrer_la_feuille(pid: PatientEcriture, f: FeuilleIn, conn: Conn, maintenant: Maintenant) -> dict:
    return service.enregistrer_feuille(conn, pid, f, maintenant)


@router.post("/ordonnance/{pid}")
def lire_l_ordonnance(pid: PatientEcriture, photo: Photo, conn: Conn, ia: IADep, maintenant: Maintenant,
                      settings: Config) -> dict:
    """L'IA recopie l'ordonnance ; les règles proposent un plan à confirmer (aucune dose n'est calculée)."""
    image, mime = lire_image(photo, settings.taille_max_photo)
    return service.lire_ordonnance(conn, ia, pid, image, mime, maintenant)
