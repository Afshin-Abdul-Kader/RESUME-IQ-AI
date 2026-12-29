import uuid
import time

from backend.services.mock_test_service import (
    generate_mock_test,
    evaluate_written_answers
)
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from pydantic import BaseModel, Field
from backend.services.pdf_service import extract_pdf_text
from backend.services.gemini_service import ask_gemini, gemini_ready
from backend.services.analysis_service import analyse_resume, match_job
from backend.services.interview_service import start_interview, evaluate_answer, build_report
from backend.database import save_resume, save_interview, save_answer

router = APIRouter()
resume_cache = {}
interview_cache = {}
mock_test_cache = {}

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000)
    resume_id: str | None = None
    job_description: str = ""

class MatchRequest(BaseModel):
    resume_id: str
    job_description: str = Field(min_length=30, max_length=15000)

class StartInterviewRequest(BaseModel):
    resume_id: str
    job_description: str = Field(min_length=30, max_length=15000)
    role: str = "Target role"
    question_count: int = Field(default=6, ge=3, le=12)

class AnswerRequest(BaseModel):
    interview_id: str
    answer: str = Field(min_length=1, max_length=10000)

   

class StartMockTestRequest(BaseModel):
    resume_id: str
    difficulty: str = "Medium"


class SubmitMockTestRequest(BaseModel):
    test_id: str
    answers: dict[str, str]

@router.get("/status")
def status():
    return {"gemini_configured": gemini_ready()}

