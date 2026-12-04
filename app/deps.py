"""Dépendances FastAPI : la base, l'horloge et le lecteur de photo viennent de app.state (injectés par creer_app)."""
import sqlite3
from collections.abc import Callable
from datetime import datetime
from typing import Annotated

from fastapi import Depends, HTTPException, Request

from app.domain.profil import Profil
from app.repository import profil_de
from app.services.lecture import Lecteur

from app.services.question import Modele
from app.services.synthese import Texte


def get_modele(request: Request) -> Modele:
    modele = request.app.state.modele
    if modele is None:
        raise HTTPException(503, "Service de compréhension des questions indisponible")
    return modele


def get_modele_texte(request: Request) -> Texte | None:
    return request.app.state.modele_texte


ModeleQuestion = Annotated[Modele, Depends(get_modele)]
ModeleTexte = Annotated[Texte | None, Depends(get_modele_texte)]


def get_db(request: Request) -> sqlite3.Connection:
    return request.app.state.db


def get_maintenant(request: Request) -> Callable[[], datetime]:
    return request.app.state.maintenant


def get_lecteur(request: Request) -> Lecteur:
    return request.app.state.lire


Db = Annotated[sqlite3.Connection, Depends(get_db)]
Maintenant = Annotated[Callable[[], datetime], Depends(get_maintenant)]
LecteurPhoto = Annotated[Lecteur, Depends(get_lecteur)]


def profil_ou_404(db: sqlite3.Connection, patient_id: int) -> Profil:
    profil = profil_de(db, patient_id)
    if profil is None:
        raise HTTPException(404, "Patient inconnu")
    return profil

def get_relectures(request: Request) -> Callable[[], dict[str, str]]:
    return request.app.state.relectures


Relectures = Annotated[Callable[[], dict[str, str]], Depends(get_relectures)]