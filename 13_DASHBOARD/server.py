#!/usr/bin/env python3
"""
server.py — GELOTOLOGY LAB 최소 기능 연구 대시보드 (FastAPI + SQLite 실측 데이터 연동)
"""
import json
import sqlite3
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
import uvicorn

ROOT_DIR = Path(__file__).resolve().parent.parent
DB_PATH = ROOT_DIR / "12_DATABASE" / "gelotology.sqlite"
INDEX_HTML = Path(__file__).resolve().parent / "index.html"

app = FastAPI(title="GELOTOLOGY LAB Dashboard", version="1.0.0")


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


class IdeaInput(BaseModel):
    raw_text: str
    core_question: str = ""
    division_id: str | None = None


@app.get("/", response_class=HTMLResponse)
def read_index():
    return INDEX_HTML.read_text(encoding="utf-8")


@app.get("/api/overview")
def get_overview():
    conn = get_conn()
    stats = {
        "divisions": conn.execute("SELECT COUNT(*) FROM research_divisions").fetchone()[0],
        "fields": conn.execute("SELECT COUNT(*) FROM research_fields").fetchone()[0],
        "cases": conn.execute("SELECT COUNT(*) FROM cases").fetchone()[0],
        "uhn_analyses": conn.execute("SELECT COUNT(*) FROM uhn_analyses").fetchone()[0],
        "sources": conn.execute("SELECT COUNT(*) FROM sources").fetchone()[0],
        "concepts": conn.execute("SELECT COUNT(*) FROM concepts").fetchone()[0],
        "hypotheses": conn.execute("SELECT COUNT(*) FROM hypotheses").fetchone()[0],
        "counter_examples": conn.execute("SELECT COUNT(*) FROM counter_examples").fetchone()[0],
        "ideas": conn.execute("SELECT COUNT(*) FROM ideas").fetchone()[0],
        "search_logs": conn.execute("SELECT COUNT(*) FROM search_logs").fetchone()[0],
    }
    divisions = [dict(r) for r in conn.execute("SELECT * FROM research_divisions ORDER BY division_id").fetchall()]
    fields = [dict(r) for r in conn.execute("SELECT * FROM research_fields ORDER BY field_id").fetchall()]
    conn.close()
    return {"stats": stats, "divisions": divisions, "fields": fields}


