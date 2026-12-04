from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

from app.domain.suivi import ELEMENTS
from app.schemas.mesures import Unite


class ProfilIn(BaseModel):
    unite: Unite | None = None
    traitements: list[Literal["insuline", "sulfamides", "autres_comprimes", "regime"]] | None = None
    cible_min: int | None = Field(None, ge=40, le=200)
    cible_max: int | None = Field(None, ge=60, le=300)
    apres_repas_max: int | None = Field(None, ge=100, le=400)
    objectif: Literal["strict", "standard", "allege", "limite"] | None = None     # choisi par le médecin
    type_diabete: Literal["type1", "type2"] | None = None
    grossesse: bool | None = None
    annee_naissance: int | None = Field(None, ge=1900, le=2100)
    vit_seul: bool | None = None
    affichage: Literal["auto", "grand", "standard"] | None = None


class MedicamentsIn(BaseModel):
    noms: list[str] = Field(max_length=20)


class SuiviIn(BaseModel):
    element: Literal[tuple(ELEMENTS)]          # hba1c, fond_oeil, rein, lipides, ecg, pieds, auto_immun
    date: date
