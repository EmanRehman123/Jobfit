"""
app.py
------
Developer: Eman Rehman

The Streamlit web interface of JobFit.
Run with:   streamlit run app.py

This file only handles the screen (inputs, buttons, results).
All the analysis is done by modules/analyzer.py.
All styling lives in assets/style.css and is loaded by inject_custom_css().
"""

import html
import os
import time

import streamlit as st

from modules.analyzer import analyze, validate_inputs
from modules.resume_parser import SUPPORTED_TYPES, extract_text_from_file

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOGO_PATH = os.path.join(BASE_DIR, "assets", "logo.png")
CSS_PATH = os.path.join(BASE_DIR, "assets", "style.css")
SAMPLE_DIR = os.path.join(BASE_DIR, "data", "sample_data")

SAMPLE_JOBS = {
    "Data Science Intern (high match)": "job_data_science_intern.txt",
    "Junior Web Developer (partial match)": "job_web_developer.txt",
    "Junior Accountant (unrelated)": "job_accountant.txt",
}

# Colour for each match level: (main colour, soft background)
LEVEL_COLORS = {
    "Strong": ("#10B981", "rgba(16,185,129,0.15)"),
    "Moderate": ("#F59E0B", "rgba(245,158,11,0.15)"),
    "Low": ("#F87171", "rgba(248,113,113,0.15)"),
}

# Small inline SVG icons (no extra library needed)
ICONS = {
    "check": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12l5 5L20 7"/></svg>',
    "alert": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><path d="M12 7v6M12 16.5v.5"/></svg>',
    "plus": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round"><path d="M12 5v14M5 12h14"/></svg>',
    "hash": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round"><path d="M9 4L7 20M17 4l-2 16M4 9h16M3 15h16"/></svg>',
    "target": '<svg viewBox="0 0 24 24" fill="none" stroke="#22D3EE" stroke-width="2.4"><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1.5" fill="#22D3EE"/></svg>',
    "layers": '<svg viewBox="0 0 24 24" fill="none" stroke="#10B981" stroke-width="2.4" stroke-linejoin="round"><path d="M12 3l9 5-9 5-9-5 9-5z"/><path d="M3 13l9 5 9-5"/></svg>',
    "search": '<svg viewBox="0 0 24 24" fill="none" stroke="#F59E0B" stroke-width="2.4" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/></svg>',
}

LOADING_STEPS = [
    "Cleaning and tokenizing text",
    "Building TF-IDF vectors",
    "Measuring cosine similarity",
    "Matching skills and writing suggestions",
]

st.set_page_config(page_title="JobFit - AI Resume and Job Matcher", page_icon="🎯", layout="wide")


# ---------------------------------------------------------------------------
# Styling
# ---------------------------------------------------------------------------
def inject_custom_css():
    """Load assets/style.css into the page. The app still works without it."""
    try:
        with open(CSS_PATH, encoding="utf-8") as css_file:
            css = css_file.read()
        st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)
    except OSError:
        st.warning("Style file assets/style.css was not found. The app will use the default look.")
    # Two soft glowing shapes floating behind the page
    st.markdown('<div class="glow one"></div><div class="glow two"></div>', unsafe_allow_html=True)


def one_line(html_text):
    """
    Remove line breaks and indentation from an HTML string.
    Streamlit's Markdown treats indented lines as code, so HTML must be on one line.
    """
    return " ".join(line.strip() for line in html_text.splitlines() if line.strip())


def show_html(html_text):
    """Shortcut: render an HTML string."""
    st.markdown(one_line(html_text), unsafe_allow_html=True)


inject_custom_css()


# ---------------------------------------------------------------------------
# Small helper functions
# ---------------------------------------------------------------------------
def read_sample(file_name):
    """Read a sample text file from data/sample_data. Returns '' if missing."""
    try:
        with open(os.path.join(SAMPLE_DIR, file_name), encoding="utf-8") as file:
            return file.read()
    except OSError:
        return ""


def load_sample_resume():
    """Button callback: put the sample resume into the resume text area."""
    st.session_state["resume_text"] = read_sample("sample_resume.txt")
    st.session_state["input_method"] = "Paste text"


def load_sample_job():
    """Button callback: put the chosen sample job into the job text area."""
    chosen = st.session_state.get("sample_job_choice", list(SAMPLE_JOBS)[0])
    st.session_state["job_text"] = read_sample(SAMPLE_JOBS[chosen])


