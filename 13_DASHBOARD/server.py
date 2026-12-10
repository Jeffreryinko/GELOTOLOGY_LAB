#!/usr/bin/env python3
"""
server.py — GELOTOLOGY LAB V4.0 연구 대시보드 (전체 DB + 전문 분석 + 출판물 + 실험 + 650슬롯 + 작업 대기열 실시간 연동)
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

V5_HTML = Path(__file__).resolve().parent / "v5_platform.html"
BUNDLE_JSON = ROOT_DIR / "docs" / "data" / "bundle.json"

app = FastAPI(title="GELOTOLOGY LAB V5.0 Platform", version="5.0.0")


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


class IdeaInput(BaseModel):
    raw_text: str
    core_question: str = ""
    division_id: str | None = None


@app.get("/", response_class=HTMLResponse)
def read_v5_home():
    return V5_HTML.read_text(encoding="utf-8")


@app.get("/admin.html", response_class=HTMLResponse)
def read_admin():
    return INDEX_HTML.read_text(encoding="utf-8").replace(
        '<span class="badge EVIDENCE_EXTRACTED">SQLite 실측 연동 · 전문/원자료/문헌/출판 전체 열람</span>',
        '<a href="/" class="btn" style="text-decoration:none">📖 독서 모드로 돌아가기</a>'
    )


@app.get("/data/bundle.json")
def read_bundle():
    if not BUNDLE_JSON.exists():
        raise HTTPException(status_code=404, detail="bundle.json not found")
    return json.loads(BUNDLE_JSON.read_text(encoding="utf-8"))


@app.get("/api/overview")
def get_overview():
    conn = get_conn()
    stats = {
        "divisions": conn.execute("SELECT COUNT(*) FROM research_divisions").fetchone()[0],
        "fields": conn.execute("SELECT COUNT(*) FROM research_fields").fetchone()[0],
        "cases_total": conn.execute("SELECT COUNT(*) FROM cases").fetchone()[0],
        "cases_empirical": conn.execute("SELECT COUNT(*) FROM cases WHERE epistemic_type IN ('A','B','C','D','E','F')").fetchone()[0],
        "cases_general_g": conn.execute("SELECT COUNT(*) FROM cases WHERE epistemic_type = 'G'").fetchone()[0],
        "uhn_analyses": conn.execute("SELECT COUNT(*) FROM uhn_analyses").fetchone()[0],
        "sources": conn.execute("SELECT COUNT(*) FROM sources").fetchone()[0],
        "sources_extracted": conn.execute("SELECT COUNT(*) FROM sources WHERE source_status = 'EVIDENCE_EXTRACTED'").fetchone()[0],
        "concepts": conn.execute("SELECT COUNT(*) FROM concepts").fetchone()[0],
        "theories": conn.execute("SELECT COUNT(*) FROM theories").fetchone()[0],
        "hypotheses": conn.execute("SELECT COUNT(*) FROM hypotheses").fetchone()[0],
        "counter_examples": conn.execute("SELECT COUNT(*) FROM counter_examples").fetchone()[0],
        "actors": conn.execute("SELECT COUNT(*) FROM actors").fetchone()[0],
        "creator_slots_filled": conn.execute("SELECT COUNT(*) FROM creator_slots WHERE status != 'EMPTY'").fetchone()[0],
        "creator_slots_total": conn.execute("SELECT COUNT(*) FROM creator_slots").fetchone()[0],
        "tasks_completed": conn.execute("SELECT COUNT(*) FROM research_tasks WHERE status = 'COMPLETED'").fetchone()[0],
        "tasks_total": conn.execute("SELECT COUNT(*) FROM research_tasks").fetchone()[0],
        "ideas": conn.execute("SELECT COUNT(*) FROM ideas").fetchone()[0],
    }
    ep_counts = dict(conn.execute("SELECT epistemic_type, COUNT(*) FROM cases GROUP BY epistemic_type ORDER BY epistemic_type").fetchall())
    src_counts = dict(conn.execute("SELECT source_status, COUNT(*) FROM sources GROUP BY source_status").fetchall())
    divisions = [dict(r) for r in conn.execute("SELECT * FROM research_divisions ORDER BY division_id").fetchall()]
    fields = [dict(r) for r in conn.execute("SELECT * FROM research_fields ORDER BY field_id").fetchall()]
    projects = [dict(r) for r in conn.execute("SELECT * FROM research_projects ORDER BY project_id").fetchall()]
    conn.close()
    return {
        "stats": stats,
        "epistemic_counts": ep_counts,
        "source_status_counts": src_counts,
        "divisions": divisions,
        "fields": fields,
        "projects": projects,
    }


@app.get("/api/cases")
def get_cases(q: str = "", epistemic: str = "", corpus: str = ""):
    conn = get_conn()
    sql = """SELECT c.*, s.title AS source_title, s.doi AS source_doi, s.source_status
             FROM cases c LEFT JOIN sources s ON c.source_id = s.source_id WHERE 1=1"""
    params = []
    if q.strip():
        like = f"%{q.strip()}%"
        sql += " AND (c.title LIKE ? OR c.summary LIKE ? OR c.case_id LIKE ? OR c.traceable_locator LIKE ?)"
        params.extend([like, like, like, like])
    if epistemic.strip():
        sql += " AND c.epistemic_type = ?"
        params.append(epistemic.strip())
    if corpus.strip():
        sql += " AND c.corpus_type = ?"
        params.append(corpus.strip())
    sql += " ORDER BY c.case_id"
    rows = conn.execute(sql, params).fetchall()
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
    sources = [dict(r) for r in conn.execute("SELECT * FROM sources ORDER BY CASE source_status WHEN 'EVIDENCE_EXTRACTED' THEN 1 WHEN 'FULLTEXT_ACQUIRED' THEN 2 WHEN 'ABSTRACT_REVIEWED' THEN 3 ELSE 4 END, source_id").fetchall()]
    concepts = [dict(r) for r in conn.execute("SELECT * FROM concepts ORDER BY concept_id").fetchall()]
    conn.close()

    # List available deep paper analyses
    analyses = []
    for p in sorted((ROOT_DIR / "02_SOURCE_LIBRARY" / "논문").glob("분석_*.md")):
        analyses.append({"name": p.name, "rel_path": str(p.relative_to(ROOT_DIR))})
    return {"sources": sources, "concepts": concepts, "analyses": analyses}


@app.get("/api/creators")
def get_creators():
    conn = get_conn()
    actors = [dict(r) for r in conn.execute("SELECT * FROM actors ORDER BY actor_id").fetchall()]
    slots = [dict(r) for r in conn.execute("SELECT cs.*, a.name AS actor_name FROM creator_slots cs LEFT JOIN actors a ON cs.actor_id = a.actor_id WHERE cs.status != 'EMPTY' ORDER BY cs.slot_id").fetchall()]
    lang_summary = [dict(r) for r in conn.execute("SELECT language_name, COUNT(*) AS total, SUM(CASE WHEN status != 'EMPTY' THEN 1 ELSE 0 END) AS filled FROM creator_slots GROUP BY language_name ORDER BY filled DESC, language_name").fetchall()]
    conn.close()
    return {"actors": actors, "filled_slots": slots, "lang_summary": lang_summary}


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
    audits = [dict(r) for r in conn.execute("SELECT * FROM audit_history ORDER BY audited_at DESC").fetchall()]
    conn.close()
    return {"hypotheses": hyps, "audits": audits}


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
    cur_files = [{"name": p.name, "rel_path": str(p.relative_to(ROOT_DIR)), "content": p.read_text(encoding="utf-8")} for p in sorted(cur_dir.glob("*.md"))]
    exam_files = [{"name": p.name, "rel_path": str(p.relative_to(ROOT_DIR)), "content": p.read_text(encoding="utf-8")} for p in sorted(exam_dir.glob("*.md"))]
    return {"curricula": cur_files, "exams": exam_files}


@app.get("/api/docs")
def list_research_docs():
    """List all markdown research reports, analyses, experiments, and publication drafts."""
    folders = [
        ("논문 심층 분석", ROOT_DIR / "02_SOURCE_LIBRARY" / "논문", "분석_*.md"),
        ("연구본부 보고서", ROOT_DIR / "04_RESEARCH_DIVISIONS", "**/*.md"),
        ("실험 및 원자료 분석", ROOT_DIR / "08_EXPERIMENTS", "**/*.md"),
        ("출판물 및 교육과정", ROOT_DIR / "10_PUBLICATIONS", "**/*.md"),
        ("인물 슬롯", ROOT_DIR / "03_CORPUS" / "A_인물작품", "*.md"),
    ]
    groups = []
    for label, base, pattern in folders:
        files = []
        if base.exists():
            for p in sorted(base.glob(pattern)):
                files.append({"name": p.name, "rel_path": str(p.relative_to(ROOT_DIR))})
        groups.append({"category": label, "files": files})
    return groups


@app.get("/api/doc")
def read_doc(path: str):
    target = (ROOT_DIR / path).resolve()
    if not str(target).startswith(str(ROOT_DIR)) or not target.exists() or not target.is_file():
        raise HTTPException(status_code=404, detail="Document not found")
    return {"path": path, "content": target.read_text(encoding="utf-8", errors="replace")}


@app.get("/api/control")
def get_control():
    conn = get_conn()
    tasks = [dict(r) for r in conn.execute("SELECT * FROM research_tasks ORDER BY priority, task_id").fetchall()]
    logs = [dict(r) for r in conn.execute("SELECT * FROM search_logs ORDER BY searched_at DESC LIMIT 25").fetchall()]
    conn.close()
    state_path = ROOT_DIR / "00_CONTROL" / "현재연구상태.md"
    policy_path = ROOT_DIR / "00_CONTROL" / "모델운영정책.md"
    return {
        "tasks": tasks,
        "search_logs": logs,
        "current_state": state_path.read_text(encoding="utf-8") if state_path.exists() else "",
        "model_policy": policy_path.read_text(encoding="utf-8") if policy_path.exists() else "",
    }


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8765)
