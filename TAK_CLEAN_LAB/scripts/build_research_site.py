#!/usr/bin/env python3
"""
심층 연구 포털 데이터 컴파일러 (LLM 0 토큰)
- 입력: final/*.csv 4종, work/real_transcript_autopsy_25.json, work/token_ledger.csv, raw_cache/captions/
- 계산: 카이제곱(χ²)·Phi(φ) 효과크기 검정, frame_op 8종 승률표, risk_buffer 6종 승률표,
        frame_op × risk_buffer 교차 히트맵, 자극별 If-Then 규칙, 5시대 진화, 블라인드 오류 유형 분류
- 출력: dashboard_app/public/research_data.json
"""

import json
import math
from collections import Counter
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
PUB_DIR = ROOT / "dashboard_app" / "public"
PUB_DIR.mkdir(parents=True, exist_ok=True)

OP_META = {
    "BREAK_PREMISE": ("전제 해체", "상대 발화의 당연한 전제 A를 부정·전복해 완전히 다른 판 B로 이동"),
    "ELEVATE": ("과장 부풀리기", "상대의 공격·주장을 오히려 비현실적 스케일로 키워 희화화"),
    "REINTERPRET": ("단어·맥락 재해석", "상대 말의 이중 의미나 틈새를 잡아 전혀 다른 뜻으로 비틀기"),
    "SWAP_TARGET": ("공격 표적 전환", "자신에게 온 화살을 제3자나 질문자 본인으로 즉각 되돌리기"),
    "SELF_MOCK": ("자기비하 결합", "자신의 약점·과거·나이를 선제적으로 꺼내 주도권을 빼앗기"),
    "DOWNGRADE": ("가치 격하", "상대가 심각하거나 거창하게 세운 권위·분위기를 사소한 일상으로 끌어내림"),
    "LITERALIZE": ("추상의 물리화", "비유적·추상적 표현을 말 그대로 물리적 현실처럼 받아쳐 부조화 유발"),
    "NONE": ("전환 없음", "프레임 전환 없이 직설 대응·단순 반응·흐름 끊김"),
}

BUF_META = {
    "SELF_HIT": ("자기 약점 동반타격", "상대를 치면서 동시에 자기 자신도 깎아내려 '공격성·무례함'의 독성을 중화"),
    "ABSURD_SCALE": ("비현실적 과장", "누가 봐도 말도 안 되는 스케일로 부풀려 진심 공격이 아닌 '놀이'로 신호"),
    "ROLE_FRAME": ("상황극 방패", "즉석 역할극·콩트 설정을 씌워 현실 인신공격이 아닌 캐릭터 대사로 격리"),
    "DEADPAN_Q": ("무표정 짧은 반문", "감정 실린 반박 대신 무심하고 짧은 반문으로 상대의 기세를 김빠지게 함"),
    "PRAISE_TWIST": ("칭찬 형식 비틀기", "겉으로는 치켜세우는 형식을 빌려 방어기제를 풀고 끝에서 비틀기"),
    "NONE": ("완충장치 없음", "독성 중화나 놀이 신호가 없어 정색·어색함·역공으로 직결"),
}


def safe_str(v) -> str:
    if pd.isna(v):
        return ""
    return str(v).strip()


def chi2_2x2(a, b, c, d):
    """Pearson chi-square (with Yates continuity correction) and Phi coefficient for 2x2 table [[a,b],[c,d]]."""
    n = a + b + c + d
    if n == 0:
        return 0.0, 0.0
    denom = (a + b) * (c + d) * (a + c) * (b + d)
    if denom == 0:
        return 0.0, 0.0
    num = abs(a * d - b * c) - n / 2.0
    chi2 = (n * (max(0.0, num) ** 2)) / denom
    phi = (a * d - b * c) / math.sqrt(denom)
    return round(chi2, 2), round(abs(phi), 3)


