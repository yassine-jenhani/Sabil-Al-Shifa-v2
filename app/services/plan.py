"""Plan de traitement (recopié de l'ordonnance, jamais calculé), rappels du jour et prises déclarées."""
import sqlite3
from datetime import date, datetime

from app.domain.encouragements import MESSAGES as ENCOURAGEMENTS
from app.domain.encouragements import VALIDE_PAR as ENCOURAGEMENTS_VALIDES_PAR
from app.domain.encouragements import choisir as choisir_encouragement
from app.domain.formats import prenom_affiche
from app.domain.plan import TEXTE_PLAN, TEXTE_RAMADAN, Plan, Prise, lire_cle_prise, rappels_du_jour, verifier
from app.domain.suivi import etat_suivi
from app.repository import acces as depot_acces
from app.repository import mesures as depot_mesures
from app.repository import patients as depot_patients
from app.repository import plans as depot
from app.repository import questions as depot_questions
from app.schemas.plan import PlanIn
from app.services.erreurs import Introuvable, Invalide
from app.services.patients import patient_ou_erreur


def plan_ou_erreur(conn: sqlite3.Connection, patient_id: int) -> Plan:
    plan = depot.lire(conn, patient_id)
    if plan is None:
        raise Introuvable("Aucun plan enregistré pour ce patient")
    return plan


def enregistrer_plan(conn: sqlite3.Connection, patient_id: int, p: PlanIn, maintenant: datetime,
                     saisi_par: str = "patient") -> dict:
    """saisi_par = « proche » quand le proche a recopié l'ordonnance pour le patient (le médecin le verra)."""
    patient_ou_erreur(conn, patient_id)
    ancien = depot.lire(conn, patient_id)
    donnees = p.model_dump()
    donnees["prises"] = [Prise(**x) for x in donnees["prises"]]
    donnees["controles"] = sorted(set(p.controles))
    plan = Plan(depuis=ancien.depuis if ancien and ancien.depuis else maintenant.date(), saisi_par=saisi_par, **donnees)
    erreurs = verifier(plan)
    if erreurs:
        raise Invalide(erreurs)
    depot.enregistrer(conn, patient_id, plan, maintenant)
    return {"ok": True, "avertissement": TEXTE_PLAN, "ramadan": TEXTE_RAMADAN[plan.ramadan]}


def plan_du_patient(conn: sqlite3.Connection, patient_id: int) -> dict:
    patient_ou_erreur(conn, patient_id)
    plan = plan_ou_erreur(conn, patient_id)
    return {**plan.en_dict(), "avertissement": TEXTE_PLAN, "ramadan_texte": TEXTE_RAMADAN[plan.ramadan]}


def questions_dues(controle: date | None, jour: date) -> bool:
    """Les questions d'avant contrôle sont posées la veille et le jour du contrôle."""
    return controle is not None and 0 <= (controle - jour).days <= 1


def aujourdhui(conn: sqlite3.Connection, patient_id: int, jour: date | None, maintenant: datetime) -> dict:
    patient = patient_ou_erreur(conn, patient_id)
    plan = depot.lire(conn, patient_id) or Plan()
    jour = jour or maintenant.date()
    mesures, faites = depot_mesures.lister(conn, patient_id), depot.prises(conn, patient_id)
    suivi = etat_suivi(depot_patients.suivi(conn, patient_id), patient.profil.type_diabete, jour)
    code = choisir_encouragement(plan, jour, mesures, faites)
    controle = plan.prochain_controle(jour)
    return {"jour": jour.isoformat(), "aujourdhui": maintenant.date().isoformat(),
            "prenom": prenom_affiche(patient.prenom, defaut="vous"),
            "controle": controle.isoformat() if controle else None,
            "rappels": rappels_du_jour(plan, jour, mesures, faites, suivi, maintenant=maintenant),
            "encouragement": ({"code": code, **ENCOURAGEMENTS[code], "valide_par": ENCOURAGEMENTS_VALIDES_PAR}
                              if code else None),
            "questions_avant_controle": questions_dues(controle, jour),
            "reponses_deja": depot_questions.reponses(conn, patient_id, controle),
            "ramadan": TEXTE_RAMADAN[plan.ramadan], "avertissement": TEXTE_PLAN,
            "personnalisation": patient.profil.personnalisation(
                maintenant.year, depot_acces.nombre_aidants_actifs(conn, patient_id))}


def noter_prise(conn: sqlite3.Connection, patient_id: int, cle: str, statut: str, par: str, maintenant: datetime) -> None:
    plan = plan_ou_erreur(conn, patient_id)
    lu = lire_cle_prise(plan, cle)
    if lu is None:
        raise Invalide("Cette prise ne figure pas dans le plan")
    if lu[1] > maintenant.date():
        raise Invalide("Prise dans le futur")
    depot.noter_prise(conn, patient_id, cle, statut, par, maintenant)
