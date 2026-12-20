#!/usr/bin/env python3
"""
로컬 PC(가정용 IP)에서 한국어 자막을 유튜브 속도 제한에 걸리지 않게 나눠서 안전하게 수집하는 스크립트.
- 이미 받은 raw_cache/captions/{video_id}.json 은 자동 건너뜀 (이어받기 지원)
- 요청 간 12~18초 랜덤 지연 + 1회 실행당 기본 15편 제한(--batch 15)
- IpBlocked/RequestBlocked 발생 시 추가 요청으로 차단을 연장하지 않고 즉시 중단·저장
"""

import argparse
import json
import random
import time
from pathlib import Path

import pandas as pd
from youtube_transcript_api import YouTubeTranscriptApi

ROOT = Path(__file__).resolve().parent.parent
CORPUS_CSV = ROOT / "final" / "00_Corpus_100.csv"
CAPTIONS_DIR = ROOT / "raw_cache" / "captions"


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
    parser = argparse.ArgumentParser()
    parser.add_argument("--batch", type=int, default=15, help="1회 실행당 최대 수집 편수 (기본 15편)")
    parser.add_argument("--min-sleep", type=float, default=12.0, help="최소 대기 시간(초)")
    parser.add_argument("--max-sleep", type=float, default=18.0, help="최대 대기 시간(초)")
    args = parser.parse_args()

    CAPTIONS_DIR.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(CORPUS_CSV)

    already_ok = 0
    fetched_now = 0
    blocked = False

    for idx, row in df.iterrows():
        vid = row["video_id"]
        yt_id = row["youtube_id"]
        out_path = CAPTIONS_DIR / f"{vid}.json"

        if out_path.exists():
            data = json.loads(out_path.read_text(encoding="utf-8"))
            if len(data) > 0:
                df.at[idx, "caption_rows"] = len(data)
                if str(df.at[idx, "caption_type"]).startswith(("pending", "ERR_")):
                    df.at[idx, "caption_type"] = "ko_cached"
                already_ok += 1
                continue

        if fetched_now >= args.batch:
            continue

        wait_s = random.uniform(args.min_sleep, args.max_sleep)
        print(f"  waiting {wait_s:.1f}s before {vid}...", flush=True)
        time.sleep(wait_s)

        try:
            ctype, rows = fetch_one(yt_id)
            out_path.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
            df.at[idx, "caption_type"] = ctype
            df.at[idx, "caption_rows"] = len(rows)
            fetched_now += 1
            print(f"[{vid}] OK {ctype} ({len(rows)} rows) | batch {fetched_now}/{args.batch} | {row['title'][:38]}", flush=True)
        except Exception as e:
            ename = type(e).__name__
            if ename in ("IpBlocked", "RequestBlocked"):
                print(f"[{vid}] STOPPED ({ename}): 유튜브 일시 속도 제한 감지. 30~60분 뒤 다시 실행하세요.", flush=True)
                blocked = True
                break
            df.at[idx, "caption_type"] = f"ERR_{ename}"
            df.at[idx, "caption_rows"] = 0
            print(f"[{vid}] SKIP {ename} | {row['title'][:38]}", flush=True)

    df.to_csv(CORPUS_CSV, index=False, encoding="utf-8-sig")
    total_ok = already_ok + fetched_now
    print(f"\nDone: total {total_ok} / {len(df)} saved (newly fetched={fetched_now}, blocked={blocked})")


if __name__ == "__main__":
    main()
