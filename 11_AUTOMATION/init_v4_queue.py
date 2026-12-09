#!/usr/bin/env python3
"""
init_v4_queue.py — V4.0 자율 연구 작업 대기열(TSK-001~032), 15대 핵심 프로젝트(P01~P15),
및 650슬롯 글로벌 유머 인물 마스터 프레임워크 초기화 (AI 호출 0회)
"""
import argparse
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "12_DATABASE" / "gelotology.sqlite"

PROJECTS = [
    ("P01", "유머의 최소 구성 요소 및 게놈", "유머가 성립하는 최소 인지/언어/상황 단위와 패턴 조합 법칙 규명", "ACTIVE", "HY-002", "COR-A-003,COR-E-002", "인지적 해소 없이 순수 물리/음향만으로 유머가 성립하는가?"),
    ("P02", "유머의 계통수와 전파", "장르·시대·지역별 유머 템플릿의 기원과 변형 계보 추적", "ACTIVE", None, "COR-B-002,COR-J-001", "고대 그리스 농담 구조가 현대 밈까지 보존되는 비율은?"),
    ("P03", "UHN 웃음의 악보", "웃음·침묵·발성·시선·표정의 시계열 다중모달 표기 규격 정교화", "ACTIVE", "HY-001", "COR-A-001,COR-C-007", "정밀 시간(ms) 측정 없이도 구조적 리듬 비교가 가능한가?"),
    ("P04", "웃음의 수학적·공학적 예측 모델", "예측 오차(surprisal)·안전성·반복 감쇠의 정량 모델링", "ACTIVE", "HY-002", "COR-E-002,COR-K-001", "반복 노출에 따른 재미 감쇠 곡선은 지수형인가 임계형인가?"),
    ("P05", "인물별 유머 지문", "창작자별 반복 기법·안면 전략·권력 방향성의 정량 프로파일링", "ACTIVE", None, "COR-A-001,COR-I-001,COR-A-003,COR-A-005", "키튼의 무표정과 앳킨슨의 과장 표정 중 문화 이식성이 높은 전략은?"),
    ("P06", "유머의 반감기 및 시대적 지속성", "시대 변화에 따라 유머가 소멸하거나 살아남는 조건 분석", "ACTIVE", None, "COR-B-002,COR-A-003,COR-A-004", "논리 모순 농담이 사회 풍자 농담보다 반감기가 긴가?"),
    ("P07", "언어별 번역 생존율", "12개 언어 간 5단계 번역 변환 시 유머 기제별 생존율 측정", "ACTIVE", "HY-003", "COR-D-001,COR-L-001", "음운 의존 vs 상황 의존 유머의 번역 생존율 격차는?"),
    ("P08", "실패 유머와 웃음의 경계", "이해했으나 안 웃긴 사례, 불쾌-재미 공존, 비쾌락 웃음 연구", "ACTIVE", "HY-001", "COR-E-001,COR-E-002,COR-E-003,COR-H-001", "블랙 유머에서 불쾌와 재미는 독립 축인가 역상관인가?"),
    ("P09", "웃음의 사회역학과 관계 변화", "권력 비대칭·심리적 안전감·내외집단 경계에서의 웃음 기능", "ACTIVE", "HY-005", "COR-F-001,COR-F-002,COR-F-003", "상사 유머와 부하 의례적 웃음의 Duchenne 비율 차이는?"),
    ("P10", "동물과 인간의 유희 진화", "영장류·설치류·개과·조류의 놀이 발성 및 장난 놀림 비교", "ACTIVE", "HY-004", "COR-C-001,COR-C-002,COR-C-003,COR-C-004,COR-C-005,COR-C-006,COR-C-007,COR-C-008", "래트 50kHz 발성과 인간 웃음은 상동인가 상사인가?"),
    ("P11", "인지 능력과 유머의 관계", "마음이론(ToM)·작업기억·발달 단계별 유희 능력 분석", "ACTIVE", None, "COR-G-001,COR-C-006", "영아의 기대 위반 웃음은 몇 개월부터 의도적 놀림으로 전환되는가?"),
    ("P12", "유머 역설계 및 창작 공학", "기존 사례 기제 분해 후 10대 실험 프로토콜 기반 자극 변형", "ACTIVE", None, "COR-L-001", "핵심 1개 요소(예: 15분 경외) 제거 시 유머가 붕괴하는가?"),
    ("P13", "인간과 AI의 유머 비교", "LLM 생성 유머의 클리셰 편향 및 인간 평가와의 괴리 분석", "ACTIVE", "HY-002", "COR-K-001", "AI가 예측 오차 기반의 참신한 비클리셰 유머를 생성할 수 있는가?"),
    ("P14", "외계 및 비인간 지성의 유희 조건", "무성·집단지성·불멸 존재의 유희 가능성 사고실험 (가설적 구분)", "ACTIVE", None, None, "죽음/위협이 없는 지성체에게 '양성 위반'이 성립 가능한가?"),
    ("P15", "유머 감각의 교육과 훈련", "연구소장 30일 대학원 과정 및 34과목 교육과정 구축", "ACTIVE", None, None, "체계적 사례 해부 훈련이 실제 유머 감상/창작 능력을 향상시키는가?"),
]

