"""Plan du médecin : une ligne JSON par patient."""
import json
import sqlite3
from datetime import datetime

from app.domain.plan import Plan


def enregistrer_plan(db: sqlite3.Connection, patient_id: int, plan: Plan) -> None:
    db.execute("INSERT INTO plan(patient_id, json) VALUES (?,?) "
               "ON CONFLICT(patient_id) DO UPDATE SET json=excluded.json",
               (patient_id, json.dumps(plan.en_dict(), ensure_ascii=False)))
    db.commit()


def plan_de(db: sqlite3.Connection, patient_id: int) -> Plan | None:
    r = db.execute("SELECT json FROM plan WHERE patient_id=?", (patient_id,)).fetchone()
    return Plan.depuis_dict(json.loads(r["json"])) if r else None

def noter_prise(db: sqlite3.Connection, patient_id: int, cle: str, statut: str, par: str | None,
                quand: datetime) -> None:
    db.execute("INSERT INTO prise(patient_id, cle, statut, par, quand) VALUES (?,?,?,?,?) "
               "ON CONFLICT(patient_id, cle) DO UPDATE SET statut=excluded.statut, par=excluded.par, quand=excluded.quand",
               (patient_id, cle, statut, par, quand.isoformat(timespec="minutes")))
    db.commit()


def prises_de(db: sqlite3.Connection, patient_id: int) -> dict[str, str]:
    return {r["cle"]: r["statut"]
            for r in db.execute("SELECT cle, statut FROM prise WHERE patient_id=?", (patient_id,))}