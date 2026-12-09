#!/usr/bin/env python3
"""
seed_day3_batch.py — TSK-007 & TSK-008 결과 DB 반영:
- SRC-GUT-02 (Oscar Wilde pg844.txt), SRC-OA-02 (PMC11576105), SRC-OA-03 (PMC13846024)
- COR-A-007 (Wilde 'hand-bag' 장면, D), COR-F-004 (PMC11576105 n=887 음향, B), COR-H-002 (PMC13846024 개별 환자, A)
- TSK-007, TSK-008 COMPLETED 처리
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
        "U13": ("표현 및 실제 반응", None, "unverified"),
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
        ("ACT-0024", "Oscar Wilde", "human_creator", "en", "UK/Ireland", "1890s", "빅토리아 시대 풍자 희극 극작가"),
    )

    sources = [
        ("SRC-GUT-02", "The Importance of Being Earnest (Project Gutenberg eBook #844)", "Oscar Wilde", 1895, "Project Gutenberg", None, "https://www.gutenberg.org/ebooks/844", "historical", "full_text_verified", "Wilde, O. (1895). The Importance of Being Earnest. Gutenberg #844.", "원문 직접 확보 (02_SOURCE_LIBRARY/역사사료/Wilde_pg844.txt)", "FULLTEXT_ACQUIRED", "Public Domain", "02_SOURCE_LIBRARY/역사사료/Wilde_pg844.txt"),
        ("SRC-OA-02", "Tickling induces a unique type of spontaneous laughter", "PMC11576105 Authors", 2024, "PMC Open Access", None, "https://pmc.ncbi.nlm.nih.gov/articles/PMC11576105/", "paper", "full_text_verified", "PMC11576105 (2024). Tickling induces a unique type of spontaneous laughter.", "전문 확보 및 증거 추출 완료", "EVIDENCE_EXTRACTED", "PMC Open Access", "02_SOURCE_LIBRARY/논문/PMC11576105.txt"),
        ("SRC-OA-03", "Probable Gelastic Seizures in an Adult With Nonspecific White Matter Hyperintensities: A Case Report", "Aditi Pajiyar, Robinjung Bhandari, Priya Shrestha, Devavrat Joshi", 2025, "PMC Open Access", None, "https://pmc.ncbi.nlm.nih.gov/articles/PMC13846024/", "paper", "full_text_verified", "Pajiyar, A., et al. Probable Gelastic Seizures Case Report. PMC13846024.", "전문 확보 및 개별 임상 증례 추출 완료", "EVIDENCE_EXTRACTED", "PMC Open Access", "02_SOURCE_LIBRARY/논문/PMC13846024.txt"),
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
            "COR-A-007", "A", "오스카 와일드 <The Importance of Being Earnest>(1895) — 'A hand-bag?' 장면", "T3", "historical_record",
            "레이디 브랙넬의 귀족 결혼 면접에서 잭이 자신이 검은 가죽 핸드백에서 발견되었다고 진지하게 답하자, 브랙넬이 극도의 경악으로 'A hand-bag?'을 반문하는 장면.",
            "SRC-GUT-02", "DIV-10", "D", "Wilde_pg844.txt lines 1022-1034 (Project Gutenberg #844)",
            ("victorian_satire_deadpan", "JACK [Gravely]: In a hand-bag. LADY BRACKNELL: A hand-bag? JACK [Very seriously]: Yes, Lady Bracknell. I was in a hand-bag—a somewhat large, black leather hand-bag, with handles to it—an ordinary hand-bag in fact.", "en", "stage_play", "가방의 구체적 사양('handles to it')을 진지하게 열거하는 과장된 진지함"),
            ("ACT-0024", "1895년 런던 극장 관객", "빅토리아 시대 상류층 응접실", "귀족 가문 장모 후보 vs 출생 불명 구혼자", "19세기 말 영국 귀족 사회", "1890s"),
            ("UNKNOWN (1895년 초연 실제 관객 음향 미측정)", "unverified", "unverified", "unverified", "귀족 혈통주의의 허위에 대한 풍자"),
            make_axes(
                U01=("원본 자료", "SRC-GUT-02 (Wilde_pg844.txt lines 1022-1034 직접 확인)", "observed"),
                U04=("자극의 유형", "언어적 부조리 + 진지한 태도(Gravely/Very seriously)", "observed"),
                U06=("인지 기제 후보", "고귀한 혈통 심사 맥락에 '평범한 가죽 핸드백'이라는 사물이 대입되는 스키마 충돌", "inferred"),
                U07=("언어 구조", "지문([Gravely], [Very seriously]) + 일상 사물의 과잉 상세 묘사", "observed"),
                U13=("표현 및 실제 반응", "UNKNOWN", "unverified"),
                U18=("증거와 불확실성", "원문 희곡 100% 확인; 실제 관객 반응 미확인", "observed"),
            ),
            ["PAT-001", "PAT-003"], ["G20", "G27"]
        ),
        (
            "COR-F-004", "F", "간지럼 웃음 vs 유머·농담 웃음의 음향 및 청취자 지각 분리 (PMC11576105)", "T3", "observed_real",
            "887건의 자발적 웃음(간지럼 241, 재미영상 276, 타인불운 175, 언어농담 195) 머신러닝 음향 분류 및 청취 실험(n=201, n=210).",
            "SRC-OA-02", "DIV-09", "B", "PMC11576105 Section 2, Listening Exp 1 (n=201), Listening Exp 2 (n=210)",
            ("acoustic_corpus_comparison", "일상 자발적 웃음 887건 음향(OpenSmile GeMaps 88 features) 및 청취자 판단", "en", "youtube_audio", "비언어 음향"),
            ("ACT-0001", "청취 실험 참가자(n=201, n=210)", "자연 영상 코퍼스 + 온라인 실험", "4가지 일상 유발 맥락", "현대", "2020s"),
            ("간지럼 웃음은 음성 분절이 더 적고(2.68 vs 4.30) 통제력이 낮게 지각됨(β=-0.32, p<0.001)", "yes", "unverified", "reported", "청취자가 소리만으로 간지럼 웃음을 61.2% 정확도로 구별(d'=0.88, p<0.001)"),
            make_axes(
                U01=("원본 자료", "SRC-OA-02 (PMC11576105 전문 확인)", "observed"),
                U04=("자극의 유형", "간지럼 vs 재미 영상 vs 타인 불운 vs 언어 농담", "reported"),
                U09=("신체와 음향", "간지럼 유성 분절 2.68±1.38 vs 언어 농담 4.30±1.94", "reported"),
                U13=("표현 및 실제 반응", "지각된 긍정성은 차이 없음(p=0.44), 통제력/각성도는 유의 차이(p<0.001)", "reported"),
                U17=("실험과 대조군", "사전등록 2개 청취 실험(osf.io/tke54, osf.io/r48eg)", "reported"),
                U18=("증거와 불확실성", "음향 기반 간지럼 웃음의 생물학적 분리 입증", "reported"),
            ),
            ["PAT-004"], ["G03", "G04", "G24", "G26"]
        ),
        (
            "COR-H-002", "H", "개별 임상 증례: 재미 감정을 동반하지 않는 성인 추정 웃음 발작(Gelastic Seizure, PMC13846024)", "T3", "observed_real",
            "20대 중반 남성의 1.5년간 지속된 발작성 무감정 웃음(1분 미만, 청각 전조 후 일시적 무반응, 수면 중에도 발생, Valproate 15개월 관해).",
            "SRC-OA-03", "DIV-11", "A", "PMC13846024 Section 2 Case Presentation & Table 1",
            ("neurological_gelastic_seizure", "유머 자극 없이 청각 전조(주변 소리 증폭) 직후 발생하는 1분 미만 발작적 웃음", None, "clinical_observation", "비언어 병리"),
            ("ACT-0005", "동료 및 가족(목격자), 의료진", "정신건강의학과 외래 및 일상/수면 공간", "환자-관찰자", "현대 임상", "2020s"),
            ("웃음 발작 발생(yes) / 주관적 재미·기쁨 전혀 없음(no)", "yes", "no", "reported", "발작 후 10초 미만 혼돈; 항경련제(Valproate) 반응"),
            make_axes(
                U01=("원본 자료", "SRC-OA-03 (PMC13846024 전문 확인)", "observed"),
                U02=("행위자 및 수용자", "20대 중반 성인 남성 환자 1명", "reported"),
                U04=("자극의 유형", "외부 유머 자극 없음(내부 발작성 신경 방전 추정)", "reported"),
                U08=("시간 구조", "발작 지속 1분 미만, 발작 후 혼돈 10초 미만", "reported"),
                U12=("감정", "기쁨·재미 감정 전무(reported)", "reported"),
                U13=("표현 및 실제 반응", "웃음(yes) / 재미(no) — 완전 해리", "reported"),
                U18=("증거와 불확실성", "Video-EEG 미시행으로 '확진'이 아닌 '추정(probable)' 진단임", "disputed"),
            ),
            [], ["G02", "G03", "G13"]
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
               VALUES (?,?, '1.0', ?, 'GELOTOLOGY_LAB_V4_BATCH')""",
            (f"UHN-{cid}", cid, axes_json),
        )
        for pid in pat_ids:
            conn.execute("INSERT OR IGNORE INTO case_patterns (case_id, pattern_id) VALUES (?, ?)", (cid, pid))
        for fid in field_ids:
            conn.execute("INSERT OR IGNORE INTO case_fields (case_id, field_id) VALUES (?, ?)", (cid, fid))

    conn.execute("UPDATE research_tasks SET status='COMPLETED', output_files='02_SOURCE_LIBRARY/역사사료/Wilde_pg844.txt', findings_summary='오스카 와일드 원문 확보 및 COR-A-007 등록 완료' WHERE task_id='TSK-007'")
    conn.execute("UPDATE research_tasks SET status='COMPLETED', output_files='02_SOURCE_LIBRARY/논문/분석_PMC11576105_심층분석.md, 분석_PMC13846024_심층분석.md', findings_summary='PMC11576105(음향 n=887) 및 PMC13846024(개별 웃음발작 증례) 확보/분석 완료' WHERE task_id='TSK-008'")
    conn.commit()
    conn.close()
    print("[OK] TSK-007 and TSK-008 completed and committed to SQLite.")


if __name__ == "__main__":
    main()
