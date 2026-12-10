#!/usr/bin/env python3
"""
seed_creators_and_patterns_v5.py
- SQLite `patterns` 테이블을 6종 -> 12종 핵심 유머 패턴으로 체계 확장
- `works` 테이블을 채우고 기존 `cases.work_id`와 `actors`를 관계형으로 연결
- `case_patterns` 매핑 보강
"""
import json
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "12_DATABASE" / "gelotology.sqlite"


PATTERNS_12 = [
    (
        "PAT-001",
        "기대 배반과 스키마 전환 (Script Switch / Reversal)",
        "Script Switch / Reversal",
        "cognitive_mechanism",
        "앞선 문맥이 자연스럽게 활성화하던 제1의 해석 틀(스크립트)을 마지막 단어나 사건으로 갑자기 제2의 양립 불가능한 틀로 전환시키는 인지 기제.",
        {
            "required": ["이중 해석 가능성(script overlap)", "명확한 전환 방아쇠(disjunctor)", "부조화 해소 가능성"],
            "optional": ["휴지(pause)", "어조 급변"],
        },
    ),
    (
        "PAT-002",
        "삼단 반복과 위반 (Rule of Three)",
        "Rule of Three & Mechanical Repetition",
        "delivery",
        "유사한 두 요소를 연속 제시해 청중의 뇌에 규칙 기대를 심은 뒤, 세 번째 요소에서 규칙을 깨뜨리거나 기계적으로 밀어붙여 웃음을 유발하는 구조.",
        {
            "required": ["최소 2회 기준선 설정", "3번째 이탈 또는 부적합한 기계적 고집"],
            "optional": ["일정한 리듬감", "점층적 강도 증가"],
        },
    ),
    (
        "PAT-003",
        "가짜 진지함 / 무표정 (Deadpan Delivery)",
        "Deadpan / Under-reaction",
        "delivery",
        "상황이나 발화 내용은 극도로 부조리·과장·위험하지만, 전달자의 표정·어조·체온은 완전히 진지하고 무덤덤하게 유지해 괴리를 극대화하는 기법.",
        {
            "required": ["내용의 부조리성과 전달 태도의 극단적 진지함 간 괴리"],
            "optional": ["무표정(poker face)", "감정 절제된 건조한 어조"],
        },
    ),
    (
        "PAT-004",
        "자기비하와 지위 전복 (Self-Deprecation & Status Reversal)",
        "Self-Deprecation & Status Reversal",
        "social_function",
        "화자가 스스로의 결함을 먼저 낮추거나, 반대로 높은 권위(귀족·양반·상사)를 사소한 실수·기지로 끌어내려 사회적 긴장을 해체하는 관계 기법.",
        {
            "required": ["명확한 사회적 위계 또는 체면 기준", "위계의 안전하고 일시적인 역전"],
            "optional": ["공감 유도", "풍자적 대상 설정"],
        },
    ),
    (
        "PAT-005",
        "부조리 연쇄와 무리수 (Absurdist Escalation)",
        "Absurdist Escalation / Mo Lei Tau",
        "cognitive_mechanism",
        "현실 논리에서는 성립할 수 없는 전제를 일단 수용한 뒤, 그 비논리적 전제 위에서 극도로 진지하고 정교한 인과를 연쇄 확장하는 기법.",
        {
            "required": ["비현실적 전제의 즉각 수용", "전제 내부의 진지한 논리 일관성"],
            "optional": ["장르 충돌(예: 무협+일상 노동)", "빠른 템포"],
        },
    ),
    (
        "PAT-006",
        "안전 경계 내 규칙 위반 (Benign Violation)",
        "Benign Violation",
        "cognitive_mechanism",
        "규범·신체·언어·질서를 위협하거나 위반하되, 동시에 '해가 없고 안전하다'는 인지적 평가가 공존할 때 웃음이 발생하는 통합 조건.",
        {
            "required": ["규범/기대 위반(Violation)", "안전성/무해함 평가(Benign)", "두 평가의 동시성"],
            "optional": ["놀이 프레임 신호(play bow, 미소)", "심리적 거리"],
        },
    ),
    (
        "PAT-007",
        "과장과 극대화 (Hyperbole & Exaggeration)",
        "Hyperbole & Exaggeration",
        "delivery",
        "현실의 규모·수치·감정·사소함을 논리적·물리적 한계 너머로 부풀려, 원래 대상의 모순이나 허세를 선명하게 폭로하는 기법.",
        {
            "required": ["기준 현실(baseline)의 명확한 인식", "의도된 비례 일탈"],
            "optional": ["진지한 수치 제시", "가짜 진지함(PAT-003)과의 결합"],
        },
    ),
    (
        "PAT-008",
        "문자 그대로의 오해 / 화용적 붕괴 (Literal Misinterpretation)",
        "Literal Misinterpretation / Pragmatic Collapse",
        "cognitive_mechanism",
        "관용적·은유적·맥락적 발화를 화자 또는 인물이 의도적으로(혹은 순진하게) 사전적·문자적 의미 그대로 해석해 대화 규칙을 붕괴시키는 기법.",
        {
            "required": ["화용적 함축과 문자적 의미의 이중 층위", "문자적 해석의 고집"],
            "optional": ["동음이의어/다의어 중첩", "권력자 질문에 대한 의도적 오독"],
        },
    ),
    (
        "PAT-009",
        "모방과 패러디 (Parody & Mimicry)",
        "Parody & Mimicry",
        "genre",
        "특정 장르·인물·권위 담론의 문체와 형식을 정밀하게 모방하되, 그 안에 전혀 어울리지 않는 저속하거나 사소한 내용을 담아 형식을 비트는 기법.",
        {
            "required": ["원형 장르/인물에 대한 청중의 공유 지식", "형식과 내용의 부조화"],
            "optional": ["미세한 동작 과장", "역사적/대중문화 인용"],
        },
    ),
    (
        "PAT-010",
        "침묵과 타이밍 (Pause, Silence & Timing)",
        "Pause, Silence & Timing",
        "delivery",
        "말을 멈추는 시간적 공백(Beat/Pause)이나 반응 지연을 의도적으로 배치해 청중이 스스로 앞뒤 모순을 조립하고 긴장을 증폭하게 만드는 시간 공학.",
        {
            "required": ["기대 형성 직후의 의도적 시간 공백", "공백 이후의 정확한 해소 또는 응시"],
            "optional": ["시선 고정", "호흡 조절", "집단 동기화"],
        },
    ),
    (
        "PAT-011",
        "관점 전환과 재프레이밍 (Perspective Shift & Reframing)",
        "Perspective Shift & Reframing",
        "cognitive_mechanism",
        "동일한 사건이나 사물을 전혀 다른 관찰자(예: 동물·외계인·순진한 아이·냉소적 관료)의 시선으로 재배치하여 일상의 당연함을 낯설게 만드는 기법.",
        {
            "required": ["익숙한 대상/관습", "비일상적 관찰자 시점의 일관된 적용"],
            "optional": ["풍자적 거리두기", "어린이/동물의 화자화"],
        },
    ),
    (
        "PAT-012",
        "아이러니와 풍자 (Irony & Satire)",
        "Irony & Satire",
        "social_function",
        "표면적으로는 칭찬·동의·복종의 언어를 구사하지만 맥락상 정반대의 비판·조롱을 전달함으로써 권위·위선·사회 모순을 겨냥하는 기법.",
        {
            "required": ["표면 발화와 실제 의도의 정반대 대립", "공유된 맥락 단서"],
            "optional": ["반어적 억양", "사회적 표적(target)"],
        },
    ),
]


