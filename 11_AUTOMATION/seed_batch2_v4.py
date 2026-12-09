#!/usr/bin/env python3
"""
seed_batch2_v4.py — V4.0 Batch 2 (TSK-009, TSK-010, TSK-011) DB 적재:
- SRC-OA-04 (PMC13739008), SRC-OA-05 (PMC13837992), SRC-GUT-03 (Moliere), SRC-GUT-04 (Shakespeare)
- COR-E-004 (Gelotophobia N=788, B), COR-K-002 (AI vs Human EEG N=57, B), COR-D-002 (중국어 성어 치환, E)
- COR-A-008 (Shakespeare Malvolio, D), COR-A-009 (Moliere 'Poor man!', D)
- HY-003 수정(한자권 예외 반영), HY-006 등록(비웃음 공포증 가설)
- TSK-009, TSK-010, TSK-011 COMPLETED 처리
"""
import json
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "12_DATABASE" / "gelotology.sqlite"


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

    conn.executemany(
        "INSERT OR IGNORE INTO actors (actor_id, name, actor_type, language_code, region, era_decade, notes) VALUES (?,?,?,?,?,?,?)",
        [
            ("ACT-0025", "Molière (Jean-Baptiste Poquelin)", "human_creator", "fr", "France", "1660s", "17세기 프랑스 고전주의 풍자 희극 작가"),
            ("ACT-0026", "William Shakespeare", "human_creator", "en", "England", "1600s", "엘리자베스 시대 희극·비극 극작가"),
        ],
    )

    sources = [
        ("SRC-OA-04", "Who Laughs, and Who Doesn't? Predicting Humor Skills From Personality, Social Anxiety, and Laughter Dispositions of Gelotophobia, Gelotophilia, and Katagelasticism", "Chloe Lau, Francesca Chiesi, Francesco Bruno, Donald H. Saklofske, Lena C. Quilty", 2026, "PMC Open Access", None, "https://pmc.ncbi.nlm.nih.gov/articles/PMC13739008/", "paper", "full_text_verified", "Lau, C. et al. PMC13739008.", "전문 확보 및 증거 추출 완료", "EVIDENCE_EXTRACTED", "PMC Open Access", "02_SOURCE_LIBRARY/논문/PMC13739008.txt"),
        ("SRC-OA-05", "A Funny Companion: Distinct Neural Responses to AI- Versus Human-Attributed Humor", "PMC13837992 Authors", 2026, "PMC Open Access", None, "https://pmc.ncbi.nlm.nih.gov/articles/PMC13837992/", "paper", "full_text_verified", "PMC13837992.", "전문 확보 및 EEG 증거 추출 완료", "EVIDENCE_EXTRACTED", "PMC Open Access", "02_SOURCE_LIBRARY/논문/PMC13837992.txt"),
        ("SRC-GUT-03", "Tartuffe (Project Gutenberg eBook #2027)", "Molière", 1664, "Project Gutenberg", None, "https://www.gutenberg.org/ebooks/2027", "historical", "full_text_verified", "Molière (1664). Tartuffe. Gutenberg #2027.", "원문 직접 확보 (02_SOURCE_LIBRARY/역사사료/Moliere_pg2027.txt)", "FULLTEXT_ACQUIRED", "Public Domain", "02_SOURCE_LIBRARY/역사사료/Moliere_pg2027.txt"),
        ("SRC-GUT-04", "Twelfth Night (Project Gutenberg eBook #1526)", "William Shakespeare", 1601, "Project Gutenberg", None, "https://www.gutenberg.org/ebooks/1526", "historical", "full_text_verified", "Shakespeare, W. (1601). Twelfth Night. Gutenberg #1526.", "원문 직접 확보 (02_SOURCE_LIBRARY/역사사료/Shakespeare_pg1526.txt)", "FULLTEXT_ACQUIRED", "Public Domain", "02_SOURCE_LIBRARY/역사사료/Shakespeare_pg1526.txt"),
    ]
    for s in sources:
        conn.execute(
            """INSERT OR IGNORE INTO sources
               (source_id, title, authors, year, venue, doi, url, source_type, access_scope, citation_text, notes, source_status, license, verified_date, fulltext_path)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,'2026-12-09',?)""",
            s,
        )

    cases = [
        (
            "COR-E-004", "E", "비웃음 공포증(Gelotophobia)과 유머 기술·자기비웃음 억제 (PMC13739008, N=788)", "T3", "observed_real",
            "N=788 대학생 대상 위계적 회귀 및 Gradient Boosting 분석. Gelotophobia는 성격과 사회불안을 통제해도 자기비웃음(β=-0.24)과 일상 유머(β=-0.13)를 유의하게 억제.",
            "SRC-OA-04", "DIV-11", "B", "PMC13739008 Table 2-3 (N=788)",
            ("dispositional_humor_inhibition", "HEXACO, SPS/SIAS, PhoPhiKat-45, SHS-Parallel 설문", "en", "questionnaire", "자기보고 척도"),
            ("ACT-0001", "캐나다 대학생 788명", "심리학 연구 설문", "개인차 기질", "현대 북미", "2020s"),
            ("Gelotophobia 높을수록 웃음 회피 및 자기비웃음 저하(β=-0.24, p<0.001)", "no", "no", "reported", "타인의 선의의 웃음도 조롱으로 해석하는 인지 편향"),
            make_axes(
                U01=("원본 자료", "SRC-OA-04 (PMC13739008 전문 확인)", "observed"),
                U06=("인지 기제 후보", "타인의 웃음을 조롱으로 해석하는 위협 편향", "reported"),
                U13=("표현 및 실제 반응", "자기비웃음(β=-0.24, p<0.001), 스트레스 하 유머(β=-0.11, p<0.05) 감소", "reported"),
                U18=("증거와 불확실성", "자기보고 편향 가능성; 사전등록 미실시", "reported"),
            ),
            [], ["G10", "G13", "G26"]
        ),
        (
            "COR-K-002", "K", "AI vs 인간 귀인 중국어 동음이의 성어 농담 EEG 뇌파 비교 (PMC13837992, N=57)", "T3", "direct_experiment",
            "N=57 중국어 모어 화자 128채널 EEG 실험. 행동 재미 평정은 AI와 인간이 비슷하나(p=0.088), 뇌파는 인간에서 큰 N400(-1.31µV), AI에서 큰 LPP(2.68µV)를 보임.",
            "SRC-OA-05", "DIV-12", "B", "PMC13837992 Table 1-2 & Fig. 2-4 (N=57, 90 puns)",
            ("chinese_homophonic_pun_eeg", "乌龟(거북이) → 归心似箭(귀심사전) 동음 치환 성어 농담 90개", "zh", "eeg_experiment", "Wizard-of-Oz 귀인 조작"),
            ("ACT-0008", "중국어 모어 성인 57명", "방음 EEG 실험실", "인간-AI 상호작용 패러다임", "현대", "2020s"),
            ("행동 재미 점수 차이 없음(p=0.088) vs N400·LPP 신경 해리(p<0.001)", "unverified", "yes", "reported", "AI 신뢰도 높을수록 LPP 증가(β=0.26, p=0.039)"),
            make_axes(
                U01=("원본 자료", "SRC-OA-05 (PMC13837992 전문 확인)", "observed"),
                U06=("인지 기제 후보", "화자 모델링(Interlocutor modeling) + 기대 위반(큰 LPP)", "reported"),
                U08=("시간 구조", "N400(300-900ms), LPP(1000-1800ms) 측정", "reported"),
                U13=("표현 및 실제 반응", "재미 평정 M=3.33(SD=1.32) vs 통제 1.54(p<0.001)", "reported"),
                U17=("실험과 대조군", "2×2 요인 설계 (자극 × 귀인)", "reported"),
                U18=("증거와 불확실성", "행동 점수만으로 알 수 없는 뇌 처리 차이를 EEG로 포착", "reported"),
            ),
            ["PAT-001"], ["G02", "G08", "G25"]
        ),
        (
            "COR-D-002", "D", "중국어 동음 성어 치환 농담(归心似箭/乌龟) 5단계 번역 실험", "T2", "direct_experiment",
            "PMC13837992 Table 1의 중국어 성어 농담을 영어 직역 vs 한국어 한자음 치환(歸↔龜='귀')으로 비교한 P07 파일럿.",
            "SRC-OA-05", "DIV-05", "E", "P07_다국어_5단계번역_파일럿.md (Table row 2)",
            ("multilingual_pun_translation", "乌龟的心是弓箭形状的 → 归心似箭", "zh", "text", "영어 직역 시 0% 생존, 한국어 한자음 '귀(歸↔龜)' 매개 시 예외적 생존 가능"),
            ("ACT-0007", "다국어 번역 평가", "P07 파일럿", "비교언어 실험", "현대", "2020s"),
            ("영어 직역 실패 vs 공유 한자어휘층 예외 확인", "unverified", "unverified", "observed", "HY-003 예외 조건 발견"),
            make_axes(
                U01=("원본 자료", "PMC13837992 Table 1 + P07 파일럿", "observed"),
                U07=("언어 구조", "중국어 동음성(gui1) vs 한국어 한자음(귀)", "observed"),
                U15=("문화 및 번역", "어족이 달라도 공유 한자 어휘층을 통해 동음 치환이 생존하는 예외 발견", "observed"),
            ),
            ["PAT-001"], ["G16", "G17"]
        ),
        (
            "COR-A-008", "A", "셰익스피어 <십이야(Twelfth Night)>(1601) — 말볼리오 '노란 스타킹' 위조 편지 장면", "T3", "historical_record",
            "하녀 마리아가 위조한 연애 편지를 집사 말볼리오가 진짜로 믿고 노란 스타킹에 엇갈린 대님을 매려 결심하는 극적 아이러니 장면.",
            "SRC-GUT-04", "DIV-10", "D", "Shakespeare_pg1526.txt lines 2104-2111 (Project Gutenberg #1526)",
            ("dramatic_irony_forged_letter", "Remember who commended thy yellow stockings, and wished to see thee ever cross-gartered.", "en", "stage_play", "관객은 위조임을 알지만 말볼리오는 모름"),
            ("ACT-0026", "17세기 런던 극장 관객", "올리비아의 정원", "거만한 집사 vs 장난꾸러기 하인들(마리아·토비)", "르네상스 영국", "1600s"),
            ("UNKNOWN (1601년 초연 실제 관객 반응 미측정)", "unverified", "unverified", "unverified", "희극적 굴욕과 복수"),
            make_axes(
                U01=("원본 자료", "SRC-GUT-04 (Shakespeare_pg1526.txt lines 2104-2111 직접 확인)", "observed"),
                U06=("인지 기제 후보", "극적 아이러니(관객·조작자는 진실을 알고 희생자만 모름) + 허영심 격하", "inferred"),
                U13=("표현 및 실제 반응", "UNKNOWN", "unverified"),
                U18=("증거와 불확실성", "원문 희곡 100% 확인; 당대 관객 반응 미확인", "observed"),
            ),
            ["PAT-001", "PAT-006"], ["G14", "G20", "G27"]
        ),
        (
            "COR-A-009", "A", "몰리에르 <타르튀프(Tartuffe)>(1664) — 오르공의 기계적 반복('Poor man!') 장면", "T3", "historical_record",
            "하녀 도린이 아내 엘미르의 고열과 식욕 부진을 보고할 때마다 주인 오르공이 위선자 타르튀프의 폭식만을 걱정하며 'Poor man!'을 기계적으로 반복하는 장면.",
            "SRC-GUT-03", "DIV-10", "D", "Moliere_pg2027.txt lines 535-545 (Project Gutenberg #2027)",
            ("mechanical_repetition_satire", "DORINE: ...she had nausea... ORGON: Poor man! (repeated blind obsession)", "en", "stage_play", "프랑스어 원문 'Le pauvre homme!'의 영어 번역본"),
            ("ACT-0025", "17세기 파리 극장 관객", "부유한 부르주아 오르공의 집", "맹목적 가장 오르공 vs 현명한 하녀 도린", "17세기 프랑스", "1660s"),
            ("UNKNOWN (당대 실제 관객 음향 미측정)", "unverified", "unverified", "unverified", "종교적 위선과 맹목성에 대한 풍자"),
            make_axes(
                U01=("원본 자료", "SRC-GUT-03 (Moliere_pg2027.txt lines 535-545 직접 확인)", "observed"),
                U06=("인지 기제 후보", "고착 관념에 의한 기계적 반복(Rule of Three / Bergson 경직성)", "inferred"),
                U13=("표현 및 실제 반응", "UNKNOWN", "unverified"),
                U18=("증거와 불확실성", "영문 번역본 원문 확인; 프랑스어 원문 대조 여지 남음", "reported"),
            ),
            ["PAT-002", "PAT-006"], ["G14", "G20", "G27"]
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
               VALUES (?,?, '1.0', ?, 'GELOTOLOGY_LAB_V4_BATCH2')""",
            (f"UHN-{cid}", cid, axes_json),
        )
        for pid in pat_ids:
            conn.execute("INSERT OR IGNORE INTO case_patterns (case_id, pattern_id) VALUES (?, ?)", (cid, pid))
        for fid in field_ids:
            conn.execute("INSERT OR IGNORE INTO case_fields (case_id, field_id) VALUES (?, ?)", (cid, fid))

    # Refine HY-003 and add HY-006
    conn.execute(
        "UPDATE hypotheses SET status='revised', evidence_notes = COALESCE(evidence_notes,'') || ' [P07 파일럿: 중국어↔한국어 한자음 공유 어휘층에서는 예외적 치환 생존 확인]' WHERE hypothesis_id='HY-003'"
    )
    conn.execute(
        """INSERT OR IGNORE INTO hypotheses
           (hypothesis_id, title, statement, proposer, proposed_at, rationale, falsification_conditions, iv, dv, controls, measurement_method, status, evidence_notes, counter_examples)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (
            "HY-006",
            "비웃음 공포증(Gelotophobia)의 자기지향 유머 특이적 억제 가설",
            "비웃음 공포증(Gelotophobia)은 일반 사회불안 및 HEXACO 성격을 통제한 뒤에도 특히 '자기비웃음(laughing at oneself)'과 '스트레스 하 유머 사용'을 선택적으로 억제한다.",
            "Lau et al. (2026, PMC13739008) 기반 통합", "2026-12-09",
            "PMC13739008 (N=788)에서 Gelotophobia가 자기비웃음(β=-0.24, p<0.001)을 독립적으로 부적 예측함.",
            "사회불안(SPS/SIAS) 완전 통제 시 Gelotophobia의 자기비웃음 예측력이 0으로 수렴할 경우 반증됨.",
            "PhoPhiKat Gelotophobia 점수", "SHS 자기비웃음 및 스트레스 하 유머 점수", "HEXACO-60, SPS, SIAS",
            "위계적 회귀 및 Gradient Boosting ML", "supported", "PMC13739008 N=788 실증 지지", "대학생 자기보고 한계; 행동 관찰 검증 필요"
        ),
    )

    conn.execute("UPDATE research_tasks SET status='COMPLETED', output_files='04_RESEARCH_DIVISIONS/05_언어사전학/P07_다국어_5단계번역_파일럿.md', findings_summary='한·중·영 5단계 번역 파일럿 완료 및 한자음 예외 발견(HY-003 수정)' WHERE task_id='TSK-009'")
    conn.execute("UPDATE research_tasks SET status='COMPLETED', output_files='02_SOURCE_LIBRARY/역사사료/Moliere_pg2027.txt, Shakespeare_pg1526.txt', findings_summary='셰익스피어(COR-A-008), 몰리에르(COR-A-009) 원문 장면 확보 및 등록' WHERE task_id='TSK-010'")
    conn.execute("UPDATE research_tasks SET status='COMPLETED', output_files='02_SOURCE_LIBRARY/논문/분석_PMC13739008_심층분석.md, 분석_PMC13837992_심층분석.md', findings_summary='P08 Gelotophobia(N=788) 및 P13 AI vs 인간 EEG(N=57) 심층 분석 완료' WHERE task_id='TSK-011'")

    conn.commit()
    conn.close()
    print("[OK] Batch 2 (TSK-009, TSK-010, TSK-011) committed to SQLite.")


if __name__ == "__main__":
    main()
