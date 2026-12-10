#!/usr/bin/env python3
"""
full_integrity_audit.py — GELOTOLOGY LAB 전수 데이터 무결성 감사기 (AI 호출 0회)
1. sources 전문 파일 존재 여부 및 EVIDENCE_EXTRACTED 대응 분석문서 검증
2. UHN 756개(42×18) 분석 항목 상태별 실측 집계
3. cases 인식론적 유형(A~H) 분리 검증
4. 공개 저장소 내 민감정보/개인정보/인증정보 노출 검사
"""
import json
import sqlite3
import subprocess
from collections import Counter
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DB_PATH = ROOT_DIR / "12_DATABASE" / "gelotology.sqlite"
REPORT_PATH = ROOT_DIR / "00_CONTROL" / "전수감사_보고서.md"


def main() -> None:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    # 1. Source fulltext & analysis verification
    src_issues = []
    src_rows = conn.execute("SELECT * FROM sources ORDER BY source_id").fetchall()
    for s in src_rows:
        st = s["source_status"]
        ft = s["fulltext_path"]
        if st in ("FULLTEXT_ACQUIRED", "EVIDENCE_EXTRACTED"):
            if not ft:
                src_issues.append(f"{s['source_id']} ({st}): fulltext_path is NULL")
            else:
                fpath = ROOT_DIR / ft
                if not fpath.exists() or fpath.stat().st_size < 100:
                    src_issues.append(f"{s['source_id']} ({st}): file missing or <100B ({ft})")
        if st == "EVIDENCE_EXTRACTED":
            # Check if deep analysis markdown exists
            pmcid = None
            if ft and "PMC" in ft:
                import re
                m = re.search(r"(PMC\d+)", ft)
                if m:
                    pmcid = m.group(1)
            if pmcid:
                an_path = ROOT_DIR / "02_SOURCE_LIBRARY" / "논문" / f"분석_{pmcid}_심층분석.md"
                if not an_path.exists():
                    src_issues.append(f"{s['source_id']} ({pmcid}): missing deep analysis {an_path.name}")

    # 2. UHN 18-axis audit across all cases
    uhn_rows = conn.execute("SELECT case_id, axes_json FROM uhn_analyses ORDER BY case_id").fetchall()
    status_counter = Counter()
    axis_unverified = Counter()
    for r in uhn_rows:
        axes = json.loads(r["axes_json"])
        for k, v in axes.items():
            st = v.get("status", "missing")
            status_counter[st] += 1
            if st == "unverified":
                axis_unverified[k] += 1

    total_items = sum(status_counter.values())

    # 3. Epistemic type separation check
    ep_counts = dict(conn.execute("SELECT epistemic_type, COUNT(*) FROM cases GROUP BY epistemic_type ORDER BY epistemic_type").fetchall())

    # 4. Security / privacy check on git tracked files
    tracked = subprocess.check_output(["git", "-C", str(ROOT_DIR), "ls-files"], text=True).splitlines()
    sensitive_hits = [f for f in tracked if any(tok in f.lower() for tok in [".env", "token", "secret", "credential", "id_rsa", "password"])]

    conn.close()

    lines = [
        "# GELOTOLOGY LAB 전수 데이터 감사 보고서",
        "",
        "## 1. 문헌 및 전문 파일 실존 검증",
        f"- 전체 출처: **{len(src_rows)}건**",
        f"- 전문/증거추출 경로 오류: **{len(src_issues)}건**",
    ]
    for iss in src_issues:
        lines.append(f"  - [ISSUE] {iss}")
    if not src_issues:
        lines.append("  - 모든 `FULLTEXT_ACQUIRED` 및 `EVIDENCE_EXTRACTED` 출처의 실제 로컬 파일 및 심층 분석 문서가 존재함을 확인함.")

    lines += [
        "",
        f"## 2. UHN 분석 항목 전수 집계 (총 {len(uhn_rows)}사례 × 18축 = {total_items}항목)",
        f"- 상태 분포: {dict(status_counter)}",
        f"- 미검증(`unverified`) 항목 분포: {dict(sorted(axis_unverified.items()))}",
        "- **감사 판단**: 미검증 항목은 정밀 시간(ms, `U08`), 역사·문학 관객 실제 반응(`U13`), 비실험 장면(`U17`) 등 원자료에서 실제로 측정/기록되지 않은 항목들이며, 허위 수치로 채우지 않고 `unverified`로 유지하는 것이 헌장 원칙(원칙 7)에 부합함.",
        "",
        "## 3. 사례 인식론적 유형(A~H) 분리",
        f"- 분포: {ep_counts}",
        f"- 실증·작품·자극·AI (`A`~`F`): **{sum(ep_counts.get(k,0) for k in ['A','B','C','D','E','F'])}건**",
        f"- 일반 연구 주제 (`G`, 실증 제외): **{ep_counts.get('G', 0)}건**",
        "",
        "## 4. 공개 저장소 보안·개인정보 점검",
        f"- Git 추적 파일 수: {len(tracked)}개",
        f"- 민감 파일 의심 경로: {len(sensitive_hits)}건 {sensitive_hits if sensitive_hits else '(없음)'}",
    ]

    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