def clear_all():
    """Button callback: clear inputs and results."""
    st.session_state["resume_text"] = ""
    st.session_state["job_text"] = ""
    st.session_state.pop("results", None)


def chips(items, color, icon):
    """Return HTML for a row of animated skill chips with an icon."""
    parts = []
    for index, item in enumerate(items):
        parts.append(
            f'<span class="chip chip-{color}" style="--i:{index}">{ICONS[icon]}{html.escape(str(item))}</span>'
        )
    return '<div class="chips">' + "".join(parts) + "</div>"


def score_ring(score, color):
    """
    Animated SVG ring. CSS animates stroke-dashoffset from the full circle
    (--circ, empty ring) down to --offset (the part that stays hidden).
    """
    radius = 62
    circumference = 2 * 3.1416 * radius
    offset = circumference * (1 - min(score, 100) / 100)
    return f"""
    <svg class="score-ring" viewBox="0 0 160 160"
         style="--circ:{circumference:.1f}; --offset:{offset:.1f}; --ring-glow:{color}88;">
        <circle cx="80" cy="80" r="{radius}" fill="none" stroke="rgba(255,255,255,0.08)" stroke-width="14"/>
        <circle class="arc" cx="80" cy="80" r="{radius}" fill="none" stroke="{color}" stroke-width="14"
                stroke-linecap="round" transform="rotate(-90 80 80)"/>
        <text class="num" x="80" y="84" text-anchor="middle">{score:.1f}%</text>
        <text class="sub" x="80" y="104" text-anchor="middle">similarity</text>
    </svg>"""


def metric_card(icon, icon_bg, value, label, delay):
    """Return HTML for one small statistic card."""
    return f"""
    <div class="metric" style="animation-delay:{delay}s">
        <div class="icon" style="background:{icon_bg}">{ICONS[icon]}</div>
        <div class="value">{value}</div><div class="label">{label}</div>
    </div>"""


def section_header(label, title):
    """Small coloured label with a bold title under it."""
    show_html(f'<div class="section-label">{label}</div><div class="section-title">{title}</div>')


def loading_html(current_step):
    """Step-by-step status box shown while analyzing."""
    percent = int(current_step / len(LOADING_STEPS) * 100)
    rows = []
    for index, step in enumerate(LOADING_STEPS):
        if index < current_step:
            rows.append(f'<div class="lstep done"><i>✓</i>{step}</div>')
        elif index == current_step:
            rows.append(f'<div class="lstep active"><i></i>{step}...</div>')
        else:
            rows.append(f'<div class="lstep"><i></i>{step}</div>')
    return one_line(
        f'<div class="loader"><div class="loader-bar"><span style="width:{percent}%"></span></div>{"".join(rows)}</div>'
    )


def build_report(results):
    """Create a plain-text report the user can download."""
    skills = results["skills"]
    lines = [
        "JobFit - Resume Analysis Report",
        "=" * 40,
        f"Text similarity score: {results['score']}% ({results['match_level']})",
        f"Skill match: {skills['skill_match']}% "
        f"({len(skills['matched'])} of {len(skills['job_skills'])} job skills detected)",
        "",
        "Matched skills: " + (", ".join(skills["matched"]) or "None"),
        "Potentially missing skills: " + (", ".join(skills["missing"]) or "None"),
        "Other skills in your resume: " + (", ".join(skills["extra"]) or "None"),
        "",
        "Important job keywords:",
    ]
    for _, row in results["keywords"].iterrows():
        lines.append(f"  - {row['Keyword']} (in resume: {row['In Resume']})")
    lines += ["", "Suggestions:"]
    lines += [f"  {n}. {tip}" for n, tip in enumerate(results["suggestions"], start=1)]
    lines += [
        "",
        "Note: This score measures text similarity only. It is not a hiring",
        "probability and not a decision about any candidate.",
    ]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
with st.sidebar:
    if os.path.exists(LOGO_PATH):
        st.image(LOGO_PATH, width=60)
    show_html('<div class="side-brand">JobFit</div><div class="side-tag">AI Resume and Job Matcher</div>')
    page = st.radio("Navigation", ["Analyzer", "How It Works", "About"], label_visibility="collapsed")
    st.divider()
    show_html(
        '<div class="side-note">The score shows how similar the two texts are. '
        'It is <b>not</b> a hiring probability or a hiring decision.</div>'
    )


