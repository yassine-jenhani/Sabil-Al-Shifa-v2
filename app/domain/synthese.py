"""Synthèse de 5 phrases pour le médecin. L'IA reformule des FAITS déjà calculés ; tout nombre absent des faits la fait rejeter.
Ce module ne fait aucun appel réseau : la fonction qui interroge le modèle est fournie par l'appelant."""
import json
import re
from collections.abc import Callable

CONSIGNE = """Tu rédiges une synthèse pour un médecin, en français, à partir UNIQUEMENT des faits JSON ci-dessous.
Règles :
- 5 phrases maximum, factuelles, sans interprétation médicale, sans conseil, sans diagnostic.
- N'utilise que des nombres présents dans les faits.
- Termine chaque phrase par les identifiants des mesures concernées entre crochets, par exemple [m12, m15].
Faits : {faits}"""

CLES_SANS_NOMBRES = {"id", "ids"}      # un identifiant « m12 » ne doit autoriser aucun nombre


def _extraire(texte: str) -> set[float]:
    return {float(n.replace(",", ".")) for n in re.findall(r"\d+(?:[.,]\d+)?", texte)}


def nombres(texte: str) -> set[float]:
    """Nombres écrits dans une synthèse, sans les références [m12, m15]."""
    return _extraire(re.sub(r"\[[^\]]*\]", " ", texte))


def nombres_des_faits(faits) -> set[float]:
    """Tous les nombres des faits (valeurs, comptes, dates), sauf ceux des identifiants de mesures."""
    if isinstance(faits, dict):
        return set().union(*(nombres_des_faits(v) for cle, v in faits.items() if cle not in CLES_SANS_NOMBRES))
    if isinstance(faits, list | tuple):
        return set().union(*(nombres_des_faits(v) for v in faits))
    if isinstance(faits, bool):
        return set()
    if isinstance(faits, int | float):
        return {float(faits)}
    return _extraire(str(faits))


def chiffres_ok(texte: str, faits: dict) -> bool:
    """Vrai si chaque nombre écrit dans la synthèse existe dans les faits (contrôle anti-invention)."""
    return nombres(texte) <= nombres_des_faits(faits)


def rediger_synthese(faits: dict, *, appeler: Callable[[str], str], essais: int = 2) -> str | None:
    """appeler(prompt) -> texte. Retourne None si aucun essai ne passe le contrôle (ou si l'appel échoue)."""
    donnees = json.dumps(faits, ensure_ascii=False, default=str)
    for _ in range(essais):
        try:
            texte = appeler(CONSIGNE.format(faits=donnees)).strip()
        except Exception:
            return None
        if chiffres_ok(texte, faits):
            return texte
    return None  # l'app n'affiche alors que les observations brutes, sans texte généré