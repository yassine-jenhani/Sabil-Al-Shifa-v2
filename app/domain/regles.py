from datetime import datetime, timedelta
from statistics import mean

MG_DL_PAR_MMOL = 18.0
FACTEUR = {"g/L": 100.0, "mg/dL": 1.0, "mmol/L": MG_DL_PAR_MMOL}  # facteurs de conversion vers mg/dL

MG_MIN_PLAUSIBLE = 20      # hors de cette plage, la valeur est probablement une erreur de lecture
MG_MAX_PLAUSIBLE = 600

SEUIL_HYPO_NIVEAU_1 = 70   # classement ADA 2026
SEUIL_HYPO_NIVEAU_2 = 54

SEUIL_COMA_MG = 30         # sous 0,30 g/L : zone où le risque de coma est décrit
SEUIL_HAUTE_MG = 250       # 2,50 g/L : sous insuline, recherche de cétonurie
SEUIL_TRES_HAUTE_MG = 300  # 3,00 g/L

def unite_a_utiliser(unite_lue: str | None, unite_profil: str | None) -> tuple[str | None, bool]:
    """Retourne (unité retenue, besoin_de_confirmation)."""
    if unite_lue and unite_profil and unite_lue != unite_profil:
        return unite_lue, True                     # le réglage du lecteur a changé ? on demande
    unite = unite_lue or unite_profil
    return unite, unite is None                    # aucune unité connue : on demande


def vers_mg_dl(valeur: float | None, unite: str | None, unite_profil: str | None) -> tuple[int | None, bool]:
    """Retourne (valeur en mg/dL ou None, besoin_de_confirmation)."""
    u = unite if unite in FACTEUR else unite_profil  # l'unité lue prime, sinon celle du profil
    if valeur is None or u not in FACTEUR:
        return None, True
    mg = valeur * FACTEUR[u]
    plausible = MG_MIN_PLAUSIBLE <= mg <= MG_MAX_PLAUSIBLE
    return round(mg), not plausible


def niveau_hypo(mg: float) -> int:
    """Niveau 2 sous 54 mg/dL, niveau 1 sous 70 mg/dL, sinon 0."""
    if mg < SEUIL_HYPO_NIVEAU_2:
        return 2
    if mg < SEUIL_HYPO_NIVEAU_1:
        return 1
    return 0


def carnet(mesures: list[dict], jours: int, maintenant: datetime) -> dict:
    """Tableau jours x moments, comme le carnet papier : {'25/11': {'a_jeun': 1.32, ...}}.
    Si plusieurs mesures au même moment le même jour, la dernière est gardée."""
    debut = maintenant - timedelta(days=jours)
    grille: dict = {}
    for x in sorted(mesures, key=lambda x: x["date"]):
        if x["date"] >= debut:
            jour = x["date"].strftime("%d/%m")
            grille.setdefault(jour, {})[x["moment"]] = round(x["mg"] / 100, 2)
    return grille


def faits_periode(mesures: list[dict], jours: int, maintenant: datetime) -> dict:
    """mesures : liste de dicts {id: 'm12', date: datetime, mg: int, moment: str, contexte: list}.
    Calcule des faits vérifiables, avec les identifiants des mesures sources."""
    debut = maintenant - timedelta(days=jours)
    m = [x for x in mesures if x["date"] >= debut]
    faits: dict = {"periode_jours": jours, "nb_mesures": len(m), "par_moment": {}}
    for moment in sorted({x["moment"] for x in m}):
        sel = [x for x in m if x["moment"] == moment]
        vals = [x["mg"] for x in sel]
        faits["par_moment"][moment] = {
            "nb": len(vals),
            "moyenne_g_l": round(mean(vals) / 100, 2),
            "min_g_l": round(min(vals) / 100, 2),
            "max_g_l": round(max(vals) / 100, 2),
            "ids": [x["id"] for x in sel],
        }
    hypos = [x for x in m if niveau_hypo(x["mg"]) > 0]
    faits["nb_hypos"] = len(hypos)
    faits["hypos"] = [{"id": x["id"], "date": x["date"].strftime("%d/%m %H:%M"),
                       "valeur_g_l": round(x["mg"] / 100, 2), "niveau": niveau_hypo(x["mg"]),
                       "contexte": x.get("contexte", [])}
                      for x in hypos]
    return faits
