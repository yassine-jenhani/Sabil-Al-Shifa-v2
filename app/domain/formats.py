def g_l(mg: float) -> str:
    """mg/dL -> g/L à la française : 130 -> « 1,30 »."""
    return f"{mg / 100:.2f}".replace(".", ",")

def mg_vers_g_l(mg: float) -> float:
    """mg/dL -> g/L en nombre : 130 -> 1.3."""
    return round(mg / 100, 2)

def prenom_affiche(prenom: str | None, defaut: str = "votre proche") -> str:
    """Prénom tel qu'on l'affiche : sans la mention « (fictif) » des données de démonstration."""
    import re

    return re.sub(r"\s*\((fictif|fictive)\)\s*", " ", prenom or "").strip() or defaut
