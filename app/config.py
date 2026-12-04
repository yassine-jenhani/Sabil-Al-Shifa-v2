from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import SecretStr


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="SHIFA_", extra="ignore")

    demo: bool = False                      # secure by default
    exiger_relecture: bool = True
    db_path: Path = Path("shifa.db")
    dossier_cles: Path = Path(".")

gemini_api_key: SecretStr | None = None
gemini_model: str = "gemini-2.5-flash"