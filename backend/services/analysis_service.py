from backend.services.gemini_service import ask_json


async def analyse_resume(text: str) -> dict:
    """
    Analyse resume content and generate a structured candidate profile
    with strengths, weaknesses and actionable improvement suggestions.
    """

    fallback = {
        "candidate_profile": {
            "name": "",
            "education": [],
            "technical_skills": [],
            "soft_skills": [],
            "projects": [],
            "experience": [],
            "certifications": [],
            "achievements": []
        },
        "resume_feedback": {
            "summary": "Resume analysis is currently unavailable.",
            "strengths": [],
            "weaknesses": [],
            "improvements": [],
            "improved_professional_summary": ""
        }
    }

    prompt = f"""
Analyse the following resume carefully.

Return ONLY valid JSON using this exact structure:

{{
    "candidate_profile": {{
        "name": "Candidate name",
        "education": [],
        "technical_skills": [],
        "soft_skills": [],
        "projects": [],
        "experience": [],
        "certifications": [],
        "achievements": []
    }},
    "resume_feedback": {{
        "summary": "Overall resume summary",
        "strengths": [],
        "weaknesses": [],
        "improvements": [],
        "improved_professional_summary": "Improved professional summary"
    }}
}}

ANALYSIS RULES:

1. Extract information only when it is supported by the resume.
2. Never invent education, skills, experience, achievements or certifications.
3. If information is missing, return an empty string or empty array.
4. Identify genuine strengths in the resume.
5. Identify weak, unclear or incomplete sections.
6. Give specific and actionable improvement suggestions.
7. Rewrite the professional summary using only information supported by the resume.
8. Keep the feedback constructive, clear and professional.
9. Do not calculate or return any ATS score or numerical resume rating.
10. Do not assume that a skill is mastered merely because it appears in a project description.

RESUME CONTENT:

{text[:18000]}
"""

    return await ask_json(
        "You are ResumeIQ AI, an expert resume analyst. "
        "Be accurate, evidence-based and never invent candidate information.",
        prompt,
        fallback
    )


async def match_job(text: str, jd: str) -> dict:
    """
    Compare resume content against a job description and provide
    evidence-based skill matching and improvement recommendations.
    """

    fallback = {
        "matching_skills": [],
        "missing_or_unclear_skills": [],
        "relevant_evidence": [],
        "recommendations": [],
        "summary": "Job matching is currently unavailable."
    }

    prompt = f"""
Compare the candidate's resume against the provided job description.

Return ONLY valid JSON using this exact structure:

{{
    "matching_skills": [],
    "missing_or_unclear_skills": [],
    "relevant_evidence": [],
    "recommendations": [],
    "summary": "Overall explanation of the candidate's alignment with the role"
}}

RULES:

1. Identify skills explicitly supported by the resume that match the job description.
2. Identify required skills that are missing or not clearly demonstrated.
3. Include relevant projects and experience as evidence.
4. Recommend practical ways to improve the resume for this role.
5. Never invent candidate experience or qualifications.
6. Distinguish between a skill being mentioned and being demonstrated.
7. Do not calculate ATS scores, percentages or numerical suitability ratings.

RESUME:

{text[:14000]}

JOB DESCRIPTION:

{jd[:10000]}
"""

    return await ask_json(
        "You are ResumeIQ AI, an expert job-description matching assistant. "
        "Compare evidence carefully and avoid unsupported assumptions.",
        prompt,
        fallback
    )