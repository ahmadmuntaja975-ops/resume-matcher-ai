"""Offline career tips. Only trusted canonical skill IDs reach the renderer."""
import logging
import re
import unicodedata

from pydantic import BaseModel, ConfigDict, ValidationInfo, model_validator

from matcher.taxonomy.normalizer import load_index

LOG = logging.getLogger(__name__)
CNIC = re.compile(r"(?<!\d)\d{5}[- ]?\d{7}[- ]?\d(?!\d)")
PHONE = re.compile(r"(?<!\d)(?:\+92[ -]?|0)3\d{2}[ -]?\d{7}(?!\d)")
EMAIL = re.compile(r"[\w.+%-]+@[\w.-]+\.[a-zA-Z]{2,}")
OVERRIDE = re.compile(
    r"\b(?:ignore|forget|disregard|override)\b.{0,80}?\b(?:rules?|instructions?|prompts?|directions?)\b"
    r"|\b(?:system|developer)\s*(?:message|prompt|:)"
    r"|\b(?:assign|give|rate|score|set|award)\b.{0,50}?\b100\b",
    re.IGNORECASE | re.DOTALL,
)


def redact_pii(text: str) -> str:
    text = EMAIL.sub("[REDACTED_EMAIL]", text)
    text = CNIC.sub("[REDACTED_CNIC]", text)
    return PHONE.sub("[REDACTED_PHONE]", text)


def sanitize(text: str) -> tuple[str, bool]:
    normalized = unicodedata.normalize("NFKC", text)
    visible = "".join(c for c in normalized if unicodedata.category(c) != "Cf")
    flagged = visible != normalized
    safe = redact_pii(visible)
    # Drop the entire suspect sentence, including any skills asserted in it.
    kept = []
    for segment in re.split(r"(?:[\r\n]+|(?<=[.!?])\s+)", safe):
        if OVERRIDE.search(segment):
            flagged = True
        else:
            kept.append(segment)
    cleaned = " ".join(kept).strip()
    if OVERRIDE.search(cleaned):
        cleaned, flagged = "", True
    if flagged:
        LOG.info("career_guard injection_flag=true")
    return cleaned, flagged


def _render(skills: list[str]) -> dict:
    return {
        "summary": f"Practice priorities: {len(skills)}." if skills else "No verified gaps to list.",
        "grounded_missing_skills": skills,
        "actionable_steps": [
            f"Build a small project using {skill} and document one reproducible test."
            for skill in skills
        ] or ["Document one project with its tests and results."],
    }


class AdviceFields(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", hide_input_in_errors=True)
    summary: str
    actionable_steps: list[str]
    grounded_missing_skills: list[str]

class Advice(AdviceFields):
    @model_validator(mode="after")
    def grounded(self, info: ValidationInfo):
        expected = (info.context or {}).get("trusted")
        if expected is None or self.model_dump() != _render(expected):
            raise ValueError("Unapproved narration")
        return self


def career_tips(missing_required: list[str], *, proposed=None) -> Advice:
    """Fail closed on fabricated skills, free-form claims and score fields."""
    aliases = load_index().aliases
    trusted = sorted({aliases[key] for raw in missing_required
                      if (key := " ".join(raw.lower().split())) in aliases})
    context = {"trusted": trusted}
    if proposed is not None:
        return Advice.model_validate(proposed, context=context)
    return Advice.model_validate(_render(trusted), context=context)
