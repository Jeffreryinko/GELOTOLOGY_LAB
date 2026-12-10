#!/usr/bin/env python3
"""
build_story_anthology.py — Transform 100% of GELOTOLOGY LAB SQLite SSOT
(180 chapters, 100 cases, 20 concepts, 34 theories, 26 hypotheses, 36 fields, 17 PMC papers)
into Oliver Sacks / Edward Hallowell / John Ratey style narrative stories in docs/data/stories.json.
"""
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "12_DATABASE" / "gelotology.sqlite"
OUT_PATH = ROOT / "docs" / "data" / "stories.json"


def fetch_all(conn, sql, params=()):
    return [dict(r) for r in conn.execute(sql, params).fetchall()]


def build_case_story(c, stim, ctx, resp, axes):
    title = c["title"]
    summ = c["summary"] or ""
    loc = c["traceable_locator"] or ""
    is_yt = "youtube.com" in loc
    etype = c["epistemic_type"]
    etype_label = {
        "A": "실제 현장·임상에서 관찰된 한 사람의 기록",
        "B": "여러 사람을 모아 측정한 실증 연구 이야기",
        "C": "오랜 시간을 건너 살아남은 고전 사료 이야기",
        "D": "무대·책·화면 속에서 탄생한 인간 희극의 순간",
        "E": "실험실에서 정밀하게 설계된 자극 이야기",
        "F": "인간과 기계(AI)의 경계를 비추는 비교 이야기",
        "G": "웃음학이 파고드는 근본 질문의 지도",
    }.get(etype, "웃음학 사례 이야기")

    u04 = (axes.get("U04") or {}).get("value", "")
    u05 = (axes.get("U05") or {}).get("value", "")
    u06 = (axes.get("U06") or {}).get("value", "")
    u10 = (axes.get("U10") or {}).get("value", "")
    u17 = (axes.get("U17") or {}).get("value", "")
    env = (ctx or {}).get("environment", "")
    rel = (ctx or {}).get("social_relation", "")
    obs_resp = (resp or {}).get("expression_observed", "실제 관객의 음향·표정 수치는 원자료에 기록되지 않아 미측정(UNKNOWN)으로 남겨두었다.")

    paragraphs = [
        f"이 이야기는 {etype_label}다. 무대는 {env or '인간의 일상과 문화 한복판'}이며, 그 안에는 '{rel or '전달자와 관객'}' 사이의 미묘한 심리적 긴장이 흐르고 있다.",
        f"{summ}",
        f"우리의 뇌는 원래 앞일을 미리 짐작하는 예측 기계다. 이 장면에서 사람들은 자연스럽게 '{u04 or '익숙한 일상의 흐름'}'을 기대한다. 그런데 바로 그 순간, '{u05 or '예상 밖의 균열'}'이 일어난다. 학술적으로는 '{u06 or '인지적 부조화와 재해석'}'이라 부르지만, 당사자의 마음속에서는 단 0.3초 만에 세상의 틀이 뒤집히는 짜릿한 순간이다.",
        f"사회적 기능 면에서 이 웃음은 '{u10 or '서로의 경계를 낮추고 공감을 여는 신호'}'로 작동한다. 반대로, 만약 '{u17 or '안전 프레임이 무너지거나 진짜 피해가 발생하는 상황'}'이었다면 이 장면은 단숨에 웃음이 아니라 불편함이나 공포로 얼어붙었을 것이다.",
        f"과학자로서 정직하게 선을 그어야 할 지점도 있다. 실제 반응 기록은 다음과 같다: {obs_resp}"
    ]
    return {
        "id": c["case_id"],
        "epistemic_type": etype,
        "title": title,
        "kicker": etype_label,
        "locator": loc,
        "youtube_url": loc if is_yt else "",
        "paragraphs": paragraphs,
    }


def build_concept_story(con):
    return {
        "id": con["concept_id"],
        "title": f"{con['term_ko']} ({con['term_en']})",
        "kicker": "웃음학의 근본 개념 이야기",
        "paragraphs": [
            f"우리는 매일 '{con['term_ko']}'이라는 말을 아무렇지 않게 쓰지만, 막상 그 경계선을 그려 보려 하면 놀랄 만큼 미묘한 세계가 펼쳐진다. 사전적으로는 '{con['lexical_def'] or con['operational_def'] or ''}'을 뜻하며, 어원적으로는 '{con['etymology'] or '오랜 언어 습관 속에서 분화한 개념'}'에 뿌리를 두고 있다.",
            f"철학은 이를 '{con['philosophical_def'] or '인간 존재와 정서의 경계 현상'}'으로 바라보았고, 심리학은 '{con['psychological_def'] or '인지 평가와 정서 반응의 상호작용'}'으로 해석한다. 몸의 차원(생물학)에서는 '{con['biological_def'] or '안면·호흡·신경 회로의 협응'}'이 일어나고, 사람과 사람 사이(사회학)에서는 '{con['sociological_def'] or '관계와 규범을 조율하는 신호'}'로 기능한다.",
            f"연구 현장에서 이 개념을 측정할 때는 '{con['operational_def'] or ''}'이라는 조작적 기준을 쓴다. 기존 연구에는 '{con['existing_limits'] or '인접 개념과의 경계가 흐려지는 한계'}'가 있었기에, 우리 연구소는 이를 '{con['candidate_def'] or ''}'라는 더 선명한 정의로 다듬고 있다."
        ],
    }


