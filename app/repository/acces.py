"""Codes d'accès donnés par le patient : à un proche (sans fin) ou à un médecin (30 jours, lecture seule).
Seule l'empreinte SHA-256 du code est gardée ; le patient peut retirer un code à tout moment."""

import sqlite3
from dataclasses import dataclass
from datetime import datetime

from app.repository.database import iso


@dataclass(frozen=True)
class CodeAcces:
    id: int
    patient_id: int
    role: str
    nom: str
    cree: str
    expire: str | None
    actif: bool


def _code(r: sqlite3.Row) -> CodeAcces:
    return CodeAcces(
        id=r["id"],
        patient_id=r["patient_id"],
        role=r["role"],
        nom=r["nom"],
        cree=r["cree"],
        expire=r["expire"],
        actif=bool(r["actif"]),
    )


def ajouter(
    conn: sqlite3.Connection,
    patient_id: int,
    role: str,
    nom: str,
    empreinte: str,
    maintenant: datetime,
    expire: datetime | None = None,
) -> int:
    cur = conn.execute(
        "INSERT INTO code_acces(patient_id, role, nom, empreinte, cree, expire) VALUES (?, ?, ?, ?, ?, ?)",
        (patient_id, role, nom, empreinte, iso(maintenant), iso(expire) if expire else None),
    )
    return int(cur.lastrowid)


def valide(conn: sqlite3.Connection, empreinte: str, role: str, maintenant: datetime) -> CodeAcces | None:
    """Le code s'il est actif, du bon rôle et non expiré ; sinon None."""
    r = conn.execute(
        "SELECT * FROM code_acces WHERE empreinte = ? AND role = ? AND actif = 1", (empreinte, role)
    ).fetchone()
    if r is None or (r["expire"] and r["expire"] < iso(maintenant)):
        return None
    return _code(r)


def lister(conn: sqlite3.Connection, patient_id: int) -> list[CodeAcces]:
    return [_code(r) for r in conn.execute("SELECT * FROM code_acces WHERE patient_id = ? ORDER BY id", (patient_id,))]


def nombre_aidants_actifs(conn: sqlite3.Connection, patient_id: int) -> int:
    return conn.execute(
        "SELECT COUNT(*) FROM code_acces WHERE patient_id = ? AND role = 'aidant' AND actif = 1", (patient_id,)
    ).fetchone()[0]


def revoquer(conn: sqlite3.Connection, patient_id: int, code_id: int) -> bool:
    cur = conn.execute("UPDATE code_acces SET actif = 0 WHERE id = ? AND patient_id = ?", (code_id, patient_id))
    return cur.rowcount == 1
