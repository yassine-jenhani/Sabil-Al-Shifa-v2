"""Patients, profil et suivi annuel."""
import json
import sqlite3
from datetime import date

from app.domain.profil import OBJECTIFS, Profil


def creer_patient(db: sqlite3.Connection, prenom: str = "Patient fictif", unite: str | None = None,
                  traitements: tuple[str, ...] | set[str] = ()) -> int:
    cur = db.execute("INSERT INTO patient(prenom, unite, traitements) VALUES (?,?,?)",
                     (prenom, unite, json.dumps(sorted(traitements))))
    db.commit()
    return cur.lastrowid


def prenom_de(db: sqlite3.Connection, patient_id: int) -> str | None:
    r = db.execute("SELECT prenom FROM patient WHERE id=?", (patient_id,)).fetchone()
    return r["prenom"] if r else None

def unite_de(db: sqlite3.Connection, patient_id: int) -> str | None:
    """Unité mémorisée du patient (« g/L » ou « mg/dL »), None tant qu'aucune mesure n'a été saisie."""
    r = db.execute("SELECT unite FROM patient WHERE id=?", (patient_id,)).fetchone()
    return r["unite"] if r else None

def profil_de(db: sqlite3.Connection, patient_id: int) -> Profil | None:
    p = db.execute("SELECT * FROM patient WHERE id=?", (patient_id,)).fetchone()
    if p is None:
        return None
    return Profil(traitements=set(json.loads(p["traitements"])),
                  cible_a_jeun=(p["cible_min"], p["cible_max"]), cible_apres_repas_max=p["apres_repas_max"],
                  objectif=p["objectif"], type_diabete=p["type_diabete"], grossesse=bool(p["grossesse"]),
                  annee_naissance=p["annee_naissance"], vit_seul=bool(p["vit_seul"]), affichage=p["affichage"])

def mettre_a_jour_profil(db: sqlite3.Connection, patient_id: int, *, unite: str | None = None,
                         traitements: set[str] | list[str] | None = None, cible_min: int | None = None,
                         cible_max: int | None = None, apres_repas_max: int | None = None,
                         objectif: str | None = None, type_diabete: str | None = None,
                         grossesse: bool | None = None, annee_naissance: int | None = None,
                         vit_seul: bool | None = None, affichage: str | None = None) -> None:
    """Mise à jour partielle : seuls les champs fournis changent.

    `objectif` applique les bornes choisies par le médecin, sauf bornes explicites.
    """
    champs: dict[str, object] = {"unite": unite, "cible_min": cible_min, "cible_max": cible_max,
                                 "apres_repas_max": apres_repas_max, "type_diabete": type_diabete,
                                 "annee_naissance": annee_naissance, "affichage": affichage}
    if objectif is not None:
        if objectif not in OBJECTIFS:
            raise ValueError(f"objectif inconnu : {objectif}")
        pre = OBJECTIFS[objectif]
        champs["objectif"] = objectif
        champs["cible_min"] = cible_min if cible_min is not None else pre["cible"][0]
        champs["cible_max"] = cible_max if cible_max is not None else pre["cible"][1]
        champs["apres_repas_max"] = apres_repas_max if apres_repas_max is not None else pre["apres"]
    if grossesse is not None:
        champs["grossesse"] = int(grossesse)
    if vit_seul is not None:
        champs["vit_seul"] = int(vit_seul)
    if traitements is not None:
        champs["traitements"] = json.dumps(sorted(traitements))
    for colonne, valeur in champs.items():          # les clés viennent de ce dictionnaire, jamais de l'utilisateur
        if valeur is not None:
            db.execute(f"UPDATE patient SET {colonne}=? WHERE id=?", (valeur, patient_id))
    db.commit()


def noter_suivi(db: sqlite3.Connection, patient_id: int, element: str, jour: date) -> None:
    db.execute("INSERT INTO suivi(patient_id, element, date) VALUES (?,?,?) "
               "ON CONFLICT(patient_id, element) DO UPDATE SET date=excluded.date",
               (patient_id, element, jour.isoformat()))
    db.commit()


def suivi_de(db: sqlite3.Connection, patient_id: int) -> dict[str, date]:
    return {r["element"]: date.fromisoformat(r["date"])
            for r in db.execute("SELECT element, date FROM suivi WHERE patient_id=?", (patient_id,))}