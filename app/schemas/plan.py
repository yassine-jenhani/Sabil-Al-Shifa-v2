"""Corps de requête du plan. Les champs inconnus (depuis, avertissement...) sont ignorés :
le front renvoie tel quel ce que GET /plan lui a donné."""
from datetime import date

from pydantic import BaseModel, Field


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

class AidantIn(BaseModel):
    nom: str = Field(min_length=1, max_length=60)


class CodeAidantIn(BaseModel):
    code: str = Field(min_length=1, max_length=80)


class PriseAidantIn(CodeAidantIn):
    cle: str = Field(min_length=1, max_length=80)
    statut: Literal["pris", "pas_encore"]