"""Codes que le patient donne (proche, médecin) et vue du proche par code dans le corps de la requête (v11)."""
from fastapi import APIRouter, Request

from app.deps import Conn, LimiteurDep, Maintenant
from app.schemas.acces import CodeIn, NomIn, PriseAidantIn
from app.security.acces import PatientEcriture, adresse, verifier_code_proche
from app.services import acces as service

router = APIRouter(tags=["accès"])


@router.post("/aidants/{pid}")
def nouvel_aidant(pid: PatientEcriture, a: NomIn, conn: Conn, maintenant: Maintenant) -> dict:
    return service.creer_code_aidant(conn, pid, a.nom, maintenant)


@router.get("/aidants/{pid}")
def les_aidants(pid: PatientEcriture, conn: Conn) -> list[dict]:
    return service.lister_codes(conn, pid)


@router.post("/aidants/{pid}/{code_id}/revoquer")
def revoquer(pid: PatientEcriture, code_id: int, conn: Conn) -> dict:
    service.revoquer(conn, pid, code_id)
    return {"ok": True}


@router.post("/medecins/{pid}")
def code_medecin(pid: PatientEcriture, a: NomIn, conn: Conn, maintenant: Maintenant) -> dict:
    return service.creer_code_medecin(conn, pid, a.nom, maintenant)


@router.post("/aidant/alertes")
def alertes_pour_aidant(c: CodeIn, request: Request, conn: Conn, limiteur: LimiteurDep, maintenant: Maintenant) -> dict:
    code = verifier_code_proche(conn, c.code, adresse(request), limiteur, maintenant)
    return service.vue_du_proche(conn, code.patient_id, maintenant)


@router.post("/aidant/prise")
def prise_par_aidant(p: PriseAidantIn, request: Request, conn: Conn, limiteur: LimiteurDep,
                     maintenant: Maintenant) -> dict:
    code = verifier_code_proche(conn, p.code, adresse(request), limiteur, maintenant)
    service.prise_par_le_proche(conn, code.patient_id, p.cle, p.statut, maintenant)
    return {"ok": True}