LANGUAGES = [
    ("ko", "한국어"), ("en", "영어"), ("ja", "일본어"), ("zh", "중국어"), ("fr", "프랑스어"),
    ("de", "독일어"), ("es", "스페인어"), ("ru", "러시아어"), ("ar", "아랍어"), ("hi", "힌디어"),
]
DECADES = [f"{y}s" for y in range(1900, 2030, 10)]

INITIAL_SLOT_MAP = [
    ("SLOT-EN-1910s-01", "ACT-0012", "무성영화 희극배우/감독", "IN_PROGRESS"),
    ("SLOT-EN-1920s-01", "ACT-0006", "무성영화 희극배우/감독", "IN_PROGRESS"),
    ("SLOT-EN-1990s-01", "ACT-0016", "비언어 TV/영화 희극인", "IN_PROGRESS"),
    ("SLOT-ZH-2000s-01", "ACT-0017", "영화감독/희극배우(광둥어)", "IN_PROGRESS"),
    ("SLOT-KO-1980s-01", "ACT-0018", "TV 코미디언", "CANDIDATE"),
    ("SLOT-KO-1980s-02", "ACT-0019", "TV 풍자 코미디언", "CANDIDATE"),
    ("SLOT-JA-1970s-01", "ACT-0020", "TV 슬랩스틱 희극인", "CANDIDATE"),
    ("SLOT-EN-1970s-01", "ACT-0021", "스탠드업 코미디언", "CANDIDATE"),
    ("SLOT-KO-1930s-01", "ACT-0022", "근대 단편소설 해학 작가", "IN_PROGRESS"),
]

TASKS = [
    ("TSK-001", "DIV-01", "DAY 01: 연구 환경·SQLite DB·UHN 18축 구축 및 학술 감사", "독립 연구소 인프라, 스키마 v1.2, UHN 규격 및 초기 문헌 감사 완료", 1, None, "LEVEL_0", None, "validate_schema.py PASS", "COMPLETED", "12_DATABASE/gelotology.sqlite", "인프라 및 v1.1/v1.2 감사 완료"),
    ("TSK-002", "DIV-02", "DAY 01 보강: 우선 문헌 7편 중 PMC 전문 확보 및 심층 분석", "PMC7533284, PMC9489288(HTML), PMC10864999, PMC13811938 전문 확보 및 증거 추출", 1, "PMC/EuropePMC", "LEVEL_3", "TSK-001", "최소 3편 이상 EVIDENCE_EXTRACTED", "COMPLETED", "02_SOURCE_LIBRARY/논문/분석_PMC*.md", "4편 전문 확보 및 심층 분석 완료"),
    ("TSK-003", "DIV-02", "DAY 02: Figshare 유인원 원자료(142×67) 통계 재현 및 개별 사건 추출", "Laumer et al.(2024) 원자료 다운로드 및 Python 재계산", 1, "10.6084/m9.figshare.c.7043065", "LEVEL_0", "TSK-002", "원자료 통계 재현 보고서 생성", "COMPLETED", "08_EXPERIMENTS/분석결과/Laumer2024_원자료_재현분석.md", "142건 원자료 100% 재현 및 개별 사건 COR-C-007, 008 등록"),
    ("TSK-004", "DIV-02", "DAY 02 보류: 래트 50 kHz Figshare 비공개 링크 원자료 확보", "https://figshare.com/s/ab8f75ecfdeaea5153b0 원자료 확인", 5, "Figshare private link", "LEVEL_0", "TSK-002", "CSV/XLSX 원자료 확보", "BLOCKED", "08_EXPERIMENTS/분석결과/Rat50kHz_Figshare_접근보고.md", "HTTP 202 JS/WAF 게이트로 자동 접근 불가 (보류)"),
    ("TSK-005", "DIV-08", "DAY 02: 글로벌 유머 인물 초기 10인 등록 및 6건 심층 비교", "10인 후보 등록, 마크 트웨인 원문 확보, 6건 장면 비교", 1, "Project Gutenberg #3176", "LEVEL_2", "TSK-001", "6건 UHN 해부 및 비교 보고서", "COMPLETED", "04_RESEARCH_DIVISIONS/08_인물매체학/DAY02_인물사례_심층비교.md", "트웨인 원문 검증 + 6건 비교 완료"),
    ("TSK-006", "DIV-02", "DAY 03-A: 유인원 원자료(142건) 가설 검증 통계 분석", "Play signal 유무가 대상자의 회피/공격 반응 감소와 관련되는지 Python 통계 검증 및 개별 사건 3건 추가", 1, "rspb20232345_si_003.xlsx", "LEVEL_0", "TSK-003", "Python 카이제곱/비율 검정 및 보노보/고릴라/자기핸디캡 개별 사례 등록", "PENDING", None, None),
    ("TSK-007", "DIV-08", "DAY 03-B: 공개 문학 원전 추가 확보 (오스카 와일드·체호프·김유정 등)", "Project Gutenberg 등에서 영·러·한 공개 원전 확보 및 실제 장면 UHN 해부 3건 이상", 1, "Project Gutenberg", "LEVEL_2", "TSK-005", "원문 확보 + 3건 이상의 검증된 D/C 사례 DB 등록", "PENDING", None, None),
    ("TSK-008", "DIV-03", "DAY 03-C: 웃음 신경과학·음향공학 오픈액세스 PMC 전문 추가 확보", "신경해부/병리적 웃음(gelastic)/음향공학 관련 PMC 오픈액세스 논문 2편 이상 확보 및 분석", 2, "NCBI PMC", "LEVEL_2", "TSK-002", "PMC 전문 확보 및 EVIDENCE_EXTRACTED 등록", "PENDING", None, None),
    ("TSK-009", "DIV-05", "DAY 04: 다국어 번역 생존율 실험 파일럿 (5단계 변환 × 3개 언어권)", "영어·한국어·일본어/중국어 유머 3건에 대해 5단계 번역 손실 비교", 2, "COR-D-001, COR-L-001", "LEVEL_3", "TSK-007", "P07 번역 생존율 파일럿 보고서", "PENDING", None, None),
    ("TSK-010", "DIV-06", "DAY 05: 고대·근대 역사 유머 사료 확장 (동서양 사료 3건+)", "고대/전근대 역사 사료 원문 또는 검증 학술사료 기반 사례 등록", 2, "Archive/Gutenberg/Crossref", "LEVEL_2", "TSK-007", "유형 C 역사 사료 3건 이상 추가", "PENDING", None, None),
    ("TSK-011", "DIV-11", "DAY 06: 실패·무반응·비쾌락 웃음(P08) 집중 반례 연구", "이해-반응 해리 및 블랙유머 양가정서 관련 실증 문헌 확보", 2, "NCBI PMC / Crossref", "LEVEL_3", "TSK-008", "P08 반례 보고서 및 실험 프로토콜 초안", "PENDING", None, None),
    ("TSK-012", "DIV-09", "DAY 07: 웃음 수학/정보이론(P04) 및 10대 실험 프로토콜 상세 설계", "예측 오차·반복 감쇠·침묵 타이밍 실험 프로토콜 10종 문서화", 3, "08_EXPERIMENTS", "LEVEL_3", "TSK-006", "10대 실험 프로토콜 마스터 문서", "PENDING", None, None),
    ("TSK-013", "DIV-12", "DAY 08: 인간 vs AI 유머(P13) 비교 실험 및 교재/출판물 1차 통합", "AI 생성 유머 vs 인간 창작 유머 구조 비교 및 제1권/제2권 원고 갱신", 3, "COR-K-001", "LEVEL_3", "TSK-009", "제1권 제2장 초안 및 DAY 03+ 교재", "PENDING", None, None),
]


