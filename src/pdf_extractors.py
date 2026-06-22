"""PDF extraction utilities for ENEM exams."""
import re
from pathlib import Path
from typing import Optional, Dict, Tuple

import fitz  # pymupdf

BASE_PATH = Path(__file__).parent.parent.parent / "provas_passadas"


def get_day(question_number: int) -> int:
    """D1 = questions 1-90, D2 = questions 91-180."""
    return 1 if question_number <= 90 else 2


def get_pdf_paths(year: int, question_number: int) -> Tuple[Optional[Path], Optional[Path]]:
    """Return (exam_pdf_path, answer_pdf_path) for the given year/question."""
    day = get_day(question_number)
    year_dir = BASE_PATH / str(year)

    if day == 1:
        exam_pdf = year_dir / f"{year}_PV_impresso_D1_CD1.pdf"
        ans_pdf = year_dir / f"{year}_GB_impresso_D1_CD1.pdf"
    else:
        exam_pdf = year_dir / f"{year}_PV_impresso_D2_CD7.pdf"
        ans_pdf = year_dir / f"{year}_GB_impresso_D2_CD7.pdf"

    return (
        exam_pdf if exam_pdf.exists() else None,
        ans_pdf if ans_pdf.exists() else None,
    )


def extract_answer_from_gb(year: int, question_number: int) -> Optional[str]:
    """Extract official answer from gabarito PDF."""
    _, ans_pdf = get_pdf_paths(year, question_number)
    if not ans_pdf:
        return None

    try:
        doc = fitz.open(str(ans_pdf))
        text = "\n".join(page.get_text() for page in doc)
        doc.close()
    except Exception:
        return None

    # Pattern: "136\nA" or "136  A"
    pattern = rf'\b{question_number}\b[\s\n]+([A-E])\b'
    match = re.search(pattern, text)
    if match:
        return match.group(1)

    # Alternative: table row "136  A"
    pattern2 = rf'^{question_number}\s+([A-E])\s*$'
    match2 = re.search(pattern2, text, re.MULTILINE)
    if match2:
        return match2.group(1)

    return None


def extract_question_from_pv(year: int, question_number: int) -> Optional[Dict]:
    """
    Extract question text and alternatives from exam PDF.
    Returns dict with keys: question_text, alternatives (A-E), notes.
    """
    exam_pdf, _ = get_pdf_paths(year, question_number)
    if not exam_pdf:
        return None

    try:
        doc = fitz.open(str(exam_pdf))
        full_text = "\n".join(page.get_text() for page in doc)
        doc.close()
    except Exception:
        return None

    # Find the question block
    # Pattern handles both "QUESTÃO 136" and "QUESTÃO\n136"
    start_pattern = rf'QUESTÃO\s+{question_number}\b'
    next_pattern = rf'QUESTÃO\s+{question_number + 1}\b'

    start_match = re.search(start_pattern, full_text, re.IGNORECASE)
    if not start_match:
        return None

    # Find end (next question or end of exam markers)
    end_match = re.search(next_pattern, full_text[start_match.end():], re.IGNORECASE)
    if end_match:
        block = full_text[start_match.end(): start_match.end() + end_match.start()]
    else:
        # Last question in section — take up to 3000 chars
        block = full_text[start_match.end(): start_match.end() + 3000]

    # Clean watermarks / page markers (repeated ENEM20XX patterns)
    block = re.sub(r'(?:ENEM\d{4}){3,}[\w\d]*', '', block)
    block = re.sub(r'\*\d+[A-Z]+\d+\*', '', block)  # page codes like *020325AZ16*
    block = re.sub(r'M\d{4}ENEM\d{4}', '', block)
    block = block.strip()

    # Parse alternatives
    alt_pattern = r'^([A-E])\s{1,4}(.+?)(?=^[A-E]\s{1,4}|\Z)'
    alternatives: Dict[str, str] = {}
    for m in re.finditer(alt_pattern, block, re.MULTILINE | re.DOTALL):
        letter = m.group(1)
        content = m.group(2).strip()
        # Remove sub-alternatives noise (I, II etc are not alt letters)
        if letter in "ABCDE":
            alternatives[letter] = content

    # Question text = block before first alternative
    first_alt = re.search(r'^[A-E]\s{1,4}', block, re.MULTILINE)
    if first_alt:
        question_text = block[:first_alt.start()].strip()
    else:
        question_text = block.strip()

    # Detect if question likely has images (short text = probably image-heavy)
    has_images = len(question_text) < 80 and not alternatives

    notes = None
    if has_images:
        notes = "⚠️ Questão provavelmente contém imagens/gráficos. Texto pode estar incompleto."

    return {
        "question_text": question_text,
        "alternatives": alternatives,
        "notes": notes,
        "extraction_ok": bool(question_text) and len(alternatives) >= 3,
    }


