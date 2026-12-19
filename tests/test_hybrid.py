import json

import pytest

from matcher.ranking.hybrid_matcher import HybridMatcher, ROOT
from matcher.ranking.lab import compute_explainable_match as lab


@pytest.fixture(scope="module")
def model():
    return HybridMatcher()


def test_guardrail(model):
    result = model.match("python " * 100, 4, "python", ["python", "aws", "spark"], [])
    assert result["uncapped_score"] > 55
    assert result["cap_applied"] and result["score"] == 55
    assert result["missing_required"] == ["aws", "spark"]


def test_threshold_is_strict(model):
    result = model.match("Python", 1, "Python", ["Python", "SQL"], [])
    assert result["score"] > 55 and not result["cap_applied"]


@pytest.mark.parametrize("text", ["", "Python", "SQL AWS", "sklearn, PY", "Python " * 500])
def test_deterministic_bounds(model, text):
    args = (text, 1, "Data", ["Python", "SQL"], ["AWS"], 2)
    result = model.match(*args)
    assert result == model.match(*args)
    assert 0 <= result["score"] <= 100
    for name, points in result["score_breakdown"].items():
        assert 0 <= points <= round(100 * model.weights[name], 4)
    assert result["score_breakdown"]["experience"] == 5
    assert result["uncapped_score"] == pytest.approx(sum(result["score_breakdown"].values()), abs=.006)


def test_duplicate_alias(model):
    r = model.match("Node.js", 0, "Web", ["NODEJS", "node js"], ["nodejs", "vue"])
    assert r["matched_required"] == ["nodejs"] and not r["missing_required"]
    assert r["score_breakdown"]["preferred"] == 0


def test_invalid_weights(tmp_path):
    cfg = json.loads((ROOT / "config/ranking.json").read_text())
    cfg["weights"]["text"] = 2
    path = tmp_path / "weights.json"
    path.write_text(json.dumps(cfg))
    with pytest.raises(ValueError):
        HybridMatcher(path)


def test_lab():
    assert lab([" Python ", "SQL", "FastAPI"], ["python", "sql", "Docker", "Pytest"],
               ["FastAPI", "Redis"]) == dict(score=50, matched_required=["python","sql"],
                                             missing_required=["docker","pytest"])
    assert lab([], [], [])["score"] == 100
    assert lab([" PY ", "py", ""], ["py", "Py"], ["x"])["score"] == 75
    assert lab([], ["a"], [])["score"] == 25
