#!/usr/bin/env python3
"""
로컬 PC(가정용 IP)에서 한국어 자막 100편을 안전하게 받아 raw_cache/captions/에 저장하는 스크립트.
실행:
  pip install pandas youtube-transcript-api
  python fetch_captions_local.py
완료 후 raw_cache/captions/ 폴더와 업데이트된 final/00_Corpus_100.csv를 업로드하면 Stage 1~5를 즉시 실행할 수 있습니다.
"""

import json
import time
from pathlib import Path

import pandas as pd
from youtube_transcript_api import YouTubeTranscriptApi

ROOT = Path(__file__).resolve().parent.parent
CORPUS_CSV = ROOT / "final" / "00_Corpus_100.csv"
CAPTIONS_DIR = ROOT / "raw_cache" / "captions"
SLEEP_SEC = 2.5


def fetch_one(yt_id: str) -> tuple[str, list[dict]]:
    if hasattr(YouTubeTranscriptApi, "list_transcripts"):
        tlist = YouTubeTranscriptApi.list_transcripts(yt_id)
    else:
        tlist = YouTubeTranscriptApi().list(yt_id)

    try:
        tr = tlist.find_manually_created_transcript(["ko"])
        ctype = "ko_manual"
    except Exception:
        tr = tlist.find_generated_transcript(["ko"])
        ctype = "ko_auto"

    rows = []
    for entry in tr.fetch():
        if isinstance(entry, dict):
            rows.append({
                "start": round(float(entry.get("start", 0.0)), 2),
                "duration": round(float(entry.get("duration", 0.0)), 2),
                "text": str(entry.get("text", "")),
            })
        else:
            rows.append({
                "start": round(float(getattr(entry, "start", 0.0)), 2),
                "duration": round(float(getattr(entry, "duration", 0.0)), 2),
                "text": str(getattr(entry, "text", "")),
            })
    return ctype, rows


def main():
    CAPTIONS_DIR.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(CORPUS_CSV)
    ok = 0
    for idx, row in df.iterrows():
        vid = row["video_id"]
        yt_id = row["youtube_id"]
        out_path = CAPTIONS_DIR / f"{vid}.json"
        if out_path.exists():
            data = json.loads(out_path.read_text(encoding="utf-8"))
            if len(data) > 0:
                df.at[idx, "caption_rows"] = len(data)
                if df.at[idx, "caption_type"] == "pending_local_fetch":
                    df.at[idx, "caption_type"] = "ko_cached"
                ok += 1
                continue

        time.sleep(SLEEP_SEC)
        try:
            ctype, rows = fetch_one(yt_id)
            out_path.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
            df.at[idx, "caption_type"] = ctype
            df.at[idx, "caption_rows"] = len(rows)
            ok += 1
            print(f"[{vid}] OK {ctype} ({len(rows)} rows) | {row['title'][:40]}")
        except Exception as e:
            df.at[idx, "caption_type"] = f"ERR_{type(e).__name__}"
            df.at[idx, "caption_rows"] = 0
            print(f"[{vid}] SKIP {type(e).__name__} | {row['title'][:40]}")

    df.to_csv(CORPUS_CSV, index=False, encoding="utf-8-sig")
    print(f"\nDone: {ok} / {len(df)} captions saved to {CAPTIONS_DIR}")


if __name__ == "__main__":
    main()
