"""Crée les patients de démo.  Lancer depuis la racine : python -m scripts.seed"""
from datetime import datetime

from app.config import Settings
from app.repository import connexion
from app.repository.demo import semer


def main() -> None:
    db = connexion(Settings().db_path)
    print("Patient de démo créé, id =", semer(db, datetime.now()))


if __name__ == "__main__":
    main()