# ── Image extraction ──────────────────────────────────────────────────────────

import fitz as _fitz  # already imported above, alias for clarity


def _find_question_location(doc, question_number: int):
    """Return (page_idx, rect) for the given question header, or None."""
    patterns = [f"Questão {question_number}", f"QUESTÃO {question_number}"]
    for i, page in enumerate(doc):
        for pat in patterns:
            hits = page.search_for(pat)
            if hits:
                return i, hits[0]
    return None, None


def extract_question_image(
    year: int,
    question_number: int,
    output_dir: "Path",
    zoom: float = 2.5,
) -> "Optional[Path]":
    """
    Render the question region from the exam PDF as a PNG and save to output_dir.
    Handles both single-column and two-column ENEM layouts.
    Returns the saved path, or None on failure.
    """
    exam_pdf, _ = get_pdf_paths(year, question_number)
    if not exam_pdf:
        return None

    try:
        doc = _fitz.open(str(exam_pdf))
    except Exception:
        return None

    page_idx, q_rect = _find_question_location(doc, question_number)
    if page_idx is None:
        doc.close()
        return None

    _, next_rect_raw = _find_question_location(doc, question_number + 1)
    next_page_idx = None
    next_rect = None
    for i, page in enumerate(doc):
        for pat in [f"Questão {question_number + 1}", f"QUESTÃO {question_number + 1}"]:
            hits = page.search_for(pat)
            if hits:
                next_page_idx = i
                next_rect = hits[0]
                break
        if next_page_idx is not None:
            break

    page = doc[page_idx]
    page_w = page.rect.width
    page_h = page.rect.height
    col_mid = page_w / 2
    margin = 6  # px above question header

    # ── Determine clip rectangle ───────────────────────────────────────────────
    q_x = q_rect.x0
    q_y = q_rect.y0

    if next_page_idx is None or next_page_idx > page_idx:
        # Next question is on a later page (or doesn't exist).
        # Determine if this page uses two-column layout by checking for any
        # question header in the opposite column on the same page.
        page_hits = (page.search_for("Questão") +
                     page.search_for("QUESTÃO"))
        has_right_col = any(h.x0 > col_mid for h in page_hits)
        has_left_col  = any(h.x0 < col_mid for h in page_hits)

        if has_right_col and has_left_col:
            # Two-column page: clip to the question's column
            if q_x < col_mid:
                clip = _fitz.Rect(0, q_y - margin, col_mid, page_h)
            else:
                clip = _fitz.Rect(col_mid, q_y - margin, page_w, page_h)
        else:
            # Single-column page: clip full width
            clip = _fitz.Rect(0, q_y - margin, page_w, page_h)
    else:
        # Next question is on the same page
        nx = next_rect.x0
        ny = next_rect.y0
        same_row = abs(ny - q_y) < 20  # within 20px vertically = same row

        q_in_left = q_x < col_mid
        n_in_left = nx < col_mid

        if same_row and q_in_left and not n_in_left:
            # Same start row, Q left / next right → Q fills left column to bottom
            clip = _fitz.Rect(0, q_y - margin, col_mid, page_h)
        elif same_row and not q_in_left and n_in_left:
            # Same start row, Q right / next left → Q fills right column to bottom
            clip = _fitz.Rect(col_mid, q_y - margin, page_w, page_h)
        elif q_in_left and not n_in_left:
            # Different rows, different columns (e.g. next Q starts earlier in right col)
            clip = _fitz.Rect(0, q_y - margin, col_mid, page_h)
        elif not q_in_left and n_in_left:
            clip = _fitz.Rect(col_mid, q_y - margin, page_w, page_h)
        else:
            # Same column, stacked — use Y boundary
            bottom = max(ny - margin, q_y + 50)
            page_hits = (page.search_for("Questão") +
                         page.search_for("QUESTÃO"))
            is_two_col = (any(h.x0 > col_mid for h in page_hits) and
                          any(h.x0 < col_mid for h in page_hits))
            if is_two_col:
                right_bound = col_mid if q_in_left else page_w
                left_bound  = 0 if q_in_left else col_mid
            else:
                left_bound, right_bound = 0, page_w
            clip = _fitz.Rect(left_bound, q_y - margin, right_bound, bottom)

    # ── Render ────────────────────────────────────────────────────────────────
    output_dir.mkdir(parents=True, exist_ok=True)
    out_path = output_dir / f"{year}_{question_number}.png"

    mat = _fitz.Matrix(zoom, zoom)
    pix = page.get_pixmap(matrix=mat, clip=clip, colorspace=_fitz.csRGB)
    # Use tobytes() + open() to avoid PyMuPDF's file-removal step on mounted filesystems
    with open(str(out_path), 'wb') as f:
        f.write(pix.tobytes("png"))
    doc.close()
    return out_path
