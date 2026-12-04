"""Patient, profil, médicaments déclarés et dates de suivi médical."""
import sqlite3
from datetime import date, datetime

from app.domain.formats import prenom_affiche
from app.domain.medicaments import profil_depuis_noms
from app.domain.profil import OBJECTIFS
from app.domain.suivi import etat_suivi
from app.repository import acces as depot_acces
from app.repository import patients as depot
from app.repository.patients import Patient
from app.schemas.patients import ProfilIn
from app.services.erreurs import Introuvable, Invalide


def patient_ou_erreur(conn: sqlite3.Connection, patient_id: int) -> Patient:
    patient = depot.lire(conn, patient_id)
    if patient is None:
        raise Introuvable("Patient inconnu")
    return patient


def prenom(conn: sqlite3.Connection, patient_id: int) -> str:
    return prenom_affiche(patient_ou_erreur(conn, patient_id).prenom)


def profil_public(conn: sqlite3.Connection, patient_id: int, maintenant: datetime) -> dict:
    p = patient_ou_erreur(conn, patient_id)
    nb_aidants = depot_acces.nombre_aidants_actifs(conn, patient_id)
    return {"prenom": p.prenom, "unite": p.unite, "annee_naissance": p.profil.annee_naissance,
            "vit_seul": p.profil.vit_seul, "affichage": p.profil.affichage, "type_diabete": p.profil.type_diabete,
            "traitements": sorted(p.profil.traitements),
            "personnalisation": p.profil.personnalisation(maintenant.year, nb_aidants)}


def mettre_a_jour_profil(conn: sqlite3.Connection, patient_id: int, donnees: ProfilIn) -> None:
    """L'objectif (choisi par le médecin) fixe les bornes de l'objectif, sauf bornes données explicitement."""
    patient_ou_erreur(conn, patient_id)
    champs = donnees.model_dump(exclude_none=True)
    if donnees.objectif is not None:
        pre = OBJECTIFS[donnees.objectif]
        champs.setdefault("cible_min", pre["cible"][0])
        champs.setdefault("cible_max", pre["cible"][1])
        champs.setdefault("apres_repas_max", pre["apres"])
    if champs.get("cible_min", 0) >= champs.get("cible_max", 10**6):
        raise Invalide("La borne basse doit être sous la borne haute.")
    depot.mettre_a_jour(conn, patient_id, champs)


def classer_medicaments(noms: list[str]) -> dict:
    """Noms lus sur les boîtes -> classes -> traitements. À faire confirmer par le patient avant d'enregistrer."""
    traitements, reconnus, inconnus = profil_depuis_noms(noms)
    return {"traitements": sorted(traitements), "reconnus": reconnus, "inconnus": inconnus,
            "avertissement": "Nom inconnu = à vérifier avec votre pharmacien. Rien n'est deviné."}


def noter_suivi(conn: sqlite3.Connection, patient_id: int, element: str, jour: date, maintenant: datetime) -> None:
    patient_ou_erreur(conn, patient_id)
    if jour > maintenant.date():
        raise Invalide("Date dans le futur")
    depot.noter_suivi(conn, patient_id, element, jour)


def etat_du_suivi(conn: sqlite3.Connection, patient_id: int, maintenant: datetime) -> list[dict]:
    p = patient_ou_erreur(conn, patient_id)
    return etat_suivi(depot.suivi(conn, patient_id), p.profil.type_diabete, maintenant.date())
