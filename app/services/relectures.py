"""Lecture du fichier où les médecins notent la relecture des fiches."""
import json
from collections.abc import Collection
from pathlib import Path


def charger_relectures(chemin: Path, codes: Collection[str]) -> dict[str, str]:
    """{code: « Dr X, le JJ/MM/AAAA »} pour les fiches dont la relecture est notée dans le fichier.
    Fichier absent ou illisible : aucune fiche n'est considérée comme relue."""
    try:
        brut = json.loads(chemin.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(brut, dict):
        return {}
    relues = {}
    for code, entree in brut.items():
        if code not in codes or not isinstance(entree, dict):
            continue
        par, jour = entree.get("relu_par"), entree.get("date")
        if isinstance(par, str) and isinstance(jour, str) and par.strip() and jour.strip():
            relues[code] = f"{par.strip()}, le {jour.strip()}"
    return relues