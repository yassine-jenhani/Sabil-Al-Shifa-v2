"""Mesures de glycémie et codes de contexte."""
import sqlite3
from collections import defaultdict
from datetime import datetime
from typing import Any


def ajouter_mesure(db: sqlite3.Connection, patient_id: int, quand: datetime, mg: int, moment: str, *,
                   contexte: tuple[str, ...] | set[str] | list[str] = (), corrige: bool = False,
                   symptomes: bool = False, source_heure: str = "telephone", repas: str | None = None) -> int:
    cur = db.execute(
        "INSERT INTO mesure(patient_id, date, source_heure, mg, moment, corrige, symptomes, repas) VALUES (?,?,?,?,?,?,?,?)",
        (patient_id, quand.isoformat(timespec="minutes"), source_heure, mg, moment, int(corrige), int(symptomes), repas))
    db.executemany("INSERT INTO contexte(mesure_id, code) VALUES (?,?)", [(cur.lastrowid, c) for c in contexte])
    db.commit()
    return cur.lastrowid


def mesures_de(db: sqlite3.Connection, patient_id: int) -> list[dict[str, Any]]:
    """Format attendu par regles, clinique et carnet_repond."""
    codes: dict[int, set[str]] = defaultdict(set)
    for r in db.execute("SELECT c.mesure_id, c.code FROM contexte c JOIN mesure m ON m.id = c.mesure_id "
                        "WHERE m.patient_id=?", (patient_id,)):
        codes[r["mesure_id"]].add(r["code"])
    return [{"id": f"m{r['id']}", "date": datetime.fromisoformat(r["date"]), "mg": r["mg"], "moment": r["moment"],
             "contexte": codes[r["id"]], "corrige": bool(r["corrige"]), "symptomes": bool(r["symptomes"]),
             "repas": r["repas"], "source_heure": r["source_heure"]}
            for r in db.execute("SELECT * FROM mesure WHERE patient_id=? ORDER BY date, id", (patient_id,))]