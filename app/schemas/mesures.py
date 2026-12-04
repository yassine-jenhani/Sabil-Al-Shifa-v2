"""Corps de requête des mesures."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel

Moment = Literal["a_jeun", "avant_repas", "apres_repas", "coucher", "nuit", "autre"]
Contexte = Literal["repas_copieux", "repas_saute", "activite", "malade", "stress", "oubli",
                   "tremblements_sueurs", "question_medecin", "jeune",
                   "alcool", "doute_dose",            # facteurs d'hypoglycémie courants
                   "sans_signe", "aide_tierce"]       # questions posées seulement après une valeur basse


class MesureIn(BaseModel):
    patient_id: int
    valeur: float | None = None                       # absent si le lecteur affiche LO ou HI (voir « borne »)
    borne: Literal["LO", "HI"] | None = None          # LO : sous la limite du lecteur ; HI : au-dessus
    unite: str | None = None
    moment: Moment
    contexte: list[Contexte] = []
    corrigee: bool = False                            # le patient a-t-il modifié la lecture de l'IA ?
    heure: datetime | None = None                     # heure confirmée par le patient (sinon : maintenant)
    source_heure: Literal["telephone", "lecteur"] = "telephone"
    repas: Literal["petit_dejeuner", "dejeuner", "diner"] | None = None   # pour le tableau du contrôle