# ---------------------------------------------------------------------------
# Page 1: Analyzer
# ---------------------------------------------------------------------------
def show_hero():
    show_html(
        """
        <div class="hero">
            <div class="hero-badge d1"><span class="dot"></span>TF-IDF · Cosine Similarity · Scikit-learn</div>
            <h1 class="d2">Find out how well your <span class="grad-text">resume fits the job</span></h1>
            <p class="d3">Paste your resume and a job description. JobFit measures text similarity,
            shows the skills you match and the ones not detected, and gives honest tips to improve.</p>
            <div class="pills d4">
                <span class="pill">Text-similarity score</span>
                <span class="pill">Skill-gap analysis</span>
                <span class="pill">Keyword insights</span>
                <span class="pill">PDF / DOCX / TXT upload</span>
            </div>
        </div>
        """
    )


def show_analyzer_page():
    show_hero()

    left, right = st.columns(2, gap="large")

    # ----- Resume input -----
    with left:
        with st.container(border=True):
            section_header("Step 1", "Your Resume")
            method = st.radio(
                "Input method", ["Paste text", "Upload file"],
                horizontal=True, key="input_method", label_visibility="collapsed",
            )
            resume_text = ""
            if method == "Paste text":
                resume_text = st.text_area(
                    "Resume text", key="resume_text", height=300, label_visibility="collapsed",
                    placeholder="Paste your full resume here: summary, education, skills, projects, experience...",
                )
            else:
                uploaded = st.file_uploader("Upload resume (.txt, .pdf, .docx, max 5 MB)", type=SUPPORTED_TYPES)
                if uploaded is not None:
                    text, error = extract_text_from_file(uploaded.name, uploaded.getvalue())
                    if error:
                        st.error(error)
                    else:
                        resume_text = text
                        st.success(f"Text extracted from **{uploaded.name}** ({len(text.split())} words).")
                        with st.expander("Preview extracted text"):
                            st.text(text[:3000] + ("..." if len(text) > 3000 else ""))
                else:
                    st.info("Upload a text-based PDF, Word (.docx) or .txt file. Scanned images cannot be read.")

            count_col, sample_col = st.columns([1, 1])
            count_col.caption(f"{len(resume_text.split())} words")
            if method == "Paste text":
                sample_col.button("Load sample resume", on_click=load_sample_resume, width="stretch")

    # ----- Job description input -----
    with right:
        with st.container(border=True):
            section_header("Step 2", "Job Description")
            job_text = st.text_area(
                "Job description", key="job_text", height=300, label_visibility="collapsed",
                placeholder="Paste the complete job description: responsibilities and requirements...",
            )
            choice_col, button_col = st.columns([3, 2])
            choice_col.selectbox("Sample job", list(SAMPLE_JOBS), key="sample_job_choice", label_visibility="collapsed")
            button_col.button("Load sample job", on_click=load_sample_job, width="stretch")
            st.caption(f"{len(job_text.split())} words")

    st.write("")
    _, analyze_col, clear_col, _ = st.columns([1.2, 2, 1, 1.2])
    with analyze_col:
        analyze_clicked = st.button("Analyze Resume", type="primary", width="stretch")
    with clear_col:
        st.button("Clear", on_click=clear_all, width="stretch")

    # ----- Run analysis with an animated step-by-step loader -----
    if analyze_clicked:
        errors = validate_inputs(resume_text, job_text)
        if errors:
            for message in errors:
                st.error(message, icon="⚠️")
            st.session_state.pop("results", None)
        else:
            loader = st.empty()
            try:
                results = analyze(resume_text, job_text)
                for step in range(len(LOADING_STEPS) + 1):
                    loader.markdown(loading_html(step), unsafe_allow_html=True)
                    time.sleep(0.35)
                loader.empty()
                st.session_state["results"] = results
                st.toast("Analysis complete!", icon="✅")
            except Exception as error:
                loader.empty()
                st.session_state.pop("results", None)
                st.error(f"Something went wrong during analysis. Please check your text and try again. ({error})")

    st.write("")
    results = st.session_state.get("results")
    if results:
        show_results(results)
    else:
        show_html(
            """
            <div class="empty">
                <div class="orb"></div>
                <h3>Your results will appear here</h3>
                <p>Add your resume and a job description, then click <b>Analyze Resume</b>.<br>
                Not sure where to start? Use <b>Load sample resume</b> and <b>Load sample job</b>.</p>
            </div>
            """
        )


