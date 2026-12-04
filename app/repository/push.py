"""Abonnements aux notifications du téléphone et journal des envois (chaque notification part une seule fois)."""

import json
import sqlite3
from datetime import datetime

from app.repository.database import iso


def abonner(
    conn: sqlite3.Connection, patient_id: int, role: str, code_id: int | None, abonnement: dict, maintenant: datetime
) -> None:
    conn.execute(
        "INSERT INTO abonnement_push(patient_id, role, code_id, endpoint, donnees, cree) VALUES (?, ?, ?, ?, ?, ?) "
        "ON CONFLICT(endpoint) DO UPDATE SET patient_id = excluded.patient_id, role = excluded.role, "
        "code_id = excluded.code_id, donnees = excluded.donnees",
        (patient_id, role, code_id, abonnement["endpoint"], json.dumps(abonnement), iso(maintenant)),
    )


def abonnements(conn: sqlite3.Connection, patient_id: int, role: str) -> list[tuple[int, dict]]:
    """Les abonnements dont le code du proche est encore actif."""
    return [
        (r["id"], json.loads(r["donnees"]))
        for r in conn.execute(
            "SELECT a.id, a.donnees FROM abonnement_push a LEFT JOIN code_acces c ON c.id = a.code_id "
            "WHERE a.patient_id = ? AND a.role = ? AND (a.code_id IS NULL OR c.actif = 1)",
            (patient_id, role),
        )
    ]


def patients_abonnes(conn: sqlite3.Connection) -> list[int]:
    return [
        r["patient_id"] for r in conn.execute("SELECT DISTINCT patient_id FROM abonnement_push ORDER BY patient_id")
    ]


def supprimer(conn: sqlite3.Connection, abonnement_id: int) -> None:
    conn.execute("DELETE FROM abonnement_push WHERE id = ?", (abonnement_id,))


def deja_envoye(conn: sqlite3.Connection, patient_id: int, role: str, cle: str) -> bool:
    return (
        conn.execute(
            "SELECT 1 FROM envoi_push WHERE patient_id = ? AND role = ? AND cle = ?", (patient_id, role, cle)
        ).fetchone()
        is not None
    )


def noter_envoi(conn: sqlite3.Connection, patient_id: int, role: str, cle: str, maintenant: datetime) -> None:
    conn.execute(
        "INSERT OR IGNORE INTO envoi_push(patient_id, role, cle, quand) VALUES (?, ?, ?, ?)",
        (patient_id, role, cle, iso(maintenant)),
    )
