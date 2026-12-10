#!/usr/bin/env python3
"""
export_masterplan_site.py — Export GELOTOLOGY LAB v2.0.0 Academic Masterplan & SQLite SSOT
to GitHub Pages static JSON chunks (docs/data/masterplan.json & docs/data/bundle.json)
and refresh docs/admin.html without overwriting docs/encyclopedia.html or docs/index.html.
"""
import datetime
import json
import sqlite3
import subprocess
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DB_PATH = ROOT_DIR / "12_DATABASE" / "gelotology.sqlite"
DOCS_DIR = ROOT_DIR / "docs"
DATA_DIR = DOCS_DIR / "data"
SRC_ADMIN_HTML = ROOT_DIR / "13_DASHBOARD" / "index.html"


def get_release_id() -> str:
    try:
        sha = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT_DIR, text=True).strip()
    except Exception:
        sha = "local"
    return f"v2.0.0-{sha}"


def fetch_all(conn, sql, params=()):
    return [dict(r) for r in conn.execute(sql, params).fetchall()]


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    release_id = get_release_id()
    generated_at = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    # 1. Export masterplan.json (v2.0.0 24-sheet relational architecture)
    masterplan = {
        "release_id": release_id,
        "generated_at": generated_at,
        "research_weights": [
            {"label": "실제 유머 · 인물 · 작품", "pct": 45, "color": "#b45309"},
            {"label": "인간 · 동물 연구", "pct": 20, "color": "#047857"},
            {"label": "학술 이론 · 논문", "pct": 15, "color": "#1d4ed8"},
            {"label": "역사 · 언어 · 문화", "pct": 10, "color": "#6d28d9"},
            {"label": "가설 · 실험 · 창작", "pct": 10, "color": "#be123c"},
        ],
        "counts": {
            "major_branches": conn.execute("SELECT COUNT(*) FROM major_branches").fetchone()[0],
            "research_fields": conn.execute("SELECT COUNT(*) FROM research_fields").fetchone()[0],
            "research_divisions": conn.execute("SELECT COUNT(*) FROM research_divisions").fetchone()[0],
            "research_projects": conn.execute("SELECT COUNT(*) FROM research_projects").fetchone()[0],
            "graduate_courses": conn.execute("SELECT COUNT(*) FROM graduate_courses_34").fetchone()[0],
            "daily_curriculum": conn.execute("SELECT COUNT(*) FROM daily_curriculum_30").fetchone()[0],
            "book_chapters": conn.execute("SELECT COUNT(*) FROM book_chapters_180").fetchone()[0],
            "concepts_total": conn.execute("SELECT COUNT(*) FROM concepts").fetchone()[0],
            "concepts_active": conn.execute("SELECT COUNT(*) FROM concepts WHERE status = 'ACTIVE'").fetchone()[0],
            "research_standards": conn.execute("SELECT COUNT(*) FROM research_standards").fetchone()[0],
            "uhn_layers": conn.execute("SELECT COUNT(*) FROM uhn_orthogonal_layers").fetchone()[0],
            "theories_verified": conn.execute("SELECT COUNT(*) FROM theories").fetchone()[0],
            "theory_candidates": conn.execute("SELECT COUNT(*) FROM theory_candidates").fetchone()[0],
            "hypotheses_verified": conn.execute("SELECT COUNT(*) FROM hypotheses").fetchone()[0],
            "hypothesis_candidates": conn.execute("SELECT COUNT(*) FROM hypothesis_candidates").fetchone()[0],
            "experiments": conn.execute("SELECT COUNT(*) FROM experiments").fetchone()[0],
            "creator_slots": conn.execute("SELECT COUNT(*) FROM creator_slots").fetchone()[0],
            "creator_slots_filled": conn.execute("SELECT COUNT(*) FROM creator_slots WHERE status != 'EMPTY'").fetchone()[0],
            "cases_total": conn.execute("SELECT COUNT(*) FROM cases").fetchone()[0],
            "cases_empirical": conn.execute("SELECT COUNT(*) FROM cases WHERE epistemic_type IN ('A','B','C','D','E','F')").fetchone()[0],
            "sources_total": conn.execute("SELECT COUNT(*) FROM sources").fetchone()[0],
            "sources_extracted": conn.execute("SELECT COUNT(*) FROM sources WHERE source_status = 'EVIDENCE_EXTRACTED'").fetchone()[0],
            "actors_total": conn.execute("SELECT COUNT(*) FROM actors").fetchone()[0],
            "alias_mappings": conn.execute("SELECT COUNT(*) FROM id_alias_map").fetchone()[0],
            "tasks_completed": conn.execute("SELECT COUNT(*) FROM research_tasks WHERE status = 'COMPLETED'").fetchone()[0],
            "tasks_total": conn.execute("SELECT COUNT(*) FROM research_tasks").fetchone()[0],
        },
        "major_branches": fetch_all(conn, "SELECT * FROM major_branches ORDER BY branch_id"),
        "research_divisions": fetch_all(conn, "SELECT * FROM research_divisions ORDER BY division_id"),
        "research_fields": fetch_all(conn, "SELECT * FROM research_fields ORDER BY field_id"),
        "research_projects": fetch_all(conn, "SELECT * FROM research_projects ORDER BY project_id"),
        "concepts": fetch_all(conn, "SELECT * FROM concepts ORDER BY concept_id"),
        "research_standards": fetch_all(conn, "SELECT * FROM research_standards ORDER BY standard_id"),
        "uhn_orthogonal_layers": fetch_all(conn, "SELECT * FROM uhn_orthogonal_layers ORDER BY standard_type, layer_id"),
        "theories": fetch_all(conn, "SELECT * FROM theories ORDER BY theory_id"),
        "theory_candidates": fetch_all(conn, "SELECT * FROM theory_candidates ORDER BY candidate_id"),
        "hypotheses": fetch_all(conn, "SELECT * FROM hypotheses ORDER BY hypothesis_id"),
        "hypothesis_candidates": fetch_all(conn, "SELECT * FROM hypothesis_candidates ORDER BY candidate_id"),
        "experiments": fetch_all(conn, "SELECT * FROM experiments ORDER BY experiment_id"),
        "book_chapters_180": fetch_all(conn, "SELECT * FROM book_chapters_180 ORDER BY volume_num, chapter_num"),
        "graduate_courses_34": fetch_all(conn, "SELECT * FROM graduate_courses_34 ORDER BY course_id"),
        "daily_curriculum_30": fetch_all(conn, "SELECT * FROM daily_curriculum_30 ORDER BY day_id"),
        "case_candidates": fetch_all(conn, "SELECT * FROM case_candidates ORDER BY candidate_id"),
        "language_animal_history_targets": fetch_all(conn, "SELECT * FROM language_animal_history_targets ORDER BY target_id"),
        "competency_levels": fetch_all(conn, "SELECT * FROM competency_levels ORDER BY level_id"),
        "creator_slot_summary": fetch_all(
            conn,
            "SELECT language_code, language_name, COUNT(*) AS total, SUM(CASE WHEN status != 'EMPTY' THEN 1 ELSE 0 END) AS filled FROM creator_slots GROUP BY language_code, language_name ORDER BY filled DESC, language_name",
        ),
        "actors": fetch_all(conn, "SELECT * FROM actors ORDER BY actor_id"),
        "filled_slots": fetch_all(conn, "SELECT cs.*, a.name AS actor_name, a.notes AS actor_notes FROM creator_slots cs LEFT JOIN actors a ON cs.actor_id = a.actor_id WHERE cs.status != 'EMPTY' ORDER BY cs.language_code, cs.decade, cs.slot_num"),
        "extracted_papers": fetch_all(conn, "SELECT source_id, title, authors, year, venue, doi, url, source_status, abstract_text FROM sources WHERE source_status = 'EVIDENCE_EXTRACTED' ORDER BY year DESC, source_id"),
        "academic_benchmarks_18": fetch_all(conn, "SELECT * FROM academic_benchmarks_18 ORDER BY benchmark_id"),
        "pattern_combinations_5": fetch_all(conn, "SELECT * FROM pattern_combinations_5 ORDER BY combo_id"),
        "tasks": fetch_all(conn, "SELECT * FROM research_tasks ORDER BY priority, task_id"),
        "audits": fetch_all(conn, "SELECT * FROM audit_history ORDER BY audited_at DESC LIMIT 30"),
        "reports": {
            "day02_comparison": (ROOT_DIR / "03_CORPUS" / "DAY02_10인_20장면후보_5건심층비교.md").read_text(encoding="utf-8"),
            "day02_packet": (ROOT_DIR / "09_PERSONAL_ACADEMY" / "일별교재" / "DAY02_마스터플랜_120분_학습패킷.md").read_text(encoding="utf-8"),
            "tsk017_classical": (ROOT_DIR / "03_CORPUS" / "TSK017_동아시아_인도_중동_고전사료_비교분석.md").read_text(encoding="utf-8"),
            "tsk020_theories": (ROOT_DIR / "04_RESEARCH_DIVISIONS" / "TSK020_30대이론_비교매트릭스.md").read_text(encoding="utf-8"),
            "current_state": (ROOT_DIR / "00_CONTROL" / "현재연구상태.md").read_text(encoding="utf-8"),
        },
    }
    mp_path = DATA_DIR / "masterplan.json"
    mp_path.write_text(json.dumps(masterplan, ensure_ascii=False), encoding="utf-8")

    # 2. Refresh docs/data/bundle.json (for admin.html & cases explorer) with matching release_id
    overview = {
        "release_id": release_id,
        "stats": {
            "divisions": masterplan["counts"]["research_divisions"],
            "fields": masterplan["counts"]["research_fields"],
            "cases_total": masterplan["counts"]["cases_total"],
            "cases_empirical": masterplan["counts"]["cases_empirical"],
            "cases_general_g": conn.execute("SELECT COUNT(*) FROM cases WHERE epistemic_type = 'G'").fetchone()[0],
            "uhn_analyses": conn.execute("SELECT COUNT(*) FROM uhn_analyses").fetchone()[0],
            "sources": masterplan["counts"]["sources_total"],
            "sources_extracted": masterplan["counts"]["sources_extracted"],
            "concepts": masterplan["counts"]["concepts_total"],
            "theories": masterplan["counts"]["theories_verified"],
            "hypotheses": masterplan["counts"]["hypotheses_verified"],
            "counter_examples": conn.execute("SELECT COUNT(*) FROM counter_examples").fetchone()[0],
            "actors": masterplan["counts"]["actors_total"],
            "creator_slots_filled": masterplan["counts"]["creator_slots_filled"],
            "creator_slots_total": masterplan["counts"]["creator_slots"],
            "tasks_completed": masterplan["counts"]["tasks_completed"],
            "tasks_total": masterplan["counts"]["tasks_total"],
            "ideas": conn.execute("SELECT COUNT(*) FROM ideas").fetchone()[0],
        },
        "epistemic_counts": dict(conn.execute("SELECT epistemic_type, COUNT(*) FROM cases GROUP BY epistemic_type ORDER BY epistemic_type").fetchall()),
        "source_status_counts": dict(conn.execute("SELECT source_status, COUNT(*) FROM sources GROUP BY source_status").fetchall()),
        "divisions": masterplan["research_divisions"],
        "fields": masterplan["research_fields"],
        "projects": masterplan["research_projects"],
    }

    cases = fetch_all(
        conn,
        "SELECT c.*, s.title AS source_title, s.doi AS source_doi, s.source_status FROM cases c LEFT JOIN sources s ON c.source_id = s.source_id ORDER BY c.case_id",
    )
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

    bundle = {
        "release_id": release_id,
        "generated_at": generated_at,
        "overview": overview,
        "cases": cases,
        "case_details": case_details,
        "library": {
            "sources": fetch_all(conn, "SELECT * FROM sources ORDER BY CASE source_status WHEN 'EVIDENCE_EXTRACTED' THEN 1 WHEN 'FULLTEXT_ACQUIRED' THEN 2 WHEN 'ABSTRACT_REVIEWED' THEN 3 ELSE 4 END, source_id"),
            "concepts": masterplan["concepts"],
        },
        "creators": {
            "actors": fetch_all(conn, "SELECT * FROM actors ORDER BY actor_id"),
            "filled_slots": fetch_all(conn, "SELECT cs.*, a.name AS actor_name FROM creator_slots cs LEFT JOIN actors a ON cs.actor_id = a.actor_id WHERE cs.status != 'EMPTY' ORDER BY cs.slot_id"),
            "lang_summary": masterplan["creator_slot_summary"],
        },
        "patterns": {
            "patterns": fetch_all(conn, "SELECT * FROM patterns ORDER BY pattern_id"),
            "theories": masterplan["theories"],
            "counter_examples": fetch_all(conn, "SELECT * FROM counter_examples ORDER BY counter_id"),
        },
        "hypotheses": {
            "hypotheses": masterplan["hypotheses"],
            "audits": masterplan["audits"],
        },
        "ideas": fetch_all(conn, "SELECT * FROM ideas ORDER BY registered_at DESC"),
        "academy": {
            "curricula": [{"name": p.name, "rel_path": str(p.relative_to(ROOT_DIR)), "content": p.read_text(encoding="utf-8")} for p in sorted((ROOT_DIR / "09_PERSONAL_ACADEMY" / "일별교재").glob("*.md"))],
            "exams": [{"name": p.name, "rel_path": str(p.relative_to(ROOT_DIR)), "content": p.read_text(encoding="utf-8")} for p in sorted((ROOT_DIR / "09_PERSONAL_ACADEMY" / "구술시험").glob("*.md"))],
        },
        "control": {
            "tasks": masterplan["tasks"],
            "search_logs": fetch_all(conn, "SELECT * FROM search_logs ORDER BY searched_at DESC LIMIT 25"),
            "current_state": masterplan["reports"]["current_state"],
            "model_policy": (ROOT_DIR / "00_CONTROL" / "모델운영정책.md").read_text(encoding="utf-8"),
        },
    }
    conn.close()

    # Include markdown docs groups for admin.html
    folders = [
        ("코퍼스 · 실제 사례 보고서", ROOT_DIR / "03_CORPUS", "*.md"),
        ("논문 심층 분석", ROOT_DIR / "02_SOURCE_LIBRARY" / "논문", "분석_*.md"),
        ("연구본부 보고서", ROOT_DIR / "04_RESEARCH_DIVISIONS", "**/*.md"),
        ("실험 및 원자료 분석", ROOT_DIR / "08_EXPERIMENTS", "**/*.md"),
        ("출판물 및 교육과정", ROOT_DIR / "10_PUBLICATIONS", "**/*.md"),
    ]
    docs_groups, doc_contents = [], {}
    for label, base, pattern in folders:
        files = []
        if base.exists():
            for p in sorted(base.glob(pattern)):
                rel = str(p.relative_to(ROOT_DIR))
                files.append({"name": p.name, "rel_path": rel})
                doc_contents[rel] = p.read_text(encoding="utf-8", errors="replace")
        docs_groups.append({"category": label, "files": files})
    bundle["docs_groups"] = docs_groups
    bundle["doc_contents"] = doc_contents

    bundle_path = DATA_DIR / "bundle.json"
    bundle_path.write_text(json.dumps(bundle, ensure_ascii=False), encoding="utf-8")

    # 3. Refresh docs/admin.html with links to index.html (Masterplan v2.0.0) & encyclopedia.html (V5.2)
    html = SRC_ADMIN_HTML.read_text(encoding="utf-8")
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
    if old_api_fn in html:
        static_html = html.replace(old_api_fn, static_api_shim).replace(
            '<span class="badge EVIDENCE_EXTRACTED">SQLite 실측 연동 · 전문/원자료/문헌/출판 전체 열람</span>',
            '<div style="display:flex;gap:8px;flex-wrap:wrap"><a href="./index.html" class="btn" style="text-decoration:none">🏛️ 학문 마스터플랜 v2.0.0</a><a href="./encyclopedia.html" class="btn" style="text-decoration:none">📖 V5.2 세계 웃음학 전집</a></div>',
        )
        (DOCS_DIR / "admin.html").write_text(static_html, encoding="utf-8")

    (DOCS_DIR / ".nojekyll").write_text("", encoding="utf-8")
    print(f"[OK] Exported masterplan.json ({mp_path.stat().st_size}B) + bundle.json ({bundle_path.stat().st_size}B) + admin.html | release={release_id}")


if __name__ == "__main__":
    main()
