"""
skill_matching.py
-----------------
Developer: Eman Rehman

Finds known skills in the resume and job description using a reference
skill list stored in data/skills.csv (loaded with Pandas).

Each skill has:
    skill    -> the name shown to the user (e.g. "Scikit-learn")
    category -> group name (e.g. "Python Libraries")
    aliases  -> other ways of writing it, separated by "|" (e.g. "sklearn")

IMPORTANT: If a skill is not detected in the resume, it only means the
keyword was not found. It does NOT mean the person lacks the skill.
"""

import os
import re

import pandas as pd

from modules.preprocessing import clean_text

SKILLS_FILE = os.path.join(os.path.dirname(__file__), "..", "data", "skills.csv")


def load_skills(file_path=SKILLS_FILE):
    """
    Load the skill list into a DataFrame.
    Returns an empty DataFrame (with the right columns) if the file is missing.
    """
    try:
        skills_df = pd.read_csv(file_path)
    except (FileNotFoundError, pd.errors.EmptyDataError, pd.errors.ParserError):
        return pd.DataFrame(columns=["skill", "category", "aliases"])

    skills_df = skills_df.dropna(subset=["skill"])
    skills_df["aliases"] = skills_df["aliases"].fillna("")
    return skills_df


def skill_patterns(skill_row):
    """
    Build the list of cleaned aliases for one skill.
    We clean aliases with the SAME function used on the text, so
    "C++" in the list and "c++" in a resume always match.
    """
    names = [skill_row["skill"]] + str(skill_row["aliases"]).split("|")
    patterns = set()
    for name in names:
        cleaned = clean_text(name)
        if cleaned:
            patterns.add(cleaned)
    return patterns


def count_skill_mentions(cleaned_text, patterns):
    """Count how many times any alias of a skill appears (whole words only)."""
    total = 0
    for pattern in patterns:
        regex = r"\b" + re.escape(pattern) + r"\b"
        total += len(re.findall(regex, cleaned_text))
    return total


def find_skills(text, skills_df):
    """
    Return a dictionary {skill_name: mention_count} for every skill found.
    Each skill is counted once in the result, even if repeated (duplicates
    are handled by using the skill name as the dictionary key).
    """
    cleaned_text = clean_text(text)
    found = {}
    for _, row in skills_df.iterrows():
        mentions = count_skill_mentions(cleaned_text, skill_patterns(row))
        if mentions > 0:
            found[row["skill"]] = mentions
    return found


def compare_skills(resume_text, job_text, skills_df=None):
    """
    Compare skills between the resume and the job description.
    Returns a dictionary with:
        matched        -> list of skills found in both
        missing        -> list of job skills not detected in the resume
        extra          -> list of resume skills not mentioned in the job
        job_skills     -> list of all skills found in the job description
        skill_match    -> percentage of job skills detected in the resume
        table          -> DataFrame with details for every job skill
    """
    if skills_df is None:
        skills_df = load_skills()

    resume_skills = find_skills(resume_text, skills_df)
    job_skills = find_skills(job_text, skills_df)

    matched = sorted(s for s in job_skills if s in resume_skills)
    missing = sorted(s for s in job_skills if s not in resume_skills)
    extra = sorted(s for s in resume_skills if s not in job_skills)

    if job_skills:
        skill_match = round(len(matched) / len(job_skills) * 100, 1)
    else:
        skill_match = 0.0

    # Build a detail table for the dashboard
    category_of = dict(zip(skills_df["skill"], skills_df["category"]))
    rows = []
    for skill in sorted(job_skills):
        rows.append({
            "Skill": skill,
            "Category": category_of.get(skill, "Other"),
            "Mentions in Job": job_skills[skill],
            "Mentions in Resume": resume_skills.get(skill, 0),
            "Status": "Matched" if skill in resume_skills else "Not detected",
        })
    table = pd.DataFrame(
        rows,
        columns=["Skill", "Category", "Mentions in Job", "Mentions in Resume", "Status"],
    )

    return {
        "matched": matched,
        "missing": missing,
        "extra": extra,
        "job_skills": sorted(job_skills),
        "resume_mentions": resume_skills,
        "skill_match": skill_match,
        "table": table,
        "category_of": category_of,
    }
