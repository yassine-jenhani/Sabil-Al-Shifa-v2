"""Remplit la base avec les données de démonstration FICTIVES.  Lancer : python -m scripts.seed"""
from app.config import Settings
from app.demo import COMPTE_MEDECIN, COMPTES_PATIENTS, semer_tout
from app.domain.horodatage import maintenant_local
from app.repository.database import Database


def main() -> None:
    settings = Settings()
    db = Database(settings.db_path)
    db.migrer()
    with db.connexion() as conn:
        if conn.execute("SELECT COUNT(*) FROM patient").fetchone()[0]:
            raise SystemExit(f"{settings.db_path} contient déjà des patients : supprimez-la pour repartir de zéro.")
        d = semer_tout(conn, maintenant_local())
    print(f"Base : {settings.db_path}")
    print(f"Hédi : /app/{d.hedi} (mode démo seulement)")
    print(f"Am Hédi : /app/{d.am_hedi} ; code de sa fille (proche) : {d.code_aidant_am_hedi} ; "
          f"code médecin : {d.code_medecin_am_hedi}")
    print(f"Sarra : /app/{d.sarra}")
    print(f"Lalla Fatma (téléphone à touches) : espace de son fils sur /aidant, code {d.code_proche_lalla_fatma}")
    comptes = " ; ".join(f"{cle} {tel} / {pin}" for cle, (tel, pin) in COMPTES_PATIENTS.items())
    print(f"Comptes patients : {comptes}")
    print(f"Compte médecin : {COMPTE_MEDECIN[1]} / {COMPTE_MEDECIN[2]}")


if __name__ == "__main__":
    main()
