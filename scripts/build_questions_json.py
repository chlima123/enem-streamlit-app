"""
Main script: reads selected_questions.md, extracts from PDFs, saves questions.json.
Also extracts question images (PNG) for questions with figures/diagrams.
Run from project root: python scripts/build_questions_json.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from scripts.parse_selection import parse_selection
from src.pdf_extractors import (
    extract_answer_from_gb,
    extract_question_from_pv,
    extract_question_image,
    get_pdf_paths,
    get_day,
)
from src.models import Question, Alternatives
from src.storage import save_questions

IMAGES_DIR = ROOT / "data" / "images"


def build() -> None:
    md_path = ROOT / "data" / "selected_questions.md"
    selection = parse_selection(md_path)
    print(f"\nBuilding questions.json for {len(selection)} questions...\n")

    questions = []
    warnings = []

    for year, qnum in selection:
        qid = f"{year}-{qnum}"
        day = get_day(qnum)
        exam_pdf, ans_pdf = get_pdf_paths(year, qnum)

        # ── Answer ────────────────────────────────────────────────────────────
        answer = extract_answer_from_gb(year, qnum)
        if not answer:
            answer = "?"
            warnings.append(f"  ⚠️  {qid}: Gabarito não encontrado")

        # ── Question text ──────────────────────────────────────────────────────
        extracted = extract_question_from_pv(year, qnum)
        if extracted:
            q_text = extracted["question_text"]
            alts_raw = extracted["alternatives"]
            notes = extracted.get("notes")
            extraction_ok = extracted.get("extraction_ok", True)
        else:
            q_text = f"[TEXTO NÃO EXTRAÍDO — preencher manualmente]\nAno: {year} | Questão: {qnum}"
            alts_raw = {}
            notes = "⚠️ PDF não encontrado ou extração falhou. Preencha manualmente em data/questions.json."
            extraction_ok = False
            if not exam_pdf:
                warnings.append(f"  ⚠️  {qid}: PDF de prova não encontrado (D{day} de {year})")

        # ── Image extraction ───────────────────────────────────────────────────
        img_path = None
        if exam_pdf:
            img_result = extract_question_image(year, qnum, IMAGES_DIR)
            if img_result:
                # Store as relative path from project root
                img_path = str(img_result.relative_to(ROOT))

        alts = Alternatives(
            A=alts_raw.get("A", ""),
            B=alts_raw.get("B", ""),
            C=alts_raw.get("C", ""),
            D=alts_raw.get("D", ""),
            E=alts_raw.get("E", ""),
        )

        q = Question(
            id=qid,
            year=year,
            number=qnum,
            day=day,
            source_exam_pdf=str(exam_pdf) if exam_pdf else "",
            source_answer_pdf=str(ans_pdf) if ans_pdf else "",
            question_text=q_text,
            alternatives=alts,
            official_answer=answer,
            extraction_ok=extraction_ok,
            notes=notes,
            image_path=img_path,
        )
        questions.append(q)

        img_status = "🖼️ " if img_path else "  "
        text_status = "✅" if extraction_ok and answer != "?" else "⚠️ "
        print(f"  {text_status}{img_status} {qid}: answer={answer}, alts={list(alts_raw.keys())}")

    save_questions(questions)

    if warnings:
        print(f"\n{'='*50}")
        print("AVISOS:")
        for w in warnings:
            print(w)
        print(f"{'='*50}")

    imgs = sum(1 for q in questions if q.image_path)
    print(f"\nDone! {len(questions)} questions, {imgs} with images.")


if __name__ == "__main__":
    build()
