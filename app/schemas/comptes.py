from pydantic import BaseModel, Field


class InscriptionIn(BaseModel):
    prenom: str = Field(min_length=1, max_length=40)
    annee_naissance: int | None = Field(None, ge=1900, le=2100)
    telephone: str = Field(max_length=20)
    pin: str = Field(max_length=6)
    pin2: str = Field(max_length=6)
    nom_proche: str | None = Field(None, min_length=1, max_length=40)   # compte créé par un proche (patient sans smartphone)
    accord: bool = False                                                # le patient est d'accord


class ConnexionIn(BaseModel):
    telephone: str = Field(max_length=20)
    pin: str = Field(max_length=6)


class InscriptionMedecinIn(BaseModel):
    nom: str = Field(min_length=2, max_length=60)
    specialite: str = Field("", max_length=60)
    email: str = Field(max_length=120)
    mot_de_passe: str = Field(max_length=200)


class ConnexionMedecinIn(BaseModel):
    email: str = Field(max_length=120)
    mot_de_passe: str = Field(max_length=200)
