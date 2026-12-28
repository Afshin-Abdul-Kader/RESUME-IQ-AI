from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from backend.routes import api
from backend.database import init_db

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"

init_db()

app = FastAPI(title="ResumeIQ AI", version="1.0.0",
              description="Conversational resume intelligence and mock interview assistant")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_credentials=True,
    allow_methods=["*"], allow_headers=["*"]
)
app.include_router(api.router, prefix="/api")
app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")

@app.get("/health")
def health():
    return {"status": "ok", "app": "ResumeIQ AI"}
