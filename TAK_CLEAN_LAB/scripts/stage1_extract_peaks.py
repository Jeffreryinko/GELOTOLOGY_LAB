#!/usr/bin/env python3
"""
Stage 1: 0-토큰 피크 타석 300개 역추적 및 PPL 제거
- LLM 토큰: 0
- 입력: final/00_Corpus_100.csv, raw_cache/comments/*.json, raw_cache/captions/*.json
- 출력: work/stage2_queue.tsv
"""

import json
import re
import sys
from collections import Counter
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CORPUS_CSV = ROOT / "final" / "00_Corpus_100.csv"
RAW_COMMENTS_DIR = ROOT / "raw_cache" / "comments"
RAW_CAPTIONS_DIR = ROOT / "raw_cache" / "captions"
OUT_TSV = ROOT / "work" / "stage2_queue.tsv"
STATE_FILE = ROOT / "STATE.json"

PPL_RE = re.compile(
    r"정수기|쇼핑\s*정립|객실|차단율|전해수|살균|언박싱|공동구매|연중무휴|지원금|렌탈|최대\s*\d+만|특가"
)
TAG_RE = re.compile(r"\[[^\]]*\]|\([^)]*\)")
HANGUL_RE = re.compile(r"[가-힣]")
TIMESTAMP_RE = re.compile(r"(?<!\d)(\d{1,2}):([0-5]\d)(?!\d)")
LAUGH_RE = re.compile(r"\[(?:웃음|폭소|ㅎㅎ|ㅋㅋ)\]")
APPLAUSE_RE = re.compile(r"\[(?:박수|환호|함성)\]")
FLAT_KW_RE = re.compile(r"왜|아니|거짓말|솔직히|인기|결혼|이혼")

WINDOW_SEC = 25.0
STEP_SEC = 5.0
MAX_PER_VIDEO = 4
TARGET_PEAKS = 250
TARGET_CONTROLS = 50


def detect_comment_cue(text: str) -> str:
    t = text or ""
    if ("빵 터진" in t or "웃는" in t or "웃음" in t) and ("탁재훈" in t or "탁형" in t or "탁사마" in t):
        return "CUE_TAK_REACT"
    if any(k in t for k in ["신규진", "규진", "예원"]) and not any(k in t for k in ["탁재훈", "탁형", "탁사마"]):
        return "CUE_COHOST"
    if any(k in t for k in ["탁재훈", "탁사마", "탁형"]):
        return "CUE_TAK_SPEAK"
    return "CUE_GENERAL"


def clean_dialogue_text(text: str) -> str:
    t = str(text or "").replace("\n", " ").replace("\r", " ").replace("|", "/").replace("\t", " ")
    return re.sub(r"\s+", " ", t).strip()


def hangul_count(text: str) -> int:
    stripped = TAG_RE.sub("", text)
    return len(HANGUL_RE.findall(stripped))


def extract_comment_timestamps(comments: list[dict]) -> list[dict]:
    hits = []
    for c in comments:
        txt = clean_dialogue_text(c.get("text", ""))
        likes = int(c.get("likes", 0) or 0)
        cue = detect_comment_cue(txt)
        for m in TIMESTAMP_RE.finditer(txt):
            mm, ss = int(m.group(1)), int(m.group(2))
            ts = mm * 60 + ss
            hits.append({"sec": ts, "likes": likes, "cue": cue, "text": txt[:80]})
    return hits


def slice_dialogue(cap_rows: list[dict], start_sec: float, end_sec: float) -> str:
    before = []
    target = []
    after = []
    for row in cap_rows:
        s = float(row.get("start", 0.0))
        txt = clean_dialogue_text(row.get("text", ""))
        if not txt:
            continue
        if s < start_sec:
            before.append(txt)
        elif s <= end_sec:
            target.append(txt)
        else:
            after.append(txt)
    pre_str = " ".join(before[-2:])
    tgt_str = " ".join(target)
    post_str = " ".join(after[:2])
    combined = f"{pre_str} <TARGET> {tgt_str} </TARGET> {post_str}".strip()
    if len(combined) > 500:
        # Preserve <TARGET> core while trimming context
        allowed_tgt = max(120, 480 - len("<TARGET>  </TARGET>") - min(80, len(pre_str)) - min(60, len(post_str)))
        pre_str = pre_str[-min(80, len(pre_str)):]
        post_str = post_str[:min(60, len(post_str))]
        tgt_str = tgt_str[:allowed_tgt]
        combined = f"{pre_str} <TARGET> {tgt_str} </TARGET> {post_str}".strip()
    return combined


def windows_overlap(a_start, a_end, b_start, b_end) -> bool:
    return not (a_end <= b_start or b_end <= a_start)


