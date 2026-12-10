#!/usr/bin/env python3
"""
seed_audit_fix_and_batch4.py:
1. 감사에서 발견된 SRC-OBS-* fulltext_path 누락 7건 수정
2. 원문/전문에서 실제로 확인된 UHN 축(U02, U03, U05, U10, U11, U15) 보강 (미측정 수치는 unverified 유지)
3. Chekhov (COR-A-011), PMC13721779 (COR-I-002), PMC13736775 (COR-K-003) 등록
4. 650슬롯 다국어 인물 2차 확장 (TSK-016 완료) 및 후속 대기열 TSK-017~020 등록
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

    # 1. Fix 7 SRC-OBS-* fulltext_path audit issues
    for sid in ("SRC-OBS-01", "SRC-OBS-02", "SRC-OBS-03", "SRC-OBS-07", "SRC-OBS-08", "SRC-OBS-09"):
        conn.execute("UPDATE sources SET fulltext_path = '03_CORPUS/내부관찰_원문기록.md' WHERE source_id = ?", (sid,))
    conn.execute("UPDATE sources SET fulltext_path = '04_RESEARCH_DIVISIONS/05_언어사전학/P07_다국어_5단계번역_파일럿.md' WHERE source_id = 'SRC-OBS-06'")

    # 2. Enrich genuinely known UHN axes on verified literary/experimental cases (without fabricating U08 ms or U13 unknown audience)
    enrichments = {
        "COR-A-007": {
            "U02": ("행위자 및 수용자", "잭 워딩, 레이디 브랙넬, 빅토리아 시대 극장 관객", "observed"),
            "U03": ("환경과 사회적 상황", "상류층 귀족 결혼 면접 거실", "observed"),
            "U05": ("사건 순서", "혈통 질문 → '핸드백에서 발견' → 'A hand-bag?' 반문 → 핸드백 사양 진지하게 열거", "observed"),
            "U10": ("인지 요구 능력", "빅토리아 귀족 계급 규범 및 반어적 태도 해독", "inferred"),
            "U11": ("사회 구조", "귀족 장모의 권위 vs 고아 구혼자의 무심한 전복", "inferred"),
            "U15": ("문화 및 번역", "영어 대사 직역으로도 어조 대비 유지", "observed"),
        },
        "COR-A-008": {
            "U02": ("행위자 및 수용자", "말볼리오(집사), 마리아(하녀), 관객", "observed"),
            "U03": ("환경과 사회적 상황", "올리비아 가문의 정원", "observed"),
            "U05": ("사건 순서", "위조 편지 습득 → 낭독 → '노란 스타킹' 지시를 진실로 오인", "observed"),
            "U10": ("인지 요구 능력", "자발적 마음이론(SToM): 인물의 오해(false belief) 추적", "inferred"),
            "U11": ("사회 구조", "거만한 중간 관리자(집사)에 대한 하인들의 위계 전복", "inferred"),
        },
        "COR-A-009": {
            "U02": ("행위자 및 수용자", "오르공(가장), 도린(하녀), 관객", "observed"),
            "U03": ("환경과 사회적 상황", "17세기 파리 부르주아 가정", "observed"),
            "U05": ("사건 순서", "아내 고열 보고 → '타르튀프는?' 질문 → 타르튀프 폭식 보고 → 'Poor man!' 반복", "observed"),
            "U11": ("사회 구조", "가부장 가장의 맹목성과 하녀의 상식 대비", "inferred"),
        },
        "COR-A-010": {
            "U02": ("행위자 및 수용자", "1인칭 화자(건강염려자), 독자", "observed"),
            "U03": ("환경과 사회적 상황", "대영박물관 열람실", "observed"),
            "U05": ("사건 순서", "의학사전 A-Z 탐독 → 모든 병 보유 확신 → '하녀 무릎병' 누락 발견 → 서운함", "observed"),
            "U10": ("인지 요구 능력", "가치 규범 역전(병 없음=손해) 추론", "inferred"),
        },
        "COR-H-002": {
            "U02": ("행위자 및 수용자", "20대 중반 남성 환자 1인, 동료 목격자, 의료진", "reported"),
            "U03": ("환경과 사회적 상황", "일상 근무지, 수면 숙소 및 정신건강의학과 외래", "reported"),
            "U05": ("사건 순서", "청각 전조(주변 소리 증폭) → 1분 미만 무감정 웃음 발작 → 10초 미만 혼돈", "reported"),
            "U11": ("사회 구조", "유머·사회적 의도 없음", "not_applicable"),
        },
    }
    for cid, updates in enrichments.items():
        row = conn.execute("SELECT axes_json FROM uhn_analyses WHERE case_id = ?", (cid,)).fetchone()
        if row:
            axes = json.loads(row[0])
            for k, (lbl, val, st) in updates.items():
                axes[k] = {"label": lbl, "value": val, "status": st}
            conn.execute("UPDATE uhn_analyses SET axes_json = ? WHERE case_id = ?", (json.dumps(axes, ensure_ascii=False), cid))

    # 3. Register new actors & 650-slot multilingual expansion (TSK-016)
    new_actors = [
        ("ACT-0028", "Anton Chekhov (Антон Чехов)", "human_creator", "ru", "Russia", "1890s", "러시아 단편소설·희곡 풍자·해학 작가"),
        ("ACT-0029", "Natsume Sōseki (夏目漱石)", "human_creator", "ja", "Japan", "1900s", "『나는 고양이로소이다』(1905) 풍자 작가"),
        ("ACT-0030", "Lu Xun (鲁迅)", "human_creator", "zh", "China", "1920s", "『아Q정전』(1921) 냉소·풍자 문학"),
        ("ACT-0031", "Chae Man-sik (채만식)", "human_creator", "ko", "Korea", "1930s", "「태평천하」(1938) 반어적 풍자 소설"),
        ("ACT-0032", "Jacques Tati", "human_creator", "fr", "France", "1950s", "<윌로씨의 휴가> 무언 현대 문명 풍자"),
        ("ACT-0033", "Loriot (Vicco von Bülow)", "human_creator", "de", "Germany", "1970s", "독일 정밀 일상 부조리 스케치"),
        ("ACT-0034", "Cantinflas (Mario Moreno)", "human_creator", "es", "Mexico", "1940s", "스페인어권 모호한 다변(cantinfleo) 희극"),
        ("ACT-0035", "Adel Emam (عادل إمام)", "human_creator", "ar", "Egypt", "1980s", "아랍권 대표 정치·사회 풍자 희극 배우"),
        ("ACT-0036", "Jaspal Bhatti", "human_creator", "hi", "India", "1990s", "인도 힌디어/펀자브어 사회 풍자(*Flop Show*)"),
        ("ACT-0037", "Yoo Jae-suk (유재석)", "human_creator", "ko", "South Korea", "2000s", "한국 리얼 버라이어티 진행·상호작용 코미디"),
        ("ACT-0038", "Matsumoto Hitoshi (松本人志)", "human_creator", "ja", "Japan", "1990s", "일본 만자이·다운타운 츠코미/보케 혁신"),
        ("ACT-0039", "Harold Lloyd", "human_creator", "en", "USA", "1920s", "무성영화 극적 아이러니·스릴 희극"),
    ]
    conn.executemany(
        "INSERT OR IGNORE INTO actors (actor_id, name, actor_type, language_code, region, era_decade, notes) VALUES (?,?,?,?,?,?,?)",
        new_actors,
    )

    slot_updates = [
        ("SLOT-RU-1900s-01", "ACT-0028", "단편·희곡 풍자 작가", "IN_PROGRESS"),
        ("SLOT-JA-1900s-01", "ACT-0029", "풍자 소설가", "CANDIDATE"),
        ("SLOT-ZH-1920s-01", "ACT-0030", "근대 풍자 작가", "CANDIDATE"),
        ("SLOT-KO-1930s-02", "ACT-0031", "근대 반어 풍자 소설가", "CANDIDATE"),
        ("SLOT-FR-1950s-01", "ACT-0032", "무언 영화감독/배우", "CANDIDATE"),
        ("SLOT-DE-1970s-01", "ACT-0033", "TV 스케치/만화가", "CANDIDATE"),
        ("SLOT-ES-1940s-01", "ACT-0034", "영화/무대 희극인", "CANDIDATE"),
        ("SLOT-AR-1980s-01", "ACT-0035", "영화/연극 풍자 배우", "CANDIDATE"),
        ("SLOT-HI-1990s-01", "ACT-0036", "TV 사회 풍자 코미디언", "CANDIDATE"),
        ("SLOT-KO-2000s-01", "ACT-0037", "예능 MC/코미디언", "CANDIDATE"),
        ("SLOT-JA-1990s-01", "ACT-0038", "만자이/TV 코미디언", "CANDIDATE"),
        ("SLOT-EN-1920s-02", "ACT-0039", "무성영화 희극배우", "IN_PROGRESS"),
    ]
    for sid, aid, role, st in slot_updates:
        conn.execute("UPDATE creator_slots SET actor_id=?, creator_role=?, status=? WHERE slot_id=?", (aid, role, st, sid))

    # 4. Register new sources & cases (PMC13721779, PMC13736775, Chekhov Ionitch)
    new_sources = [
        ("SRC-OA-08", "Viewers Actively Extract and Maintain Spontaneous Theory of Mind Representations in Dramatic Irony Scenes", "PMC13721779 Authors", 2026, "PMC Open Access", None, "https://pmc.ncbi.nlm.nih.gov/articles/PMC13721779/", "paper", "full_text_verified", "PMC13721779.", "Harold Lloyd 극적 아이러니 아이트래킹 원문 분석 완료", "EVIDENCE_EXTRACTED", "PMC Open Access", "02_SOURCE_LIBRARY/논문/PMC13721779.txt"),
        ("SRC-OA-09", "Enhanced multimodal transformer framework for sarcasm detection with particle swarm optimization based feature fusion", "PMC13736775 Authors", 2026, "PMC Open Access", None, "https://pmc.ncbi.nlm.nih.gov/articles/PMC13736775/", "paper", "full_text_verified", "PMC13736775.", "MUStARD 다중모달 반어 탐지 원문 분석 완료", "EVIDENCE_EXTRACTED", "PMC Open Access", "02_SOURCE_LIBRARY/논문/PMC13736775.txt"),
        ("SRC-GUT-06", "The Lady with the Dog and Other Stories — Ionitch (Project Gutenberg #13415)", "Anton Chekhov", 1898, "Project Gutenberg", None, "https://www.gutenberg.org/ebooks/13415", "historical", "full_text_verified", "Chekhov, A. (1898). Ionitch. Gutenberg #13415.", "원문 직접 확보 (02_SOURCE_LIBRARY/역사사료/Chekhov_pg13415.txt)", "FULLTEXT_ACQUIRED", "Public Domain", "02_SOURCE_LIBRARY/역사사료/Chekhov_pg13415.txt"),
    ]
    for s in new_sources:
        conn.execute(
            """INSERT OR IGNORE INTO sources
               (source_id, title, authors, year, venue, doi, url, source_type, access_scope, citation_text, notes, source_status, license, verified_date, fulltext_path)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,'2026-12-09',?)""",
            s,
        )

    new_cases = [
        (
            "COR-A-011", "A", "안톤 체호프 <이오니치(Ionitch)>(1898) — 지방 도시 최고 교양인 투르킨 가문의 허세와 무표정 농담", "T3", "historical_record",
            "지루한 지방 소도시 S에서 '가장 교양 있고 재능 있는 가문'으로 꼽히는 투르킨 씨가 자선 공연에서 장군 역으로 우스꽝스럽게 기침을 하며 농담인지 진담인지 알 수 없는 표정을 짓는 풍자 장면.",
            "SRC-GUT-06", "DIV-10", "D", "Chekhov_pg13415.txt lines 1600-1622 (Project Gutenberg #13415)",
            ("provincial_satire_deadpan", "he always wore an expression from which it was impossible to tell whether he were joking or in earnest.", "en", "short_story", "러시아어 원전의 Constance Garnett 영어 번역본"),
            ("ACT-0028", "19세기 말 러시아 독자", "지방 소도시 S의 투르킨 저택", "스스로를 교양 엘리트라 믿는 속물 vs 서술자의 냉정한 시선", "제정 러시아 지방 도시", "1890s"),
            ("UNKNOWN (당대 독자 실제 반응 미측정)", "unverified", "unverified", "unverified", "도시 전체의 속물근성 해부로 이어짐"),
            make_axes(
                U01=("원본 자료", "SRC-GUT-06 (Chekhov_pg13415.txt lines 1600-1622 직접 확인)", "observed"),
                U02=("행위자 및 수용자", "이반 페트로비치 투르킨, 지방 도시 주민, 독자", "observed"),
                U03=("환경과 사회적 상황", "지방 소도시 S의 사교계", "observed"),
                U05=("사건 순서", "주민들의 '최고 교양 가문' 칭송 → 실상은 우스꽝스러운 기침 연기와 진담/농담 불명 표정", "observed"),
                U06=("인지 기제 후보", "사회적 평판('교양')과 실제 행동('기침 연기')의 아이러니한 낙차", "inferred"),
                U13=("표현 및 실제 반응", "UNKNOWN", "unverified"),
                U18=("증거와 불확실성", "영문 번역본 원문 확인; 러시아어 원문 대조 가능", "reported"),
            ),
            ["PAT-003", "PAT-006"], ["G14", "G19", "G20"]
        ),
        (
            "COR-I-002", "I", "해럴드 로이드 무성 희극에서의 극적 아이러니와 자발적 마음이론 아이트래킹 (PMC13721779)", "T3", "direct_experiment",
            "Harold Lloyd 무성 희극 6장면(Establisher-Installation-Exploitation)을 이용한 아이트래킹 실험(n=24, Exp2 포함). 비밀 정보를 받은 Installation 집단이 표상 충돌 순간 더 긴 응시/고정 지속시간을 보임.",
            "SRC-OA-08", "DIV-04", "B", "PMC13721779 Exp 1 (n=24, t= -10.88, p<.001, d=4.44) & Exp 2",
            ("dramatic_irony_silent_film", "Harold Lloyd silent comedy excerpts (Never Weaken 1921, Girl Shy 1924, The Freshman 1925)", None, "silent_film", "무성 시각 코미디"),
            ("ACT-0039", "실험 참가자(n=24, Birkbeck MERLiN lab)", "아이트래킹 실험실(EyeLink 1000Hz)", "관객(진실 앎) vs 무성영화 주인공(오해)", "1920년대 미국 영화 / 2020년대 실험", "2020s"),
            ("DI 이해 점수 Installation M=8.75 vs Control M=0.83 (p<.001); 충돌 순간 고정 지속시간 증가", "unverified", "unverified", "reported", "자발적 마음이론(SToM) 실시간 유지 입증"),
            make_axes(
                U01=("원본 자료", "SRC-OA-08 (PMC13721779 전문 확인)", "observed"),
                U02=("행위자 및 수용자", "Harold Lloyd(영상) 및 실험 참가자 24명", "reported"),
                U05=("사건 순서", "Establisher → Installation(비밀정보) → Exploitation(충돌)", "reported"),
                U10=("인지 요구 능력", "자발적 마음이론(SToM) 및 거짓 믿음(false belief) 동시 유지", "reported"),
                U17=("실험과 대조군", "Installation vs Control (시각 입력 동일, 서사 정보만 조작)", "reported"),
                U18=("증거와 불확실성", "유머 재미 점수 자체보다는 인지 부하/시선 고정 측정 중심", "reported"),
            ),
            ["PAT-001"], ["G08", "G26", "G27"]
        ),
        (
            "COR-K-003", "K", "다중모달(텍스트·음성·영상) PSO 융합 기반 반어/빈정거림 탐지 (PMC13736775)", "T3", "direct_experiment",
            "RoBERTa(텍스트) + HuBERT(음성) + ViViT(영상)를 PSO로 가중 융합하여 MUStARD 데이터셋에서 반어(sarcasm) 탐지 정확도 94%, F1=0.94 달성.",
            "SRC-OA-09", "DIV-09", "B", "PMC13736775 Abstract & Evaluation (MUStARD dataset, Acc=94%, F1=0.94)",
            ("multimodal_sarcasm_mustard", "MUStARD 시트콤 대화 텍스트 + 음성 운율 + 안면/제스처 영상", "en", "multimodal_video", "영어 시트콤 벤치마크"),
            ("ACT-0008", "AI 다중모달 분류기", "컴퓨터공학 벤치마크 실험", "언어-비언어 교차 모달 불일치", "현대", "2020s"),
            ("Accuracy 94%, Weighted F1 0.94", "not_applicable", "not_applicable", "reported", "단일 모달리티 대비 성능 우위"),
            make_axes(
                U01=("원본 자료", "SRC-OA-09 (PMC13736775 전문 확인)", "observed"),
                U06=("인지 기제 후보", "발화 문자 의미와 운율/표정 간 경로 충돌(THY-005)", "inferred"),
                U17=("실험과 대조군", "Unimodal vs Attention/Graph/PSO Fusion 비교", "reported"),
                U18=("증거와 불확실성", "영어 시트콤 벤치마크 한정; 한국어/일상 대화 일반화 미검증", "reported"),
            ),
            ["PAT-001"], ["G23", "G25"]
        ),
    ]

    for (cid, ctype, title, tier, nature, summary, sid, div_id, etype, loc, stim, ctx, resp, axes_json, pat_ids, field_ids) in new_cases:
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
               VALUES (?,?, '1.0', ?, 'GELOTOLOGY_LAB_AUDIT_BATCH4')""",
            (f"UHN-{cid}", cid, axes_json),
        )
        for pid in pat_ids:
            conn.execute("INSERT OR IGNORE INTO case_patterns (case_id, pattern_id) VALUES (?, ?)", (cid, pid))
        for fid in field_ids:
            conn.execute("INSERT OR IGNORE INTO case_fields (case_id, field_id) VALUES (?, ?)", (cid, fid))

    conn.execute("UPDATE research_tasks SET status='COMPLETED', output_files='02_SOURCE_LIBRARY/역사사료/Chekhov_pg13415.txt, 02_SOURCE_LIBRARY/논문/분석_PMC13721779_심층분석.md', findings_summary='10개 언어권 21슬롯 확장, 체호프 원문(COR-A-011), PMC13721779/13736775 전문 분석 완료' WHERE task_id='TSK-016'")
    conn.executemany(
        """INSERT OR IGNORE INTO research_tasks
           (task_id, division_id, title, purpose, priority, required_sources, model_level, depends_on, completion_criteria, status, output_files, findings_summary)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
        [
            ("TSK-017", "DIV-06", "DAY 12: 고대 동아시아·인도·중동 역사 유머 사료 확장 (고전 원전 기반)", "서구 편향 탈피를 위한 비서구권 고전 유머 사료 최소 3건 확보 및 분석", 1, "OpenAlex/Crossref/Archive", "LEVEL_2", "TSK-016", "비서구권 C/D 사례 3건 이상 DB 등록", "PENDING", None, None),
            ("TSK-018", "DIV-03", "DAY 13: 웃음 신경과학·임상(fMRI/뇌병변) PMC 전문 5편 추가 확보", "목표 100편 전문 분석을 향한 신경과학·병리학 2차 대량 수집", 1, "NCBI PMC", "LEVEL_2", "TSK-016", "신규 PMC 전문 5편 EVIDENCE_EXTRACTED", "PENDING", None, None),
            ("TSK-019", "DIV-08", "DAY 14: 650슬롯 중 100명 인물 카드 목표 달성을 위한 3차 확장", "글로벌 인물 27명 → 50명+ 확장 및 대표작 1차 검증", 2, "Crossref/Archive/Gutenberg", "LEVEL_1", "TSK-016", "actors 50명 이상 및 슬롯 매핑", "PENDING", None, None),
            ("TSK-020", "DIV-01", "DAY 15: 기존 이론 30개 비교 매트릭스 구축 (1차 15개 이론)", "고전·인지·언어·진화·사회·신경 이론 비교표 작성", 2, "06_HYPOTHESES", "LEVEL_3", "TSK-014", "15개 이상 이론 비교 매트릭스", "PENDING", None, None),
        ],
    )

    conn.commit()
    conn.close()
    print("[OK] Fixed 7 audit issues, enriched verified UHN axes, completed TSK-016, and queued TSK-017~020.")


if __name__ == "__main__":
    main()
