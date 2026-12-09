#!/usr/bin/env python3
"""
build_daily_report.py — SQLite DB 실측 데이터를 기반으로 일일 연구 현황 요약 생성
"""
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "12_DATABASE" / "gelotology.sqlite"


def main() -> None:
    conn = sqlite3.connect(DB_PATH)
    print("=== GELOTOLOGY LAB REAL-TIME DB METRICS ===")
    cases_by_corpus = conn.execute(
        "SELECT corpus_type, COUNT(*) FROM cases GROUP BY corpus_type ORDER BY corpus_type"
    ).fetchall()
    print("Cases by Corpus:", dict(cases_by_corpus))
    cases_by_tier = conn.execute(
        "SELECT tier, COUNT(*) FROM cases GROUP BY tier ORDER BY tier"
    ).fetchall()
    print("Cases by Tier:", dict(cases_by_tier))
    sources_scope = conn.execute(
        "SELECT access_scope, COUNT(*) FROM sources GROUP BY access_scope"
    ).fetchall()
    print("Sources by Access Scope:", dict(sources_scope))
    hyp_status = conn.execute(
        "SELECT status, COUNT(*) FROM hypotheses GROUP BY status"
    ).fetchall()
    print("Hypotheses by Status:", dict(hyp_status))
    conn.close()


if __name__ == "__main__":
    main()
