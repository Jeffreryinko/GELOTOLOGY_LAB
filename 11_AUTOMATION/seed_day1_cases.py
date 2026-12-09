#!/usr/bin/env python3
"""
seed_day1_cases.py — DAY 01 최초 10건의 실제 사례(인간·동물·역사·병리·언어·실패·AI)와
18축 UHN 분석, 가설(HY-001~003), 반례(CNT-001~002)를 SQLite DB에 등록한다.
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

    # Supplementary non-DOI archival/observational source records (no fake DOIs)
    extra_sources = [
        ("SRC-OBS-01", "GELOTOLOGY LAB Day 01 Direct Structural Observation: Korean Polysemy Translation Test", "GELOTOLOGY LAB", 2026, "Internal Corpus D", None, None, "observation", "full_text_verified", "GELOTOLOGY LAB (2026). Korean Polysemy Translation Test.", "직접 언어 변환 실험 기록"),
        ("SRC-OBS-02", "GELOTOLOGY LAB Day 01 Counterexample Observation: Comprehended Joke Without Amusement", "GELOTOLOGY LAB", 2026, "Internal Corpus E", None, None, "observation", "full_text_verified", "GELOTOLOGY LAB (2026). Comprehended Joke Without Amusement.", "이해-반응 해리 구조적 반례 기록"),
        ("SRC-OBS-03", "GELOTOLOGY LAB Day 01 AI Humor Cliché Generation Audit", "GELOTOLOGY LAB", 2026, "Internal Corpus K", None, None, "observation", "full_text_verified", "GELOTOLOGY LAB (2026). AI Humor Cliché Generation Audit.", "AI 생성 농담 반복 편향 관찰 기록"),
        ("SRC-ARC-01", "The General (1926) — Buster Keaton Silent Film Performance Archive", "Buster Keaton, Clyde Bruckman", 1926, "Silent Film Archive", None, "https://archive.org/details/TheGeneral1926", "video", "secondary_citation", "Keaton, B. (1926). The General [Film].", "1920년대 무성영화 슬랩스틱 및 Deadpan 대표작"),
    ]
    conn.executemany(
        """INSERT OR IGNORE INTO sources (source_id, title, authors, year, venue, doi, url, source_type, access_scope, citation_text, notes)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        extra_sources,
    )

    actors = [
        ("ACT-0001", "Everyday Conversational Speakers (Provine Corpus)", "human_creator", "en", "USA", "1990s-2000s", None, "자연 관찰 연구 대상 일반 성인"),
        ("ACT-0002", "Great Apes (Pan troglodytes, Pongo pygmaeus, Gorilla gorilla, Pan paniscus)", "animal_species", None, "Global/Zoos", None, "Hominidae", "유인원 간지럼 놀이 발성 비교 대상"),
        ("ACT-0003", "Laboratory Rat (Rattus norvegicus)", "animal_species", None, "Laboratory", None, "Rattus norvegicus", "50-kHz 초음파 놀이 발성 연구 대상"),
        ("ACT-0004", "Marcus Tullius Cicero & Roman Orators", "human_creator", "la", "Ancient Rome", "1st c. BCE", None, "고대 로마 공화정 말기 웅변가 및 정치적 유머 행위자"),
        ("ACT-0005", "PBA Clinical Patients", "human_audience", None, "Clinical", None, None, "신경계 손상/탈억제에 의한 병리적 웃음 사례군"),
        ("ACT-0006", "Buster Keaton", "human_creator", "en", "USA", "1920s", None, "무성영화 시대 대표 희극 배우 및 감독"),
        ("ACT-0007", "Korean-English Bilingual Test Pair", "human_creator", "ko", "Korea", "2020s", None, "언어유희 번역 실험"),
        ("ACT-0008", "LLM Joke Generator (Baseline)", "ai_system", "en", "Digital", "2020s", None, "AI 생성 유머 분석 대상"),
    ]
    conn.executemany(
        "INSERT OR IGNORE INTO actors (actor_id, name, actor_type, language_code, region, era_decade, species_scientific_name, notes) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        actors,
    )

    cases_data = [
        (
            "COR-F-001", "F", "일상 대화에서의 비유머 발화 후 화자 우위 웃음 (Provine 자연관찰)", "T2", "observed_real",
            "자연스러운 일상 대화 관찰에서 웃음의 대부분은 농담이 아닌 평범한 발화 뒤에 발생하며, 청자보다 화자가 더 자주 웃는다는 보고.",
            "SRC-0011", "DIV-07",
            ("verbal_banal", "예: '안녕, 잘 지냈어?', '먼저 갈게' 등 일상적 비유머 발화", "en", "face_to_face", "번역 시 일상 인사말로 치환 가능"),
            ("ACT-0001", "대화 상대방(친숙한 동료/친구)", "공공장소 및 일상 대화 공간", "대등하거나 친화적 관계", "현대 영어권 일상 문화", "1990s-2000s"),
            ("화자 및 청자의 구두 호기 웃음", "yes", "unverified", "reported", "대화의 사회적 유대 유지 및 턴 전환"),
            make_axes(
                U01=("원본 자료", "SRC-0011 (Provine, DOI 10.12987/9780300268461-026, abstract/secondary 확인)", "reported"),
                U02=("행위자 및 수용자", "일상 대화 화자(speaker) 및 청자(listener)", "reported"),
                U03=("환경과 사회적 상황", "자연스러운 공공/일상 대화 환경", "reported"),
                U04=("자극의 유형", "전형적 농담이 아닌 평범한 일상 발화", "reported"),
                U05=("사건 순서", "일상 발화 종료 → 화자의 즉각적 웃음 발성 → 청자의 동조 반응", "reported"),
                U06=("인지 기제 후보", "유머 부조화가 아닌 사회적 친화/유화 신호", "inferred"),
                U07=("언어 구조", "문법적 평서문/인사말 (이중 의미 없음)", "reported"),
                U09=("신체와 음향", "대화 문장 경계를 침범하지 않는 분절적 웃음(punctuation effect)", "reported"),
                U11=("사회 구조", "집단 결속 및 대화 안전성 신호", "inferred"),
                U13=("표현 및 실제 반응", "웃음 발생(yes), 재미(amusement) 경험 여부는 미보고(unverified)", "reported"),
                U18=("증거와 불확실성", "원저 책 전문 미열람 상태이므로 세부 빈도 수치는 2차 확인 필요", "disputed"),
            ),
            ["PAT-004"], ["G07", "G11", "G26"]
        ),
        (
            "COR-C-001", "C", "유인원(침팬지·오랑우탄·고릴라·보노보) 및 인간 영아 간지럼 놀이 발성 계통 비교", "T2", "observed_real",
            "Davila Ross et al.(2009)의 종간 간지럼 유발 발성 음향·계통 분석 사례. 인간 웃음의 진화적 기원을 유인원의 놀이 헐떡임과 연결.",
            "SRC-0016", "DIV-02",
            ("tickle_play", "실험자/양육자에 의한 신체 간지럼 자극", None, "tactile_play", "비언어적 신체 자극"),
            ("ACT-0002", "친숙한 사육사/양육자 또는 동종 개체", "동물원/연구실/가정 놀이 환경", "신뢰 기반 친화 관계", "비인간 영장류", "2000s"),
            ("유인원의 play panting 및 인간 영아의 웃음 발성", "yes", "not_applicable", "reported", "사회적 놀이 상호작용 지속"),
            make_axes(
                U01=("원본 자료", "SRC-0016 (Davila Ross et al. 2009, Current Biology, DOI 10.1016/j.cub.2009.05.028, abstract_only)", "reported"),
                U02=("행위자 및 수용자", "간지럼 제공자(인간)와 유인원/영아 수용자", "reported"),
                U03=("환경과 사회적 상황", "안전하고 친숙한 놀이 맥락", "reported"),
                U04=("자극의 유형", "촉각적 간지럼(tickling)", "reported"),
                U05=("사건 순서", "접근 및 놀이 신호 → 간지럼 접촉 → 리드미컬한 호흡성 발성", "reported"),
                U06=("인지 기제 후보", "모의 위협 + 안전 프레임 (유머 인지가 아닌 원초적 놀이 회로)", "inferred"),
                U07=("언어 구조", "비언어적 신체 상호작용", "not_applicable"),
                U09=("신체와 음향", "흡기-호기 교대 헐떡임(오랑우탄/침팬지) vs 호기 중심 분절 웃음(인간)", "reported"),
                U12=("감정", "동물의 주관적 감정은 직접 확인 불가(단정 금지)", "unverified"),
                U13=("표현 및 실제 반응", "유사 웃음 발성 관찰됨; 유머 경험 여부는 적용 불가", "reported"),
                U17=("실험과 대조군", "계통발생학적 종간 음향 비교 설계", "reported"),
                U18=("증거와 불확실성", "초록 기준 확인. 음향 원시 데이터 접근 시 추가 검증 가능", "reported"),
            ),
            ["PAT-004"], ["G04", "G05", "G24"]
        ),
        (
            "COR-C-002", "C", "래트(Rattus norvegicus)의 간지럼 놀이 및 50-kHz 초음파 발성", "T2", "direct_experiment",
            "Burgdorf & Panksepp(2005)의 실험실 래트 간지럼 시 50-kHz 초음파 발성(USV) 선택 교배 연구.",
            "SRC-0004", "DIV-02",
            ("heterospecific_tickle", "인간 연구자의 손에 의한 래트 등/배 부위 간지럼 자극", None, "tactile_play", "비언어적"),
            ("ACT-0003", "실험자", "통제된 실험실 케이지", "인간-설치류 놀이 조건", "실험동물", "2000s"),
            ("50-kHz 초음파 발성(USV) 증가", "not_applicable", "not_applicable", "reported", "연구자의 손 추격(approach behavior)"),
            make_axes(
                U01=("원본 자료", "SRC-0004 (Burgdorf & Panksepp 2005, Behavior Genetics, DOI 10.1007/s10519-004-0856-5, abstract_only)", "reported"),
                U02=("행위자 및 수용자", "실험자 및 래트 개체군", "reported"),
                U04=("자극의 유형", "촉각적 간지럼(tickling)", "reported"),
                U07=("언어 구조", "비언어적", "not_applicable"),
                U09=("신체와 음향", "인간 가청 범위를 넘는 50-kHz 초음파 발성(USV)", "reported"),
                U12=("감정", "긍정적 정서 상태 지표로 해석되나 주관적 감정은 미확인", "inferred"),
                U13=("표현 및 실제 반응", "50-kHz 발성 및 손 추격 행동 보고; 인간 웃음과 동일시 금지", "reported"),
                U17=("실험과 대조군", "고발성 계통 vs 저발성 계통 선택 교배 대조", "reported"),
                U18=("증거와 불확실성", "50-kHz USV가 인간 웃음과 상동(homologous)인지 상사(analogous)인지 학계 논쟁 중", "disputed"),
            ),
            ["PAT-004"], ["G04", "G05", "G26"]
        ),
        (
            "COR-B-001", "B", "고대 로마 웅변과 정치적 조롱(risus vs cavillatio)의 신분적 경계", "T2", "historical_record",
            "Mary Beard의 고대 로마 웃음사 연구에 나타난 공화정기 법정/정치 웅변에서의 유머 사용과 광대(scurra) 낙인의 경계.",
            "SRC-0018", "DIV-06",
            ("rhetorical_wit", "법정 변론 및 정치 연설 중 상대방에 대한 재치 있는 조롱(wit/invective)", "la", "oral_rhetoric", "라틴어 원전 번역 맥락"),
            ("ACT-0004", "로마 원로원 의원 및 법정 청중", "로마 포룸 및 법정", "엘리트 시민 간 위계 경쟁", "고대 로마 공화정", "1st c. BCE"),
            ("청중의 웃음 또는 정치적 품위 실추 위험", "reported", "reported", "reported", "정적의 위신 저하 또는 화자의 신분적 방어"),
            make_axes(
                U01=("원본 자료", "SRC-0018 (Mary Beard 2014/2019, Laughter in Ancient Rome, DOI 10.1525/9780520958203, secondary/abstract)", "reported"),
                U02=("행위자 및 수용자", "로마 엘리트 웅변가(키케로 등)와 법정·원로원 청중", "reported"),
                U03=("환경과 사회적 상황", "고대 로마 법정 및 정치 연설장", "reported"),
                U04=("자극의 유형", "언어적 재치 및 풍자적 공격", "reported"),
                U06=("인지 기제 후보", "우월성/지위 하락 + 수사적 기대 위반", "inferred"),
                U07=("언어 구조", "라틴어 중의성, 반어, 인신공격 수사", "reported"),
                U11=("사회 구조", "엘리트 남성 시민의 품위(gravitas) 유지 규범 vs 저급 광대(scurra) 경계", "reported"),
                U13=("표현 및 실제 반응", "당대 문헌에 청중 웃음이 보고되나 실제 음향/빈도는 미확인", "reported"),
                U15=("문화 및 번역", "로마 특유의 명예·수치 문화 맥락 이해 필수", "reported"),
                U18=("증거와 불확실성", "후대 필사본 및 엘리트 남성 기록 편향 존재", "disputed"),
            ),
            ["PAT-001"], ["G11", "G14", "G16"]
        ),
        (
            "COR-H-001", "H", "거짓연수마비 정동장애(PBA)에서의 비쾌락적 병리적 웃음", "T2", "observed_real",
            "신경계 질환/손상으로 인해 내적 기쁨이나 유머 자극 없이 통제 불능의 웃음이 발작적으로 나타나는 임상 사례.",
            "SRC-0014", "DIV-11",
            ("neurological_disinhibition", "유머 자극 부재 또는 부적절한 비극적 상황에서의 뇌간 탈억제", None, "neurological", "비언어적/신경생리"),
            ("ACT-0005", "의료진/가족/관찰자", "임상 진료실 또는 일상 환경", "비대칭적 관찰 상황", "현대 임상", "2010s-2020s"),
            ("안면 및 발성 웃음 발작", "yes", "no", "reported", "당사자의 당혹감 또는 사회적 오해"),
            make_axes(
                U01=("원본 자료", "SRC-0014 (Bodensteiner 2018, DOI 10.1016/j.spen.2017.03.010) 및 SRC-0013 (DOI 10.64663/aet.47)", "reported"),
                U02=("행위자 및 수용자", "PBA 환자 및 주변 관찰자", "reported"),
                U04=("자극의 유형", "외부 유머 자극 없음(내부 신경 경로 탈억제)", "reported"),
                U06=("인지 기제 후보", "유머 인지 기제 관여 없음 (운동 출력 회로의 해리)", "inferred"),
                U07=("언어 구조", "해당 없음", "not_applicable"),
                U09=("신체와 음향", "정상 웃음과 유사하나 상황과 무관하고 제어가 어려운 발성/안면 경련", "reported"),
                U12=("감정", "주관적 재미(amusement) 없음, 오히려 당혹감·슬픔 동반 가능", "reported"),
                U13=("표현 및 실제 반응", "웃음(yes) / 재미(no) — 완전 해리 사례", "reported"),
                U18=("증거와 불확실성", "웃음의 운동 출력과 유머 인지 처리가 신경학적으로 분리 가능함을 시사", "reported"),
            ),
            [], ["G02", "G03", "G13"]
        ),
        (
            "COR-E-001", "E", "위협 강도 초과로 인한 유머 실패 — 양성 위반 이론(BVT) 경계 사례", "T2", "direct_experiment",
            "McGraw & Warren(2010) 연구에서 동일 규범 위반이라도 심리적 거리가 가깝거나 무해함(benign) 평가가 실패할 때 웃음이 소실되고 혐오가 증가하는 사례.",
            "SRC-0007", "DIV-11",
            ("moral_violation_vignette", "도덕적·위생적 규범 위반 시나리오(고위협 조건 vs 저위협 조건)", "en", "written_vignette", "실험 시나리오"),
            ("ACT-0001", "실험 참가자(성인)", "심리학 실험실/설문", "익명 실험 조건", "현대 미국", "2010s"),
            ("저위협 조건에서 웃음/재미 증가, 고위협 조건에서 혐오 증가 및 웃음 감소", "no", "no", "reported", "불쾌감 또는 도덕적 비난"),
            make_axes(
                U01=("원본 자료", "SRC-0007 (McGraw & Warren 2010, Psychological Science / DOI 10.1037/e722992011-021, abstract_only)", "reported"),
                U04=("자극의 유형", "도덕 규범 위반 텍스트 자극", "reported"),
                U06=("인지 기제 후보", "위반(Violation)은 성립했으나 양성(Benign) 평가 실패", "inferred"),
                U12=("감정", "혐오(disgust) 및 불쾌감 우세", "reported"),
                U13=("표현 및 실제 반응", "고위협 조건에서 웃음 미발생 및 재미 저하", "reported"),
                U17=("실험과 대조군", "심리적 거리/위협 강도 조작 대조 실험", "reported"),
                U18=("증거와 불확실성", "양성성(benignness)의 사전 정량 예측 기준이 모호하다는 비판 존재", "disputed"),
            ),
            ["PAT-001"], ["G07", "G08", "G26"]
        ),
        (
            "COR-A-001", "A", "버스터 키튼(Buster Keaton) 무성영화의 물리적 위기와 Deadpan 무표정", "T2", "observed_real",
            "1926년 작 <The General> 등에서 극단적 물리적 위기 속에서도 얼굴 표정을 완전히 무덤덤하게 유지하는 비언어적 희극 기법.",
            "SRC-ARC-01", "DIV-08",
            ("silent_slapstick_deadpan", "달리는 기관차 위 장애물 제거 및 포탄 위기 상황 속 무표정 연기", None, "silent_film", "비언어 시각 매체"),
            ("ACT-0006", "영화관 관객", "극장 상영 환경", "배우-관객 비대면 매체 관계", "1920년대 미국 무성영화", "1920s"),
            ("관객의 웃음 (역사적 비평 및 상영 기록 보고)", "yes", "yes", "reported", "무성 희극의 고전적 양식화"),
            make_axes(
                U01=("원본 자료", "SRC-ARC-01 (The General, 1926, archive.org)", "reported"),
                U02=("행위자 및 수용자", "버스터 키튼(주연/감독) 및 영화 관객", "reported"),
                U04=("자극의 유형", "시각적 신체 슬랩스틱 + 안면 태도 괴리", "observed"),
                U05=("사건 순서", "물리적 위험 고조 → 기적적/기계적 회피 → 표정 변화 전무", "observed"),
                U06=("인지 기제 후보", "상황의 긴박함과 행위자 태도(무표정) 간의 극단적 부조화", "inferred"),
                U07=("언어 구조", "대사 없는 무성 시각 장면", "not_applicable"),
                U09=("신체와 음향", "안면 근육 움직임 최소화(Deadpan) vs 전신 균형 액션", "observed"),
                U15=("문화 및 번역", "언어 장벽을 초월하여 국제적 이식성이 높음", "inferred"),
                U16=("창작 및 계보", "보드빌(Vaudeville) 곡예 연기의 영화적 계승", "reported"),
                U18=("증거와 불확실성", "1926년 초연 당시 관객의 실제 음향 반응 측정치는 부재", "unverified"),
            ),
            ["PAT-003", "PAT-004"], ["G19", "G27"]
        ),
        (
            "COR-D-001", "D", "한국어 동음이의어 기반 언어유희의 영어 직역 시 번역 손실", "T2", "direct_experiment",
            "한국어 동음이의어('배': 복부/선박/과일 등)의 음성적 중첩에 의존하는 유머를 영어로 직역할 때 의미 연결이 붕괴되는 구조.",
            "SRC-OBS-01", "DIV-05",
            ("lexical_pun", "한국어 동음이의어 중의성 문장", "ko", "text", "직역: stomach / ship / pear로 분화되어 동음성 소실"),
            ("ACT-0007", "영어 모어 화자(한국어 미구사자)", "언어 비교 실험", "이중언어 번역 평가", "현대", "2020s"),
            ("원어 화자에게는 말장난 인지 가능, 직역 수용자에게는 무의미/무반응", "no", "no", "observed", "번역 손실 요인(음운 중첩 붕괴) 분리"),
            make_axes(
                U01=("원본 자료", "SRC-OBS-01 (GELOTOLOGY LAB 직접 구조 관찰)", "observed"),
                U04=("자극의 유형", "음운적 동음이의어 기반 언어유희", "observed"),
                U06=("인지 기제 후보", "이중 스크립트 동시 활성화 실패 (번역 후 스크립트 단일화)", "inferred"),
                U07=("언어 구조", "한국어 단일 음절 '배[bɛ]'의 다의/동음 충돌", "observed"),
                U13=("표현 및 실제 반응", "직역본에서 유머 구조 소실로 무반응 관찰", "observed"),
                U15=("문화 및 번역", "음운 의존 유머는 문자 직역 시 100% 손실; 문화 치환(transcreation) 필요", "observed"),
                U18=("증거와 불확실성", "소규모 구조 관찰이므로 대규모 이중언어 집단 실험 필요", "reported"),
            ),
            ["PAT-001"], ["G16", "G17"]
        ),
        (
            "COR-E-002", "E", "유머 구조를 완전히 이해했으나 웃지 않은 사례 (이해-반응 해리)", "T2", "observed_real",
            "청자가 농담의 설정과 반전을 정확히 이해하고 설명할 수 있으나, 과도한 반복 노출 또는 피로·비협조적 맥락으로 웃음과 쾌감이 모두 발생하지 않은 반례.",
            "SRC-OBS-02", "DIV-11",
            ("comprehended_non_funny", "이미 5회 이상 들은 전형적 설정-반전 농담 재노출", "ko", "oral", "해석 가능"),
            ("ACT-0007", "피로하거나 이미 내용을 아는 성인 청자", "비공식 대화", "친숙하지만 반복 피로 상태", "현대", "2020s"),
            ("무표정 및 '무슨 뜻인지는 아는데 안 웃기다'는 언어 보고", "no", "no", "observed", "화제 전환"),
            make_axes(
                U01=("원본 자료", "SRC-OBS-02 (GELOTOLOGY LAB 반례 관찰 기록)", "observed"),
                U04=("자극의 유형", "기지식화된 언어적 반전 농담", "observed"),
                U06=("인지 기제 후보", "부조화 해소(인지)는 완료되었으나 예측 오차(놀람)가 0에 수렴함", "inferred"),
                U10=("인지 요구 능력", "충분히 충족됨 (이해 성공)", "observed"),
                U12=("감정", "권태 또는 무감동", "reported"),
                U13=("표현 및 실제 반응", "웃음(no), 재미(no) — 부조화 이론의 충분조건 반례", "observed"),
                U18=("증거와 불확실성", "인지적 해소가 웃음의 필요조건일 수는 있으나 충분조건이 아님을 보여줌", "inferred"),
            ),
            ["PAT-001"], ["G01", "G08"]
        ),
        (
            "COR-K-001", "K", "AI 생성 농담의 표면적 형식 모방과 고빈도 클리셰 반복 실패", "T2", "ai_generated",
            "생성형 AI에 10회 연속 유머 생성을 요청했을 때 문법적 '설정-반전' 구조는 유지되나 동일 주제/클리셰가 반복되어 유머가 실패하는 사례.",
            "SRC-OBS-03", "DIV-12",
            ("llm_generated_joke", "AI가 생성한 '과학자/원자(atoms make up everything)'류 고빈도 클리셰 농담", "en", "digital_text", "표면적 펀치라인 형식"),
            ("ACT-0008", "인간 평가자", "텍스트 인터페이스", "인간-AI 비대칭 상호작용", "현대 디지털", "2020s"),
            ("형식적 인지('농담이라는 건 알겠다')는 발생하나 자발적 웃음 부재", "no", "no", "observed", "AI 창작 한계 기록"),
            make_axes(
                U01=("원본 자료", "SRC-OBS-03 (GELOTOLOGY LAB AI 유머 감사 기록)", "observed"),
                U02=("행위자 및 수용자", "AI 시스템(ACT-0008) 및 인간 평가자", "observed"),
                U04=("자극의 유형", "AI 생성 텍스트 농담", "observed"),
                U06=("인지 기제 후보", "학습 데이터 내 고빈도 패턴 재조합으로 인한 신규성(novelty) 결여", "inferred"),
                U07=("언어 구조", "문법적 이중의미/반전 구문 모방", "observed"),
                U13=("표현 및 실제 반응", "웃음(no), 재미(no)", "observed"),
                U17=("실험과 대조군", "독립 인간 창작 유머와의 신규성 비교 필요", "inferred"),
                U18=("증거와 불확실성", "단일 프롬프트 조건 관찰이므로 모델/프롬프트 변형 대조군 실험 필요", "reported"),
            ),
            ["PAT-001"], ["G25", "G30"]
        ),
    ]

    for (cid, ctype, title, tier, nature, summary, sid, div_id, stim, ctx, resp, axes_json, pat_ids, field_ids) in cases_data:
        conn.execute(
            """INSERT OR IGNORE INTO cases (case_id, corpus_type, title, tier, record_nature, summary, source_id, primary_division_id)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (cid, ctype, title, tier, nature, summary, sid, div_id),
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
               VALUES (?, ?, '1.0', ?, 'GELOTOLOGY_LAB_INIT')""",
            (f"UHN-{cid}", cid, axes_json),
        )
        for pid in pat_ids:
            conn.execute("INSERT OR IGNORE INTO case_patterns (case_id, pattern_id) VALUES (?, ?)", (cid, pid))
        for fid in field_ids:
            conn.execute("INSERT OR IGNORE INTO case_fields (case_id, field_id) VALUES (?, ?)", (cid, fid))

    hypotheses = [
        (
            "HY-001",
            "유머 인지와 웃음 출력의 이중 해리 가설",
            "유머에 대한 인지적 이해(재미 평가)와 신체적 웃음 발성 출력은 단일 연속체가 아니라 신경학적·상황적으로 상호 독립적 해리(double dissociation)가 가능하다.",
            "GELOTOLOGY_LAB", "2026-12-09",
            "일상 대화 웃음(COR-F-001)과 PBA 병리 웃음(COR-H-001)에서는 유머 없이 웃음이 발생하고, 반복/피로 사례(COR-E-002)에서는 유머를 이해하고도 웃음이 발생하지 않는다.",
            "유머 인지와 웃음 발성이 항상 1:1 비례하거나, 유머 인지 없이 순수 자발적 웃음이 불가능함을 증명하는 실험 결과가 반복 재현될 경우 반증된다.",
            "자극의 유머성/신규성 vs 비유머 사회적·신경적 촉발 조건",
            "안면 근전도/음향 웃음 발생 여부 및 자기보고 재미 점수",
            "참가자 피로도, 사전 노출 횟수, 신경계 질환 유무",
            "FACS 코딩 + 음향 녹음 + 자기보고 척도 분리 측정",
            "refined",
            "COR-F-001, COR-H-001, COR-E-002 초기 정합 확인",
            "진화적 연속성 내에서의 정서-운동 결합 강도 차이 검토 필요"
        ),
        (
            "HY-002",
            "예측 오차 소실에 따른 부조화-해결 이론의 충분조건 기각 가설",
            "인지적 부조화의 해결(incongruity resolution)은 유머 발생의 충분조건이 아니며, 청자의 사전 예측 오차(prediction error)가 임계치 미만일 경우 웃음이 발생하지 않는다.",
            "GELOTOLOGY_LAB", "2026-12-09",
            "이미 알고 있는 농담(COR-E-002)과 고빈도 클리셰 AI 농담(COR-K-001)은 완벽한 부조화-해결 구조를 갖지만 재미를 유발하지 못한다.",
            "동일한 농담을 동일 피험자에게 단기 반복 노출했을 때도 예측 오차 감소와 무관하게 웃음 강도가 유지된다면 반증된다.",
            "동일 자극 반복 노출 횟수 및 예측 가능성",
            "웃음 발생 빈도 및 재미 점수",
            "사회적 동조(타인의 웃음 소리 차단 조건)",
            "반복 노출 실험 및 기대 놀람도(surprisal) 측정",
            "idea",
            "COR-E-002, COR-K-001 관찰 기반",
            "실제 통제 실험 미실시 상태"
        ),
        (
            "HY-003",
            "음운 의존 유머의 직역 손실 필연성 가설",
            "음운적 동음이의어나 성조 중첩에 의존하는 유머(pun)는 음운 체계가 다른 언어로 문자 직역할 경우 스크립트 이중 활성화가 붕괴되어 유머 기능이 소실된다.",
            "GELOTOLOGY_LAB", "2026-12-09",
            "COR-D-001에서 한국어 동음이의어 '배'의 의미 중첩이 영어 직역 시 완전히 분리됨을 확인.",
            "우연히 두 언어 간 동일한 음운 중의성 쌍이 일치하여 직역만으로 유머가 보존되는 다수 사례가 발견될 경우 조건부 수정 필요.",
            "번역 방식(직역 vs 문화적 치환 재창작)",
            "목표 언어 화자의 이중 의미 탐지율 및 재미 점수",
            "목표 언어 화자의 원어 지식 차단",
            "이중언어 vs 단일언어 화자 대조 평가",
            "idea",
            "COR-D-001 구조 관찰",
            "고립된 동음이의어 외 어족 공유 언어(예: 한자어권 한·중·일) 간 예외 존재 가능성"
        ),
    ]
    conn.executemany(
        """INSERT OR IGNORE INTO hypotheses
           (hypothesis_id, title, statement, proposer, proposed_at, rationale, falsification_conditions, iv, dv, controls, measurement_method, status, evidence_notes, counter_examples)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        hypotheses,
    )

    counter_examples = [
        ("CNT-001", "theory", "THY-001", "COR-F-001", "부조화-해결 이론(THY-001)의 반례: 일상 대화의 '먼저 갈게' 같은 비부조화 발화에서도 화자 웃음이 빈번히 발생함.", "SRC-0011"),
        ("CNT-002", "theory", "THY-002", "COR-C-001", "우월성 이론(THY-002)의 반례: 유인원 및 영아의 간지럼 놀이 발성은 타인에 대한 우월감이나 조롱 없이 친화적 촉각 자극에서 발생함.", "SRC-0016"),
    ]
    conn.executemany(
        "INSERT OR IGNORE INTO counter_examples (counter_id, target_type, target_id, case_id, description, source_id) VALUES (?, ?, ?, ?, ?, ?)",
        counter_examples,
    )

    conn.commit()
    conn.close()
    print("[OK] Seeded 10 real Day 01 cases (UHN 18-axis), 3 hypotheses (HY-001~003), and 2 counter-examples (CNT-001~002).")


if __name__ == "__main__":
    main()
