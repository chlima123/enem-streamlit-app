"""
Detects table blocks embedded in ENEM question text (from PDF extraction)
and returns HTML with <table> elements replacing the raw token sequences.
"""
import re
from typing import Optional, Tuple


# ── Triggers that announce a table in the question ──────────────────────────
_TABLE_TRIGGERS = re.compile(
    r'(?:apresentad[oa]s? (?:no|na|no seguinte|na seguinte)\s+quadro|'
    r'(?:no|na|o|a)\s+quadro[^.\n]{0,80}(?:fornece|apresenta|mostra|indica|segue)[^.\n]*|'
    r'(?:no|na|o|a)\s+quadro a seguir|'
    r'seguinte\s+quadro|'
    r'(?:no|na|o|a)\s+tabela[^.\n]*|'
    r'lista[^.\n]*(?:em|no|na)\s+(?:um\s+)?quadro|'
    r'registrad[oa]s? (?:no|na) quadro)',
    re.IGNORECASE,
)


def _is_numeric(token: str) -> bool:
    """True if token looks like a number (may include spaces/commas/dots)."""
    return bool(re.match(r'^[\d][\d\s,\. ]*$', token.strip()))


def _is_continuation(line: str) -> bool:
    """True if this line is a continuation of the previous header cell."""
    if not line:
        return False
    first = line.split()[0] if line.split() else ''
    return (
        line[0].islower()
        or first.lower() in {
            'de', 'do', 'da', 'dos', 'das', 'por', 'em', 'no', 'na',
            'nos', 'nas', 'e', 'a', 'o', 'ou', 'que', 'para', 'com',
            'ao', 'aos', 'às', 'num', 'numa',
        }
    )


def _merge_continuations(lines: list) -> list:
    """Merge wrapped header lines into single cells."""
    merged: list = []
    for line in lines:
        if merged and _is_continuation(line):
            merged[-1] = merged[-1].rstrip() + ' ' + line.lstrip()
        else:
            merged.append(line)
    return merged


