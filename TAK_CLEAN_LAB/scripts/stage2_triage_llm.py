#!/usr/bin/env python3
"""
Stage 2: 20건 마이크로 배치 화자·유형 트리아지 (LLM 15회 호출 목표)
- 입력: work/stage2_queue.tsv
- 출력: final/Tab1_Peak_Triage_300.csv, work/token_ledger.csv
"""

import csv
import hashlib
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
QUEUE_TSV = ROOT / "work" / "stage2_queue.tsv"
OUT_CSV = ROOT / "final" / "Tab1_Peak_Triage_300.csv"
LEDGER_CSV = ROOT / "work" / "token_ledger.csv"
CACHE_DIR = ROOT / "raw_cache" / "stage2_batches"
STATE_FILE = ROOT / "STATE.json"

TOKEN_HARD_CAP = 150000
BATCH_SIZE = 20
MODEL_NAME = os.environ.get("TAK_GEMINI_MODEL", "gemini-flash-lite-latest")

SYSTEM_PROMPT = """역할: 한국 예능 대화 턴 분류기. 입력된 파이프(|) 구분 행들의 <TARGET> 대사와 comment_cue를 분석해 입력 행 수와 정확히 동일한 줄 수의 파이프(|) 구분 텍스트만 출력하라. 서론·해설·코드블록·JSON 절대 금지.
출력 규격: peak_id|speaker_role|trigger_code|frame_op|confidence_1to3|key_quote_25chars
허용 코드:
- speaker_role: TM(탁재훈 발화/시연 유머), TC(탁재훈 발화+상대 받아치기 공동생성), TR(타인 유머에 탁재훈이 웃음/반응만 함), OT(타인 단독 유머/일반대화), AD(잔여 광고/노래/판독불가)
- trigger_code: BOAST(자랑), ERROR(실수/말꼬임), ATTACK(공격/놀림), QUESTION(질문), CLAIM(주장), SELF_DISCLOSURE(약점/과거고백), RULE(방송규칙/진행), AWKWARD(정적/민망), MUNDANE(일상발화)
- frame_op: BREAK_PREMISE(전제해체), ELEVATE(과장부풀리기), DOWNGRADE(가치격하), REINTERPRET(단어/맥락재해석), LITERALIZE(추상의물리화), SWAP_TARGET(공격표적전환), SELF_MOCK(자기비하결합), NONE
규칙: 화자가 불분명하면 추측해 TM으로 넣지 말고 confidence_1to3을 1로 기록하라."""

VALID_SPEAKER = {"TM", "TC", "TR", "OT", "AD"}
VALID_TRIGGER = {"BOAST", "ERROR", "ATTACK", "QUESTION", "CLAIM", "SELF_DISCLOSURE", "RULE", "AWKWARD", "MUNDANE"}
VALID_FRAME = {"BREAK_PREMISE", "ELEVATE", "DOWNGRADE", "REINTERPRET", "LITERALIZE", "SWAP_TARGET", "SELF_MOCK", "NONE"}


