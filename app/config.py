"""Configuration, lue dans l'environnement (variables SHIFA_*) ou dans un fichier .env.
Sécurisée par défaut : démo coupée, fiches montrées seulement après relecture."""

from pathlib import Path

from pydantic import AliasChoices, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

RACINE = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="SHIFA_", extra="ignore")

    demo: bool = False  # true : liens directs ouverts, sans connexion (démonstration seulement)
    exiger_relecture: bool = True  # une fiche n'est montrée qu'après relecture par un médecin
    db_path: Path = Path("shifa.db")
    dossier_cles: Path = Path(".")  # clé privée des notifications (vapid_prive.pem)
    fichier_relectures: Path = RACINE / "data" / "fiches_relecture.json"

    gemini_api_key: SecretStr | None = Field(
        None, validation_alias=AliasChoices("SHIFA_GEMINI_API_KEY", "GEMINI_API_KEY")
    )
    modele_ia: str = "gemini-2.5-flash"

    vapid_contact: str = "mailto:equipe@exemple.invalid"
    notifications: bool = True  # boucle d'envoi des rappels (désactivée dans les tests)
    cookie_secure: bool = False  # true derrière HTTPS
    duree_session_jours: int = 30

    taille_max_photo: int = 8 * 1024 * 1024
    taille_max_audio: int = 4 * 1024 * 1024