WORKS_TO_ADD = [
    ("WRK-001", "Steamboat Bill, Jr. (스팀보트 빌 주니어)", "ACT-0006", 1928, "Silent Physical Comedy", "Film", "en", "SRC-0012"),
    ("WRK-002", "The Innocents Abroad (해외 유람기)", "ACT-0023", 1869, "Travel Satire", "Literature", "en", "SRC-0035"),
    ("WRK-003", "동백꽃 (The Camellias)", "ACT-0022", 1936, "Rural Humorous Short Story", "Literature", "ko", "SRC-0037"),
    ("WRK-004", "Mr. Bean Episode 1: The Exam", "ACT-0016", 1990, "Nonverbal Situational Comedy", "Television", "en", None),
    ("WRK-005", "Shaolin Soccer (소림축구 / 少林足球)", "ACT-0017", 2001, "Mo Lei Tau Sports Comedy", "Film", "zh-yue", None),
    ("WRK-006", "The Importance of Being Earnest (진지함의 중요성)", "ACT-0024", 1895, "Comedy of Manners / Farce", "Drama", "en", "SRC-0036"),
    ("WRK-007", "Twelfth Night (십이야)", "ACT-0026", 1601, "Romantic / Satirical Comedy", "Drama", "en", None),
    ("WRK-008", "Tartuffe (타르튀프)", "ACT-0025", 1664, "Satirical Comedy", "Drama", "fr", None),
    ("WRK-009", "Three Men in a Boat (보트 탄 세 남자)", "ACT-0027", 1889, "Comic Travelogue", "Literature", "en", None),
    ("WRK-010", "Ionitch (이오니치)", "ACT-0028", 1898, "Realist Satire", "Literature", "ru", None),
    ("WRK-011", "Modern Times (모던 타임즈)", "ACT-0012", 1936, "Silent Industrial Satire", "Film", "en", None),
    ("WRK-012", "Safety Last! / Harold Lloyd Silent Works", "ACT-0039", 1923, "Thrill Comedy", "Film", "en", None),
    ("WRK-013", "De Oratore (웅변가론)", "ACT-0004", -55, "Classical Rhetoric", "Treatise", "la", None),
    ("WRK-014", "Philogelos (필로겔로스 / 웃음을 사랑하는 자)", "ACT-0013", 400, "Ancient Joke Collection", "Manuscript", "grc", None),
    ("WRK-015", "조선 후기 판소리·마당극 사설 (양반 풍자)", "ACT-0014", 1800, "Folk Satire Performance", "Oral Performance", "ko", None),
]

