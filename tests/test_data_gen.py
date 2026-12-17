import hashlib
import json
from collections import Counter
from datetime import datetime
from pathlib import Path

from matcher.data_gen import generate, write_dataset


def test_seed_42_byte_identical(tmp_path):
    first, second = tmp_path / "first", tmp_path / "second"
    write_dataset(first, seed=42)
    write_dataset(second, seed=42)
    manifest = Path(__file__).resolve().parents[1] / "checksums.sha256"
    for line in manifest.read_text().splitlines():
        digest, path = line.split()
        name = Path(path).name
        data = (first / name).read_bytes()
        assert data == (second / name).read_bytes()
        assert hashlib.sha256(data).hexdigest() == digest
        assert b"\r" not in data


def test_seed_changes_data():
    assert generate(42) != generate(43)


def test_jsonl_schema(tmp_path):
    write_dataset(tmp_path)
    schemas = {
        "candidates": (300, "candidate_id city years_exp raw_skills resume_text"),
        "jobs": (60, "job_id title required_skills preferred_skills created_at"),
        "outcomes": (1200, "candidate_id job_id applied_at shortlisted"),
    }
    for name, (size, fields) in schemas.items():
        rows = (tmp_path / f"{name}.jsonl").read_text(encoding="utf-8").splitlines()
        assert len(rows) == size
        assert all(set(json.loads(row)) == set(fields.split()) for row in rows)


def test_messy_profiles():
    people = generate()["candidates"]
    skills = {s for p in people for s in p["raw_skills"]}
    assert {"NodeJS", "Node.js", "Python", "python "} <= skills
    assert sum(p["years_exp"] == 0 and len(p["raw_skills"]) <= 2 for p in people) == 60
    assert all(p["city"] and p["resume_text"] and p["raw_skills"] for p in people)


def test_application_integrity():
    data = generate()
    people = {p["candidate_id"] for p in data["candidates"]}
    jobs = {j["job_id"]: datetime.fromisoformat(j["created_at"]) for j in data["jobs"]}
    assert len(people) == 300 and len(jobs) == 60
    rows = data["outcomes"]
    assert len({(r["candidate_id"], r["job_id"]) for r in rows}) == 1200
    assert Counter(r["job_id"] for r in rows) == {jid: 20 for jid in jobs}
    assert {r["shortlisted"] for r in rows} == {0, 1}
    assert Counter(r["applied_at"][:7] for r in rows) == {
        f"2026-{month:02}": 200 for month in range(1, 7)
    }
    for r in rows:
        assert r["candidate_id"] in people
        assert type(r["shortlisted"]) is int
        assert jobs[r["job_id"]] < datetime.fromisoformat(r["applied_at"])
