"""Espace du médecin : la liste de SES patients (ceux qui lui ont donné un code), et le lien d'un nouveau patient."""
import sqlite3
from datetime import datetime

from app.domain.formats import prenom_affiche
from app.repository import comptes as depot
from app.services.acces import code_valide
from app.services.controle import dossier_controle, saisi_par_proche
from app.services.erreurs import NonAutorise, Refuse
from app.services.patients import patient_ou_erreur

TYPES = {"type1": "type 1", "type2": "type 2"}


def a_acces(conn: sqlite3.Connection, medecin_id: int, patient_id: int, maintenant: datetime) -> bool:
    return patient_id in depot.patients_du_medecin(conn, medecin_id, maintenant)


def verifier_acces(conn: sqlite3.Connection, medecin_id: int, patient_id: int, maintenant: datetime) -> None:
    if not a_acces(conn, medecin_id, patient_id, maintenant):
        raise Refuse("Ce patient ne vous a pas donné accès, ou l'accès a expiré.")


def _ligne(conn: sqlite3.Connection, pid: int, maintenant: datetime) -> dict:
    patient = patient_ou_erreur(conn, pid)
    d = dossier_controle(conn, pid, maintenant)
    t = d["tableau"] or {"remplies": 0, "attendues": 0}
    bas = sum("valeur basse" in m["raisons"] for m in d["malaises"])
    return {"id": pid, "prenom": prenom_affiche(patient.prenom, ""),
            "age": patient.profil.age(maintenant.year), "type": TYPES.get(patient.profil.type_diabete),
            "controle": d["controle"], "cycle": {"remplies": t["remplies"], "attendues": t["attendues"]},
            "points": {"bas": bas, "malaises": len(d["malaises"]) - bas,
                       "non_confirmees": sum(x["non_confirmees"] for x in d["prises"]),
                       "questions": len(d["questions"])},
            "saisi_par_proche": saisi_par_proche(d)}       # patient sans smartphone : le médecin doit le savoir


def tableau(conn: sqlite3.Connection, medecin_id: int, maintenant: datetime) -> dict:
    medecin = depot.medecin_par_id(conn, medecin_id)
    if medecin is None:                                      # compte supprimé alors que la session vivait encore
        raise NonAutorise("Connexion médecin requise")
    return {"medecin": {"nom": medecin["nom"], "specialite": medecin["specialite"]},
            "patients": [_ligne(conn, pid, maintenant) for pid in depot.patients_du_medecin(conn, medecin_id, maintenant)]}


def ajouter_patient(conn: sqlite3.Connection, medecin_id: int, code: str, maintenant: datetime) -> int:
    trouve = code_valide(conn, code, "medecin", maintenant)
    depot.lier_medecin(conn, medecin_id, trouve.patient_id, trouve.id, maintenant)
    return trouve.patient_id
