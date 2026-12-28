from backend.services.gemini_service import ask_json

async def start_interview(resume, jd, role, count):
    fallback = {"questions": [
        "Please introduce yourself and explain why this role interests you.",
        "Which project best demonstrates your suitability for this role? Explain your contribution.",
        "Describe a technical challenge you faced and how you solved it."
    ]}
    prompt = f"""Create {count} concise, realistic interview questions for role: {role}.
Use this resume and job description. Mix technical, project, problem-solving and behavioural
questions. Questions must be answerable by a candidate at the apparent experience level.
Return JSON: {{ "questions": ["..."] }}.
RESUME:\n{resume[:12000]}\nJOB:\n{jd[:8000]}"""
    data = await ask_json("You are an experienced interviewer.", prompt, fallback)
    questions = data.get("questions", fallback["questions"]) if isinstance(data, dict) else fallback["questions"]
    questions = [str(q) for q in questions][:count]
    return {"questions": questions or fallback["questions"]}

async def evaluate_answer(question, answer, role, jd, resume):
    fallback = {"score": 0, "technical_accuracy": 0, "clarity": 0, "job_relevance": 0,
                "strengths": ["Evaluation unavailable until Gemini is configured."],
                "improvements": ["Configure Gemini and retry."], "feedback": "No AI evaluation available."}
    prompt = f"""Evaluate this interview answer fairly. Return JSON keys: score (0-100),
technical_accuracy (0-10), clarity (0-10), job_relevance (0-10), strengths (array),
improvements (array), feedback (string). Judge only this answer, not resume formatting.
Do not reward confident wording without substance. Avoid penalizing concise correct answers.
ROLE: {role}\nQUESTION: {question}\nANSWER: {answer}\nJOB DESCRIPTION:\n{jd[:5000]}\nRESUME CONTEXT:\n{resume[:5000]}"""
    return await ask_json("You are a fair, constructive mock interviewer.", prompt, fallback)

async def build_report(answers, role):
    scores = [max(0, min(100, int(a["evaluation"].get("score", 0)))) for a in answers]
    avg = round(sum(scores) / len(scores)) if scores else 0
    fallback = {"overall_score": avg, "strengths": [], "improvement_areas": [],
                "summary": "Interview completed. Review the feedback for next steps."}
    prompt = f"""Summarize this mock interview for role {role}. Return JSON keys:
overall_score (integer 0-100), strengths (array), improvement_areas (array), summary (string).
Use the average answer score as overall_score: {avg}. Feedback data: {answers}"""
    report = await ask_json("You are an interview coach. Be evidence-based.", prompt, fallback)
    report["overall_score"] = avg
    report["readiness_band"] = ("Strong" if avg >= 80 else "Developing" if avg >= 60 else "Needs practice")
    report["success_likelihood"] = None
    report["success_likelihood_note"] = (
        "Not calculated: a mock interview score cannot establish a reliable probability of getting hired. "
        "This report measures performance in this simulated interview only."
    )
    report["answer_scores"] = scores
    return report
