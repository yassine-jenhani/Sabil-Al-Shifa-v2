"""Création de patient."""
from fastapi import APIRouter

from app.deps import Db
from app.repository import creer_patient

router = APIRouter(tags=["patients"])


@router.post("/patients")
def nouveau_patient(db: Db, prenom: str = "Patient fictif") -> dict[str, int]:
    return {"id": creer_patient(db, prenom)}