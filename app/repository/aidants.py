"""Aidants (proches) : seule l'empreinte du code est stockée, jamais le code. Réponses d'avant contrôle."""
import sqlite3
from datetime import date, datetime
from typing import Any


def ajouter_aidant(db: sqlite3.Connection, patient_id: int, nom: str, empreinte: str, quand: datetime,
                   role: str = "aidant", expire: datetime | None = None) -> int:
    cur = db.execute("INSERT INTO aidant(patient_id, nom, empreinte, cree, role, expire) VALUES (?,?,?,?,?,?)",
                     (patient_id, nom, empreinte, quand.isoformat(timespec="minutes"), role,
                      expire.isoformat(timespec="minutes") if expire else None))
    db.commit()
    return cur.lastrowid


def aidant_par_empreinte(db: sqlite3.Connection, empreinte: str, role: str = "aidant",
                         maintenant: datetime | None = None) -> sqlite3.Row | None:
    r = db.execute("SELECT * FROM aidant WHERE empreinte=? AND actif=1 AND role=?", (empreinte, role)).fetchone()
    if r is not None and r["expire"] and maintenant and maintenant.isoformat(timespec="minutes") > r["expire"]:
        return None
    return r


def aidants_de(db: sqlite3.Connection, patient_id: int) -> list[dict[str, Any]]:
    return [{"id": r["id"], "nom": r["nom"], "cree": r["cree"], "actif": bool(r["actif"]), "role": r["role"],
             "expire": r["expire"]}
            for r in db.execute("SELECT * FROM aidant WHERE patient_id=?", (patient_id,))]


def revoquer_aidant(db: sqlite3.Connection, patient_id: int, aidant_id: int) -> bool:
    cur = db.execute("UPDATE aidant SET actif=0 WHERE id=? AND patient_id=?", (aidant_id, patient_id))
    db.commit()
    return cur.rowcount == 1


def noter_reponses(db: sqlite3.Connection, patient_id: int, controle: date, reponses: dict[str, str]) -> None:
    for code, rep in reponses.items():
        db.execute("INSERT INTO reponse_controle(patient_id, controle, code, reponse) VALUES (?,?,?,?) "
                   "ON CONFLICT(patient_id, controle, code) DO UPDATE SET reponse=excluded.reponse",
                   (patient_id, controle.isoformat(), code, rep))
    db.commit()


def reponses_de(db: sqlite3.Connection, patient_id: int, controle: date | None) -> dict[str, str]:
    if controle is None:
        return {}
    return {r["code"]: r["reponse"] for r in db.execute(
        "SELECT code, reponse FROM reponse_controle WHERE patient_id=? AND controle=?",
        (patient_id, controle.isoformat()))}