#!/usr/bin/env python3
"""
seed_taxonomy.py — 12대 연구본부, 30개 연구 분야(G01~G30), 핵심 개념, 기존 주요 이론, 초기 유머 패턴을 DB에 등록한다.
"""
import json
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "12_DATABASE" / "gelotology.sqlite"

DIVISIONS = [
    ("DIV-01", "웃음 존재론과 철학", "Ontology & Philosophy of Laughter", "01_철학정의", "웃음·유머·유희의 정의, 경계, 존재론적 조건 연구"),
    ("DIV-02", "비교생물학과 진화", "Comparative Biology & Evolution", "02_비교생물학", "인간 및 비인간 동물의 놀이 발성, 계통, 진화적 기원"),
    ("DIV-03", "신경과학과 생리학", "Neuroscience & Physiology", "03_신경생리학", "웃음의 신경회로, 호흡·근육·자율신경 반응 및 병리적 웃음"),
    ("DIV-04", "발달·인지·지능·개인차", "Development, Cognition & Individual Differences", "04_인지발달학", "연령별 유희 발달, 인지 기제, 성격 및 유머 스타일"),
    ("DIV-05", "언어·사전·기호·번역", "Linguistics, Lexicography, Semiotics & Translation", "05_언어사전학", "다국어 유머 구조, 어원, 번역 손실, 기호학적 분석"),
    ("DIV-06", "역사·고고학·종교·문헌", "History, Archaeology, Religion & Philology", "06_역사문헌학", "고대~현대 웃음 사료, 고고학 유물, 종교적 금기와 허용"),
    ("DIV-07", "사회학·인류학·권력·관계", "Sociology, Anthropology, Power & Relations", "07_사회인류학", "사회적 유대, 배제, 권력 전복, 문화권별 규범"),
    ("DIV-08", "인물·창작자·장르·매체", "Creators, Genres & Media", "08_인물매체학", "1900~2020년대 글로벌 유머 인물, 장르, 매체 계보"),
    ("DIV-09", "수학·공학·계산유머", "Mathematics, Engineering & Computational Humor", "09_수학공학", "예측 오차, 정보이론, 음향공학, 자동 탐지/생성 알고리즘"),
    ("DIV-10", "문학·예술·공연·미학", "Literature, Arts, Performance & Aesthetics", "10_문학예술", "희극, 풍자, 민속, 비언어 공연 예술의 미학"),
    ("DIV-11", "실패·반례·병리·경계", "Failure, Counterexamples, Pathology & Boundaries", "11_실패경계학", "무반응, 불쾌감, 비쾌락적 웃음, 이론 반례 집중 연구"),
    ("DIV-12", "응용·실습·교육·미래 지성", "Applied Gelotology, Practice, Education & Future Minds", "12_응용미래학", "임상/교육 응용, 창작 훈련, AI 및 가설적 비인간 지성"),
]

FIELDS = [
    ("G01", "웃음 정의학", "Definitional Gelotology", "DIV-01"),
    ("G02", "웃음 신경과학", "Neuroscience of Laughter", "DIV-03"),
    ("G03", "웃음 생리학", "Physiology of Laughter", "DIV-03"),
    ("G04", "웃음 진화학", "Evolutionary Gelotology", "DIV-02"),
    ("G05", "비교동물 웃음학", "Comparative Animal Play & Laughter", "DIV-02"),
    ("G06", "웃음 발달학", "Developmental Gelotology", "DIV-04"),
    ("G07", "웃음 심리학", "Psychology of Humor & Laughter", "DIV-04"),
    ("G08", "웃음 인지과학", "Cognitive Science of Humor", "DIV-04"),
    ("G09", "지능과 유희학", "Intelligence & Play Studies", "DIV-04"),
    ("G10", "웃음 성격학", "Personality & Humor Styles", "DIV-04"),
    ("G11", "웃음 사회학", "Sociology of Laughter", "DIV-07"),
    ("G12", "웃음 인류학", "Anthropology of Humor", "DIV-07"),
    ("G13", "웃음 병리학", "Pathological Laughter", "DIV-11"),
    ("G14", "웃음 역사학", "History of Laughter & Humor", "DIV-06"),
    ("G15", "웃음 고고학", "Archaeology of Play & Humor", "DIV-06"),
    ("G16", "비교유머 언어학", "Comparative Humor Linguistics", "DIV-05"),
    ("G17", "웃음 어원·사전학", "Etymology & Lexicography of Laughter", "DIV-05"),
    ("G18", "웃음 지리학", "Cultural Geography of Humor", "DIV-07"),
    ("G19", "웃음 인물학", "Biography & Creators of Humor", "DIV-08"),
    ("G20", "웃음 문학·민속학", "Humor Literature & Folklore", "DIV-10"),
    ("G21", "웃음 수학", "Mathematical Modeling of Humor", "DIV-09"),
    ("G22", "웃음 정보이론", "Information Theory of Humor", "DIV-09"),
    ("G23", "웃음 구조공학", "Structural Engineering of Humor", "DIV-09"),
    ("G24", "웃음 음향공학", "Acoustics of Laughter", "DIV-09"),
    ("G25", "계산유머학", "Computational Humor", "DIV-09"),
    ("G26", "웃음 실험·측정학", "Experimental & Measurement Gelotology", "DIV-09"),
    ("G27", "웃음 예술학", "Aesthetics & Performing Arts of Comedy", "DIV-10"),
    ("G28", "웃음 실용학", "Applied Gelotology", "DIV-12"),
    ("G29", "웃음 창작·훈련학", "Humor Creation & Training", "DIV-12"),
    ("G30", "가설적 우주유희학", "Hypothetical Xenogelotology", "DIV-12"),
]

