"""Plan du médecin : une ligne JSON par patient."""
import json
import sqlite3

from app.domain.plan import Plan


def enregistrer_plan(db: sqlite3.Connection, patient_id: int, plan: Plan) -> None:
    db.execute("INSERT INTO plan(patient_id, json) VALUES (?,?) "
               "ON CONFLICT(patient_id) DO UPDATE SET json=excluded.json",
               (patient_id, json.dumps(plan.en_dict(), ensure_ascii=False)))
    db.commit()


def plan_de(db: sqlite3.Connection, patient_id: int) -> Plan | None:
    r = db.execute("SELECT json FROM plan WHERE patient_id=?", (patient_id,)).fetchone()
    return Plan.depuis_dict(json.loads(r["json"])) if r else None