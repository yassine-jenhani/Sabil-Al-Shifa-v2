"""Compréhension d'une question de médecin par Gemini (schéma imposé : `Question`)."""
from collections.abc import Callable

from pydantic import SecretStr

from app.domain.carnet_repond import Question

Modele = Callable[[str], Question]          # texte de la question -> Question comprise ; ce que prend comprendre()


def modele_question_gemini(cle: SecretStr | None, modele: str) -> Modele:
    """Construit le modèle de production. Le client Gemini n'est créé qu'au premier appel."""
    client = None

    def comprendre_texte(texte: str) -> Question:
        nonlocal client
        if cle is None:
            raise RuntimeError("Aucune clé Gemini (SHIFA_GEMINI_API_KEY) : question impossible à comprendre.")
        from google import genai
        from google.genai import types
        if client is None:
            client = genai.Client(api_key=cle.get_secret_value())
        rep = client.models.generate_content(
            model=modele,
            contents=f"Question d'un médecin sur un carnet de glycémie : {texte}",
            config=types.GenerateContentConfig(response_mime_type="application/json", response_schema=Question),
        )
        return Question.model_validate_json(rep.text)

    return comprendre_texte