CASE_WORK_LINKS = {
    "COR-A-001": "WRK-001",
    "COR-A-002": "WRK-015",
    "COR-A-003": "WRK-002",
    "COR-A-004": "WRK-003",
    "COR-A-005": "WRK-004",
    "COR-A-006": "WRK-005",
    "COR-A-007": "WRK-006",
    "COR-A-008": "WRK-007",
    "COR-A-009": "WRK-008",
    "COR-A-010": "WRK-009",
    "COR-A-011": "WRK-010",
    "COR-B-001": "WRK-013",
    "COR-B-002": "WRK-014",
    "COR-I-001": "WRK-011",
    "COR-I-002": "WRK-012",
}

CASE_PATTERN_LINKS = [
    ("COR-A-001", "PAT-003", "primary"),
    ("COR-A-001", "PAT-006", "secondary"),
    ("COR-A-002", "PAT-004", "primary"),
    ("COR-A-002", "PAT-012", "secondary"),
    ("COR-A-003", "PAT-001", "primary"),
    ("COR-A-003", "PAT-010", "secondary"),
    ("COR-A-003", "PAT-003", "secondary"),
    ("COR-A-004", "PAT-011", "primary"),
    ("COR-A-004", "PAT-012", "secondary"),
    ("COR-A-005", "PAT-005", "primary"),
    ("COR-A-005", "PAT-003", "secondary"),
    ("COR-A-006", "PAT-005", "primary"),
    ("COR-A-006", "PAT-009", "secondary"),
    ("COR-A-007", "PAT-001", "primary"),
    ("COR-A-007", "PAT-003", "secondary"),
    ("COR-A-008", "PAT-012", "primary"),
    ("COR-A-008", "PAT-004", "secondary"),
    ("COR-A-009", "PAT-002", "primary"),
    ("COR-A-009", "PAT-004", "secondary"),
    ("COR-A-010", "PAT-007", "primary"),
    ("COR-A-010", "PAT-011", "secondary"),
    ("COR-A-011", "PAT-003", "primary"),
    ("COR-A-011", "PAT-012", "secondary"),
    ("COR-D-001", "PAT-008", "primary"),
    ("COR-D-002", "PAT-008", "primary"),
    ("COR-I-001", "PAT-002", "primary"),
    ("COR-I-001", "PAT-007", "secondary"),
]


def main() -> None:
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")

    for pid, name_ko, name_en, layer, definition, cond in PATTERNS_12:
        conn.execute(
            """
            INSERT INTO patterns (pattern_id, name_ko, name_en, layer, definition, conditions_json)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(pattern_id) DO UPDATE SET
                name_ko=excluded.name_ko,
                name_en=excluded.name_en,
                layer=excluded.layer,
                definition=excluded.definition,
                conditions_json=excluded.conditions_json
            """,
            (pid, name_ko, name_en, layer, definition, json.dumps(cond, ensure_ascii=False)),
        )

    for wid, title, actor_id, year, genre, medium, lang, src_id in WORKS_TO_ADD:
        # Ensure source_id exists before linking, else NULL
        valid_src = None
        if src_id:
            row = conn.execute("SELECT 1 FROM sources WHERE source_id=?", (src_id,)).fetchone()
            if row:
                valid_src = src_id
        conn.execute(
            """
            INSERT INTO works (work_id, title, actor_id, year, genre, medium, language_code, source_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(work_id) DO UPDATE SET
                title=excluded.title,
                actor_id=excluded.actor_id,
                year=excluded.year,
                genre=excluded.genre,
                medium=excluded.medium,
                language_code=excluded.language_code,
                source_id=excluded.source_id
            """,
            (wid, title, actor_id, year, genre, medium, lang, valid_src),
        )

    for cid, wid in CASE_WORK_LINKS.items():
        conn.execute("UPDATE cases SET work_id=? WHERE case_id=?", (wid, cid))

    for cid, pid, role in CASE_PATTERN_LINKS:
        exists_c = conn.execute("SELECT 1 FROM cases WHERE case_id=?", (cid,)).fetchone()
        if exists_c:
            conn.execute(
                """
                INSERT INTO case_patterns (case_id, pattern_id, notes)
                VALUES (?, ?, ?)
                ON CONFLICT(case_id, pattern_id) DO UPDATE SET notes=excluded.notes
                """,
                (cid, pid, f"role={role}"),
            )

    conn.commit()
    p_cnt = conn.execute("SELECT COUNT(*) FROM patterns").fetchone()[0]
    w_cnt = conn.execute("SELECT COUNT(*) FROM works").fetchone()[0]
    cp_cnt = conn.execute("SELECT COUNT(*) FROM case_patterns").fetchone()[0]
    conn.close()
    print(f"[OK] patterns={p_cnt}, works={w_cnt}, case_patterns={cp_cnt}")


if __name__ == "__main__":
    main()
