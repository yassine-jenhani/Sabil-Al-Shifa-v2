"""Formats acceptés pour les identifiants et les secrets."""
import re

PINS_TROP_SIMPLES = {"123456", "654321", "012345", "123123"}


def telephone_normalise(texte: str | None) -> str | None:
    """« +216 20 123 456 » -> « 20123456 ». None si le numéro n'a pas une longueur plausible."""
    chiffres = re.sub(r"\D", "", texte or "")
    if chiffres.startswith("216") and len(chiffres) == 11:
        chiffres = chiffres[3:]
    return chiffres if 8 <= len(chiffres) <= 15 else None


def pin_valide(pin: str | None) -> bool:
    """6 chiffres, pas tous identiques, pas une suite évidente."""
    return bool(re.fullmatch(r"\d{6}", pin or "")) and len(set(pin)) > 1 and pin not in PINS_TROP_SIMPLES


def mot_de_passe_valide(mot_de_passe: str | None) -> bool:
    return 10 <= len(mot_de_passe or "") <= 200


def email_normalise(texte: str | None) -> str | None:
    email = (texte or "").strip().lower()
    return email if re.fullmatch(r"[^@\s]{1,64}@[^@\s]+\.[^@\s]{2,}", email) and len(email) <= 120 else None