def get_cumulative_tokens() -> int:
    if not LEDGER_CSV.exists():
        return 0
    total = 0
    with LEDGER_CSV.open("r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            try:
                total += int(row.get("total_tokens", 0) or 0)
            except ValueError:
                pass
    return total


def log_tokens(stage: str, batch_id: str, model: str, in_tok: int, out_tok: int, rows_processed: int):
    LEDGER_CSV.parent.mkdir(parents=True, exist_ok=True)
    exists = LEDGER_CSV.exists()
    with LEDGER_CSV.open("a", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        if not exists:
            w.writerow(["timestamp", "stage", "batch_id", "model", "prompt_tokens", "output_tokens", "total_tokens", "rows_processed"])
        w.writerow([
            time.strftime("%Y-%m-%d %H:%M:%S"),
            stage,
            batch_id,
            model,
            in_tok,
            out_tok,
            in_tok + out_tok,
            rows_processed,
        ])


def call_gemini(system_prompt: str, user_text: str, api_key: str, model: str) -> tuple[str, int, int]:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    headers = {
        "x-goog-api-key": api_key,
        "Content-Type": "application/json",
    }
    payload = {
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": user_text}]}],
        "generationConfig": {"temperature": 0.1, "maxOutputTokens": 2048},
    }
    for attempt in range(4):
        resp = requests.post(url, headers=headers, json=payload, timeout=60)
        if resp.status_code in (429, 503):
            time.sleep(10 * (attempt + 1))
            continue
        if resp.status_code != 200:
            raise RuntimeError(f"Gemini HTTP {resp.status_code}: {resp.text[:300]}")
        data = resp.json()
        text = (
            data.get("candidates", [{}])[0]
            .get("content", {})
            .get("parts", [{}])[0]
            .get("text", "")
        )
        usage = data.get("usageMetadata", {})
        in_tok = int(usage.get("promptTokenCount", 0) or 0)
        out_tok = int(usage.get("candidatesTokenCount", 0) or 0)
        return text.strip(), in_tok, out_tok
    raise RuntimeError("Gemini rate limited after 4 retries")


def parse_tsv_lines(raw_text: str, expected_ids: list[str]) -> dict[str, dict]:
    cleaned = raw_text.replace("```", "").strip()
    parsed = {}
    for line in cleaned.splitlines():
        line = line.strip()
        if not line or "|" not in line:
            continue
        parts = [p.strip() for p in line.split("|")]
        if len(parts) < 6:
            continue
        pid = parts[0]
        if pid not in expected_ids:
            continue
        spk = parts[1] if parts[1] in VALID_SPEAKER else "OT"
        trg = parts[2] if parts[2] in VALID_TRIGGER else "MUNDANE"
        frm = parts[3] if parts[3] in VALID_FRAME else "NONE"
        try:
            conf = max(1, min(3, int(re.sub(r"[^0-9]", "", parts[4]) or "1")))
        except ValueError:
            conf = 1
        quote = "|".join(parts[5:])[:40]
        parsed[pid] = {
            "speaker_role": spk,
            "trigger_code": trg,
            "frame_op": frm,
            "confidence_1to3": conf,
            "key_quote": quote,
        }
    return parsed


def update_state(processed: int, status: str):
    state = json.loads(STATE_FILE.read_text(encoding="utf-8")) if STATE_FILE.exists() else {}
    cum_tok = get_cumulative_tokens()
    state["cumulative_llm_tokens"] = cum_tok
    state["current_stage"] = "stage2_triage_llm" if status != "completed" else "stage3_build_reviewer"
    if status == "completed" and "stage2_triage_llm" not in state.get("completed_stages", []):
        state.setdefault("completed_stages", []).append("stage2_triage_llm")
    state.setdefault("stages", {})["stage2_triage_llm"] = {
        "status": status,
        "processed": processed,
        "target": 300,
    }
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def main():
    load_dotenv(ROOT / ".env")
    api_key = (os.environ.get("GEMINI_RAW_API_KEY") or os.environ.get("GEMINI_API_KEY") or "").strip()
    if not api_key:
        print("ERROR: GEMINI_RAW_API_KEY is not set.", file=sys.stderr)
        sys.exit(1)

    if not QUEUE_TSV.exists():
        print("ERROR: work/stage2_queue.tsv not found.", file=sys.stderr)
        sys.exit(1)

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)

    df_q = pd.read_csv(QUEUE_TSV, sep="\t")
    if len(df_q) == 0:
        print("ERROR: stage2_queue.tsv is empty.", file=sys.stderr)
        sys.exit(1)

    results_map = {}
    # Load existing cached results
    for cache_file in sorted(CACHE_DIR.glob("*.json")):
        data = json.loads(cache_file.read_text(encoding="utf-8"))
        results_map.update(data)

    pending_df = df_q[~df_q["peak_id"].isin(results_map.keys())].copy()
    if len(pending_df) == 0 and OUT_CSV.exists():
        # Zombie loop circuit breaker
        sys.exit(0)

    delta_processed = 0
    rows_list = pending_df.to_dict("records")
    for b_idx in range(0, len(rows_list), BATCH_SIZE):
        cum_tok = get_cumulative_tokens()
        if cum_tok >= TOKEN_HARD_CAP:
            print(f"HARD CAP REACHED: {cum_tok} >= {TOKEN_HARD_CAP}. Stopping.", file=sys.stderr)
            break

        batch = rows_list[b_idx : b_idx + BATCH_SIZE]
        batch_ids = [r["peak_id"] for r in batch]
        batch_hash = hashlib.md5(",".join(batch_ids).encode("utf-8")).hexdigest()[:8]
        batch_id = f"S2_{batch_hash}"

        lines = ["peak_id|era_code|evidence_type|comment_cue|sliced_dialogue"]
        for r in batch:
            dlg = str(r["sliced_dialogue"]).replace("|", "/").replace("\n", " ")
            cue = str(r["comment_cue"]).replace("|", "/").replace("\n", " ")
            lines.append(f"{r['peak_id']}|{r['era_code']}|{r['evidence_type']}|{cue}|{dlg}")
        user_text = "\n".join(lines)

        raw_out, in_tok, out_tok = call_gemini(SYSTEM_PROMPT, user_text, api_key, MODEL_NAME)
        log_tokens("stage2_triage", batch_id, MODEL_NAME, in_tok, out_tok, len(batch))
        parsed = parse_tsv_lines(raw_out, batch_ids)

        # Fill any missing rows safely without guessing TM
        for pid in batch_ids:
            if pid not in parsed:
                parsed[pid] = {
                    "speaker_role": "OT",
                    "trigger_code": "MUNDANE",
                    "frame_op": "NONE",
                    "confidence_1to3": 1,
                    "key_quote": "PARSE_FALLBACK",
                }

        (CACHE_DIR / f"{batch_id}.json").write_text(json.dumps(parsed, ensure_ascii=False, indent=2), encoding="utf-8")
        results_map.update(parsed)
        delta_processed += len(batch)
        print(f"[{batch_id}] {len(batch)} rows | tok={in_tok}+{out_tok}={in_tok+out_tok} | cum={get_cumulative_tokens()}", flush=True)
        time.sleep(1.0)

    # Merge into final/Tab1_Peak_Triage_300.csv
    final_rows = []
    for _, r in df_q.iterrows():
        pid = r["peak_id"]
        res = results_map.get(pid, {})
        final_rows.append(
            {
                "peak_id": pid,
                "video_id": r["video_id"],
                "era_code": r["era_code"],
                "start_sec": r["start_sec"],
                "end_sec": r["end_sec"],
                "peak_score": r["peak_score"],
                "evidence_type": r["evidence_type"],
                "comment_cue": r["comment_cue"],
                "speaker_role": res.get("speaker_role", "OT"),
                "trigger_code": res.get("trigger_code", "MUNDANE"),
                "frame_op": res.get("frame_op", "NONE"),
                "confidence_1to3": res.get("confidence_1to3", 1),
                "key_quote": res.get("key_quote", ""),
                "sliced_dialogue": r["sliced_dialogue"],
                "verify_level": "L0_LLM_TRIAGE",
                "youtube_ts_url": r["youtube_ts_url"],
            }
        )

    out_cols = [
        "peak_id", "video_id", "era_code", "start_sec", "end_sec", "peak_score",
        "evidence_type", "comment_cue", "speaker_role", "trigger_code", "frame_op",
        "confidence_1to3", "key_quote", "sliced_dialogue", "verify_level", "youtube_ts_url",
    ]
    out_df = pd.DataFrame(final_rows, columns=out_cols)
    out_df.to_csv(OUT_CSV, index=False, encoding="utf-8-sig")

    status = "completed" if len(results_map) >= len(df_q) else "partial"
    update_state(len(results_map), status)

    print("\n=== Stage 2 Verification ===")
    print(f"Total triaged: {len(out_df)} (delta={delta_processed})")
    print("Speaker role counts:", dict(Counter(out_df["speaker_role"])))
    print(f"Cumulative LLM tokens: {get_cumulative_tokens():,} / {TOKEN_HARD_CAP:,}")


if __name__ == "__main__":
    main()
