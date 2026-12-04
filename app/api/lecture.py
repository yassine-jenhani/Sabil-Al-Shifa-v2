"""Photo du lecteur de glycémie : l'IA lit, les règles décident ce qui doit être confirmé."""
from typing import Any

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.config import TAILLE_MAX
from app.deps import LecteurPhoto, Maintenant
from app.domain.horodatage import choisir_horodatage, interpreter_date_lecteur
from app.domain.messages_fixes import alertes_lecteur
from app.domain.regles import unite_a_utiliser

router = APIRouter(tags=["lecture"])


@router.post("/lire-photo")
async def lire_photo(lire: LecteurPhoto, maintenant: Maintenant, photo: UploadFile = File(...),
                     unite_profil: str | None = Form(None)) -> dict[str, Any]:
    octets = await photo.read()
    if len(octets) > TAILLE_MAX:
        raise HTTPException(413, "Photo trop lourde")
    lecture = lire(octets, photo.content_type or "image/jpeg")                       # IA (vision)
    unite, a_confirmer = unite_a_utiliser(lecture.unite, unite_profil)               # règle
    now = maintenant()
    candidats = interpreter_date_lecteur(lecture.date_heure_brute, now)              # règle (dates ambiguës)
    if len(candidats) == 1:
        dt, source, doute, propositions = choisir_horodatage(candidats[0], now)
    elif len(candidats) == 2:
        dt, source, doute, propositions = now, "telephone", True, [now, *candidats]
    else:
        dt, source, doute, propositions = now, "telephone", False, []
    return {**lecture.model_dump(), "unite": unite, "alertes": alertes_lecteur(lecture.hors_plage),
            "a_confirmer": (a_confirmer or not lecture.lisible or lecture.confiance != "haute"
                            or lecture.hors_plage is not None),
            "heure": {"valeur": dt.isoformat(timespec="minutes"), "source": source, "a_confirmer": doute,
                      "propositions": [p.isoformat(timespec="minutes") for p in propositions]}}