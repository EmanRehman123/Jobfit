"""
preprocessing.py
----------------
Developer: Eman Rehman

This module cleans and normalizes text before analysis.
Steps:
    1. Lowercase conversion
    2. Protect special technical terms (C++, C#, .NET) so symbols are not lost
    3. Remove URLs, emails and unnecessary symbols
    4. Remove extra spaces
    5. Tokenization (split text into words)
    6. Stop-word removal (common words like "the", "and", "is")
"""

import re

from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

# Technical terms whose symbols would disappear during cleaning.
# We replace them with a safe word first, so "c++" does not become "c".
SPECIAL_TERMS = {
    "c++": "cplusplus",
    "c#": "csharp",
    ".net": "dotnet",
    "node.js": "nodejs",
    "react.js": "reactjs",
    "scikit-learn": "scikitlearn",
}

# Words that appear in almost every job post but say nothing about skills.
# Removing them gives cleaner keywords and a fairer similarity score.
JOB_FILLER_WORDS = {
    "experience", "experienced", "required", "requirements", "requirement",
    "preferred", "responsibilities", "responsible", "candidate", "candidates",
    "looking", "years", "year", "ability", "able", "strong", "knowledge",
    "plus", "role", "job", "work", "working", "including", "etc", "good",
    "excellent", "familiarity", "familiar", "understanding", "must", "join",
    "team", "skills", "skill", "using", "use", "related", "like", "new",
    "company", "position", "apply", "opportunity", "help", "ensure",
    "build", "develop", "create", "maintain", "collect", "perform", "write",
    "prepare", "assist", "support", "currently", "pursuing", "degree",
    "field", "hiring", "growing", "firm", "needs", "motivated", "junior",
    "senior", "intern", "internship", "basic", "daily", "monthly", "month",
}

ALL_STOP_WORDS = set(ENGLISH_STOP_WORDS) | JOB_FILLER_WORDS


def clean_text(text):
    """
    Lowercase the text, protect special terms, and remove symbols/extra spaces.
    Stop words are NOT removed here (skill matching needs phrases such as
    "attention to detail"). Returns a clean string.
    """
    if not isinstance(text, str):
        return ""

    text = text.lower()

    # Remove links and email addresses (they are not skills)
    text = re.sub(r"https?://\S+|www\.\S+", " ", text)
    text = re.sub(r"\S+@\S+", " ", text)

    # Protect special technical terms before removing symbols
    for term, safe_word in SPECIAL_TERMS.items():
        text = text.replace(term, " " + safe_word + " ")

    # Keep only letters, numbers and spaces
    text = re.sub(r"[^a-z0-9\s]", " ", text)

    # Replace many spaces/new lines with a single space
    text = re.sub(r"\s+", " ", text).strip()
    return text


def tokenize(text):
    """Split clean text into a list of words (tokens)."""
    return text.split()


def remove_stop_words(tokens):
    """
    Remove stop words, pure numbers and single letters.
    Example: ["the", "python", "3", "developer"] -> ["python", "developer"]
    """
    useful_tokens = []
    for token in tokens:
        if token in ALL_STOP_WORDS:
            continue
        if token.isdigit() or len(token) < 2:
            continue
        useful_tokens.append(token)
    return useful_tokens


def preprocess_text(text):
    """
    Full pipeline used before TF-IDF.
    Returns one string of useful words joined by spaces.
    """
    cleaned = clean_text(text)
    tokens = tokenize(cleaned)
    tokens = remove_stop_words(tokens)
    return " ".join(tokens)


def count_words(text):
    """Count the words in the original text (used for input validation)."""
    if not isinstance(text, str):
        return 0
    return len(text.split())


def display_term(term):
    """
    Turn protected words back into their readable form for the UI.
    Example: "cplusplus developer" -> "c++ developer"
    """
    for original, safe_word in SPECIAL_TERMS.items():
        term = term.replace(safe_word, original)
    return term
