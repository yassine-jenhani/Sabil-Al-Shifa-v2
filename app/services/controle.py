"""Le contrôle : tableau du cycle, évolution, malaises, observance, réponses d'avant contrôle et questions.
C'est ce que le médecin dessinait à la main, déjà rempli, avec ce qui a été saisi par un proche marqué comme tel."""
import sqlite3
from dataclasses import asdict
from datetime import datetime

from app.domain.clinique import RAPPELS
from app.domain.controle import (
    QUESTIONS,
    TEXTE_QUESTIONNAIRE,
    evolution,
    grille_cycle,
    malaises_entre_controles,
    observance,
    reponses_lisibles,
)
from app.domain.formats import prenom_affiche
from app.domain.plan import TEXTE_RAMADAN, Plan
from app.domain.profil import OBJECTIFS
from app.domain.regles import carnet
from app.domain.suivi import etat_suivi
from app.repository import mesures as depot_mesures
from app.repository import patients as depot_patients
from app.repository import plans as depot_plans
from app.repository import questions as depot_questions
from app.services.erreurs import Invalide
from app.services.mesures import observations
from app.services.patients import patient_ou_erreur
from app.services.plan import plan_ou_erreur


def questions_avant_controle() -> dict:
    return {"questions": [{"code": c, "texte": t} for c, t, _ in QUESTIONS], "texte": TEXTE_QUESTIONNAIRE}


def noter_reponses(conn: sqlite3.Connection, patient_id: int, reponses: dict[str, str], maintenant: datetime,
                   par: str = "patient") -> dict:
    patient_ou_erreur(conn, patient_id)
    controle = plan_ou_erreur(conn, patient_id).prochain_controle(maintenant.date())
    if controle is None:
        raise Invalide("Aucun contrôle à venir dans le plan")
    depot_questions.noter_reponses(conn, patient_id, controle, reponses, par)
    return {"ok": True, "controle": controle.isoformat()}


def dossier_controle(conn: sqlite3.Connection, patient_id: int, maintenant: datetime) -> dict:
    patient = patient_ou_erreur(conn, patient_id)
    plan = depot_plans.lire(conn, patient_id) or Plan()
    jour = maintenant.date()
    mesures, faites = depot_mesures.lister(conn, patient_id), depot_plans.prises(conn, patient_id)
    controle = plan.prochain_controle(jour)
    tableau = grille_cycle(plan, mesures, controle) if controle else None
    return {"controle": controle.isoformat() if controle else None,
            "tableau": tableau,
            "evolution": evolution(plan, mesures, jour),
            "malaises": malaises_entre_controles(plan, mesures, jour),
            "prises": observance(plan, faites, jour, maintenant),
            "reponses": reponses_lisibles(depot_questions.reponses(conn, patient_id, controle)),
            "reponses_par_proche": depot_questions.reponses_par_proche(conn, patient_id, controle),
            "plan_saisi_par": plan.saisi_par,
            "questions": depot_questions.questions(conn, patient_id, plan.controle_precedent(controle) if controle else None),
            "suivi": etat_suivi(depot_patients.suivi(conn, patient_id), patient.profil.type_diabete, jour),
            "ramadan": TEXTE_RAMADAN[plan.ramadan]}


TRAITEMENTS = {"insuline": "insuline", "sulfamides": "sulfamides", "autres_comprimes": "autres comprimés",
               "regime": "régime seul"}


def saisi_par_proche(dossier: dict) -> bool:
    """Vrai si un proche saisit pour ce patient (plan, réponses ou mesures du cycle) : le médecin doit le savoir."""
    cases = (c for j in (dossier["tableau"] or {"jours": []})["jours"] for c in j["cases"].values())
    return dossier["plan_saisi_par"] == "proche" or dossier["reponses_par_proche"] or any(c and c.get("proche") for c in cases)


def points_a_verifier(dossier: dict) -> list[str]:
    """Comptages affichés en tête du rapport (à interpréter par le médecin)."""
    t = dossier["tableau"]
    bas = [m for m in dossier["malaises"] if "valeur basse" in m["raisons"]]
    signes = [m for m in dossier["malaises"] if "valeur basse" not in m["raisons"]]
    non_confirmees = sum(x["non_confirmees"] for x in dossier["prises"])
    oui = [r["libelle"] for r in dossier["reponses"] if r["reponse"] == "oui"]
    nb_proche = sum(1 for j in t["jours"] for c in j["cases"].values() if c and c.get("proche")) if t else 0
    points = [f"{len(bas)} valeur(s) basse(s) depuis le dernier contrôle" if bas else "",
              f"{len(signes)} malaise(s) ou signe(s) signalé(s)" if signes else "",
              f"{non_confirmees} prise(s) non confirmée(s)" if non_confirmees else "",
              ("Réponse « oui » : " + ", ".join(oui)) if oui else "",
              f"{t['attendues'] - t['remplies']} mesure(s) du cycle manquante(s)" if t and t["remplies"] < t["attendues"] else "",
              f"{nb_proche} mesure(s) du cycle saisie(s) par le proche" if nb_proche else ""]
    return [p for p in points if p]


def objectif_texte(profil) -> str:
    """Objectif utilisé par le rapport, avec les mmol/L ; dit si les bornes ont été personnalisées."""
    pre = OBJECTIFS.get(profil.objectif)
    perso = pre is None or (tuple(profil.cible_a_jeun), profil.cible_apres_repas_max) != (tuple(pre["cible"]), pre["apres"])
    nom = "personnalisé par le médecin" if perso else pre["libelle"]
    a, b = profil.cible_a_jeun
    g = lambda mg: f"{mg / 100:.2f}".replace(".", ",")  # noqa: E731
    mmol = lambda mg: f"{mg / 18:.1f}".replace(".", ",")  # noqa: E731
    return (f"Objectif utilisé : {nom}. À jeun / avant repas : {g(a)} à {g(b)} g/L ({mmol(a)} à {mmol(b)} mmol/L) ; "
            f"après repas : au plus {g(profil.cible_apres_repas_max)} g/L ({mmol(profil.cible_apres_repas_max)} mmol/L). "
            "L'objectif est une décision du médecin ; l'application ne le modifie pas.")


def donnees_rapport(conn: sqlite3.Connection, patient_id: int, jours: int, maintenant: datetime) -> dict:
    """Tout ce que la page du rapport affiche ; l'échappement HTML est fait par le gabarit."""
    patient = patient_ou_erreur(conn, patient_id)
    dossier = dossier_controle(conn, patient_id, maintenant) if depot_plans.lire(conn, patient_id) else None
    obs = observations(conn, patient_id, jours, maintenant)
    return {"patient_id": patient_id, "nom": prenom_affiche(patient.prenom, defaut="Patient"),
            "age": patient.profil.age(maintenant.year),
            "type": {"type1": "type 1", "type2": "type 2"}.get(patient.profil.type_diabete, "non précisé"),
            "traitements": ", ".join(sorted(TRAITEMENTS.get(t, t) for t in patient.profil.traitements)) or "non renseignés",
            "jours": jours, "objectif": objectif_texte(patient.profil),
            "grille": carnet(depot_mesures.lister(conn, patient_id), jours, maintenant),
            "observations": [{**asdict(o), "rappel": RAPPELS.get(o.code)} for o in obs],
            "suivi": etat_suivi(depot_patients.suivi(conn, patient_id), patient.profil.type_diabete, maintenant.date()),
            "dossier": dossier, "points": points_a_verifier(dossier) if dossier and dossier["tableau"] else None}
