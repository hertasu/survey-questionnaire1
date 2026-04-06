"""
Digital Distraction & Focus Survey — Streamlit Web Application
Psychological state questionnaire assessing digital self-control.

Run:  streamlit run app_streamlit.py
Deps: pip install streamlit pandas
"""

import streamlit as st
import json
import csv
import re
import os
import io
from datetime import datetime

# ── Must be FIRST Streamlit call ──────────────────────────────────────────────
st.set_page_config(
    page_title="Digital Focus Survey",
    page_icon="🧠",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# ══════════════════════════════════════════════════════════════════════════════
# CONSTANTS  — demonstrates every required variable type
# ══════════════════════════════════════════════════════════════════════════════
QUESTIONS_FILE: str       = "questions.json"                     # str
_VERSION:       float     = 3.0                                  # float
_MAX_SCORE:     int       = 60                                   # int
_VALID_FORMATS: frozenset = frozenset({"txt", "csv", "json"})   # frozenset
_ANSWER_RANGE:  range     = range(0, 5)                          # range (valid scores 0–4)
_SCORES_VISIBLE: bool     = False                                 # bool  (scores hidden from user)
_ALLOWED_CHARS: set       = set(                                  # set
    "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ -'"
)

# Score bands as a tuple of tuples (tuple + nested values)
SCORE_BANDS: tuple = (                                            # tuple
    (0,  9,  "Minimal Distraction",
     "You show excellent self-regulation with digital devices during study. "
     "Your focus habits are strong and no intervention is required.",
     "#16a34a", "rgba(22,163,74,0.10)"),
    (10, 19, "Low Distraction",
     "You manage digital distractions fairly well. Minor lapses occur but "
     "they do not significantly impact your academic performance or wellbeing.",
     "#2563eb", "rgba(37,99,235,0.10)"),
    (20, 29, "Moderate Distraction",
     "Digital distraction is noticeably affecting your concentration. "
     "Consider structured focus techniques such as the Pomodoro method, "
     "app-blocking tools, or scheduled device-free study windows.",
     "#d97706", "rgba(217,119,6,0.10)"),
    (30, 39, "High Distraction",
     "Your device use is having a clear negative impact on your focus, "
     "study productivity, and mood. Actively applying self-regulation "
     "strategies is strongly advisable.",
     "#ea580c", "rgba(234,88,12,0.10)"),
    (40, 49, "Significant Digital Dependency",
     "Your relationship with digital devices is causing substantial difficulty "
     "with concentration and academic performance. Speaking with a student "
     "support advisor or counsellor is recommended.",
     "#dc2626", "rgba(220,38,38,0.10)"),
    (50, 60, "Severe Distraction — Support Advised",
     "Your responses suggest serious difficulty managing digital device use. "
     "This level of distraction and potential dependency may require professional "
     "psychological support. Please contact your institution's wellbeing services.",
     "#7f1d1d", "rgba(127,29,29,0.13)"),
)

# ══════════════════════════════════════════════════════════════════════════════
# GLOBAL CSS
# ══════════════════════════════════════════════════════════════════════════════
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Lora:ital,wght@0,400;0,500;0,600;1,400&family=Inter:wght@300;400;500;600&display=swap');

html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

/* Page background */
.stApp {
    background: linear-gradient(135deg, #0d1f35 0%, #17304f 55%, #0b1d30 100%);
    min-height: 100vh;
}
.main .block-container {
    background: transparent;
    padding-top: 2rem;
    padding-bottom: 5rem;
    max-width: 700px;
}

/* White cards */
.survey-card {
    background: #ffffff;
    border-radius: 18px;
    padding: 2.25rem 2.75rem;
    margin-bottom: 1.25rem;
    box-shadow: 0 8px 40px rgba(0,0,0,0.22);
    color: #1a2e44;
}
.survey-card h1,.survey-card h2,.survey-card h3,
.survey-card p,.survey-card span,.survey-card li {
    color: #1a2e44 !important;
}

/* Dark header banner */
.header-banner {
    background: rgba(255,255,255,0.07);
    border: 1px solid rgba(255,255,255,0.13);
    border-radius: 18px;
    padding: 2.5rem 3rem;
    margin-bottom: 1.5rem;
    text-align: center;
    backdrop-filter: blur(10px);
}
.header-banner h1 {
    font-family: 'Lora', serif;
    font-size: 2.1rem;
    font-weight: 500;
    color: #ffffff !important;
    line-height: 1.28;
    margin-bottom: 0.5rem;
}
.header-banner p { color: rgba(255,255,255,0.72) !important; font-size:0.97rem; font-weight:300; margin:0; }

.eyebrow {
    font-size: 0.70rem; font-weight: 700;
    letter-spacing: 0.14em; text-transform: uppercase;
    color: #3dd6c8 !important; margin-bottom: 0.55rem; display: block;
}

/* Question text */
.question-text {
    font-family: 'Lora', serif;
    font-size: 1.18rem; font-weight: 500;
    color: #1a2e44 !important; line-height: 1.6; margin-bottom: 0.3rem;
}
.hint-text {
    font-size: 0.79rem; color: #7a8fa6 !important;
    font-style: italic; margin-bottom: 1.5rem;
}

/* Radio buttons */
div[data-testid="stRadio"] > label { display: none !important; }
div[data-testid="stRadio"] > div { gap: 0.5rem !important; }
div[data-testid="stRadio"] > div > label {
    background: #f7f9fc !important;
    border: 1.5px solid #dde4ed !important;
    border-radius: 11px !important;
    padding: 0.82rem 1.15rem !important;
    width: 100% !important; cursor: pointer !important;
    transition: all 0.17s ease !important;
    color: #1a2e44 !important;
    font-size: 0.92rem !important; font-weight: 400 !important;
}
div[data-testid="stRadio"] > div > label:hover {
    border-color: #2a9d8f !important; background: #f0faf9 !important;
}
div[data-testid="stRadio"] span { color: #1a2e44 !important; }

/* Progress bar */
div[data-testid="stProgressBar"] > div { background-color: #2a9d8f !important; }

/* Streamlit buttons */
div[data-testid="stButton"] > button {
    background: #0f1f33 !important; color: #ffffff !important;
    border: none !important; border-radius: 50px !important;
    padding: 0.65rem 2rem !important; font-weight: 600 !important;
    font-size: 0.88rem !important; letter-spacing: 0.03em !important;
    box-shadow: 0 4px 14px rgba(0,0,0,0.28) !important;
    transition: all 0.2s !important;
}
div[data-testid="stButton"] > button:hover {
    background: #2a9d8f !important;
    transform: translateY(-2px) !important;
}

/* Download buttons */
div[data-testid="stDownloadButton"] > button {
    background: #2a9d8f !important; color: #ffffff !important;
    border: none !important; border-radius: 50px !important;
    padding: 0.6rem 1.75rem !important; font-weight: 600 !important;
}
div[data-testid="stDownloadButton"] > button:hover {
    background: #1e7d72 !important;
}

/* Text inputs */
div[data-testid="stTextInput"] input {
    background: #f7f9fc !important; border: 1.5px solid #dde4ed !important;
    border-radius: 10px !important; color: #1a2e44 !important;
    font-size: 0.95rem !important;
}
div[data-testid="stTextInput"] input:focus {
    border-color: #2a9d8f !important;
    box-shadow: 0 0 0 3px rgba(42,157,143,0.14) !important;
}
div[data-testid="stTextInput"] label {
    color: #ffffff !important; font-size: 0.82rem !important;
    font-weight: 600 !important; letter-spacing: 0.05em !important;
    text-transform: uppercase !important;
}
div[data-testid="stTextInput"] input::placeholder { color: #a0b0c0 !important; }

/* File uploader */
div[data-testid="stFileUploader"] label { color: #ffffff !important; font-weight: 600 !important; }
div[data-testid="stFileUploader"] > div {
    border: 1.5px dashed rgba(255,255,255,0.22) !important;
    border-radius: 12px !important;
    background: rgba(255,255,255,0.05) !important;
    color: rgba(255,255,255,0.65) !important;
}

/* Metric cards */
div[data-testid="metric-container"] {
    background: #f7f9fc; border-radius: 12px; border: 1px solid #dde4ed;
}
div[data-testid="metric-container"] label {
    color: #7a8fa6 !important; font-size: 0.75rem !important;
    text-transform: uppercase !important; letter-spacing: 0.06em !important;
}
div[data-testid="metric-container"] div[data-testid="stMetricValue"] {
    color: #1a2e44 !important; font-weight: 600 !important;
}

/* Expander */
div[data-testid="stExpander"] {
    background: rgba(255,255,255,0.05) !important;
    border: 1px solid rgba(255,255,255,0.11) !important;
    border-radius: 12px !important;
}
div[data-testid="stExpander"] summary { color: rgba(255,255,255,0.82) !important; font-weight: 500 !important; }
div[data-testid="stExpander"] p,
div[data-testid="stExpander"] span,
div[data-testid="stExpander"] td,
div[data-testid="stExpander"] th { color: #1a2e44 !important; }

/* Info box */
.info-box {
    background: rgba(42,157,143,0.11);
    border: 1px solid rgba(42,157,143,0.28);
    border-radius: 12px; padding: 1.15rem 1.5rem; margin: 1rem 0;
}
.info-box p { color: rgba(255,255,255,0.82) !important; font-size: 0.88rem; margin: 0; }

/* Error box */
.error-box {
    background: rgba(220,38,38,0.10);
    border: 1px solid rgba(220,38,38,0.28);
    border-radius: 10px; padding: 0.75rem 1.1rem; margin: 0.4rem 0;
}
.error-box p { color: #ff6b7a !important; font-size: 0.84rem; margin: 0; }

/* Action cards on home */
.action-card {
    background: #ffffff; border-radius: 16px; padding: 1.6rem 1.5rem;
    border: 1.5px solid #e2e8f0; transition: all .2s;
    box-shadow: 0 4px 18px rgba(0,0,0,0.12);
}
.action-card h3 { font-family:'Lora',serif; font-size:1.05rem; color:#1a2e44 !important; margin-bottom:0.4rem; }
.action-card p  { font-size:0.85rem; color:#4a5a6b !important; margin:0; }

/* Result description */
.result-desc {
    font-size: 0.92rem; color: #3d5068 !important; line-height: 1.72;
    padding: 1rem 1.25rem; border-radius: 10px;
    background: #f0faf9; border-left: 4px solid #2a9d8f; margin: 1.25rem 0;
}

/* Remove Streamlit branding */
#MainMenu, footer, header { visibility: hidden; }
</style>
""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# QUESTIONS — HARDCODED (internal, embedded in code)
# Used as fallback if questions.json is missing.  Satisfies "embedded" option.
# ══════════════════════════════════════════════════════════════════════════════
HARDCODED_QUESTIONS: list = [
    {"text": "How often do you check your phone or social media while studying?",
     "options": [{"text":"Never","score":0},{"text":"Rarely","score":1},{"text":"Sometimes","score":2},{"text":"Often","score":3},{"text":"Always","score":4}]},
    {"text": "How often do notifications from apps or messages interrupt your concentration during study sessions?",
     "options": [{"text":"Never","score":0},{"text":"Rarely","score":1},{"text":"Sometimes","score":2},{"text":"Often","score":3},{"text":"Always","score":4}]},
    {"text": "How often do you feel a strong urge to check your device even when you are supposed to be studying?",
     "options": [{"text":"Never","score":0},{"text":"Rarely","score":1},{"text":"Sometimes","score":2},{"text":"Often","score":3},{"text":"Always","score":4}]},
    {"text": "How often do you find it difficult to return to your study task after being digitally distracted?",
     "options": [{"text":"Never","score":0},{"text":"Rarely","score":1},{"text":"Sometimes","score":2},{"text":"Often","score":3},{"text":"Always","score":4}]},
    {"text": "How often do digital interruptions cause you to take longer to complete your assignments?",
     "options": [{"text":"Never","score":0},{"text":"Rarely","score":1},{"text":"Sometimes","score":2},{"text":"Often","score":3},{"text":"Always","score":4}]},
    {"text": "How often do you feel frustrated with yourself after losing focus to digital distractions while studying?",
     "options": [{"text":"Never","score":0},{"text":"Rarely","score":1},{"text":"Sometimes","score":2},{"text":"Often","score":3},{"text":"Always","score":4}]},
    {"text": "How often does anxiety or stress drive you to use your device as an escape from studying?",
     "options": [{"text":"Never","score":0},{"text":"Rarely","score":1},{"text":"Sometimes","score":2},{"text":"Often","score":3},{"text":"Always","score":4}]},
    {"text": "How often do you feel that your academic performance has been negatively affected by digital distraction?",
     "options": [{"text":"Never","score":0},{"text":"Rarely","score":1},{"text":"Sometimes","score":2},{"text":"Often","score":3},{"text":"Always","score":4}]},
    {"text": "How often do you experience a fear of missing out (FOMO) that pulls your attention away from studying?",
     "options": [{"text":"Never","score":0},{"text":"Rarely","score":1},{"text":"Sometimes","score":2},{"text":"Often","score":3},{"text":"Always","score":4}]},
    {"text": "How often do distractions increase your stress levels as a deadline approaches?",
     "options": [{"text":"Never","score":0},{"text":"Rarely","score":1},{"text":"Sometimes","score":2},{"text":"Often","score":3},{"text":"Always","score":4}]},
    {"text": "How often are you able to stay focused on a study task for more than 30 minutes without checking a device?",
     "options": [{"text":"Never","score":4},{"text":"Rarely","score":3},{"text":"Sometimes","score":2},{"text":"Often","score":1},{"text":"Always","score":0}]},
    {"text": "How often do you complete your planned study sessions without unnecessary digital breaks?",
     "options": [{"text":"Never","score":4},{"text":"Rarely","score":3},{"text":"Sometimes","score":2},{"text":"Often","score":1},{"text":"Always","score":0}]},
    {"text": "How often do you actively use strategies to reduce digital distraction while studying, such as turning off notifications or using a focus timer?",
     "options": [{"text":"Never","score":4},{"text":"Rarely","score":3},{"text":"Sometimes","score":2},{"text":"Often","score":1},{"text":"Always","score":0}]},
    {"text": "To what extent do you feel your study sessions are genuinely productive and free from digital disruption?",
     "options": [{"text":"Never","score":4},{"text":"Rarely","score":3},{"text":"Sometimes","score":2},{"text":"Often","score":1},{"text":"Always","score":0}]},
    {"text": "How often do you set clear boundaries around your device use before starting a study session?",
     "options": [{"text":"Never","score":4},{"text":"Rarely","score":3},{"text":"Sometimes","score":2},{"text":"Often","score":1},{"text":"Always","score":0}]},
]


# ══════════════════════════════════════════════════════════════════════════════
# SESSION STATE
# ══════════════════════════════════════════════════════════════════════════════
def init_session() -> None:
    defaults: dict = {
        "page":               "home",
        "user":               {},
        "answers":            [],
        "current_q":          0,
        "total_score":        0,
        "completed_at":       "",
        "radio_key":          0,
        "q_source":           "external",
        "uploaded_questions": [],        # questions uploaded by user via JSON
        "upload_error":       "",        # validation error message for uploads
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

init_session()


# ══════════════════════════════════════════════════════════════════════════════
# VALIDATION
# ══════════════════════════════════════════════════════════════════════════════
def validate_name(name: str) -> bool:
    if not name.strip():
        return False
    return bool(re.match(r"^[A-Za-z\-' ]+$", name))


def validate_dob(dob: str) -> bool:
    try:
        dt: datetime = datetime.strptime(dob.strip(), "%d/%m/%Y")
        return dt < datetime.now()
    except ValueError:
        return False


def validate_student_id(sid: str) -> bool:
    return sid.strip().isdigit() and len(sid.strip()) > 0


def validate_all_fields_while(fields: list) -> list:
    """
    Validate a list of (label, value, validator, msg) tuples.
    Uses a WHILE loop to keep checking until all fields are processed.
    Returns a list of error strings (empty = all valid).
    (LO requirement: while loop for input validation)
    """
    errors: list = []
    index: int = 0
    while index < len(fields):                    # ← while loop for input validation
        label, value, validator, msg = fields[index]
        is_valid: bool = validator(value)         # ← bool variable used here
        if not is_valid:
            errors.append(f"<b>{label}:</b> {msg}")
        index += 1
    return errors


# ══════════════════════════════════════════════════════════════════════════════
# QUESTION LOADING  (external file preferred, internal fallback)
# ══════════════════════════════════════════════════════════════════════════════
def validate_uploaded_questions(data: list) -> tuple:
    """
    Validate a user-uploaded question set.
    Returns (is_valid: bool, error_message: str).
    Uses while loop to check each question (LO requirement).
    """
    if not isinstance(data, list) or len(data) == 0:
        return False, "File must contain a JSON array of questions."
    if len(data) < 15 or len(data) > 25:
        return False, f"Must have 15–25 questions. Found: {len(data)}."

    i: int = 0
    while i < len(data):                          # ← while loop for validation
        q = data[i]
        if not isinstance(q, dict):
            return False, f"Question {i+1} is not a valid object."
        if "text" not in q or not isinstance(q["text"], str) or not q["text"].strip():
            return False, f"Question {i+1} is missing a 'text' field."
        if "options" not in q or not isinstance(q["options"], list):
            return False, f"Question {i+1} is missing an 'options' list."
        if len(q["options"]) < 3 or len(q["options"]) > 5:
            return False, f"Question {i+1} must have 3–5 options. Found: {len(q['options'])}."
        for opt in q["options"]:
            if "text" not in opt or "score" not in opt:
                return False, f"Question {i+1}: each option needs 'text' and 'score'."
            if not isinstance(opt["score"], int):
                return False, f"Question {i+1}: 'score' must be an integer."
        i += 1

    return True, ""


@st.cache_data
def load_questions_from_file() -> list:
    path: str = os.path.join(os.path.dirname(os.path.abspath(__file__)), QUESTIONS_FILE)
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def get_questions() -> list:
    """
    Question priority order:
      1. User-uploaded questions (via file uploader on home page)
      2. questions.json from GitHub repo / same folder (external file)
      3. HARDCODED_QUESTIONS built into the code (internal fallback)
    """
    # Priority 1 — user uploaded in this session
    uploaded: list = st.session_state.get("uploaded_questions", [])
    if uploaded:
        st.session_state.q_source = "uploaded by user"
        return uploaded

    # Priority 2 — external file (repo / local)
    external: list = load_questions_from_file()
    if external:
        st.session_state.q_source = "questions.json (repository)"
        return external

    # Priority 3 — hardcoded fallback
    st.session_state.q_source = "built-in (hardcoded)"
    return HARDCODED_QUESTIONS


# ══════════════════════════════════════════════════════════════════════════════
# SCORING
# ══════════════════════════════════════════════════════════════════════════════
def interpret_score(total: int) -> dict:
    """Map total score to a psychological state. Uses for loop (LO requirement)."""
    result: dict = {}
    for low, high, label, description, color, bg in SCORE_BANDS:
        if low <= total <= high:
            result = {"label": label, "description": description,
                      "color": color, "bg": bg}
            break
    if not result:
        result = {"label": "Undefined", "description": "Please retake the survey.",
                  "color": "#666", "bg": "rgba(100,100,100,0.1)"}
    return result


# ══════════════════════════════════════════════════════════════════════════════
# SAVE HELPERS
# ══════════════════════════════════════════════════════════════════════════════
def _build_data() -> dict:
    interp: dict = interpret_score(st.session_state.total_score)
    return {
        "participant":        st.session_state.user,
        "total_score":        st.session_state.total_score,
        "max_score":          _MAX_SCORE,
        "outcome_label":      interp["label"],
        "outcome_description": interp["description"],
        "completed_at":       st.session_state.completed_at,
        "answers":            st.session_state.answers,
    }


def as_json() -> bytes:
    return json.dumps(_build_data(), indent=2, ensure_ascii=False).encode("utf-8")


def as_csv() -> bytes:
    data: dict = _build_data()
    p = data["participant"]
    buf = io.StringIO()
    w = csv.writer(buf)
    # Header info
    for row in [["Field","Value"],
                ["Surname",       p["surname"]],
                ["Given Name",    p["given_name"]],
                ["Date of Birth", p["date_of_birth"]],
                ["Student ID",    p["student_id"]],
                ["Total Score",   data["total_score"]],
                ["Max Score",     data["max_score"]],
                ["Outcome",       data["outcome_label"]],
                ["Description",   data["outcome_description"]],
                ["Completed At",  data["completed_at"]],
                []]:
        w.writerow(row)
    w.writerow(["Q#","Question","Answer","Score"])
    for i, ans in enumerate(data["answers"], 1):
        w.writerow([i, ans["question"], ans["answer"], ans["score"]])
    return buf.getvalue().encode("utf-8")


def as_txt() -> bytes:
    data: dict = _build_data()
    p = data["participant"]
    lines: list = [
        "DIGITAL DISTRACTION & FOCUS SURVEY — RESULTS",
        "=" * 60,
        f"Name       : {p['given_name']} {p['surname']}",
        f"DOB        : {p['date_of_birth']}",
        f"Student ID : {p['student_id']}",
        f"Completed  : {data['completed_at']}",
        f"Score      : {data['total_score']} / {data['max_score']}",
        f"Outcome    : {data['outcome_label']}",
        "",
        data["outcome_description"],
        "",
        "=" * 60,
        "INDIVIDUAL ANSWERS",
        "=" * 60,
    ]
    for i, ans in enumerate(data["answers"], 1):
        lines += [f"\nQ{i}. {ans['question']}",
                  f"    Answer : {ans['answer']}",
                  f"    Score  : {ans['score']}"]
    return "\n".join(lines).encode("utf-8")


# ══════════════════════════════════════════════════════════════════════════════
# NAVIGATION
# ══════════════════════════════════════════════════════════════════════════════
def go(page: str) -> None:
    st.session_state.page = page


def reset() -> None:
    for k in ["user","answers","current_q","total_score","completed_at"]:
        st.session_state.pop(k, None)
    st.session_state.radio_key = st.session_state.get("radio_key", 0) + 1
    init_session()
    st.session_state.page = "home"


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: HOME
# ══════════════════════════════════════════════════════════════════════════════
def page_home() -> None:
    st.markdown("""
    <div class="header-banner">
        <span class="eyebrow">Psychological Assessment Tool</span>
        <h1>Digital Distraction<br><em>&amp; Focus Survey</em></h1>
        <p>A 15-question evidence-based questionnaire assessing your digital self-control,
        focus capacity, and overall academic wellbeing.</p>
    </div>
    """, unsafe_allow_html=True)

    col1, col2 = st.columns(2, gap="medium")
    with col1:
        st.markdown("""
        <div class="action-card">
            <div style="font-size:1.7rem;margin-bottom:.65rem;">📋</div>
            <h3>Start New Survey</h3>
            <p>Take 15 questions and receive a personalised psychological state assessment with downloadable results.</p>
        </div>
        """, unsafe_allow_html=True)
        if st.button("Begin Survey →", key="home_start"):
            go("details"); st.rerun()

    with col2:
        st.markdown("""
        <div class="action-card">
            <div style="font-size:1.7rem;margin-bottom:.65rem;">📂</div>
            <h3>Load Existing Results</h3>
            <p>Upload a previously saved JSON, CSV, or TXT results file to review a past assessment.</p>
        </div>
        """, unsafe_allow_html=True)
        if st.button("Load Results →", key="home_load"):
            go("load"); st.rerun()

    # ── Active question source indicator ──────────────────────────────────────
    uploaded: list = st.session_state.get("uploaded_questions", [])
    if uploaded:
        q_src_text = f"✅ Custom question set active ({len(uploaded)} questions uploaded by you)"
        q_src_color = "#e8f7f1"
        q_src_border = "rgba(22,163,74,0.3)"
    else:
        external: list = load_questions_from_file()
        if external:
            q_src_text = f"📁 Using questions.json from repository ({len(external)} questions)"
        else:
            q_src_text = "💾 Using built-in hardcoded questions (15 questions)"
        q_src_color = "rgba(255,255,255,0.07)"
        q_src_border = "rgba(255,255,255,0.13)"

    st.markdown(f"""
    <div style="background:{q_src_color};border:1px solid {q_src_border};
                border-radius:12px;padding:0.9rem 1.25rem;margin-top:1rem;">
        <p style="color:rgba(255,255,255,0.85)!important;font-size:0.86rem;margin:0;">
            {q_src_text}
        </p>
    </div>
    """, unsafe_allow_html=True)

    # ── Upload custom question set ─────────────────────────────────────────────
    with st.expander("📤  Upload your own question set (JSON)", expanded=False):
        st.markdown("""
        <div style="background:rgba(255,255,255,0.05);border-radius:10px;padding:1rem 1.25rem;margin-bottom:0.75rem;">
            <p style="color:rgba(255,255,255,0.8)!important;font-size:0.85rem;margin:0 0 0.5rem;">
                Upload a <code>.json</code> file containing your own questions.
                This will override the built-in and repository questions for this session.
            </p>
            <p style="color:rgba(255,255,255,0.55)!important;font-size:0.78rem;margin:0;">
                Required format: a JSON array where each item has <code>"text"</code> (string)
                and <code>"options"</code> (array of objects with <code>"text"</code> and <code>"score"</code>).
                Must have 15–25 questions with 3–5 options each.
            </p>
        </div>
        """, unsafe_allow_html=True)

        uploaded_file = st.file_uploader(
            "Choose a questions JSON file",
            type=["json"],
            key="q_upload",
            help="Must be a valid JSON array of question objects"
        )

        col_up, col_clear = st.columns([2, 1])
        with col_up:
            if st.button("✅ Apply Uploaded Questions", key="apply_upload"):
                if uploaded_file is None:
                    st.markdown('<div class="error-box"><p>⚠ Please select a JSON file first.</p></div>',
                                unsafe_allow_html=True)
                else:
                    try:
                        raw: str = uploaded_file.read().decode("utf-8")
                        data: list = json.loads(raw)
                        is_valid_result: tuple = validate_uploaded_questions(data)
                        is_valid: bool = is_valid_result[0]
                        err_msg: str = is_valid_result[1]
                        if is_valid:
                            st.session_state.uploaded_questions = data
                            st.session_state.upload_error = ""
                            st.session_state.q_source = "uploaded by user"
                            st.success(f"✅ Question set applied! {len(data)} questions loaded.")
                            st.rerun()
                        else:
                            st.session_state.upload_error = err_msg
                            st.markdown(f'<div class="error-box"><p>⚠ {err_msg}</p></div>',
                                        unsafe_allow_html=True)
                    except (json.JSONDecodeError, UnicodeDecodeError) as e:
                        st.markdown(f'<div class="error-box"><p>⚠ Invalid JSON file: {e}</p></div>',
                                    unsafe_allow_html=True)

        with col_clear:
            if st.button("🗑 Clear Upload", key="clear_upload"):
                st.session_state.uploaded_questions = []
                st.session_state.upload_error = ""
                st.success("Cleared. Using repository/built-in questions.")
                st.rerun()

        # Show format example
        with st.expander("📋  Example JSON format", expanded=False):
            st.code('''[
  {
    "text": "How often do you check social media while studying?",
    "options": [
      {"text": "Never",     "score": 0},
      {"text": "Rarely",    "score": 1},
      {"text": "Sometimes", "score": 2},
      {"text": "Often",     "score": 3},
      {"text": "Always",    "score": 4}
    ]
  },
  {
    "text": "How often can you study without device interruptions?",
    "options": [
      {"text": "Never",     "score": 4},
      {"text": "Rarely",    "score": 3},
      {"text": "Sometimes", "score": 2},
      {"text": "Often",     "score": 1},
      {"text": "Always",    "score": 0}
    ]
  }
]''', language="json")

    st.markdown("""
    <div class="info-box">
        <p>🔒 &nbsp;<strong style="color:#fff;">About this tool</strong> — Evaluates 6 psychological
        states from <em>Minimal Distraction</em> to <em>Severe Distraction</em>.
        Takes ~5 minutes. All data is processed locally and never shared.</p>
    </div>
    """, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: DETAILS
# ══════════════════════════════════════════════════════════════════════════════
def page_details() -> None:
    st.markdown('<span class="eyebrow">Step 1 of 3</span>', unsafe_allow_html=True)
    st.markdown("""
    <div class="survey-card">
        <h2 style="font-family:'Lora',serif;font-size:1.55rem;margin-bottom:.2rem;">Your Details</h2>
        <p style="color:#4a5a6b!important;font-size:.9rem;margin:0;">
        All fields are validated before continuing. Scores are never shown during the survey.</p>
    </div>
    """, unsafe_allow_html=True)

    surname    = st.text_input("Surname",             placeholder="e.g. Smith-Jones or O'Connor")
    given_name = st.text_input("Given Name",          placeholder="e.g. Mary Ann")
    dob        = st.text_input("Date of Birth (DD/MM/YYYY)", placeholder="e.g. 15/04/2001")
    student_id = st.text_input("Student ID (digits only)",   placeholder="e.g. 202301234")

    st.markdown("<br>", unsafe_allow_html=True)
    col_back, _, col_next = st.columns([1, 2, 1])

    with col_back:
        if st.button("← Back", key="det_back"):
            go("home"); st.rerun()

    with col_next:
        if st.button("Continue →", key="det_next"):
            # Build field list for while-loop validation (LO requirement)
            checks: list = [
                ("Surname",       surname,    validate_name,
                 "Letters, hyphens, apostrophes and spaces only."),
                ("Given Name",    given_name, validate_name,
                 "Letters, hyphens, apostrophes and spaces only."),
                ("Date of Birth", dob,        validate_dob,
                 "Use DD/MM/YYYY format with a valid past date."),
                ("Student ID",    student_id, validate_student_id,
                 "Digits only — no letters or spaces."),
            ]
            # validate_all_fields_while uses a while loop internally
            errors: list = validate_all_fields_while(checks)

            if errors:
                for e in errors:
                    st.markdown(f'<div class="error-box"><p>⚠ {e}</p></div>',
                                unsafe_allow_html=True)
            else:
                st.session_state.user = {
                    "surname":       surname.strip(),
                    "given_name":    given_name.strip(),
                    "date_of_birth": dob.strip(),
                    "student_id":    student_id.strip(),
                }
                st.session_state.answers   = []
                st.session_state.current_q = 0
                st.session_state.radio_key = st.session_state.radio_key + 1
                go("survey"); st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: SURVEY
# ══════════════════════════════════════════════════════════════════════════════
def page_survey() -> None:
    if "user" not in st.session_state or not st.session_state.user:
        go("details"); st.rerun(); return

    questions: list = get_questions()
    total_q: int    = len(questions)
    current: int    = st.session_state.current_q

    if current >= total_q:
        go("results"); st.rerun(); return

    progress: float = current / total_q
    q_num: int      = current + 1
    question        = questions[current]
    option_texts: list = [opt["text"] for opt in question["options"]]

    # Progress
    st.markdown(f"""
    <div style="display:flex;align-items:center;gap:1rem;margin-bottom:.4rem;">
        <span class="eyebrow" style="margin:0;white-space:nowrap;">
            Question {q_num} of {total_q}
        </span>
        <span style="font-size:.76rem;color:rgba(255,255,255,.45);margin-left:auto;">
            {round(progress*100)}% complete
        </span>
    </div>
    """, unsafe_allow_html=True)
    st.progress(progress)

    # Question card
    src_note = "(loaded from external file)" if st.session_state.q_source == "external" \
               else "(using built-in questions)"
    st.markdown(f"""
    <div class="survey-card">
        <p class="question-text">{question['text']}</p>
        <p class="hint-text">Select one option — scores are calculated automatically {src_note}</p>
    </div>
    """, unsafe_allow_html=True)

    # Radio — index=None forces user to choose (no pre-selection)
    radio_key: str = f"q{current}_r{st.session_state.radio_key}"
    chosen = st.radio(
        label="answer",
        options=option_texts,
        index=None,
        key=radio_key,
    )

    st.markdown("<br>", unsafe_allow_html=True)
    col_back, _, col_next = st.columns([1, 3, 1])

    with col_back:
        if current > 0:
            if st.button("← Back", key=f"back_{current}"):
                if st.session_state.answers:
                    st.session_state.answers.pop()
                st.session_state.current_q -= 1
                st.session_state.radio_key += 1
                st.rerun()

    with col_next:
        lbl = "View Results →" if q_num == total_q else "Next →"
        if st.button(lbl, key=f"next_{current}", disabled=(chosen is None)):
            if chosen is None:
                st.warning("Please select an answer before continuing.")
            else:
                score: int = next(
                    (o["score"] for o in question["options"] if o["text"] == chosen), 0
                )
                st.session_state.answers.append({
                    "question": question["text"],
                    "answer":   chosen,
                    "score":    score,
                })
                st.session_state.current_q += 1
                st.session_state.radio_key += 1

                if st.session_state.current_q >= total_q:
                    # Tally with for loop (LO requirement)
                    total: int = 0
                    for ans in st.session_state.answers:
                        total += ans["score"]
                    st.session_state.total_score  = total
                    st.session_state.completed_at = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
                    go("results")
                st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: RESULTS
# ══════════════════════════════════════════════════════════════════════════════
def page_results() -> None:
    if not st.session_state.get("answers"):
        go("home"); st.rerun(); return

    total: int   = st.session_state.total_score
    user: dict   = st.session_state.user
    interp: dict = interpret_score(total)
    pct: int     = round((total / _MAX_SCORE) * 100)

    st.markdown('<span class="eyebrow">Step 3 of 3 — Your Assessment</span>',
                unsafe_allow_html=True)

    # Score + outcome card
    st.markdown(f"""
    <div class="survey-card">
        <div style="text-align:center;padding:.5rem 0 1rem;">
            <p style="font-family:'Lora',serif;font-size:3.2rem;font-weight:600;
                      color:#1a2e44!important;line-height:1;margin:0;">{total}</p>
            <p style="font-size:.75rem;font-weight:600;letter-spacing:.09em;
                      text-transform:uppercase;color:#7a8fa6!important;margin:4px 0 0;">
                out of {_MAX_SCORE} &nbsp;({pct}%)
            </p>
            <span style="display:inline-block;padding:5px 18px;border-radius:30px;
                         background:{interp['bg']};color:{interp['color']};
                         font-size:.8rem;font-weight:700;letter-spacing:.04em;
                         margin:1rem 0 .5rem;">
                {interp['label']}
            </span>
        </div>
        <div class="result-desc" style="border-left-color:{interp['color']};background:{interp['bg']};">
            {interp['description']}
        </div>
        <hr style="border:none;border-top:1px solid #e8ecf0;margin:1.25rem 0;">
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:.8rem;">
            <div>
                <p style="font-size:.7rem;font-weight:600;text-transform:uppercase;
                           letter-spacing:.08em;color:#7a8fa6!important;margin-bottom:3px;">Name</p>
                <p style="font-weight:500;color:#1a2e44!important;margin:0;">
                    {user['given_name']} {user['surname']}</p>
            </div>
            <div>
                <p style="font-size:.7rem;font-weight:600;text-transform:uppercase;
                           letter-spacing:.08em;color:#7a8fa6!important;margin-bottom:3px;">Student ID</p>
                <p style="font-weight:500;color:#1a2e44!important;margin:0;">{user['student_id']}</p>
            </div>
            <div>
                <p style="font-size:.7rem;font-weight:600;text-transform:uppercase;
                           letter-spacing:.08em;color:#7a8fa6!important;margin-bottom:3px;">Date of Birth</p>
                <p style="font-weight:500;color:#1a2e44!important;margin:0;">{user['date_of_birth']}</p>
            </div>
            <div>
                <p style="font-size:.7rem;font-weight:600;text-transform:uppercase;
                           letter-spacing:.08em;color:#7a8fa6!important;margin-bottom:3px;">Completed</p>
                <p style="font-weight:500;color:#1a2e44!important;margin:0;">
                    {st.session_state.completed_at}</p>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Downloads
    st.markdown('<p style="color:rgba(255,255,255,.85);font-weight:600;'
                'font-size:.9rem;margin-bottom:.5rem;">💾 &nbsp;Save Your Results</p>',
                unsafe_allow_html=True)

    sid: str = user["student_id"]
    ts: str  = datetime.now().strftime("%Y%m%d_%H%M%S")
    c1, c2, c3 = st.columns(3)
    with c1:
        st.download_button("⬇ JSON", data=as_json(),
                           file_name=f"results_{sid}_{ts}.json",
                           mime="application/json", key="dl_json")
    with c2:
        st.download_button("⬇ CSV",  data=as_csv(),
                           file_name=f"results_{sid}_{ts}.csv",
                           mime="text/csv", key="dl_csv")
    with c3:
        st.download_button("⬇ TXT",  data=as_txt(),
                           file_name=f"results_{sid}_{ts}.txt",
                           mime="text/plain", key="dl_txt")

    # Answer breakdown
    with st.expander("📊  View Full Answer Breakdown"):
        import pandas as pd
        rows: list = []
        for i, ans in enumerate(st.session_state.answers, 1):
            rows.append({"#": i, "Question": ans["question"],
                         "Answer": ans["answer"], "Score": ans["score"]})
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("🔄  Start a New Survey", key="restart"):
        reset(); st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: LOAD
# ══════════════════════════════════════════════════════════════════════════════
def page_load() -> None:
    st.markdown('<span class="eyebrow">Load Previous Results</span>',
                unsafe_allow_html=True)
    st.markdown("""
    <div class="survey-card">
        <h2 style="font-family:'Lora',serif;font-size:1.45rem;margin-bottom:.2rem;">Load Results</h2>
        <p style="color:#4a5a6b!important;font-size:.9rem;margin:0;">
        Upload a previously saved JSON, CSV, or TXT results file.</p>
    </div>
    """, unsafe_allow_html=True)

    uploaded = st.file_uploader("Select your results file",
                                type=["json", "csv", "txt"],
                                key="file_up")

    if uploaded is not None:
        ext: str = uploaded.name.rsplit(".", 1)[-1].lower()

        if ext == "json":
            try:
                data: dict = json.loads(uploaded.read().decode("utf-8"))
                p: dict    = data["participant"]
                interp: dict = {"label": data["outcome_label"],
                                "description": data["outcome_description"],
                                "bg": "#f0faf9", "color": "#2a9d8f"}

                st.markdown(f"""
                <div class="survey-card">
                    <h3 style="font-family:'Lora',serif;margin-bottom:1rem;">Loaded Assessment</h3>
                    <div style="display:grid;grid-template-columns:1fr 1fr;gap:.75rem;margin-bottom:1.25rem;">
                        <div>
                            <p style="font-size:.7rem;font-weight:600;text-transform:uppercase;
                                       letter-spacing:.07em;color:#7a8fa6!important;margin-bottom:3px;">Name</p>
                            <p style="font-weight:500;color:#1a2e44!important;margin:0;">
                                {p['given_name']} {p['surname']}</p>
                        </div>
                        <div>
                            <p style="font-size:.7rem;font-weight:600;text-transform:uppercase;
                                       letter-spacing:.07em;color:#7a8fa6!important;margin-bottom:3px;">Student ID</p>
                            <p style="font-weight:500;color:#1a2e44!important;margin:0;">{p['student_id']}</p>
                        </div>
                        <div>
                            <p style="font-size:.7rem;font-weight:600;text-transform:uppercase;
                                       letter-spacing:.07em;color:#7a8fa6!important;margin-bottom:3px;">Score</p>
                            <p style="font-weight:500;color:#1a2e44!important;margin:0;">
                                {data['total_score']} / {data['max_score']}</p>
                        </div>
                        <div>
                            <p style="font-size:.7rem;font-weight:600;text-transform:uppercase;
                                       letter-spacing:.07em;color:#7a8fa6!important;margin-bottom:3px;">Completed</p>
                            <p style="font-weight:500;color:#1a2e44!important;margin:0;">{data['completed_at']}</p>
                        </div>
                    </div>
                    <div class="result-desc">
                        <strong style="color:#1a2e44!important;">{data['outcome_label']}</strong><br>
                        <span style="color:#3d5068!important;">{data['outcome_description']}</span>
                    </div>
                </div>
                """, unsafe_allow_html=True)

                if data.get("answers"):
                    with st.expander("📊  View All Answers"):
                        import pandas as pd
                        rows: list = []
                        for i, a in enumerate(data["answers"], 1):
                            rows.append({"#": i, "Question": a["question"],
                                         "Answer": a["answer"], "Score": a["score"]})
                        st.dataframe(pd.DataFrame(rows),
                                     use_container_width=True, hide_index=True)

            except (json.JSONDecodeError, KeyError) as e:
                st.markdown(f'<div class="error-box"><p>⚠ Could not parse file: {e}</p></div>',
                            unsafe_allow_html=True)

        elif ext == "txt":
            content: str = uploaded.read().decode("utf-8")
            st.code(content, language=None)

        elif ext == "csv":
            import pandas as pd
            try:
                df = pd.read_csv(io.StringIO(uploaded.read().decode("utf-8")))
                st.markdown('<div class="survey-card">', unsafe_allow_html=True)
                st.dataframe(df, use_container_width=True, hide_index=True)
                st.markdown('</div>', unsafe_allow_html=True)
            except Exception as e:
                st.markdown(f'<div class="error-box"><p>⚠ CSV error: {e}</p></div>',
                            unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("← Back to Home", key="load_back"):
        go("home"); st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# ROUTER
# ══════════════════════════════════════════════════════════════════════════════
_PAGE = st.session_state.page
if   _PAGE == "home":    page_home()
elif _PAGE == "details": page_details()
elif _PAGE == "survey":  page_survey()
elif _PAGE == "results": page_results()
elif _PAGE == "load":    page_load()
else:
    go("home"); st.rerun()