@app.get("/api/cases")
def get_cases(q: str = ""):
    conn = get_conn()
    if q.strip():
        like = f"%{q.strip()}%"
        rows = conn.execute(
            """SELECT c.*, s.title AS source_title, s.doi AS source_doi, s.access_scope
               FROM cases c LEFT JOIN sources s ON c.source_id = s.source_id
               WHERE c.title LIKE ? OR c.summary LIKE ? OR c.case_id LIKE ?
               ORDER BY c.case_id""",
            (like, like, like),
        ).fetchall()
    else:
        rows = conn.execute(
            """SELECT c.*, s.title AS source_title, s.doi AS source_doi, s.access_scope
               FROM cases c LEFT JOIN sources s ON c.source_id = s.source_id
               ORDER BY c.case_id"""
        ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


@app.get("/api/cases/{case_id}")
def get_case_detail(case_id: str):
    conn = get_conn()
    case = conn.execute("SELECT * FROM cases WHERE case_id = ?", (case_id,)).fetchone()
    if not case:
        conn.close()
        raise HTTPException(status_code=404, detail="Case not found")
    stimulus = conn.execute("SELECT * FROM case_stimuli WHERE case_id = ?", (case_id,)).fetchone()
    context = conn.execute("SELECT * FROM case_contexts WHERE case_id = ?", (case_id,)).fetchone()
    response = conn.execute("SELECT * FROM case_responses WHERE case_id = ?", (case_id,)).fetchone()
    uhn = conn.execute("SELECT * FROM uhn_analyses WHERE case_id = ?", (case_id,)).fetchone()
    source = conn.execute("SELECT * FROM sources WHERE source_id = ?", (case["source_id"],)).fetchone() if case["source_id"] else None
    patterns = conn.execute(
        "SELECT p.* FROM patterns p JOIN case_patterns cp ON p.pattern_id = cp.pattern_id WHERE cp.case_id = ?",
        (case_id,),
    ).fetchall()
    fields = conn.execute(
        "SELECT f.* FROM research_fields f JOIN case_fields cf ON f.field_id = cf.field_id WHERE cf.case_id = ?",
        (case_id,),
    ).fetchall()
    conn.close()
    uhn_dict = dict(uhn) if uhn else None
    if uhn_dict and uhn_dict.get("axes_json"):
        uhn_dict["axes"] = json.loads(uhn_dict["axes_json"])
    return {
        "case": dict(case),
        "stimulus": dict(stimulus) if stimulus else None,
        "context": dict(context) if context else None,
        "response": dict(response) if response else None,
        "uhn": uhn_dict,
        "source": dict(source) if source else None,
        "patterns": [dict(p) for p in patterns],
        "fields": [dict(f) for f in fields],
    }


@app.get("/api/library")
def get_library():
    conn = get_conn()
    sources = [dict(r) for r in conn.execute("SELECT * FROM sources ORDER BY source_id").fetchall()]
    concepts = [dict(r) for r in conn.execute("SELECT * FROM concepts ORDER BY concept_id").fetchall()]
    conn.close()
    return {"sources": sources, "concepts": concepts}


@app.get("/api/patterns")
def get_patterns():
    conn = get_conn()
    patterns = [dict(r) for r in conn.execute("SELECT * FROM patterns ORDER BY pattern_id").fetchall()]
    theories = [dict(r) for r in conn.execute("SELECT * FROM theories ORDER BY theory_id").fetchall()]
    counters = [dict(r) for r in conn.execute("SELECT * FROM counter_examples ORDER BY counter_id").fetchall()]
    conn.close()
    return {"patterns": patterns, "theories": theories, "counter_examples": counters}


@app.get("/api/hypotheses")
def get_hypotheses():
    conn = get_conn()
    hyps = [dict(r) for r in conn.execute("SELECT * FROM hypotheses ORDER BY hypothesis_id").fetchall()]
    conn.close()
    return hyps


@app.get("/api/ideas")
def get_ideas():
    conn = get_conn()
    ideas = [dict(r) for r in conn.execute("SELECT * FROM ideas ORDER BY registered_at DESC").fetchall()]
    conn.close()
    return ideas


@app.post("/api/ideas")
def create_idea(payload: IdeaInput):
    if not payload.raw_text.strip():
        raise HTTPException(status_code=400, detail="raw_text required")
    conn = get_conn()
    idea_id = f"IDEA-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
    conn.execute(
        "INSERT INTO ideas (idea_id, raw_text, core_question, division_id, status) VALUES (?, ?, ?, ?, 'unreviewed')",
        (idea_id, payload.raw_text.strip(), payload.core_question.strip(), payload.division_id or None),
    )
    conn.commit()
    conn.close()
    return {"idea_id": idea_id, "status": "saved"}


@app.get("/api/academy")
def get_academy():
    cur_dir = ROOT_DIR / "09_PERSONAL_ACADEMY" / "일별교재"
    exam_dir = ROOT_DIR / "09_PERSONAL_ACADEMY" / "구술시험"
    cur_files = sorted(cur_dir.glob("*.md"))
    exam_files = sorted(exam_dir.glob("*.md"))
    return {
        "curriculum": "\n\n---\n\n".join(f.read_text(encoding="utf-8") for f in cur_files),
        "oral_exam": "\n\n---\n\n".join(f.read_text(encoding="utf-8") for f in exam_files),
    }


@app.get("/api/control")
def get_control():
    conn = get_conn()
    logs = [dict(r) for r in conn.execute("SELECT * FROM search_logs ORDER BY searched_at DESC LIMIT 20").fetchall()]
    conn.close()
    state_path = ROOT_DIR / "00_CONTROL" / "현재연구상태.md"
    return {
        "search_logs": logs,
        "current_state": state_path.read_text(encoding="utf-8") if state_path.exists() else "",
    }


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8765)