def build_theory_story(t):
    return {
        "id": t["theory_id"],
        "title": t["name_ko"],
        "kicker": f"이론의 탄생 · {t['proponents']}",
        "paragraphs": [
            f"'{t['name_ko']}'을 세상에 내놓은 {t['proponents']}은(는) 한 가지 집요한 질문에 매달렸다. '대체 무엇이 인간의 입에서 웃음을 끌어내는가?' 그들이 찾아낸 핵심 답은 이것이다: {t['core_claim']}",
            f"하지만 좋은 과학 이론은 언제나 자신이 설명하지 못하는 반례 앞에서 더 빛난다. 이 이론이 부딪히는 경쟁 설명과 한계는 분명하다: {t['known_limits'] or '단일 이론만으로 모든 비쾌락적·신체적·사회적 웃음을 포괄하기 어렵다.'} 바로 그 빈틈에서 다음 세대의 새로운 가설이 싹튼다."
        ],
    }


def build_hypothesis_story(h):
    return {
        "id": h["hypothesis_id"],
        "title": h["title"],
        "status": h["status"],
        "kicker": f"반증 가능한 가설 이야기 · 상태: {h['status']}",
        "paragraphs": [
            f"연구실 칠판 위에 적힌 이 가설은 이렇게 주장한다: \"{h['statement']}\"",
            f"이 가설이 나온 배경에는 '{h['rationale'] or '기존 이론의 빈틈과 실제 사례 관찰'}'이 있다. 하지만 과학은 믿음이 아니라 반증의 예술이다. 만약 '{h['falsification_conditions'] or '통제 실험에서 예측된 효과가 0으로 수렴하는 결과'}'가 나온다면, 우리는 이 가설을 미련 없이 수정하거나 기각할 준비가 되어 있다.",
            f"현재 검증 메모: {h['evidence_notes'] or '사전등록 및 실증 검증 대기 중'}"
        ],
    }


def build_paper_story(p):
    return {
        "id": p["source_id"],
        "title": p["title"],
        "url": p["url"] or "",
        "doi": p["doi"] or "",
        "kicker": f"실제 논문 이야기 · {p['authors']} ({p['year']}) · {p['venue']}",
        "paragraphs": [
            f"{p['year']}년 학술지 *{p['venue']}*에 실린 {p['authors']}의 이 논문은 우리 연구소가 원문 전문을 직접 확보해 해부한 핵심 실증 문헌이다.",
            f"연구의 핵심 줄거리(초록 기반 원문 요약): {(p['abstract_text'] or '원문 분석 보고서 참조')[:900]}",
            f"이 논문은 '웃음은 그저 기분이 좋을 때 나오는 반응'이라는 단순한 통념을 넘어, 뇌·몸·사회적 관계 속에서 웃음이 실제로 어떻게 작동하는지 단단한 증거를 더해준다."
        ],
    }


