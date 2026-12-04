from fastapi import APIRouter, Request

from app.deps import Conn, EnvoyeurDep, LimiteurDep, Maintenant
from app.schemas.acces import AbonnementAidantIn, AbonnementIn
from app.security.acces import PatientEcriture, adresse, verifier_code_proche
from app.services import notifications as service

router = APIRouter(tags=["notifications"])


@router.get("/push/cle")
def cle_publique(request: Request) -> dict:
    return {"cle": request.app.state.cles_vapid.publique()}


@router.post("/push/abonner/{pid}")
def abonner_patient(pid: PatientEcriture, a: AbonnementIn, conn: Conn, maintenant: Maintenant) -> dict:
    service.abonner(conn, pid, "patient", None, a.abonnement, maintenant)
    return {"ok": True}


@router.post("/aidant/abonner")
def abonner_aidant(a: AbonnementAidantIn, request: Request, conn: Conn, limiteur: LimiteurDep,
                   maintenant: Maintenant) -> dict:
    code = verifier_code_proche(conn, a.code, adresse(request), limiteur, maintenant)
    service.abonner(conn, code.patient_id, "aidant", code.id, a.abonnement, maintenant)
    return {"ok": True}


@router.post("/push/essai/{pid}")
def notification_d_essai(pid: PatientEcriture, conn: Conn, envoyer: EnvoyeurDep) -> dict:
    return {"envoyees": service.essai(conn, pid, envoyer)}
