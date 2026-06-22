"""ENEM Practice Exam — Streamlit app."""
import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))

from src.storage import load_questions
from src.grading import grade
from src.table_renderer import render_question_html

# ──────────────────────────────────────────────
# Page config
# ──────────────────────────────────────────────
st.set_page_config(
    page_title="Simulado ENEM",
    page_icon="📝",
    layout="centered",
)

# ──────────────────────────────────────────────
# Custom CSS
# ──────────────────────────────────────────────
st.markdown("""
<style>
    .question-header {
        background: #1a1a2e;
        color: white;
        padding: 12px 20px;
        border-radius: 8px;
        margin-bottom: 16px;
    }
    .question-text {
        font-size: 1.05rem;
        line-height: 1.7;
        white-space: pre-wrap;
    }
    .warning-box {
        background: #fff3cd;
        border-left: 4px solid #ffc107;
        padding: 10px 14px;
        border-radius: 4px;
        margin-bottom: 12px;
        font-size: 0.9rem;
    }
    .result-correct {
        color: #198754;
        font-weight: bold;
    }
    .result-wrong {
        color: #dc3545;
        font-weight: bold;
    }
    .result-skip {
        color: #6c757d;
    }
    .stProgress > div > div {
        background-color: #0d6efd;
    }
</style>
""", unsafe_allow_html=True)

# ──────────────────────────────────────────────
# Session state initialisation
# ──────────────────────────────────────────────
if "questions" not in st.session_state:
    st.session_state.questions = load_questions()

if "current_index" not in st.session_state:
    st.session_state.current_index = 0

if "answers" not in st.session_state:
    st.session_state.answers = {}  # {question_id: "A"/"B"/...}

if "finished" not in st.session_state:
    st.session_state.finished = False

# ──────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────
questions = st.session_state.questions
total = len(questions)

def go_prev():
    st.session_state.current_index = max(0, st.session_state.current_index - 1)

def go_next():
    st.session_state.current_index = min(total - 1, st.session_state.current_index + 1)

def finish():
    st.session_state.finished = True

def restart():
    st.session_state.current_index = 0
    st.session_state.answers = {}
    st.session_state.finished = False

# ──────────────────────────────────────────────
# Guard: no questions loaded
# ──────────────────────────────────────────────
if not questions:
    st.error("Nenhuma questão encontrada. Execute `python scripts/build_questions_json.py` primeiro.")
    st.stop()

# ──────────────────────────────────────────────
# RESULT PAGE
# ──────────────────────────────────────────────
if st.session_state.finished:
    result = grade(questions, st.session_state.answers)

    st.title("📊 Resultado do Simulado")

    col1, col2, col3 = st.columns(3)
    col1.metric("Acertos", f"{result['correct']}/{result['total']}")
    col2.metric("Aproveitamento", f"{result['percent']}%")
    col3.metric("Respondidas", f"{result['answered']}/{result['total']}")

    # Progress bar
    st.progress(result["percent"] / 100)

    st.markdown("---")
    st.subheader("Detalhamento por questão")

    for r in result["results"]:
        if r["correct"]:
            icon = "✅"
            cls = "result-correct"
        elif not r["answered"]:
            icon = "⬜"
            cls = "result-skip"
        else:
            icon = "❌"
            cls = "result-wrong"

        user_display = r["user_answer"] if r["answered"] else "—"

        st.markdown(
            f"{icon} **ENEM {r['year']} – Q{r['number']}** &nbsp;|&nbsp; "
            f"Sua resposta: **{user_display}** &nbsp;|&nbsp; "
            f"Gabarito: **{r['official_answer']}**",
            unsafe_allow_html=True,
        )

    st.markdown("---")
    st.button("🔄 Refazer simulado", on_click=restart, type="primary")
    st.stop()

# ──────────────────────────────────────────────
# EXAM PAGE
# ──────────────────────────────────────────────
idx = st.session_state.current_index
q = questions[idx]

