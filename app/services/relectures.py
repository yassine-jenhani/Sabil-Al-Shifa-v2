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
    return {c: f"{v['relu_par']}, le {v['date']}" for c, v in brut.items()
            if c in codes and v.get("relu_par", "").strip() and v.get("date", "").strip()}