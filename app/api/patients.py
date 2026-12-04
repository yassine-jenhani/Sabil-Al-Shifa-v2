from fastapi import APIRouter, Depends

from app.deps import Conn, Maintenant
from app.repository import patients as depot
from app.schemas.patients import MedicamentsIn, ProfilIn, SuiviIn
from app.security.acces import PatientEcriture, PatientLecture, demo_seulement
from app.services import patients as service

router = APIRouter(tags=["patient"])


@router.post("/patients", dependencies=[Depends(demo_seulement)])
def nouveau_patient(conn: Conn, maintenant: Maintenant, prenom: str = "Patient (fictif)") -> dict:
    """Mode démo seulement : en production, le patient crée son compte sur /inscription."""
    return {"id": depot.creer(conn, prenom[:40], maintenant)}


@router.get("/profil/{pid}")
def le_profil(pid: PatientLecture, conn: Conn, maintenant: Maintenant) -> dict:
    return service.profil_public(conn, pid, maintenant)


@router.put("/profil/{pid}")
def maj_profil(pid: PatientEcriture, p: ProfilIn, conn: Conn) -> dict:
    service.mettre_a_jour_profil(conn, pid, p)
    return {"ok": True}


@router.post("/medicaments/classer")
def classer_medicaments(m: MedicamentsIn) -> dict:
    """Noms lus sur les boîtes -> classes -> traitements du profil. À faire CONFIRMER par le patient."""
    return service.classer_medicaments(m.noms)


@router.get("/suivi/{pid}")
def le_suivi(pid: PatientLecture, conn: Conn, maintenant: Maintenant) -> list[dict]:
    return service.etat_du_suivi(conn, pid, maintenant)


@router.put("/suivi/{pid}")
def noter_suivi(pid: PatientEcriture, s: SuiviIn, conn: Conn, maintenant: Maintenant) -> dict:
    service.noter_suivi(conn, pid, s.element, s.date, maintenant)
    return {"ok": True}
