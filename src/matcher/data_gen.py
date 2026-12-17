"""Reproducible, fictional resume matching data. No external services."""
import argparse
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from random import Random

OUTPUT = Path(__file__).resolve().parents[2] / "data" / "synthetic"
CITIES = "Lahore Karachi Islamabad Multan Faisalabad Peshawar Quetta Rawalpindi".split()
# First three skills are required. Last two are preferred.
ROLES = {
    "Backend Developer": ["Node.js", "JavaScript", "SQL", "Docker", "Redis"],
    "Data Analyst": ["SQL", "Excel", "Python", "Power BI", "Tableau"],
    "ML Engineer": ["Python", "scikit-learn", "SQL", "PyTorch", "Docker"],
    "Frontend Developer": ["JavaScript", "React", "CSS", "HTML", "TypeScript"],
    "DevOps Engineer": ["Linux", "Docker", "Git", "AWS", "Kubernetes"],
    "Python Developer": ["Python", "FastAPI", "Git", "SQL", "Docker"],
    "QA Engineer": ["Selenium", "Git", "Python", "Postman", "SQL"],
    "Data Engineer": ["SQL", "Python", "Spark", "Airflow", "AWS"],
    "Mobile Developer": ["Flutter", "Dart", "Git", "Firebase", "SQL"],
    "Full Stack Developer": ["React", "Node.js", "JavaScript", "SQL", "Git"],
}
ALIASES = {"Node.js": "NodeJS", "JavaScript": "JS", "Python": "python ",
           "scikit-learn": "sklearn", "React": "React.js", "SQL": "sql "}


def generate(seed=42):
    rng = Random(seed)
    candidates, jobs, outcomes = [], [], []
    profiles = {}
    for i in range(300):
        cid = f"C{i+1:03}"
        role = rng.choice(list(ROLES))
        years = 0 if i % 5 == 0 else rng.randint(1, 10)
        count = rng.randint(1, 2) if not years else rng.randint(2, 5)
        skills = rng.sample(ROLES[role], count)
        profiles[cid] = set(skills)
        raw = [rng.choice([s, s.lower(), s.upper(), ALIASES.get(s, s)]) for s in skills]
        intro = (f"{years} years of experience" if years else "Fresh graduate")
        work = "Project tools" if not years else "Recent tools"
        resume = f"{intro}. Seeking a {role} role. {work} include {', '.join(raw)}."
        candidates.append(dict(candidate_id=cid, city=rng.choice(CITIES), years_exp=years,
                               raw_skills=raw, resume_text=resume))

    for month in range(1, 7):
        start = datetime(2026, month, 1, tzinfo=timezone.utc)
        end = start.replace(month=month + 1)
        for title, skills in ROLES.items():
            jid = f"J{len(jobs)+1:03}"
            created = start + timedelta(minutes=rng.randrange(14 * 1440))
            jobs.append(dict(job_id=jid, title=title, required_skills=skills[:3],
                             preferred_skills=skills[3:], created_at=created.isoformat()))
            for cid in rng.sample(list(profiles), 20):
                seconds = int((end - created).total_seconds())
                applied = created + timedelta(seconds=rng.randrange(1, seconds))
                required = len(profiles[cid].intersection(skills[:3]))
                preferred = len(profiles[cid].intersection(skills[3:]))
                # Simulate noisy decisions from clean skills before aliasing.
                probability = 0.04 + 0.25 * required + 0.06 * preferred
                outcomes.append(dict(candidate_id=cid, job_id=jid, applied_at=applied.isoformat(),
                                     shortlisted=int(rng.random() < probability)))
    return {"candidates": candidates, "jobs": jobs, "outcomes": outcomes}


def write_dataset(output=OUTPUT, seed=42):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    for name, rows in generate(seed).items():
        with (output / f"{name}.jsonl").open("w", encoding="utf-8", newline="\n") as stream:
            for row in rows:
                stream.write(json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=os.getenv("MATCHER_SEED", "42"))
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    write_dataset(args.output, args.seed)
    print(f"Generated 300 candidates, 60 jobs and 1200 outcomes in {args.output}")
