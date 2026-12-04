from pydantic import BaseModel, Field


class NomIn(BaseModel):
    nom: str = Field(min_length=1, max_length=40)


class CodeIn(BaseModel):
    code: str = Field(min_length=6, max_length=20)


class PriseAidantIn(CodeIn):
    cle: str = Field(max_length=80)
    statut: str = Field(pattern=r"^(pris|pas_encore)$")


class CleAbonnement(BaseModel):
    p256dh: str = Field(min_length=10, max_length=200)
    auth: str = Field(min_length=8, max_length=100)


class Abonnement(BaseModel):
    endpoint: str = Field(pattern=r"^https://", max_length=1000)
    keys: CleAbonnement


class AbonnementIn(BaseModel):
    abonnement: Abonnement


class AbonnementAidantIn(CodeIn):
    abonnement: Abonnement
