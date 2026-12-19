import pytest
from fastapi.testclient import TestClient
from matcher.api.main import app

URL = "/api/v1/match"
BODY = dict(candidate_resume="BSCS grad skilled in Python, SQL, FastAPI, Git.",
            candidate_years_exp=1.5, job_title="Junior AI Engineer",
            required_skills=["python", "fastapi", "sql", "docker"],
            preferred_skills=["pytest", "redis"])


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_health_and_docs(client):
    assert client.get("/healthz").json() == {"status": "ok", "model_version": "hybrid-v1.0"}
    assert URL in client.get("/openapi.json").json()["paths"]
    assert client.get("/docs").status_code == 200


def test_repeated_match_without_refit(client, monkeypatch):
    model = app.state.matcher
    for method in ["fit", "fit_transform"]:
        monkeypatch.setattr(model.vectorizer, method, lambda *a: pytest.fail("refit"))
    first, second = [client.post(URL, json=BODY) for _ in range(2)]
    assert first.status_code == second.status_code == 200
    a, b = first.json(), second.json()
    assert a["matched_required"] == ["fastapi", "python", "sql"]
    assert a["missing_required"] == ["docker"]
    assert a["request_id"] != b["request_id"]
    assert a["latency_ms"] >= 0 and a["model_version"] == "hybrid-v1.0"
    assert 0 <= a["score"] == b["score"] <= 100
    assert app.state.matcher is model


@pytest.mark.parametrize("change", [
    {"candidate_resume": ""}, {"candidate_resume": " "}, {"candidate_resume": 45},
    {"candidate_resume": "x" * 50001}, {"candidate_resume": "é" * 25001},
    {"candidate_years_exp": -1}, {"candidate_years_exp": "2"}, {"candidate_years_exp": True},
    {"job_title": "  "}, {"preferred_skills": [None]}, {"required_skills": "SQL"},
    {"required_skills": [" "]}, {"required_skills": ["x"] * 101},
    {"preferred_skills": ["x"] * 97}, {"extra": "field"}, {"minimum_years": -2}
])
def test_validation(client, change):
    res = client.post(URL, json=BODY | change)
    assert res.status_code == 422
    assert all("input" not in err for err in res.json()["detail"])


def test_exact_limits(client):
    res = client.post(URL, json=BODY | {"candidate_resume": "é" * 25000,
                                         "preferred_skills": ["x"] * 96})
    assert res.status_code == 200


def test_malformed(client):
    assert client.post(URL, json={}).status_code == 422
    assert client.post(URL, content="{", headers={"Content-Type": "application/json"}).status_code == 422
