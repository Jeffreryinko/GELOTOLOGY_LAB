#!/usr/bin/env python3
"""
collect_sources.py — OpenAlex 및 Crossref 공개 API를 통한 실제 문헌 메타데이터 수집기
원칙:
- DOI/URL/저자/연도를 절대 임의 생성하지 않는다.
- API 응답에서 실제로 확인된 서지 정보만 SQLite `sources` 테이블에 저장한다.
- 모든 검색 활동은 `search_logs` 테이블에 자동 기록한다.
"""
import argparse
import json
import sqlite3
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "12_DATABASE" / "gelotology.sqlite"
USER_AGENT = "GelotologyLab/1.0 (mailto:research@gelotology.local)"


def fetch_openalex(query: str, per_page: int = 5) -> list[dict]:
    params = urllib.parse.urlencode({"search": query, "per-page": per_page})
    url = f"https://api.openalex.org/works?{params}"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    results = []
    for item in data.get("results", []):
        doi = item.get("doi") or ""
        if doi.startswith("https://doi.org/"):
            doi = doi.replace("https://doi.org/", "")
        authors = ", ".join(
            a.get("author", {}).get("display_name", "")
            for a in item.get("authorships", [])[:5]
            if a.get("author", {}).get("display_name")
        ) or "Unknown"
        venue = (item.get("primary_location") or {}).get("source") or {}
        venue_name = venue.get("display_name") or ""
        is_oa = bool((item.get("open_access") or {}).get("is_oa"))
        results.append({
            "title": item.get("title") or "Untitled",
            "authors": authors,
            "year": item.get("publication_year"),
            "venue": venue_name,
            "doi": doi or None,
            "url": item.get("id") or (f"https://doi.org/{doi}" if doi else ""),
            "source_type": "paper",
            "access_scope": "abstract_only",
            "notes": f"OpenAlex OA={is_oa}; cited_by_count={item.get('cited_by_count', 0)}"
        })
    return results


def fetch_crossref(query: str, rows: int = 5) -> list[dict]:
    params = urllib.parse.urlencode({"query": query, "rows": rows})
    url = f"https://api.crossref.org/works?{params}"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    results = []
    for item in data.get("message", {}).get("items", []):
        doi = item.get("DOI") or ""
        title_list = item.get("title") or []
        title = title_list[0] if title_list else "Untitled"
        authors_list = item.get("author") or []
        authors = ", ".join(
            f"{a.get('given', '')} {a.get('family', '')}".strip()
            for a in authors_list[:5]
            if a.get("family") or a.get("given")
        ) or "Unknown"
        issued = (item.get("issued") or {}).get("date-parts") or [[None]]
        year = issued[0][0] if issued and issued[0] else None
        venue_list = item.get("container-title") or []
        venue = venue_list[0] if venue_list else ""
        results.append({
            "title": title,
            "authors": authors,
            "year": year,
            "venue": venue,
            "doi": doi or None,
            "url": item.get("URL") or (f"https://doi.org/{doi}" if doi else ""),
            "source_type": "paper",
            "access_scope": "abstract_only",
            "notes": f"Crossref type={item.get('type', 'unknown')}"
        })
    return results


def next_source_id(conn: sqlite3.Connection) -> str:
    cur = conn.execute("SELECT source_id FROM sources ORDER BY source_id DESC LIMIT 1")
    row = cur.fetchone()
    if not row:
        return "SRC-0001"
    num = int(row[0].split("-")[1]) + 1
    return f"SRC-{num:04d}"


def run_search(query: str, purpose: str, language: str = "en", limit: int = 5, db: str = "crossref") -> None:
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    used_db = db
    try:
        if db == "openalex":
            items = fetch_openalex(query, per_page=limit)
        else:
            items = fetch_crossref(query, rows=limit)
    except Exception as exc:
        log_id = f"LOG-{datetime.now().strftime('%Y%m%d%H%M%S%f')[:18]}"
        conn.execute(
            """INSERT INTO search_logs (log_id, database_name, language, query, purpose, result_count, notes)
               VALUES (?, ?, ?, ?, ?, 0, ?)""",
            (log_id, used_db, language, query, purpose, f"API error: {exc}"),
        )
        conn.commit()
        conn.close()
        print(f"[ERROR] {used_db} query failed: {exc}")
        return

    selected = 0
    excluded = 0
    for it in items:
        if it["doi"]:
            exists = conn.execute("SELECT 1 FROM sources WHERE doi = ?", (it["doi"],)).fetchone()
            if exists:
                excluded += 1
                continue
        else:
            exists = conn.execute("SELECT 1 FROM sources WHERE title = ?", (it["title"],)).fetchone()
            if exists:
                excluded += 1
                continue

        sid = next_source_id(conn)
        conn.execute(
            """INSERT INTO sources (source_id, title, authors, year, venue, doi, url, source_type, access_scope, citation_text, notes)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                sid,
                it["title"],
                it["authors"],
                it["year"],
                it["venue"],
                it["doi"],
                it["url"],
                it["source_type"],
                it["access_scope"],
                f"{it['authors']} ({it['year']}). {it['title']}. {it['venue']}.",
                it["notes"],
            ),
        )
        selected += 1

    log_id = f"LOG-{datetime.now().strftime('%Y%m%d%H%M%S%f')[:18]}"
    conn.execute(
        """INSERT INTO search_logs (log_id, database_name, language, query, purpose, result_count, selected_count, excluded_count, exclusion_reason, full_text_checked)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0)""",
        (log_id, used_db, language, query, purpose, len(items), selected, excluded, "Duplicate DOI/title" if excluded else ""),
    )
    conn.commit()
    conn.close()
    print(f"[OK] ({used_db}) Query='{query}' -> fetched={len(items)}, inserted={selected}, skipped_dup={excluded}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--query", required=True)
    parser.add_argument("--purpose", default="Literature survey")
    parser.add_argument("--lang", default="en")
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--db", default="crossref", choices=["crossref", "openalex"])
    args = parser.parse_args()
    run_search(args.query, args.purpose, args.lang, args.limit, args.db)
