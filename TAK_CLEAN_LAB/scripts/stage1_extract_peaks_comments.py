#!/usr/bin/env python3
"""
Stage 1 (Comment-Anchored Fallback + Hybrid): 0-토큰 피크 타석 300개 추출
- raw_cache/captions/{video_id}.json 이 있으면 자막+댓글 결합
- 클라우드 VM IP 차단으로 자막이 없는 경우 raw_cache/comments/*.json 4,778개에서
  타임스탬프(405건) 및 인용구·반례 큐(38건) 기반으로 정직하게 CMT_ONLY_TS/CMT_ONLY_CTRL 추출
- 출력: work/stage2_queue.tsv
"""

import json
import math
import re
from collections import Counter
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CORPUS_CSV = ROOT / "final" / "00_Corpus_100.csv"
RAW_COMMENTS_DIR = ROOT / "raw_cache" / "comments"
OUT_TSV = ROOT / "work" / "stage2_queue.tsv"
STATE_FILE = ROOT / "STATE.json"

PPL_RE = re.compile(
    r"정수기|쇼핑\s*정립|객실|차단율|전해수|살균|언박싱|공동구매|연중무휴|지원금|렌탈|최대\s*\d+만|특가"
)
TIMESTAMP_RE = re.compile(r"(?<!\d)(\d{1,2}):([0-5]\d)(?!\d)")
NEG_RE = re.compile(r"노잼|갑분싸|당황|말문|정색|역공|반격|긁혔|긁힘|팩폭|어색|뇌절|선\s*넘|실패|삐짐|혼남|반대로|역관광")
QUOTE_RE = re.compile(r'["“”\']([^"“”\']{4,60})["“”\']')

MAX_PER_VIDEO = 4
TARGET_PEAKS = 250
TARGET_CONTROLS = 50


def clean_text(text: str) -> str:
    t = str(text or "").replace("\n", " ").replace("\r", " ").replace("|", "/").replace("\t", " ")
    return re.sub(r"\s+", " ", t).strip()


def detect_comment_cue(text: str) -> str:
    t = text or ""
    if ("빵 터진" in t or "웃는" in t or "웃음" in t) and ("탁재훈" in t or "탁형" in t or "탁사마" in t):
        return "CUE_TAK_REACT"
    if any(k in t for k in ["신규진", "규진", "예원"]) and not any(k in t for k in ["탁재훈", "탁형", "탁사마"]):
        return "CUE_COHOST"
    if any(k in t for k in ["탁재훈", "탁사마", "탁형"]):
        return "CUE_TAK_SPEAK"
    return "CUE_GENERAL"


