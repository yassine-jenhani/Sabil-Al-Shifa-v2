"""Questions du patient : pour son médecin (gardées pour le contrôle), ou sur une fiche relue (l'IA choisit, elle
n'écrit jamais la réponse), et message vocal compris par l'IA puis confirmé par le patient."""
import json
import logging
import sqlite3
from datetime import datetime
from pathlib import Path

from app.domain.fiches import A_RELIRE, FICHES, lire_relectures, repondre
from app.domain.voix import interpreter
from app.ia import IA
from app.repository import questions as depot
from app.services.patients import patient_ou_erreur

journal = logging.getLogger("shifa")
MESSAGES = {"ecrit": "Votre question sera montrée à votre médecin au prochain contrôle.",
            "voix": "Votre question sera montrée à votre médecin au prochain contrôle.",
            "proche": "Le médecin la verra au prochain contrôle, avec la mention « posée par le proche »."}


def ajouter_question(conn: sqlite3.Connection, patient_id: int, texte: str, original: str | None, origine: str,
                     maintenant: datetime) -> dict:
    patient_ou_erreur(conn, patient_id)
    qid = depot.ajouter_question(conn, patient_id, texte.strip(), original, origine, maintenant)
    return {"ok": True, "id": qid, "message": MESSAGES[origine]}


def relectures(fichier: Path) -> dict[str, str]:
    """Fiches relues (nom du médecin et date), lues dans le fichier tenu par l'équipe."""
    try:
        return lire_relectures(json.loads(fichier.read_text(encoding="utf-8")))
    except (OSError, ValueError) as e:
        journal.warning("Fichier des relectures illisible (%s) : aucune fiche n'est considérée relue", type(e).__name__)
        return {}


def fiches(relues: dict[str, str]) -> list[dict]:
    return [{"code": c, "titre": t, "texte": x, "relue": c in relues, "valide_par": relues.get(c, A_RELIRE)}
            for c, (t, x) in FICHES.items()]


def question_sur_une_fiche(conn: sqlite3.Connection, ia: IA, patient_id: int, texte: str, relues: dict[str, str],
                           exiger_relecture: bool) -> dict:
    patient_ou_erreur(conn, patient_id)
    return repondre(texte, ia.choisir_fiche, relues, exiger_relecture)          # filtre, IA qui choisit, texte fixe


def ecouter(conn: sqlite3.Connection, ia: IA, patient_id: int, audio: bytes, mime: str) -> dict:
    """L'IA transcrit et traduit ; une règle Python repère les signes graves. Rien n'est enregistré ici."""
    patient_ou_erreur(conn, patient_id)
    return interpreter(ia.ecouter(audio, mime))
