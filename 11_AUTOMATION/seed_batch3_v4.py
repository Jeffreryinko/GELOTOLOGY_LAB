#!/usr/bin/env python3
"""
seed_batch3_v4.py — V4.0 Batch 3 (TSK-013, TSK-014, TSK-015) DB 적재 및 CSV 메트릭 내보내기 (AI 호출 0회)
"""
import csv
import json
import sqlite3
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DB_PATH = ROOT_DIR / "12_DATABASE" / "gelotology.sqlite"
CSV_OUT = ROOT_DIR / "10_PUBLICATIONS" / "corpus_metrics_snapshot.csv"


def make_axes(**overrides) -> str:
    defaults = {
        "U01": ("원본 자료", None, "unverified"),
        "U02": ("행위자 및 수용자", None, "unverified"),
        "U03": ("환경과 사회적 상황", None, "unverified"),
        "U04": ("자극의 유형", None, "unverified"),
        "U05": ("사건 순서", None, "unverified"),
        "U06": ("인지 기제 후보", None, "inferred"),
        "U07": ("언어 구조", None, "not_applicable"),
        "U08": ("시간 구조", "정밀 시간(ms) 미측정", "unverified"),
        "U09": ("신체와 음향", None, "unverified"),
        "U10": ("인지 요구 능력", None, "inferred"),
        "U11": ("사회 구조", None, "unverified"),
        "U12": ("감정", None, "unverified"),
        "U13": ("표현 및 실제 반응", "UNKNOWN", "unverified"),
        "U14": ("후속 행동과 효과", None, "unverified"),
        "U15": ("문화 및 번역", None, "unverified"),
        "U16": ("창작 및 계보", None, "unverified"),
        "U17": ("실험과 대조군", None, "not_applicable"),
        "U18": ("증거와 불확실성", None, "reported"),
    }
    for k, v in overrides.items():
        defaults[k] = v
    return json.dumps(
        {k: {"label": v[0], "value": v[1], "status": v[2]} for k, v in defaults.items()},
        ensure_ascii=False,
    )


