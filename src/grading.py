"""Grading logic."""
from typing import Dict, List
from src.models import Question


def grade(questions: List[Question], answers: Dict[str, str]) -> Dict:
    """
    answers: {question_id: chosen_alternative}
    Returns summary dict.
    """
    results = []
    correct = 0
    for q in questions:
        user_ans = answers.get(q.id, "")
        is_correct = user_ans.upper() == q.official_answer.upper()
        if is_correct and user_ans:
            correct += 1
        results.append({
            "id": q.id,
            "year": q.year,
            "number": q.number,
            "user_answer": user_ans,
            "official_answer": q.official_answer,
            "correct": is_correct,
            "answered": bool(user_ans),
        })
    total = len(questions)
    answered = sum(1 for r in results if r["answered"])
    return {
        "correct": correct,
        "total": total,
        "answered": answered,
        "percent": round(correct / total * 100, 1) if total else 0,
        "results": results,
    }
