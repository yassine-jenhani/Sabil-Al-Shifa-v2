"""Gemini (Google AI Studio) avec sortie JSON imposée par un schéma. Les erreurs (clé, quota, réseau, sortie invalide)
sont journalisées sans données de santé, puis remplacées par une réponse sûre."""
import logging
from typing import TypeVar

from google import genai
from google.genai import types
from pydantic import BaseModel

from app.domain.carnet_repond import Question
from app.domain.fiches import ChoixFiche, sommaire
from app.domain.lecture import CONSIGNE as CONSIGNE_LECTEUR
from app.domain.lecture import ILLISIBLE, Lecture, verifier_lecture
from app.domain.papier import FeuilleLue, OrdonnanceLue
from app.domain.voix import INAUDIBLE, VoixComprise

journal = logging.getLogger("shifa.ia")
T = TypeVar("T", bound=BaseModel)

CONSIGNE_FEUILLE = ("Photo d'une feuille où un médecin a dessiné un tableau de glycémies (jours en lignes, moments en "
                    "colonnes), rempli à la main par un patient. Recopie chaque case remplie dans le schéma. Si tu n'es "
                    "pas certain d'un chiffre, mets lisible = false. N'invente jamais de valeur ni de date.")
CONSIGNE_ORDONNANCE = ("Photo d'une ordonnance. Recopie chaque médicament dans le schéma, tel qu'il est écrit, sans "
                       "corriger l'orthographe. Ne déduis aucun moment ni aucune heure qui ne soient pas écrits. N'invente rien.")
CONSIGNE_VOIX = ("Message vocal d'un patient diabétique, souvent âgé, en tunisien ou en français. Remplis le schéma. "
                 "Ne donne aucun conseil, aucune interprétation médicale. Si tu n'as pas bien entendu, mets audible = false.")
ECHEC_PHOTO = "Lecture impossible, reprenez la photo."


class GeminiIA:
    def __init__(self, cle: str, modele: str):
        self._client = genai.Client(api_key=cle)
        self.modele = modele

    def modeles(self) -> list[str]:
        """Modèles accessibles avec la clé (pour choisir SHIFA_MODELE_IA)."""
        return [m.name for m in self._client.models.list()]

    def _json(self, contenu: list, schema: type[T]) -> T:
        rep = self._client.models.generate_content(
            model=self.modele, contents=contenu,
            config=types.GenerateContentConfig(response_mime_type="application/json", response_schema=schema))
        return schema.model_validate_json(rep.text)

    def _media(self, octets: bytes, mime: str) -> types.Part:
        return types.Part.from_bytes(data=octets, mime_type=mime)

    def lire_lecteur(self, image: bytes, mime: str) -> Lecture:
        try:
            return verifier_lecture(self._json([self._media(image, mime), CONSIGNE_LECTEUR], Lecture))
        except Exception as e:  # noqa: BLE001 : toute panne -> « illisible », jamais un chiffre inventé
            journal.warning("Lecture du lecteur échouée : %s", type(e).__name__)
            return ILLISIBLE

    def lire_feuille(self, image: bytes, mime: str) -> FeuilleLue:
        try:
            return self._json([self._media(image, mime), CONSIGNE_FEUILLE], FeuilleLue)
        except Exception as e:  # noqa: BLE001
            journal.warning("Lecture de la feuille échouée : %s", type(e).__name__)
            return FeuilleLue(lisible=False, probleme=ECHEC_PHOTO)

    def lire_ordonnance(self, image: bytes, mime: str) -> OrdonnanceLue:
        try:
            return self._json([self._media(image, mime), CONSIGNE_ORDONNANCE], OrdonnanceLue)
        except Exception as e:  # noqa: BLE001
            journal.warning("Lecture de l'ordonnance échouée : %s", type(e).__name__)
            return OrdonnanceLue(lisible=False, probleme=ECHEC_PHOTO)

    def ecouter(self, audio: bytes, mime: str) -> VoixComprise:
        try:
            return self._json([self._media(audio, mime), CONSIGNE_VOIX], VoixComprise)
        except Exception as e:  # noqa: BLE001
            journal.warning("Écoute échouée : %s", type(e).__name__)
            return INAUDIBLE

    def comprendre_question(self, texte: str) -> Question:
        # Les erreurs remontent : carnet_repond.comprendre les transforme en « hors périmètre ».
        return self._json([f"Question d'un médecin sur un carnet de glycémie : {texte}"], Question)

    def choisir_fiche(self, question: str) -> ChoixFiche:
        # Les erreurs remontent : fiches.repondre se replie sur les mots-clés.
        return self._json([f"Question d'un patient diabétique (tunisien ou français) : {question}\n"
                           f"Fiches disponibles : {sommaire()}"], ChoixFiche)

    def rediger(self, consigne: str) -> str:
        rep = self._client.models.generate_content(model=self.modele, contents=[consigne])
        return rep.text or ""
