"""Plan de traitement recopié de l'ordonnance, et prises déclarées."""

import json
import sqlite3
from datetime import datetime

from app.domain.plan import Plan
from app.repository.database import iso


def enregistrer(conn: sqlite3.Connection, patient_id: int, plan: Plan, maintenant: datetime) -> None:
    conn.execute(
        "INSERT INTO plan(patient_id, donnees, maj) VALUES (?, ?, ?) "
        "ON CONFLICT(patient_id) DO UPDATE SET donnees = excluded.donnees, maj = excluded.maj",
        (patient_id, json.dumps(plan.en_dict(), ensure_ascii=False), iso(maintenant)),
    )


def lire(conn: sqlite3.Connection, patient_id: int) -> Plan | None:
    r = conn.execute("SELECT donnees FROM plan WHERE patient_id = ?", (patient_id,)).fetchone()
    return Plan.depuis_dict(json.loads(r["donnees"])) if r else None


def noter_prise(
    conn: sqlite3.Connection, patient_id: int, cle: str, statut: str, par: str, maintenant: datetime
) -> None:
    conn.execute(
        "INSERT INTO prise(patient_id, cle, statut, par, quand) VALUES (?, ?, ?, ?, ?) "
        "ON CONFLICT(patient_id, cle) DO UPDATE SET statut = excluded.statut, par = excluded.par, "
        "quand = excluded.quand",
        (patient_id, cle, statut, par, iso(maintenant)),
    )


def prises(conn: sqlite3.Connection, patient_id: int) -> dict[str, str]:
    return {
        r["cle"]: r["statut"] for r in conn.execute("SELECT cle, statut FROM prise WHERE patient_id = ?", (patient_id,))
    }
