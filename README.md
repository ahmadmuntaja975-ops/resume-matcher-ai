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

Run tests alone with `python -m pytest -q`. The suite covers generation, parsing and ranking.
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

## Week 3 — compare two rankers

From the checkout, run `python reproduce.py` and `python benchmark.py`.
The latter validates the frozen file before scoring. Both rankers use the same
canonical aliases and ascending job ID to break ties. The baseline counts the
fraction of unique required and preferred keywords found, with equal weight.
The hybrid policy in config/ranking.json weights required and preferred coverage,
TF-IDF cosine and experience alignment at 55/20/15/10 percent. Empty requirements
and unspecified minimum years receive full credit. Years saturate at the minimum.
When required coverage is below half, the result cannot exceed 55. Breakdown
points describe the uncapped score. The separate Python lab uses its own 75/25 rule.

### Frozen evaluation v1

Week 2 specified a review plan. This first executable fixture uses synthetic,
scenario-defined judgments without independent reviewers. Each of the four
families has a fresh graduate, a two-year candidate and a four-year candidate.
Each ranks ten jobs. Grade 3 means exact evidence with a project, 2 accepts an
alternative framework or missing project, 1 marks seniority or support gaps,
and 0 marks an incompatible core stack. The file includes 24 wrong-stack pairs.
The TF-IDF vocabulary uses only Week 1 job descriptions (titles and skill fields)
and the taxonomy. The evaluator passes only resume, experience and job fields
to the matcher. Never use labels, rationales or IDs as features.

| Ranker | Precision@5 | NDCG@10 |
|---|---:|---:|
| Keyword | 0.6667 | 0.8635 |
| Hybrid | 0.5833 | 0.8611 |

Macro averages over 12 queries. Precision counts grades 2 and 3. NDCG uses
exponential gain and log2 discount. The hybrid returned 35 relevant top-five
items out of 60 versus 40 for keywords. Missing-support errors doubled from
5 to 10. Matching two of three requirements avoids the cap even when a key
skill is missing. Keep the baseline as the reference while investigating
role-specific requirements on separate development data. The sample is too
small and repetitive for a deployment claim. Do not tune against these rows.

## Week 3 — FastAPI

From the checkout with dependencies installed, start the API on loopback.

```sh
python -m uvicorn matcher.api.main:app --app-dir src
```

Visit http://127.0.0.1:8000/docs for Swagger UI or /openapi.json for the schema.
From a second terminal in the checkout run the following (use curl.exe in PowerShell).

```sh
curl http://127.0.0.1:8000/healthz
curl -H "Content-Type: application/json" --data-binary @examples/match.json http://127.0.0.1:8000/api/v1/match
python -m pytest -q tests/test_api.py
```

For the example, the API reports 56.71 points with Docker missing. The request
ID is unique and latency_ms is the scoring duration, excluding HTTP overhead.
A worker loads its own index and fits the vectorizer once during lifespan startup.
The five example fields are required. Optional minimum_years defaults to zero
and description defaults to empty. Years must be numeric in [0,100]. The two
lists combined allow 100 skills, each up to 100 characters. Resume and description
are limited to 50,000 UTF-8 bytes each. Unknown fields and malformed requests
return 422. Validation responses omit raw input values.

This is a local exercise. Add authentication, request body limits before JSON
parsing and monitoring before accepting public traffic. Use synthetic data.

## Week 4 — offline advice and fairness checks

The match API now sanitizes text, flags likely overrides and rejects suspicious
skill fields. The numeric scorer runs before advice generation. Only recognized
missing IDs reach a deterministic renderer. The optional proposed object must
match approved wording and skills exactly. No key, external model or network
request is used. Logs contain a flag only. Regexes cannot detect every identifier
or disguised instruction. Use synthetic data and keep HTTP body logging off.

Run `python -m pytest -q tests/test_guardrails.py` for the safety and aggregate
fairness checks. The four-fifths ratio is a screening statistic. An empty sample
or zero selections returns 1.0 by lab convention and cannot establish fairness.

### Reproduce the timing sample

Run `python -m uvicorn matcher.api.main:app --app-dir src --port 8765 --no-access-log`
then `python latency.py` in another terminal. One worker, one persistent HTTP
client, ten warmups, then 100 sequential synthetic requests. The sample in
eval/latency_w4.json contains [round-trip ms, handler ms] per row.

| Nearest-rank metric | p50 | p95 | p99 |
|---|---:|---:|---:|
| Loopback HTTP (ms) | 2.6903 | 4.5303 | 6.0844 |
| Handler (ms) | 1.025 | 1.683 | 2.073 |

Handler timing covers sanitization, scoring and tip rendering. This sample
does not measure concurrent traffic, network distance or a 20-job page.