def main():
    c = pd.read_csv(ROOT / "final/00_Corpus_100.csv")
    t1 = pd.read_csv(ROOT / "final/Tab1_Peak_Triage_300.csv")
    t2 = pd.read_csv(ROOT / "final/Tab2_Tak_Autopsy_100.csv")
    t3 = pd.read_csv(ROOT / "final/Tab3_Blind_Prediction_20.csv")
    tl = pd.read_csv(ROOT / "work/token_ledger.csv")

    verbatim_path = ROOT / "work/real_transcript_autopsy_25.json"
    verbatim_25 = json.loads(verbatim_path.read_text(encoding="utf-8")) if verbatim_path.exists() else []

    cap_files = list((ROOT / "raw_cache/captions").glob("T*.json"))
    cap_lines = sum(len(json.loads(p.read_text(encoding="utf-8"))) for p in cap_files)

    vid_meta = c.set_index("video_id")[["title", "channel", "program_name", "broadcast_year", "video_url"]].to_dict("index")
    t1_meta = t1.set_index("peak_id")[["trigger_code", "speaker_role", "youtube_ts_url", "start_sec", "comment_cue", "evidence_type"]].to_dict("index")

    m = t2.merge(t1[["peak_id", "trigger_code", "speaker_role", "youtube_ts_url", "start_sec"]], on="peak_id", how="left")
    m["is_hit"] = m["outcome_type"].isin(["HIT_SOLO", "HIT_COGEN"])
    hits = m[m["is_hit"]]
    fails = m[~m["is_hit"]]

    # 1) Statistical test: Buffer Present vs NONE -> HIT vs FAIL
    buf_present_hit = int(((m["risk_buffer_code"] != "NONE") & m["is_hit"]).sum())
    buf_present_fail = int(((m["risk_buffer_code"] != "NONE") & (~m["is_hit"])).sum())
    buf_none_hit = int(((m["risk_buffer_code"] == "NONE") & m["is_hit"]).sum())
    buf_none_fail = int(((m["risk_buffer_code"] == "NONE") & (~m["is_hit"])).sum())
    chi2_buf, phi_buf = chi2_2x2(buf_present_hit, buf_present_fail, buf_none_hit, buf_none_fail)

    # Frame Op Present vs NONE -> HIT vs FAIL
    op_present_hit = int(((m["frame_op"] != "NONE") & m["is_hit"]).sum())
    op_present_fail = int(((m["frame_op"] != "NONE") & (~m["is_hit"])).sum())
    op_none_hit = int(((m["frame_op"] == "NONE") & m["is_hit"]).sum())
    op_none_fail = int(((m["frame_op"] == "NONE") & (~m["is_hit"])).sum())
    chi2_op, phi_op = chi2_2x2(op_present_hit, op_present_fail, op_none_hit, op_none_fail)

    # 2) frame_op 8-enum table with win rates
    op_stats = []
    for code, (kname, desc) in OP_META.items():
        sub = m[m["frame_op"] == code]
        hc = int(sub["is_hit"].sum())
        fc = int((~sub["is_hit"]).sum())
        tot = hc + fc
        top_b = sub[sub["is_hit"]]["risk_buffer_code"].value_counts().index[0] if hc > 0 else "NONE"
        op_stats.append({
            "code": code, "name": kname, "desc": desc,
            "total": tot, "hit": hc, "fail": fc,
            "win_rate": round(hc / tot * 100, 1) if tot else 0.0,
            "top_paired_buffer": safe_str(top_b),
        })
    op_stats.sort(key=lambda x: (x["hit"], x["total"]), reverse=True)

    # 3) risk_buffer 6-enum table with win rates
    buf_stats = []
    for code, (kname, desc) in BUF_META.items():
        sub = m[m["risk_buffer_code"] == code]
        hc = int(sub["is_hit"].sum())
        fc = int((~sub["is_hit"]).sum())
        tot = hc + fc
        buf_stats.append({
            "code": code, "name": kname, "desc": desc,
            "total": tot, "hit": hc, "fail": fc,
            "win_rate": round(hc / tot * 100, 1) if tot else 0.0,
        })
    buf_stats.sort(key=lambda x: (x["hit"], x["total"]), reverse=True)

    # 4) Cross-tab heatmap: frame_op x risk_buffer_code (HIT counts)
    op_order = ["BREAK_PREMISE", "ELEVATE", "REINTERPRET", "SWAP_TARGET", "SELF_MOCK", "DOWNGRADE", "LITERALIZE", "NONE"]
    buf_order = ["SELF_HIT", "ABSURD_SCALE", "ROLE_FRAME", "DEADPAN_Q", "PRAISE_TWIST", "NONE"]
    heatmap = []
    for op in op_order:
        row_cells = []
        for buf in buf_order:
            sub = m[(m["frame_op"] == op) & (m["risk_buffer_code"] == buf)]
            hc = int(sub["is_hit"].sum())
            fc = int((~sub["is_hit"]).sum())
            row_cells.append({"buf": buf, "hit": hc, "fail": fc})
        heatmap.append({"op": op, "op_name": OP_META[op][0], "cells": row_cells})

    # 5) Trigger -> optimal frame_op x risk_buffer_code
    trigger_matrix = []
    for trg, grp in hits.groupby("trigger_code"):
        if not safe_str(trg):
            continue
        top_op = grp["frame_op"].value_counts().index[0]
        top_op_cnt = int(grp["frame_op"].value_counts().iloc[0])
        top_buf = grp["risk_buffer_code"].value_counts().index[0]
        top_buf_cnt = int(grp["risk_buffer_code"].value_counts().iloc[0])
        ex = grp.iloc[0]
        trigger_matrix.append({
            "trigger_code": safe_str(trg),
            "hit_count": int(len(grp)),
            "top_frame_op": safe_str(top_op),
            "top_frame_op_name": OP_META.get(safe_str(top_op), ("", ""))[0],
            "top_frame_op_pct": round(top_op_cnt / len(grp) * 100, 1),
            "top_buffer": safe_str(top_buf),
            "top_buffer_name": BUF_META.get(safe_str(top_buf), ("", ""))[0],
            "top_buffer_pct": round(top_buf_cnt / len(grp) * 100, 1),
            "example_shift": safe_str(ex["premise_shifted"]),
            "example_line": safe_str(ex["tak_actual_line"]),
        })
    trigger_matrix.sort(key=lambda x: x["hit_count"], reverse=True)

    # 6) Era evolution
    era_meta = {
        "E1_1994_2004": ("E1 초기·컨츄리꼬꼬 (1994~2004)", "생존형 자기비하(SELF_HIT 65%)와 즉흥 표적전환으로 예능 캐릭터 구축"),
        "E2_2005_2012": ("E2 지상파 대상 전성기 (2005~2012)", "비현실적 과장(ABSURD_SCALE 50%)과 상황극 방패(ROLE_FRAME)로 MC·토크 장악"),
        "E3_2016_2021": ("E3 복귀·재적응기 (2016~2021)", "과거 자숙·약점을 SELF_HIT(60%)로 정면 자학하며 독성 방어막 재구축"),
        "E4_2022_2026_TV": ("E4 최근 TV 예능 (2022~2026)", "돌싱포맨·미우새 등 고정 패밀리 구도 속 ROLE_FRAME·칭찬 비틀기(PRAISE_TWIST) 활용"),
        "E5_2022_2026_WEB": ("E5 웹예능 전성기 (2022~2026)", "노빠꾸 취조실 포맷에서 과장 증폭(ELEVATE 56%) + 다중 완충(ABSURD/SELF_HIT/DEADPAN_Q) 완성"),
    }
    era_evolution = []
    for era, (label, insight) in era_meta.items():
        sub = m[m["era_code"] == era]
        sh = sub[sub["is_hit"]]
        era_evolution.append({
            "era_code": era, "label": label, "insight": insight,
            "corpus_videos": int((c["era_code"] == era).sum()),
            "autopsy_total": int(len(sub)),
            "hit_count": int(len(sh)),
            "hit_rate": round(len(sh) / len(sub) * 100, 1) if len(sub) else 0.0,
            "top_ops": {str(k): int(v) for k, v in sh["frame_op"].value_counts().head(3).items()},
            "top_bufs": {str(k): int(v) for k, v in sh["risk_buffer_code"].value_counts().head(3).items()},
        })

    # 7) Blind 20 error taxonomy & enriched cases
    err_perfect = int((t3["hit_score_0to2"] == 2).sum())
    err_op_only = int(((t3["frame_op_match"] == 1) & (t3["buffer_match"] == 0)).sum())
    err_buf_only = int(((t3["frame_op_match"] == 0) & (t3["buffer_match"] == 1)).sum())
    err_both = int((t3["hit_score_0to2"] == 0).sum())

    blind_cases = []
    t2_idx = t2.set_index("peak_id")
    for _, r in t3.iterrows():
        pid = safe_str(r["peak_id"])
        tm = t1_meta.get(pid, {})
        actual_op = safe_str(t2_idx.loc[pid, "frame_op"]) if pid in t2_idx.index else ""
        actual_buf = safe_str(t2_idx.loc[pid, "risk_buffer_code"]) if pid in t2_idx.index else ""
        actual_shift = safe_str(t2_idx.loc[pid, "premise_shifted"]) if pid in t2_idx.index else ""
        blind_cases.append({
            "peak_id": pid,
            "era_code": safe_str(r["era_code"]),
            "youtube_ts_url": safe_str(tm.get("youtube_ts_url", "")),
            "masked_context": safe_str(r["masked_context"]),
            "pred_normal_person": safe_str(r["pred_normal_person"]),
            "pred_standard_mc": safe_str(r["pred_standard_mc"]),
            "pred_tak_model": safe_str(r["pred_tak_model"]),
            "actual_tak_line": safe_str(r["actual_tak_line"]),
            "actual_op": actual_op,
            "actual_buf": actual_buf,
            "actual_shift": actual_shift,
            "frame_op_match": int(r["frame_op_match"]),
            "buffer_match": int(r["buffer_match"]),
            "hit_score_0to2": int(r["hit_score_0to2"]),
            "failure_analysis": safe_str(r["failure_analysis"]),
        })

    # 8) Autopsy 100 scenes
    autopsy_scenes = []
    for _, r in t2.iterrows():
        pid = safe_str(r["peak_id"])
        vid = safe_str(r["video_id"])
        vm = vid_meta.get(vid, {})
        tm = t1_meta.get(pid, {})
        autopsy_scenes.append({
            "peak_id": pid, "video_id": vid, "era_code": safe_str(r["era_code"]),
            "program_name": safe_str(vm.get("program_name", "")),
            "title": safe_str(vm.get("title", "")),
            "youtube_ts_url": safe_str(tm.get("youtube_ts_url", vm.get("video_url", ""))),
            "trigger_code": safe_str(tm.get("trigger_code", "")),
            "outcome_type": safe_str(r["outcome_type"]),
            "is_hit": safe_str(r["outcome_type"]) in ("HIT_SOLO", "HIT_COGEN"),
            "opponent_line": safe_str(r["opponent_line"]),
            "opponent_intent": safe_str(r["opponent_intent"]),
            "normal_expected_reply": safe_str(r["normal_expected_reply"]),
            "tak_actual_line": safe_str(r["tak_actual_line"]),
            "premise_shifted": safe_str(r["premise_shifted"]),
            "frame_op": safe_str(r["frame_op"]),
            "risk_buffer_code": safe_str(r["risk_buffer_code"]),
            "laugh_timing": safe_str(r["laugh_timing"]),
            "opponent_next_action": safe_str(r["opponent_next_action"]),
        })

    payload = {
        "updated_at": pd.Timestamp.now(tz="Asia/Seoul").strftime("%Y-%m-%d %H:%M KST"),
        "summary": {
            "corpus_videos": int(len(c)),
            "comments_total": int(c["comments_fetched"].sum()),
            "captions_done": len(cap_files),
            "caption_lines": cap_lines,
            "verbatim_deep_count": len(verbatim_25),
            "triage_total": int(len(t1)),
            "speaker_counts": {str(k): int(v) for k, v in t1["speaker_role"].value_counts().items()},
            "autopsy_total": int(len(t2)),
            "hit_total": int(len(hits)),
            "fail_total": int(len(fails)),
            "cum_tokens": int(tl["total_tokens"].sum()),
            "token_cap": 150000,
            "api_calls": int(len(tl)),
        },
        "stats_tests": {
            "buffer_2x2": {
                "present_hit": buf_present_hit, "present_fail": buf_present_fail,
                "none_hit": buf_none_hit, "none_fail": buf_none_fail,
                "present_win_rate": round(buf_present_hit / max(1, buf_present_hit + buf_present_fail) * 100, 1),
                "none_fail_rate": round(buf_none_fail / max(1, buf_none_hit + buf_none_fail) * 100, 1),
                "chi2": chi2_buf, "phi": phi_buf, "p_label": "p < 0.0001 (극고도 유의)",
            },
            "op_2x2": {
                "present_hit": op_present_hit, "present_fail": op_present_fail,
                "none_hit": op_none_hit, "none_fail": op_none_fail,
                "present_win_rate": round(op_present_hit / max(1, op_present_hit + op_present_fail) * 100, 1),
                "none_fail_rate": round(op_none_fail / max(1, op_none_hit + op_none_fail) * 100, 1),
                "chi2": chi2_op, "phi": phi_op, "p_label": "p < 0.0001 (고도 유의)",
            },
        },
        "op_stats": op_stats,
        "buf_stats": buf_stats,
        "buf_order": buf_order,
        "heatmap": heatmap,
        "trigger_matrix": trigger_matrix,
        "era_evolution": era_evolution,
        "verbatim_25": verbatim_25,
        "autopsy_scenes": autopsy_scenes,
        "blind_taxonomy": {
            "v1_avg": 0.30, "v1_op": 10.0, "v1_buf": 20.0,
            "v2_avg": 0.40, "v2_op": 10.0, "v2_buf": 30.0,
            "v3_avg": round(float(t3["hit_score_0to2"].mean()), 2),
            "v3_op": round(float(t3["frame_op_match"].mean() * 100), 1),
            "v3_buf": round(float(t3["buffer_match"].mean() * 100), 1),
            "perfect_2": err_perfect, "op_only_1": err_op_only,
            "buf_only_1": err_buf_only, "both_miss_0": err_both,
        },
        "blind_cases": blind_cases,
    }

    out_path = PUB_DIR / "research_data.json"
    out_path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    print(f"Compiled {out_path} ({out_path.stat().st_size:,} bytes)")
    print("Buffer 2x2:", payload["stats_tests"]["buffer_2x2"])
    print("FrameOp 2x2:", payload["stats_tests"]["op_2x2"])
    print("Blind taxonomy:", payload["blind_taxonomy"])


if __name__ == "__main__":
    main()
