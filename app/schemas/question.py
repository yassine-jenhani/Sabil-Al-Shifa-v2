"""Corps de requête des questions sur le carnet."""
from pydantic import BaseModel, Field


class QuestionIn(BaseModel):
    texte: str = Field(min_length=2, max_length=300)

class QuestionPatientIn(BaseModel):
    texte: str = Field(min_length=1, max_length=500)
    original: str | None = Field(default=None, max_length=500)     # texte avant traduction ou transcription
    origine: str = Field(default="texte", max_length=20)