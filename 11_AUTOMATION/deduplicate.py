#!/usr/bin/env python3
"""
deduplicate.py — DOI, URL, 제목 기반 중복 검사 및 보고 스크립트 (AI 호출 0회)
"""
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "12_DATABASE" / "gelotology.sqlite"


def check_duplicates() -> None:
    conn = sqlite3.connect(DB_PATH)
    dup_titles = conn.execute(
        """SELECT LOWER(TRIM(title)) AS norm_title, COUNT(*) AS cnt, GROUP_CONCAT(source_id)
           FROM sources GROUP BY norm_title HAVING cnt > 1"""
    ).fetchall()
    dup_urls = conn.execute(
        """SELECT url, COUNT(*) AS cnt, GROUP_CONCAT(source_id)
           FROM sources WHERE url IS NOT NULL AND url != ''
           GROUP BY url HAVING cnt > 1"""
    ).fetchall()
    dup_cases = conn.execute(
        """SELECT LOWER(TRIM(title)) AS norm_title, COUNT(*) AS cnt, GROUP_CONCAT(case_id)
           FROM cases GROUP BY norm_title HAVING cnt > 1"""
    ).fetchall()
    conn.close()

    print("=== Deduplication Report ===")
    print(f"Duplicate source titles: {len(dup_titles)}")
    for row in dup_titles:
        print("  ", row)
    print(f"Duplicate source URLs: {len(dup_urls)}")
    for row in dup_urls:
        print("  ", row)
    print(f"Duplicate case titles: {len(dup_cases)}")
    for row in dup_cases:
        print("  ", row)


if __name__ == "__main__":
    check_duplicates()
