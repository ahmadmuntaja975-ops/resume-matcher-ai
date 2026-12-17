# Resume Matcher AI

Placement.pk · Week 1 · Task 1 | Ahmad Muntaja Zubair

Reproduce a synthetic hiring dataset on a laptop CPU. All records are fictional.
No API keys, model downloads or network calls are needed after installation.

## Three steps after cloning

Run from the repository root with CPython 3.12.

1. Create a virtual environment with `python -m venv .venv`. Activate it with
   `.venv\Scripts\activate.bat` in Windows CMD or `source .venv/bin/activate` on macOS/Linux.
2. Install dependencies with `python -m pip install -r requirements.txt`.
3. Run **`python reproduce.py`** to regenerate all three files with seed 42 and run pytest.

Run tests alone with `python -m pytest -q`. Expected result is 5 passing tests.
For experiments use `python src/matcher/data_gen.py --seed 99 --output scratch-data`.
The generator reads MATCHER_SEED from the shell if --seed is omitted.
No .env file is required. Keep credentials out of Git.

## Data contract

| File under data/synthetic | Rows | Fields |
|---|---:|---|
| candidates.jsonl | 300 | candidate_id, city, years_exp, raw_skills, resume_text |
| jobs.jsonl | 60 | job_id, title, required_skills, preferred_skills, created_at |
| outcomes.jsonl | 1,200 | candidate_id, job_id, applied_at, shortlisted |

Each month from January through June 2026 has ten jobs and 200 applications.
Each job receives 20 distinct applicants after publication. Times are UTC.
The 60 fresh graduates list one or two skills. Raw values preserve whitespace,
case differences and aliases such as NodeJS and Node.js for normalization practice.

Shortlisting is a simulated Bernoulli draw. Its probability is 0.04 plus 0.25
per required skill match and 0.06 per preferred match using canonical skills.
City is excluded. These labels cannot validate real hiring decisions.

A local random generator, fixed calendar, sorted JSON keys, UTF-8 and LF endings
keep output stable. Tests compare two independent runs against each other and
against the SHA-256 digests in checksums.sha256. Use the specified Python version
because sampling algorithms can change across Python versions.

The taxonomy, ranking, safety and api packages are reserved for later milestones.
