"""L'IA lit le papier du médecin (feuille du contrôle, ordonnance) ; le patient ou son proche coche chaque ligne."""
import sqlite3
from datetime import datetime

from app.domain.papier import heures_par_colonne, interpreter_feuille, interpreter_ordonnance
from app.domain.plan import CYCLE, colonne_de
from app.domain.regles import MG_MAX_PLAUSIBLE, MG_MIN_PLAUSIBLE
from app.ia import IA
from app.repository import mesures as depot_mesures
from app.repository import plans as depot_plans
from app.repository.mesures import NouvelleMesure
from app.schemas.papier import FeuilleIn
from app.services.patients import patient_ou_erreur

NOTE_FEUILLE = ("Heure inconnue sur la feuille : l'heure habituelle du moment est utilisée, et la mesure est marquée "
                "« feuille ».")


def lire_feuille(conn: sqlite3.Connection, ia: IA, patient_id: int, image: bytes, mime: str, maintenant: datetime) -> dict:
    patient = patient_ou_erreur(conn, patient_id)
    lue = ia.lire_feuille(image, mime)                                                 # IA : recopie
    return interpreter_feuille(lue, patient.unite, maintenant.date(), depot_mesures.lister(conn, patient_id))  # règles


def enregistrer_feuille(conn: sqlite3.Connection, patient_id: int, f: FeuilleIn, maintenant: datetime,
                        saisi_par: str = "patient") -> dict:
    """Enregistre les lignes cochées. Une case déjà remplie, future ou implausible est ignorée (et dite)."""
    patient_ou_erreur(conn, patient_id)
    heures = heures_par_colonne(depot_plans.lire(conn, patient_id))
    moments = {c[0]: (c[1], c[2]) for c in CYCLE}
    deja = {(m["date"].date(), colonne_de(m)) for m in depot_mesures.lister(conn, patient_id)}
    ajoutees, ignorees = [], []
    for ligne in f.lignes:
        mg = round(ligne.g_l * 100)
        quand = datetime.combine(ligne.jour, datetime.strptime(heures[ligne.colonne], "%H:%M").time())
        if quand > maintenant or not MG_MIN_PLAUSIBLE <= mg <= MG_MAX_PLAUSIBLE or (ligne.jour, ligne.colonne) in deja:
            ignorees.append({"jour": ligne.jour.isoformat(), "colonne": ligne.colonne})
            continue
        moment, repas = moments[ligne.colonne]
        mid = depot_mesures.ajouter(conn, patient_id, NouvelleMesure(
            date=quand, mg=mg, moment=moment, repas=repas, source_heure="feuille", corrige=ligne.corrigee,
            saisi_par=saisi_par))
        deja.add((ligne.jour, ligne.colonne))
        ajoutees.append(f"m{mid}")
    return {"ok": True, "ajoutees": ajoutees, "ignorees": ignorees, "note": NOTE_FEUILLE}


def lire_ordonnance(conn: sqlite3.Connection, ia: IA, patient_id: int, image: bytes, mime: str, maintenant: datetime) -> dict:
    patient_ou_erreur(conn, patient_id)
    lue = ia.lire_ordonnance(image, mime)                                              # IA : recopie
    return interpreter_ordonnance(lue, depot_plans.lire(conn, patient_id), maintenant.date())  # règles
