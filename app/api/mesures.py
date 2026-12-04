"""Enregistrement d'une mesure confirmée par le patient."""
from typing import Any

from fastapi import APIRouter

from app.deps import Db, Maintenant, profil_ou_404
from app.domain.messages_fixes import alertes_pour
from app.domain.regles import vers_mg_dl
from app.repository import ajouter_mesure, mettre_a_jour_profil, unite_de
from app.schemas.mesures import MesureIn

router = APIRouter(tags=["mesures"])

LECTEUR_LO_MG = 20            # « LO » du lecteur : on garde la borne basse de la plage acceptée
LECTEUR_HI_MG = 600           # « HI » : la borne haute


@router.post("/mesures")
def enregistrer(m: MesureIn, db: Db, maintenant: Maintenant) -> dict[str, Any]:
    profil = profil_ou_404(db, m.patient_id)
    unite_profil = unite_de(db, m.patient_id)
    contexte: list[str] = list(m.contexte)
    if m.borne:                                                    # LO / HI : on garde la borne du lecteur
        mg, douteux = (LECTEUR_LO_MG if m.borne == "LO" else LECTEUR_HI_MG), False
        contexte.append("lecteur_" + m.borne)
    else:
        mg, douteux = vers_mg_dl(m.valeur, m.unite, unite_profil)  # règle
    if mg is None or douteux:
        return {"ok": False, "message": "Valeur ou unité à vérifier avant d'enregistrer."}
    mettre_a_jour_profil(db, m.patient_id, unite=m.unite or unite_profil)      # l'unité confirmée est mémorisée
    mid = ajouter_mesure(db, m.patient_id, m.heure or maintenant(), mg, m.moment, contexte=contexte,
                         corrige=m.corrigee, symptomes="tremblements_sueurs" in m.contexte,
                         source_heure=m.source_heure, repas=m.repas)
    return {"ok": True, "id": f"m{mid}", "mg": mg,
            "alertes": alertes_pour(mg, contexte, profil.traitements)}         # textes fixes