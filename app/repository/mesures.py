"""Mesures de glycémie. Le format renvoyé est celui qu'attendent les règles du dossier domain."""

import sqlite3
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import datetime

from app.repository.database import iso


@dataclass(frozen=True)
class NouvelleMesure:
    date: datetime
    mg: int
    moment: str
    repas: str | None = None
    contexte: Iterable[str] = field(default_factory=tuple)
    source_heure: str = "telephone"  # « telephone », « lecteur » ou « feuille »
    corrige: bool = False  # la valeur lue par l'IA a été corrigée à la main
    symptomes: bool = False
    saisi_par: str = "patient"  # « patient » ou « proche »


def ajouter(conn: sqlite3.Connection, patient_id: int, m: NouvelleMesure) -> int:
    cur = conn.execute(
        "INSERT INTO mesure(patient_id, date, mg, moment, repas, source_heure, corrige, symptomes, saisi_par) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            patient_id,
            iso(m.date),
            m.mg,
            m.moment,
            m.repas,
            m.source_heure,
            int(m.corrige),
            int(m.symptomes),
            m.saisi_par,
        ),
    )
    mid = int(cur.lastrowid)
    conn.executemany(
        "INSERT OR IGNORE INTO mesure_contexte(mesure_id, code) VALUES (?, ?)",
        [(mid, c) for c in dict.fromkeys(m.contexte)],
    )
    return mid


def lister(conn: sqlite3.Connection, patient_id: int) -> list[dict]:
    contextes: dict[int, set[str]] = {}
    for r in conn.execute(
        "SELECT c.mesure_id, c.code FROM mesure_contexte c JOIN mesure m ON m.id = c.mesure_id WHERE m.patient_id = ?",
        (patient_id,),
    ):
        contextes.setdefault(r["mesure_id"], set()).add(r["code"])
    return [
        {
            "id": f"m{r['id']}",
            "date": datetime.fromisoformat(r["date"]),
            "mg": r["mg"],
            "moment": r["moment"],
            "repas": r["repas"],
            "contexte": contextes.get(r["id"], set()),
            "corrige": bool(r["corrige"]),
            "symptomes": bool(r["symptomes"]),
            "source_heure": r["source_heure"],
            "saisi_par": r["saisi_par"],
        }
        for r in conn.execute("SELECT * FROM mesure WHERE patient_id = ? ORDER BY date, id", (patient_id,))
    ]
