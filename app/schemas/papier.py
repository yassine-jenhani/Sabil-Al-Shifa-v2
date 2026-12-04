"""Corps de requête de la feuille de mesures recopiée du papier."""
from datetime import date
from typing import Literal

from pydantic import BaseModel, Field


class LigneFeuilleIn(BaseModel):
    jour: date
    colonne: Literal["a_jeun", "avant_dejeuner", "apres_dejeuner", "avant_diner", "apres_diner"]
    g_l: float = Field(gt=0, lt=10)
    corrigee: bool = False


class FeuilleIn(BaseModel):
    lignes: list[LigneFeuilleIn] = Field(min_length=1, max_length=60)