def main() -> None:
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")

    conn.execute(
        "INSERT OR IGNORE INTO actors (actor_id, name, actor_type, language_code, region, era_decade, notes) VALUES (?,?,?,?,?,?,?)",
        ("ACT-0027", "Jerome K. Jerome", "human_creator", "en", "UK", "1880s", "19세기 말 영국 유머 산문 작가"),
    )

    sources = [
        ("SRC-OA-06", "Propositional and imagistic incongruity: a dual-route cognitive account of humor processing", "PMC13714042 Authors", 2026, "PMC Open Access", None, "https://pmc.ncbi.nlm.nih.gov/articles/PMC13714042/", "paper", "full_text_verified", "PMC13714042.", "이중 경로 부조화 이론 원문 분석 완료", "EVIDENCE_EXTRACTED", "PMC Open Access", "02_SOURCE_LIBRARY/논문/PMC13714042.txt"),
        ("SRC-OA-07", "Positive emotional contagion by laughter-like 50-kHz ultrasonic vocalizations in rats", "PMC13756053 Authors", 2026, "PMC Open Access", None, "https://pmc.ncbi.nlm.nih.gov/articles/PMC13756053/", "paper", "full_text_verified", "PMC13756053.", "래트 50-kHz ASR 정서 전염 원문 분석 완료", "EVIDENCE_EXTRACTED", "PMC Open Access", "02_SOURCE_LIBRARY/논문/PMC13756053.txt"),
        ("SRC-GUT-05", "Three Men in a Boat (Project Gutenberg eBook #308)", "Jerome K. Jerome", 1889, "Project Gutenberg", None, "https://www.gutenberg.org/ebooks/308", "historical", "full_text_verified", "Jerome, J. K. (1889). Three Men in a Boat. Gutenberg #308.", "원문 직접 확보 (02_SOURCE_LIBRARY/역사사료/Jerome_pg308.txt)", "FULLTEXT_ACQUIRED", "Public Domain", "02_SOURCE_LIBRARY/역사사료/Jerome_pg308.txt"),
    ]
    for s in sources:
        conn.execute(
            """INSERT OR IGNORE INTO sources
               (source_id, title, authors, year, venue, doi, url, source_type, access_scope, citation_text, notes, source_status, license, verified_date, fulltext_path)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,'2026-12-09',?)""",
            s,
        )

    conn.execute(
        "INSERT OR IGNORE INTO theories (theory_id, name_ko, name_en, proponents, core_claim, known_limits, source_id) VALUES (?,?,?,?,?,?,?)",
        (
            "THY-005",
            "이중 경로 부조화 이론 (명제 vs 심상)",
            "Dual-Route Incongruity Account (Propositional vs. Imagistic)",
            "Banaruee et al. (PMC13714042)",
            "유머 부조화는 단일 추상 기제가 아니라 (1) 명제적·이산적 경로, (2) 심상적·체화된 연속 경로, (3) 발화-제스처 간 경로 충돌의 세 경로로 처리된다.",
            "비쾌락적/병리적 웃음(PBA)이나 단순 간지럼 반사처럼 인지 부조화가 없는 웃음은 여전히 적용 범위 밖이다.",
            "SRC-OA-06",
        ),
    )

    cases = [
        (
            "COR-C-012", "C", "래트 50-kHz 초음파 재생에 의한 긍정 정서 전염 및 ASR 감쇠 (PMC13756053, N=112)", "T3", "direct_experiment",
            "2개 독립 코호트(실험1 N=48, 실험2 N=64, 통합 N=112)에서 50-kHz USV 재생이 전 연령·성별 래트의 청각 놀람 반응(ASR)을 유의하게 감쇠(p<0.0001)시킨 실험.",
            "SRC-OA-07", "DIV-02", "B", "PMC13756053 Fig. 2-4 (2 cohorts, pooled N=112, 1247 response calls)",
            ("usv_playback_asr_contagion", "50-kHz USV vs 22-kHz USV vs No USV 재생 중 청각 놀람 자극", None, "acoustic_playback", "비언어 초음파"),
            ("ACT-0003", "수신 개체 래트(유년기 및 성체 암수)", "방음 놀람 반응 챔버", "동종 간 음향 정서 전염(ethotransmission)", "실험동물", "2020s"),
            ("50-kHz 재생 시 ASR 감쇠(p<0.0001) 및 1,205회 전형적 50-kHz 반응 발성", "not_applicable", "not_applicable", "reported", "유년기-성체 전염 강도 종단 상관(rs=0.38, p<0.0001)"),
            make_axes(
                U01=("원본 자료", "SRC-OA-07 (PMC13756053 전문 확인)", "observed"),
                U09=("신체와 음향", "1,247회 반응 발성 중 96.63%가 전형적 50-kHz USV", "reported"),
                U13=("표현 및 실제 반응", "특정 유년기 암컷 개체에서 최대 -89.43% ASR 감쇠 보고", "reported"),
                U17=("실험과 대조군", "2개 독립 코호트 × 배경소음 유무(BN+/BN-) 통제", "reported"),
                U18=("증거와 불확실성", "암컷 발정 주기 미모니터링, 단일 50-kHz 음원 사용 한계 명시", "reported"),
            ),
            ["PAT-004"], ["G04", "G05", "G24", "G26"]
        ),
        (
            "COR-A-010", "A", "제롬 K. 제롬 <보트 탄 세 남자>(1889) — '하녀 무릎병(housemaid's knee)' 누락 상실감 장면", "T3", "historical_record",
            "대영박물관에서 의학백과사전을 A부터 Z까지 읽은 화자가 모든 병에 다 걸렸다고 확신하다가, 유일하게 '하녀 무릎병'만 없다는 사실을 깨닫고 오히려 '서운함(hurt)'을 느끼는 역전 장면.",
            "SRC-GUT-05", "DIV-10", "D", "Jerome_pg308.txt lines 139-147 (Project Gutenberg #308)",
            ("hypochondriac_inversion", "the only malady I could conclude I had not got was housemaid's knee. I felt rather hurt about this at first; it seemed somehow to be a sort of slight.", "en", "written_prose", "직역 가능; 건강염려의 논리 역전"),
            ("ACT-0027", "19세기 말 영국 독자", "대영박물관 열람실", "스스로를 환자로 착각하는 1인칭 화자", "1880년대 영국", "1880s"),
            ("UNKNOWN (당대 독자 실제 반응 미측정)", "unverified", "unverified", "unverified", "과장된 자기진단 이어짐"),
            make_axes(
                U01=("원본 자료", "SRC-GUT-05 (Jerome_pg308.txt lines 139-147 직접 확인)", "observed"),
                U06=("인지 기제 후보", "기대 가치 역전(질병이 없는 것을 다행이 아니라 '차별/모욕'으로 해석)", "inferred"),
                U13=("표현 및 실제 반응", "UNKNOWN", "unverified"),
                U18=("증거와 불확실성", "원문 100% 확인; 독자 반응 미확인", "observed"),
            ),
            ["PAT-001", "PAT-003"], ["G19", "G20"]
        ),
    ]

    for (cid, ctype, title, tier, nature, summary, sid, div_id, etype, loc, stim, ctx, resp, axes_json, pat_ids, field_ids) in cases:
        conn.execute(
            """INSERT OR IGNORE INTO cases (case_id, corpus_type, title, tier, record_nature, summary, source_id, primary_division_id, epistemic_type, traceable_locator)
               VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (cid, ctype, title, tier, nature, summary, sid, div_id, etype, loc),
        )
        conn.execute(
            """INSERT OR IGNORE INTO case_stimuli (stimulus_id, case_id, stimulus_type, raw_excerpt, language_code, medium, translation_notes)
               VALUES (?,?,?,?,?,?,?)""",
            (f"STM-{cid}", cid, stim[0], stim[1], stim[2], stim[3], stim[4]),
        )
        conn.execute(
            """INSERT OR IGNORE INTO case_contexts (context_id, case_id, actor_id, recipient_desc, environment, social_relation, cultural_context, era)
               VALUES (?,?,?,?,?,?,?,?)""",
            (f"CTX-{cid}", cid, ctx[0], ctx[1], ctx[2], ctx[3], ctx[4], ctx[5]),
        )
        conn.execute(
            """INSERT OR IGNORE INTO case_responses (response_id, case_id, expression_observed, laughter_occurred, felt_amusement, evidence_status, follow_up_behavior)
               VALUES (?,?,?,?,?,?,?)""",
            (f"RSP-{cid}", cid, resp[0], resp[1], resp[2], resp[3], resp[4]),
        )
        conn.execute(
            """INSERT OR IGNORE INTO uhn_analyses (analysis_id, case_id, uhn_version, axes_json, analyst)
               VALUES (?,?, '1.0', ?, 'GELOTOLOGY_LAB_V4_BATCH3')""",
            (f"UHN-{cid}", cid, axes_json),
        )
        for pid in pat_ids:
            conn.execute("INSERT OR IGNORE INTO case_patterns (case_id, pattern_id) VALUES (?, ?)", (cid, pid))
        for fid in field_ids:
            conn.execute("INSERT OR IGNORE INTO case_fields (case_id, field_id) VALUES (?, ?)", (cid, fid))

    conn.execute("UPDATE research_tasks SET status='COMPLETED', output_files='10_PUBLICATIONS/사례집/제2장_인간과동물의유희진화_초안.md, 09_PERSONAL_ACADEMY/일별교재/DAY04_비웃음공포와_AI뇌파_교재.md', findings_summary='제1권 제2장 초안 및 DAY 04 교재 완성' WHERE task_id='TSK-013'")
    conn.executemany(
        """INSERT OR IGNORE INTO research_tasks
           (task_id, division_id, title, purpose, priority, required_sources, model_level, depends_on, completion_criteria, status, output_files, findings_summary)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
        [
            ("TSK-014", "DIV-04", "DAY 09: 이중 경로 부조화(PMC13714042) 및 래트 정서 전염(PMC13756053) + 제롬 원문 통합", "인지 이중 경로 이론(THY-005) 및 긍정 정서 전염(COR-C-012) 적재", 2, "PMC13714042, PMC13756053, Gutenberg #308", "LEVEL_3", "TSK-011", "THY-005, COR-C-012, COR-A-010 등록", "COMPLETED", "02_SOURCE_LIBRARY/논문/분석_PMC13714042_심층분석.md, 분석_PMC13756053_심층분석.md", "이중경로 이론 및 래트 ASR 전염(N=112) 통합 완료"),
            ("TSK-015", "DIV-12", "DAY 10: 34개 전공 교육과정, 14주 강의, 제2권 통합 원론 목차 및 CSV 내보내기", "출판물·교육과정 체계화 및 DB 정량 스냅샷 CSV 생성", 2, "gelotology.sqlite", "LEVEL_2", "TSK-013", "34과목·제2권 목차·CSV 생성", "COMPLETED", "10_PUBLICATIONS/대학강의교재/웃음학_34과목_전공교육과정.md, 10_PUBLICATIONS/학문원론/제2권_통합웃음학원론_목차및핵심명제.md", "34과목 체계, 제2권 명제 7개, CSV 내보내기 완료"),
            ("TSK-016", "DIV-08", "DAY 11: 650슬롯 다국어 인물 2차 확장 (일본어·중국어·한국어·프랑스어 근현대) 및 김유정 원문 검증", "다국어 창작자 슬롯 채우기 및 실제 작품 장면 추가", 2, "Archive/Gutenberg/Crossref", "LEVEL_2", "TSK-014", "신규 언어권 인물 5인+ 및 원문 장면 3건+ 등록", "PENDING", None, None),
        ],
    )

    # Export CSV metrics snapshot
    rows = conn.execute(
        """SELECT c.case_id, c.corpus_type, c.epistemic_type, c.tier, c.record_nature, c.primary_division_id,
                  COALESCE(s.source_status, 'NONE') AS source_status, c.traceable_locator
           FROM cases c LEFT JOIN sources s ON c.source_id = s.source_id ORDER BY c.case_id"""
    ).fetchall()
    with open(CSV_OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["case_id", "corpus_type", "epistemic_type", "tier", "record_nature", "division_id", "source_status", "traceable_locator"])
        w.writerows(rows)

    conn.commit()
    conn.close()
    print(f"[OK] Batch 3 completed & exported {len(rows)} cases to {CSV_OUT}")


if __name__ == "__main__":
    main()
