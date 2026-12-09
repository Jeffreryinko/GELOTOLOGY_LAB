#!/usr/bin/env python3
"""
seed_day2_actors_cases.py — 글로벌 유머 인물 10인 등록 + 원문/원자료 기반 실제 사례 6건(A 2건, D 4건) 등록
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
        "U13": ("표현 및 실제 반응", "UNKNOWN (관객/독자 실제 웃음 반응 미확인)", "unverified"),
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

    # 1. Register remaining comparative actors (Chaplin=ACT-0012, Keaton=ACT-0006 already exist)
    actors = [
        ("ACT-0016", "Rowan Atkinson (Mr. Bean)", "human_creator", "en", "UK", "1990s", None, "비언어 신체·무표정 희극 대표 인물"),
        ("ACT-0017", "Stephen Chow (주성치 / 周星馳)", "human_creator", "zh-yue", "Hong Kong", "1990s-2000s", None, "모레이타우(無厘頭) 초현실 부조리 코미디"),
        ("ACT-0018", "Lee Joo-il (이주일)", "human_creator", "ko", "South Korea", "1980s", None, "한국 1980년대 정적·자기비하 희극인"),
        ("ACT-0019", "Choi Yang-rak (최양락)", "human_creator", "ko", "South Korea", "1980s-1990s", None, "한국 권력 풍자·느린 충청도 화법 희극인"),
        ("ACT-0020", "Shimura Ken (志村けん)", "human_creator", "ja", "Japan", "1970s-1990s", None, "일본 슬랩스틱·바보 영주 캐릭터"),
        ("ACT-0021", "George Carlin", "human_creator", "en", "USA", "1970s-2000s", None, "미국 언어 금기·사회 비판 스탠드업"),
        ("ACT-0022", "Kim Yu-jeong (김유정)", "human_creator", "ko", "Korea", "1930s", None, "1930년대 한국 농촌 서사 해학 작가"),
        ("ACT-0023", "Mark Twain (Samuel Clemens)", "human_creator", "en", "USA", "1860s-1880s", None, "19세기 미국 풍자·여행기 작가"),
    ]
    conn.executemany(
        "INSERT OR IGNORE INTO actors (actor_id, name, actor_type, language_code, region, era_decade, species_scientific_name, notes) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        actors,
    )

    # 2. Sources
    sources = [
        ("SRC-GUT-01", "The Innocents Abroad (Project Gutenberg eBook #3176)", "Mark Twain", 1869, "Project Gutenberg", None, "https://www.gutenberg.org/ebooks/3176", "historical", "full_text_verified", "Twain, M. (1869). The Innocents Abroad. Project Gutenberg #3176.", "DAY 02 원문 직접 확보 (02_SOURCE_LIBRARY/역사사료/Twain_pg3176.txt)"),
        ("SRC-LIT-01", "동백꽃 (『조광』 1936년 5월호 수록 단편소설)", "김유정", 1936, "조광", None, None, "historical", "secondary_citation", "김유정 (1936). 동백꽃. 조광.", "한국 근대 단편소설 정전 (1936)"),
        ("SRC-VID-01", "Mr. Bean Episode 1: The Exam Scene (1990)", "Rowan Atkinson, Richard Curtis", 1990, "ITV / Tiger Aspect", None, None, "video", "secondary_citation", "Atkinson, R. (1990). Mr. Bean Ep. 1: The Exam.", "원본 방송 녹취 미보유, 2차 서지 확인"),
        ("SRC-VID-02", "Shaolin Soccer (소림축구, 2001) — Daily Life Kung Fu Scene", "Stephen Chow", 2001, "Universe Entertainment", None, None, "video", "secondary_citation", "Chow, S. (2001). Shaolin Soccer [Film].", "원본 영상 파일 미보유, 2차 서지 확인"),
    ]
    for s in sources:
        status = "FULLTEXT_ACQUIRED" if s[8] == "full_text_verified" else "METADATA_VERIFIED"
        ft = "02_SOURCE_LIBRARY/역사사료/Twain_pg3176.txt" if s[0] == "SRC-GUT-01" else None
        conn.execute(
            """INSERT OR IGNORE INTO sources
               (source_id, title, authors, year, venue, doi, url, source_type, access_scope, citation_text, notes, source_status, verified_date, fulltext_path)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '2026-12-09', ?)""",
            (*s, status, ft),
        )

    # 3. Cases: 4 literary/scene cases (epistemic_type='D') + 2 raw individual ape events (epistemic_type='A')
    cases = [
        (
            "COR-A-003", "A", "마크 트웨인 <The Innocents Abroad>(1869) — 콜럼버스 생가 vs '콜럼버스 할머니 생가' 장면", "T3", "historical_record",
            "제노바 가이드가 화자 일행을 15분간 침묵 경외 속에 세워둔 뒤, 사실 콜럼버스 생가가 아니라 '콜럼버스 할머니 생가'라고 밝히는 장면.",
            "SRC-GUT-01", "DIV-08", "D", "Twain_pg3176.txt lines 4605-4612 (Project Gutenberg #3176)",
            ("literary_satire_reversal", "He showed us the birthplace of Christopher Columbus, and after we had reflected in silent awe before it for fifteen minutes, he said it was not the birthplace of Columbus, but of Columbus' grandmother!", "en", "written_prose", "직역 가능; 경외감과 '할머니'의 사소함 충돌"),
            ("ACT-0023", "19세기 미국 독자", "제노바 관광지 유적 앞", "허풍쟁이 가이드 vs 순진한 미국인 관광객", "19세기 미국/유럽 문화 충돌", "1860s"),
            ("UNKNOWN (당대 독자 실제 웃음 반응 미확인)", "unverified", "unverified", "unverified", "화자의 냉소적 평('가이드에게 얻은 정보는 다 들고 갈 수 있을 듯')"),
            make_axes(
                U01=("원본 자료", "SRC-GUT-01 (Twain_pg3176.txt lines 4605-4612 직접 확인)", "observed"),
                U02=("행위자 및 수용자", "화자/마크 트웨인, 제노바 가이드, 독자", "observed"),
                U03=("환경과 사회적 상황", "이탈리아 제노바 유적지 앞 15분간 경외의 침묵", "observed"),
                U04=("자극의 유형", "서사적 반전 + 언더스테이트먼트(understatement)", "observed"),
                U05=("사건 순서", "15분간 엄숙한 경외 → '콜럼버스 할머니 집' 폭로 → 어깨 으쓱 → 화자의 건조한 논평", "observed"),
                U06=("인지 기제 후보", "숭고함(경외)에서 사소함으로의 급격한 격하(bathos) + 기대 위반", "inferred"),
                U07=("언어 구조", "1인칭 회고 산문, 반어적 과소표현('carry along with us')", "observed"),
                U11=("사회 구조", "유럽 문화권위(관광 산업)에 대한 미국인 여행자의 풍자", "inferred"),
                U13=("표현 및 실제 반응", "UNKNOWN (독자 실제 웃음 반응 미측정)", "unverified"),
                U15=("문화 및 번역", "역사적 권위 vs 친족적 사소함 대비로 한국어 번역 시에도 구조 보존", "observed"),
                U18=("증거와 불확실성", "원문 100% 확인됨; 독자 반응은 미확인", "observed"),
            ),
            ["PAT-001", "PAT-003"], ["G14", "G19", "G20"]
        ),
        (
            "COR-A-004", "A", "김유정 「동백꽃」(1936) — 감자 거절 사건과 점순이의 역설적 화해('느 집엔 이거 없지?')", "T3", "historical_record",
            "점순이가 건넨 감자를 거절한 순박한 화자('나')에게 점순이가 닭싸움·울음으로 괴롭히다가, 마지막에 동백꽃 속에 쓰러뜨리며 역설적으로 화해하는 서사 해학.",
            "SRC-LIT-01", "DIV-10", "D", "김유정 「동백꽃」(1936, 『조광』) 감자 거절 및 결말부 장면",
            ("narrative_haehak_naivete", "눈치를 전혀 채지 못하는 서술자('나')의 순박한 독백과 점순이의 직설적 도발('느 집엔 이거 없지?') 간 정보 비대칭", "ko", "short_story", "강원도 방언('~유', '~니')의 어조 손실 위험"),
            ("ACT-0022", "근대 한국어 독자", "1930년대 강원도 농촌 마을", "마름 딸(점순) vs 소작인 아들(나)의 미묘한 계급·성별 긴장", "일제강점기 농촌", "1930s"),
            ("UNKNOWN (당대 독자 실제 웃음 반응 미확인)", "unverified", "unverified", "unverified", "서정적·연민적 웃음(해학)"),
            make_axes(
                U01=("원본 자료", "SRC-LIT-01 (1936년 『조광』 발표 정전; 본 VM에 원문 파일 미저장 상태)", "reported"),
                U02=("행위자 및 수용자", "어수룩한 화자('나'), 점순이, 독자", "reported"),
                U04=("자극의 유형", "서사적 정보 격차(dramatic irony) + 토속 방언 해학", "reported"),
                U05=("사건 순서", "감자 호의 거절 → 점순이의 닭싸움 보복 → 화자의 엉뚱한 대응 → 동백꽃 속 화해", "reported"),
                U06=("인지 기제 후보", "독자·점순이는 호감을 알지만 화자만 모르는 인식 비대칭 + 결핍에 대한 연민(해학)", "inferred"),
                U07=("언어 구조", "강원도 토속어·비속어적 애정 표현", "reported"),
                U11=("사회 구조", "마름-소작인 계급 격차가 10대 남녀의 서툰 호감으로 치환됨", "inferred"),
                U13=("표현 및 실제 반응", "UNKNOWN (실제 독자 웃음 반응 미측정)", "unverified"),
                U18=("증거와 불확실성", "원문 파일이 로컬에 없어 정확한 행 번호 인용은 보류", "reported"),
            ),
            ["PAT-001", "PAT-006"], ["G19", "G20"]
        ),
        (
            "COR-A-005", "A", "로언 앳킨슨 <Mr. Bean> Ep.1 (1990) — 시험장 부정행위 시도와 오답지 반전", "T2", "observed_real",
            "대학 시험장에서 대사 없이 온갖 기상천외한 방법으로 옆 사람의 답안을 훔쳐보려다 실패하고, 결국 서로 다른 과목 시험지였음을 알게 되는 무표정 신체 희극.",
            "SRC-VID-01", "DIV-08", "D", "Mr. Bean (1990) Episode 1, Exam Hall sequence",
            ("nonverbal_situational_irony", "대사 없이 과장된 안면 근육과 소품(인형·펜)을 활용한 긴장-해소 릴레이", None, "tv_comedy", "무언극 기반이라 번역 불필요"),
            ("ACT-0016", "TV 시청자", "엄숙한 대학 시험장", "규범 엄수 감독관 vs 규범 위반 주인공", "1990년대 영국", "1990s"),
            ("UNKNOWN (스튜디오 녹화 웃음 트랙 외 실제 시청자 반응 미측정)", "unverified", "unverified", "unverified", "시험 종료 종소리와 함께 절망"),
            make_axes(
                U01=("원본 자료", "SRC-VID-01 (2차 서지 확인; 로컬 영상 미보유)", "reported"),
                U03=("환경과 사회적 상황", "절대 정숙이 요구되는 시험장(고긴장 규범 공간)", "reported"),
                U04=("자극의 유형", "비언어적 신체 행동 + 상황적 아이러니", "reported"),
                U06=("인지 기제 후보", "고정밀 노력(부정행위)의 무용함(다른 시험지)에서 오는 기대 붕괴", "inferred"),
                U07=("언어 구조", "대사 거의 없음", "not_applicable"),
                U09=("신체와 음향", "과장된 눈썹·입 움직임(키튼의 무표정과 대비됨)", "reported"),
                U13=("표현 및 실제 반응", "UNKNOWN (방송 웃음 트랙은 인위적 삽입 가능성 있으므로 제외)", "unverified"),
                U18=("증거와 불확실성", "정확한 초 단위 타임스탬프는 로컬 영상 부재로 미확인", "unverified"),
            ),
            ["PAT-002"], ["G19", "G27"]
        ),
        (
            "COR-A-006", "A", "주성치 <소림축구>(2001) — 무협 초능력과 쇠락한 일상 노동의 부조리 충돌", "T2", "observed_real",
            "전설적 소림 무술(철두공·금강퇴 등)을 웅장한 무협 서사가 아닌 주차·청소·만두 빚기 등 초라한 현대 생계 노동에 진지하게 적용하는 모레이타우(無厘頭) 장면.",
            "SRC-VID-02", "DIV-08", "D", "Shaolin Soccer (2001), daily life kung fu montage",
            ("mo_lei_tau_bathos", "초현실적 무협 문법과 현대 도시 소시민의 비루한 일상을 진지하게 결합", "zh-yue", "film", "광둥어 말맛과 과장된 시각효과"),
            ("ACT-0017", "영화 관객", "현대 홍콩 도시 거리/만두 가게", "전통 무협 권위 vs 현대 자본주의 하층민", "2000년대 홍콩", "2000s"),
            ("UNKNOWN (실제 관객 웃음 반응 미측정)", "unverified", "unverified", "unverified", "과장된 시각 개그로 이어짐"),
            make_axes(
                U01=("원본 자료", "SRC-VID-02 (2차 서지 확인; 로컬 영상 미보유)", "reported"),
                U04=("자극의 유형", "장르 문법 충돌(무협 + 생활 코미디) + 진지한 태도", "reported"),
                U06=("인지 기제 후보", "고급/비장한 스키마(무협)와 저급/일상 스키마(청소·만두)의 강제 결합", "inferred"),
                U09=("신체와 음향", "과장된 CGI·슬로우모션·무표정/비장 표정", "reported"),
                U13=("표현 및 실제 반응", "UNKNOWN", "unverified"),
                U18=("증거와 불확실성", "로컬 영상 미보유로 세부 타임스탬프 미확인", "unverified"),
            ),
            ["PAT-001", "PAT-003"], ["G18", "G19", "G27"]
        ),
        (
            "COR-C-007", "C", "개별 관찰 사건: 어린 오랑우탄 Aisha의 성체 Karen 찌르기 놀림 (Event 1.1)", "T3", "observed_real",
            "Laumer et al.(2024) 원자료 Event 1.1: 어린 오랑우탄 Aisha가 성체 Karen에게 일방적으로 다가가 찌르기(poking)를 수행하며 얼굴 반응을 살핀 개별 관찰 사건.",
            "SRC-PRI-07", "DIV-02", "A", "rspb20232345_si_003.xlsx Row 2 (Event=1.1, Clip=Aisha_ObsOra_2018_01_06_b_C1)",
            ("individual_ape_tease_poking", "어린 오랑우탄 Aisha가 성체 Karen을 일방적으로 찌름(poking=1, one_sided=1, look_reaction=1)", None, "zoo_video", "비언어"),
            ("ACT-0002", "성체 오랑우탄 Karen", "샌디에이고 동물원 사육장", "어린 개체(juvenile) → 성체(adult)", "비인간 영장류", "2018-01-06"),
            ("원자료 코딩상 놀이/친화 여부는 개별 행(row)에서 확인 가능", "not_applicable", "not_applicable", "observed", "지속시간 약 32초 (3.7037e-4 day)"),
            make_axes(
                U01=("원본 자료", "rspb20232345_si_003.xlsx Event 1.1 (Aisha_ObsOra_2018_01_06_b_C1)", "observed"),
                U02=("행위자 및 수용자", "Aisha(juvenile) → Karen(adult)", "observed"),
                U04=("자극의 유형", "신체 찌르기(Poking=1)", "observed"),
                U05=("사건 순서", "접근 → 찌르기 → 얼굴 반응 확인(look_reaction=1)", "observed"),
                U06=("인지 기제 후보", "상대 반응 모니터링을 동반한 의도적 도발", "inferred"),
                U08=("시간 구조", "지속시간 약 32초 (원자료 Duration=3.7037e-4 day)", "observed"),
                U13=("표현 및 실제 반응", "인간 웃음 적용 불가; 원자료 행 단위 행동 반응 기록됨", "observed"),
                U18=("증거와 불확실성", "Figshare 원자료 파일에서 직접 추출한 개별 사건", "observed"),
            ),
            ["PAT-004"], ["G05", "G26"]
        ),
        (
            "COR-C-008", "C", "개별 관찰 사건: 어린 침팬지 Azibo의 성체 Lobo 찌르기 놀림 (Event 7.2)", "T3", "observed_real",
            "Laumer et al.(2024) 원자료 Event 7.2: 어린 침팬지 Azibo가 성체 Lobo에게 일방적으로 찌르기(poking=1)를 가하며 얼굴 반응을 살핀 개별 관찰 사건.",
            "SRC-PRI-07", "DIV-02", "A", "rspb20232345_si_003.xlsx Row 5 (Event=7.2, Clip=Azibo_ObsChimp_2017_08_01_b_C1)",
            ("individual_chimp_tease_poking", "어린 침팬지 Azibo가 성체 Lobo를 찌름(poking=1, one_sided=1, look_reaction=1)", None, "zoo_video", "비언어"),
            ("ACT-0002", "성체 침팬지 Lobo", "라이프치히 동물원 사육장", "어린 개체(juvenile) → 성체(adult)", "비인간 영장류", "2017-08-01"),
            ("원자료 행 단위 행동 반응 기록됨", "not_applicable", "not_applicable", "observed", "지속시간 약 49초 (5.6713e-4 day)"),
            make_axes(
                U01=("원본 자료", "rspb20232345_si_003.xlsx Event 7.2 (Azibo_ObsChimp_2017_08_01_b_C1)", "observed"),
                U02=("행위자 및 수용자", "Azibo(juvenile) → Lobo(adult)", "observed"),
                U04=("자극의 유형", "신체 찌르기(Poking=1)", "observed"),
                U08=("시간 구조", "지속시간 약 49초 (원자료 Duration=5.6713e-4 day)", "observed"),
                U13=("표현 및 실제 반응", "인간 웃음 적용 불가; 원자료 행 단위 기록", "observed"),
                U18=("증거와 불확실성", "Figshare 원자료 파일에서 직접 추출한 개별 사건", "observed"),
            ),
            ["PAT-004"], ["G05", "G26"]
        ),
    ]

    for (cid, ctype, title, tier, nature, summary, sid, div_id, etype, loc, stim, ctx, resp, axes_json, pat_ids, field_ids) in cases:
        conn.execute(
            """INSERT OR IGNORE INTO cases (case_id, corpus_type, title, tier, record_nature, summary, source_id, primary_division_id, epistemic_type, traceable_locator)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (cid, ctype, title, tier, nature, summary, sid, div_id, etype, loc),
        )
        conn.execute(
            """INSERT OR IGNORE INTO case_stimuli (stimulus_id, case_id, stimulus_type, raw_excerpt, language_code, medium, translation_notes)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (f"STM-{cid}", cid, stim[0], stim[1], stim[2], stim[3], stim[4]),
        )
        conn.execute(
            """INSERT OR IGNORE INTO case_contexts (context_id, case_id, actor_id, recipient_desc, environment, social_relation, cultural_context, era)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (f"CTX-{cid}", cid, ctx[0], ctx[1], ctx[2], ctx[3], ctx[4], ctx[5]),
        )
        conn.execute(
            """INSERT OR IGNORE INTO case_responses (response_id, case_id, expression_observed, laughter_occurred, felt_amusement, evidence_status, follow_up_behavior)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (f"RSP-{cid}", cid, resp[0], resp[1], resp[2], resp[3], resp[4]),
        )
        conn.execute(
            """INSERT OR IGNORE INTO uhn_analyses (analysis_id, case_id, uhn_version, axes_json, analyst)
               VALUES (?, ?, '1.0', ?, 'GELOTOLOGY_LAB_DAY02')""",
            (f"UHN-{cid}", cid, axes_json),
        )
        for pid in pat_ids:
            conn.execute("INSERT OR IGNORE INTO case_patterns (case_id, pattern_id) VALUES (?, ?)", (cid, pid))
        for fid in field_ids:
            conn.execute("INSERT OR IGNORE INTO case_fields (case_id, field_id) VALUES (?, ?)", (cid, fid))

    conn.commit()
    conn.close()
    print("[OK] Registered 10 comparative actors, 4 sources, and 6 traceable cases (2 type-A individual ape events + 4 type-D scene cases).")


if __name__ == "__main__":
    main()
