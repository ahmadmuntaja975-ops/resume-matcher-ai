import sqlite3
from pathlib import Path


def test_supply_demand():
    query = (Path(__file__).resolve().parents[1] / "sql/skill_supply_demand.sql").read_text()
    db = sqlite3.connect(":memory:")
    try:
        db.executescript("""
            CREATE TABLE skills(id INTEGER, name TEXT);
            CREATE TABLE candidate_skills(candidate_id INTEGER, skill_id INTEGER, verified INTEGER);
            CREATE TABLE job_skills(job_id INTEGER, skill_id INTEGER, is_active INTEGER);
            INSERT INTO skills VALUES (1,'PyTorch'),(2,'SQL'),(3,'Rust'),(4,'C++'),(5,'Go');
            INSERT INTO candidate_skills VALUES (1,1,1),(1,1,1),(2,1,1),(3,3,0),(4,5,1);
            INSERT INTO job_skills VALUES (7,1,1),(7,1,1),(8,1,1),(9,2,1),(10,3,0),(11,4,1);
        """)
        rows = db.execute(query)
        assert [col[0] for col in rows.description] == [
            "skill_name", "verified_candidates", "active_jobs"]
        assert rows.fetchall() == [
            ("PyTorch", 2, 2), ("C++", 0, 1), ("SQL", 0, 1), ("Go", 1, 0), ("Rust", 0, 0)]
    finally:
        db.close()