def show_results(results):
    """Draw the results dashboard."""
    skills = results["skills"]
    score = results["score"]
    level = results["match_level"]
    color, soft = LEVEL_COLORS[level.split()[0]]

    section_header("Results", "Your Analysis")

    # ----- Score ring + metric cards -----
    score_col, stats_col = st.columns([1.25, 2], gap="medium")
    with score_col:
        with st.container(border=True):
            show_html(
                f"""
                <div class="score-wrap">
                    {score_ring(score, color)}
                    <div class="score-meta">
                        <div class="label">Text similarity</div>
                        <div class="level" style="background:{soft}; color:{color}">{level}</div>
                        <div class="hint">TF-IDF + Cosine Similarity.<br>Not a hiring probability.</div>
                    </div>
                </div>
                """
            )
    with stats_col:
        c1, c2, c3 = st.columns(3)
        with c1:
            show_html(metric_card("target", "rgba(34,211,238,0.12)", f"{skills['skill_match']:.0f}%", "Job skills detected", 0.05))
        with c2:
            show_html(metric_card("layers", "rgba(16,185,129,0.12)",
                                  f"{len(skills['matched'])}/{len(skills['job_skills'])}", "Matched skills", 0.15))
        with c3:
            show_html(metric_card("search", "rgba(245,158,11,0.12)", len(skills["missing"]), "Not detected", 0.25))
        coverage = min(skills["skill_match"], 100)
        show_html(
            f"""
            <div class="coverage">
                <div class="top"><span>Skill coverage</span><span>{coverage:.0f}% of the job's skills found</span></div>
                <div class="track"><div class="fill" style="--w:{coverage}%"></div></div>
            </div>
            """
        )

    st.caption(
        "The similarity score measures how much your resume's **wording** overlaps with the job description. "
        "Resumes usually score 20-45% even for good matches, because they also contain education, contact "
        "details and other projects."
    )
    st.write("")

    # ----- Tabs with details -----
    tab_skills, tab_keywords, tab_tips, tab_overview = st.tabs(
        ["Skills", "Keywords", "Suggestions", "Text Overview"]
    )

    with tab_skills:
        col_a, col_b = st.columns(2, gap="large")
        with col_a:
            with st.container(border=True):
                st.markdown("#### Matched skills")
                if skills["matched"]:
                    show_html(chips(skills["matched"], "green", "check"))
                else:
                    st.info("No skills from the job description were detected in your resume.")
        with col_b:
            with st.container(border=True):
                st.markdown("#### Potentially missing skills")
                if skills["missing"]:
                    show_html(chips(skills["missing"], "red", "alert"))
                    st.caption("Not detected in your resume text. This does not mean you lack these skills.")
                elif skills["job_skills"]:
                    st.success("Every skill we detected in the job description was also found in your resume.")
                else:
                    st.info("No skills from our reference list were found in the job description.")

        if skills["extra"]:
            with st.container(border=True):
                st.markdown("#### Other skills in your resume")
                show_html(chips(skills["extra"], "violet", "plus"))

        if not skills["table"].empty:
            with st.expander("Skill details table"):
                st.dataframe(skills["table"], width="stretch", hide_index=True)

    with tab_keywords:
        keywords = results["keywords"]
        if keywords.empty:
            st.info("No important keywords could be extracted from the job description.")
        else:
            with st.container(border=True):
                st.markdown("#### Most important words in the job description")
                st.caption("Ranked by TF-IDF weight. Green = found in your resume, amber = not found.")
                top_weight = float(keywords["Importance"].max()) or 1.0
                rows = []
                for index, row in keywords.iterrows():
                    width = row["Importance"] / top_weight * 100
                    found = row["In Resume"] == "Yes"
                    tag = '<span class="tag" style="color:#6EE7B7">In resume</span>' if found \
                        else '<span class="tag" style="color:#FCD34D">Not found</span>'
                    rows.append(
                        f'<div class="kw-row" style="--i:{index}"><span class="word">{html.escape(row["Keyword"])}</span>'
                        f'<div class="bar"><span class="{"yes" if found else "no"}" style="--w:{width:.1f}%"></span></div>{tag}</div>'
                    )
                show_html("".join(rows))
                found_words = keywords[keywords["In Resume"] == "Yes"]["Keyword"].tolist()
                if found_words:
                    st.markdown("**Job keywords found in your resume**")
                    show_html(chips(found_words, "blue", "hash"))

    with tab_tips:
        for number, tip in enumerate(results["suggestions"], start=1):
            honest = tip.startswith("Only add")
            css_class = "tip tip-honest" if honest else "tip"
            badge = "✓" if honest else number
            show_html(
                f'<div class="{css_class}" style="--i:{number}"><div class="tip-num">{badge}</div>'
                f'<div>{html.escape(tip)}</div></div>'
            )

    with tab_overview:
        with st.container(border=True):
            o1, o2, o3, o4 = st.columns(4)
            o1.metric("Resume words", results["resume_words"])
            o2.metric("Job description words", results["job_words"])
            o3.metric("Unique resume terms", results["resume_terms"])
            o4.metric("Unique job terms", results["job_terms"])
            st.caption("Unique terms are counted after cleaning: lowercase, symbols removed and stop words removed.")

    st.write("")
    st.download_button(
        "Download report (.txt)", data=build_report(results),
        file_name="jobfit_report.txt", mime="text/plain",
    )


