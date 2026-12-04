"""Codes d'accès que le patient donne à un proche ou à son médecin, et ce que le proche voit et peut faire."""
import sqlite3
from datetime import datetime, timedelta

from app.domain.aidant import alertes_aidant, empreinte, nouveau_code
from app.domain.formats import prenom_affiche
from app.domain.plan import Plan, rappels_du_jour
from app.repository import acces as depot
from app.repository import mesures as depot_mesures
from app.repository import plans as depot_plans
from app.repository import questions as depot_questions
from app.repository.acces import CodeAcces
from app.services.erreurs import Introuvable, Refuse
from app.services.patients import patient_ou_erreur
from app.services.plan import noter_prise, questions_dues

DUREE_CODE_MEDECIN = timedelta(days=30)
AVERTISSEMENT_AIDANT = ("Ce code n'est affiché qu'une fois. Donnez-le seulement à une personne de confiance ; "
                        "vous pouvez le révoquer à tout moment.")
AVERTISSEMENT_MEDECIN = ("Donnez ce code à votre médecin. Il lui permet de lire votre rapport pendant 30 jours ; "
                         "vous pouvez le retirer à tout moment.")


def creer_code_aidant(conn: sqlite3.Connection, patient_id: int, nom: str, maintenant: datetime) -> dict:
    patient_ou_erreur(conn, patient_id)
    code = nouveau_code()
    cid = depot.ajouter(conn, patient_id, "aidant", nom.strip(), empreinte(code), maintenant)
    return {"id": cid, "code": code, "avertissement": AVERTISSEMENT_AIDANT}


def creer_code_medecin(conn: sqlite3.Connection, patient_id: int, nom: str, maintenant: datetime) -> dict:
    patient_ou_erreur(conn, patient_id)
    code, fin = nouveau_code(), maintenant + DUREE_CODE_MEDECIN
    cid = depot.ajouter(conn, patient_id, "medecin", nom.strip(), empreinte(code), maintenant, expire=fin)
    return {"id": cid, "code": code, "expire": fin.date().isoformat(), "avertissement": AVERTISSEMENT_MEDECIN}


def lister_codes(conn: sqlite3.Connection, patient_id: int) -> list[dict]:
    patient_ou_erreur(conn, patient_id)
    return [{"id": c.id, "nom": c.nom, "role": c.role, "cree": c.cree, "expire": c.expire, "actif": c.actif}
            for c in depot.lister(conn, patient_id)]


def revoquer(conn: sqlite3.Connection, patient_id: int, code_id: int) -> None:
    patient_ou_erreur(conn, patient_id)
    if not depot.revoquer(conn, patient_id, code_id):
        raise Introuvable("Code inconnu")


def code_valide(conn: sqlite3.Connection, code: str, role: str, maintenant: datetime) -> CodeAcces:
    trouve = depot.valide(conn, empreinte(code.strip().upper()), role, maintenant)
    if trouve is None:
        raise Refuse("Code invalide, expiré ou retiré.")
    return trouve


def vue_du_proche(conn: sqlite3.Connection, patient_id: int, maintenant: datetime) -> dict:
    """Ce que voit le proche : alertes, journée du patient, et ce qu'il peut saisir à sa place."""
    patient = patient_ou_erreur(conn, patient_id)
    prenom = prenom_affiche(patient.prenom)
    plan = depot_plans.lire(conn, patient_id)
    plan_ou_vide = plan or Plan()
    mesures, faites = depot_mesures.lister(conn, patient_id), depot_plans.prises(conn, patient_id)
    controle = plan_ou_vide.prochain_controle(maintenant.date())
    return {"patient": prenom,
            "alertes": alertes_aidant(plan_ou_vide, prenom, mesures, faites, maintenant),
            "rappels": rappels_du_jour(plan_ou_vide, maintenant.date(), mesures, faites, (), maintenant=maintenant),
            "gestion": {"controle": controle.isoformat() if controle else None,
                        "questions_avant_controle": questions_dues(controle, maintenant.date()),
                        "reponses_deja": depot_questions.reponses(conn, patient_id, controle),
                        "plan": plan is not None, "unite": patient.unite}}


def prise_par_le_proche(conn: sqlite3.Connection, patient_id: int, cle: str, statut: str, maintenant: datetime) -> None:
    noter_prise(conn, patient_id, cle, statut, "aidant", maintenant)
