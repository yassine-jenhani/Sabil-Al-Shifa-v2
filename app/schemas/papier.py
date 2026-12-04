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


class QuestionPatientIn(BaseModel):
    texte: str = Field(min_length=2, max_length=300)
    original: str | None = Field(None, max_length=600)     # transcription en tunisien, si la question vient de la voix
    origine: Literal["voix", "ecrit"] = "ecrit"
