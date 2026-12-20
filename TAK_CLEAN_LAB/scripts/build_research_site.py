#!/usr/bin/env python3
"""
실제 분석 산출물 4종(00_Corpus_100, Tab1, Tab2, Tab3) + 토큰 원장 + 확보 자막 통계를 읽어
dashboard_app/public/research_data.json 으로 컴파일한다. (LLM 0 토큰)
"""

import json
from collections import Counter
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
PUB_DIR = ROOT / "dashboard_app" / "public"
PUB_DIR.mkdir(parents=True, exist_ok=True)


def safe_str(v) -> str:
    if pd.isna(v):
        return ""
    return str(v).strip()


def main():
    c = pd.read_csv(ROOT / "final/00_Corpus_100.csv")
    t1 = pd.read_csv(ROOT / "final/Tab1_Peak_Triage_300.csv")
    t2 = pd.read_csv(ROOT / "final/Tab2_Tak_Autopsy_100.csv")
    t3 = pd.read_csv(ROOT / "final/Tab3_Blind_Prediction_20.csv")
    tl = pd.read_csv(ROOT / "work/token_ledger.csv")

    cap_files = list((ROOT / "raw_cache/captions").glob("T*.json"))
    cap_lines = 0
    for p in cap_files:
        try:
            cap_lines += len(json.loads(p.read_text(encoding="utf-8")))
        except Exception:
            pass

    vid_meta = c.set_index("video_id")[["title", "channel", "program_name", "broadcast_year", "video_url"]].to_dict("index")
    t1_meta = t1.set_index("peak_id")[["trigger_code", "speaker_role", "youtube_ts_url", "start_sec", "comment_cue", "evidence_type"]].to_dict("index")

    m = t2.merge(t1[["peak_id", "trigger_code", "speaker_role", "youtube_ts_url", "start_sec"]], on="peak_id", how="left")
    m["is_hit"] = m["outcome_type"].isin(["HIT_SOLO", "HIT_COGEN"])
    hits = m[m["is_hit"]]
    fails = m[~m["is_hit"]]

    # 1) Algorithm summary stats
    hit_buf_counts = Counter(hits["risk_buffer_code"].dropna())
    fail_buf_counts = Counter(fails["risk_buffer_code"].dropna())
    hit_op_counts = Counter(hits["frame_op"].dropna())
    fail_op_counts = Counter(fails["frame_op"].dropna())

    # Trigger -> top frame_op & risk_buffer_code matrix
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
            "top_frame_op_pct": round(top_op_cnt / len(grp) * 100, 1),
            "top_buffer": safe_str(top_buf),
            "top_buffer_pct": round(top_buf_cnt / len(grp) * 100, 1),
            "example_shift": safe_str(ex["premise_shifted"]),
            "example_line": safe_str(ex["tak_actual_line"]),
        })
    trigger_matrix.sort(key=lambda x: x["hit_count"], reverse=True)

    # Era evolution
    era_labels = {
        "E1_1994_2004": "E1 초기·컨츄리꼬꼬 (1994~2004)",
        "E2_2005_2012": "E2 지상파 대상 전성기 (2005~2012)",
        "E3_2016_2021": "E3 복귀·재적응기 (2016~2021)",
        "E4_2022_2026_TV": "E4 최근 TV 예능 (2022~2026)",
        "E5_2022_2026_WEB": "E5 웹예능 전성기 (2022~2026)",
    }
    era_evolution = []
    for era in sorted(era_labels.keys()):
        sub = m[m["era_code"] == era]
        sh = sub[sub["is_hit"]]
        era_evolution.append({
            "era_code": era,
            "label": era_labels[era],
            "corpus_videos": int((c["era_code"] == era).sum()),
            "autopsy_total": int(len(sub)),
            "hit_count": int(len(sh)),
            "hit_rate": round(len(sh) / len(sub) * 100, 1) if len(sub) else 0.0,
            "top_ops": {str(k): int(v) for k, v in sh["frame_op"].value_counts().head(3).items()},
            "top_bufs": {str(k): int(v) for k, v in sh["risk_buffer_code"].value_counts().head(3).items()},
        })

    # 2) Autopsy 100 scenes
    autopsy_scenes = []
    for _, r in t2.iterrows():
        pid = safe_str(r["peak_id"])
        vid = safe_str(r["video_id"])
        vm = vid_meta.get(vid, {})
        tm = t1_meta.get(pid, {})
        autopsy_scenes.append({
            "peak_id": pid,
            "video_id": vid,
            "era_code": safe_str(r["era_code"]),
            "program_name": safe_str(vm.get("program_name", "")),
            "title": safe_str(vm.get("title", "")),
            "channel": safe_str(vm.get("channel", "")),
            "youtube_ts_url": safe_str(tm.get("youtube_ts_url", vm.get("video_url", ""))),
            "start_sec": int(tm.get("start_sec", 0) or 0),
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

    # 3) Blind 20 cases
    blind_cases = []
    for _, r in t3.iterrows():
        pid = safe_str(r["peak_id"])
        tm = t1_meta.get(pid, {})
        blind_cases.append({
            "peak_id": pid,
            "era_code": safe_str(r["era_code"]),
            "youtube_ts_url": safe_str(tm.get("youtube_ts_url", "")),
            "masked_context": safe_str(r["masked_context"]),
            "pred_normal_person": safe_str(r["pred_normal_person"]),
            "pred_standard_mc": safe_str(r["pred_standard_mc"]),
            "pred_tak_model": safe_str(r["pred_tak_model"]),
            "actual_tak_line": safe_str(r["actual_tak_line"]),
            "frame_op_match": int(r["frame_op_match"]),
            "buffer_match": int(r["buffer_match"]),
            "hit_score_0to2": int(r["hit_score_0to2"]),
            "failure_analysis": safe_str(r["failure_analysis"]),
        })

    payload = {
        "updated_at": pd.Timestamp.now(tz="Asia/Seoul").strftime("%Y-%m-%d %H:%M KST"),
        "summary": {
            "corpus_videos": int(len(c)),
            "comments_total": int(c["comments_fetched"].sum()),
            "captions_done": len(cap_files),
            "caption_lines": cap_lines,
            "triage_total": int(len(t1)),
            "speaker_counts": {str(k): int(v) for k, v in t1["speaker_role"].value_counts().items()},
            "autopsy_total": int(len(t2)),
            "hit_total": int(len(hits)),
            "fail_total": int(len(fails)),
            "hit_none_buf_pct": round(hit_buf_counts.get("NONE", 0) / len(hits) * 100, 1) if len(hits) else 0.0,
            "fail_none_buf_pct": round(fail_buf_counts.get("NONE", 0) / len(fails) * 100, 1) if len(fails) else 0.0,
            "hit_op_counts": dict(hit_op_counts.most_common()),
            "fail_op_counts": dict(fail_op_counts.most_common()),
            "hit_buf_counts": dict(hit_buf_counts.most_common()),
            "fail_buf_counts": dict(fail_buf_counts.most_common()),
            "cum_tokens": int(tl["total_tokens"].sum()),
            "token_cap": 150000,
            "api_calls": int(len(tl)),
            "blind_v3_avg": round(float(t3["hit_score_0to2"].mean()), 2),
            "blind_v3_op_acc": round(float(t3["frame_op_match"].mean() * 100), 1),
            "blind_v3_buf_acc": round(float(t3["buffer_match"].mean() * 100), 1),
            "blind_v3_any_hit": int((t3["hit_score_0to2"] >= 1).sum()),
        },
        "trigger_matrix": trigger_matrix,
        "era_evolution": era_evolution,
        "autopsy_scenes": autopsy_scenes,
        "blind_cases": blind_cases,
    }

    out_path = PUB_DIR / "research_data.json"
    out_path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    print(f"Generated {out_path} ({out_path.stat().st_size:,} bytes) | scenes={len(autopsy_scenes)} | blind={len(blind_cases)}")


if __name__ == "__main__":
    main()
