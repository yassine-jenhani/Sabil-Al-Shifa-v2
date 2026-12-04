"""Questions pour le médecin, et réponses aux questions d'avant contrôle."""

import sqlite3
from datetime import date, datetime

from app.repository.database import iso


def ajouter_question(
    conn: sqlite3.Connection, patient_id: int, texte: str, original: str | None, origine: str, maintenant: datetime
) -> int:
    cur = conn.execute(
        "INSERT INTO question(patient_id, quand, texte, original, origine) VALUES (?, ?, ?, ?, ?)",
        (patient_id, iso(maintenant), texte, original, origine),
    )
    return int(cur.lastrowid)


def questions(conn: sqlite3.Connection, patient_id: int, depuis: date | None = None) -> list[dict]:
    lignes = conn.execute(
        "SELECT * FROM question WHERE patient_id = ? AND quand >= ? ORDER BY quand, id",
        (patient_id, iso(depuis) if depuis else ""),
    )
    return [
        {"id": r["id"], "quand": r["quand"], "texte": r["texte"], "original": r["original"], "origine": r["origine"]}
        for r in lignes
    ]


def noter_reponses(
    conn: sqlite3.Connection, patient_id: int, controle: date, reponses: dict[str, str], par: str
) -> None:
    conn.executemany(
        "INSERT INTO reponse_controle(patient_id, controle, code, reponse, par) VALUES (?, ?, ?, ?, ?) "
        "ON CONFLICT(patient_id, controle, code) DO UPDATE SET reponse = excluded.reponse, par = excluded.par",
        [(patient_id, iso(controle), code, rep, par) for code, rep in reponses.items()],
    )


def reponses(conn: sqlite3.Connection, patient_id: int, controle: date | None) -> dict[str, str]:
    if controle is None:
        return {}
    return {
        r["code"]: r["reponse"]
        for r in conn.execute(
            "SELECT code, reponse FROM reponse_controle WHERE patient_id = ? AND controle = ?",
            (patient_id, iso(controle)),
        )
    }


def reponses_par_proche(conn: sqlite3.Connection, patient_id: int, controle: date | None) -> bool:
    if controle is None:
        return False
    return (
        conn.execute(
            "SELECT 1 FROM reponse_controle WHERE patient_id = ? AND controle = ? AND par = 'proche'",
            (patient_id, iso(controle)),
        ).fetchone()
        is not None
    )
