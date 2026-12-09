#!/usr/bin/env python3
"""
seed_day2_4_cases.py — DAY 02~04 확장 개념 5건, 신규 패턴 2건, 실제 사례 10건(누적 20건),
신규 가설 2건(HY-004~005), 반례 2건(CNT-003~004)을 SQLite DB에 등록한다.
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

    extra_concepts = [
        ("CON-006", "해학", "Affectionate Humor / Haehak", "인간의 결핍, 실수, 고난을 비난하거나 조롱하지 않고 연민과 여유를 담아 웃음으로 승화하는 태도.", "한자 諧謔(어울릴 해, 희롱할 학).", "삶의 비극적 조건에 대한 따뜻한 관조.", "친화적·자기고양적 유머 스타일.", None, "공동체 내부의 갈등을 부드럽게 봉합.", None, "타인/자신의 결함을 다루되 공격성(hostility)이 낮고 수용적 정서를 동반함.", "영어 humor와 1:1 치환 시 한국적 연민/정서 뉘앙스 손실 가능.", "대상의 약점을 배제하지 않고 연민과 안전한 여유로 감싸안는 친화적 유머 양식."),
        ("CON-007", "풍자", "Satire", "개인·사회·권력·제도의 모순과 위선을 날카로운 웃음으로 폭로하고 비판하는 표현 양식.", "라틴어 satura(뒤섞인 접시).", "도덕적·정치적 교정 수단으로서의 희극.", "비판적 거리두기와 규범 위반 폭로.", None, "권력에 대한 하향식 저항 또는 상향식 규범 통제.", "반어법, 과장, 패러디, 알레고리.", "비판 대상(권력/제도)이 명확하고 교정적·폭로적 의도가 관찰됨.", "풍자 대상의 권력 지지층에게는 불쾌감과 반발을 유발하여 유머 실패 가능.", "권력이나 사회적 모순을 비판·교정하기 위해 부조리와 반어를 동원하는 목적 지향적 유머."),
        ("CON-008", "조롱 / 비웃음", "Mockery / Ridicule", "타인의 약점·실수·열등함을 비웃어 낮추고 사회적 우위를 확인하거나 배제하는 행위.", "고대 한국어 조롱/비웃음 계열.", "아리스토텔레스·홉스의 우월성 이론의 전형.", "적대적·공격적 유머(aggressive humor).", None, "내집단 결속과 외집단 배제, 규범 이탈자 징벌.", None, "대상에게 수치심·분노를 유발하며 행위자는 우월적 웃음을 보임.", "피해자에게는 전혀 유머가 아니므로 '누구의 관점인가'에 따라 유머 여부가 갈림.", "타인에 대한 적대감 또는 우월감을 기반으로 대상을 격하·배제하는 비친화적 웃음."),
        ("CON-009", "재치 / 위트", "Wit", "말이나 글에서 기발한 연상, 논리적 도약, 언어적 순발력으로 즉각적인 감탄과 웃음을 자아내는 능력.", "고대 영어 witt(지성, 정신).", "지적 결합 능력(로크, 홉스).", "고차원적 의미 연결 및 빠른 스키마 전환.", None, "살롱·토론·법정 등에서 지적 지위 협상.", "동음이의, 대구, 경구(epigram).", "짧은 시간 내 예상치 못한 정확한 의미 연결을 생성함.", "문화적·어휘적 배경지식이 없으면 이해 자체가 불가능.", "고속의 언어·개념 연결을 통해 지적 감탄과 유머를 동시에 유발하는 즉흥적 표현 능력."),
        ("CON-010", "익살 / 슬랩스틱", "Slapstick / Buffoonery", "과장된 몸짓, 넘어짐, 엉뚱한 실수 등 신체적·시각적 부조화를 통해 웃음을 유발하는 희극 양식.", "이탈리아 코메디아 델라르테의 타격 소품(batacchio/slap stick).", "기계적 경직성에 대한 웃음(베르그송).", "시각적·신체적 기대 위반.", None, "언어 장벽을 넘어 대중적·즉각적 공유 가능.", None, "언어 대사 없이 신체 동작·물리적 충돌·과장 표정만으로 웃음 유발.", "과도한 실제 폭력/부상으로 보일 경우 양성성(benign)이 깨져 공포로 전환.", "신체적 과장과 물리적 기대 위반을 중심으로 하는 비언어·행동 기반 유희 양식."),
    ]
    conn.executemany(
        """INSERT OR IGNORE INTO concepts
           (concept_id, term_ko, term_en, lexical_def, etymology, philosophical_def, psychological_def,
            biological_def, sociological_def, linguistic_def, operational_def, existing_limits, candidate_def)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        extra_concepts,
    )

    extra_patterns = [
        ("PAT-005", "메타-놀이 신호 (Play Frame)", "Meta-Play Framing Signal", "delivery", "행동이 실제 공격이나 진지한 위협이 아니라 '안전한 놀이'임을 알리는 사전/동시 신호(예: 개의 Play Bow, 인간의 미소·윙크·'농담이야').", json.dumps({"required": ["메타 신호", "본 행동과의 결합"], "optional": ["반복"]})),
        ("PAT-006", "권력·지위 전복", "Status / Power Reversal", "social_function", "높은 지위나 권위를 가진 대상이 사소한 실수·기계적 반응으로 격하되거나, 낮은 지위의 인물이 기지로 우위를 점하는 구조.", json.dumps({"required": ["초기 위계 설정", "위계 역전 사건"], "optional": ["풍자성"]})),
    ]
    conn.executemany(
        "INSERT OR IGNORE INTO patterns (pattern_id, name_ko, name_en, layer, definition, conditions_json) VALUES (?, ?, ?, ?, ?, ?)",
        extra_patterns,
    )

    extra_sources = [
        ("SRC-OBS-04", "Philogelos (The Laughter-Lover) — Ancient Greek Joke Collection (4th-5th c. CE)", "Hierocles & Philagrius (attributed)", 400, "Ancient Greek Compilation", None, "https://archive.org/details/philogelos", "historical", "secondary_citation", "Philogelos (4th-5th c. CE). Scholastikos jokes.", "현존하는 가장 오래된 서양 농담집 중 하나"),
        ("SRC-OBS-05", "Modern Times (1936) — Charlie Chaplin Factory Assembly Line Scene", "Charlie Chaplin", 1936, "United Artists Film", None, "https://archive.org/details/ModernTimes1936", "video", "secondary_citation", "Chaplin, C. (1936). Modern Times [Film].", "베르그송의 '기계적 경직성' 이론과 직결되는 무성 슬랩스틱"),
        ("SRC-OBS-06", "GELOTOLOGY LAB Day 02-04 Direct Observation: 5-Stage Humor Translation Experiment", "GELOTOLOGY LAB", 2026, "Internal Corpus L", None, None, "observation", "full_text_verified", "GELOTOLOGY LAB (2026). 5-Stage Humor Translation Experiment.", "직역-의역-문화치환-구조재창작-비언어 변환 비교"),
        ("SRC-OBS-07", "GELOTOLOGY LAB Day 02-04 Observation: Digital Meme Template Mutation & Context Collapse", "GELOTOLOGY LAB", 2026, "Internal Corpus J", None, None, "observation", "full_text_verified", "GELOTOLOGY LAB (2026). Digital Meme Template Mutation.", "디지털 밈 전파 및 맥락 붕괴 실패 사례"),
        ("SRC-OBS-08", "GELOTOLOGY LAB Day 02-04 Observation: Asymmetric Power Ceremonial Laughter", "GELOTOLOGY LAB", 2026, "Internal Corpus F", None, None, "observation", "full_text_verified", "GELOTOLOGY LAB (2026). Asymmetric Power Laughter.", "상사-부하 권력 비대칭 상황의 의례적 웃음"),
        ("SRC-OBS-09", "GELOTOLOGY LAB Day 02-04 Observation: Mixed Disgust & Amusement in Black Humor", "GELOTOLOGY LAB", 2026, "Internal Corpus E", None, None, "observation", "full_text_verified", "GELOTOLOGY LAB (2026). Mixed Disgust & Amusement.", "불쾌와 재미가 공존하는 경계 사례"),
        ("SRC-OBS-10", "Korean Traditional Madanggeuk / Pansori Satire & Haehak Tradition", "Korean Folk Performance Archive", 1800, "Traditional Oral Performance", None, None, "historical", "secondary_citation", "Korean Pansori & Madanggeuk Satire Archive.", "한국 전통 연희의 해학과 양반 풍자"),
    ]
    conn.executemany(
        """INSERT OR IGNORE INTO sources (source_id, title, authors, year, venue, doi, url, source_type, access_scope, citation_text, notes)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        extra_sources,
    )

    extra_actors = [
        ("ACT-0009", "New Zealand Kea Parrot (Nestor notabilis)", "animal_species", None, "New Zealand", None, "Nestor notabilis", "전염성 놀이 울음(warble call)이 보고된 조류"),
        ("ACT-0010", "Domestic Dog (Canis lupus familiaris)", "animal_species", None, "Global", None, "Canis lupus familiaris", "Play bow 메타-신호 행위자"),
        ("ACT-0011", "Human Infants (4-12 months)", "human_audience", None, "Global", None, "Homo sapiens", "까꿍 놀이 및 초기 사회적 유머 발달 대상"),
        ("ACT-0012", "Charlie Chaplin (The Tramp)", "human_creator", "en", "USA/UK", "1930s", None, "무성영화 및 초기 유성영화 대표 희극인"),
        ("ACT-0013", "Ancient Greek Scholastikos (Pedant) Archetype", "human_creator", "grc", "Eastern Mediterranean", "4th-5th c. CE", None, "고대 그리스 농담집 Philogelos의 전형적 인물"),
        ("ACT-0014", "Korean Folk Performers (Gwangdae / Sorikkun)", "human_creator", "ko", "Korea", "18th-19th c.", None, "판소리·탈춤 연희자"),
        ("ACT-0015", "Online Meme Community Users", "human_creator", "ko", "Digital", "2020s", None, "디지털 밈 변형·전파 참여자"),
    ]
    conn.executemany(
        "INSERT OR IGNORE INTO actors (actor_id, name, actor_type, language_code, region, era_decade, species_scientific_name, notes) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        extra_actors,
    )

    new_cases = [
        (
            "COR-C-003", "C", "개과 동물(Canis lupus familiaris)의 Play Bow 메타-놀이 신호", "T2", "observed_real",
            "Marc Bekoff(1972, 1974)가 보고한 개·코요테·늑대의 모의 싸움 전후 Play Bow(앞다리 굽힘) 메타-커뮤니케이션 신호.",
            "SRC-0023", "DIV-02",
            ("play_bow_posture", "앞다리를 낮추고 엉덩이를 든 채 꼬리를 흔드는 자세 후 모의 물기(play-bite) 수행", None, "visual_posture", "비언어"),
            ("ACT-0010", "동종 개체(다른 개)", "야외/실내 놀이 공간", "동종 사회적 놀이 파트너", "개과 동물", "1970s-2020s"),
            ("상대 개체의 공격 회피 대신 모의 추격/레슬링 참여", "not_applicable", "not_applicable", "reported", "신체적 상해 없는 장기적 놀이 지속"),
            make_axes(
                U01=("원본 자료", "SRC-0023 (Bekoff 1974, DOI 10.2307/1296803) 및 SRC-0022", "reported"),
                U02=("행위자 및 수용자", "발신 개체 및 동종 수용 개체", "reported"),
                U04=("자극의 유형", "시각적 자세 신호(Play Bow)", "reported"),
                U05=("사건 순서", "Play Bow 제시 → 모의 물기/추격 → 거칠어질 때 재차 Play Bow로 프레임 재확인", "reported"),
                U06=("인지 기제 후보", "메타-커뮤니케이션('이것은 실제 공격이 아니다')", "inferred"),
                U09=("신체와 음향", "앞다리 굽힘 자세 + 간헐적 play panting", "reported"),
                U12=("감정", "동물의 주관적 유머 감정은 미확인/단정 금지", "unverified"),
                U13=("표현 및 실제 반응", "인간 웃음은 아니나 놀이 수락 행동이 관찰됨", "reported"),
                U18=("증거와 불확실성", "초록/2차 문헌 기반. 놀이 프레임 신호의 기능적 기원으로 중요", "reported"),
            ),
            ["PAT-004", "PAT-005"], ["G04", "G05"]
        ),
        (
            "COR-C-004", "C", "뉴질랜드 케아 앵무새(Nestor notabilis)의 전염성 놀이 울음(Warble Call)", "T2", "direct_experiment",
            "Schwing et al.(2017, Current Biology)이 야생 케아 앵무새에게 놀이 울음(warble call) 녹음을 재생했을 때 다른 개체들이 즉각 놀이를 시작하는 정서 전염(emotional contagion) 보고.",
            "SRC-0021", "DIV-02",
            ("avian_play_call_playback", "야생 케아 앵무새의 warble call 음향 재생", None, "acoustic_playback", "비언어 조류 발성"),
            ("ACT-0009", "야생 케아 앵무새 무리", "뉴질랜드 남알프스 야생 서식지", "무리 내 동종 개체", "조류", "2010s"),
            ("놀이 울음 청취 후 공중/지상 놀이 행동 개시 증가", "not_applicable", "not_applicable", "reported", "개체 간 동기화된 놀이 전염"),
            make_axes(
                U01=("원본 자료", "SRC-0021 (Schwing et al. 2017, Current Biology, DOI 10.1016/j.cub.2017.02.020, abstract_only)", "reported"),
                U04=("자극의 유형", "동종 놀이 발성(warble call) 음향", "reported"),
                U06=("인지 기제 후보", "포유류를 넘어 조류에서도 청각 신호 기반 긍정 정서/놀이 전염 존재", "inferred"),
                U09=("신체와 음향", "조류 특유의 warble 발성", "reported"),
                U12=("감정", "긍정 정서 전염으로 해석되나 주관적 감정은 미확인", "inferred"),
                U17=("실험과 대조군", "놀이 울음 vs 다른 발성/무음 대조군 재생 실험", "reported"),
                U18=("증거와 불확실성", "포유류(인간·유인원·래트) 외 조류에서의 수렴 진화 가능성 시사", "reported"),
            ),
            ["PAT-005"], ["G04", "G05", "G24"]
        ),
        (
            "COR-G-001", "G", "인간 영아(4~12개월)의 '까꿍(Peek-a-boo)' 놀이와 기대 위반 웃음 발달", "T2", "observed_real",
            "Mireault & Reddy(2016) 등이 다룬 영아기 까꿍 놀이: 양육자의 얼굴 은폐-재등장이라는 단순 시지각 기대 위반이 안전한 애착 맥락에서 웃음을 유발.",
            "SRC-0024", "DIV-04",
            ("peekaboo_visual_occlude", "양육자가 손으로 얼굴을 가렸다가 '까꿍!' 소리와 함께 드러냄", None, "face_to_face", "범문화적 영아 놀이"),
            ("ACT-0011", "4~12개월 인간 영아", "가정/연구실 양육 환경", "애착 기반 안전 관계", "범문화적", "현대"),
            ("영아의 미소 및 소리 내어 웃음", "yes", "yes", "reported", "반복 요청(기대 재형성)"),
            make_axes(
                U01=("원본 자료", "SRC-0024 (Mireault & Reddy 2016, DOI 10.1007/978-3-319-38963-9_6, abstract/book)", "reported"),
                U04=("자극의 유형", "시지각적 대상 영속성/기대 위반 + 청각 강조", "reported"),
                U05=("사건 순서", "응시 → 얼굴 가림(기대) → 재등장('까꿍') → 웃음", "reported"),
                U06=("인지 기제 후보", "언어 습득 이전의 초기 부조화 + 안전 프레임", "inferred"),
                U10=("인지 요구 능력", "기초 대상 영속성 및 양육자 안전 신호 해독", "inferred"),
                U13=("표현 및 실제 반응", "낯선 사람이 동일 행동을 하면 울음/공포로 전환될 수 있음(안전 조건 필수)", "reported"),
                U18=("증거와 불확실성", "양육자와의 친숙도가 제거되면 동일 자극이 공포를 유발함", "reported"),
            ),
            ["PAT-004", "PAT-005"], ["G06", "G07", "G08"]
        ),
        (
            "COR-I-001", "I", "찰리 채플린 <모던 타임즈>(1936) 컨베이어 벨트 기계화 슬랩스틱", "T2", "observed_real",
            "공장 컨베이어 벨트의 기계적 속도에 인간 신체가 종속되어 작업 외 장소에서도 나사를 조이는 동작을 멈추지 못하는 비언어적 희극.",
            "SRC-OBS-05", "DIV-10",
            ("mechanical_rigidity_slapstick", "컨베이어 벨트 작업 중단 후에도 양손으로 허공의 너트를 조이는 강박적 반복 동작", None, "silent_film", "비언어 신체 희극"),
            ("ACT-0012", "극장 관객", "1930년대 극장 상영", "배우-대중 매체", "대공황기 산업사회", "1930s"),
            ("관객의 웃음 및 사회적 공감", "yes", "yes", "reported", "산업 노동 소외에 대한 풍자적 기억"),
            make_axes(
                U01=("원본 자료", "SRC-OBS-05 (Modern Times, 1936, archive.org)", "reported"),
                U04=("자극의 유형", "신체적·기계적 움직임의 과장 반복", "observed"),
                U06=("인지 기제 후보", "베르그송의 '살아있는 것 위에 덧씌워진 기계적 경직성'", "inferred"),
                U07=("언어 구조", "무성 시각 코미디", "not_applicable"),
                U11=("사회 구조", "자본주의 공장 노동자와 관리자의 권력 관계 풍자", "inferred"),
                U13=("표현 및 실제 반응", "웃음과 동시에 노동 소외에 대한 씁쓸함 공존 가능", "reported"),
                U18=("증거와 불확실성", "개봉 당시 관객 반응 정량 측정치는 부재", "unverified"),
            ),
            ["PAT-002", "PAT-006"], ["G19", "G20", "G27"]
        ),
        (
            "COR-A-002", "A", "한국 전통 판소리·마당극의 양반 풍자와 서민 해학", "T2", "historical_record",
            "조선 후기 판소리·탈춤 등에서 양반의 허세와 무능을 하인(말뚝이 등)이 재치 있게 조롱·전복하면서도 서민의 고난을 해학으로 승화하는 구조.",
            "SRC-OBS-10", "DIV-08",
            ("folk_satire_haehak", "말뚝이 등 천민 인물이 양반의 언어적 실수를 이용해 권위를 희화화하는 재담", "ko", "oral_performance", "한국어 고전 어휘·판소리 장단"),
            ("ACT-0014", "서민 및 양반 혼합 마당판 관객", "장터·마을 마당", "신분제 위계의 일시적 전복 공간", "조선 후기", "18th-19th c."),
            ("관객의 추임새('얼씨구')와 집단 웃음", "yes", "yes", "reported", "신분 억압의 카타르시스와 공동체 결속"),
            make_axes(
                U01=("원본 자료", "SRC-OBS-10 (한국 전통 연희·판소리 사설 아카이브)", "reported"),
                U04=("자극의 유형", "언어적 재담 + 춤사위/탈 연기", "reported"),
                U06=("인지 기제 후보", "지위 전복 + 풍자적 양반 희화화", "inferred"),
                U07=("언어 구조", "한국어 한자어 말장난(파자), 동음이의, 반어", "reported"),
                U11=("사회 구조", "엄격한 신분 사회 속 일시적 카니발 허용 공간", "reported"),
                U15=("문화 및 번역", "한자어 동음이의 및 판소리 장단이 외국어 번역 시 크게 손실됨", "inferred"),
                U18=("증거와 불확실성", "구비 문학 특성상 후대 채록본(19-20세기)을 통해 추정", "reported"),
            ),
            ["PAT-001", "PAT-006"], ["G12", "G14", "G20"]
        ),
        (
            "COR-B-002", "B", "고대 그리스 농담집 <필로겔로스(Philogelos)>의 '어리석은 학자(Scholastikos)' 전형", "T2", "historical_record",
            "기원후 4~5세기경 편찬된 현존 최고(最古) 서양 농담집 <Philogelos>에서 논리적 맹점을 가진 학자(Scholastikos)를 주인공으로 한 구조화된 설정-반전 농담.",
            "SRC-OBS-04", "DIV-06",
            ("ancient_pedant_joke", "예: '수영하다 익사할 뻔한 학자가 수영을 배울 때까지는 물에 들어가지 않겠다고 맹세했다'", "grc", "written_compilation", "고대 그리스어 번역"),
            ("ACT-0013", "고대 지중해 그리스어 독자/청자", "고대 후기 도시 사회", "지식인 계층 풍자", "고대 후기", "4th-5th c. CE"),
            ("고대 독자의 유머 향유(편찬 자체로 인기 입증)", "reported", "reported", "reported", "후대 유럽 농담 전형으로 계승"),
            make_axes(
                U01=("원본 자료", "SRC-OBS-04 (Philogelos, 4th-5th c. CE)", "reported"),
                U04=("자극의 유형", "짧은 서사형 논리 부조리 농담", "reported"),
                U05=("사건 순서", "위기 경험 → 어리석은 해결책 선언(논리 모순)", "reported"),
                U06=("인지 기제 후보", "우월성(어리석은 타자) + 인과적 부조화(수영 연습 위해 물에 들어가야 함)", "inferred"),
                U07=("언어 구조", "고대 그리스어 간결 서사", "reported"),
                U15=("문화 및 번역", "논리 모순 구조이므로 언어 장벽을 넘어 현대 한국어로도 직역 이해 가능", "observed"),
                U18=("증거와 불확실성", "원본 편찬 연대와 현존 필사본 시기 사이에 수백 년의 간극 존재", "disputed"),
            ),
            ["PAT-001"], ["G14", "G16", "G20"]
        ),
        (
            "COR-J-001", "J", "디지털 밈(Meme) 템플릿의 빠른 변형과 '맥락 붕괴(Context Collapse)' 실패", "T2", "observed_real",
            "동일 이미지/문구 밈 템플릿이 커뮤니티 내부 맥락을 벗어나 외부 대중에게 노출될 때, 배경지식 부재로 유머가 실패하거나 오독되는 현상.",
            "SRC-OBS-07", "DIV-08",
            ("internet_meme_template", "특정 서브컬처 은어와 다중 인용이 중첩된 이미지 매크로 밈", "ko", "digital_image_text", "한국어 인터넷 밈"),
            ("ACT-0015", "내집단 이용자 vs 외집단 이용자", "온라인 SNS/커뮤니티", "폐쇄 서브컬처 vs 개방 플랫폼", "현대 디지털", "2020s"),
            ("내집단 웃음/공유 vs 외집단 무이해 또는 불쾌", "mixed", "mixed", "observed", "밈의 급속 소멸 또는 설명 요청 댓글"),
            make_axes(
                U01=("원본 자료", "SRC-OBS-07 (GELOTOLOGY LAB 디지털 밈 관찰)", "observed"),
                U04=("자극의 유형", "시각-텍스트 복합 디지털 밈", "observed"),
                U06=("인지 기제 후보", "공유 배경지식(인덱스) 유무에 따른 스크립트 활성화 성패", "inferred"),
                U10=("인지 요구 능력", "선행 밈 계보 및 커뮤니티 은어 지식 필수", "observed"),
                U11=("사회 구조", "내집단 정체성 확인 및 외집단 경계 기능", "inferred"),
                U13=("표현 및 실제 반응", "외집단 수용자에게는 유머 실패(무반응)", "observed"),
                U18=("증거와 불확실성", "특정 플랫폼 표본 관찰이므로 정량적 확산 속도 데이터 추가 필요", "reported"),
            ),
            ["PAT-001", "PAT-002"], ["G11", "G18", "G25"]
        ),
        (
            "COR-L-001", "L", "5단계 유머 번역 실험: 직역 → 의역 → 문화치환 → 구조재창작 → 비언어 변환", "T2", "direct_experiment",
            "V1.0 Section 10(18)에 따라 하나의 언어유희를 5가지 방식으로 변환했을 때 어떤 요소가 소실되고 어떤 요소가 보존되는지 검증한 파일럿 실험.",
            "SRC-OBS-06", "DIV-05",
            ("five_stage_translation", "한국어 중의적 농담의 5단계 영어/비언어 변환 세트", "ko", "text_and_gesture", "1단계 직역(손실) ~ 4단계 구조재창작(대체 펀치라인 보존)"),
            ("ACT-0007", "이중언어 평가자", "구조적 번역 실험", "실험자-평가자", "현대", "2020s"),
            ("1단계(직역) 실패, 3~4단계(문화치환/구조재창작)에서 유머 인지 회복", "mixed", "mixed", "observed", "번역 손실 요소 목록화"),
            make_axes(
                U01=("원본 자료", "SRC-OBS-06 (GELOTOLOGY LAB 5단계 번역 실험 기록)", "observed"),
                U04=("자극의 유형", "5단계 변환 자극 세트", "observed"),
                U06=("인지 기제 후보", "표면 어휘가 아닌 '기대-위반 구조'를 목표 언어 어휘로 재구축할 때만 유머 복원", "inferred"),
                U07=("언어 구조", "원어 중의성 → 목표어 대체 중의성 매핑", "observed"),
                U15=("문화 및 번역", "직역은 의미만 전달하고 유머 기제를 파괴함", "observed"),
                U17=("실험과 대조군", "동일 원문 자극의 5가지 변환 조건 비교", "observed"),
                U18=("증거와 불확실성", "파일럿 1건이므로 다국어(12개 언어) 대규모 표본 확장 필요", "reported"),
            ),
            ["PAT-001"], ["G16", "G17", "G29"]
        ),
        (
            "COR-E-003", "E", "불쾌함과 재미가 동시에 공존하는 블랙 유머 경계 사례", "T2", "observed_real",
            "질병·죽음·사회적 비극을 다룬 블랙 유머에서 수용자가 '웃기긴 한데 기분이 찝찝하다'고 보고하는 양가적 정서 공존 사례.",
            "SRC-OBS-09", "DIV-11",
            ("black_humor_ambivalent", "죽음이나 실패를 냉소적 반전으로 다룬 블랙 코미디 문구", "ko", "text", "양가적 정서"),
            ("ACT-0007", "성인 독자", "일상/매체 소비", "개인 감상", "현대", "2020s"),
            ("짧은 헛웃음 또는 미소와 함께 '불편함' 동시 보고", "yes", "mixed", "observed", "공유 주저 및 죄책감 보고"),
            make_axes(
                U01=("원본 자료", "SRC-OBS-09 (GELOTOLOGY LAB 블랙 유머 경계 기록)", "observed"),
                U04=("자극의 유형", "금기/비극 소재 블랙 유머", "observed"),
                U06=("인지 기제 후보", "위반(Violation)과 안전(Benign)의 경계선 진동(oscillation)", "inferred"),
                U12=("감정", "재미(amusement)와 불쾌/죄책감의 동시 공존", "reported"),
                U13=("표현 및 실제 반응", "단일 긍정 정서가 아닌 혼합 정서 반응", "observed"),
                U18=("증거와 불확실성", "쾌-불쾌를 단일 1차원 척도로 측정할 경우 이 현상이 왜곡됨", "inferred"),
            ),
            ["PAT-001", "PAT-003"], ["G07", "G11", "G26"]
        ),
        (
            "COR-F-002", "F", "권력 비대칭 상황(상사-부하)에서의 의례적·긴장성 웃음", "T2", "observed_real",
            "직장 회의에서 상사의 재미없는 농담이나 질책성 발언 직후 부하 직원이 긴장 완화 및 순응 표시로 웃음을 짓는 사회적 사례.",
            "SRC-OBS-08", "DIV-07",
            ("asymmetric_power_remark", "상사의 어색한 농담 또는 가벼운 질책 발언", "ko", "face_to_face", "위계적 대화"),
            ("ACT-0001", "부하 직원(하급자)", "직장 회의실", "명확한 수직 권력 위계", "현대 한국 직장 문화", "2020s"),
            ("비Duchenne 미소 및 짧은 의례적 웃음('하하...')", "yes", "no", "observed", "갈등 회피 및 상사의 발화 수용"),
            make_axes(
                U01=("원본 자료", "SRC-OBS-08 (GELOTOLOGY LAB 권력 비대칭 웃음 관찰)", "observed"),
                U04=("자극의 유형", "위계적 관계 속 비재미/저재미 발화", "observed"),
                U06=("인지 기제 후보", "유머 인지가 아닌 사회적 안전 확보 및 복종/유화 신호", "inferred"),
                U09=("신체와 음향", "짧고 건조한 호기 웃음, 눈가 주름(AU6) 결여 가능성", "observed"),
                U11=("사회 구조", "권력 비대칭 하에서 하급자의 비용 최소화 전략", "inferred"),
                U12=("감정", "긴장, 부담감 (재미 없음)", "reported"),
                U13=("표현 및 실제 반응", "웃음(yes) / 재미(no) — 사회적 위계에 의한 강제 해리", "observed"),
                U18=("증거와 불확실성", "내면 감정은 사후 보고에 의존하므로 생리 지표 병행 측정 필요", "reported"),
            ),
            ["PAT-005"], ["G11", "G12", "G13"]
        ),
    ]

    for (cid, ctype, title, tier, nature, summary, sid, div_id, stim, ctx, resp, axes_json, pat_ids, field_ids) in new_cases:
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
               VALUES (?, ?, '1.0', ?, 'GELOTOLOGY_LAB_DAY2_4')""",
            (f"UHN-{cid}", cid, axes_json),
        )
        for pid in pat_ids:
            conn.execute("INSERT OR IGNORE INTO case_patterns (case_id, pattern_id) VALUES (?, ?)", (cid, pid))
        for fid in field_ids:
            conn.execute("INSERT OR IGNORE INTO case_fields (case_id, field_id) VALUES (?, ?)", (cid, fid))

    extra_hyps = [
        (
            "HY-004",
            "메타-놀이 신호 선행 조건 가설",
            "신체적·사회적 규범 위반 자극(간지럼, 모의 공격, 까꿍 등)이 공포나 방어 대신 웃음·놀이를 유발하려면, 자극 직전 또는 동시에 안전을 보증하는 메타-신호(Play Frame)가 선행되어야 한다.",
            "GELOTOLOGY_LAB", "2026-12-09",
            "개의 Play Bow(COR-C-003), 영아 까꿍의 양육자 친숙도(COR-G-001), 유인원 간지럼(COR-C-001) 모두 안전 프레임이 깨지면 공포/공격으로 전환된다.",
            "메타-놀이 신호나 안전 맥락이 전혀 없는 낯선 위협자와의 물리적 침범에서도 일관되게 유쾌한 웃음이 발생한다면 반증된다.",
            "사전 메타-신호 유무 및 행위자 친숙도",
            "웃음/놀이 접근 행동 vs 회피/방어 행동 비율",
            "자극 물리적 강도",
            "행동 코딩 및 대조 조건 비교",
            "refined",
            "COR-C-003, COR-G-001, COR-C-001 정합",
            "예측 불가능한 놀람이 극도로 짧을 때 메타-신호 없이도 안도 웃음이 나올 가능성 검토 필요"
        ),
        (
            "HY-005",
            "권력 비대칭과 비Duchenne 의례적 웃음 비례 가설",
            "대화 참여자 간 권력 비대칭이 클수록, 하급자의 웃음은 내적 재미(amusement)와 상관관계가 낮아지고 비Duchenne 의례적 웃음 비율이 증가한다.",
            "GELOTOLOGY_LAB", "2026-12-09",
            "상사-부하 회의(COR-F-002)에서는 재미(no)에도 불구하고 웃음(yes)이 발생한다.",
            "고위계 집단과 수평적 집단 간에 비Duchenne 웃음 비율과 재미-웃음 상관계수의 차이가 전혀 없다면 반증된다.",
            "화자-청자 간 권력 격차(수직 위계 vs 대등 관계)",
            "FACS AU6+AU12(Duchenne) 비율 및 자기보고 재미와의 상관계수",
            "발화의 객관적 유머 수준 통제",
            "영상 FACS 코딩 + 사후 독립 재미 평가",
            "idea",
            "COR-F-002 관찰 기반",
            "문화권별 권력 거리(power distance) 지수에 따른 조절 효과 예상"
        ),
    ]
    conn.executemany(
        """INSERT OR IGNORE INTO hypotheses
           (hypothesis_id, title, statement, proposer, proposed_at, rationale, falsification_conditions, iv, dv, controls, measurement_method, status, evidence_notes, counter_examples)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        extra_hyps,
    )

    extra_counters = [
        ("CNT-003", "theory", "THY-004", "COR-E-003", "양성 위반 이론(THY-004) 경계 반례: 블랙 유머(COR-E-003)에서는 '안전'과 '불쾌'가 이분법적으로 나뉘지 않고 동시에 공존함.", "SRC-OBS-09"),
        ("CNT-004", "theory", "THY-001", "COR-F-002", "부조화-해결 이론(THY-001) 반례: 권력 비대칭 상황의 의례적 웃음(COR-F-002)은 인지적 부조화 없이 사회적 복종 신호로 출력됨.", "SRC-OBS-08"),
    ]
    conn.executemany(
        "INSERT OR IGNORE INTO counter_examples (counter_id, target_type, target_id, case_id, description, source_id) VALUES (?, ?, ?, ?, ?, ?)",
        extra_counters,
    )

    conn.commit()
    conn.close()
    print("[OK] Seeded DAY 02-04: +5 concepts, +2 patterns, +10 real cases (total 20 T2), +2 hypotheses, +2 counter-examples.")


if __name__ == "__main__":
    main()
