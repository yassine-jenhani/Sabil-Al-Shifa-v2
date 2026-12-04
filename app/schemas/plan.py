"""Corps de requête du plan, des prises, des aidants et des réponses d'avant contrôle."""
from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.domain.controle import CODES_QUESTIONS

class PriseIn(BaseModel):
    code: str
    medicament: str = Field(min_length=1, max_length=100)
    heures: list[str]
    consigne: str = Field(default="", max_length=300)
    verifie_par_medecin: bool = False


class PlanIn(BaseModel):
    prises: list[PriseIn] = Field(default_factory=list, max_length=30)
    controles: list[date] = Field(default_factory=list, max_length=50)
    reveil: str = "07:00"
    dejeuner: str = "13:00"
    diner: str = "20:00"
    jours_cycle: int = 3
    rythme_mesures: str = "cycle_controle"
    ramadan: str = "non_discute"
    delai_aidant_min: int = Field(default=60, ge=0, le=720)

class PriseStatutIn(BaseModel):
    cle: str = Field(min_length=1, max_length=80)
    statut: str = Field(min_length=1, max_length=20)
    par: str = Field(default="patient", max_length=20)

class ReponsesIn(BaseModel):
    reponses: dict[str, Literal["oui", "non", "ne_sait_pas"]] = Field(min_length=1)

    @field_validator("reponses")
    @classmethod
    def codes_connus(cls, v):
        inconnus = set(v) - set(CODES_QUESTIONS)
        if inconnus:
            raise ValueError(f"Question inconnue : {sorted(inconnus)}")
        return v

class AidantIn(BaseModel):
    nom: str = Field(min_length=1, max_length=60)


class CodeAidantIn(BaseModel):
    code: str = Field(min_length=1, max_length=80)


class PriseAidantIn(CodeAidantIn):
    cle: str = Field(min_length=1, max_length=80)
    statut: Literal["pris", "pas_encore"]