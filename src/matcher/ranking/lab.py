def compute_explainable_match(candidate_skills, required_skills, preferred_skills):
    def clean(items):
        return {str(s).strip().lower() for s in items} - {""}

    have = clean(candidate_skills)
    req = clean(required_skills)
    pref = clean(preferred_skills)
    matched = have & req
    req_ratio = len(matched) / len(req) if req else 1.0
    pref_ratio = len(have & pref) / len(pref) if pref else 1.0
    return {
        "score": round(75.0 * req_ratio + 25.0 * pref_ratio, 1),
        "matched_required": sorted(matched),
        "missing_required": sorted(req - have),
    }
