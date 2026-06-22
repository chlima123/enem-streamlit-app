"""JSON storage helpers."""
import json
from pathlib import Path
from typing import List

from src.models import Question


DATA_PATH = Path(__file__).parent.parent / "data" / "questions.json"


def load_questions() -> List[Question]:
    if not DATA_PATH.exists():
        return []
    with open(DATA_PATH, encoding="utf-8") as f:
        raw = json.load(f)
    return [Question(**q) for q in raw]


def save_questions(questions: List[Question]) -> None:
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(DATA_PATH, "w", encoding="utf-8") as f:
        json.dump([q.model_dump() for q in questions], f, ensure_ascii=False, indent=2)
    print(f"Saved {len(questions)} questions to {DATA_PATH}")
