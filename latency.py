"""Start a local Uvicorn worker on port 8765 before running this benchmark."""
import json
from pathlib import Path
from time import perf_counter_ns

import httpx

ROOT = Path(__file__).resolve().parent


def measure():
    rows = [json.loads(line) for line in (ROOT / "eval/golden_v1.jsonl").read_text().splitlines()]
    samples = []
    with httpx.Client(base_url="http://127.0.0.1:8765", trust_env=False) as client:
        for i, row in enumerate(rows[:110]):
            body = dict(candidate_resume=row["candidate_resume"],
                        candidate_years_exp=row["candidate_years_exp"], **row["job"])
            start = perf_counter_ns()
            response = client.post("/api/v1/match", json=body)
            elapsed = (perf_counter_ns() - start) / 1e6
            response.raise_for_status()
            result = response.json()
            if i >= 10:
                samples.append([round(elapsed, 4), result["latency_ms"]])
    assert len(samples) == 100
    for label, values in zip(["HTTP", "handler"], zip(*samples)):
        print(label, {f"p{p}": sorted(values)[p - 1] for p in (50, 95, 99)})
    print("mean outside handler", sum(a - b for a, b in samples) / len(samples))
    return samples


if __name__ == "__main__":
    print(json.dumps(measure()))
