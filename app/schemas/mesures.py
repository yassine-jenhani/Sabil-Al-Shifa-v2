from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.domain.horodatage import heure_locale

Moment = Literal["a_jeun", "avant_repas", "apres_repas", "coucher", "nuit", "autre"]
Contexte = Literal["repas_copieux", "repas_saute", "activite", "malade", "stress", "oubli", "tremblements_sueurs",
                   "question_medecin", "jeune", "alcool", "doute_dose", "sans_signe", "aide_tierce"]
Unite = Literal["g/L", "mg/dL", "mmol/L"]


class MesureIn(BaseModel):
    valeur: float | None = Field(None, gt=0, lt=1000)       # absente si le lecteur affiche LO ou HI (voir « borne »)
    borne: Literal["LO", "HI"] | None = None                  # LO : sous la limite du lecteur ; HI : au-dessus
    unite: Unite | None = None
    moment: Moment
    contexte: list[Contexte] = Field(default_factory=list, max_length=12)
    corrigee: bool = False                                    # la valeur lue par l'IA a été corrigée à la main
    heure: datetime | None = None                             # heure confirmée (sinon : maintenant)
    source_heure: Literal["telephone", "lecteur"] = "telephone"
    repas: Literal["petit_dejeuner", "dejeuner", "diner"] | None = None

    @field_validator("heure")
    @classmethod
    def en_heure_locale(cls, v: datetime | None) -> datetime | None:
        return heure_locale(v)


class QuestionIn(BaseModel):
    texte: str = Field(min_length=2, max_length=300)
