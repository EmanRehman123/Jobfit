# JobFit – AI Resume and Job Matcher

Semester project for **COMP-212L: Programming for AI Lab**, School of Computing Sciences,
Pak-Austria Fachhochschule: Institute of Applied Sciences and Technology.

JobFit compares a resume with a job description and shows:

- a **text-similarity score** (TF-IDF + Cosine Similarity)
- **matched skills** and **potentially missing skills**
- the **most important keywords** in the job description
- honest **resume-improvement suggestions**

> The score measures text similarity only. It is **not** a hiring probability and **not** a hiring decision.

---

## 1. Installation and running

You need **Python 3.10 or newer**. Open the `JobFit` folder in VS Code, then open the terminal.

```bash
# 1. Create a virtual environment (one time)
python -m venv venv

# 2. Activate it
#    Windows:
venv\Scripts\activate
#    macOS / Linux:
source venv/bin/activate

# 3. Install the libraries
pip install -r requirements.txt

# 4. Run the app
streamlit run app.py
```

The app opens in your browser at `http://localhost:8501`.

Run the automated tests:

```bash
python -m unittest tests/test_cases.py -v
```

---

## 2. Folder structure

```
JobFit/
├── app.py                      # Streamlit interface (all screens)
├── requirements.txt            # Libraries to install
├── README.md
├── .streamlit/config.toml      # Theme colours + 5 MB upload limit
├── modules/
│   ├── __init__.py
│   ├── preprocessing.py        # Cleaning, tokenization, stop words
│   ├── similarity.py           # TF-IDF + Cosine Similarity + keywords
│   ├── skill_matching.py       # Finds skills using data/skills.csv
│   ├── suggestions.py          # Honest improvement tips
│   ├── resume_parser.py        # Reads .txt / .pdf / .docx files
│   └── analyzer.py             # Connects all modules (one function for app.py)
├── data/
│   ├── skills.csv              # Reference list of 70+ skills with aliases
│   └── sample_data/            # Sample resume + 3 sample job descriptions
├── assets/
│   ├── logo.png
│   └── style.css              # All custom styling and animations (loaded by app.py)
└── tests/test_cases.py         # 13 automated tests
```

**Changes from the suggested structure (and why):**

- `modules/analyzer.py` was added so `app.py` calls one function instead of five. This keeps the UI file simple and makes testing easier.
- `data/skills.csv` was added so the skill list can be edited without touching code (loaded with Pandas).
- `.streamlit/config.toml` was added for the colour theme and upload size limit.

---

## 3. How it works (pipeline)

1. **Input**: resume (pasted or uploaded) and job description.
2. **Validation**: empty, too short or meaningless text is rejected with a clear message.
3. **Preprocessing**: lowercase → protect terms like C++, C#, .NET, Node.js, scikit-learn → remove links, emails and symbols → remove extra spaces → tokenize → remove stop words and common job-ad filler words.
4. **TF-IDF**: `TfidfVectorizer(sublinear_tf=True)` turns both texts into vectors. `sublinear_tf` uses the log of word counts, so repeating a keyword many times does not unfairly raise the score.
5. **Cosine Similarity**: the angle between the two vectors, shown as a percentage.
6. **Skill matching**: every skill (and its aliases) in `data/skills.csv` is searched as a whole word in both texts.
7. **Suggestions**: built from missing skills (grouped by category), missing keywords, score, repeated keywords and resume length. Every tip says to add a skill only if you really have it.

**Score labels:** 35%+ = Strong text match, 15–35% = Moderate, below 15% = Low.
Resumes contain lots of extra text (education, contact details, other projects), so even a good match usually scores 20–45%.

**Note on TF-IDF with two documents:** IDF is calculated from only two documents (the resume and the job). Words found in both get a slightly lower weight than words found in only one. That is why the keyword table ranks words like "science" (job only) above shared words like "python".

---

## 4. Team roles and file ownership

