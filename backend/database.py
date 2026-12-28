import sqlite3
from pathlib import Path
DB_PATH = Path(__file__).resolve().parent.parent / "resumeiq.db"

def connect():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with connect() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS resumes (
            id TEXT PRIMARY KEY, filename TEXT, extracted_text TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
        con.execute("""CREATE TABLE IF NOT EXISTS interviews (
            id TEXT PRIMARY KEY, role TEXT, job_description TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
        con.execute("""CREATE TABLE IF NOT EXISTS answers (
            id INTEGER PRIMARY KEY AUTOINCREMENT, interview_id TEXT, question TEXT,
            answer TEXT, evaluation_json TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")

def save_resume(rid, filename, text):
    with connect() as con:
        con.execute("INSERT INTO resumes(id,filename,extracted_text) VALUES(?,?,?)", (rid,filename,text))

def save_interview(iid, role, jd):
    with connect() as con:
        con.execute("INSERT INTO interviews(id,role,job_description) VALUES(?,?,?)", (iid,role,jd))

def save_answer(iid, question, answer, evaluation):
    import json
    with connect() as con:
        con.execute("INSERT INTO answers(interview_id,question,answer,evaluation_json) VALUES(?,?,?,?)",
                    (iid,question,answer,json.dumps(evaluation)))
