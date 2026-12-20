"""
test_cases.py
-------------
Tester: Fatima Ayub

Automated tests for JobFit using Python's built-in unittest (no extra library).
Run from the JobFit folder with:
    python -m unittest tests/test_cases.py -v
"""

import io
import os
import sys
import unittest

# Make "modules" importable when running from the project folder
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from modules.analyzer import analyze, validate_inputs
from modules.preprocessing import clean_text, preprocess_text
from modules.resume_parser import extract_text_from_file
from modules.similarity import calculate_similarity
from modules.skill_matching import compare_skills

SAMPLE_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "sample_data")


def read_sample(name):
    with open(os.path.join(SAMPLE_DIR, name), encoding="utf-8") as file:
        return file.read()


RESUME = read_sample("sample_resume.txt")
JOB_DS = read_sample("job_data_science_intern.txt")
JOB_WEB = read_sample("job_web_developer.txt")
JOB_ACC = read_sample("job_accountant.txt")


class TestJobFit(unittest.TestCase):

    # TC-01: Resume with a high number of matching skills
    def test_tc01_high_match(self):
        result = analyze(RESUME, JOB_DS)
        self.assertGreaterEqual(result["skills"]["skill_match"], 60)
        self.assertIn("Python", result["skills"]["matched"])

    # TC-02: Resume with only a few matching skills
    def test_tc02_few_matches(self):
        result = analyze(RESUME, JOB_WEB)
        self.assertGreater(len(result["skills"]["matched"]), 0)
        self.assertLess(result["skills"]["skill_match"], 50)

    # TC-03: Resume with no matching skills
    def test_tc03_no_matching_skills(self):
        resume = ("I am a chef with ten years of cooking in hotels. I prepare menus, "
                  "manage kitchen staff, order ingredients and keep the kitchen clean and safe.")
        result = analyze(resume, JOB_DS)
        self.assertEqual(result["skills"]["matched"], [])
        self.assertEqual(result["skills"]["skill_match"], 0.0)

    # TC-04: Resume with unrelated job information
    def test_tc04_unrelated_job(self):
        related = analyze(RESUME, JOB_DS)["score"]
        unrelated = analyze(RESUME, JOB_ACC)["score"]
        self.assertLess(unrelated, related)
        self.assertLess(unrelated, 15)

    # TC-05: Empty resume
    def test_tc05_empty_resume(self):
        errors = validate_inputs("", JOB_DS)
        self.assertTrue(any("resume" in e.lower() for e in errors))

    # TC-06: Empty job description
    def test_tc06_empty_job(self):
        errors = validate_inputs(RESUME, "   ")
        self.assertTrue(any("job description" in e.lower() for e in errors))

    # TC-07: Resume with repeated keywords
    def test_tc07_repeated_keywords(self):
        stuffed = RESUME + (" python" * 30)
        result = analyze(stuffed, JOB_DS)
        self.assertEqual(result["skills"]["matched"].count("Python"), 1)  # no duplicates
        self.assertTrue(any("repeat" in tip for tip in result["suggestions"]))

    # TC-08: Resume containing technical skills with symbols
    def test_tc08_technical_terms(self):
        self.assertIn("cplusplus", clean_text("I know C++ and C#"))
        self.assertIn("csharp", clean_text("I know C++ and C#"))
        result = compare_skills("Skills: C++, Scikit-learn, Node.js", "Need C++ and scikit-learn")
        self.assertIn("C++", result["matched"])
        self.assertIn("Scikit-learn", result["matched"])

    # TC-09: Different job descriptions for the same resume give different scores
    def test_tc09_different_jobs(self):
        scores = [analyze(RESUME, job)["score"] for job in (JOB_DS, JOB_WEB, JOB_ACC)]
        self.assertGreater(scores[0], scores[1])
        self.assertGreater(scores[1], scores[2])

    # TC-10: Uploaded resume files
    def test_tc10_file_upload(self):
        text, error = extract_text_from_file("resume.txt", RESUME.encode("utf-8"))
        self.assertIsNone(error)
        self.assertIn("Python", text)

        _, error = extract_text_from_file("resume.exe", b"abc")
        self.assertIn("Unsupported", error)

        _, error = extract_text_from_file("resume.pdf", b"")
        self.assertIn("empty", error)

        _, error = extract_text_from_file("resume.pdf", b"this is not a real pdf")
        self.assertIsNotNone(error)

        from docx import Document
        buffer = io.BytesIO()
        document = Document()
        document.add_paragraph("Python developer with Pandas experience")
        document.save(buffer)
        text, error = extract_text_from_file("resume.docx", buffer.getvalue())
        self.assertIsNone(error)
        self.assertIn("Pandas", text)

    # Extra edge cases
    def test_short_text(self):
        errors = validate_inputs("Python developer", JOB_DS)
        self.assertTrue(any("too short" in e for e in errors))

    def test_no_meaningful_vocabulary(self):
        self.assertEqual(calculate_similarity("", ""), 0.0)
        self.assertEqual(preprocess_text("the and is of 123 !!!"), "")
        errors = validate_inputs(" ".join(["the and 123 !!"] * 10), JOB_DS)
        self.assertTrue(any("meaningful" in e for e in errors))

    def test_score_range(self):
        score = analyze(RESUME, JOB_DS)["score"]
        self.assertGreaterEqual(score, 0)
        self.assertLessEqual(score, 100)


if __name__ == "__main__":
    unittest.main(verbosity=2)
