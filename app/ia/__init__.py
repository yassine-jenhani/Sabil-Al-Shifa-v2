"""L'IA de Shifa AI, derrière une interface : elle LIT (photo du lecteur, feuille, ordonnance), ÉCOUTE (voix) et
CHOISIT (une fiche, le sens d'une question). Elle ne décide jamais : chaque sortie suit un schéma imposé, puis passe
par des règles Python, et le patient confirme. Toute panne donne une réponse « illisible / inaudible », jamais un
chiffre inventé."""
from app.ia.base import IA
from app.ia.indisponible import IAIndisponible

__all__ = ["IA", "IAIndisponible", "creer_ia"]


def creer_ia(settings) -> IA:
    """Gemini si une clé est configurée ; sinon une IA « indisponible » qui répond toujours « illisible »."""
    if settings.gemini_api_key is None or not settings.gemini_api_key.get_secret_value():
        return IAIndisponible()
    from app.ia.gemini import GeminiIA

    return GeminiIA(settings.gemini_api_key.get_secret_value(), settings.modele_ia)
