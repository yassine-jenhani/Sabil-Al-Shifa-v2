"""Base SQLite : une connexion par requête (pas de verrou global), transactions explicites, schéma versionné.
Aucune photo ni aucun son n'est jamais enregistré : seulement les valeurs confirmées."""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

# Chaque élément de la liste est une migration ; PRAGMA user_version garde le numéro de la dernière appliquée.
MIGRATIONS: list[str] = [
    """
    CREATE TABLE patient (
      id INTEGER PRIMARY KEY,
      prenom TEXT NOT NULL,
      unite TEXT NOT NULL DEFAULT 'g/L' CHECK (unite IN ('g/L', 'mg/dL', 'mmol/L')),
      traitements TEXT NOT NULL DEFAULT '[]',
      cible_min INTEGER NOT NULL DEFAULT 80,
      cible_max INTEGER NOT NULL DEFAULT 130,
      apres_repas_max INTEGER NOT NULL DEFAULT 180,
      objectif TEXT NOT NULL DEFAULT 'standard',
      type_diabete TEXT CHECK (type_diabete IN ('type1', 'type2')),
      grossesse INTEGER NOT NULL DEFAULT 0,
      annee_naissance INTEGER,
      vit_seul INTEGER NOT NULL DEFAULT 0,
      affichage TEXT NOT NULL DEFAULT 'auto' CHECK (affichage IN ('auto', 'grand', 'standard')),
      cree TEXT NOT NULL
    );
    CREATE TABLE mesure (
      id INTEGER PRIMARY KEY,
      patient_id INTEGER NOT NULL REFERENCES patient(id) ON DELETE CASCADE,
      date TEXT NOT NULL,
      mg INTEGER NOT NULL CHECK (mg BETWEEN 20 AND 600),
      moment TEXT NOT NULL,
      repas TEXT,
      source_heure TEXT NOT NULL DEFAULT 'telephone' CHECK (source_heure IN ('telephone', 'lecteur', 'feuille')),
      corrige INTEGER NOT NULL DEFAULT 0,
      symptomes INTEGER NOT NULL DEFAULT 0,
      saisi_par TEXT NOT NULL DEFAULT 'patient' CHECK (saisi_par IN ('patient', 'proche'))
    );
    CREATE INDEX mesure_patient_date ON mesure(patient_id, date);
    CREATE TABLE mesure_contexte (
      mesure_id INTEGER NOT NULL REFERENCES mesure(id) ON DELETE CASCADE,
      code TEXT NOT NULL,
      PRIMARY KEY (mesure_id, code)
    );
    CREATE TABLE suivi (
      patient_id INTEGER NOT NULL REFERENCES patient(id) ON DELETE CASCADE,
      element TEXT NOT NULL,
      date TEXT NOT NULL,
      PRIMARY KEY (patient_id, element)
    );
    CREATE TABLE plan (
      patient_id INTEGER PRIMARY KEY REFERENCES patient(id) ON DELETE CASCADE,
      donnees TEXT NOT NULL,
      maj TEXT NOT NULL
    );
    CREATE TABLE prise (
      patient_id INTEGER NOT NULL REFERENCES patient(id) ON DELETE CASCADE,
      cle TEXT NOT NULL,
      statut TEXT NOT NULL CHECK (statut IN ('pris', 'pas_encore')),
      par TEXT NOT NULL CHECK (par IN ('patient', 'aidant')),
      quand TEXT NOT NULL,
      PRIMARY KEY (patient_id, cle)
    );
    CREATE TABLE code_acces (
      id INTEGER PRIMARY KEY,
      patient_id INTEGER NOT NULL REFERENCES patient(id) ON DELETE CASCADE,
      role TEXT NOT NULL CHECK (role IN ('aidant', 'medecin')),
      nom TEXT NOT NULL,
      empreinte TEXT NOT NULL UNIQUE,
      cree TEXT NOT NULL,
      expire TEXT,
      actif INTEGER NOT NULL DEFAULT 1
    );
    CREATE INDEX code_acces_patient ON code_acces(patient_id);
    CREATE TABLE question (
      id INTEGER PRIMARY KEY,
      patient_id INTEGER NOT NULL REFERENCES patient(id) ON DELETE CASCADE,
      quand TEXT NOT NULL,
      texte TEXT NOT NULL,
      original TEXT,
      origine TEXT NOT NULL CHECK (origine IN ('ecrit', 'voix', 'proche'))
    );
    CREATE TABLE reponse_controle (
      patient_id INTEGER NOT NULL REFERENCES patient(id) ON DELETE CASCADE,
      controle TEXT NOT NULL,
      code TEXT NOT NULL,
      reponse TEXT NOT NULL CHECK (reponse IN ('oui', 'non', 'ne_sait_pas')),
      par TEXT NOT NULL DEFAULT 'patient' CHECK (par IN ('patient', 'proche')),
      PRIMARY KEY (patient_id, controle, code)
    );
    CREATE TABLE compte_patient (
      patient_id INTEGER PRIMARY KEY REFERENCES patient(id) ON DELETE CASCADE,
      telephone TEXT NOT NULL UNIQUE,
      secret TEXT NOT NULL,
      cree TEXT NOT NULL
    );
    CREATE TABLE medecin (
      id INTEGER PRIMARY KEY,
      nom TEXT NOT NULL,
      email TEXT NOT NULL UNIQUE,
      secret TEXT NOT NULL,
      specialite TEXT NOT NULL DEFAULT '',
      cree TEXT NOT NULL
    );
    CREATE TABLE lien_medecin (
      medecin_id INTEGER NOT NULL REFERENCES medecin(id) ON DELETE CASCADE,
      patient_id INTEGER NOT NULL REFERENCES patient(id) ON DELETE CASCADE,
      code_id INTEGER NOT NULL REFERENCES code_acces(id) ON DELETE CASCADE,
      cree TEXT NOT NULL,
      PRIMARY KEY (medecin_id, patient_id)
    );
    CREATE TABLE session (
      empreinte TEXT PRIMARY KEY,
      role TEXT NOT NULL CHECK (role IN ('patient', 'medecin')),
      ref_id INTEGER NOT NULL,
      expire TEXT NOT NULL
    );
    CREATE TABLE abonnement_push (
      id INTEGER PRIMARY KEY,
      patient_id INTEGER NOT NULL REFERENCES patient(id) ON DELETE CASCADE,
      role TEXT NOT NULL CHECK (role IN ('patient', 'aidant')),
      code_id INTEGER REFERENCES code_acces(id) ON DELETE CASCADE,
      endpoint TEXT NOT NULL UNIQUE,
      donnees TEXT NOT NULL,
      cree TEXT NOT NULL
    );
    CREATE TABLE envoi_push (
      patient_id INTEGER NOT NULL REFERENCES patient(id) ON DELETE CASCADE,
      role TEXT NOT NULL,
      cle TEXT NOT NULL,
      quand TEXT NOT NULL,
      PRIMARY KEY (patient_id, role, cle)
    );
    """,
]