CONCEPTS = [
    (
        "CON-001", "웃음", "Laughter",
        "기쁨·재미·긴장·병리 등 다양한 원인에 의해 입을 벌리고 호흡·성대 진동과 함께 나타나는 신체적 발성 및 안면 표정 반응.",
        "고대 한국어 '웃-' 계열 어근; 영어 laugh는 고대 영어 hliehhan / 인도유럽조어 *kleg- (소리내다) 계열.",
        "인간 조건의 부조리나 우월감, 긴장 해소가 신체화된 현상 (아리스토텔레스, 칸트, 베르그송 등).",
        "정서적 쾌감, 사회적 친화 신호, 또는 스트레스/불안 완화 반응.",
        "횡격막의 리드미컬한 수축, 호기(exhalation) 중심의 분절된 성대 발성(ha-ha) 및 대뇌 변연계-뇌간 회로 활성.",
        "집단 내 유대 강화, 규범 교정(조롱), 위계 협상 및 대화 전환의 비언어적 윤활유.",
        "화용론적 담화 표지어(discourse marker)이자 발화 턴 교대 신호.",
        "청각적 호기 분절 발성(예: 1초당 약 4~5음절의 '하-하' 파형) 또는 Duchenne 안면 근육(zygomatic major + orbicularis oculi) 수축으로 관찰 가능.",
        "재미(humor) 없이도 간지럼, 가스, 뇌병변(PBA), 긴장 상황에서 발생하므로 유머와 1:1 대응하지 않음.",
        "유머 인지 여부와 독립적으로 발생할 수 있는, 다원적 원인을 지닌 리드미컬한 호흡·안면·발성 사회적/신경생리적 신호."
    ),
    (
        "CON-002", "유머", "Humor",
        "남을 웃게 하거나 재미·익살을 자아내는 말, 행동, 상황 또는 이를 인지·감상하는 능력.",
        "라틴어 humor(체액) → 르네상스 기질론 → 17세기 말 기벽/익살 → 현대의 해학·재미.",
        "기대의 부조화(Incongruity), 양립 불가능한 의미 체계의 충돌과 해소, 또는 안전한 규범 위반.",
        "긍정적 정서(amusement/mirth)를 유발하는 인지적 평가 과정.",
        "직접적 단일 생물학 정의 없음(전두엽·측두두정접합부 등의 인지 처리 후 변연계 보상 회로 연결).",
        "사회적 맥락과 공유 지식에 의존하는 문화적·집단적 소통 양식.",
        "다의성, 전제 위반, 스크립트 전환(Semantic Script Theory of Humor, Raskin)에 기반한 텍스트/담화 구조.",
        "수용자가 '재미있음(amusement)'을 보고하거나, 인지적 재해석 후 웃음/미소를 유발하는 자극의 속성.",
        "웃지 않고도 유머를 이해·감상할 수 있으며(예: 조용한 독서 중의 미소 또는 무표정 '그거 웃기네'), 반대로 불쾌감과 공존할 수 있음.",
        "인지적 기대/규범의 위반이 위협이 아닌 안전한 맥락으로 재해석될 때 발생하는 의미 전환 및 정서적 보상 현상."
    ),
    (
        "CON-003", "미소", "Smile",
        "소리를 내지 않고 입꼬리를 올리며 얼굴 근육으로 짓는 부드러운 표정.",
        "영어 smile은 중세 영어 smilen, 고대 노르드어 계열 어근.",
        "내면의 호의, 평정, 혹은 사회적 가면.",
        "친화, 복종, 호감, 또는 위장된 불안(non-Duchenne polite smile)을 전달하는 안면 신호.",
        "대관골근(zygomaticus major) 수축. 진정성 미소(Duchenne)는 안륜근(orbicularis oculi) 수축 동반.",
        "갈등 회피, 인사, 예의 및 집단 내 안전 신호.",
        "비언어적 화용 표지.",
        "FACS(Facial Action Coding System) 기준 AU12(입꼬리 올림) 및 Duchenne의 경우 AU6(눈가 주름) 동반.",
        "웃음의 약한 형태(연속체)인지, 진화적으로 별개의 유래(침팬지 bared-teeth display vs play face)를 가진 신호인지 논쟁 중.",
        "유성 호기 발성 없이 안면 근육 변화로 전달되는 친화·유화·저강도 쾌감의 시각적 신호."
    ),
    (
        "CON-004", "유희 / 놀이", "Play",
        "생존의 즉각적 필수 목적(포식·섭식·도주)에서 일시적으로 분리된 채 자발적·반복적으로 수행되는 행동 양식.",
        "한국어 '놀-' + '-이'; 영어 play는 고대 영어 plegian.",
        "실용적 목적을 초월한 자유로운 형식 활동(호이징가, 『호모 루덴스』).",
        "내재적 동기에 의해 추동되며 탐색, 연습, 사회성 발달에 기여하는 행동.",
        "포유류·조류 등에서 관찰되는 모의 공격, 쫓고 쫓기기, 물건 다루기 및 놀이 신호(play bow, play face).",
        "규칙의 학습, 서열의 안전한 시험, 집단 결속.",
        "메타-커뮤니케이션 신호('이것은 놀이다', 베이트슨)에 의해 프레임이 전환되는 행동 언어.",
        "Burghardt(2005)의 5대 놀이 기준: 불완전한 기능성, 자발성/보상성, 구조적 변형, 반복성, 이완된 맥락.",
        "모든 놀이가 유머나 웃음을 동반하지는 않으나, 웃음의 진화적 토대로 유력함.",
        "즉각적 생존 압력이 완화된 상태에서 메타-신호('안전한 비진지함') 아래 수행되는 자발적·변형적 행동 프레임."
    ),
    (
        "CON-005", "비쾌락적/긴장성 웃음", "Non-hedonic / Nervous Laughter",
        "재미나 기쁨을 느끼지 않는 상황(당황, 공포, 긴장, 타인 조롱, 신경계 병리)에서 발생하는 웃음.",
        "한국어 실소(失笑), 헛웃음, 냉소, 조롱과 구분되는 포괄 범주.",
        "부조리 앞에서의 이성적 붕괴 또는 방어 기제.",
        "불안·각성 수준을 낮추려는 항상성 조절 반응(arousal regulation) 또는 사회적 복종 신호.",
        "전두엽 억제 기능 저하 또는 뇌간-연수 웃음 중추의 탈억제(예: 거짓연수마비 정동장애 PBA).",
        "어색한 침묵 회피, 권력자 앞에서의 긴장 완화, 또는 타인 배제.",
        "방어적 화용 표지.",
        "자기보고 재미 점수(amusement)는 낮거나 음수(불쾌)이나, 웃음 발성/안면 근전도가 관찰되는 해리 상태.",
        "유머 이론(부조화·양성위반 등)만으로는 설명할 수 없는 웃음학의 핵심 반례 영역.",
        "유머 인지나 쾌감 없이 정서적 긴장 조절, 사회적 유화, 또는 신경계 탈억제에 의해 촉발되는 웃음 현상."
    ),
]

