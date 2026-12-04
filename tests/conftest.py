"""Outils de test : une fausse IA (aucune clé, aucun réseau), une base temporaire et une horloge fixe."""
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.domain.carnet_repond import Question
from app.domain.fiches import ChoixFiche
from app.domain.lecture import Lecture
from app.domain.papier import CaseLue, FeuilleLue, MedicamentLu, OrdonnanceLue
from app.domain.voix import VoixComprise
from app.main import create_app

MAINTENANT = datetime(2026, 12, 2, 21, 0)
JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 64            # en-tête JPEG valide : seul le type est vérifié
PHOTO = {"photo": ("p.jpg", JPEG, "image/jpeg")}
WEBM = b"\x1a\x45\xdf\xa3" + b"\x00" * 64
PLAN = {"prises": [{"code": "metformine", "medicament": "Metformine 850", "heures": ["08:00", "20:00"],
                    "consigne": "1 cp"}], "controles": ["2026-12-03"]}


@dataclass
class FausseIA:
    lecture: Lecture = field(default_factory=lambda: Lecture(lisible=True, valeur=1.32, unite="g/L", confiance="haute"))
    feuille: FeuilleLue = field(default_factory=lambda: FeuilleLue(lisible=True, cases=[
        CaseLue(jour_ecrit="01/12", colonne="a_jeun", valeur_ecrite="1,45", lisible=True)]))
    ordonnance: OrdonnanceLue = field(default_factory=lambda: OrdonnanceLue(lisible=True, medicaments=[
        MedicamentLu(nom_ecrit="Glucophage 850", moments=["matin"], lisible=True)]))
    voix: VoixComprise = field(default_factory=lambda: VoixComprise(audible=True, transcription="...",
                                                                    traduction_fr="J'ai sauté le déjeuner."))
    question: Question = field(default_factory=lambda: Question(intention="compter_hypos", jours=14))
    fiche: ChoixFiche = field(default_factory=lambda: ChoixFiche(fiche="aucune"))
    texte: str | Callable[[str], str] = ""
    appels: list[str] = field(default_factory=list)

    def lire_lecteur(self, image, mime):
        self.appels.append("lire_lecteur")
        return self.lecture

    def lire_feuille(self, image, mime):
        self.appels.append("lire_feuille")
        return self.feuille

    def lire_ordonnance(self, image, mime):
        self.appels.append("lire_ordonnance")
        return self.ordonnance

    def ecouter(self, audio, mime):
        self.appels.append("ecouter")
        return self.voix

    def comprendre_question(self, texte):
        self.appels.append("comprendre_question")
        return self.question

    def choisir_fiche(self, question):
        self.appels.append("choisir_fiche")
        return self.fiche

    def rediger(self, consigne):
        self.appels.append("rediger")
        return self.texte(consigne) if callable(self.texte) else self.texte


@dataclass
class Banc:
    client: TestClient
    app: object
    ia: FausseIA
    envois: list[tuple[dict, dict]]

    def conn(self):
        return self.app.state.db.connexion()


@pytest.fixture
def banc(tmp_path) -> Callable[..., Banc]:
    """banc(demo=True, **réglages) -> application neuve, base vide, fausse IA, envois de notifications capturés."""
    def fabriquer(demo: bool = True, ia: FausseIA | None = None, maintenant: datetime = MAINTENANT,
                  **reglages) -> Banc:
        envois: list[tuple[dict, dict]] = []

        def envoyer(abonnement, charge):
            envois.append((abonnement, charge))
            return True

        settings = Settings(_env_file=None, demo=demo, db_path=tmp_path / "test.db", dossier_cles=tmp_path,
                            notifications=False, **reglages)
        ia = ia or FausseIA()
        app = create_app(settings, ia=ia, horloge=lambda: maintenant, envoyer=envoyer)
        return Banc(TestClient(app, base_url="http://testserver"), app, ia, envois)
    return fabriquer
