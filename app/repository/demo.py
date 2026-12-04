"""Données de démo FICTIVES : le patient Hédi (insuline le soir), 14 jours."""
import random
from datetime import datetime, timedelta

from app import repository as base

GRAINE = 7                                   # mêmes données à chaque fois
NB_JOURS = 14

# (heure, minute, moment, valeur de base en mg/dL, étendue aléatoire en mg/dL)
ROUTINE = (
    (7, 15, "a_jeun", 145, 25),
    (14, 10, "avant_repas", 105, 30),
    (21, 20, "apres_repas", 150, 55),
)

# Deux valeurs basses, qui doivent rester les mesures m43 et m44 (voir test_api)
HYPO_NUIT = {"jours": 3, "heure": 3, "minute": 0, "mg": 52}
HYPO_REPAS_SAUTE = {"jours": 5, "heure": 16, "minute": 30, "mg": 66}

JOURS_DEPUIS_HBA1C = 150                     # plus de 4 mois : à prévoir
JOURS_DEPUIS_FOND_OEIL = 240                 # à jour


def semer(db, maintenant: datetime) -> int:
    """Crée Hédi et ses mesures. Retourne l'id du patient."""
    rnd = random.Random(GRAINE)
    pid = base.creer_patient(db, "Hédi (fictif)", "g/L", {"insuline", "autres_comprimes"})
    for j in range(1, NB_JOURS + 1):
        jour = (maintenant - timedelta(days=j)).replace(second=0, microsecond=0)
        for heure, minute, moment, mg_base, etendue in ROUTINE:
            base.ajouter_mesure(db, pid, jour.replace(hour=heure, minute=minute),
                                mg_base + rnd.randint(0, etendue), moment)
    h = HYPO_NUIT
    base.ajouter_mesure(db, pid, (maintenant - timedelta(days=h["jours"])).replace(hour=h["heure"], minute=h["minute"]),
                        h["mg"], "nuit", symptomes=True)
    h = HYPO_REPAS_SAUTE
    base.ajouter_mesure(db, pid, (maintenant - timedelta(days=h["jours"])).replace(hour=h["heure"], minute=h["minute"]),
                        h["mg"], "avant_repas", contexte=["repas_saute"])
    base.mettre_a_jour_profil(db, pid, type_diabete="type2", objectif="standard")
    base.noter_suivi(db, pid, "hba1c", (maintenant - timedelta(days=JOURS_DEPUIS_HBA1C)).date())
    base.noter_suivi(db, pid, "fond_oeil", (maintenant - timedelta(days=JOURS_DEPUIS_FOND_OEIL)).date())
    return pid