@router.post("/resume/upload")
async def upload_resume(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(400, "Please upload a PDF file.")
    data = await file.read()
    if len(data) > 5 * 1024 * 1024:
        raise HTTPException(413, "PDF must be 5 MB or smaller.")
    if not data.startswith(b"%PDF"):
        raise HTTPException(400, "The uploaded file does not appear to be a valid PDF.")
    try:
        text = extract_pdf_text(data)
    except Exception:
        raise HTTPException(400, "Could not read this PDF. Try another PDF with selectable text.")
    if len(text.strip()) < 80:
        raise HTTPException(400, "Very little text was found. This may be a scanned PDF; OCR is not included in this MVP.")
    rid = str(uuid.uuid4())
    resume_cache[rid] = {"filename": file.filename, "text": text}
    save_resume(rid, file.filename, text)
    return {"resume_id": rid, "filename": file.filename, "characters": len(text),
            "preview": text[:500], "message": "Resume uploaded and text extracted."}

@router.post("/resume/analyse")
async def analyse(resume_id: str = Form(...)):
    item = resume_cache.get(resume_id)
    if not item:
        raise HTTPException(404, "Resume not found. Please upload it again.")
    result = await analyse_resume(item["text"])
    return result

@router.post("/job/match")
async def job_match(req: MatchRequest):
    item = resume_cache.get(req.resume_id)
    if not item:
        raise HTTPException(404, "Resume not found. Please upload it again.")
    return await match_job(item["text"], req.job_description)

@router.post("/chat")
async def chat(req: ChatRequest):
    resume_text = resume_cache.get(req.resume_id, {}).get("text", "") if req.resume_id else ""
    system = ("You are ResumeIQ AI, a practical and supportive career assistant. "
              "Use the supplied resume context when relevant. Be specific, honest, and actionable. "
              "Do not invent candidate experience or guarantee hiring outcomes. "
              "If asked for a score, explain its limitations.")
    context = f"\n\nRESUME CONTEXT:\n{resume_text[:14000]}" if resume_text else ""
    context += f"\n\nJOB DESCRIPTION:\n{req.job_description[:10000]}" if req.job_description else ""
    answer = await ask_gemini(system + context, req.message)
    return {"reply": answer}

@router.post("/interview/start")
async def interview_start(req: StartInterviewRequest):
    item = resume_cache.get(req.resume_id)
    if not item:
        raise HTTPException(404, "Resume not found. Please upload it again.")
    result = await start_interview(item["text"], req.job_description, req.role, req.question_count)
    iid = str(uuid.uuid4())
    interview_cache[iid] = {"resume_id": req.resume_id, "role": req.role,
                            "job_description": req.job_description, "questions": result["questions"],
                            "answers": [], "index": 0}
    save_interview(iid, req.role, req.job_description)
    return {"interview_id": iid, "question": result["questions"][0],
            "total_questions": len(result["questions"])}

@router.post("/interview/answer")
async def interview_answer(req: AnswerRequest):
    session = interview_cache.get(req.interview_id)
    if not session:
        raise HTTPException(404, "Interview session not found.")
    if session["index"] >= len(session["questions"]):
        raise HTTPException(400, "This interview is already complete.")
    question = session["questions"][session["index"]]
    resume = resume_cache.get(session["resume_id"], {}).get("text", "")
    evaluation = await evaluate_answer(question, req.answer, session["role"],
                                       session["job_description"], resume)
    session["answers"].append({"question": question, "answer": req.answer, "evaluation": evaluation})
    save_answer(req.interview_id, question, req.answer, evaluation)
    session["index"] += 1
    done = session["index"] >= len(session["questions"])
    next_question = None if done else session["questions"][session["index"]]
    return {"evaluation": evaluation, "done": done, "next_question": next_question,
            "progress": session["index"], "total": len(session["questions"])}

@router.get("/interview/{interview_id}/report")
async def interview_report(interview_id: str):
    session = interview_cache.get(interview_id)
    if not session:
        raise HTTPException(404, "Interview session not found.")
    if session["index"] < len(session["questions"]):
        raise HTTPException(400, "Complete all interview questions before viewing the report.")
    return await build_report(session["answers"], session["role"])


@router.post("/mock-test/start")
async def start_mock_test(req: StartMockTestRequest):
    item = resume_cache.get(req.resume_id)

    if not item:
        raise HTTPException(404, "Please upload your resume again.")

    if not gemini_ready():
        raise HTTPException(503, "Gemini API is not configured.")

    difficulty = req.difficulty.capitalize()
    durations = {"Easy": 45, "Medium": 60, "Hard": 75}

    if difficulty not in durations:
        raise HTTPException(400, "Invalid difficulty.")

    try:
        questions = await generate_mock_test(item["text"], difficulty)
    except Exception as exc:
        raise HTTPException(502, f"Question generation failed: {exc}")

    test_id = str(uuid.uuid4())

    mock_test_cache[test_id] = {
        "resume_id": req.resume_id,
        "difficulty": difficulty,
        "questions": questions,
        "started_at": time.time(),
        "duration_seconds": durations[difficulty] * 60,
        "submitted": False
    }

    public_questions = []

    for q in questions:
        public_questions.append({
            key: value for key, value in q.items()
            if key not in ("correct_answer", "explanation")
        })

    return {
        "test_id": test_id,
        "difficulty": difficulty,
        "duration_minutes": durations[difficulty],
        "total_questions": 30,
        "questions": public_questions
    }


@router.post("/mock-test/submit")
async def submit_mock_test(req: SubmitMockTestRequest):
    session = mock_test_cache.get(req.test_id)

    if not session:
        raise HTTPException(404, "Test session not found.")

    if session["submitted"]:
        raise HTTPException(400, "Test already submitted.")

    timed_out = (
        time.time() - session["started_at"]
        > session["duration_seconds"]
    )

    answers = {} if timed_out else req.answers

    questions = session["questions"]

    try:
        written_results = await evaluate_written_answers(
            questions, answers
        )
    except Exception as exc:
        raise HTTPException(502, f"Evaluation failed: {exc}")

    total_score = 0.0
    mcq_correct = 0
    results = []

    for q in questions:
        qid = q["id"]
        answer = str(answers.get(str(qid), "")).strip()

        if q["type"] == "mcq":
            correct = answer == str(q["correct_answer"]).strip()
            score = 1.0 if correct else 0.0

            if correct:
                mcq_correct += 1

            feedback = q.get("explanation", "")
        else:
            evaluation = written_results.get(qid, {})
            score = evaluation.get("score", 0.0)
            feedback = evaluation.get("feedback", "")

        total_score += score

        results.append({
            "id": qid,
            "type": q["type"],
            "question": q["question"],
            "your_answer": answer,
            "score": round(score * 100, 1),
            "feedback": feedback
        })

    session["submitted"] = True

    return {
        "test_id": req.test_id,
        "difficulty": session["difficulty"],
        "total_questions": 30,
        "mcq_correct": mcq_correct,
        "score": round(total_score / 30 * 100, 2),
        "timed_out": timed_out,
        "results": results
    }
