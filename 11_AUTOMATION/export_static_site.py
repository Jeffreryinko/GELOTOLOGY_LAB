#!/usr/bin/env python3
"""
export_static_site.py — SQLite DB 및 모든 연구 문서를 GitHub Pages용 정적 사이트(docs/)로 내보내기 (AI 호출 0회)
"""
import json
import sqlite3
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DB_PATH = ROOT_DIR / "12_DATABASE" / "gelotology.sqlite"
DOCS_DIR = ROOT_DIR / "docs"
DATA_DIR = DOCS_DIR / "data"
SRC_HTML = ROOT_DIR / "13_DASHBOARD" / "index.html"


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = get_conn()

    overview = {
        "stats": {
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
        },
        "epistemic_counts": dict(conn.execute("SELECT epistemic_type, COUNT(*) FROM cases GROUP BY epistemic_type ORDER BY epistemic_type").fetchall()),
        "source_status_counts": dict(conn.execute("SELECT source_status, COUNT(*) FROM sources GROUP BY source_status").fetchall()),
        "divisions": [dict(r) for r in conn.execute("SELECT * FROM research_divisions ORDER BY division_id").fetchall()],
        "fields": [dict(r) for r in conn.execute("SELECT * FROM research_fields ORDER BY field_id").fetchall()],
        "projects": [dict(r) for r in conn.execute("SELECT * FROM research_projects ORDER BY project_id").fetchall()],
    }

    cases = [dict(r) for r in conn.execute(
        "SELECT c.*, s.title AS source_title, s.doi AS source_doi, s.source_status FROM cases c LEFT JOIN sources s ON c.source_id = s.source_id ORDER BY c.case_id"
    ).fetchall()]

    case_details = {}
    for c in cases:
        cid = c["case_id"]
        stim = conn.execute("SELECT * FROM case_stimuli WHERE case_id = ?", (cid,)).fetchone()
        ctx = conn.execute("SELECT * FROM case_contexts WHERE case_id = ?", (cid,)).fetchone()
        resp = conn.execute("SELECT * FROM case_responses WHERE case_id = ?", (cid,)).fetchone()
        uhn = conn.execute("SELECT * FROM uhn_analyses WHERE case_id = ?", (cid,)).fetchone()
        uhn_dict = dict(uhn) if uhn else None
        if uhn_dict and uhn_dict.get("axes_json"):
            uhn_dict["axes"] = json.loads(uhn_dict["axes_json"])
        case_details[cid] = {
            "case": c,
            "stimulus": dict(stim) if stim else None,
            "context": dict(ctx) if ctx else None,
            "response": dict(resp) if resp else None,
            "uhn": uhn_dict,
        }

    library = {
        "sources": [dict(r) for r in conn.execute("SELECT * FROM sources ORDER BY CASE source_status WHEN 'EVIDENCE_EXTRACTED' THEN 1 WHEN 'FULLTEXT_ACQUIRED' THEN 2 WHEN 'ABSTRACT_REVIEWED' THEN 3 ELSE 4 END, source_id").fetchall()],
        "concepts": [dict(r) for r in conn.execute("SELECT * FROM concepts ORDER BY concept_id").fetchall()],
    }

    creators = {
        "actors": [dict(r) for r in conn.execute("SELECT * FROM actors ORDER BY actor_id").fetchall()],
        "filled_slots": [dict(r) for r in conn.execute("SELECT cs.*, a.name AS actor_name FROM creator_slots cs LEFT JOIN actors a ON cs.actor_id = a.actor_id WHERE cs.status != 'EMPTY' ORDER BY cs.slot_id").fetchall()],
        "lang_summary": [dict(r) for r in conn.execute("SELECT language_name, COUNT(*) AS total, SUM(CASE WHEN status != 'EMPTY' THEN 1 ELSE 0 END) AS filled FROM creator_slots GROUP BY language_name ORDER BY filled DESC, language_name").fetchall()],
    }

    patterns = {
        "patterns": [dict(r) for r in conn.execute("SELECT * FROM patterns ORDER BY pattern_id").fetchall()],
        "theories": [dict(r) for r in conn.execute("SELECT * FROM theories ORDER BY theory_id").fetchall()],
        "counter_examples": [dict(r) for r in conn.execute("SELECT * FROM counter_examples ORDER BY counter_id").fetchall()],
    }

    hypotheses = {
        "hypotheses": [dict(r) for r in conn.execute("SELECT * FROM hypotheses ORDER BY hypothesis_id").fetchall()],
        "audits": [dict(r) for r in conn.execute("SELECT * FROM audit_history ORDER BY audited_at DESC").fetchall()],
    }

    ideas = [dict(r) for r in conn.execute("SELECT * FROM ideas ORDER BY registered_at DESC").fetchall()]

    control = {
        "tasks": [dict(r) for r in conn.execute("SELECT * FROM research_tasks ORDER BY priority, task_id").fetchall()],
        "search_logs": [dict(r) for r in conn.execute("SELECT * FROM search_logs ORDER BY searched_at DESC LIMIT 25").fetchall()],
        "current_state": (ROOT_DIR / "00_CONTROL" / "현재연구상태.md").read_text(encoding="utf-8"),
        "model_policy": (ROOT_DIR / "00_CONTROL" / "모델운영정책.md").read_text(encoding="utf-8"),
    }
    conn.close()

    cur_dir = ROOT_DIR / "09_PERSONAL_ACADEMY" / "일별교재"
    exam_dir = ROOT_DIR / "09_PERSONAL_ACADEMY" / "구술시험"
    academy = {
        "curricula": [{"name": p.name, "rel_path": str(p.relative_to(ROOT_DIR)), "content": p.read_text(encoding="utf-8")} for p in sorted(cur_dir.glob("*.md"))],
        "exams": [{"name": p.name, "rel_path": str(p.relative_to(ROOT_DIR)), "content": p.read_text(encoding="utf-8")} for p in sorted(exam_dir.glob("*.md"))],
    }

    folders = [
        ("논문 심층 분석", ROOT_DIR / "02_SOURCE_LIBRARY" / "논문", "분석_*.md"),
        ("연구본부 보고서", ROOT_DIR / "04_RESEARCH_DIVISIONS", "**/*.md"),
        ("실험 및 원자료 분석", ROOT_DIR / "08_EXPERIMENTS", "**/*.md"),
        ("출판물 및 교육과정", ROOT_DIR / "10_PUBLICATIONS", "**/*.md"),
        ("인물 슬롯", ROOT_DIR / "03_CORPUS" / "A_인물작품", "*.md"),
    ]
    docs_groups = []
    doc_contents = {}
    for label, base, pattern in folders:
        files = []
        if base.exists():
            for p in sorted(base.glob(pattern)):
                rel = str(p.relative_to(ROOT_DIR))
                files.append({"name": p.name, "rel_path": rel})
                doc_contents[rel] = p.read_text(encoding="utf-8", errors="replace")
        docs_groups.append({"category": label, "files": files})

    import sys
    sys.path.insert(0, str(ROOT_DIR / "10_PUBLICATIONS"))
    import v5_anthology_data as v5data
    import v5_creators_patterns_data as v5cp
    import v5_anatomy_extra as v5anat
    import v5_anatomy_extra2 as v5anat2
    import v5_world_languages as v5world

    v5_volumes = [
        {
            "volume_id": vid,
            "title": title,
            "subtitle": sub,
            "color": color,
            "chapters": [{"chapter_id": cid, "title": ctitle, "status": cst} for cid, ctitle, cst in chs],
        }
        for vid, title, sub, color, chs in v5data.VOLUMES
    ]
    v5_curiosity = [
        {"id": qid, "question": q, "answer": ans, "cases": cids, "theories": tids, "volume": vid}
        for qid, q, ans, cids, tids, vid in v5data.CURIOSITY_EXPLORER
    ]

    all_anatomy = []
    for item in list(v5data.ANATOMY_CASES) + list(v5anat.EXTRA_ANATOMY_CASES) + list(v5anat2.EXTRA_ANATOMY_CASES_2):
        c = dict(item)
        meta = v5anat2.ANATOMY_META_MAP.get(c["id"], {})
        c.setdefault("lang", meta.get("lang", "en"))
        c.setdefault("country", meta.get("country", "Global"))
        c.setdefault("era_group", meta.get("era_group", "18-19c"))
        all_anatomy.append(c)
    all_anatomy.sort(key=lambda x: x["id"])

    bundle = {
        "overview": overview,
        "cases": cases,
        "case_details": case_details,
        "library": library,
        "creators": creators,
        "patterns": patterns,
        "hypotheses": hypotheses,
        "ideas": ideas,
        "academy": academy,
        "docs_groups": docs_groups,
        "doc_contents": doc_contents,
        "control": control,
        "v5": {
            "volumes": v5_volumes,
            "chapters": v5data.CHAPTERS_CONTENT,
            "curiosity": v5_curiosity,
            "anatomy": all_anatomy,
            "world_travel": v5world.WORLD_TRAVEL_V2,
            "pattern_explorations": v5cp.PATTERN_EXPLORATIONS_V2,
            "pattern_combinations": v5cp.PATTERN_COMBINATIONS,
            "creator_profiles": v5cp.CREATOR_PROFILES,
            "creator_comparisons": v5cp.CREATOR_COMPARISONS,
            "experiments": v5data.DIRECT_EXPERIMENTS,
        },
    }
    bundle_path = DATA_DIR / "bundle.json"
    bundle_path.write_text(json.dumps(bundle, ensure_ascii=False), encoding="utf-8")
    export_all_path = DATA_DIR / "gelotology_lab_all_data.json"
    export_all_path.write_text(json.dumps(bundle, ensure_ascii=False, indent=2), encoding="utf-8")

    # Adapt index.html to read from ./data/bundle.json when hosted statically on GitHub Pages
    html = SRC_HTML.read_text(encoding="utf-8")
    static_api_shim = """
let _BUNDLE = null;
async function getBundle() {
  if (!_BUNDLE) {
    const r = await fetch('./data/bundle.json');
    _BUNDLE = await r.json();
  }
  return _BUNDLE;
}
async function api(path, opts) {
  const b = await getBundle();
  if (path === '/api/overview') return b.overview;
  if (path.startsWith('/api/cases?')) {
    const u = new URL('http://x' + path);
    const q = (u.searchParams.get('q') || '').toLowerCase();
    const ep = u.searchParams.get('epistemic') || '';
    const cor = u.searchParams.get('corpus') || '';
    return b.cases.filter(c =>
      (!ep || c.epistemic_type === ep) &&
      (!cor || c.corpus_type === cor) &&
      (!q || (c.title + c.summary + c.case_id + (c.traceable_locator || '')).toLowerCase().includes(q))
    );
  }
  if (path.startsWith('/api/cases/')) return b.case_details[path.replace('/api/cases/', '')];
  if (path === '/api/library') return b.library;
  if (path === '/api/creators') return b.creators;
  if (path === '/api/patterns') return b.patterns;
  if (path === '/api/hypotheses') return b.hypotheses;
  if (path === '/api/ideas') {
    if (opts && opts.method === 'POST') {
      const body = JSON.parse(opts.body);
      const local = JSON.parse(localStorage.getItem('gelotology_ideas') || '[]');
      local.unshift({idea_id: 'LOCAL-' + Date.now(), raw_text: body.raw_text, status: 'saved_in_browser'});
      localStorage.setItem('gelotology_ideas', JSON.stringify(local));
      return {status: 'saved'};
    }
    const local = JSON.parse(localStorage.getItem('gelotology_ideas') || '[]');
    return [...local, ...b.ideas];
  }
  if (path === '/api/academy') return b.academy;
  if (path === '/api/docs') return b.docs_groups;
  if (path.startsWith('/api/doc?path=')) {
    const p = decodeURIComponent(path.replace('/api/doc?path=', ''));
    return {path: p, content: b.doc_contents[p] || ''};
  }
  if (path === '/api/control') return b.control;
  return {};
}"""
    old_api_fn = """async function api(path, opts) {\n  const res = await fetch(path, opts);\n  return res.json();\n}"""
    if old_api_fn not in html:
        raise RuntimeError("Could not find api() function in 13_DASHBOARD/index.html")
    static_html = html.replace(old_api_fn, static_api_shim)
    # Add back-to-reading-mode link in admin.html header
    static_html = static_html.replace(
        '<span class="badge EVIDENCE_EXTRACTED">SQLite 실측 연동 · 전문/원자료/문헌/출판 전체 열람</span>',
        '<a href="./index.html" class="btn" style="text-decoration:none">📖 독서 모드로 돌아가기</a>'
    )
    (DOCS_DIR / "admin.html").write_text(static_html, encoding="utf-8")

    # V5.0 Editorial Reading Platform as default docs/index.html
    v5_html = (ROOT_DIR / "13_DASHBOARD" / "v5_platform.html").read_text(encoding="utf-8")
    (DOCS_DIR / "index.html").write_text(v5_html, encoding="utf-8")
    (DOCS_DIR / ".nojekyll").write_text("", encoding="utf-8")
    print(f"[OK] Exported V5.0 Reading Platform (docs/index.html) + Manager Mode (docs/admin.html), bundle.json = {bundle_path.stat().st_size} bytes")


if __name__ == "__main__":
    main()
