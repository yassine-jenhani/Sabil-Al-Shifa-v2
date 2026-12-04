from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

from app.domain.controle import CODES_QUESTIONS


class PriseIn(BaseModel):
    code: str = Field(pattern=r"^[a-z0-9_]{1,30}$")
    medicament: str = Field(min_length=1, max_length=60)
    heures: list[str] = Field(min_length=1, max_length=6)
    consigne: str = Field("", max_length=200)          # recopiée de l'ordonnance, jamais calculée
    verifie_par_medecin: bool = False


class PlanIn(BaseModel):
    prises: list[PriseIn] = Field(default_factory=list, max_length=12)
    controles: list[date] = Field(default_factory=list, max_length=20)
    reveil: str = Field("07:00", pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    dejeuner: str = Field("13:00", pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    diner: str = Field("20:00", pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    jours_cycle: int = Field(3, ge=1, le=7)
    rythme_mesures: Literal["cycle_controle", "quotidien"] = "cycle_controle"
    ramadan: Literal["autorise_par_medecin", "deconseille_par_medecin", "non_discute"] = "non_discute"
    delai_aidant_min: int = Field(60, ge=15, le=240)


class PriseStatutIn(BaseModel):
    cle: str = Field(max_length=80)
    statut: Literal["pris", "pas_encore"]


class ReponsesIn(BaseModel):
    reponses: dict[Literal[CODES_QUESTIONS], Literal["oui", "non", "ne_sait_pas"]] = Field(max_length=20)
