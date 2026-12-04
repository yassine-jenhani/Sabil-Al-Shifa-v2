"""Ce qu'il faut envoyer sur le téléphone, et à qui (règles pures, testables, aucun envoi ici).
- Le patient : ses rappels arrivés à échéance dans les 3 dernières heures et pas encore faits.
- Le proche : les alertes du moment (valeur basse, prise non confirmée, mesures manquantes, contrôle demain).
Les textes sont ceux des rappels et des alertes fixes ; aucun n'est écrit par l'IA."""
import hashlib
from datetime import datetime, timedelta

from app.domain.aidant import alertes_aidant
from app.domain.plan import Plan, rappels_du_jour

FENETRE = timedelta(hours=3)          # à l'activation, on n'envoie pas les rappels de plus de 3 h
TITRES_AIDANT = {"valeur_basse": "{p} : sucre bas", "prise_non_confirmee": "{p} : prise non confirmée",
                 "cycle_incomplet": "{p} : mesures manquantes", "controle_demain": "{p} : contrôle demain"}


def cle(*parties: str) -> str:
    return hashlib.sha256("|".join(parties).encode()).hexdigest()[:24]


def a_envoyer(plan: Plan, prenom: str, mesures: list[dict], faites: dict[str, str], maintenant: datetime,
              roles: tuple[str, ...] = ("patient", "aidant")) -> list[tuple[str, str, dict]]:
    """-> liste de (rôle, clé d'envoi unique, charge de la notification)."""
    out = []
    if "patient" in roles:
        for r in rappels_du_jour(plan, maintenant.date(), mesures, faites, (), maintenant=maintenant):
            heure = datetime.combine(maintenant.date(), datetime.strptime(r["heure"], "%H:%M").time())  # noqa: DTZ007
            if r["fait"] or not heure <= maintenant < heure + FENETRE:
                continue
            out.append(("patient", r["cle"], {"titre": f"{r['heure']} : {r['titre']}", "corps": r["texte"],
                                              "cle": r["cle"], "url": None}))
    if "aidant" in roles:
        for a in alertes_aidant(plan, prenom, mesures, faites, maintenant):
            k = cle(maintenant.date().isoformat(), a["type"], a["texte"])
            out.append(("aidant", k, {"titre": TITRES_AIDANT[a["type"]].format(p=prenom), "corps": a["texte"],
                                      "cle": k, "url": "/aidant"}))
    return out
