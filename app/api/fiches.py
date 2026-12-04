"""Fiches d'information : textes fixes, montrés seulement une fois relus par un médecin si on l'exige."""
from typing import Any

from fastapi import APIRouter

from app.deps import Relectures
from app.domain.fiches import A_RELIRE, FICHES

router = APIRouter(tags=["fiches"])


@router.get("/fiches")
def les_fiches(relectures: Relectures) -> list[dict[str, Any]]:
    relues = relectures()
    return [{"code": c, "titre": t, "texte": x, "relue": c in relues, "valide_par": relues.get(c, A_RELIRE)}
            for c, (t, x) in FICHES.items()]