| Member | Role | Files |
|---|---|---|
| Eman Rehman | Developer | `app.py`, all files in `modules/`, `data/skills.csv`, `.streamlit/config.toml`, `assets/logo.png`, `assets/style.css` |
| Fatima Ayub | Testing | `tests/test_cases.py`, `data/sample_data/`, the test plan in section 5 |

**How the modules connect:** `app.py` → `analyzer.validate_inputs()` and `analyzer.analyze()` → these call the preprocessing, similarity, skill-matching and suggestion modules. File uploads go through `resume_parser.extract_text_from_file()`.

**How the two members coordinate:** Eman builds or changes a feature and pushes it to GitHub. Fatima pulls the latest code, runs the automated tests and the manual test steps, fills in the "Actual output" and "Pass/Fail" columns, and reports any failure to Eman with the exact input that caused it.

---

## 5. Test plan

Automated tests: `python -m unittest tests/test_cases.py -v`
Manual tests: run `streamlit run app.py` and follow the steps in the "Manual steps" column.
Fill in "Actual output" and "Pass/Fail" yourselves after running each test on your own computer.

| ID | Scenario | Manual steps | Expected output | Actual output | Pass/Fail |
|---|---|---|---|---|---|
| TC-01 | High number of matching skills | Load sample resume + "Data Science Intern" job, Analyze | Skill match 60%+, Python/Pandas in matched list | Pending | Pending |
| TC-02 | Few matching skills | Sample resume + "Junior Web Developer" | Some matched skills, skill match below 50% | Pending | Pending |
| TC-03 | No matching skills | Paste a chef's resume + Data Science job | Matched list empty, info message shown | Pending | Pending |
| TC-04 | Unrelated job | Sample resume + "Junior Accountant" | Low text match (below 15%) | Pending | Pending |
| TC-05 | Empty resume | Leave resume empty, Analyze | Error: "Please paste your resume text…" | Pending | Pending |
| TC-06 | Empty job description | Leave job empty, Analyze | Error: "Please paste the job description." | Pending | Pending |
| TC-07 | Repeated keywords | Add "python" 30 times to the resume | Python listed once; tip about repetition | Pending | Pending |
| TC-08 | Technical skills with symbols | Resume with C++, C#, scikit-learn | These skills detected correctly | Pending | Pending |
| TC-09 | Same resume, different jobs | Run the three sample jobs one by one | Data Science > Web Developer > Accountant | Pending | Pending |
| TC-10 | File upload | Upload a .pdf / .docx / .txt resume; then a .png or empty file | Text extracted; unsupported/empty files show an error | Pending | Pending |
| TC-11 | Very short text | Resume of 2 words | Error: "too short" | Pending | Pending |
| TC-12 | No meaningful words | Resume of only "the and 123 !!" repeated | Error: "no meaningful words" | Pending | Pending |

---

## 6. Git quick guide

```bash
git init                                  # start a repository (one time)
git add .                                 # stage all files
git commit -m "Add preprocessing module"  # save a snapshot with a message
git branch -M main
git remote add origin https://github.com/<username>/JobFit.git
git push -u origin main                   # upload to GitHub

git pull                                  # get teammates' latest changes (do this before you start work)
```

Add a `.gitignore` file containing `venv/` and `__pycache__/` so these folders are not uploaded.

Each member works mainly in their own files (see section 4) to avoid merge conflicts. Pull before you start working and push when a feature works.

---

## 7. Limitations

- It compares words, not meaning. "Built predictive models" and "machine learning" may not match.
- Skill detection is limited to the skills in `data/skills.csv`.
- Scanned (image-only) PDFs cannot be read.
- English text only.
- The score is not a hiring probability.

## 8. Future enhancements (not implemented)

- Word-meaning comparison (for example, word embeddings)
- Support for more languages
- Larger, editable skill list from the interface
- Comparing one resume with several jobs at once
