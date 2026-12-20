#!/usr/bin/env python3
"""
Stage 0: 5시대 층화 표본 100편 구축 및 공식 YouTube Data API v3 원문 수집
- LLM 토큰: 0
- 출력: final/00_Corpus_100.csv, raw_cache/comments/{video_id}.json, raw_cache/captions/{video_id}.json
"""

import json
import os
import re
import sys
import time
from collections import Counter
from pathlib import Path

import pandas as pd
import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
RAW_COMMENTS_DIR = ROOT / "raw_cache" / "comments"
RAW_CAPTIONS_DIR = ROOT / "raw_cache" / "captions"
FINAL_CSV = ROOT / "final" / "00_Corpus_100.csv"
STATE_FILE = ROOT / "STATE.json"
SEED_FILE = ROOT / "seed_urls.txt"
CANDIDATE_CACHE = ROOT / "raw_cache" / "search_candidates.json"

ERA_QUOTAS = {
    "E1_1994_2004": 12,
    "E2_2005_2012": 23,
    "E3_2016_2021": 20,
    "E4_2022_2026_TV": 20,
    "E5_2022_2026_WEB": 25,
}

ERA_QUERIES = {
    "E1_1994_2004": [
        "탁재훈 컨츄리꼬꼬 예능",
        "탁재훈 서세원쇼",
        "탁재훈 쟁반노래방",
        "컨츄리꼬꼬 1999 2000 2001 2002 예능",
        "탁재훈 해피투게더 2003 2004",
    ],
    "E2_2005_2012": [
        "탁재훈 상상플러스",
        "탁재훈 불후의 명곡",
        "탁재훈 천하무적 야구단",
        "탁재훈 뜨거운 형제들",
        "탁재훈 승승장구",
    ],
    "E3_2016_2021": [
        "탁재훈 음악의 신2",
        "탁재훈 라디오스타 2016",
        "탁재훈 아는 형님",
        "탁재훈 인생술집",
        "탁재훈 미운 우리 새끼 2018 2019 2020",
    ],
    "E4_2022_2026_TV": [
        "탁재훈 신발 벗고 돌싱포맨",
        "탁재훈 미운 우리 새끼 2023 2024",
        "탁재훈 짠당포",
        "탁재훈 돌싱포맨 레전드",
        "탁재훈 안싸우면 다행이야",
    ],
    "E5_2022_2026_WEB": [
        "노빠꾸탁재훈",
        "탁재훈 탁스패치",
        "노빠꾸탁재훈 압박면접",
        "탁재훈 웹예능 게스트",
        "탁재훈 짠한형",
    ],
}

COMPILATION_RE = re.compile(r"모음|zip|ZIP|몰아보기|총집편|콜렉습|습보따리")
MAX_PER_CHANNEL = 25
MIN_DURATION = 180
MAX_DURATION = 3600
MIN_COMMENTS = 10
TRANSCRIPT_SLEEP_SEC = 2.5

COLUMNS = [
    "video_id",
    "youtube_id",
    "era_code",
    "broadcast_year",
    "program_name",
    "channel",
    "title",
    "duration_sec",
    "views",
    "likes",
    "comments_fetched",
    "caption_type",
    "caption_rows",
    "video_url",
]


def parse_iso8601_duration(duration_str: str) -> int:
    m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", duration_str or "")
    if not m:
        return 0
    h = int(m.group(1) or 0)
    mi = int(m.group(2) or 0)
    s = int(m.group(3) or 0)
    return h * 3600 + mi * 60 + s


def extract_youtube_id(url_or_id: str) -> str:
    s = url_or_id.strip()
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", s):
        return s
    for pat in [r"v=([A-Za-z0-9_-]{11})", r"youtu\.be/([A-Za-z0-9_-]{11})", r"shorts/([A-Za-z0-9_-]{11})"]:
        m = re.search(pat, s)
        if m:
            return m.group(1)
    return ""


