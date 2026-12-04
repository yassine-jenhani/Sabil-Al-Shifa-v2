"""Résultat de la lecture d'un écran de lecteur de glycémie, et contrôle de ce résultat.

Le modèle remplit ce schéma ; en cas de doute, la lecture est « illisible » : jamais de chiffre inventé.
"""
from typing import Literal

from pydantic import BaseModel, Field


class Lecture(BaseModel):
    lisible: bool = Field(description="false si l'écran n'est pas lisible avec certitude (reflet, flou, coupé, éteint).")
    valeur: float | None = Field(None, description="Nombre affiché tel quel, avec sa virgule. null si illisible, 'LO' ou 'HI'. Ne jamais deviner.")
    unite: Literal["g/L", "mg/dL", "mmol/L"] | None = Field(None, description="Unité affichée à l'écran. null si elle n'est pas visible.")
    hors_plage: Literal["LO", "HI"] | None = Field(None, description="'LO' ou 'HI' si le lecteur affiche ces mots à la place d'un chiffre.")
    confiance: Literal["haute", "moyenne", "basse"] = Field("basse", description="Ta confiance dans la lecture.")
    probleme: str | None = Field(None, description="Une courte phrase si lisible = false (par ex. 'reflet sur le chiffre').")
    date_heure_brute: str | None = Field(None, description="Date et heure affichées, recopiées telles quelles (ex. '11/10 07:42'). null si absentes ou illisibles. Ne jamais deviner.")


MESSAGE_REPRISE = "Lecture impossible, reprenez la photo."


def illisible(probleme: str = MESSAGE_REPRISE) -> Lecture:
    return Lecture(lisible=False, confiance="basse", probleme=probleme)


def controler(lecture: Lecture) -> Lecture:
    """Dernier filet : tout ce qui n'est pas sûr devient « illisible »."""
    if not lecture.lisible or (lecture.valeur is None and lecture.hors_plage is None):
        return illisible(lecture.probleme or "Écran illisible.")
    if lecture.valeur is not None and lecture.hors_plage is not None:
        return illisible("Lecture contradictoire, reprenez la photo.")
    return lecture