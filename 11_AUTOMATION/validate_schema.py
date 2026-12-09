#!/usr/bin/env python3
"""
validate_schema.py — SQLite DB 무결성, UHN 18축 규격, 출처 연결 검증기 (AI 호출 0회)
"""
import json
import sqlite3
import sys
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "12_DATABASE" / "gelotology.sqlite"
REQUIRED_AXES = [f"U{i:02d}" for i in range(1, 19)]
VALID_STATUSES = {"observed", "reported", "inferred", "unverified", "not_applicable", "disputed"}


def validate() -> int:
    if not DB_PATH.exists():
        print(f"[FAIL] Database not found: {DB_PATH}")
        return 1

    conn = sqlite3.connect(DB_PATH)
    fk_issues = conn.execute("PRAGMA foreign_key_check").fetchall()
    if fk_issues:
        print(f"[FAIL] Foreign key violations: {fk_issues}")
        return 1

    errors = []
    # Check UHN analyses
    rows = conn.execute("SELECT analysis_id, case_id, axes_json FROM uhn_analyses").fetchall()
    for aid, cid, axes_raw in rows:
        try:
            axes = json.loads(axes_raw)
        except json.JSONDecodeError as e:
            errors.append(f"{aid} ({cid}): invalid JSON ({e})")
            continue
        for ax in REQUIRED_AXES:
            if ax not in axes:
                errors.append(f"{aid} ({cid}): missing axis {ax}")
            else:
                st = axes[ax].get("status")
                if st not in VALID_STATUSES:
                    errors.append(f"{aid} ({cid}): invalid status '{st}' in {ax}")

    # Check cases without sources (except thought_experiment / direct_experiment)
    unlinked = conn.execute(
        """SELECT case_id, record_nature FROM cases
           WHERE source_id IS NULL AND record_nature NOT IN ('thought_experiment', 'direct_experiment')"""
    ).fetchall()
    for cid, nature in unlinked:
        errors.append(f"Case {cid} ({nature}) has no linked source_id")

    # Summary counts
    counts = {}
    for tbl in ["research_divisions", "research_fields", "sources", "cases", "uhn_analyses", "concepts", "hypotheses", "theories", "patterns", "search_logs"]:
        counts[tbl] = conn.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]

    src_status = dict(conn.execute("SELECT source_status, COUNT(*) FROM sources GROUP BY source_status").fetchall())
    case_ep = dict(conn.execute("SELECT epistemic_type, COUNT(*) FROM cases GROUP BY epistemic_type").fetchall())

    conn.close()

    print("=== Schema & Data Validation ===")
    for k, v in counts.items():
        print(f"  {k}: {v}")
    print("  sources_by_status:", src_status)
    print("  cases_by_epistemic_type:", case_ep)

    if errors:
        print(f"[WARN/FAIL] {len(errors)} validation issues:")
        for e in errors:
            print("  -", e)
        return 1

    print("[PASS] All foreign keys, UHN 18-axis records, and source links are valid.")
    return 0


if __name__ == "__main__":
    sys.exit(validate())
