"""Plan du médecin : saisi depuis l'ordonnance, jamais interprété."""
from typing import Any

from fastapi import APIRouter, HTTPException

from app.deps import Db, Maintenant, profil_ou_404
from app.domain.plan import TEXTE_PLAN, TEXTE_RAMADAN, Plan, Prise, verifier
from app.repository import enregistrer_plan, plan_de
from app.schemas.plan import PlanIn

router = APIRouter(tags=["plan"])


@router.put("/plan/{pid}")
def modifier_plan(pid: int, corps: PlanIn, db: Db, maintenant: Maintenant) -> dict[str, Any]:
    profil_ou_404(db, pid)
    ancien = plan_de(db, pid)
    donnees = corps.model_dump(exclude={"prises", "controles"})
    plan = Plan(prises=[Prise(**p.model_dump()) for p in corps.prises],
                controles=sorted(corps.controles),
                depuis=ancien.depuis if ancien and ancien.depuis else maintenant().date(),
                **donnees)
    erreurs = verifier(plan)
    if erreurs:
        raise HTTPException(422, erreurs)
    enregistrer_plan(db, pid, plan)
    return {"ok": True, "avertissement": TEXTE_PLAN, "ramadan": TEXTE_RAMADAN[plan.ramadan]}


@router.get("/plan/{pid}")
def lire_plan(pid: int, db: Db) -> dict[str, Any]:
    profil_ou_404(db, pid)
    plan = plan_de(db, pid)
    if plan is None:
        raise HTTPException(404, "Aucun plan enregistré pour ce patient")
    return {**plan.en_dict(), "avertissement": TEXTE_PLAN, "ramadan_texte": TEXTE_RAMADAN[plan.ramadan]}