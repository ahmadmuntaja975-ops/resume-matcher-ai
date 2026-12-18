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

Run tests alone with `python -m pytest -q`. Expected result is 37 passing tests.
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

## Week 2 — skill supply and resume parsing

Run `python -m pytest -q tests/test_normalizer.py` for the parser.
To try it from the checkout, run `cd src` then start Python.

```python
from matcher.taxonomy.normalizer import extract_skills
print(extract_skills("NodeJS, Vue 3, C++, sklearn"))
# canonical_skills = ['cpp', 'nodejs', 'scikit-learn', 'vue']
# matched_aliases = {'cpp': ['C++'], 'nodejs': ['NodeJS'],
#                    'scikit-learn': ['sklearn'], 'vue': ['Vue 3']}
```

The 89 skills in data/taxonomy.json have 186 spellings including canonical IDs.
Edit the JSON and restart the process to rebuild the cached index. Conflicting
aliases raise an error. Longer terms win and punctuation is escaped literally.
The output preserves distinct raw spellings in first-seen order per skill.
It ignores the synthetic generator's "Seeking a ... role" phrase. Otherwise
this is a mention detector. It cannot infer proficiency, negation or distinguish
every standalone English word such as "go" from a programming language.

Run sql/skill_supply_demand.sql against the Week 2 SQLite sandbox schema.
Filters in the join conditions preserve zero counts. Distinct IDs avoid double
counting when both tables contain multiple rows. On large datasets, aggregate
each child table by skill before joining to avoid a large intermediate result.
The regression test builds its own in-memory database without personal data.
