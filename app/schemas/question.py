"""Corps de requête des questions sur le carnet."""
from pydantic import BaseModel, Field


class QuestionIn(BaseModel):
    texte: str = Field(min_length=2, max_length=300)