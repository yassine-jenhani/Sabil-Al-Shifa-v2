"""Questions que le patient veut poser à son médecin au prochain contrôle."""
import sqlite3
from datetime import date, datetime
from typing import Any


def ajouter_question(db: sqlite3.Connection, patient_id: int, texte: str, original: str | None,
                     origine: str, quand: datetime) -> int:
    cur = db.execute("INSERT INTO question_patient(patient_id, quand, texte, original, origine) VALUES (?,?,?,?,?)",
                     (patient_id, quand.isoformat(timespec="minutes"), texte, original, origine))
    db.commit()
    return cur.lastrowid


def questions_de(db: sqlite3.Connection, patient_id: int, depuis: date | None = None) -> list[dict[str, Any]]:
    lignes = db.execute("SELECT * FROM question_patient WHERE patient_id=? ORDER BY quand", (patient_id,)).fetchall()
    return [{"id": r["id"], "quand": r["quand"], "texte": r["texte"], "original": r["original"],
             "origine": r["origine"]}
            for r in lignes if depuis is None or r["quand"][:10] >= depuis.isoformat()]