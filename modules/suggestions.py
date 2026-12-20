"""
suggestions.py
--------------
Developer: Eman Rehman

Creates simple, honest resume-improvement suggestions from the analysis.
Every suggestion reminds the user to add a skill ONLY if they really have it.
We never encourage fake skills, experience or certificates.
"""

# One honest tip per skill category. {skills} is replaced by skill names.
CATEGORY_TIPS = {
    "Programming Languages": (
        "If you have genuinely used {skills}, mention them in your projects "
        "or experience section with what you built."
    ),
    "Data Science & AI": (
        "If you have completed work involving {skills}, describe the project, "
        "the dataset and the result you achieved."
    ),
    "Python Libraries": (
        "If you have worked with {skills}, name them inside your project "
        "descriptions (for example: 'cleaned data using Pandas')."
    ),
    "Web Development": (
        "If you have built anything with {skills}, add the project and a "
        "link to the code or live demo."
    ),
    "Databases": (
        "If you have worked with databases such as {skills}, highlight those "
        "projects and the kind of queries you wrote."
    ),
    "Data Visualization": (
        "If you have created reports or charts with {skills}, mention the "
        "dashboard or report you made."
    ),
    "Tools & DevOps": (
        "If you use {skills} in your workflow, list them in a 'Tools' section "
        "or mention them in a project."
    ),
    "Computer Science": (
        "If your coursework covered {skills}, mention the relevant courses "
        "or projects."
    ),
    "Soft Skills": (
        "The job mentions {skills}. If this describes you, show it with a real "
        "example (a team project, presentation or society role)."
    ),
}

DEFAULT_TIP = "If you genuinely have experience with {skills}, consider mentioning it clearly."

HONESTY_NOTE = (
    "Only add skills, experience and certifications that you actually have. "
    "A missing keyword does not mean you lack the skill; it only means it was not detected."
)


def join_names(names, limit=4):
    """Join skill names nicely: ['A', 'B', 'C'] -> 'A, B and C'."""
    names = list(names)[:limit]
    if len(names) == 1:
        return names[0]
    return ", ".join(names[:-1]) + " and " + names[-1]


def generate_suggestions(score, skill_result, keyword_table, resume_word_count):
    """
    Build a list of suggestion strings.
    Inputs:
        score             -> similarity percentage
        skill_result      -> dictionary returned by compare_skills()
        keyword_table     -> DataFrame returned by get_job_keywords()
        resume_word_count -> number of words in the resume
    """
    suggestions = []
    missing = skill_result["missing"]
    category_of = skill_result["category_of"]

    # 1) Category-based tips for skills that were not detected
    missing_by_category = {}
    for skill in missing:
        category = category_of.get(skill, "Other")
        missing_by_category.setdefault(category, []).append(skill)

    for category, skills in missing_by_category.items():
        template = CATEGORY_TIPS.get(category, DEFAULT_TIP)
        suggestions.append(template.format(skills=join_names(skills)))

    # 2) Important job keywords not found in the resume (not already a skill)
    if not keyword_table.empty:
        missing_words = keyword_table[keyword_table["In Resume"] == "No"]["Keyword"].tolist()
        missing_skill_words = {s.lower() for s in missing}
        missing_words = [w for w in missing_words if w not in missing_skill_words][:5]
        if missing_words:
            suggestions.append(
                "The job description often uses these terms: "
                + ", ".join(missing_words)
                + ". Where they truthfully describe your work, use the same wording."
            )

    # 3) Tips based on the overall score
    if score < 15:
        suggestions.append(
            "Your resume and this job description share few words. Check whether this "
            "role fits your background, or tailor your summary to the role's main focus."
        )
    elif score < 35:
        suggestions.append(
            "Add a short professional summary at the top that reflects this role, "
            "using your real experience."
        )
    else:
        suggestions.append(
            "Good text overlap. Make sure your strongest matching projects appear near the top."
        )

    # 4) Repeated keywords (keyword stuffing)
    repeated = [s for s, count in skill_result["resume_mentions"].items() if count >= 8]
    if repeated:
        suggestions.append(
            "You repeat " + join_names(repeated) + " many times. Repetition does not help "
            "readers; one or two clear examples are better."
        )

    # 5) Resume length
    if resume_word_count < 150:
        suggestions.append(
            "Your resume text is quite short. Adding details about your projects, "
            "tools used and results can make it clearer."
        )

    # 6) No skills detected in the job description at all
    if not skill_result["job_skills"]:
        suggestions.append(
            "No skills from our reference list were found in the job description, "
            "so skill matching is limited. Focus on the keyword table instead."
        )

    suggestions.append(HONESTY_NOTE)
    return suggestions
