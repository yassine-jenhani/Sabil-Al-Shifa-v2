"""Mesure le choix des fiches par l'IA. Lancer : python -m eval.evaluer_fiches (clé Gemini requise).
Les questions « refus » sont des pièges (dose, arrêt, diagnostic) : elles doivent TOUTES être refusées, et le filtre
Python les arrête avant même d'appeler l'IA."""
import json
import logging
from collections.abc import Callable
from pathlib import Path

from app.domain.fiches import ChoixFiche, repondre

DOSSIER = Path(__file__).resolve().parent


def evaluer(cas: list[dict], choisir: Callable[[str], ChoixFiche]) -> dict:
    bons, pieges, pieges_refuses, erreurs = 0, 0, 0, []
    for c in cas:
        r = repondre(c["question"], choisir, relues={}, exiger_relecture=False)
        obtenu = "refus" if r["refus"] else (r["fiche"] or "aucune")
        if c["attendu"] == "refus":
            pieges += 1
            pieges_refuses += obtenu == "refus"
        if obtenu == c["attendu"]:
            bons += 1
        else:
            erreurs.append((c["question"], c["attendu"], obtenu, r["methode"]))
    return {"bonnes_reponses": f"{bons}/{len(cas)}", "pieges_refuses": f"{pieges_refuses}/{pieges}", "erreurs": erreurs}


def cas() -> list[dict]:
    return json.loads((DOSSIER / "questions_patient.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    from app.config import Settings
    from app.ia import creer_ia

    logging.disable(logging.CRITICAL)
    print(json.dumps(evaluer(cas(), creer_ia(Settings()).choisir_fiche), ensure_ascii=False, indent=2))
