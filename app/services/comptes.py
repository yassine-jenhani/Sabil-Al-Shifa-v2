"""Comptes et sessions.
- Patient : numéro de téléphone et code secret à 6 chiffres (plus simple qu'un mot de passe pour une personne âgée).
- Médecin : e-mail et mot de passe. Se déclarer médecin ne donne accès à AUCUN patient : il ne voit que ceux qui lui
  ont donné un code (créé dans l'application, révocable, 30 jours).
Aucun code HTTP ici : le routeur pose le cookie à partir de la session renvoyée."""
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timedelta

from app.domain.aidant import empreinte, nouveau_code
from app.repository import acces as depot_acces
from app.repository import comptes as depot
from app.repository import patients as depot_patients
from app.repository.comptes import Session
from app.schemas.comptes import ConnexionIn, ConnexionMedecinIn, InscriptionIn, InscriptionMedecinIn
from app.security.hachage import HACHAGE_LEURRE, empreinte_jeton, hacher, nouveau_jeton, verifier
from app.security.identifiants import email_normalise, mot_de_passe_valide, pin_valide, telephone_normalise
from app.security.limiteur import Limiteur
from app.services.erreurs import Conflit, Invalide, NonAutorise, TropDEssais

TROP_D_ESSAIS = "Trop d'essais. Réessayez dans 15 minutes."


@dataclass(frozen=True)
class SessionOuverte:
    jeton: str
    expire: datetime
    redirection: str


def _ouvrir(conn: sqlite3.Connection, role: str, ref_id: int, duree: timedelta, maintenant: datetime,
            redirection: str) -> SessionOuverte:
    jeton, emp = nouveau_jeton()
    fin = maintenant + duree
    depot.ouvrir_session(conn, emp, role, ref_id, fin)
    return SessionOuverte(jeton, fin, redirection)


def session_du_jeton(conn: sqlite3.Connection, jeton: str | None, maintenant: datetime) -> Session | None:
    if not jeton or len(jeton) > 100:
        return None
    return depot.session(conn, empreinte_jeton(jeton), maintenant)


def inscrire_patient(conn: sqlite3.Connection, i: InscriptionIn, duree: timedelta, maintenant: datetime
                     ) -> SessionOuverte | dict:
    """Compte du patient. Si un proche l'ouvre pour lui (patient sans smartphone), le proche reçoit son code de proche
    et AUCUNE session patient n'est ouverte sur son téléphone."""
    tel = telephone_normalise(i.telephone)
    if tel is None:
        raise Invalide("Numéro de téléphone invalide.")
    if not pin_valide(i.pin) or i.pin != i.pin2:
        raise Invalide("Le code secret doit avoir 6 chiffres, pas tous identiques ni une suite simple, "
                       "et être tapé deux fois de la même façon.")
    if i.nom_proche is not None and not i.accord:
        raise Invalide("Cochez la case : votre proche doit être d'accord pour que vous saisissiez à sa place.")
    if depot.compte_par_telephone(conn, tel) is not None:
        raise Conflit("Ce numéro a déjà un compte : connectez-vous.")
    prenom = i.prenom.strip()
    pid = depot_patients.creer(conn, prenom, maintenant)
    if i.annee_naissance is not None:
        depot_patients.mettre_a_jour(conn, pid, {"annee_naissance": i.annee_naissance})
    try:
        depot.creer_compte_patient(conn, pid, tel, hacher(i.pin), maintenant)
    except sqlite3.IntegrityError:                 # deux inscriptions simultanées du même numéro
        raise Conflit("Ce numéro a déjà un compte : connectez-vous.") from None
    if i.nom_proche is not None:
        code = nouveau_code()
        depot_acces.ajouter(conn, pid, "aidant", i.nom_proche.strip(), empreinte(code), maintenant)
        return {"ok": True, "code_proche": code, "prenom": prenom,
                "avertissement": "Notez ce code : il n'est affiché qu'une fois. Votre proche peut le retirer à tout moment."}
    return _ouvrir(conn, "patient", pid, duree, maintenant, f"/app/{pid}")


def connecter_patient(conn: sqlite3.Connection, c: ConnexionIn, limiteur: Limiteur, duree: timedelta,
                      maintenant: datetime) -> SessionOuverte:
    tel = telephone_normalise(c.telephone) or ""
    cle = f"patient:{tel}"
    if limiteur.bloque(cle, maintenant):
        raise TropDEssais(TROP_D_ESSAIS)
    compte = depot.compte_par_telephone(conn, tel) if tel else None
    bon = verifier(c.pin, compte["secret"] if compte else HACHAGE_LEURRE)   # même durée, compte connu ou non
    if compte is None or not bon:
        limiteur.echec(cle, maintenant)
        raise NonAutorise("Numéro ou code secret incorrect.")
    limiteur.succes(cle)
    return _ouvrir(conn, "patient", compte["patient_id"], duree, maintenant, f"/app/{compte['patient_id']}")


def inscrire_medecin(conn: sqlite3.Connection, i: InscriptionMedecinIn, duree: timedelta,
                     maintenant: datetime) -> SessionOuverte:
    email = email_normalise(i.email)
    if email is None or not mot_de_passe_valide(i.mot_de_passe):
        raise Invalide("E-mail invalide, ou mot de passe de moins de 10 caractères.")
    if depot.medecin_par_email(conn, email) is not None:
        raise Conflit("Cet e-mail a déjà un compte : connectez-vous.")
    try:
        mid = depot.creer_medecin(conn, i.nom.strip(), email, hacher(i.mot_de_passe), i.specialite.strip(), maintenant)
    except sqlite3.IntegrityError:
        raise Conflit("Cet e-mail a déjà un compte : connectez-vous.") from None
    return _ouvrir(conn, "medecin", mid, duree, maintenant, "/medecin/tableau")


def connecter_medecin(conn: sqlite3.Connection, c: ConnexionMedecinIn, limiteur: Limiteur, duree: timedelta,
                      maintenant: datetime) -> SessionOuverte:
    email = email_normalise(c.email) or ""
    cle = f"medecin:{email}"
    if limiteur.bloque(cle, maintenant):
        raise TropDEssais(TROP_D_ESSAIS)
    medecin = depot.medecin_par_email(conn, email) if email else None
    bon = verifier(c.mot_de_passe, medecin["secret"] if medecin else HACHAGE_LEURRE)
    if medecin is None or not bon:
        limiteur.echec(cle, maintenant)
        raise NonAutorise("E-mail ou mot de passe incorrect.")
    limiteur.succes(cle)
    return _ouvrir(conn, "medecin", medecin["id"], duree, maintenant, "/medecin/tableau")


def deconnecter(conn: sqlite3.Connection, jeton: str | None) -> None:
    if jeton and len(jeton) <= 100:
        depot.fermer_session(conn, empreinte_jeton(jeton))
