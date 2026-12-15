import json
import os
import httpx


def _fallback_recommendations(missing_skills: list[str], keyword_score: float) -> dict:
    recs = []
    if missing_skills:
        top_missing = ", ".join(missing_skills[:5])
        recs.append(f"Add hands-on projects or experience demonstrating: {top_missing}.")
    if keyword_score < 60:
        recs.append("Mirror key terminology and action verbs from the job description in your bullet points.")
    recs.append("Quantify your achievements with metrics (e.g., latency reduced by 30%, served 10k+ users).")
    recs.append("Tailor your professional summary at the top of the resume to match the target role.")

    return {
        "llm_used": False,
        "model": "local-fallback",
        "summary": "Analysis completed using local NLP & semantic matching. Add GEMINI_API_KEY in .env for AI-powered deep review.",
        "experience_gaps": [f"Missing or under-emphasized skill: {s}" for s in missing_skills[:4]],
        "recommendations": recs,
    }


async def generate_llm_insights(
    resume_text: str,
    jd_text: str,
    matched_skills: list[str],
    missing_skills: list[str],
    keyword_score: float,
) -> dict:
    """Phase 5: Call Gemini API for deep semantic gap analysis and personalized recommendations."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return _fallback_recommendations(missing_skills, keyword_score)

    prompt = (
        "You are an expert technical recruiter and career coach. "
        "Compare the following Resume and Job Description. "
        "Return ONLY valid JSON with keys: "
        '"summary" (2-sentence assessment), '
        '"experience_gaps" (list of 2-5 concise strings), '
        '"recommendations" (list of 3-5 actionable, personalized improvement tips).\n\n'
        f"Matched Skills: {', '.join(matched_skills) or 'None'}\n"
        f"Missing Skills: {', '.join(missing_skills) or 'None'}\n\n"
        f"--- JOB DESCRIPTION ---\n{jd_text[:4000]}\n\n"
        f"--- RESUME ---\n{resume_text[:6000]}"
    )

    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent?key={api_key}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseMimeType": "application/json",
            "temperature": 0.3,
        },
    }

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(url, json=payload)
            resp.raise_for_status()
            data = resp.json()
            raw_text = data["candidates"][0]["content"]["parts"][0]["text"]
            parsed = json.loads(raw_text)
            return {
                "llm_used": True,
                "model": "gemini-3.5-flash-lite",
                "summary": parsed.get("summary", ""),
                "experience_gaps": parsed.get("experience_gaps", []),
                "recommendations": parsed.get("recommendations", []),
            }
    except Exception:
        return _fallback_recommendations(missing_skills, keyword_score)