def update_state(processed: int, status: str):
    state = json.loads(STATE_FILE.read_text(encoding="utf-8")) if STATE_FILE.exists() else {}
    state["current_stage"] = "stage1_extract_peaks" if status != "completed" else "stage2_triage_llm"
    if status == "completed" and "stage1_extract_peaks" not in state.get("completed_stages", []):
        state.setdefault("completed_stages", []).append("stage1_extract_peaks")
    state.setdefault("stages", {})["stage1_extract_peaks"] = {
        "status": status,
        "processed": processed,
        "target": TARGET_PEAKS + TARGET_CONTROLS,
    }
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def main():
    if not CORPUS_CSV.exists():
        print("ERROR: final/00_Corpus_100.csv not found.", file=sys.stderr)
        sys.exit(1)

    df = pd.read_csv(CORPUS_CSV)
    if len(df) == 0:
        print("ERROR: Corpus CSV is empty.", file=sys.stderr)
        sys.exit(1)

    all_peak_candidates = []
    all_control_candidates = []

    for _, row in df.iterrows():
        vid = row["video_id"]
        yt_id = row["youtube_id"]
        era = row["era_code"]
        dur = float(row["duration_sec"])

        cap_path = RAW_CAPTIONS_DIR / f"{vid}.json"
        cmt_path = RAW_COMMENTS_DIR / f"{vid}.json"
        if not cap_path.exists():
            continue
        cap_rows = json.loads(cap_path.read_text(encoding="utf-8"))
        comments = json.loads(cmt_path.read_text(encoding="utf-8")) if cmt_path.exists() else []
        cmt_ts = extract_comment_timestamps(comments)

        if not cap_rows:
            continue
        max_t = min(dur, float(cap_rows[-1].get("start", 0.0)) + float(cap_rows[-1].get("duration", 2.0)))
        if max_t < WINDOW_SEC:
            continue

        video_peaks = []
        video_controls = []

        t = 0.0
        while t + WINDOW_SEC <= max_t + 1.0:
            w_start = t
            w_end = t + WINDOW_SEC
            t += STEP_SEC

            win_rows = [r for r in cap_rows if w_start <= float(r.get("start", 0.0)) <= w_end]
            if not win_rows:
                continue
            win_text = " ".join(clean_dialogue_text(r.get("text", "")) for r in win_rows)

            # PPL and low-speech filter
            if PPL_RE.search(win_text):
                continue
            if hangul_count(win_text) < 25:
                continue

            # Score comment timestamps within ±12s of window
            matched_cmts = [c for c in cmt_ts if (w_start - 12.0) <= c["sec"] <= (w_end + 12.0)]
            cmt_score = len(matched_cmts) * 5
            top_cmt = max(matched_cmts, key=lambda x: x["likes"]) if matched_cmts else None
            cmt_cue = top_cmt["cue"] if top_cmt else "NONE"
            cmt_text = top_cmt["text"] if top_cmt else ""

            laugh_cnt = len(LAUGH_RE.findall(win_text))
            applause_cnt = len(APPLAUSE_RE.findall(win_text))
            turn_cnt = win_text.count(">>")

            score = cmt_score + laugh_cnt * 2 + applause_cnt * 1 + (1 if turn_cnt >= 3 else 0)

            ev_parts = []
            if matched_cmts:
                ev_parts.append(f"CMT_TS({len(matched_cmts)})")
            if laugh_cnt:
                ev_parts.append(f"LAUGH({laugh_cnt})")
            if applause_cnt:
                ev_parts.append(f"APPL({applause_cnt})")
            if turn_cnt >= 3:
                ev_parts.append("TURNS")
            ev_type = "+".join(ev_parts) if ev_parts else "NONE"

            if score >= 2:
                video_peaks.append(
                    {
                        "video_id": vid,
                        "youtube_id": yt_id,
                        "era_code": era,
                        "start_sec": int(w_start),
                        "end_sec": int(w_end),
                        "peak_score": score,
                        "evidence_type": ev_type,
                        "comment_cue": f"{cmt_cue}:{cmt_text[:40]}" if cmt_text else cmt_cue,
                        "sliced_dialogue": slice_dialogue(cap_rows, w_start, w_end),
                        "is_control": False,
                    }
                )
            else:
                # Check control criteria: turn switch + attack/question keyword, zero laugh/cmt in next 15s
                if turn_cnt >= 1 and FLAT_KW_RE.search(win_text):
                    post_rows = [r for r in cap_rows if w_end < float(r.get("start", 0.0)) <= w_end + 15.0]
                    post_text = " ".join(clean_dialogue_text(r.get("text", "")) for r in post_rows)
                    post_laugh = len(LAUGH_RE.findall(post_text))
                    post_cmt = [c for c in cmt_ts if w_end <= c["sec"] <= w_end + 15.0]
                    if laugh_cnt == 0 and post_laugh == 0 and not matched_cmts and not post_cmt:
                        video_controls.append(
                            {
                                "video_id": vid,
                                "youtube_id": yt_id,
                                "era_code": era,
                                "start_sec": int(w_start),
                                "end_sec": int(w_end),
                                "peak_score": 0,
                                "evidence_type": "CONTROL_FLAT",
                                "comment_cue": "NONE",
                                "sliced_dialogue": slice_dialogue(cap_rows, w_start, w_end),
                                "is_control": True,
                            }
                        )

        # Merge overlapping windows: keep highest-scoring non-overlapping, up to MAX_PER_VIDEO
        video_peaks.sort(key=lambda x: x["peak_score"], reverse=True)
        chosen_peaks = []
        for p in video_peaks:
            if len(chosen_peaks) >= MAX_PER_VIDEO:
                break
            if any(windows_overlap(p["start_sec"], p["end_sec"], q["start_sec"], q["end_sec"]) for q in chosen_peaks):
                continue
            chosen_peaks.append(p)
        all_peak_candidates.extend(chosen_peaks)

        # Keep up to 2 non-overlapping controls per video
        chosen_ctrl = []
        for c in video_controls:
            if len(chosen_ctrl) >= 2:
                break
            if any(windows_overlap(c["start_sec"], c["end_sec"], q["start_sec"], q["end_sec"]) for q in chosen_peaks + chosen_ctrl):
                continue
            chosen_ctrl.append(c)
        all_control_candidates.extend(chosen_ctrl)

    # Select top 250 peaks across eras (prioritizing score, with slight era balance)
    all_peak_candidates.sort(key=lambda x: x["peak_score"], reverse=True)
    selected_peaks = all_peak_candidates[:TARGET_PEAKS]

    # Select 50 controls evenly across eras
    eras = sorted(df["era_code"].unique())
    per_era_ctrl = max(1, TARGET_CONTROLS // max(1, len(eras)))
    selected_controls = []
    used_ctrl_keys = set()
    for era in eras:
        era_ctrls = [c for c in all_control_candidates if c["era_code"] == era]
        for c in era_ctrls[:per_era_ctrl]:
            key = (c["video_id"], c["start_sec"])
            selected_controls.append(c)
            used_ctrl_keys.add(key)
    for c in all_control_candidates:
        if len(selected_controls) >= TARGET_CONTROLS:
            break
        key = (c["video_id"], c["start_sec"])
        if key not in used_ctrl_keys:
            selected_controls.append(c)
            used_ctrl_keys.add(key)

    combined = selected_peaks + selected_controls
    # If fewer than 300 total, fill with remaining peak candidates
    if len(combined) < (TARGET_PEAKS + TARGET_CONTROLS):
        used_keys = {(x["video_id"], x["start_sec"]) for x in combined}
        for p in all_peak_candidates:
            if len(combined) >= (TARGET_PEAKS + TARGET_CONTROLS):
                break
            key = (p["video_id"], p["start_sec"])
            if key not in used_keys:
                combined.append(p)
                used_keys.add(key)

    OUT_TSV.parent.mkdir(parents=True, exist_ok=True)
    rows_out = []
    for idx, item in enumerate(combined, 1):
        peak_id = f"P{idx:03d}"
        ts_start = max(0, int(item["start_sec"]) - 3)
        yt_ts_url = f"https://www.youtube.com/watch?v={item['youtube_id']}&t={ts_start}s"
        rows_out.append(
            {
                "peak_id": peak_id,
                "video_id": item["video_id"],
                "era_code": item["era_code"],
                "start_sec": item["start_sec"],
                "end_sec": item["end_sec"],
                "peak_score": item["peak_score"],
                "evidence_type": item["evidence_type"],
                "comment_cue": clean_dialogue_text(item["comment_cue"]),
                "sliced_dialogue": clean_dialogue_text(item["sliced_dialogue"]),
                "youtube_ts_url": yt_ts_url,
            }
        )

    out_df = pd.DataFrame(rows_out)
    out_df.to_csv(OUT_TSV, sep="\t", index=False, encoding="utf-8-sig")

    update_state(len(out_df), "completed" if len(out_df) >= 250 else "partial")

    print("=== Stage 1 Verification ===")
    print(f"Total extracted peaks: {len(out_df)} (peak candidates={len(selected_peaks)}, controls={len(selected_controls)})")
    print("Era distribution:", dict(Counter(out_df["era_code"])))
    print("Evidence types top 5:", Counter(out_df["evidence_type"]).most_common(5))
    print(f"Saved: {OUT_TSV}")


if __name__ == "__main__":
    main()
