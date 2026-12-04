"""Corps de requête du profil, du suivi annuel et du classement des médicaments."""
from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class ProfilIn(BaseModel):
    """Mise à jour partielle : seuls les champs envoyés changent."""
    unite: Literal["g/L", "mg/dL"] | None = None
    traitements: list[Literal["insuline", "sulfamides", "autres_comprimes", "regime"]] | None = None
    objectif: Literal["strict", "standard", "allege", "limite"] | None = None
    cible_min: int | None = Field(default=None, ge=40, le=300)
    cible_max: int | None = Field(default=None, ge=40, le=400)
    apres_repas_max: int | None = Field(default=None, ge=60, le=500)
    type_diabete: Literal["type1", "type2"] | None = None
    grossesse: bool | None = None
    annee_naissance: int | None = Field(default=None, ge=1900, le=2100)
    vit_seul: bool | None = None
    affichage: Literal["auto", "grand", "standard"] | None = None

    @model_validator(mode="after")
    def bornes_coherentes(self):
        if self.cible_min is not None and self.cible_max is not None and self.cible_min >= self.cible_max:
            raise ValueError("cible_min doit être inférieur à cible_max")
        return self


class SuiviIn(BaseModel):
    element: str = Field(min_length=1, max_length=40)
    jour: date | None = None                      # absent : aujourd'hui


class NomsIn(BaseModel):
    noms: list[str] = Field(min_length=1, max_length=50)