def init_all() -> None:
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")

    conn.executemany(
        "INSERT OR IGNORE INTO research_projects (project_id, title, objective, status, linked_hypotheses, linked_cases, open_questions) VALUES (?,?,?,?,?,?,?)",
        PROJECTS,
    )

    slot_rows = []
    for lcode, lname in LANGUAGES:
        for dec in DECADES:
            for num in range(1, 6):
                sid = f"SLOT-{lcode.upper()}-{dec}-{num:02d}"
                slot_rows.append((sid, lcode, lname, dec, num, None, None, "EMPTY"))
    conn.executemany(
        "INSERT OR IGNORE INTO creator_slots (slot_id, language_code, language_name, decade, slot_num, actor_id, creator_role, status) VALUES (?,?,?,?,?,?,?,?)",
        slot_rows,
    )
    for sid, aid, role, st in INITIAL_SLOT_MAP:
        conn.execute("UPDATE creator_slots SET actor_id=?, creator_role=?, status=? WHERE slot_id=?", (aid, role, st, sid))

    conn.executemany(
        """INSERT OR IGNORE INTO research_tasks
           (task_id, division_id, title, purpose, priority, required_sources, model_level, depends_on, completion_criteria, status, output_files, findings_summary)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
        TASKS,
    )

    conn.commit()
    proj_c = conn.execute("SELECT COUNT(*) FROM research_projects").fetchone()[0]
    slot_c = conn.execute("SELECT COUNT(*) FROM creator_slots").fetchone()[0]
    task_counts = dict(conn.execute("SELECT status, COUNT(*) FROM research_tasks GROUP BY status").fetchall())
    conn.close()
    print(f"[OK] Projects={proj_c}, CreatorSlots={slot_c}, Tasks={task_counts}")


def list_tasks() -> None:
    conn = sqlite3.connect(DB_PATH)
    for r in conn.execute("SELECT task_id, status, model_level, priority, title FROM research_tasks ORDER BY priority, task_id").fetchall():
        print(f"  {r[0]} | {r[1]:10s} | {r[2]:7s} | P{r[3]} | {r[4]}")
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--list", action="store_true")
    args = parser.parse_args()
    init_all()
    if args.list:
        list_tasks()
