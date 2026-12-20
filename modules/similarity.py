"""
similarity.py
-------------
Developer: Eman Rehman

This module converts text into numbers with TF-IDF and compares the resume
with the job description using Cosine Similarity.

TF-IDF (Term Frequency - Inverse Document Frequency):
    - TF  : how often a word appears in a document
    - IDF : words found in fewer documents get more weight
    Result: every document becomes a vector (a list of numbers).

Cosine Similarity:
    Measures the angle between two vectors.
    1.0 (100%) = same word pattern, 0.0 (0%) = no common words.

NOTE: The score is a TEXT-SIMILARITY measure only. It is NOT a hiring
probability and NOT a decision about the candidate.
"""

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from modules.preprocessing import display_term


def build_tfidf_vectors(resume_clean, job_clean):
    """
    Fit a TF-IDF vectorizer on the two documents.
    - Uses single words (unigrams). Multi-word skills such as
      "machine learning" are handled separately in skill_matching.py
    - sublinear_tf=True: uses log of word counts, so repeating a keyword
      20 times does not unfairly increase the score
    Returns (vectorizer, matrix) or (None, None) if there is no vocabulary.
    """
    vectorizer = TfidfVectorizer(sublinear_tf=True)
    try:
        matrix = vectorizer.fit_transform([resume_clean, job_clean])
    except ValueError:
        # Happens when both texts contain no meaningful words
        return None, None
    return vectorizer, matrix


def calculate_similarity(resume_clean, job_clean):
    """
    Return the cosine similarity between resume and job description
    as a percentage (0 - 100), rounded to 2 decimals.
    """
    vectorizer, matrix = build_tfidf_vectors(resume_clean, job_clean)
    if matrix is None:
        return 0.0

    resume_vector = matrix[0]
    job_vector = matrix[1]

    # A vector of all zeros means that document had no useful words
    if resume_vector.nnz == 0 or job_vector.nnz == 0:
        return 0.0

    score = cosine_similarity(resume_vector, job_vector)[0][0]
    return round(float(score) * 100, 2)


def get_job_keywords(resume_clean, job_clean, top_n=12):
    """
    Find the most important words in the job description (highest TF-IDF
    weight) and check whether each one also appears in the resume.
    Returns a Pandas DataFrame with columns: Keyword, Importance, In Resume.
    """
    empty_table = pd.DataFrame(columns=["Keyword", "Importance", "In Resume"])

    vectorizer, matrix = build_tfidf_vectors(resume_clean, job_clean)
    if matrix is None:
        return empty_table

    feature_names = vectorizer.get_feature_names_out()
    resume_weights = matrix[0].toarray()[0]
    job_weights = matrix[1].toarray()[0]

    # Sort job terms from highest to lowest weight (NumPy argsort)
    sorted_indexes = np.argsort(job_weights)[::-1]

    rows = []
    for index in sorted_indexes:
        if job_weights[index] <= 0 or len(rows) >= top_n:
            break
        rows.append({
            "Keyword": display_term(feature_names[index]),
            "Importance": round(float(job_weights[index]), 3),
            "In Resume": "Yes" if resume_weights[index] > 0 else "No",
        })

    if not rows:
        return empty_table
    return pd.DataFrame(rows)


def get_match_level(score):
    """
    Turn the percentage into a simple label for the dashboard.
    These bands describe text overlap only.
    Resumes contain a lot of extra information (education, contact details,
    other projects), so even a well-matched resume usually scores 20-45%.
    """
    if score >= 35:
        return "Strong text match"
    if score >= 15:
        return "Moderate text match"
    return "Low text match"
