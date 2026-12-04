"""Corps de requête des questions sur le carnet."""
from pydantic import BaseModel, Field
from typing import Literal

class QuestionIn(BaseModel):
    texte: str = Field(min_length=2, max_length=300)

class QuestionPatientIn(BaseModel):
    texte: str = Field(min_length=2, max_length=300)
    original: str | None = Field(default=None, max_length=600)    # transcription en tunisien, si la question vient de la voix
    origine: Literal["voix", "ecrit"] = "ecrit"