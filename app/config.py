from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

TAILLE_MAX = 8 * 1024 * 1024        # 8 Mo : photos et messages vocaux


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="SHIFA_", extra="ignore")

    demo: bool = False                      # secure by default
    exiger_relecture: bool = True
    db_path: Path = Path("data/shifa.db")
    dossier_cles: Path = Path(".")
    gemini_api_key: SecretStr | None = None
    gemini_model: str = "gemini-2.5-flash"