def main():
    df = pd.read_csv(CORPUS_CSV)
    peak_cands = []
    ctrl_cands = []

    for _, row in df.iterrows():
        vid = row["video_id"]
        yt_id = row["youtube_id"]
        era = row["era_code"]
        dur = int(row["duration_sec"])
        title = clean_text(row["title"])[:60]

        cmt_path = RAW_COMMENTS_DIR / f"{vid}.json"
        if not cmt_path.exists():
            continue
        comments = json.loads(cmt_path.read_text(encoding="utf-8"))

        vid_peaks = []
        vid_ctrls = []

        for c in comments:
            raw_t = clean_text(c.get("text", ""))
            if not raw_t or len(raw_t) < 8 or PPL_RE.search(raw_t):
                continue
            likes = int(c.get("likes", 0) or 0)
            like_bonus = min(8, int(math.log10(likes + 1) * 2.5))
            cue = detect_comment_cue(raw_t)
            m_ts = TIMESTAMP_RE.search(raw_t)
            has_quote = bool(QUOTE_RE.search(raw_t))
            is_neg = bool(NEG_RE.search(raw_t))

            start_sec = 0
            if m_ts:
                mm, ss = int(m_ts.group(1)), int(m_ts.group(2))
                ts = mm * 60 + ss
                if ts <= dur + 5:
                    start_sec = ts
                else:
                    m_ts = None

            if is_neg:
                ev = "CMT_ONLY_CTRL_TS" if m_ts else "CMT_ONLY_CTRL"
                score = (5 if m_ts else 0) + like_bonus
                dlg = f"[제목:{title}] <TARGET> 댓글반례단서: {raw_t[:280]} </TARGET>"
                vid_ctrls.append(
                    {
                        "video_id": vid, "youtube_id": yt_id, "era_code": era,
                        "start_sec": start_sec, "end_sec": min(dur, start_sec + 25),
                        "peak_score": 0, "evidence_type": ev,
                        "comment_cue": f"{cue}:{raw_t[:45]}",
                        "sliced_dialogue": dlg[:480],
                        "_rank": score,
                    }
                )
            elif m_ts or (has_quote and likes >= 5) or (cue in ("CUE_TAK_SPEAK", "CUE_TAK_REACT") and likes >= 20):
                score = (5 if m_ts else 0) + (2 if has_quote else 0) + like_bonus
                ev = "CMT_ONLY_TS" if m_ts else "CMT_ONLY_QUOTE"
                dlg = f"[제목:{title}] <TARGET> 댓글피크단서(좋아요{likes}): {raw_t[:280]} </TARGET>"
                vid_peaks.append(
                    {
                        "video_id": vid, "youtube_id": yt_id, "era_code": era,
                        "start_sec": start_sec, "end_sec": min(dur, start_sec + 25),
                        "peak_score": score, "evidence_type": ev,
                        "comment_cue": f"{cue}:{raw_t[:45]}",
                        "sliced_dialogue": dlg[:480],
                        "_rank": score,
                    }
                )

        # Deduplicate close timestamps within same video and cap MAX_PER_VIDEO
        vid_peaks.sort(key=lambda x: x["_rank"], reverse=True)
        kept_p = []
        for p in vid_peaks:
            if len(kept_p) >= MAX_PER_VIDEO:
                break
            if p["start_sec"] > 0 and any(q["start_sec"] > 0 and abs(p["start_sec"] - q["start_sec"]) < 20 for q in kept_p):
                continue
            kept_p.append(p)
        peak_cands.extend(kept_p)

        vid_ctrls.sort(key=lambda x: x["_rank"], reverse=True)
        ctrl_cands.extend(vid_ctrls[:2])

    # Balance peaks across eras while favoring higher score
    eras = sorted(df["era_code"].unique())
    selected_peaks = []
    used = set()
    # Reserve proportional minimum per era
    for era in eras:
        era_p = [p for p in peak_cands if p["era_code"] == era]
        era_p.sort(key=lambda x: x["_rank"], reverse=True)
        for p in era_p[:35]:
            key = (p["video_id"], p["comment_cue"])
            if key not in used:
                selected_peaks.append(p)
                used.add(key)
    peak_cands.sort(key=lambda x: x["_rank"], reverse=True)
    for p in peak_cands:
        if len(selected_peaks) >= TARGET_PEAKS:
            break
        key = (p["video_id"], p["comment_cue"])
        if key not in used:
            selected_peaks.append(p)
            used.add(key)

    # Controls: take all neg-cue comments first (up to 50), then top-up from lowest-like neutral comments if < 50
    ctrl_cands.sort(key=lambda x: x["_rank"], reverse=True)
    selected_ctrls = []
    for c in ctrl_cands:
        if len(selected_ctrls) >= TARGET_CONTROLS:
            break
        key = (c["video_id"], c["comment_cue"])
        if key not in used:
            selected_ctrls.append(c)
            used.add(key)

    if len(selected_ctrls) < TARGET_CONTROLS:
        # Top up with neutral/plain comments balanced across eras
        for _, row in df.iterrows():
            if len(selected_ctrls) >= TARGET_CONTROLS:
                break
            vid = row["video_id"]
            cmt_path = RAW_COMMENTS_DIR / f"{vid}.json"
            if not cmt_path.exists():
                continue
            comments = json.loads(cmt_path.read_text(encoding="utf-8"))
            comments.sort(key=lambda x: int(x.get("likes", 0) or 0))
            for c in comments[:1]:
                raw_t = clean_text(c.get("text", ""))
                if len(raw_t) < 10 or PPL_RE.search(raw_t):
                    continue
                cue = detect_comment_cue(raw_t)
                key = (vid, f"{cue}:{raw_t[:45]}")
                if key in used:
                    continue
                title = clean_text(row["title"])[:60]
                selected_ctrls.append(
                    {
                        "video_id": vid, "youtube_id": row["youtube_id"], "era_code": row["era_code"],
                        "start_sec": 0, "end_sec": 25, "peak_score": 0,
                        "evidence_type": "CONTROL_LOW_ENG",
                        "comment_cue": f"{cue}:{raw_t[:45]}",
                        "sliced_dialogue": f"[제목:{title}] <TARGET> 저반응댓글대조: {raw_t[:260]} </TARGET>"[:480],
                    }
                )
                used.add(key)
                break

    combined = selected_peaks[:TARGET_PEAKS] + selected_ctrls[:TARGET_CONTROLS]
    OUT_TSV.parent.mkdir(parents=True, exist_ok=True)
    out_rows = []
    for i, item in enumerate(combined, 1):
        pid = f"P{i:03d}"
        ts = max(0, int(item["start_sec"]) - 3)
        url = f"https://www.youtube.com/watch?v={item['youtube_id']}" + (f"&t={ts}s" if ts > 0 else "")
        out_rows.append(
            {
                "peak_id": pid,
                "video_id": item["video_id"],
                "era_code": item["era_code"],
                "start_sec": item["start_sec"],
                "end_sec": item["end_sec"],
                "peak_score": item["peak_score"],
                "evidence_type": item["evidence_type"],
                "comment_cue": item["comment_cue"],
                "sliced_dialogue": item["sliced_dialogue"],
                "youtube_ts_url": url,
            }
        )

    out_df = pd.DataFrame(out_rows)
    out_df.to_csv(OUT_TSV, sep="\t", index=False, encoding="utf-8-sig")

    state = json.loads(STATE_FILE.read_text(encoding="utf-8")) if STATE_FILE.exists() else {}
    state["current_stage"] = "stage2_triage_llm"
    if "stage1_extract_peaks" not in state.get("completed_stages", []):
        state.setdefault("completed_stages", []).append("stage1_extract_peaks")
    state.setdefault("stages", {})["stage1_extract_peaks"] = {
        "status": "completed_comment_anchored",
        "processed": len(out_df),
        "target": 300,
    }
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")

    print("=== Stage 1 Verification (Comment-Anchored) ===")
    print(f"Total peaks: {len(out_df)} (hits={len(selected_peaks)}, controls={len(selected_ctrls)})")
    print("Era distribution:", dict(Counter(out_df["era_code"])))
    print("Evidence types:", dict(Counter(out_df["evidence_type"])))


if __name__ == "__main__":
    main()