def _detect_col_count(tokens: list) -> Optional[int]:
    """
    Detect column count by checking tail of token list for
    (text, num, num...) row patterns.
    """
    for n_cols in range(2, 6):
        n_check = min(4, len(tokens) // n_cols)
        if n_check < 2:
            continue
        tail = tokens[-(n_check * n_cols):]
        rows = [tail[i:i + n_cols] for i in range(0, len(tail), n_cols)
                if len(tail[i:i + n_cols]) == n_cols]
        valid = bool(rows) and all(
            not _is_numeric(r[0]) and all(_is_numeric(c) for c in r[1:])
            for r in rows
        )
        if valid:
            return n_cols
    return None


def _split_table_block(text: str) -> Optional[Tuple[str, str, str]]:
    """
    Find a table trigger and split into (pre_text, table_block, post_text).
    Returns None if no table detected.
    """
    trigger_match = _TABLE_TRIGGERS.search(text)
    if not trigger_match:
        return None

    # Move past the sentence end (first \n after trigger)
    after_trigger = text[trigger_match.end():]
    nl = after_trigger.find('\n')
    if nl == -1:
        return None

    pre = text[: trigger_match.end() + nl].rstrip()
    rest = after_trigger[nl:].lstrip('\n')

    # ── Find where the table ends ─────────────────────────────────────────
    # Strategy: the last numeric line in `rest` is the last data cell.
    # Everything after that is post-table closing text.
    lines = rest.split('\n')
    last_numeric_idx = -1
    for i, line in enumerate(lines):
        if line.strip() and _is_numeric(line.strip()):
            last_numeric_idx = i

    if last_numeric_idx >= 0:
        table_block = '\n'.join(lines[: last_numeric_idx + 1]).strip()
        post = '\n'.join(lines[last_numeric_idx + 1 :]).strip()
    else:
        table_block = rest.strip()
        post = ''

    return pre, table_block, post


def _build_table_html(block: str, n_cols: int) -> str:
    """Render a detected table block as styled HTML <table>."""
    raw_lines = [l.strip() for l in block.split('\n') if l.strip()]
    tokens = _merge_continuations(raw_lines)

    # ── Find where data rows start ────────────────────────────────────────
    data_start = 0
    for i in range(len(tokens) - n_cols + 1):
        group = tokens[i:i + n_cols]
        if (len(group) == n_cols
                and not _is_numeric(group[0])
                and all(_is_numeric(c) for c in group[1:])):
            data_start = i
            break

    header_tokens = tokens[:data_start]
    data_tokens = tokens[data_start:]

    # ── Header HTML ───────────────────────────────────────────────────────
    header_html = ''
    if len(header_tokens) == n_cols:
        cells = ''.join(f'<th style="padding:8px 12px;border:1px solid #444">{h}</th>'
                        for h in header_tokens)
        header_html = f'<tr>{cells}</tr>'
    elif len(header_tokens) > n_cols:
        extra = header_tokens[: len(header_tokens) - n_cols]
        col_hs = header_tokens[len(header_tokens) - n_cols :]
        for e in extra:
            header_html += (
                f'<tr><th colspan="{n_cols}" '
                f'style="padding:6px 12px;border:1px solid #444;text-align:center">'
                f'{e}</th></tr>'
            )
        cells = ''.join(
            f'<th style="padding:8px 12px;border:1px solid #444">{h}</th>'
            for h in col_hs
        )
        header_html += f'<tr>{cells}</tr>'
    elif header_tokens:
        cells = ''.join(
            f'<th style="padding:8px 12px;border:1px solid #444">{h}</th>'
            for h in header_tokens
        )
        header_html = f'<tr>{cells}</tr>'

    # ── Data rows HTML ────────────────────────────────────────────────────
    rows_html = ''
    for i in range(0, len(data_tokens), n_cols):
        row = data_tokens[i:i + n_cols]
        if len(row) < n_cols:
            break
        label = f'<td style="padding:7px 12px;border:1px solid #ddd;font-weight:600">{row[0]}</td>'
        nums = ''.join(
            f'<td style="padding:7px 12px;border:1px solid #ddd;text-align:center">{c}</td>'
            for c in row[1:]
        )
        rows_html += f'<tr>{label}{nums}</tr>'

    return (
        '<div style="overflow-x:auto;margin:14px 0">'
        '<table style="border-collapse:collapse;width:100%;font-size:0.95rem">'
        f'<thead style="background:#1a1a2e;color:white">{header_html}</thead>'
        f'<tbody>{rows_html}</tbody>'
        '</table></div>'
    )


def render_question_html(question_text: str) -> str:
    """
    Convert raw question_text to display HTML, replacing any embedded table
    with a proper <table>. Safe to pass directly to st.markdown(unsafe_allow_html=True).
    """
    result = _split_table_block(question_text)

    if result is None:
        return f'<div class="question-text">{_nl2br(question_text)}</div>'

    pre, block, post = result

    # Detect column count from the (now clean) block
    raw_lines = [l.strip() for l in block.split('\n') if l.strip()]
    tokens = _merge_continuations(raw_lines)
    n_cols = _detect_col_count(tokens)

    if n_cols is None:
        # Fallback: preformatted block
        table_html = (
            '<pre style="background:#f8f9fa;padding:12px;border-radius:6px;'
            'overflow-x:auto;font-size:0.9rem;white-space:pre-wrap;margin:12px 0">'
            f'{_esc(block)}</pre>'
        )
    else:
        table_html = _build_table_html(block, n_cols)

    pre_html = f'<div class="question-text">{_nl2br(pre)}</div>' if pre else ''
    post_html = (
        f'<div class="question-text" style="margin-top:12px">{_nl2br(post)}</div>'
        if post else ''
    )

    return pre_html + table_html + post_html


def _esc(text: str) -> str:
    return (text.replace('&', '&amp;')
                .replace('<', '&lt;')
                .replace('>', '&gt;'))


def _nl2br(text: str) -> str:
    return _esc(text).replace('\n', '<br>')
