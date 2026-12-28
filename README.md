# ResumeIQ AI — V1.0

A dark-themed conversational career assistant with PDF resume extraction, Gemini-powered resume analysis and job matching, and a personalized text mock interview.

## Requirements
- Windows 10/11
- Python 3.12 recommended (Python 3.10+ may work)
- A Gemini API key from Google AI Studio
- Internet connection for Gemini requests

## Run on Windows
1. Extract the ZIP.
2. Open the extracted `ResumeIQ-AI` folder.
3. Double-click `run.bat`.
4. On first run, dependencies are installed and `.env` is created/opened.
5. Add your key after `GEMINI_API_KEY=` and save `.env`.
6. Run `run.bat` again.
7. Open http://127.0.0.1:8000

## Manual setup
```powershell
py -3.12 -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```
Edit `.env`, then:
```powershell
uvicorn backend.main:app --reload
```

## Features
- PDF upload, file-size/type validation and text extraction with PyMuPDF.
- Gemini-powered resume analysis, strengths/weaknesses and estimated ATS-style score.
- Job-description matching with matching and missing/unclear skills.
- Chat assistant grounded in the uploaded resume and pasted job description.
- Personalized text mock interview with per-answer feedback and final performance report.
- SQLite persistence for uploaded resume text and interview answer records.

## Important limitations
- Scanned/image-only PDFs are not OCR'd in this MVP.
- ATS score is an AI-generated estimate, not a result from a commercial ATS.
- Interview feedback is practice feedback, not a validated hiring assessment.
- The app deliberately does **not** calculate a probability of getting hired from a mock interview. A single simulated interview cannot support a reliable hiring probability.
- Current MVP stores uploaded resume text and interview records in a local SQLite database. Delete `resumeiq.db` if you want to remove local stored records.
- This is a local development MVP, not production-hardened. Before public deployment add authentication, per-user data isolation, rate limiting, CSRF protections, secure file lifecycle/deletion, logging controls and restricted CORS origins.

## API
- `GET /health`
- `GET /api/status`
- `POST /api/resume/upload`
- `POST /api/resume/analyse` (multipart field `resume_id`)
- `POST /api/job/match`
- `POST /api/chat`
- `POST /api/interview/start`
- `POST /api/interview/answer`
- `GET /api/interview/{interview_id}/report`
