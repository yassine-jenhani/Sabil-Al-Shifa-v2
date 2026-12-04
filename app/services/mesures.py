"""Mesures : lecture de la photo du lecteur par l'IA, enregistrement après confirmation, carnet et questions."""
import sqlite3
from datetime import datetime

from app.domain.carnet_repond import comprendre, repondre
from app.domain.clinique import lire_carnet
from app.domain.formats import prenom_affiche
from app.domain.horodatage import choisir_horodatage, interpreter_date_lecteur
from app.domain.messages_fixes import alertes_lecteur, alertes_lecteur_proche, alertes_pour, alertes_pour_proche
from app.domain.regles import MG_MAX_PLAUSIBLE, MG_MIN_PLAUSIBLE, carnet, faits_periode, unite_a_utiliser, vers_mg_dl
from app.domain.synthese import rediger_synthese
from app.ia import IA
from app.repository import mesures as depot
from app.repository import patients as depot_patients
from app.repository import plans as depot_plans
from app.repository.mesures import NouvelleMesure
from app.schemas.mesures import MesureIn
from app.services.patients import patient_ou_erreur


def lire_photo(conn: sqlite3.Connection, ia: IA, patient_id: int, image: bytes, mime: str, maintenant: datetime,
               pour_proche: bool = False) -> dict:
    """L'IA recopie l'écran ; les règles choisissent l'unité et l'heure ; rien n'est enregistré ici."""
    patient = patient_ou_erreur(conn, patient_id)
    lecture = ia.lire_lecteur(image, mime)
    unite, unite_a_confirmer = unite_a_utiliser(lecture.unite, patient.unite)
    candidats = interpreter_date_lecteur(lecture.date_heure_brute, maintenant)
    if len(candidats) == 1:
        dt, source, doute, propositions = choisir_horodatage(candidats[0], maintenant)
    elif len(candidats) == 2:                                        # date ambiguë (jour/mois) : le patient choisit
        dt, source, doute, propositions = maintenant, "telephone", True, [maintenant, *candidats]
    else:
        dt, source, doute, propositions = maintenant, "telephone", False, []
    alertes = (alertes_lecteur_proche(lecture.hors_plage, prenom_affiche(patient.prenom)) if pour_proche
               else alertes_lecteur(lecture.hors_plage))
    return {**lecture.model_dump(), "unite": unite, "alertes": alertes,
            "a_confirmer": (unite_a_confirmer or not lecture.lisible or lecture.confiance != "haute"
                            or lecture.hors_plage is not None),
            "heure": {"valeur": dt.isoformat(timespec="minutes"), "source": source, "a_confirmer": doute,
                      "propositions": [p.isoformat(timespec="minutes") for p in propositions]}}


def enregistrer(conn: sqlite3.Connection, patient_id: int, m: MesureIn, maintenant: datetime,
                saisi_par: str = "patient") -> dict:
    """Enregistre la valeur CONFIRMÉE (par le patient ou son proche) et renvoie les consignes fixes à afficher."""
    patient = patient_ou_erreur(conn, patient_id)
    contexte = list(m.contexte)
    if m.borne:                                                       # LO / HI : on garde la borne du lecteur
        mg, douteux = (MG_MIN_PLAUSIBLE if m.borne == "LO" else MG_MAX_PLAUSIBLE), False
        contexte.append("lecteur_" + m.borne)
    else:
        mg, douteux = vers_mg_dl(m.valeur, m.unite, patient.unite)
    if mg is None or douteux:
        return {"ok": False, "message": "Valeur ou unité à vérifier avant d'enregistrer."}
    quand = min(m.heure or maintenant, maintenant)                    # jamais une mesure dans le futur
    if m.unite and m.unite != patient.unite:
        depot_patients.mettre_a_jour(conn, patient_id, {"unite": m.unite})   # l'unité confirmée est mémorisée
    mid = depot.ajouter(conn, patient_id, NouvelleMesure(
        date=quand, mg=mg, moment=m.moment, repas=m.repas, contexte=contexte, source_heure=m.source_heure,
        corrige=m.corrigee, symptomes="tremblements_sueurs" in m.contexte, saisi_par=saisi_par))
    if saisi_par == "proche":                                         # consignes écrites pour le proche
        alertes = alertes_pour_proche(mg, contexte, patient.profil.traitements, prenom_affiche(patient.prenom),
                                      quand.strftime("%H:%M"))
    else:
        alertes = alertes_pour(mg, contexte, patient.profil.traitements)
    return {"ok": True, "id": f"m{mid}", "mg": mg, "alertes": alertes}


def carnet_du_patient(conn: sqlite3.Connection, patient_id: int, jours: int, maintenant: datetime) -> dict:
    patient_ou_erreur(conn, patient_id)
    return carnet(depot.lister(conn, patient_id), jours, maintenant)


def observations(conn: sqlite3.Connection, patient_id: int, jours: int, maintenant: datetime) -> list:
    patient = patient_ou_erreur(conn, patient_id)
    plan = depot_plans.lire(conn, patient_id)
    return lire_carnet(depot.lister(conn, patient_id), patient.profil, maintenant=maintenant, jours=jours,
                       rythme=plan.rythme_mesures if plan else None)


def question_sur_le_carnet(conn: sqlite3.Connection, ia: IA, patient_id: int, texte: str, maintenant: datetime) -> dict:
    """Le modèle comprend la question (schéma imposé) ; Python calcule la réponse et cite les mesures sources."""
    patient = patient_ou_erreur(conn, patient_id)
    question = comprendre(texte, ia.comprendre_question)
    reponse, sources = repondre(question, depot.lister(conn, patient_id), maintenant=maintenant,
                                cible_max=patient.profil.cible_a_jeun[1])
    return {"reponse": reponse, "sources": sources}


def synthese(conn: sqlite3.Connection, ia: IA, patient_id: int, jours: int, maintenant: datetime) -> dict:
    """Synthèse rédigée par le modèle, gardée seulement si chaque chiffre est dans les faits (sinon None)."""
    patient_ou_erreur(conn, patient_id)
    faits = faits_periode(depot.lister(conn, patient_id), jours, maintenant)
    return {"faits": faits, "synthese": rediger_synthese(faits, appeler=ia.rediger)}
