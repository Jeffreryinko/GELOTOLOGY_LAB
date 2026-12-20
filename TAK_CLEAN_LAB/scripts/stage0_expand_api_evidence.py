#!/usr/bin/env python3
"""
Stage 0-Expand: 공식 YouTube Data API v3로 100편의 전체 설명(챕터 타임스탬프) + 상위 댓글 최대 300개씩 추가 확보
- LLM 토큰: 0
- YouTube API 쿼터: 약 250~300 유닛 (무료 일일 한도 10,000 중 극소량)
- 출력: raw_cache/descriptions/{video_id}.txt, raw_cache/comments/{video_id}.json, final/00_Corpus_100.csv 갱신
"""

import json
import os
import re
import sys
from pathlib import Path

import pandas as pd
import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
CORPUS_CSV = ROOT / "final" / "00_Corpus_100.csv"
RAW_COMMENTS_DIR = ROOT / "raw_cache" / "comments"
RAW_DESC_DIR = ROOT / "raw_cache" / "descriptions"

MAX_PAGES = 3  # 3 * 100 = up to 300 top relevance comments per video
TS_RE = re.compile(r"(?<!\d)(\d{1,2}):([0-5]\d)(?!\d)")


def yt_get(endpoint: str, params: dict, api_key: str) -> dict:
    r = requests.get(
        f"https://www.googleapis.com/youtube/v3/{endpoint}",
        params=params,
        headers={"X-goog-api-key": api_key},
        timeout=20,
    )
    if r.status_code != 200:
        raise RuntimeError(f"YT API {endpoint} HTTP {r.status_code}: {r.text[:250]}")
    return r.json()


def fetch_comments_deep(yt_id: str, api_key: str) -> list[dict]:
    out = []
    token = None
    for _ in range(MAX_PAGES):
        params = {
            "part": "snippet",
            "videoId": yt_id,
            "order": "relevance",
            "maxResults": 100,
            "textFormat": "plainText",
        }
        if token:
            params["pageToken"] = token
        try:
            data = yt_get("commentThreads", params, api_key)
        except RuntimeError:
            break
        for it in data.get("items", []):
            top = it.get("snippet", {}).get("topLevelComment", {}).get("snippet", {})
            out.append({
                "author": top.get("authorDisplayName", ""),
                "text": top.get("textDisplay", ""),
                "likes": int(top.get("likeCount", 0) or 0),
                "published_at": top.get("publishedAt", ""),
            })
        token = data.get("nextPageToken")
        if not token:
            break
    return out


def main():
    load_dotenv(ROOT / ".env")
    api_key = (os.environ.get("YT_DATA_API_KEY") or os.environ.get("YOUTUBE_API_KEY") or "").strip()
    if not api_key:
        print("ERROR: YT_DATA_API_KEY missing", file=sys.stderr)
        sys.exit(1)

    RAW_COMMENTS_DIR.mkdir(parents=True, exist_ok=True)
    RAW_DESC_DIR.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(CORPUS_CSV)

    # 1) Fetch full descriptions (chapters/timestamps) in 2 API calls
    yt_to_vid = dict(zip(df["youtube_id"], df["video_id"]))
    all_ids = df["youtube_id"].tolist()
    desc_ts_vids = 0
    for i in range(0, len(all_ids), 50):
        data = yt_get("videos", {"part": "snippet", "id": ",".join(all_ids[i : i + 50])}, api_key)
        for it in data.get("items", []):
            vid = yt_to_vid.get(it["id"])
            if not vid:
                continue
            desc = it.get("snippet", {}).get("description", "") or ""
            (RAW_DESC_DIR / f"{vid}.txt").write_text(desc, encoding="utf-8")
            if TS_RE.search(desc):
                desc_ts_vids += 1

    # 2) Expand comments up to 300/video
    total_cmts = 0
    total_ts_cmts = 0
    for idx, row in df.iterrows():
        vid = row["video_id"]
        yt_id = row["youtube_id"]
        cmts = fetch_comments_deep(yt_id, api_key)
        if cmts:
            (RAW_COMMENTS_DIR / f"{vid}.json").write_text(
                json.dumps(cmts, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            df.at[idx, "comments_fetched"] = len(cmts)
        else:
            existing = RAW_COMMENTS_DIR / f"{vid}.json"
            cmts = json.loads(existing.read_text(encoding="utf-8")) if existing.exists() else []
        total_cmts += len(cmts)
        total_ts_cmts += sum(1 for c in cmts if TS_RE.search(c.get("text", "")))
        if (idx + 1) % 20 == 0 or idx == len(df) - 1:
            print(f"[{idx+1}/100] cum_comments={total_cmts:,} | ts_comments={total_ts_cmts:,}", flush=True)

    df.to_csv(CORPUS_CSV, index=False, encoding="utf-8-sig")
    print("\n=== Stage 0-Expand Complete ===")
    print(f"Total comments cached: {total_cmts:,} (was ~4,778)")
    print(f"Timestamped comments: {total_ts_cmts:,}")
    print(f"Videos with chapter timestamps in description: {desc_ts_vids} / 100")


if __name__ == "__main__":
    main()
