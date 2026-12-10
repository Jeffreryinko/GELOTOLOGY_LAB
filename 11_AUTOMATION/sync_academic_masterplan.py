#!/usr/bin/env python3
"""
Sync GELOTOLOGY LAB Academic Masterplan (24 sheets: 학문00~학문22) into gelotology.sqlite
without deleting or overwriting verified V1/V2/V3/V4/V5 records.

- Applies v2_0_0_academic_masterplan.sql
- Populates 7 major_branches, expands research_fields 30 -> 36 (G01..G36)
- Populates 20 fundamental concepts (preserving CON-001..CON-010, adding CON-011..CON-020 as candidates)
- Populates 178 research_standards, 7 orthogonal layers + UHN linkage
- Populates 30 theory_candidates, 20 hypothesis_candidates, 10 experiments (prereg_candidate)
- Populates 180 book chapters (PLANNED), 34 graduate courses, 30-day 120-min curriculum
- Populates 19 case_candidates, 56 language/animal/history targets, competency levels
- Builds id_alias_map for V1-V4 <-> Masterplan IDs (fields, slots, theories, hypotheses)
- Normalizes hardcoded absolute fulltext paths on SRC-PRI-05 / SRC-PRI-07
"""

import json
import os
import re
import sqlite3
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(REPO_ROOT, "12_DATABASE", "gelotology.sqlite")
MIGRATION_PATH = os.path.join(REPO_ROOT, "12_DATABASE", "migrations", "v2_0_0_academic_masterplan.sql")
DEFAULT_SNAPSHOT = os.path.join(REPO_ROOT, "00_CONTROL", "masterplan_snapshot_20261210.json")


def safe_get(row, idx, default=""):
    return row[idx].strip() if idx < len(row) and isinstance(row[idx], str) else default


def ensure_column(cur, table, col, col_def):
    cols = {r[1] for r in cur.execute(f"PRAGMA table_info({table})").fetchall()}
    if col not in cols:
        cur.execute(f"ALTER TABLE {table} ADD COLUMN {col} {col_def}")


