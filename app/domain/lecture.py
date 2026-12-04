"""Lecture de l'écran d'un lecteur de glycémie : schéma imposé au modèle de vision et règle de repli.
Le modèle remplit le schéma ; en cas de doute ou d'erreur, la lecture est « illisible » : jamais de chiffre inventé."""
from typing import Literal

from pydantic import BaseModel, Field


class Lecture(BaseModel):
    lisible: bool = Field(description="false si l'écran n'est pas lisible avec certitude (reflet, flou, coupé, éteint).")
    valeur: float | None = Field(None, description="Nombre affiché tel quel, avec sa virgule. null si illisible, "
                                                   "'LO' ou 'HI'. Ne jamais deviner.")
    unite: Literal["g/L", "mg/dL", "mmol/L"] | None = Field(None, description="Unité affichée, null si elle n'est pas visible.")
    hors_plage: Literal["LO", "HI"] | None = Field(None, description="'LO' ou 'HI' si le lecteur affiche ces mots.")
    confiance: Literal["haute", "moyenne", "basse"] = Field("basse", description="Ta confiance dans la lecture.")
    probleme: str | None = Field(None, description="Une courte phrase si lisible = false (ex. 'reflet sur le chiffre').")
    date_heure_brute: str | None = Field(None, description="Date et heure affichées, recopiées telles quelles "
                                                           "(ex. '11/10 07:42'). null si absentes. Ne jamais deviner.")


CONSIGNE = ("Tu lis l'écran d'un lecteur de glycémie sur la photo. Remplis le schéma. "
            "Si tu n'es pas certain d'un chiffre, mets lisible = false et valeur = null. N'invente jamais de valeur.")

ILLISIBLE = Lecture(lisible=False, confiance="basse", probleme="Lecture impossible, reprenez la photo.")


def verifier_lecture(lecture: Lecture) -> Lecture:
    """Une lecture sans valeur ni borne LO/HI est illisible, même si le modèle dit le contraire."""
    if not lecture.lisible or (lecture.valeur is None and lecture.hors_plage is None):
        return Lecture(lisible=False, confiance="basse", probleme=lecture.probleme or "Écran illisible.")
    return lecture
