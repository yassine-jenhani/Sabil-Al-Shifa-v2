"""Dépendances communes des routes : configuration, connexion (une par requête), heure, IA, limiteur d'essais.
Tout vient de app.state, posé une fois par create_app : les tests remplacent l'IA et l'horloge sans rien patcher."""
import sqlite3
from collections.abc import Callable, Iterator
from datetime import datetime
from typing import Annotated

from fastapi import Depends, Request

from app.config import Settings
from app.ia import IA
from app.security.limiteur import Limiteur
from app.services.notifications import Envoyeur


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_conn(request: Request) -> Iterator[sqlite3.Connection]:
    with request.app.state.db.connexion() as conn:
        yield conn


def get_maintenant(request: Request) -> datetime:
    horloge: Callable[[], datetime] = request.app.state.horloge
    return horloge()


def get_ia(request: Request) -> IA:
    return request.app.state.ia


def get_limiteur(request: Request) -> Limiteur:
    return request.app.state.limiteur


def get_envoyeur(request: Request) -> Envoyeur:
    return request.app.state.envoyer


# scope="function" : la transaction est validée AVANT l'envoi de la réponse ; une erreur d'écriture devient une
# erreur 500 au lieu d'un « ok » mensonger.
Conn = Annotated[sqlite3.Connection, Depends(get_conn, scope="function")]
Config = Annotated[Settings, Depends(get_settings)]
Maintenant = Annotated[datetime, Depends(get_maintenant)]
IADep = Annotated[IA, Depends(get_ia)]
LimiteurDep = Annotated[Limiteur, Depends(get_limiteur)]
EnvoyeurDep = Annotated[Envoyeur, Depends(get_envoyeur)]
