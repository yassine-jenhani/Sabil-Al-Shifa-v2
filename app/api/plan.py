"""Plan du médecin : saisi depuis l'ordonnance, jamais interprété."""
from typing import Any

from fastapi import APIRouter, HTTPException

from app.deps import Db, Maintenant, profil_ou_404
from app.domain.plan import TEXTE_PLAN, TEXTE_RAMADAN, Plan, Prise, verifier
from app.repository import enregistrer_plan, plan_de

from app.domain.plan import lire_cle_prise
from app.repository import noter_prise
from app.schemas.plan import PlanIn, PriseStatutIn
from datetime import date, datetime

from app.domain.encouragements import MESSAGES, VALIDE_PAR, choisir
from app.domain.plan import TEXTE_PLAN, TEXTE_RAMADAN, Plan, Prise, lire_cle_prise, rappels_du_jour, verifier
from app.domain.suivi import etat_suivi
from app.repository import enregistrer_plan, mesures_de, noter_prise, plan_de, prenom_de, prises_de, suivi_de, aidants_de, reponses_de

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

@router.post("/prises/{pid}")
def noter_une_prise(pid: int, corps: PriseStatutIn, db: Db, maintenant: Maintenant) -> dict[str, bool]:
    profil_ou_404(db, pid)
    plan = plan_de(db, pid)
    if plan is None:
        raise HTTPException(404, "Aucun plan enregistré pour ce patient")
    lu = lire_cle_prise(plan, corps.cle)
    if lu is None:
        raise HTTPException(422, "Cette prise ne figure pas dans le plan")
    if lu[1] > maintenant().date():
        raise HTTPException(422, "Prise dans le futur")
    noter_prise(db, pid, corps.cle, corps.statut, corps.par, maintenant())
    return {"ok": True}

@router.get("/aujourdhui/{pid}")
def aujourdhui(pid: int, db: Db, maintenant: Maintenant, jour: date | None = None) -> dict[str, Any]:
    profil = profil_ou_404(db, pid)
    plan = plan_de(db, pid) or Plan()
    now = maintenant()
    jour = jour or now.date()
    mesures, faites = mesures_de(db, pid), prises_de(db, pid)
    suivi = etat_suivi(suivi_de(db, pid), profil.type_diabete, jour)
    code = choisir(plan, jour, mesures, faites)
    controle = plan.prochain_controle(jour)
    return {"jour": jour.isoformat(), "aujourdhui": now.date().isoformat(), "prenom": prenom_de(db, pid),
            "controle": controle.isoformat() if controle else None,
            "rappels": rappels_du_jour(plan, jour, mesures, faites, suivi, maintenant=now),
            "encouragement": {"code": code, **MESSAGES[code], "valide_par": VALIDE_PAR} if code else None,
            "questions_avant_controle": controle is not None and 0 <= (controle - jour).days <= 1,
            "reponses_deja": reponses_de(db, pid, controle),
+            "ramadan": TEXTE_RAMADAN[plan.ramadan], "avertissement": TEXTE_PLAN,
            "personnalisation": profil.personnalisation(now.year, sum(a["actif"] for a in aidants_de(db, pid)))}

def enregistrer_prise(db, pid: int, cle: str, statut: str, par: str, maintenant: datetime) -> None:
    plan = plan_de(db, pid)
    if plan is None:
        raise HTTPException(404, "Aucun plan enregistré pour ce patient")
    lu = lire_cle_prise(plan, cle)
    if lu is None:
        raise HTTPException(422, "Cette prise ne figure pas dans le plan")
    if lu[1] > maintenant.date():
        raise HTTPException(422, "Prise dans le futur")
    noter_prise(db, pid, cle, statut, par, maintenant)

@router.post("/prises/{pid}")
def noter_une_prise(pid: int, corps: PriseStatutIn, db: Db, maintenant: Maintenant) -> dict[str, bool]:
    profil_ou_404(db, pid)
    enregistrer_prise(db, pid, corps.cle, corps.statut, corps.par, maintenant())
    return {"ok": True}