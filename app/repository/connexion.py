"""Connexion SQLite et schéma. Les photos ne sont JAMAIS conservées, seulement la valeur confirmée."""
import sqlite3

from app.domain.profil import OBJECTIFS

_STANDARD = OBJECTIFS["standard"]

SCHEMA = f"""
CREATE TABLE IF NOT EXISTS patient (
  id INTEGER PRIMARY KEY,
  prenom TEXT,
  unite TEXT,
  traitements TEXT NOT NULL DEFAULT '[]',
  cible_min INTEGER NOT NULL DEFAULT {_STANDARD["cible"][0]},
  cible_max INTEGER NOT NULL DEFAULT {_STANDARD["cible"][1]},
  apres_repas_max INTEGER NOT NULL DEFAULT {_STANDARD["apres"]},
  objectif TEXT NOT NULL DEFAULT 'standard',
  type_diabete TEXT,
  grossesse INTEGER NOT NULL DEFAULT 0,
  annee_naissance INTEGER,
  vit_seul INTEGER NOT NULL DEFAULT 0,
  affichage TEXT NOT NULL DEFAULT 'auto'
);
CREATE TABLE IF NOT EXISTS prise (
  patient_id INTEGER NOT NULL REFERENCES patient(id),
  cle TEXT NOT NULL,
  statut TEXT NOT NULL,
  par TEXT,
  quand TEXT,
  PRIMARY KEY (patient_id, cle)
);
CREATE TABLE IF NOT EXISTS plan (
  patient_id INTEGER PRIMARY KEY REFERENCES patient(id),
  json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS mesure (
  id INTEGER PRIMARY KEY,
  patient_id INTEGER NOT NULL REFERENCES patient(id),
  date TEXT NOT NULL,
  source_heure TEXT,
  mg INTEGER NOT NULL,
  moment TEXT NOT NULL,
  corrige INTEGER NOT NULL DEFAULT 0,
  symptomes INTEGER NOT NULL DEFAULT 0,
  repas TEXT
);
CREATE TABLE IF NOT EXISTS contexte (
  mesure_id INTEGER NOT NULL REFERENCES mesure(id),
  code TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS question_patient (
  id INTEGER PRIMARY KEY,
  patient_id INTEGER NOT NULL REFERENCES patient(id),
  quand TEXT,
  texte TEXT,
  original TEXT,
  origine TEXT
);
CREATE TABLE IF NOT EXISTS aidant (
  id INTEGER PRIMARY KEY,
  patient_id INTEGER NOT NULL REFERENCES patient(id),
  nom TEXT,
  empreinte TEXT NOT NULL UNIQUE,
  cree TEXT,
  actif INTEGER NOT NULL DEFAULT 1,
  role TEXT NOT NULL DEFAULT 'aidant',
  expire TEXT
);
CREATE TABLE IF NOT EXISTS reponse_controle (
  patient_id INTEGER NOT NULL REFERENCES patient(id),
  controle TEXT NOT NULL,
  code TEXT NOT NULL,
  reponse TEXT NOT NULL,
  PRIMARY KEY (patient_id, controle, code)
);
CREATE TABLE IF NOT EXISTS suivi (
  patient_id INTEGER NOT NULL REFERENCES patient(id),
  element TEXT NOT NULL,
  date TEXT NOT NULL,
  PRIMARY KEY (patient_id, element)
);
"""


def connexion(chemin: str) -> sqlite3.Connection:
    """Ouvre la base (":memory:" pour les tests) et crée le schéma."""
    db = sqlite3.connect(chemin, check_same_thread=False)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript(SCHEMA)
    db.commit()
    return db