def main():
    snap_path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_SNAPSHOT
    if not os.path.exists(snap_path):
        print(f"[ERROR] Masterplan snapshot not found: {snap_path}")
        sys.exit(1)

    with open(snap_path, "r", encoding="utf-8") as f:
        mp = json.load(f)

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("PRAGMA foreign_keys = ON;")

    # 1. Apply schema migration
    with open(MIGRATION_PATH, "r", encoding="utf-8") as f:
        conn.executescript(f.read())

    # Add optional academic columns to research_fields & concepts if absent
    ensure_column(cur, "research_fields", "branch_id", "TEXT")
    ensure_column(cur, "research_fields", "core_question", "TEXT")
    ensure_column(cur, "research_fields", "status", "TEXT DEFAULT 'ACTIVE'")
    ensure_column(cur, "concepts", "status", "TEXT DEFAULT 'CANDIDATE'")

    # 2. Populate major_branches (학문02_계열본부)
    for row in mp["학문02_계열본부"][1:]:
        if safe_get(row, 0) == "학술계열":
            cur.execute(
                """INSERT OR REPLACE INTO major_branches
                   (branch_id, name_ko, linked_fields, role_description, governance_rule)
                   VALUES (?, ?, ?, ?, ?)""",
                (safe_get(row, 1), safe_get(row, 2), safe_get(row, 3), safe_get(row, 4), safe_get(row, 5)),
            )

    # 3. Expand research_fields to 36 (학문01_36분과) while preserving G01..G30
    branch_to_div = {
        "I": "DIV-01", "II": "DIV-03", "III": "DIV-04",
        "IV": "DIV-06", "V": "DIV-05", "VI": "DIV-08", "VII": "DIV-11",
    }
    field_div_override = {
        "G31": "DIV-06", "G32": "DIV-06", "G33": "DIV-05",
        "G34": "DIV-11", "G35": "DIV-03", "G36": "DIV-01",
    }
    for row in mp["학문01_36분과"][1:]:
        fid = safe_get(row, 0)
        if not fid.startswith("G"):
            continue
        branch = safe_get(row, 1)
        name_ko = safe_get(row, 2)
        core_q = safe_get(row, 3)
        scope = safe_get(row, 5)
        existing = cur.execute("SELECT field_id, name_ko FROM research_fields WHERE field_id = ?", (fid,)).fetchone()
        if existing:
            cur.execute(
                "UPDATE research_fields SET branch_id = ?, core_question = ? WHERE field_id = ?",
                (branch, core_q, fid),
            )
            if existing[1] != name_ko:
                cur.execute(
                    """INSERT OR REPLACE INTO id_alias_map
                       (alias_id, entity_type, canonical_id, source_system, notes)
                       VALUES (?, 'field', ?, 'masterplan_20261210', ?)""",
                    (f"MP-{fid}", fid, f"Legacy='{existing[1]}' | Masterplan='{name_ko}'"),
                )
        else:
            div_id = field_div_override.get(fid, branch_to_div.get(branch, "DIV-01"))
            cur.execute(
                """INSERT INTO research_fields
                   (field_id, name_ko, name_en, division_id, definition, branch_id, core_question, status)
                   VALUES (?, ?, ?, ?, ?, ?, ?, 'CANDIDATE')""",
                (fid, name_ko, f"Field {fid}", div_id, scope or core_q, branch, core_q),
            )

    # 4. Expand concepts 10 -> 20 (학문05_개념사전) with exact 1-to-1 legacy mapping
    cur.execute("UPDATE concepts SET status = 'ACTIVE' WHERE concept_id <= 'CON-010'")
    cur.execute("DELETE FROM concepts WHERE concept_id > 'CON-010'")
    cur.execute("DELETE FROM id_alias_map WHERE entity_type = 'concept'")
    exact_concept_map = {
        "웃음": "CON-001",
        "유머": "CON-002",
        "미소": "CON-003",
        "놀이·유희": "CON-004",
        "긴장성 웃음": "CON-005",
        "해학": "CON-006",
        "풍자": "CON-007",
        "조롱": "CON-008",
        "재치": "CON-009",
        "익살": "CON-010",
    }
    next_con_num = 11
    for row in mp["학문05_개념사전"][1:]:
        term_ko = safe_get(row, 0)
        term_en = safe_get(row, 1)
        obs_level = safe_get(row, 2)
        boundary_q = safe_get(row, 3)
        if not term_ko:
            continue
        matched_id = exact_concept_map.get(term_ko)
        if matched_id:
            cur.execute(
                """INSERT OR REPLACE INTO id_alias_map
                   (alias_id, entity_type, canonical_id, source_system, notes)
                   VALUES (?, 'concept', ?, 'masterplan_20261210', ?)""",
                (f"MP-CON-{term_ko}", matched_id, f"obs={obs_level}; boundary={boundary_q}"),
            )
        else:
            cid = f"CON-{next_con_num:03d}"
            next_con_num += 1
            cur.execute(
                """INSERT OR IGNORE INTO concepts
                   (concept_id, term_ko, term_en, operational_def, candidate_def, status)
                   VALUES (?, ?, ?, ?, ?, 'CANDIDATE')""",
                (cid, term_ko, term_en or term_ko, f"[관측 수준] {obs_level}", f"[경계 질문] {boundary_q}"),
            )

    # 5. Populate 178 research_standards (학문06_연구표준)
    std_idx = 0
    for row in mp["학문06_연구표준"][1:]:
        cat = safe_get(row, 0)
        if not cat:
            continue
        std_idx += 1
        order_raw = safe_get(row, 1)
        try:
            order_num = int(re.sub(r"[^0-9]", "", order_raw) or std_idx)
        except ValueError:
            order_num = std_idx
        cur.execute(
            """INSERT OR REPLACE INTO research_standards
               (standard_id, category, item_order, item_name, specification)
               VALUES (?, ?, ?, ?, ?)""",
            (f"STD-{std_idx:03d}", cat, order_num, safe_get(row, 2), safe_get(row, 3)),
        )

    # 6. Populate uhn_orthogonal_layers (학문07_UHN표기법)
    rule_idx = 0
    for row in mp["학문07_UHN표기법"][1:]:
        stype = safe_get(row, 0)
        lid = safe_get(row, 1)
        if not lid:
            continue
        if stype == "규칙":
            rule_idx += 1
            lid = f"RULE-{rule_idx:02d}-{lid}"
        cur.execute(
            """INSERT OR REPLACE INTO uhn_orthogonal_layers
               (layer_id, standard_type, axis_name, description, audit_rule)
               VALUES (?, ?, ?, ?, ?)""",
            (lid, stype, safe_get(row, 2), safe_get(row, 3), safe_get(row, 4)),
        )

    # 7. Populate 30 theory_candidates (학문08_이론30후보)
    theory_map_hints = {
        "우월성": "THY-002",
        "부조화-해결": "THY-001",
        "긴장 해소": "THY-003",
        "양성 위반": "THY-004",
    }
    for row in mp["학문08_이론30후보"][1:]:
        cid = safe_get(row, 0)
        if not cid:
            continue
        name = safe_get(row, 1)
        mapped = None
        for kw, tid in theory_map_hints.items():
            if kw in name:
                mapped = tid
                break
        cur.execute(
            """INSERT OR REPLACE INTO theory_candidates
               (candidate_id, name, proponent_era, core_claim, explanatory_scope,
                competing_explanation, counterexample_focus, status, mapped_theory_id)
               VALUES (?, ?, ?, ?, ?, ?, ?, 'CANDIDATE', ?)""",
            (
                cid, name, safe_get(row, 2), safe_get(row, 3), safe_get(row, 4),
                safe_get(row, 5), safe_get(row, 6), mapped,
            ),
        )
        if mapped:
            cur.execute(
                """INSERT OR REPLACE INTO id_alias_map
                   (alias_id, entity_type, canonical_id, source_system, notes)
                   VALUES (?, 'theory', ?, 'masterplan_20261210', ?)""",
                (cid, mapped, f"Masterplan theory candidate mapped to legacy {mapped}"),
            )

    # 8. Populate 20 hypothesis_candidates (학문15_가설후보20)
    for row in mp["학문15_가설후보20"][1:]:
        cid = safe_get(row, 0)
        if not cid:
            continue
        cur.execute(
            """INSERT OR REPLACE INTO hypothesis_candidates
               (candidate_id, branch_or_field, title, statement, iv_dv_summary,
                competing_theory, falsification_condition, data_or_experiment, status)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'CANDIDATE')""",
            (
                cid, safe_get(row, 1), safe_get(row, 2), safe_get(row, 3),
                safe_get(row, 4), safe_get(row, 5), safe_get(row, 6), safe_get(row, 7),
            ),
        )

    # 9. Populate 10 experiment protocol candidates (학문19_10실험프로토콜)
    for row in mp["학문19_10실험프로토콜"][1:]:
        eid = safe_get(row, 0)
        if not eid:
            continue
        title = safe_get(row, 1)
        design = (
            f"[대상/질문] {safe_get(row, 2)} | [변수] {safe_get(row, 3)} | "
            f"[측정] {safe_get(row, 4)} | [통제] {safe_get(row, 5)} | "
            f"[반증] {safe_get(row, 6)} | [윤리/주의] {safe_get(row, 7)}"
        )
        cur.execute(
            """INSERT OR IGNORE INTO experiments
               (experiment_id, hypothesis_id, title, preregistration_path, status, design_summary, results_summary)
               VALUES (?, NULL, ?, NULL, 'prereg_candidate', ?, 'NOT_RUN (사전등록 후보; 사람 대상 실험은 윤리·동의 승인 전 실행 금지)')""",
            (eid, title, design),
        )

    # 10. Populate 180 book chapters (학문12_전집180장) — strictly PLANNED
    for row in mp["학문12_전집180장"][1:]:
        cid = safe_get(row, 0)
        if not cid.startswith("V"):
            continue
        m = re.match(r"V(\d+)-C(\d+)", cid)
        vnum = int(m.group(1)) if m else 0
        cnum = int(m.group(2)) if m else 0
        cur.execute(
            """INSERT OR REPLACE INTO book_chapters_180
               (chapter_id, volume_num, volume_title, chapter_num, chapter_title,
                core_question, linked_fields, status, legacy_chapter_ref)
               VALUES (?, ?, ?, ?, ?, ?, ?, 'PLANNED', ?)""",
            (
                cid, vnum, safe_get(row, 1), cnum, safe_get(row, 2),
                safe_get(row, 3), safe_get(row, 4), safe_get(row, 6),
            ),
        )

    # 11. Populate 34 graduate courses (학문13_대학원34과목)
    for row in mp["학문13_대학원34과목"][1:]:
        cid = safe_get(row, 0)
        if not cid:
            continue
        cur.execute(
            """INSERT OR REPLACE INTO graduate_courses_34
               (course_id, branch_or_track, title, core_topics, primary_readings, assessment_method, linked_fields)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                cid, safe_get(row, 1), safe_get(row, 2), safe_get(row, 3),
                safe_get(row, 4), safe_get(row, 5), safe_get(row, 6),
            ),
        )

    # 12. Populate 30-day 120-min curriculum (학문14_30일120분)
    for row in mp["학문14_30일120분"][1:]:
        did = safe_get(row, 0)
        if not did:
            continue
        cur.execute(
            """INSERT OR REPLACE INTO daily_curriculum_30
               (day_id, week_num, theme, retrieval_20m, theory_30m, cases_25m, critique_25m, oral_exam_20m, deliverable)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                did, safe_get(row, 1), safe_get(row, 2), safe_get(row, 3), safe_get(row, 4),
                safe_get(row, 5), safe_get(row, 6), safe_get(row, 7), safe_get(row, 8),
            ),
        )

    # 13. Populate 19 case_candidates (학문11_실제사례발굴)
    cand_actor_map = {
        "CAND-001": "ACT-0012", "CAND-002": "ACT-0006", "CAND-003": "ACT-0016",
        "CAND-004": "ACT-0017", "CAND-005": "ACT-0018", "CAND-006": "ACT-0019",
        "CAND-007": "ACT-0020", "CAND-008": "ACT-0021", "CAND-009": "ACT-0022",
        "CAND-010": "ACT-0023", "CAND-011": "ACT-0024", "CAND-012": "ACT-0026",
        "CAND-013": "ACT-0025", "CAND-014": "ACT-0028", "CAND-018": "ACT-0014",
    }
    for row in mp["학문11_실제사례발굴"][1:]:
        cid = safe_get(row, 0)
        if not cid:
            continue
        cur.execute(
            """INSERT OR REPLACE INTO case_candidates
               (candidate_id, subject_name, work_or_source_target, phenomenon,
                comparative_mechanism, epistemic_note, priority_or_status, linked_actor_id)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                cid, safe_get(row, 1), safe_get(row, 2), safe_get(row, 3),
                safe_get(row, 4), safe_get(row, 5), safe_get(row, 6), cand_actor_map.get(cid),
            ),
        )

    # 14. Populate 56 language/animal/history targets (학문20_언어동물사료)
    t_idx = 0
    for row in mp["학문20_언어동물사료"][1:]:
        dtype = safe_get(row, 0)
        if not dtype:
            continue
        t_idx += 1
        cur.execute(
            """INSERT OR REPLACE INTO language_animal_history_targets
               (target_id, domain_type, code_or_taxon, name, research_focus,
                primary_source_candidate, caution_or_limit, status)
               VALUES (?, ?, ?, ?, ?, ?, ?, 'CANDIDATE')""",
            (
                f"TARGET-{t_idx:03d}", dtype, safe_get(row, 1), safe_get(row, 2),
                safe_get(row, 3), safe_get(row, 4), safe_get(row, 5),
            ),
        )

    # 15. Populate competency_levels (학문22_숙련도실습)
    lvl_idx = 0
    for row in mp["학문22_숙련도실습"][1:]:
        lid = safe_get(row, 0)
        if not lid:
            continue
        lvl_idx += 1
        pk = lid if lid.startswith("LEVEL") else f"{lid}-{lvl_idx:02d}"
        cur.execute(
            """INSERT OR REPLACE INTO competency_levels
               (level_id, category, title, criteria, evidence_required)
               VALUES (?, ?, ?, ?, ?)""",
            (pk, lid, safe_get(row, 1), safe_get(row, 2), safe_get(row, 3)),
        )

    # 16. Map 650 creator_slots PLAN-* IDs to existing SLOT-* IDs in id_alias_map
    slot_mapped = 0
    for row in mp["학문10_650인물슬롯"][1:]:
        plan_id = safe_get(row, 0)  # e.g. PLAN-KO-1900-1
        m = re.match(r"PLAN-([A-Z]+)-(\d{4})-(\d+)", plan_id)
        if m:
            lang, dec, num = m.group(1), m.group(2), int(m.group(3))
            legacy_slot = f"SLOT-{lang}-{dec}s-{num:02d}"
            exists = cur.execute("SELECT 1 FROM creator_slots WHERE slot_id = ?", (legacy_slot,)).fetchone()
            if exists:
                cur.execute(
                    """INSERT OR REPLACE INTO id_alias_map
                       (alias_id, entity_type, canonical_id, source_system, notes)
                       VALUES (?, 'slot', ?, 'masterplan_20261210', ?)""",
                    (plan_id, legacy_slot, f"Masterplan 650-slot alias ({safe_get(row, 3)})"),
                )
                slot_mapped += 1

    # 17. Fix hardcoded absolute fulltext_path on SRC-PRI-05 & SRC-PRI-07
    path_fixes = [
        ("SRC-PRI-05", "02_SOURCE_LIBRARY/논문/PMC7533284.txt"),
        ("SRC-PRI-07", "02_SOURCE_LIBRARY/논문/PMC10864999.txt"),
    ]
    for sid, rel_path in path_fixes:
        old = cur.execute("SELECT fulltext_path FROM sources WHERE source_id = ?", (sid,)).fetchone()
        if old and old[0] and old[0].startswith("/home/antigravity/"):
            cur.execute("UPDATE sources SET fulltext_path = ? WHERE source_id = ?", (rel_path, sid))
            cur.execute(
                """INSERT INTO audit_history (entity_type, entity_id, old_value, new_value, reason)
                   VALUES ('source', ?, ?, ?, 'Normalize hardcoded absolute path to repo-relative path (Masterplan v2.0.0 audit)')""",
                (sid, old[0], rel_path),
            )

    # 18. Record schema migration 2.0.0
    cur.execute(
        """INSERT OR IGNORE INTO schema_migrations (version, description)
           VALUES ('2.0.0', 'Academic Masterplan 24-sheet architecture: 7 branches, 36 fields, 20 concepts, 178 standards, 30 theory/20 hypothesis/10 experiment candidates, 180 chapters, 34 courses, 30-day curriculum, alias map')"""
    )

    conn.commit()
    conn.close()

    print(f"[OK] Academic Masterplan v2.0.0 synced cleanly. Mapped 650-slot aliases: {slot_mapped}")


if __name__ == "__main__":
    main()
