#!/usr/bin/env python3
"""
PC 무인 자동 자막 수집 + 자동 GitHub 푸시 러너
- 한 번만 실행해 두면 100편 완료될 때까지 알아서:
  1) 15편씩 12~18초 간격으로 안전 수집
  2) 매 배치 끝날 때마다 자동으로 git commit & push (origin HEAD:captions-pc)
  3) 속도 제한(IpBlocked)이나 배치 종료 시 자동으로 40분 대기 후 재개
  4) 미수집 남은 편수가 0이 되면 자동 종료
"""

import json
import random
import subprocess
import time
from pathlib import Path

import pandas as pd
from youtube_transcript_api import YouTubeTranscriptApi

ROOT = Path(__file__).resolve().parent.parent
CORPUS_CSV = ROOT / "final" / "00_Corpus_100.csv"
CAPTIONS_DIR = ROOT / "raw_cache" / "captions"

BATCH_SIZE = 15
MIN_SLEEP = 12.0
MAX_SLEEP = 18.0
COOLDOWN_MIN = 40  # minutes between batches or after IpBlocked


def run_git(args: list[str]):
    return subprocess.run(["git"] + args, cwd=str(ROOT), capture_output=True, text=True)


def setup_git_identity():
    run_git(["config", "user.name", "Jeffreryinko"])
    run_git(["config", "user.email", "hipssong1@gmail.com"])


def push_progress(saved_count: int):
    run_git(["add", "final/00_Corpus_100.csv", "raw_cache/captions"])
    r = run_git(["commit", "-m", f"Auto-sync {saved_count}/100 Korean captions from PC"])
    if r.returncode == 0:
        p = run_git(["push", "origin", "HEAD:captions-pc"])
        if p.returncode == 0:
            print(f"  [GIT] Pushed {saved_count}/100 to origin/captions-pc", flush=True)
        else:
            print(f"  [GIT] Push warning: {p.stderr.strip()[:160]}", flush=True)
    else:
        print("  [GIT] No new files to commit.", flush=True)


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
    setup_git_identity()

    # Push any already-saved captions first (e.g. initial 23)
    initial_saved = len(list(CAPTIONS_DIR.glob("T*.json")))
    if initial_saved > 0:
        print(f"[INIT] Found {initial_saved} already-saved captions. Pushing first...", flush=True)
        push_progress(initial_saved)

    round_num = 1
    while True:
        df = pd.read_csv(CORPUS_CSV)
        pending_indices = []
        saved_count = 0
        for idx, row in df.iterrows():
            vid = row["video_id"]
            out_path = CAPTIONS_DIR / f"{vid}.json"
            ctype = str(row.get("caption_type", ""))
            if out_path.exists() and len(json.loads(out_path.read_text(encoding="utf-8"))) > 0:
                saved_count += 1
            elif ctype.startswith("ERR_NoTranscript") or ctype.startswith("ERR_TranscriptsDisabled"):
                continue  # genuinely no Korean captions
            else:
                pending_indices.append(idx)

        print(f"\n=== Round {round_num} | saved={saved_count}/100 | pending={len(pending_indices)} ===", flush=True)
        if not pending_indices:
            print("ALL DONE! 100% processed.", flush=True)
            push_progress(saved_count)
            break

        fetched_now = 0
        blocked = False
        for idx in pending_indices[:BATCH_SIZE]:
            row = df.iloc[idx]
            vid = row["video_id"]
            yt_id = row["youtube_id"]
            wait_s = random.uniform(MIN_SLEEP, MAX_SLEEP)
            print(f"  waiting {wait_s:.1f}s -> {vid}...", flush=True)
            time.sleep(wait_s)
            try:
                ctype, rows = fetch_one(yt_id)
                (CAPTIONS_DIR / f"{vid}.json").write_text(
                    json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8"
                )
                df.at[idx, "caption_type"] = ctype
                df.at[idx, "caption_rows"] = len(rows)
                fetched_now += 1
                saved_count += 1
                print(f"  [{vid}] OK {ctype} ({len(rows)} rows) | total={saved_count}/100", flush=True)
            except Exception as e:
                ename = type(e).__name__
                if ename in ("IpBlocked", "RequestBlocked"):
                    print(f"  [{vid}] Rate-limited ({ename}). Cooling down {COOLDOWN_MIN} min...", flush=True)
                    blocked = True
                    break
                df.at[idx, "caption_type"] = f"ERR_{ename}"
                df.at[idx, "caption_rows"] = 0
                print(f"  [{vid}] SKIP {ename}", flush=True)

        df.to_csv(CORPUS_CSV, index=False, encoding="utf-8-sig")
        if fetched_now > 0:
            push_progress(saved_count)

        if len(pending_indices) <= BATCH_SIZE and not blocked:
            print("ALL DONE! Final push complete.", flush=True)
            break

        print(f"Sleeping {COOLDOWN_MIN} minutes before next batch (leave this window open)...", flush=True)
        time.sleep(COOLDOWN_MIN * 60)
        round_num += 1


if __name__ == "__main__":
    main()
