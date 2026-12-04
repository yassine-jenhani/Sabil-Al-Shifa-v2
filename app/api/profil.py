"""Profil du patient, suivi annuel et classement des médicaments."""
from typing import Any

from fastapi import APIRouter, HTTPException

from app.deps import Db, Maintenant, profil_ou_404
from app.domain.medicaments import profil_depuis_noms
from app.domain.profil import Profil
from app.domain.suivi import etat_suivi
from app.repository import mettre_a_jour_profil, noter_suivi, suivi_de, unite_de
from app.schemas.profil import NomsIn, ProfilIn, SuiviIn

router = APIRouter(tags=["profil"])


def _vue(db, pid: int, profil: Profil, annee: int) -> dict[str, Any]:
    return {"traitements": sorted(profil.traitements),
            "cible_a_jeun": list(profil.cible_a_jeun),
            "cible_apres_repas_max": profil.cible_apres_repas_max,
            "objectif": profil.objectif,
            "type_diabete": profil.type_diabete,
            "grossesse": profil.grossesse,
            "annee_naissance": profil.annee_naissance,
            "vit_seul": profil.vit_seul,
            "affichage": profil.affichage,
            "unite": unite_de(db, pid),
            "personnalisation": profil.personnalisation(annee, 0)}     # 0 aidant tant que les aidants ne sont pas portés


@router.get("/profil/{pid}")
def lire_profil(pid: int, db: Db, maintenant: Maintenant) -> dict[str, Any]:
    return _vue(db, pid, profil_ou_404(db, pid), maintenant().year)


@router.put("/profil/{pid}")
def modifier_profil(pid: int, corps: ProfilIn, db: Db, maintenant: Maintenant) -> dict[str, Any]:
    profil_ou_404(db, pid)
    mettre_a_jour_profil(db, pid, **corps.model_dump(exclude_none=True))
    return _vue(db, pid, profil_ou_404(db, pid), maintenant().year)


@router.put("/suivi/{pid}")
def noter(pid: int, corps: SuiviIn, db: Db, maintenant: Maintenant) -> list[dict[str, Any]]:
    profil = profil_ou_404(db, pid)
    aujourdhui = maintenant().date()
    jour = corps.jour or aujourdhui
    if jour > aujourdhui:
        raise HTTPException(422, "La date ne peut pas être dans le futur")
    noter_suivi(db, pid, corps.element, jour)
    return etat_suivi(suivi_de(db, pid), profil.type_diabete, aujourdhui)


@router.get("/suivi/{pid}")
def lire_suivi(pid: int, db: Db, maintenant: Maintenant) -> list[dict[str, Any]]:
    profil = profil_ou_404(db, pid)
    return etat_suivi(suivi_de(db, pid), profil.type_diabete, maintenant().date())


@router.post("/medicaments/classer")
def classer_medicaments(corps: NomsIn) -> dict[str, Any]:
    traitements, reconnus, inconnus = profil_depuis_noms(corps.noms)
    return {"traitements": sorted(traitements),
            "reconnus": [{"nom": n, "classe": c} for n, c in reconnus],
            "inconnus": inconnus}