def infer_program_and_year(title: str, channel: str, published_at: str, era_code: str):
    t = title or ""
    ch = channel or ""
    programs = [
        ("노빠꾸탁재훈", ["노빠꾸", "탁스패치", "압박면접"]),
        ("신발 벗고 돌싱포맨", ["돌싱포맨"]),
        ("미운 우리 새끼", ["미우새", "미운 우리 새끼"]),
        ("짠당포", ["짠당포"]),
        ("짠한형", ["짠한형"]),
        ("음악의 신2", ["음악의 신"]),
        ("라디오스타", ["라디오스타", "라스"]),
        ("아는 형님", ["아는 형님", "아는형님", "아형"]),
        ("인생술집", ["인생술집"]),
        ("상상플러스", ["상상플러스", "상상 플러스"]),
        ("불후의 명곡", ["불후의 명곡", "불후의명곡"]),
        ("천하무적 야구단", ["천하무적"]),
        ("뜨거운 형제들", ["뜨거운 형제들", "뜨형"]),
        ("승승장구", ["승승장구"]),
        ("서세원쇼", ["서세원"]),
        ("쟁반노래방", ["쟁반노래방", "해피투게더"]),
        ("컨츄리꼬꼬", ["컨츄리꼬꼬"]),
    ]
    prog = "기타예능"
    for name, kws in programs:
        if any(k in t or k in ch for k in kws):
            prog = name
            break

    # Infer broadcast year from title if present (e.g. 2006, 050112, 160420)
    year = None
    m4 = re.search(r"\b(199\d|200\d|201\d|202[0-6])\b", t)
    if m4:
        year = int(m4.group(1))
    else:
        m6 = re.search(r"(?<!\d)(\d{2})(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])(?!\d)", t)
        if m6:
            yy = int(m6.group(1))
            year = (1900 + yy) if yy >= 90 else (2000 + yy)

    if year is None:
        if published_at and len(published_at) >= 4:
            pub_y = int(published_at[:4])
            # Clamp to era range if archive re-upload
            era_defaults = {
                "E1_1994_2004": 2001,
                "E2_2005_2012": 2007,
                "E3_2016_2021": 2018,
                "E4_2022_2026_TV": pub_y,
                "E5_2022_2026_WEB": pub_y,
            }
            year = era_defaults.get(era_code, pub_y)
        else:
            year = 2023

    return prog, year


def infer_era_from_metadata(title: str, channel: str, published_at: str) -> str:
    t = str(title or "")
    ch = str(channel or "")
    if any(k in t for k in ["서세원", "쟁반노래방", "컨츄리꼬꼬", "1998", "1999", "2000", "2001", "2002", "2003", "2004"]):
        return "E1_1994_2004"
    if any(k in t for k in ["상상플러스", "상상 플러스", "불후의 명곡", "천하무적", "뜨거운 형제들", "승승장구", "2005", "2006", "2007", "2008", "2009", "2010", "2011", "2012"]):
        return "E2_2005_2012"
    if any(k in t for k in ["음악의 신", "라디오스타", "아는 형님", "아는형님", "인생술집", "2016", "2017", "2018", "2019", "2020", "2021"]):
        return "E3_2016_2021"
    if "노빠꾸" in ch or any(k in t for k in ["노빠꾸", "탁스패치", "압박면접", "짠한형"]):
        return "E5_2022_2026_WEB"
    return "E4_2022_2026_TV"


def yt_api_get(endpoint: str, params: dict, api_key: str) -> dict:
    url = f"https://www.googleapis.com/youtube/v3/{endpoint}"
    headers = {"X-goog-api-key": api_key}
    resp = requests.get(url, params=params, headers=headers, timeout=20)
    if resp.status_code != 200:
        raise RuntimeError(f"YouTube API {endpoint} HTTP {resp.status_code}: {resp.text[:300]}")
    return resp.json()