class Database:
    def __init__(self, chemin: Path | str):
        self.chemin = str(chemin)

    def _ouvrir(self) -> sqlite3.Connection:
        # check_same_thread=False : FastAPI peut ouvrir la connexion (dépendance) et l'utiliser (route) dans deux fils
        # différents ; la connexion n'est jamais partagée entre deux requêtes.
        conn = sqlite3.connect(self.chemin, timeout=10, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA busy_timeout = 10000")
        return conn

    @contextmanager
    def connexion(self) -> Iterator[sqlite3.Connection]:
        """Une unité de travail : tout est validé à la fin, ou tout est annulé si une erreur survient."""
        conn = self._ouvrir()
        try:
            yield conn
            conn.commit()
        except BaseException:
            conn.rollback()
            raise
        finally:
            conn.close()

    def migrer(self) -> int:
        conn = self._ouvrir()
        try:
            conn.execute("PRAGMA journal_mode = WAL")
            version = conn.execute("PRAGMA user_version").fetchone()[0]
            for numero, script in enumerate(MIGRATIONS[version:], start=version + 1):
                conn.executescript(f"BEGIN; {script}; PRAGMA user_version = {numero}; COMMIT;")
            return conn.execute("PRAGMA user_version").fetchone()[0]
        finally:
            conn.close()


def iso(moment) -> str:
    """datetime -> texte à la minute ; date -> AAAA-MM-JJ."""
    return moment.isoformat(timespec="minutes") if hasattr(moment, "hour") else moment.isoformat()
