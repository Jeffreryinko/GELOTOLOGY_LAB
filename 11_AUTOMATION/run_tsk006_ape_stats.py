#!/usr/bin/env python3
"""
run_tsk006_ape_stats.py — TSK-006: Laumer et al.(2024) 142건 유인원 원자료 가설 검증(카이제곱/피셔) 및 개별 사건 3건 추가 (AI 호출 0회)
"""
import json
import math
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_ape_rawdata import parse_xlsx

ROOT_DIR = Path(__file__).resolve().parent.parent
XLSX_PATH = ROOT_DIR / "08_EXPERIMENTS" / "원본데이터" / "rspb20232345_si_003.xlsx"
DB_PATH = ROOT_DIR / "12_DATABASE" / "gelotology.sqlite"
OUT_MD = ROOT_DIR / "08_EXPERIMENTS" / "분석결과" / "TSK006_유인원_가설검증_통계.md"


def chi2_2x2(a: int, b: int, c: int, d: int) -> tuple[float, float]:
    n = a + b + c + d
    if n == 0 or (a + b) == 0 or (c + d) == 0 or (a + c) == 0 or (b + d) == 0:
        return 0.0, 1.0
    num = n * ((a * d - b * c) ** 2)
    den = (a + b) * (c + d) * (a + c) * (b + d)
    chi2 = num / den
    # 1 df p-value using erfc
    p = math.erfc(math.sqrt(chi2 / 2.0))
    return chi2, p


