"""CPU-only scoring with a fixed, offline TF-IDF vocabulary."""
import json
from math import isclose, isfinite
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from matcher.taxonomy.normalizer import extract_skills, load_index

ROOT = Path(__file__).resolve().parents[3]


def canonical(terms):
    aliases = load_index().aliases
    cleaned = {" ".join(t.lower().split()) for t in terms}
    return {aliases.get(t, t) for t in cleaned if t}


def coverage(have, wanted):
    return len(have & wanted) / len(wanted) if wanted else 1.0


class HybridMatcher:
    def __init__(self, config=ROOT / "config/ranking.json"):
        cfg = json.loads(Path(config).read_text(encoding="utf8"))
        self.version = cfg["model_version"]
        self.weights = cfg["weights"]
        self.threshold, self.cap = cfg["minimum_coverage"], cfg["cap"]
        if (set(self.weights) != {"required", "preferred", "text", "experience"}
                or not all(0 <= w <= 1 for w in self.weights.values())
                or not isclose(sum(self.weights.values()), 1.0)
                or not 0 <= self.threshold <= 1 or not 0 <= self.cap <= 100):
            raise ValueError("Invalid ranking policy")
        # Fit once on Week 1 jobs and taxonomy, never on user or evaluation text.
        docs = list(load_index().aliases)
        for line in (ROOT / "data/synthetic/jobs.jsonl").read_text().splitlines():
            job = json.loads(line)
            docs.append(" ".join([job["title"], *job["required_skills"], *job["preferred_skills"]]))
        self.vectorizer = TfidfVectorizer(sublinear_tf=True, ngram_range=(1, 2),
                                          stop_words="english").fit(docs)

    def match(self, candidate_resume: str, candidate_years_exp: float, job_title: str,
              required_skills: list[str], preferred_skills: list[str],
              minimum_years: float = 0, description: str = "") -> dict:
        if any(not isfinite(y) or y < 0 for y in (candidate_years_exp, minimum_years)):
            raise ValueError("Years must be finite and nonnegative")
        have = set(extract_skills(candidate_resume)["canonical_skills"])
        req = canonical(required_skills)
        pref = canonical(preferred_skills) - req
        job_text = " ".join([job_title, description, *sorted(req), *sorted(pref)])
        vectors = self.vectorizer.transform([candidate_resume, job_text])
        similarity = float(cosine_similarity(vectors[0], vectors[1])[0, 0])
        ratios = dict(required=coverage(have, req), preferred=coverage(have, pref),
                      text=max(0.0, min(similarity, 1.0)),
                      experience=min(candidate_years_exp / minimum_years, 1.0)
                      if minimum_years else 1.0)
        points = {k: 100 * self.weights[k] * v for k, v in ratios.items()}
        raw = min(100.0, sum(points.values()))
        limit = self.cap if ratios["required"] < self.threshold else 100.0
        missing = sorted(req - have)
        return dict(score=round(min(raw, limit), 2), matched_required=sorted(req & have),
                    missing_required=missing, matched_preferred=sorted(pref & have),
                    score_breakdown={k: round(v, 4) for k, v in points.items()},
                    uncapped_score=round(raw, 2), cap_applied=raw > limit,
                    model_version=self.version,
                    upskilling_tip=f"Add project evidence for {missing[0]}." if missing
                    else "Show a project that uses the matched skills.")
