"""Comptes patient (téléphone + code secret), comptes médecin, liens médecin-patient et sessions."""

import sqlite3
from dataclasses import dataclass
from datetime import datetime

from app.repository.database import iso


@dataclass(frozen=True)
class Session:
    role: str  # « patient » ou « medecin »
    ref_id: int  # id du patient ou du médecin


def creer_compte_patient(
    conn: sqlite3.Connection, patient_id: int, telephone: str, secret: str, maintenant: datetime
) -> None:
    conn.execute(
        "INSERT INTO compte_patient(patient_id, telephone, secret, cree) VALUES (?, ?, ?, ?)",
        (patient_id, telephone, secret, iso(maintenant)),
    )


def compte_par_telephone(conn: sqlite3.Connection, telephone: str) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM compte_patient WHERE telephone = ?", (telephone,)).fetchone()


def creer_medecin(
    conn: sqlite3.Connection, nom: str, email: str, secret: str, specialite: str, maintenant: datetime
) -> int:
    cur = conn.execute(
        "INSERT INTO medecin(nom, email, secret, specialite, cree) VALUES (?, ?, ?, ?, ?)",
        (nom, email, secret, specialite, iso(maintenant)),
    )
    return int(cur.lastrowid)


def medecin_par_email(conn: sqlite3.Connection, email: str) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM medecin WHERE email = ?", (email,)).fetchone()


def medecin_par_id(conn: sqlite3.Connection, medecin_id: int) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM medecin WHERE id = ?", (medecin_id,)).fetchone()


def lier_medecin(
    conn: sqlite3.Connection, medecin_id: int, patient_id: int, code_id: int, maintenant: datetime
) -> None:
    conn.execute(
        "INSERT INTO lien_medecin(medecin_id, patient_id, code_id, cree) VALUES (?, ?, ?, ?) "
        "ON CONFLICT(medecin_id, patient_id) DO UPDATE SET code_id = excluded.code_id",
        (medecin_id, patient_id, code_id, iso(maintenant)),
    )


def patients_du_medecin(conn: sqlite3.Connection, medecin_id: int, maintenant: datetime) -> list[int]:
    """Seulement les liens dont le code est encore actif et non expiré : le patient garde la main."""
    return [
        r["patient_id"]
        for r in conn.execute(
            "SELECT l.patient_id FROM lien_medecin l JOIN code_acces c ON c.id = l.code_id "
            "WHERE l.medecin_id = ? AND c.actif = 1 AND (c.expire IS NULL OR c.expire >= ?) "
            "ORDER BY l.cree, l.patient_id",
            (medecin_id, iso(maintenant)),
        )
    ]


def ouvrir_session(conn: sqlite3.Connection, empreinte: str, role: str, ref_id: int, expire: datetime) -> None:
    conn.execute(
        "INSERT INTO session(empreinte, role, ref_id, expire) VALUES (?, ?, ?, ?)",
        (empreinte, role, ref_id, iso(expire)),
    )


def session(conn: sqlite3.Connection, empreinte: str, maintenant: datetime) -> Session | None:
    r = conn.execute("SELECT role, ref_id, expire FROM session WHERE empreinte = ?", (empreinte,)).fetchone()
    if r is None or r["expire"] < iso(maintenant):
        return None
    return Session(role=r["role"], ref_id=r["ref_id"])


def fermer_session(conn: sqlite3.Connection, empreinte: str) -> None:
    conn.execute("DELETE FROM session WHERE empreinte = ?", (empreinte,))


def purger_sessions(conn: sqlite3.Connection, maintenant: datetime) -> int:
    return conn.execute("DELETE FROM session WHERE expire < ?", (iso(maintenant),)).rowcount
