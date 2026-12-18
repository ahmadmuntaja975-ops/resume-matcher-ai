import json

import pytest

from matcher.taxonomy.normalizer import TAXONOMY, extract_skills, load_index


@pytest.mark.parametrize(("text", "expected"), [
    ("", []),
    (" \t\n ", []),
    ("Google Sheets & good leadership", []),
    ("React", ["react"]),
    ("chair, paid training, email", []),
    ("Oracle, CSS, Cloud", ["css"]),
    ("cargo, ongoing, Django", ["django"]),
    ("Go / Golang / GO", ["go"]),
    ("R, C, AI", ["ai", "c", "r"]),
    ("C++ / C# / .NET", ["cpp", "csharp", "dotnet"]),
    ("C+++, C##, C#X, XC++, .NETwork", []),
    ("Node.js, nodejs, node js", ["nodejs"]),
    ("NodeXjs, my.node.js, node.js.extra", []),
    ("Python3; python 3; PY", ["python"]),
    ("NodeJS, Vue 3, C++, sklearn", ["cpp", "nodejs", "scikit-learn", "vue"]),
    ("Vue.js ReactJS Next.js", ["nextjs", "react", "vue"]),
    ("Postgres | PostgreSQL | SQL", ["postgresql", "sql"]),
    ("I work with C++. I use .NET.", ["cpp", "dotnet"]),
    ("⭐ PyTorch\nAWS\tK8s", ["aws", "kubernetes", "pytorch"]),
    ("deep   learning and Fast\tAPI", ["deep-learning", "fastapi"]),
    ("CI/CD + GitHub Actions", ["ci-cd", "github-actions"]),
    ("JavaScript Java Script", ["javascript"]),
    ("R_data AI2 _Go 3C caféGo", []),
    ("Google Cloud Platform", ["gcp"]),
    ("Seeking a Python Developer role. Tools include SQL.", ["sql"]),
    ("New graduate. No listed tools yet.", []),
])
def test_mentions(text, expected):
    result = extract_skills(text)
    assert result["canonical_skills"] == expected
    assert list(result["matched_aliases"]) == expected


def test_raw_evidence_preserves_spelling_and_order():
    assert extract_skills("İ: Node.js, NODE  JS, Node.js; Vue3") == {
        "canonical_skills": ["nodejs", "vue"],
        "matched_aliases": {"nodejs": ["Node.js", "NODE  JS"], "vue": ["Vue3"]},
    }


def test_taxonomy_round_trip():
    groups = json.loads(TAXONOMY.read_text())
    assert len(groups) >= 60
    assert len(load_index().aliases) - len(groups) >= 80
    for skill, terms in groups.items():
        for term in terms:
            assert extract_skills(term.upper())["canonical_skills"] == [skill]


def test_ambiguous_alias_rejected(tmp_path):
    path = tmp_path / "broken.json"
    path.write_text('{"first":["A"],"second":["a"]}')
    with pytest.raises(ValueError, match="Ambiguous"):
        load_index(path)


def test_invalid_input():
    with pytest.raises(TypeError):
        extract_skills(None)


def test_all_generated_candidate_skills_are_known():
    for line in (TAXONOMY.parent / "synthetic/candidates.jsonl").read_text().splitlines():
        profile = json.loads(line)
        ids = {load_index().aliases[raw.strip().lower()] for raw in profile["raw_skills"]}
        assert extract_skills(profile["resume_text"])["canonical_skills"] == sorted(ids)