def search_videos_for_era(era_code: str, api_key: str, max_per_query: int = 25) -> list[str]:
    yt_ids = []
    seen = set()
    for q in ERA_QUERIES[era_code]:
        data = yt_api_get(
            "search",
            {
                "part": "snippet",
                "q": q,
                "type": "video",
                "videoDuration": "medium",
                "maxResults": max_per_query,
                "relevanceLanguage": "ko",
                "regionCode": "KR",
            },
            api_key,
        )
        for item in data.get("items", []):
            vid = item.get("id", {}).get("videoId")
            if vid and vid not in seen:
                seen.add(vid)
                yt_ids.append(vid)
        # Also fetch long videos (20m+) for full episodes
        data_long = yt_api_get(
            "search",
            {
                "part": "snippet",
                "q": q,
                "type": "video",
                "videoDuration": "long",
                "maxResults": 15,
                "relevanceLanguage": "ko",
                "regionCode": "KR",
            },
            api_key,
        )
        for item in data_long.get("items", []):
            vid = item.get("id", {}).get("videoId")
            if vid and vid not in seen:
                seen.add(vid)
                yt_ids.append(vid)
    return yt_ids


def fetch_videos_metadata(yt_ids: list[str], api_key: str) -> dict[str, dict]:
    meta = {}
    for i in range(0, len(yt_ids), 50):
        batch = yt_ids[i : i + 50]
        data = yt_api_get(
            "videos",
            {
                "part": "snippet,contentDetails,statistics",
                "id": ",".join(batch),
            },
            api_key,
        )
        for item in data.get("items", []):
            vid = item["id"]
            sn = item.get("snippet", {})
            cd = item.get("contentDetails", {})
            st = item.get("statistics", {})
            meta[vid] = {
                "youtube_id": vid,
                "title": sn.get("title", ""),
                "channel": sn.get("channelTitle", ""),
                "published_at": sn.get("publishedAt", ""),
                "duration_sec": parse_iso8601_duration(cd.get("duration", "")),
                "views": int(st.get("viewCount", 0) or 0),
                "likes": int(st.get("likeCount", 0) or 0),
                "comment_count_est": int(st.get("commentCount", 0) or 0),
            }
    return meta


def fetch_top_comments(yt_id: str, api_key: str, max_results: int = 50) -> list[dict]:
    try:
        data = yt_api_get(
            "commentThreads",
            {
                "part": "snippet",
                "videoId": yt_id,
                "order": "relevance",
                "maxResults": max_results,
                "textFormat": "plainText",
            },
            api_key,
        )
    except RuntimeError:
        return []
    comments = []
    for item in data.get("items", []):
        top = item.get("snippet", {}).get("topLevelComment", {}).get("snippet", {})
        comments.append(
            {
                "author": top.get("authorDisplayName", ""),
                "text": top.get("textDisplay", ""),
                "likes": int(top.get("likeCount", 0) or 0),
                "published_at": top.get("publishedAt", ""),
            }
        )
    return comments


def fetch_ko_captions(yt_id: str) -> tuple[str, list[dict]]:
    """Fetch Korean captions (manual preferred, else auto). Supports youtube-transcript-api v0.x and v1.x."""
    from youtube_transcript_api import YouTubeTranscriptApi

    time.sleep(TRANSCRIPT_SLEEP_SEC)
    try:
        if hasattr(YouTubeTranscriptApi, "list_transcripts"):
            tlist = YouTubeTranscriptApi.list_transcripts(yt_id)
        else:
            api = YouTubeTranscriptApi()
            tlist = api.list(yt_id)

        caption_type = None
        transcript = None
        try:
            transcript = tlist.find_manually_created_transcript(["ko"])
            caption_type = "ko_manual"
        except Exception:
            try:
                transcript = tlist.find_generated_transcript(["ko"])
                caption_type = "ko_auto"
            except Exception:
                return "", []

        raw = transcript.fetch()
        rows = []
        for entry in raw:
            if isinstance(entry, dict):
                rows.append(
                    {
                        "start": round(float(entry.get("start", 0.0)), 2),
                        "duration": round(float(entry.get("duration", 0.0)), 2),
                        "text": str(entry.get("text", "")),
                    }
                )
            else:
                rows.append(
                    {
                        "start": round(float(getattr(entry, "start", 0.0)), 2),
                        "duration": round(float(getattr(entry, "duration", 0.0)), 2),
                        "text": str(getattr(entry, "text", "")),
                    }
                )
        return caption_type, rows
    except Exception:
        return "", []


