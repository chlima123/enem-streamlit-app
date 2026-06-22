"""Data models for ENEM questions."""
from pydantic import BaseModel
from typing import Optional


class Alternatives(BaseModel):
    A: str = ""
    B: str = ""
    C: str = ""
    D: str = ""
    E: str = ""


class Question(BaseModel):
    id: str
    year: int
    number: int
    day: int  # 1 or 2
    source_exam_pdf: str
    source_answer_pdf: str
    question_text: str
    alternatives: Alternatives
    official_answer: str  # A, B, C, D or E
    area: Optional[str] = None  # e.g. "Matemática", "Ciências da Natureza"
    extraction_ok: bool = True
    notes: Optional[str] = None
    image_path: Optional[str] = None  # relative path to PNG
