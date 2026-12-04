from datetime import date

from fastapi import APIRouter

from app.deps import Conn, Maintenant
from app.schemas.plan import PlanIn, PriseStatutIn
from app.security.acces import PatientEcriture, PatientLecture
from app.services import plan as service

router = APIRouter(tags=["plan"])


@router.get("/plan/{pid}")
def le_plan(pid: PatientLecture, conn: Conn) -> dict:
    return service.plan_du_patient(conn, pid)


@router.put("/plan/{pid}")
def maj_plan(pid: PatientEcriture, p: PlanIn, conn: Conn, maintenant: Maintenant) -> dict:
    """Le plan est recopié de l'ordonnance (jamais calculé)."""
    return service.enregistrer_plan(conn, pid, p, maintenant)


@router.get("/aujourdhui/{pid}")
def aujourdhui(pid: PatientLecture, conn: Conn, maintenant: Maintenant, jour: date | None = None) -> dict:
    return service.aujourdhui(conn, pid, jour, maintenant)


@router.post("/prises/{pid}")
def prise(pid: PatientEcriture, s: PriseStatutIn, conn: Conn, maintenant: Maintenant) -> dict:
    service.noter_prise(conn, pid, s.cle, s.statut, "patient", maintenant)
    return {"ok": True}
