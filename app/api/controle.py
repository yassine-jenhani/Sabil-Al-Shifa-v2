"""Questions d'avant contrôle, questions du patient et dossier du contrôle (ce que voit le médecin)."""
from datetime import datetime
from typing import Any

from fastapi import APIRouter, HTTPException

from app.deps import Db, Maintenant, profil_ou_404
from app.domain.controle import (QUESTIONS, TEXTE_QUESTIONNAIRE, evolution, grille_cycle,
                                 malaises_entre_controles, observance, reponses_lisibles)
from app.domain.plan import TEXTE_RAMADAN, Plan
from app.domain.suivi import etat_suivi
from app.repository import (ajouter_question, mesures_de, noter_reponses, plan_de, prises_de, questions_de,
                            reponses_de, suivi_de)
from app.schemas.plan import ReponsesIn
from app.schemas.question import QuestionPatientIn

router = APIRouter(tags=["controle"])


def dossier_controle(db, pid: int, now: datetime) -> dict[str, Any]:
    """Réutilisé plus tard par /rapport."""
    profil = profil_ou_404(db, pid)
    plan = plan_de(db, pid) or Plan()
    jour = now.date()
    mesures, faites = mesures_de(db, pid), prises_de(db, pid)
    controle = plan.prochain_controle(jour)
    return {"controle": controle.isoformat() if controle else None,
            "tableau": grille_cycle(plan, mesures, controle) if controle else None,
            "evolution": evolution(plan, mesures, jour),
            "malaises": malaises_entre_controles(plan, mesures, jour),
            "prises": observance(plan, faites, jour, now),
            "reponses": reponses_lisibles(reponses_de(db, pid, controle)),
            "questions": questions_de(db, pid, plan.controle_precedent(controle) if controle else None),
            "suivi": etat_suivi(suivi_de(db, pid), profil.type_diabete, jour),
            "ramadan": TEXTE_RAMADAN[plan.ramadan]}


@router.get("/pre-controle/questions")
def questions_avant_controle() -> dict[str, Any]:
    return {"questions": [{"code": c, "texte": t} for c, t, _ in QUESTIONS], "texte": TEXTE_QUESTIONNAIRE}


@router.put("/pre-controle/{pid}")
def reponses_avant_controle(pid: int, corps: ReponsesIn, db: Db, maintenant: Maintenant) -> dict[str, Any]:
    profil_ou_404(db, pid)
    plan = plan_de(db, pid)
    if plan is None:
        raise HTTPException(404, "Aucun plan enregistré pour ce patient")
    controle = plan.prochain_controle(maintenant().date())
    if controle is None:
        raise HTTPException(422, "Aucun contrôle à venir dans le plan")
    noter_reponses(db, pid, controle, corps.reponses)
    return {"ok": True, "controle": controle.isoformat()}


@router.get("/controle/{pid}")
def le_controle(pid: int, db: Db, maintenant: Maintenant) -> dict[str, Any]:
    return dossier_controle(db, pid, maintenant())

@router.post("/questions-patient/{pid}")
def question_du_patient(pid: int, corps: QuestionPatientIn, db: Db, maintenant: Maintenant) -> dict[str, Any]:
    profil_ou_404(db, pid)
    texte = corps.texte.strip()
    if not texte:
        raise HTTPException(422, "Question vide")
    qid = ajouter_question(db, pid, texte, corps.original, corps.origine, maintenant())
    return {"ok": True, "id": qid, "message": "Votre question sera montrée à votre médecin au prochain contrôle."}