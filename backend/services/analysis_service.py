from backend.services.gemini_service import ask_json

async def analyse_resume(text):
    fallback = {
        "summary": "Analysis unavailable until Gemini is configured.",
        "strengths": [], "weaknesses": [], "technical_skills": [],
        "soft_skills": [], "education": [], "projects": [],
        "ats_score": 0, "score_breakdown": {
            "structure": 0, "keyword_readability": 0, "section_completeness": 0
        },
        "ats_note": "This is an illustrative heuristic, not a result from a commercial ATS."
    }
    prompt = f"""Analyse this resume. Return JSON with keys summary (string), strengths (array),
weaknesses (array), technical_skills (array), soft_skills (array), education (array),
projects (array), ats_score (integer 0-100), score_breakdown (object with structure,
keyword_readability, section_completeness integers 0-100), ats_note (string).
Score only visible resume quality/readability and completeness; do not claim a real ATS result.
RESUME:\n{text[:18000]}"""
    return await ask_json("You are a careful resume analyst. Do not invent facts.", prompt, fallback)

async def match_job(text, jd):
    fallback = {"match_score": 0, "matching_skills": [], "missing_or_unclear_skills": [],
                "relevant_evidence": [], "recommendations": [],
                "note": "Configure Gemini to generate a job match report."}
    prompt = f"""Compare resume with job description. Return JSON keys: match_score (0-100),
matching_skills (array), missing_or_unclear_skills (array), relevant_evidence (array),
recommendations (array), note (string). Distinguish skills explicitly evidenced from inferred ones.
RESUME:\n{text[:14000]}\nJOB DESCRIPTION:\n{jd[:10000]}"""
    return await ask_json("You are a precise job-description matching assistant.", prompt, fallback)
