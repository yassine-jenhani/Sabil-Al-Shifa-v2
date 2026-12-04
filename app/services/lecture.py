"""Lecteur de photo : envoie l'image à Gemini, puis contrôle le résultat avec le domaine.

Toute erreur (clé absente, réseau, quota, sortie invalide) donne « illisible ».
"""
import logging
from collections.abc import Callable

from pydantic import SecretStr

from app.domain.lecture import Lecture, controler, illisible

journal = logging.getLogger("shifa")

CONSIGNE = ("Tu lis l'écran d'un lecteur de glycémie sur la photo. Remplis le schéma. "
            "Si tu n'es pas certain d'un chiffre, mets lisible = false et valeur = null. N'invente jamais de valeur.")

Lecteur = Callable[[bytes, str], Lecture]          # (image, mime_type) -> Lecture : ce que prend creer_app(lire=...)
Appel = Callable[[bytes, str], str]                # (image, mime_type) -> texte JSON renvoyé par le modèle


def lire_avec(appel: Appel, image: bytes, mime_type: str = "image/jpeg") -> Lecture:
    """Appelle le modèle, valide le JSON, contrôle. Ne lève jamais d'exception."""
    try:
        lecture = Lecture.model_validate_json(appel(image, mime_type))
    except Exception:       # volontairement large : quelle que soit la panne, on répond « illisible »
        journal.exception("Lecture IA échouée (clé, nom du modèle, réseau ou sortie invalide ?)")
        return illisible()
    return controler(lecture)


def lecteur_gemini(cle: SecretStr | None, modele: str) -> Lecteur:
    """Construit le lecteur de production. Le client Gemini n'est créé qu'au premier appel."""
    if cle is None:
        journal.warning("Aucune clé Gemini (SHIFA_GEMINI_API_KEY) : toutes les photos seront « illisibles ».")
        return lambda image, mime_type="image/jpeg": illisible()

    client = None

    def appel(image: bytes, mime_type: str) -> str:
        nonlocal client
        from google import genai
        from google.genai import types
        if client is None:
            client = genai.Client(api_key=cle.get_secret_value())
        rep = client.models.generate_content(
            model=modele,
            contents=[types.Part.from_bytes(data=image, mime_type=mime_type), CONSIGNE],
            config=types.GenerateContentConfig(response_mime_type="application/json", response_schema=Lecture),
        )
        return rep.text

    return lambda image, mime_type="image/jpeg": lire_avec(appel, image, mime_type)