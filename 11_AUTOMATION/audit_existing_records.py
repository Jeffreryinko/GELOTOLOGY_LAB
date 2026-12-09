#!/usr/bin/env python3
"""
audit_existing_records.py — DAY 01 학술 감사:
1. 기존 출처(sources)의 8단계 상태 정직한 재분류 (초록 미확보 자료는 METADATA_VERIFIED로 강등)
2. 기존 20개 사례의 인식론적 유형(A~H) 재분류 및 미확인 관객 반응 UNKNOWN(unverified) 정정
3. 기존 가설(HY-001~003) 및 반례(CNT-001~002)의 선행연구 대조 감사 및 이력 보존
"""
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "12_DATABASE" / "gelotology.sqlite"


def main() -> None:
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")

    # 1. Reclassify non-priority sources honestly
    conn.execute(
        """UPDATE sources SET source_status = 'METADATA_VERIFIED',
           verified_date = '2026-12-09',
           access_notes = COALESCE(access_notes, 'Metadata fetched via Crossref/arXiv; abstract not yet retrieved/reviewed.')
           WHERE source_id GLOB 'SRC-[0-9]*' AND (abstract_text IS NULL OR abstract_text = '') AND source_status = 'DISCOVERED'"""
    )
    conn.execute(
        """UPDATE sources SET source_status = 'FULLTEXT_ACQUIRED', verified_date = '2026-12-09',
           access_notes = 'Internal GELOTOLOGY LAB observation/experiment record.'
           WHERE source_id IN ('SRC-OBS-01','SRC-OBS-02','SRC-OBS-03','SRC-OBS-06','SRC-OBS-07','SRC-OBS-08','SRC-OBS-09')"""
    )
    conn.execute(
        """UPDATE sources SET source_status = 'METADATA_VERIFIED', verified_date = '2026-12-09',
           access_notes = 'Secondary historical/film reference; primary audience recording unavailable.'
           WHERE source_id IN ('SRC-ARC-01','SRC-OBS-04','SRC-OBS-05','SRC-OBS-10')"""
    )

    # 2. Reclassify existing 20 cases into Epistemic Types A-H
    case_updates = [
        ("COR-F-001", "B", "Provine (1993) Ethology 95(4):291-298 (n=1,200 episodes aggregate)"),
        ("COR-C-001", "B", "Davila Ross et al. (2009) Curr Biol 19(13):1106-1111"),
        ("COR-C-002", "B", "Burgdorf & Panksepp (2005) Behav Genet 35:67-72"),
        ("COR-C-003", "B", "Bekoff (1974) BioScience 24(4):225-230"),
        ("COR-C-004", "B", "Schwing et al. (2017) Curr Biol 27(6):R213-R214"),
        ("COR-E-001", "B", "McGraw & Warren (2010) Psychol Sci 21(8):1141-1149"),
        ("COR-B-002", "C", "Philogelos (4th-5th c. CE), Scholastikos joke #2"),
        ("COR-A-001", "D", "The General (1926), railroad tie/cannonball scene (archive.org)"),
        ("COR-I-001", "D", "Modern Times (1936), assembly line nut-tightening scene (archive.org)"),
        ("COR-D-001", "E", "GELOTOLOGY LAB Korean homophone ('배') translation stimulus"),
        ("COR-L-001", "E", "GELOTOLOGY LAB 5-stage translation pilot stimulus"),
        ("COR-K-001", "F", "GELOTOLOGY LAB LLM cliché joke output"),
        ("COR-B-001", "G", "General topic: Roman rhetorical humor norms (needs specific Cicero passage)"),
        ("COR-H-001", "G", "General clinical condition: PBA (needs specific patient case report)"),
        ("COR-A-002", "G", "General genre: Korean Madanggeuk/Pansori satire (needs specific scene)"),
        ("COR-G-001", "G", "General developmental phenomenon: Infant peek-a-boo"),
        ("COR-E-002", "G", "General phenomenological counterexample template (needs timestamped log)"),
        ("COR-E-003", "G", "General phenomenological boundary template: Black humor ambivalence"),
        ("COR-F-002", "G", "General social phenomenon: Asymmetric power workplace laughter"),
        ("COR-J-001", "G", "General digital phenomenon: Meme context collapse (needs specific meme URL)"),
    ]
    for cid, etype, loc in case_updates:
        conn.execute(
            "UPDATE cases SET epistemic_type = ?, traceable_locator = ? WHERE case_id = ?",
            (etype, loc, cid),
        )

    # Set unverified historical/film audience responses honestly to 'unverified' (UNKNOWN)
    for cid in ("COR-A-001", "COR-I-001", "COR-B-001", "COR-B-002", "COR-A-002"):
        conn.execute(
            """UPDATE case_responses
               SET laughter_occurred = 'unverified', felt_amusement = 'unverified', evidence_status = 'unverified',
                   expression_observed = 'UNKNOWN (당대 실제 관객 웃음 음향/반응 직접 기록 미확인)'
               WHERE case_id = ?""",
            (cid,),
        )

    # 3. Audit HY-001..003 and CNT-001..002 with full audit_history
    audits = [
        ("hypothesis", "HY-001", "status=refined", "status=revised (existing_knowledge_synthesis)",
         "선행연구(Provine 1993; Goel & Dolan 2001; PBA 임상 문헌)에서 이미 확립된 신경학적·행동적 해리 현상임. 신규 발견이 아니라 '기존 지식 통합 가설'로 재분류."),
        ("hypothesis", "HY-002", "status=idea", "status=idea (literature_extension: Suls 1972 / Predictive Processing)",
         "Suls(1972) 부조화-해결 모델의 확장 가설로 유지하되, 예측 오차 임계치 정량화가 필요함을 명시."),
        ("hypothesis", "HY-003", "status=idea", "status=idea (literature_extension: Attardo/Raskin GTVH)",
         "언어유머 번역 이론(Attardo 2002 등)의 선행연구와 중첩되므로 음운-스크립트 붕괴율 정량 테스트로 범위 한정."),
        ("counter_example", "CNT-001", "classification=unverified", "classification=boundary_case",
         "Provine(1993)의 비유머 일상 웃음(COR-F-001)은 유머 이해 이론(THY-001)의 원래 적용 범위(농담/유머 자극) 밖의 현상이므로, 이론 내부 반증이 아니라 '웃음 ≠ 유머'를 보여주는 경계 사례로 재분류."),
        ("counter_example", "CNT-002", "classification=unverified", "classification=boundary_case",
         "유인원 간지럼 놀이(COR-C-001)는 언어적 유머가 아닌 신체적 놀이 발성이므로 우월성 이론(THY-002)의 적용 범위 밖 경계 사례로 재분류."),
    ]
    for etype, eid, old_v, new_v, reason in audits:
        exists = conn.execute(
            "SELECT 1 FROM audit_history WHERE entity_type=? AND entity_id=? AND new_value=?",
            (etype, eid, new_v),
        ).fetchone()
        if not exists:
            conn.execute(
                "INSERT INTO audit_history (entity_type, entity_id, old_value, new_value, reason) VALUES (?, ?, ?, ?, ?)",
                (etype, eid, old_v, new_v, reason),
            )

    conn.execute(
        "UPDATE hypotheses SET status = 'revised', evidence_notes = COALESCE(evidence_notes, '') || ' [AUDIT: 기존 선행연구(Provine 1993, Goel & Dolan 2001, PBA)에서 이미 확립된 해리 현상의 통합 재구성]' WHERE hypothesis_id = 'HY-001'"
    )
    conn.execute(
        "UPDATE counter_examples SET classification = 'boundary_case', audit_notes = '유머 이해 이론 적용 범위 밖의 비유머/비언어 웃음 경계 사례' WHERE counter_id IN ('CNT-001', 'CNT-002')"
    )

    conn.commit()
    conn.close()
    print("[OK] Completed Step 2 (sources), Step 4 (cases A-H & UNKNOWN), and Step 7 (HY/CNT audit).")


if __name__ == "__main__":
    main()