# ---------------------------------------------------------------------------
# Page 2: How It Works
# ---------------------------------------------------------------------------
def show_how_it_works_page():
    show_html(
        '<div class="hero"><h1 class="d1">How <span class="grad-text">JobFit</span> works</h1>'
        '<p class="d2">Classic Natural Language Processing and Machine Learning with Scikit-learn. '
        'No external AI services are used.</p></div>'
    )
    steps = [
        ("Input", "You paste or upload a resume and paste a job description. Inputs are validated first."),
        ("Preprocessing", "Lowercase, remove symbols and extra spaces, split into words, remove stop words. Terms like C++ and C# are protected."),
        ("TF-IDF", "Each document becomes a vector of numbers. Words frequent in one document but rare in the other get higher weight."),
        ("Cosine Similarity", "Measures the angle between the two vectors. 100% = same word pattern, 0% = no shared words."),
        ("Skill Matching", "A list of 70+ skills (data/skills.csv) is searched in both texts to find matched and missing skills."),
        ("Suggestions", "Honest tips built from missing skills, keywords, the score and the resume length."),
    ]
    for row_start in (0, 3):
        columns = st.columns(3)
        for offset, column in enumerate(columns):
            number = row_start + offset + 1
            title, text = steps[row_start + offset]
            with column:
                show_html(
                    f'<div class="step-card" style="animation-delay:{number * 0.07:.2f}s">'
                    f'<span class="step-num">{number}</span><h4>{title}</h4><p class="muted">{text}</p></div>'
                )
        st.write("")

    formula_col, limits_col = st.columns(2, gap="large")
    with formula_col:
        with st.container(border=True):
            st.markdown("#### The formulas")
            st.latex(r"\text{TF-IDF}(t, d) = \text{TF}(t, d) \times \text{IDF}(t)")
            st.latex(r"\cos(A, B) = \frac{A \cdot B}{\lVert A \rVert \, \lVert B \rVert}")
    with limits_col:
        with st.container(border=True):
            st.markdown("#### Limitations")
            st.markdown(
                """
- Compares **words**, not meaning.
- Skill detection depends on the reference skill list.
- Scanned (image) PDFs cannot be read.
- The score is **not** a hiring probability.
"""
            )


# ---------------------------------------------------------------------------
# Page 3: About
# ---------------------------------------------------------------------------
def show_about_page():
    show_html(
        '<div class="hero"><h1 class="d1">About <span class="grad-text">JobFit</span></h1>'
        '<p class="d2">Semester project for COMP-212L: Programming for AI Lab, School of Computing Sciences, '
        'Pak-Austria Fachhochschule: Institute of Applied Sciences and Technology.</p></div>'
    )
    team = [
        ("💻", "Eman Rehman", "Developer", "Interface, preprocessing, TF-IDF, cosine similarity, skill matching, suggestions, file reading"),
        ("🧪", "Fatima Ayub", "Testing", "Test plan, test cases, edge-case and validation testing"),
    ]
    columns = st.columns(2)
    for index, (column, (icon, name, role, work)) in enumerate(zip(columns, team)):
        with column:
            show_html(
                f'<div class="step-card" style="animation-delay:{index * 0.1:.1f}s"><span class="step-num">{icon}</span>'
                f'<h4>{name}</h4><div class="section-label">{role}</div><p class="muted">{work}</p></div>'
            )
    st.write("")
    with st.container(border=True):
        st.markdown("#### Technologies")
        show_html(chips(["Python 3.10+", "NumPy", "Pandas", "Scikit-learn", "Streamlit", "pypdf", "python-docx"],
                        "blue", "check"))


if page == "Analyzer":
    show_analyzer_page()
elif page == "How It Works":
    show_how_it_works_page()
else:
    show_about_page()
