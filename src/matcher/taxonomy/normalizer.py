"""Extract explicit skill mentions without changing the original evidence."""
import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import TypedDict

TAXONOMY = Path(__file__).resolve().parents[3] / "data" / "taxonomy.json"


class Extraction(TypedDict):
    canonical_skills: list[str]
    matched_aliases: dict[str, list[str]]


@dataclass(frozen=True)
class SkillIndex:
    aliases: dict[str, str]
    pattern: re.Pattern[str]


def _key(term: str) -> str:
    return " ".join(term.lower().split())


@lru_cache(maxsize=1)
def load_index(path: Path = TAXONOMY) -> SkillIndex:
    groups = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(groups, dict) or not groups:
        raise ValueError("Expected a nonempty skill dictionary")
    aliases: dict[str, str] = {}
    for skill, variants in groups.items():
        if not skill.strip() or not isinstance(variants, list) or not variants:
            raise ValueError(f"Invalid entry for {skill!r}")
        for term in variants:
            if not isinstance(term, str) or not (key := _key(term)):
                raise ValueError(f"Empty or invalid alias for {skill}")
            if aliases.setdefault(key, skill) != skill:
                raise ValueError(f"Ambiguous alias {term!r}")
    # Match longer phrases first. Escape punctuation and allow horizontal spaces.
    terms = sorted(aliases, key=lambda term: (-len(term), term))
    body = "|".join(re.escape(t).replace(r"\ ", r"[ \t]+") for t in terms)
    # A trailing sentence period is fine, but not a dotted suffix like .js.
    pattern = re.compile(r"(?<![\w+#.])(?:" + body + r")(?![\w+#]|\.\w)")
    return SkillIndex(aliases, pattern)


def extract_skills(text: str) -> Extraction:
    """Return sorted IDs and distinct original spellings in encounter order."""
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    index = load_index()
    found: dict[str, dict[str, None]] = {}
    # Lowercase ASCII only so offsets remain valid even beside Unicode text.
    normalized = text.translate(_LOWER)
    # A requested job title in the generator is not proof of experience.
    normalized = re.sub(r"\bseeking (?:a|an) [^.!?\n]{1,80} role\b",
                        lambda m: " " * len(m.group()), normalized)
    for match in index.pattern.finditer(normalized):
        skill = index.aliases[_key(match.group())]
        raw = text[match.start():match.end()]
        found.setdefault(skill, {})[raw] = None
    skills = sorted(found)
    return {"canonical_skills": skills,
            "matched_aliases": {skill: list(found[skill]) for skill in skills}}


_LOWER = str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz")