THEORIES = [
    ("THY-001", "부조화-해결 이론", "Incongruity-Resolution Theory", "Kant, Schopenhauer, Suls (1972)", "예상된 인지 도식과 실제 자극 간의 불일치(부조화)를 인지하고 이를 새로운 규칙으로 해소할 때 유머가 발생한다.", "단순 부조화만으로는 공포나 혼란이 될 수 있으며, 간지럼·병리적 웃음·단순 슬랩스틱의 해결 부재를 설명하기 어렵다.", None),
    ("THY-002", "우월성 이론", "Superiority Theory", "Plato, Aristotle, Hobbes", "타인의 결함이나 과거의 어리석은 자신에 비해 스스로가 우월하다고 느낄 때('sudden glory') 웃음이 발생한다.", "자기비하 유머, 말장난(pun), 동물의 놀이 헐떡임, 아기의 까꿍 놀이 등 우월감이 없는 웃음을 설명하지 못한다.", None),
    ("THY-003", "긴장 해소 이론", "Relief Theory", "Spencer, Freud (1905)", "억압되었던 심리적·신경적 에너지나 긴장이 안전하게 방출될 때 웃음이 발생한다.", "억압된 에너지 모델이 현대 신경과학에서 실증적으로 검증하기 어렵고, 긴장이 전혀 없는 가벼운 말장난을 과대해석한다.", None),
    ("THY-004", "양성 위반 이론", "Benign Violation Theory (BVT)", "McGraw & Warren (2010)", "어떤 상황이 동시에 (1) 규범/예측의 위반(violation)이면서 (2) 안전하고 무해한(benign) 것으로 평가될 때 유머가 발생한다.", "위반의 강도와 안전함의 경계를 사전에 정량 예측하기 어렵고, 사후적 설명(post-hoc)에 그칠 위험이 있다.", None),
]