def update_state(processed: int, status: str):
    if STATE_FILE.exists():
        state = json.loads(STATE_FILE.read_text(encoding="utf-8"))
    else:
        state = {}
    state["current_stage"] = "stage0_collect" if status != "completed" else "stage1_extract_peaks"
    if status == "completed" and "stage0_collect" not in state.get("completed_stages", []):
        state.setdefault("completed_stages", []).append("stage0_collect")
    state.setdefault("stages", {})["stage0_collect"] = {
        "status": status,
        "processed": processed,
        "target": 100,
    }
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def main():
    load_dotenv(ROOT / ".env")
    api_key = (os.environ.get("YT_DATA_API_KEY") or os.environ.get("YOUTUBE_API_KEY") or "").strip()
    if not api_key:
        print("ERROR: YT_DATA_API_KEY is not set in environment or .env", file=sys.stderr)
        sys.exit(1)

    RAW_COMMENTS_DIR.mkdir(parents=True, exist_ok=True)
    RAW_CAPTIONS_DIR.mkdir(parents=True, exist_ok=True)
    FINAL_CSV.parent.mkdir(parents=True, exist_ok=True)

    # Zombie loop circuit breaker
    if FINAL_CSV.exists():
        existing_df = pd.read_csv(FINAL_CSV)
        if len(existing_df) == 100:
            sys.exit(0)

    # Load or build candidate pool per era
    if CANDIDATE_CACHE.exists():
        candidates_by_era = json.loads(CANDIDATE_CACHE.read_text(encoding="utf-8"))
    else:
        candidates_by_era = {era: [] for era in ERA_QUOTAS}
        # 1) Seed URLs first if present
        if SEED_FILE.exists():
            seed_ids = [
                extract_youtube_id(line)
                for line in SEED_FILE.read_text(encoding="utf-8").splitlines()
                if line.strip() and not line.strip().startswith("#")
            ]
            seed_ids = [x for x in seed_ids if x]
            if seed_ids:
                seed_meta = fetch_videos_metadata(seed_ids, api_key)
                for vid, m in seed_meta.items():
                    era = infer_era_from_metadata(m["title"], m["channel"], m["published_at"])
                    candidates_by_era[era].append(vid)

        # 2) YouTube API v3 search per era
        for era in ERA_QUOTAS:
            found = search_videos_for_era(era, api_key)
            existing_set = set(candidates_by_era[era])
            for vid in found:
                if vid not in existing_set:
                    candidates_by_era[era].append(vid)
                    existing_set.add(vid)

        CANDIDATE_CACHE.write_text(json.dumps(candidates_by_era, ensure_ascii=False, indent=2), encoding="utf-8")

    # Fetch or load metadata for all unique candidate IDs in 50-ID batches
    all_ids = list({vid for vids in candidates_by_era.values() for vid in vids})
    meta_cache_path = ROOT / "raw_cache" / "candidates_meta.json"
    if meta_cache_path.exists():
        meta_map = json.loads(meta_cache_path.read_text(encoding="utf-8"))
        missing_ids = [v for v in all_ids if v not in meta_map]
        if missing_ids:
            meta_map.update(fetch_videos_metadata(missing_ids, api_key))
            meta_cache_path.write_text(json.dumps(meta_map, ensure_ascii=False), encoding="utf-8")
    else:
        meta_map = fetch_videos_metadata(all_ids, api_key)
        meta_cache_path.write_text(json.dumps(meta_map, ensure_ascii=False), encoding="utf-8")

    # Strict Tak + era relevance rules to prevent modern/unrelated videos from polluting E1/E2/E3
    TAK_ANY_RE = re.compile(r"탁재훈|탁사마|탁형|컨츄리꼬꼬|컨츄리\s*꼬꼬|노빠꾸|탁스패치|돌싱포맨|상상\s*플러스|상상플러스|뜨거운\s*형제들|천하무적\s*야구단|음악의\s*신")
    MUSIC_STAGE_RE = re.compile(r"\bLive\b|가요대전|데뷔\s*무대|뮤직뱅크|인기가요|음악중심|오\s*해피|Happy\s*Christmas|애련|M/V|\bMV\b", re.IGNORECASE)
    ERA_POS = {
        "E1_1994_2004": re.compile(r"컨츄리꼬꼬|컨츄리\s*꼬꼬|서세원|쟁반노래방|해피투게더|199[89]|200[0-4]"),
        "E2_2005_2012": re.compile(r"상상\s*플러스|상상플러스|불후의\s*명곡|천하무적|뜨거운\s*형제들|뜨형|승승장구|200[5-9]|201[0-2]"),
        "E3_2016_2021": re.compile(r"음악의\s*신|라디오스타|라스|아는\s*형님|아는형님|아형|인생술집|201[6-9]|202[01]"),
        "E4_2022_2026_TV": re.compile(r"돌싱포맨|미우새|미운\s*우리\s*새끼|짠당포|안싸우면|SBS"),
        "E5_2022_2026_WEB": re.compile(r"노빠꾸|탁스패치|압박면접|짠한형"),
    }
    ERA_NEG = {
        "E1_1994_2004": re.compile(r"노빠꾸|미우새|미운\s*우리\s*새끼|돌싱포맨|놀면\s*뭐하니|아는\s*형님|아형|짠당포|짠한형|불후의\s*명곡|음악의\s*신|라디오스타|201\d|202\d|\b2[0-6](?:0[1-9]|1[0-2])\d{2}\b"),
        "E2_2005_2012": re.compile(r"불후의\s*명곡2|노빠꾸|돌싱포맨|미우새|미운\s*우리\s*새끼|짠당포|짠한형|음악의\s*신|놀면\s*뭐하니|케이팝|Immortal\s*Songs\s*2|201[5-9]|202\d"),
        "E3_2016_2021": re.compile(r"노빠꾸|탁스패치|돌싱포맨|짠당포|짠한형|202[2-6]"),
        "E4_2022_2026_TV": re.compile(r"노빠꾸|탁스패치|압박면접|짠한형|컨츄리꼬꼬\s*199"),
        "E5_2022_2026_WEB": re.compile(r"서세원|쟁반노래방|상상\s*플러스|승승장구"),
    }

    def is_relevant_for_era(era_code: str, title: str, channel: str) -> bool:
        hay = f"{title} {channel}"
        if not TAK_ANY_RE.search(hay):
            return False
        if not ERA_POS[era_code].search(hay):
            return False
        if ERA_NEG[era_code].search(hay):
            return False
        if era_code == "E1_1994_2004" and MUSIC_STAGE_RE.search(title):
            return False
        # Require explicit 탁재훈/컨츄리꼬꼬 mention for E1/E2/E3 so non-Tak clips from same show are dropped
        if era_code in ("E1_1994_2004", "E2_2005_2012", "E3_2016_2021"):
            if not re.search(r"탁재훈|탁사마|탁형|컨츄리꼬꼬|컨츄리\s*꼬꼬|상상\s*플러스|상상플러스|음악의\s*신", hay):
                return False
        if era_code == "E2_2005_2012" and "불후의 명곡" in hay and not re.search(r"탁재훈|신정환", hay):
            return False
        return True

    comments_only = "--comments-only" in sys.argv
    selected_rows = []
    used_yt_ids = set()
    channel_counts = Counter()

    for era, quota in ERA_QUOTAS.items():
        era_selected = 0
        # First pass: strict no-compilation; second pass (E1 only): allow compilation if needed
        passes = [False, True] if era == "E1_1994_2004" else [False]
        for allow_comp in passes:
            if era_selected >= quota:
                break
            # Filter strictly to this era + Tak Jae-hoon relevance, sort by explicit 탁재훈 mention then views
            cands = [
                vid for vid in candidates_by_era.get(era, [])
                if vid in meta_map and is_relevant_for_era(era, meta_map[vid]["title"], meta_map[vid]["channel"])
            ]
            cands.sort(
                key=lambda v: (
                    1 if re.search(r"탁재훈|탁사마|탁형", meta_map[v]["title"]) else 0,
                    meta_map[v]["views"],
                ),
                reverse=True,
            )

            print(f"\n--- {era} (allow_comp={allow_comp}): {len(cands)} candidates ---", flush=True)
            for yt_id in cands:
                if era_selected >= quota:
                    break
                if yt_id in used_yt_ids:
                    continue
                m = meta_map[yt_id]
                title = m["title"]
                channel = m["channel"]
                dur = m["duration_sec"]

                # Hard filter 1: compilation check
                if not allow_comp and COMPILATION_RE.search(title):
                    continue
                # Hard filter 2: duration 180s ~ 3600s
                if dur < MIN_DURATION or dur > MAX_DURATION:
                    continue
                # Hard filter 3: single channel max 25
                if channel_counts[channel] >= MAX_PER_CHANNEL:
                    continue
                # Quick pre-check on estimated comments
                if m["comment_count_est"] < MIN_COMMENTS:
                    continue

                # Fetch comments (official API)
                comments = fetch_top_comments(yt_id, api_key, max_results=50)
                if len(comments) < MIN_COMMENTS:
                    print(f"  skip {yt_id} (cmt={len(comments)}) {title[:35]}", flush=True)
                    continue

                # Fetch KO captions (rate-limited) unless --comments-only
                if comments_only:
                    cap_type, cap_rows = "pending_local_fetch", []
                else:
                    cap_type, cap_rows = fetch_ko_captions(yt_id)
                    if not cap_type or len(cap_rows) < 10:
                        print(f"  skip {yt_id} (no_ko_cap) {title[:35]}", flush=True)
                        continue

                # Passed all filters! Assign video_id and cache permanently
                video_num = len(selected_rows) + 1
                video_id = f"T{video_num:03d}"
                (RAW_COMMENTS_DIR / f"{video_id}.json").write_text(
                    json.dumps(comments, ensure_ascii=False, indent=2), encoding="utf-8"
                )
                if not comments_only:
                    (RAW_CAPTIONS_DIR / f"{video_id}.json").write_text(
                        json.dumps(cap_rows, ensure_ascii=False, indent=2), encoding="utf-8"
                    )

                prog_name, b_year = infer_program_and_year(title, channel, m["published_at"], era)
                selected_rows.append(
                    {
                        "video_id": video_id,
                        "youtube_id": yt_id,
                        "era_code": era,
                        "broadcast_year": b_year,
                        "program_name": prog_name,
                        "channel": channel,
                        "title": title,
                        "duration_sec": dur,
                        "views": m["views"],
                        "likes": m["likes"],
                        "comments_fetched": len(comments),
                        "caption_type": cap_type,
                        "caption_rows": len(cap_rows),
                        "video_url": f"https://www.youtube.com/watch?v={yt_id}",
                    }
                )
                used_yt_ids.add(yt_id)
                channel_counts[channel] += 1
                era_selected += 1
                print(f"[{video_id}] {era} ({era_selected}/{quota}) | {channel} | {dur}s | cap={cap_type}({len(cap_rows)}) | cmt={len(comments)} | {title[:45]}", flush=True)

    df = pd.DataFrame(selected_rows, columns=COLUMNS)
    df.to_csv(FINAL_CSV, index=False, encoding="utf-8-sig")

    status = "completed" if len(df) == 100 else "partial"
    update_state(len(df), status)

    print("\n=== Stage 0 Verification ===")
    print(f"Total videos: {len(df)} / 100")
    print("Era distribution:")
    print(df["era_code"].value_counts().to_dict())
    print(f"Caption coverage: {(df['caption_rows'] > 0).sum()} / {len(df)}")
    print(f"Total comments cached: {int(df['comments_fetched'].sum())}")
    print(f"Max videos from single channel: {df['channel'].value_counts().max() if len(df) else 0}")


if __name__ == "__main__":
    main()
