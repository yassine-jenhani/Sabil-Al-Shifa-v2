"""Feuille de mesures papier : enregistrement des lignes confirmées par le patient."""
from datetime import datetime
from typing import Any

from fastapi import APIRouter

from app.deps import Db, Maintenant, profil_ou_404
from app.domain.papier import heures_par_colonne
from app.domain.plan import CYCLE, Plan, colonne_de
from app.repository import ajouter_mesure, mesures_de, plan_de
from app.schemas.papier import FeuilleIn

router = APIRouter(tags=["papier"])


@router.post("/papier/feuille/{pid}/enregistrer")
def enregistrer_la_feuille(pid: int, corps: FeuilleIn, db: Db, maintenant: Maintenant) -> dict[str, Any]:
    profil_ou_404(db, pid)
    aujourdhui = maintenant().date()
    heures = heures_par_colonne(plan_de(db, pid) or Plan())
    moments = {c[0]: (c[1], c[2]) for c in CYCLE}
    deja = {(m["date"].date(), colonne_de(m)) for m in mesures_de(db, pid)}
    ajoutees, ignorees = [], []
    for ligne in corps.lignes:
        mg = round(ligne.g_l * 100)
        if ligne.jour > aujourdhui or not 20 <= mg <= 600 or (ligne.jour, ligne.colonne) in deja:
            ignorees.append({"jour": ligne.jour.isoformat(), "colonne": ligne.colonne})
            continue
        moment, repas = moments[ligne.colonne]
        quand = datetime.combine(ligne.jour, datetime.strptime(heures[ligne.colonne], "%H:%M").time())
        mid = ajouter_mesure(db, pid, quand, mg, moment, corrige=ligne.corrigee, source_heure="feuille", repas=repas)
        deja.add((ligne.jour, ligne.colonne))
        ajoutees.append(f"m{mid}")
    return {"ok": True, "ajoutees": ajoutees, "ignorees": ignorees,
            "note": "Heure inconnue sur la feuille : l'heure habituelle du moment est utilisée, "
                    "et la mesure est marquée « feuille »."}