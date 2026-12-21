"""Stateless API for scoring one candidate against one job."""
from contextlib import asynccontextmanager
from time import perf_counter
from typing import Annotated
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator, model_validator

from matcher.ranking.hybrid_matcher import HybridMatcher
from matcher.taxonomy.normalizer import load_index
from matcher.safety.guardrails import AdviceFields, career_tips, sanitize

Skill = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Years = Annotated[float, Field(ge=0, le=100, allow_inf_nan=False)]


class MatchRequest(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    candidate_resume: str = Field(min_length=1, max_length=50_000)
    candidate_years_exp: Years
    job_title: str = Field(min_length=1, max_length=200)
    required_skills: list[Skill] = Field(max_length=100)
    preferred_skills: list[Skill] = Field(max_length=100)
    minimum_years: Years = 0.0
    description: str = Field(default="", max_length=50_000)

    @field_validator("candidate_resume", "job_title")
    @classmethod
    def reject_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Blank input")
        return value

    @model_validator(mode="after")
    def limits(self):
        if len(self.required_skills) + len(self.preferred_skills) > 100:
            raise ValueError("Maximum 100 skills combined")
        if any(len(t.encode("utf8")) > 50_000 for t in (self.candidate_resume, self.description)):
            raise ValueError("Maximum 50000 UTF-8 bytes per text")
        return self


class MatchResponse(BaseModel):
    score: float = Field(ge=0, le=100)
    matched_required: list[str]
    missing_required: list[str]
    matched_preferred: list[str]
    model_version: str
    score_breakdown: dict[str, float]
    uncapped_score: float
    cap_applied: bool
    upskilling_tip: str
    latency_ms: float = Field(ge=0)
    request_id: str
    advice: AdviceFields
    injection_flag: bool


@asynccontextmanager
async def lifespan(app: FastAPI):
    load_index()
    app.state.matcher = HybridMatcher()
    yield
    del app.state.matcher


app = FastAPI(title="Resume Matcher AI", version="1.0.0", lifespan=lifespan)


@app.exception_handler(RequestValidationError)
async def invalid_request(request: Request, exc: RequestValidationError):
    # Do not send resume text back in validation errors.
    return JSONResponse(status_code=422, content={"detail": [
        {"loc": e["loc"], "type": e["type"], "msg": e["msg"]} for e in exc.errors()
    ]})


@app.get("/healthz")
def health(request: Request):
    return {"status": "ok", "model_version": request.app.state.matcher.version}


@app.post("/api/v1/match", response_model=MatchResponse)
def match(payload: MatchRequest, request: Request):
    """Score evidence of a match. Latency covers scoring only."""
    start = perf_counter()
    inputs = payload.model_dump()
    flagged = False
    for field in ("candidate_resume", "job_title", "description"):
        inputs[field], detected = sanitize(inputs[field])
        flagged |= detected
    for field in ("required_skills", "preferred_skills"):
        for term in inputs[field]:
            cleaned, detected = sanitize(term)
            if detected or not cleaned or "[REDACTED_" in cleaned:
                raise HTTPException(status_code=422, detail="Invalid skill term")
    result = request.app.state.matcher.match(**inputs)
    advice = career_tips(result["missing_required"])
    result["upskilling_tip"] = advice.actionable_steps[0]
    return MatchResponse(**result, advice=advice, injection_flag=flagged,
                         latency_ms=round((perf_counter() - start) * 1000, 3),
                         request_id="req_" + uuid4().hex)
