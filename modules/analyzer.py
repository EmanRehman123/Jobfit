"""
analyzer.py
-----------
Developer: Eman Rehman

Connects all modules into one pipeline so app.py only calls ONE function.
    validate inputs -> preprocess -> TF-IDF + cosine -> skills -> suggestions
"""

from modules.preprocessing import count_words, preprocess_text
from modules.similarity import calculate_similarity, get_job_keywords, get_match_level
from modules.skill_matching import compare_skills, load_skills
from modules.suggestions import generate_suggestions

MIN_RESUME_WORDS = 20
MIN_JOB_WORDS = 10


def validate_inputs(resume_text, job_text):
    """
    Check the inputs before analysis.
    Returns a list of error messages (empty list = inputs are fine).
    """
    errors = []
    resume_text = resume_text or ""
    job_text = job_text or ""

    if not resume_text.strip():
        errors.append("Please paste your resume text or upload a resume file.")
    elif count_words(resume_text) < MIN_RESUME_WORDS:
        errors.append(f"Your resume is too short. Please provide at least {MIN_RESUME_WORDS} words.")

    if not job_text.strip():
        errors.append("Please paste the job description.")
    elif count_words(job_text) < MIN_JOB_WORDS:
        errors.append(f"The job description is too short. Please provide at least {MIN_JOB_WORDS} words.")

    # Text that has words, but none of them are meaningful (e.g. only symbols/numbers)
    if not errors:
        if not preprocess_text(resume_text):
            errors.append("The resume has no meaningful words to analyze.")
        if not preprocess_text(job_text):
            errors.append("The job description has no meaningful words to analyze.")

    return errors


def analyze(resume_text, job_text):
    """
    Run the full analysis. Call validate_inputs() first.
    Returns a dictionary with every result the dashboard needs.
    """
    resume_clean = preprocess_text(resume_text)
    job_clean = preprocess_text(job_text)

    score = calculate_similarity(resume_clean, job_clean)
    keyword_table = get_job_keywords(resume_clean, job_clean)
    skill_result = compare_skills(resume_text, job_text, load_skills())
    resume_word_count = count_words(resume_text)

    suggestions = generate_suggestions(score, skill_result, keyword_table, resume_word_count)

    return {
        "score": score,
        "match_level": get_match_level(score),
        "keywords": keyword_table,
        "skills": skill_result,
        "suggestions": suggestions,
        "resume_words": resume_word_count,
        "job_words": count_words(job_text),
        "resume_terms": len(set(resume_clean.split())),
        "job_terms": len(set(job_clean.split())),
    }
