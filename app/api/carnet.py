"""Lecture du carnet : grille, observations, questions du médecin et synthèse."""
from dataclasses import asdict
from typing import Any

from fastapi import APIRouter

from app.deps import Db, Maintenant, ModeleQuestion, ModeleTexte, profil_ou_404
from app.domain.carnet_repond import comprendre, repondre
from app.domain.clinique import lire_carnet
from app.domain.regles import carnet, faits_periode
from app.domain.synthese import rediger_synthese
from app.schemas.question import QuestionIn
from app.repository import mesures_de, plan_de

router = APIRouter(tags=["carnet"])


@router.get("/carnet/{pid}")
def lire_le_carnet(pid: int, db: Db, maintenant: Maintenant, jours: int = 14) -> dict[str, Any]:
    profil_ou_404(db, pid)
    return carnet(mesures_de(db, pid), jours, maintenant())


@router.get("/resume/{pid}")
def resume(pid: int, db: Db, maintenant: Maintenant, jours: int = 14) -> list[dict[str, Any]]:
    profil = profil_ou_404(db, pid)
    plan = plan_de(db, pid)
    rythme = plan.rythme_mesures if plan else None      # « cycle_controle » : pas d'alerte « carnet peu rempli »
    observations = lire_carnet(mesures_de(db, pid), profil, maintenant=maintenant(), jours=jours, rythme=rythme)
    return [asdict(o) for o in observations]


@router.post("/question/{pid}")
def poser_question(pid: int, q: QuestionIn, db: Db, maintenant: Maintenant,
                   modele: ModeleQuestion) -> dict[str, Any]:
    profil = profil_ou_404(db, pid)
    comprise = comprendre(q.texte, modele)                                  # IA, avec filtre Python avant
    reponse, sources = repondre(comprise, mesures_de(db, pid), maintenant=maintenant(),
                                cible_max=profil.cible_a_jeun[1])
    return {"reponse": reponse, "sources": sources}


@router.get("/synthese/{pid}")
def synthese(pid: int, db: Db, maintenant: Maintenant, texte: ModeleTexte, jours: int = 14) -> dict[str, Any]:
    profil_ou_404(db, pid)
    faits = faits_periode(mesures_de(db, pid), jours, maintenant())
    redigee = rediger_synthese(faits, appeler=texte) if texte else None     # None : pas de modèle, ou chiffre non vérifié
    return {"faits": faits, "synthese": redigee}