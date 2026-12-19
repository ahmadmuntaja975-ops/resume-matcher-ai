"""Run with python benchmark.py from the repository root."""
import hashlib
import json
import sys
from collections import defaultdict
from math import log2
from statistics import mean
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
from matcher.ranking.hybrid_matcher import HybridMatcher, canonical, coverage, extract_skills


def metrics(labels):
    def dcg(values):
        return sum((2**v - 1) / log2(i + 2) for i, v in enumerate(values[:10]))
    ideal = dcg(sorted(labels, reverse=True))
    return sum(v >= 2 for v in labels[:5]) / 5, dcg(labels) / ideal if ideal else 0.0


def evaluate():
    data = (ROOT / "eval/golden_v1.jsonl").read_bytes()
    if hashlib.sha256(data).hexdigest() != (ROOT / "eval/golden_v1.sha256").read_text().split()[0]:
        raise ValueError("Benchmark checksum mismatch")
    groups = defaultdict(list)
    for line in data.splitlines():
        row = json.loads(line)
        groups[row["candidate_id"]].append(row)
    if len(groups) != 12 or any(len(rows) != 10 for rows in groups.values()):
        raise ValueError("Expected 12 lists of 10")
    model = HybridMatcher()
    scores = {"Keyword": [], "Hybrid": []}
    for rows in groups.values():
        ranked = {name: [] for name in scores}
        for row in rows:
            job = row["job"]
            resume = row["candidate_resume"]
            have = set(extract_skills(resume)["canonical_skills"])
            overlap = coverage(have, canonical(job["required_skills"] + job["preferred_skills"]))
            hybrid = model.match(resume, row["candidate_years_exp"], **job)["score"]
            for name, value in (("Keyword", overlap), ("Hybrid", hybrid)):
                ranked[name].append((-value, row["job_id"], row["grade"]))
        for name, items in ranked.items():
            scores[name].append(metrics([grade for _, _, grade in sorted(items)]))
    return {name: tuple(map(mean, zip(*values))) for name, values in scores.items()}


if __name__ == "__main__":
    print("| Ranker | Precision@5 | NDCG@10 |")
    print("|---|---:|---:|")
    for name, (p, n) in evaluate().items():
        print(f"| {name} | {p:.4f} | {n:.4f} |")
