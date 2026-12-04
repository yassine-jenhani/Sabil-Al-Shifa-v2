"""IA utilisée sans clé : l'application reste utilisable (saisie à la main), et le dit."""
from app.domain.carnet_repond import Question
from app.domain.fiches import ChoixFiche
from app.domain.lecture import ILLISIBLE, Lecture
from app.domain.papier import FeuilleLue, OrdonnanceLue
from app.domain.voix import INAUDIBLE, VoixComprise

PROBLEME = "Lecture automatique indisponible : tapez la valeur."


class IAIndisponible:
    def lire_lecteur(self, image: bytes, mime: str) -> Lecture:
        return ILLISIBLE.model_copy(update={"probleme": PROBLEME})

    def lire_feuille(self, image: bytes, mime: str) -> FeuilleLue:
        return FeuilleLue(lisible=False, probleme="Lecture automatique indisponible.")

    def lire_ordonnance(self, image: bytes, mime: str) -> OrdonnanceLue:
        return OrdonnanceLue(lisible=False, probleme="Lecture automatique indisponible.")

    def ecouter(self, audio: bytes, mime: str) -> VoixComprise:
        return INAUDIBLE

    def comprendre_question(self, texte: str) -> Question:
        return Question(intention="hors_perimetre")

    def choisir_fiche(self, question: str) -> ChoixFiche:
        raise RuntimeError("IA indisponible")       # repli par mots-clés dans le domaine

    def rediger(self, consigne: str) -> str:
        raise RuntimeError("IA indisponible")       # pas de synthèse plutôt qu'un texte non vérifié
