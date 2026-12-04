"""Envoi des notifications du téléphone (Web Push). Ce qu'il faut envoyer est décidé par app.domain.notifications ;
ici : les clés VAPID, l'envoi réel, et un « tour » qui n'envoie chaque notification qu'une fois."""
import json
import logging
import sqlite3
import threading
from base64 import urlsafe_b64encode
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from app.domain.formats import prenom_affiche
from app.domain.notifications import a_envoyer
from app.domain.plan import Plan
from app.repository import mesures as depot_mesures
from app.repository import patients as depot_patients
from app.repository import plans as depot_plans
from app.repository import push as depot
from app.schemas.acces import Abonnement
from app.services.patients import patient_ou_erreur

journal = logging.getLogger("shifa.notifications")
Envoyeur = Callable[[dict, dict], bool]       # (abonnement, charge) -> False si l'abonnement n'existe plus
NOM_CLE = "vapid_prive.pem"
ESSAI = {"titre": "Shifa AI", "corps": "Les rappels arriveront ici, à l'heure prévue.", "cle": "essai"}


class ClesVapid:
    """Paire de clés qui identifie notre serveur auprès du service de notification. Créée au premier besoin, relue
    ensuite ; la clé privée ne quitte jamais le serveur (fichier ignoré par git)."""

    def __init__(self, dossier: Path):
        self.chemin_prive = dossier / NOM_CLE
        self._publique: str | None = None
        self._verrou = threading.Lock()

    def publique(self) -> str:
        with self._verrou:
            if self._publique is None:
                from cryptography.hazmat.primitives import serialization
                from py_vapid import Vapid

                if not self.chemin_prive.exists():
                    self.chemin_prive.parent.mkdir(parents=True, exist_ok=True)
                    v = Vapid()
                    v.generate_keys()
                    v.save_key(str(self.chemin_prive))
                    self.chemin_prive.chmod(0o600)
                v = Vapid.from_file(str(self.chemin_prive))
                brut = v.public_key.public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
                self._publique = urlsafe_b64encode(brut).decode().rstrip("=")
            return self._publique


def envoyeur_webpush(cles: ClesVapid, contact: str) -> Envoyeur:
    def envoyer(abonnement: dict, charge: dict) -> bool:
        from pywebpush import WebPushException, webpush

        cles.publique()                                         # crée la clé si besoin
        try:
            webpush(abonnement, json.dumps(charge, ensure_ascii=False), vapid_private_key=str(cles.chemin_prive),
                    vapid_claims={"sub": contact}, ttl=3600)
        except WebPushException as e:
            if getattr(e.response, "status_code", None) in (404, 410):
                return False                                    # abonnement expiré : à supprimer
            journal.warning("Notification non envoyée (%s)", type(e).__name__)
        except Exception as e:  # noqa: BLE001 - réseau coupé, service indisponible : on réessaiera au prochain tour
            journal.warning("Notification non envoyée (%s)", type(e).__name__)
        return True
    return envoyer


def abonner(conn: sqlite3.Connection, patient_id: int, role: str, code_id: int | None, a: Abonnement,
            maintenant: datetime) -> None:
    patient_ou_erreur(conn, patient_id)
    depot.abonner(conn, patient_id, role, code_id, a.model_dump(), maintenant)


def essai(conn: sqlite3.Connection, patient_id: int, envoyer: Envoyeur) -> int:
    patient_ou_erreur(conn, patient_id)
    envoyees = 0
    for aid, ab in depot.abonnements(conn, patient_id, "patient"):
        if envoyer(ab, dict(ESSAI, url=f"/app/{patient_id}")):
            envoyees += 1
        else:
            depot.supprimer(conn, aid)
    return envoyees


def tour(conn: sqlite3.Connection, maintenant: datetime, envoyer: Envoyeur, patient_id: int | None = None) -> int:
    """Un passage : pour chaque patient abonné, envoie ce qui est dû et ne l'a pas encore été. -> nombre envoyé."""
    total = 0
    for pid in [patient_id] if patient_id else depot.patients_abonnes(conn):
        patient = depot_patients.lire(conn, pid)
        if patient is None:
            continue
        plan = depot_plans.lire(conn, pid) or Plan()
        mesures, faites = depot_mesures.lister(conn, pid), depot_plans.prises(conn, pid)
        for role, cle, charge in a_envoyer(plan, prenom_affiche(patient.prenom), mesures, faites, maintenant):
            if depot.deja_envoye(conn, pid, role, cle):
                continue
            abonnements = depot.abonnements(conn, pid, role)
            if not abonnements:
                continue
            for aid, ab in abonnements:
                if not envoyer(ab, dict(charge, url=charge["url"] or f"/app/{pid}")):
                    depot.supprimer(conn, aid)
            depot.noter_envoi(conn, pid, role, cle, maintenant)
            total += 1
    return total