# ── Header ──
answered_count = len(st.session_state.answers)
st.markdown(
    f'<div class="question-header">'
    f'📝 Simulado ENEM &nbsp;|&nbsp; Questão {idx + 1} de {total} '
    f'&nbsp;|&nbsp; {answered_count} respondida(s)'
    f'</div>',
    unsafe_allow_html=True,
)

# ── Progress ──
st.progress((idx + 1) / total)

# ── Question meta ──
col_a, col_b = st.columns([1, 3])
col_a.markdown(f"**ENEM {q.year}**")
col_b.markdown(f"Questão **{q.number}**")

st.markdown("---")

# ── Warning if extraction failed ──
if q.notes:
    st.markdown(
        f'<div class="warning-box">{q.notes}</div>',
        unsafe_allow_html=True,
    )

# ── Question image (replaces or supplements text) ──────────────────────────
if q.image_path:
    img_file = ROOT / q.image_path
    if img_file.exists():
        st.image(str(img_file), use_container_width=True)
    else:
        st.markdown(render_question_html(q.question_text), unsafe_allow_html=True)
else:
    # ── Question text ──
    st.markdown(render_question_html(q.question_text), unsafe_allow_html=True)

st.markdown("---")

# ── Alternatives ──
alt_labels = {
    "A": q.alternatives.A,
    "B": q.alternatives.B,
    "C": q.alternatives.C,
    "D": q.alternatives.D,
    "E": q.alternatives.E,
}

# Build radio options (only show non-empty alternatives)
options = {k: v for k, v in alt_labels.items() if v.strip()}
radio_options = [f"{k}  —  {v}" for k, v in options.items()]
option_keys = list(options.keys())

# Find current selection index
current_answer = st.session_state.answers.get(q.id)
if current_answer and current_answer in option_keys:
    default_idx = option_keys.index(current_answer)
else:
    default_idx = None

selected = st.radio(
    "Escolha sua alternativa:",
    radio_options,
    index=default_idx,
    key=f"radio_{q.id}",
)

# Save answer
if selected:
    chosen_letter = selected.split("  —  ")[0].strip()
    st.session_state.answers[q.id] = chosen_letter

st.markdown("---")

# ── Navigation ──
col1, col2, col3 = st.columns([1, 1, 1])

with col1:
    st.button(
        "⬅️ Anterior",
        on_click=go_prev,
        disabled=(idx == 0),
        use_container_width=True,
    )

with col2:
    # Mini question map (dots)
    dots = ""
    for i, _q in enumerate(questions):
        if i == idx:
            dots += "🔵"
        elif _q.id in st.session_state.answers:
            dots += "🟢"
        else:
            dots += "⚪"
    st.markdown(f"<div style='text-align:center;font-size:0.6rem'>{dots}</div>", unsafe_allow_html=True)

with col3:
    if idx < total - 1:
        st.button(
            "Próxima ➡️",
            on_click=go_next,
            use_container_width=True,
        )
    else:
        st.button(
            "✅ Finalizar prova",
            on_click=finish,
            type="primary",
            use_container_width=True,
        )

# ── Sidebar: question map ──
with st.sidebar:
    st.subheader("Mapa de questões")
    for i, _q in enumerate(questions):
        answered = _q.id in st.session_state.answers
        if i == idx:
            label = f"🔵 {i+1}. ENEM {_q.year} Q{_q.number}"
        elif answered:
            label = f"🟢 {i+1}. ENEM {_q.year} Q{_q.number}"
        else:
            label = f"⚪ {i+1}. ENEM {_q.year} Q{_q.number}"

        if st.button(label, key=f"nav_{i}", use_container_width=True):
            st.session_state.current_index = i
            st.rerun()

    st.markdown("---")
    if st.button("✅ Finalizar prova", key="finish_sidebar", type="primary", use_container_width=True):
        finish()
        st.rerun()
