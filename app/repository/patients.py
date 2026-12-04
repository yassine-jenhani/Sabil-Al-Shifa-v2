"""Patients, profil et dates de suivi médical."""

import json
import sqlite3
from dataclasses import dataclass
from datetime import date, datetime

from app.domain.profil import Profil
from app.repository.database import iso

# Colonnes modifiables : la liste fermée protège la requête (aucun nom de colonne ne vient de l'utilisateur).
COLONNES_PROFIL = (
    "unite",
    "traitements",
    "cible_min",
    "cible_max",
    "apres_repas_max",
    "objectif",
    "type_diabete",
    "grossesse",
    "annee_naissance",
    "vit_seul",
    "affichage",
)


@dataclass(frozen=True)
class Patient:
    id: int
    prenom: str
    unite: str
    profil: Profil


def creer(
    conn: sqlite3.Connection,
    prenom: str,
    maintenant: datetime,
    unite: str = "g/L",
    traitements: set[str] | frozenset[str] = frozenset(),
) -> int:
    cur = conn.execute(
        "INSERT INTO patient(prenom, unite, traitements, cree) VALUES (?, ?, ?, ?)",
        (prenom, unite, json.dumps(sorted(traitements)), iso(maintenant)),
    )
    return int(cur.lastrowid)


def lire(conn: sqlite3.Connection, patient_id: int) -> Patient | None:
    r = conn.execute("SELECT * FROM patient WHERE id = ?", (patient_id,)).fetchone()
    if r is None:
        return None
    profil = Profil(
        traitements=set(json.loads(r["traitements"])),
        cible_a_jeun=(r["cible_min"], r["cible_max"]),
        cible_apres_repas_max=r["apres_repas_max"],
        objectif=r["objectif"],
        type_diabete=r["type_diabete"],
        grossesse=bool(r["grossesse"]),
        annee_naissance=r["annee_naissance"],
        vit_seul=bool(r["vit_seul"]),
        affichage=r["affichage"],
    )
    return Patient(id=r["id"], prenom=r["prenom"], unite=r["unite"], profil=profil)


def mettre_a_jour(conn: sqlite3.Connection, patient_id: int, champs: dict) -> None:
    inconnus = set(champs) - set(COLONNES_PROFIL)
    if inconnus:
        raise ValueError(f"colonnes non modifiables : {sorted(inconnus)}")
    for colonne, valeur in champs.items():
        if colonne == "traitements":
            valeur = json.dumps(sorted(valeur))
        elif isinstance(valeur, bool):
            valeur = int(valeur)
        conn.execute(f"UPDATE patient SET {colonne} = ? WHERE id = ?", (valeur, patient_id))  # noqa: S608 (liste fermée)


def noter_suivi(conn: sqlite3.Connection, patient_id: int, element: str, jour: date) -> None:
    conn.execute(
        "INSERT INTO suivi(patient_id, element, date) VALUES (?, ?, ?) "
        "ON CONFLICT(patient_id, element) DO UPDATE SET date = excluded.date",
        (patient_id, element, iso(jour)),
    )


def suivi(conn: sqlite3.Connection, patient_id: int) -> dict[str, date]:
    return {
        r["element"]: date.fromisoformat(r["date"])
        for r in conn.execute("SELECT element, date FROM suivi WHERE patient_id = ?", (patient_id,))
    }