def main():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    # Load all entities
    cases = fetch_all(conn, "SELECT * FROM cases ORDER BY case_id")
    stims = {r["case_id"]: dict(r) for r in conn.execute("SELECT * FROM case_stimuli")}
    ctxs = {r["case_id"]: dict(r) for r in conn.execute("SELECT * FROM case_contexts")}
    resps = {r["case_id"]: dict(r) for r in conn.execute("SELECT * FROM case_responses")}
    uhns = {}
    for r in conn.execute("SELECT case_id, axes_json FROM uhn_analyses"):
        try:
            uhns[r["case_id"]] = json.loads(r["axes_json"]) if r["axes_json"] else {}
        except Exception:
            uhns[r["case_id"]] = {}

    case_stories = [build_case_story(c, stims.get(c["case_id"]), ctxs.get(c["case_id"]), resps.get(c["case_id"]), uhns.get(c["case_id"], {})) for c in cases]
    concept_stories = [build_concept_story(c) for c in fetch_all(conn, "SELECT * FROM concepts ORDER BY concept_id")]
    theory_stories = [build_theory_story(t) for t in fetch_all(conn, "SELECT * FROM theories ORDER BY theory_id")]
    hypothesis_stories = [build_hypothesis_story(h) for h in fetch_all(conn, "SELECT * FROM hypotheses ORDER BY hypothesis_id")]
    paper_stories = [build_paper_story(p) for p in fetch_all(conn, "SELECT * FROM sources WHERE source_status='EVIDENCE_EXTRACTED' ORDER BY year DESC, source_id")]

    # Fields lookup for enriching 180 chapters into narrative stories
    fields_map = {r["field_id"]: dict(r) for r in conn.execute("SELECT * FROM research_fields")}
    case_by_field = {}
    for cid, fid in conn.execute("SELECT case_id, field_id FROM case_fields"):
        case_by_field.setdefault(fid, []).append(cid)
    case_title_map = {c["case_id"]: c["title"] for c in cases}

    chapters_180 = fetch_all(conn, "SELECT * FROM book_chapters_180 ORDER BY volume_num, chapter_num")
    chapter_stories = []
    for ch in chapters_180:
        fids = [x.strip() for x in (ch["linked_fields"] or "").replace(";", ",").split(",") if x.strip()]
        field_descs = []
        related_cases = []
        for fid in fids:
            if fid in fields_map:
                f = fields_map[fid]
                field_descs.append(f"{f['name_ko']}({fid}: {f['core_question'] or f['definition']})")
            for cid in case_by_field.get(fid, [])[:2]:
                if cid in case_title_map and case_title_map[cid] not in related_cases:
                    related_cases.append(f"{cid} · {case_title_map[cid]}")

        case_sentence = (
            f"이 장의 질문을 가장 생생하게 보여주는 실제 연구실 사례로는 {', '.join(related_cases[:3])} 등이 연결되어 있다."
            if related_cases
            else "이 장은 우리 연구소의 100건 실제 사람·유튜브·임상 사례 중 인접 분과의 장면들과 교차 대조하며 읽을 때 가장 깊게 와닿는다."
        )
        field_sentence = (
            f"이 이야기는 학문적으로 {' / '.join(field_descs[:2])}의 영토에 맞닿아 있다."
            if field_descs
            else "이 이야기는 웃음학의 기초 원론과 실제 인간 관찰을 잇는 다리 역할을 한다."
        )
        chapter_stories.append({
            "chapter_id": ch["chapter_id"],
            "volume_num": ch["volume_num"],
            "volume_title": ch["volume_title"],
            "chapter_num": ch["chapter_num"],
            "title": ch["chapter_title"],
            "status": ch["status"],
            "core_question": ch["core_question"],
            "paragraphs": [
                f"제{ch['volume_num']}권 〈{ch['volume_title']}〉의 {ch['chapter_num']}번째 이야기는 하나의 날카로운 질문에서 출발한다. \"{ch['core_question']}\"",
                f"올리버 색스가 진료실의 작은 단서 하나에서 인간 정신의 지도를 펼쳐냈듯, 우리가 이 장에서 마주하는 현상 역시 겉으로는 평범해 보이지만 뇌와 관계의 깊은 비밀을 품고 있다. {field_sentence}",
                f"{case_sentence} 에드워드 할로웰과 존 레이티의 시선으로 이 장면을 바라보면, 웃음은 단순한 오락이 아니라 인간이 예측하고, 연결되고, 상처를 견뎌내는 살아 있는 신경-사회적 기술임을 깨닫게 된다.",
                f"책을 덮기 전 스스로에게 물어보자: 오늘 내가 겪은 하루 속에서도 '{ch['chapter_title']}'의 원리가 조용히 작동한 순간은 언제였을까?"
            ],
        })

    # 36 Fields as stories
    field_stories = []
    for fid in sorted(fields_map.keys()):
        f = fields_map[fid]
        field_stories.append({
            "id": fid,
            "branch": f["branch_id"] or "",
            "title": f"{f['name_ko']} ({f['name_en']})",
            "kicker": f"제{f['branch_id'] or ''}계열 · {f['division_id']} · 전문 연구 분과",
            "paragraphs": [
                f"'{f['name_ko']}' 분과가 평생 붙들고 씨름하는 핵심 질문은 이것이다: \"{f['core_question'] or f['definition']}\"",
                f"이 분과는 '{f['definition'] or f['core_question']}'을(를) 탐구한다. 딱딱한 학문 이름 뒤에 숨어 있는 진짜 주인공은 결국 웃고, 어색해하고, 장난치고, 서로의 눈치를 살피는 살아 있는 인간과 동물들이다."
            ],
        })

    payload = {
        "counts": {
            "featured_chapters": 12,
            "chapters_180": len(chapter_stories),
            "cases": len(case_stories),
            "concepts": len(concept_stories),
            "theories": len(theory_stories),
            "hypotheses": len(hypothesis_stories),
            "papers": len(paper_stories),
            "fields": len(field_stories),
        },
        "chapters_180": chapter_stories,
        "cases": case_stories,
        "concepts": concept_stories,
        "theories": theory_stories,
        "hypotheses": hypothesis_stories,
        "papers": paper_stories,
        "fields": field_stories,
    }
    OUT_PATH.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    conn.close()
    print(f"[OK] Built stories.json ({OUT_PATH.stat().st_size:,} bytes) | counts={payload['counts']}")


if __name__ == "__main__":
    main()
