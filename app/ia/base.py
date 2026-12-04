"""Ce que l'application attend d'une IA. Les tests utilisent une fausse IA ; la production utilise Gemini."""
from typing import Protocol

from app.domain.carnet_repond import Question
from app.domain.fiches import ChoixFiche
from app.domain.lecture import Lecture
from app.domain.papier import FeuilleLue, OrdonnanceLue
from app.domain.voix import VoixComprise


class IA(Protocol):
    def lire_lecteur(self, image: bytes, mime: str) -> Lecture: ...

    def lire_feuille(self, image: bytes, mime: str) -> FeuilleLue: ...

    def lire_ordonnance(self, image: bytes, mime: str) -> OrdonnanceLue: ...

    def ecouter(self, audio: bytes, mime: str) -> VoixComprise: ...

    def comprendre_question(self, texte: str) -> Question: ...

    def choisir_fiche(self, question: str) -> ChoixFiche: ...

    def rediger(self, consigne: str) -> str: ...
