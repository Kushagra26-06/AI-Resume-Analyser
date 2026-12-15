def compute_overall_score(
    keyword_score: float,
    semantic_score: float,
    skill_coverage: float,
) -> dict:
    """Phase 6: Compute weighted overall compatibility score and fit verdict."""
    overall = round(
        0.35 * keyword_score + 0.35 * semantic_score + 0.30 * skill_coverage,
        1,
    )
    overall = max(0.0, min(100.0, overall))

    if overall >= 75:
        verdict = "Strong Match"
    elif overall >= 55:
        verdict = "Good Fit"
    elif overall >= 35:
        verdict = "Moderate Fit"
    else:
        verdict = "Needs Improvement"

    return {
        "overall_score": overall,
        "verdict": verdict,
    }
