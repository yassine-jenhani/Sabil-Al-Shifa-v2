"""Proches : codes d'accès, alertes et confirmation de prise par l'aidant."""
from typing import Any

from fastapi import APIRouter, HTTPException

from app.api.plan import enregistrer_prise
from app.deps import Db, Maintenant, profil_ou_404
from app.domain.aidant import alertes_aidant, empreinte, nouveau_code
from app.domain.plan import Plan, rappels_du_jour
from app.repository import (aidant_par_empreinte, aidants_de, ajouter_aidant, mesures_de, plan_de, prenom_de,
                            prises_de, revoquer_aidant)
from app.schemas.plan import AidantIn, CodeAidantIn, PriseAidantIn

router = APIRouter(tags=["aidants"])


@router.post("/aidants/{pid}")
def nouvel_aidant(pid: int, corps: AidantIn, db: Db, maintenant: Maintenant) -> dict[str, Any]:
    profil_ou_404(db, pid)
    code = nouveau_code()
    aid = ajouter_aidant(db, pid, corps.nom, empreinte(code), maintenant())
    return {"id": aid, "code": code,
            "avertissement": "Ce code n'est affiché qu'une fois. Donnez-le seulement à une personne de confiance ; "
                             "vous pouvez le révoquer à tout moment."}


@router.get("/aidants/{pid}")
def les_aidants(pid: int, db: Db) -> list[dict[str, Any]]:
    profil_ou_404(db, pid)
    return aidants_de(db, pid)


@router.post("/aidants/{pid}/{aid}/revoquer")
def revoquer(pid: int, aid: int, db: Db) -> dict[str, bool]:
    profil_ou_404(db, pid)
    if not revoquer_aidant(db, pid, aid):
        raise HTTPException(404, "Aidant inconnu")
    return {"ok": True}


def aidant_ou_403(db, code: str, maintenant):
    r = aidant_par_empreinte(db, empreinte(code), maintenant=maintenant)
    if r is None:
        raise HTTPException(403, "Code invalide ou révoqué")
    return r


@router.post("/aidant/alertes")
def alertes_pour_aidant(corps: CodeAidantIn, db: Db, maintenant: Maintenant) -> dict[str, Any]:
    now = maintenant()
    pid = aidant_ou_403(db, corps.code, now)["patient_id"]
    prenom = prenom_de(db, pid)
    plan = plan_de(db, pid) or Plan()
    mesures, faites = mesures_de(db, pid), prises_de(db, pid)
    return {"patient": prenom, "alertes": alertes_aidant(plan, prenom, mesures, faites, now),
            "rappels": rappels_du_jour(plan, now.date(), mesures, faites, (), maintenant=now)}


@router.post("/aidant/prise")
def prise_par_aidant(corps: PriseAidantIn, db: Db, maintenant: Maintenant) -> dict[str, bool]:
    now = maintenant()
    pid = aidant_ou_403(db, corps.code, now)["patient_id"]
    enregistrer_prise(db, pid, corps.cle, corps.statut, "aidant", now)
    return {"ok": True}