def main() -> None:
    rows = parse_xlsx(XLSX_PATH)
    headers = rows[0]
    data = rows[1:]
    idx = {h: i for i, h in enumerate(headers)}

    def val(r, col):
        i = idx[col]
        return r[i] if i < len(r) else ""

    # Test 1: Actor_play_signal (1 vs 0) -> Target_1stPlayAffiliation (1 vs 0)
    a1 = sum(1 for r in data if val(r, "Actor_play_signal") == "1" and val(r, "Target_1stPlayAffiliation") == "1")
    b1 = sum(1 for r in data if val(r, "Actor_play_signal") == "1" and val(r, "Target_1stPlayAffiliation") == "0")
    c1 = sum(1 for r in data if val(r, "Actor_play_signal") == "0" and val(r, "Target_1stPlayAffiliation") == "1")
    d1 = sum(1 for r in data if val(r, "Actor_play_signal") == "0" and val(r, "Target_1stPlayAffiliation") == "0")
    chi1, p1 = chi2_2x2(a1, b1, c1, d1)

    # Test 2: Actor_play_signal (1 vs 0) -> mutual_enjoyment (1 vs 0)
    a2 = sum(1 for r in data if val(r, "Actor_play_signal") == "1" and val(r, "mutual_enjoyment") == "1")
    b2 = sum(1 for r in data if val(r, "Actor_play_signal") == "1" and val(r, "mutual_enjoyment") == "0")
    c2 = sum(1 for r in data if val(r, "Actor_play_signal") == "0" and val(r, "mutual_enjoyment") == "1")
    d2 = sum(1 for r in data if val(r, "Actor_play_signal") == "0" and val(r, "mutual_enjoyment") == "0")
    chi2_val, p2 = chi2_2x2(a2, b2, c2, d2)

    # Test 3: Actor_age (adult vs juvenile) -> Hitting (1 vs 0)
    a3 = sum(1 for r in data if val(r, "Actor_age") == "adult" and val(r, "Hitting") == "1")
    b3 = sum(1 for r in data if val(r, "Actor_age") == "adult" and val(r, "Hitting") == "0")
    c3 = sum(1 for r in data if val(r, "Actor_age") == "juvenile" and val(r, "Hitting") == "1")
    d3 = sum(1 for r in data if val(r, "Actor_age") == "juvenile" and val(r, "Hitting") == "0")
    chi3, p3 = chi2_2x2(a3, b3, c3, d3)

    # Test 4: Target_relaxed (relaxed vs notrelaxed) -> mutual_enjoyment (1 vs 0)
    a4 = sum(1 for r in data if val(r, "Target_relaxed") == "relaxed" and val(r, "mutual_enjoyment") == "1")
    b4 = sum(1 for r in data if val(r, "Target_relaxed") == "relaxed" and val(r, "mutual_enjoyment") == "0")
    c4 = sum(1 for r in data if val(r, "Target_relaxed") == "notrelaxed" and val(r, "mutual_enjoyment") == "1")
    d4 = sum(1 for r in data if val(r, "Target_relaxed") == "notrelaxed" and val(r, "mutual_enjoyment") == "0")
    chi4, p4 = chi2_2x2(a4, b4, c4, d4)

    report = f"""# TSK-006 유인원 원자료(n=142) 가설 검증 통계 보고서

- **원자료**: `08_EXPERIMENTS/원본데이터/rspb20232345_si_003.xlsx` (142건)
- **분석 도구**: 순수 Python 카이제곱(2×2, df=1) 검정 (반복 측정/개체 랜덤효과 미보정 탐색적 검정이므로 해석 시 유의)

## 1. 검정 결과 요약
1. **도발자의 놀이 신호(`Actor_play_signal`) → 대상자의 첫 친화/놀이 반응(`Target_1stPlayAffiliation`)**:
   - Play Signal=1: 친화 {a1}/{a1+b1} ({100*a1/(a1+b1):.1f}%), Play Signal=0: 친화 {c1}/{c1+d1} ({100*c1/(c1+d1):.1f}%)
   - `χ² = {chi1:.3f}, p = {p1:.5f}`
2. **도발자의 놀이 신호(`Actor_play_signal`) → 상호 즐거움(`mutual_enjoyment`)**:
   - Play Signal=1: 즐거움 {a2}/{a2+b2} ({100*a2/(a2+b2):.1f}%), Play Signal=0: 즐거움 {c2}/{c2+d2} ({100*c2/(c2+d2):.1f}%)
   - `χ² = {chi2_val:.3f}, p = {p2:.5f}`
3. **연령(`Actor_age`) → 때리기(`Hitting`) 비율 (성체 자기 핸디캡 검토)**:
   - 성체(adult): 때리기 {a3}/{a3+b3} ({100*a3/(a3+b3):.1f}%), 어린 개체(juvenile): 때리기 {c3}/{c3+d3} ({100*c3/(c3+d3):.1f}%)
   - `χ² = {chi3:.3f}, p = {p3:.5f}`
4. **대상자의 사전 이완 상태(`Target_relaxed`) → 상호 즐거움(`mutual_enjoyment`)**:
   - 이완(relaxed): 즐거움 {a4}/{a4+b4} ({100*a4/(a4+b4):.1f}%), 비이완(notrelaxed): 즐거움 {c4}/{c4+d4} ({100*c4/(c4+d4):.1f}%)
   - `χ² = {chi4:.3f}, p = {p4:.5f}`
"""
    OUT_MD.write_text(report, encoding="utf-8")
    print(report)

    # Extract 3 new individual observed events (Bonobo, Gorilla, Adult Chimp)
    bon_row = next(r for r in data if val(r, "Species") == "b")
    gor_row = next(r for r in data if val(r, "Species") == "g")
    adult_chimp = next(r for r in data if val(r, "Species") == "c" and val(r, "Actor_age") == "adult")

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")

    def make_axes(ev_row):
        d = {f"U{i:02d}": {"label": f"U{i:02d}", "value": None, "status": "unverified"} for i in range(1, 19)}
        d["U01"] = {"label": "원본 자료", "value": f"rspb20232345_si_003.xlsx Event {val(ev_row, 'Event number')} ({val(ev_row, 'Clip title')})", "status": "observed"}
        d["U02"] = {"label": "행위자 및 수용자", "value": f"{val(ev_row, 'Actor_name')}({val(ev_row, 'Actor_age')}) -> {val(ev_row, 'Recipient_name')}({val(ev_row, 'Recipient_age')})", "status": "observed"}
        d["U08"] = {"label": "시간 구조", "value": f"Start={val(ev_row, 'Start')}, End={val(ev_row, 'End')}, Dur={val(ev_row, 'Duration')}", "status": "observed"}
        d["U09"] = {"label": "신체와 음향", "value": f"Actor_play_signal={val(ev_row, 'Actor_play_signal')}, look_reaction={val(ev_row, 'look_reaction')}", "status": "observed"}
        d["U13"] = {"label": "표현 및 실제 반응", "value": f"1stPlayAffil={val(ev_row, 'Target_1stPlayAffiliation')}, mutual_enjoyment={val(ev_row, 'mutual_enjoyment')}", "status": "observed"}
        d["U18"] = {"label": "증거와 불확실성", "value": "Figshare 원자료 행 직접 추출", "status": "observed"}
        return json.dumps(d, ensure_ascii=False)

    new_ind = [
        ("COR-C-009", "C", f"개별 관찰 사건: 보노보 {val(bon_row,'Actor_name')}→{val(bon_row,'Recipient_name')} (Event {val(bon_row,'Event number')})", "T3", "observed_real",
         f"원자료 Event {val(bon_row,'Event number')} ({val(bon_row,'Clip title')}): 보노보 {val(bon_row,'Actor_age')}→{val(bon_row,'Recipient_age')} 장난 놀림.",
         "SRC-PRI-07", "DIV-02", "A", f"rspb20232345_si_003.xlsx Event {val(bon_row,'Event number')}", make_axes(bon_row)),
        ("COR-C-010", "C", f"개별 관찰 사건: 고릴라 {val(gor_row,'Actor_name')}→{val(gor_row,'Recipient_name')} (Event {val(gor_row,'Event number')})", "T3", "observed_real",
         f"원자료 Event {val(gor_row,'Event number')} ({val(gor_row,'Clip title')}): 고릴라 {val(gor_row,'Actor_age')}→{val(gor_row,'Recipient_age')} 장난 놀림.",
         "SRC-PRI-07", "DIV-02", "A", f"rspb20232345_si_003.xlsx Event {val(gor_row,'Event number')}", make_axes(gor_row)),
        ("COR-C-011", "C", f"개별 관찰 사건: 성체 침팬지 {val(adult_chimp,'Actor_name')}→{val(adult_chimp,'Recipient_name')} (Event {val(adult_chimp,'Event number')})", "T3", "observed_real",
         f"원자료 Event {val(adult_chimp,'Event number')} ({val(adult_chimp,'Clip title')}): 성체 침팬지의 어린 개체 대상 놀림.",
         "SRC-PRI-07", "DIV-02", "A", f"rspb20232345_si_003.xlsx Event {val(adult_chimp,'Event number')}", make_axes(adult_chimp)),
    ]
    for cid, ctype, title, tier, nature, summary, sid, did, etype, loc, ax in new_ind:
        conn.execute("INSERT OR IGNORE INTO cases (case_id, corpus_type, title, tier, record_nature, summary, source_id, primary_division_id, epistemic_type, traceable_locator) VALUES (?,?,?,?,?,?,?,?,?,?)",
                     (cid, ctype, title, tier, nature, summary, sid, did, etype, loc))
        conn.execute("INSERT OR IGNORE INTO uhn_analyses (analysis_id, case_id, uhn_version, axes_json, analyst) VALUES (?,?,?,?,?)",
                     (f"UHN-{cid}", cid, "1.0", ax, "GELOTOLOGY_LAB_TSK006"))

    conn.execute("UPDATE research_tasks SET status='COMPLETED', output_files=?, findings_summary=? WHERE task_id='TSK-006'",
                 (str(OUT_MD), f"Actor_play_signal->1stPlayAffil p={p1:.5f}; ->mutual_enjoyment p={p2:.5f}; +3 individual A-cases"))
    conn.commit()
    conn.close()


if __name__ == "__main__":
    main()
