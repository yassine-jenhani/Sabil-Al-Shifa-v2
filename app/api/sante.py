"""Contrôle de disponibilité."""
from fastapi import APIRouter

router = APIRouter(tags=["sante"])


@router.get("/sante")
def sante() -> dict[str, bool]:
    return {"ok": True}