PATTERNS = [
    ("PAT-001", "스크립트 전환 / 반전", "Script Switch / Reversal", "cognitive_mechanism", "문맥상 자연스럽게 활성화되던 제1의 의미 틀(스크립트)이 마지막 요소에 의해 제2의 양립 불가능한 틀로 급격히 전환되는 기제.", json.dumps({"required": ["이중 해석 가능성", "전환 방아쇠"], "optional": ["휴지(pause)"]})),
    ("PAT-002", "삼단 반복과 위반 (Rule of Three)", "Rule of Three", "delivery", "유사한 두 요소를 연속 제시하여 패턴 기대를 형성한 뒤 세 번째 요소에서 패턴을 깨뜨리는 전달 구조.", json.dumps({"required": ["최소 2회 기준선 설정", "3번째 일탈"], "optional": ["리듬감"]})),
    ("PAT-003", "가짜 진지함 (Deadpan)", "Deadpan Delivery", "delivery", "내용은 극도로 부조리하거나 과장되어 있으나 전달자의 표정·어조는 완전히 진지하고 무덤덤하게 유지하는 기법.", json.dumps({"required": ["내용-태도 괴리"], "optional": ["무표정"]})),
    ("PAT-004", "신체적 모의 위협 (Play-Bite / Tickle)", "Mock Threat / Play Signal", "material", "실제 상해를 입히지 않는 범위 내에서 신체적 침범이나 추격을 가해 놀이/웃음 반응을 유발하는 자극.", json.dumps({"required": ["안전 프레임 신호", "타자와의 상호작용"], "optional": ["신체 접촉"]})),
]


def main() -> None:
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")

    conn.executemany(
        "INSERT OR IGNORE INTO research_divisions (division_id, name_ko, name_en, folder_name, description) VALUES (?, ?, ?, ?, ?)",
        DIVISIONS,
    )
    conn.executemany(
        "INSERT OR IGNORE INTO research_fields (field_id, name_ko, name_en, division_id) VALUES (?, ?, ?, ?)",
        FIELDS,
    )
    conn.executemany(
        """INSERT OR IGNORE INTO concepts
           (concept_id, term_ko, term_en, lexical_def, etymology, philosophical_def, psychological_def,
            biological_def, sociological_def, linguistic_def, operational_def, existing_limits, candidate_def)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        CONCEPTS,
    )
    conn.executemany(
        "INSERT OR IGNORE INTO theories (theory_id, name_ko, name_en, proponents, core_claim, known_limits, source_id) VALUES (?, ?, ?, ?, ?, ?, ?)",
        THEORIES,
    )
    conn.executemany(
        "INSERT OR IGNORE INTO patterns (pattern_id, name_ko, name_en, layer, definition, conditions_json) VALUES (?, ?, ?, ?, ?, ?)",
        PATTERNS,
    )

    conn.commit()
    conn.close()
    print("[OK] Seeded 12 divisions, 30 fields, 5 core concepts, 4 theories, and 4 patterns.")


if __name__ == "__main__":
    main()
