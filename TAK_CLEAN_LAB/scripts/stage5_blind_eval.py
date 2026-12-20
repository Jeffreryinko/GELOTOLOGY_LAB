#!/usr/bin/env python3
"""
Stage 5: 홀드아웃 20건 블라인드 대사 예측 및 비교군 검증 (LLM 4회 호출 목표)
- 입력: final/Tab2_Tak_Autopsy_100.csv, final/Tab1_Peak_Triage_300.csv
- 출력: final/Tab3_Blind_Prediction_20.csv
"""

import csv
import hashlib
import json
import os
import sys
import time
from collections import Counter
from pathlib import Path

import pandas as pd
import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
TAB2_CSV = ROOT / "final" / "Tab2_Tak_Autopsy_100.csv"
TAB1_CSV = ROOT / "final" / "Tab1_Peak_Triage_300.csv"
OUT_CSV = ROOT / "final" / "Tab3_Blind_Prediction_20.csv"
LEDGER_CSV = ROOT / "work" / "token_ledger.csv"
CACHE_DIR = ROOT / "raw_cache" / "stage5_batches"
STATE_FILE = ROOT / "STATE.json"

TOKEN_HARD_CAP = 150000
BATCH_SIZE = 5
MODEL_NAME = os.environ.get("TAK_GEMINI_MODEL", "gemini-flash-lite-latest")

OUT_COLS = [
    "peak_id", "era_code", "masked_context", "pred_normal_person",
    "pred_standard_mc", "pred_tak_model", "actual_tak_line",
    "frame_op_match", "buffer_match", "hit_score_0to2", "failure_analysis",
]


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
        w.writerow([time.strftime("%Y-%m-%d %H:%M:%S"), stage, batch_id, model, in_tok, out_tok, in_tok + out_tok, rows_processed])


def call_gemini(system_prompt: str, user_text: str, api_key: str, model: str) -> tuple[str, int, int]:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    headers = {"x-goog-api-key": api_key, "Content-Type": "application/json"}
    payload = {
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": user_text}]}],
        "generationConfig": {"temperature": 0.25, "maxOutputTokens": 2048},
    }
    for attempt in range(4):
        resp = requests.post(url, headers=headers, json=payload, timeout=60)
        if resp.status_code in (429, 503):
            time.sleep(10 * (attempt + 1))
            continue
        if resp.status_code != 200:
            raise RuntimeError(f"Gemini HTTP {resp.status_code}: {resp.text[:300]}")
        data = resp.json()
        text = data.get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text", "")
        usage = data.get("usageMetadata", {})
        return text.strip(), int(usage.get("promptTokenCount", 0) or 0), int(usage.get("candidatesTokenCount", 0) or 0)
    raise RuntimeError("Gemini rate limited after 4 retries")


def main():
    load_dotenv(ROOT / ".env")
    api_key = (os.environ.get("GEMINI_RAW_API_KEY") or os.environ.get("GEMINI_API_KEY") or "").strip()
    if not api_key:
        print("ERROR: GEMINI_RAW_API_KEY is not set.", file=sys.stderr)
        sys.exit(1)

    df2 = pd.read_csv(TAB2_CSV)
    df1 = pd.read_csv(TAB1_CSV)[["peak_id", "trigger_code"]]
    df = df2.merge(df1, on="peak_id", how="left")

    # Holdout 20: 4 per era (prefer HIT_SOLO/HIT_COGEN for fair reply prediction)
    eras = sorted(df["era_code"].unique())
    holdout_ids = []
    for era in eras:
        sub = df[df["era_code"] == era]
        hits = sub[sub["outcome_type"].isin(["HIT_SOLO", "HIT_COGEN"])]
        pick = hits.head(4) if len(hits) >= 4 else sub.head(4)
        holdout_ids.extend(pick["peak_id"].tolist())
    holdout_ids = holdout_ids[:20]
    if len(holdout_ids) < 20:
        for pid in df["peak_id"].tolist():
            if len(holdout_ids) >= 20:
                break
            if pid not in holdout_ids:
                holdout_ids.append(pid)

    df_holdout = df[df["peak_id"].isin(holdout_ids)].copy()
    df_train = df[~df["peak_id"].isin(holdout_ids)].copy()

    # Build train transition priors (top frame_op & risk_buffer_code per trigger_code)
    train_hits = df_train[df_train["outcome_type"].isin(["HIT_SOLO", "HIT_COGEN"])]
    global_top_op = train_hits["frame_op"].value_counts().head(2).index.tolist() if len(train_hits) else ["BREAK_PREMISE"]
    global_top_buf = train_hits["risk_buffer_code"].value_counts().head(2).index.tolist() if len(train_hits) else ["SELF_HIT"]
    priors = {}
    for trg, grp in train_hits.groupby("trigger_code"):
        top_op = grp["frame_op"].value_counts().index[0] if len(grp) else global_top_op[0]
        top_buf = grp["risk_buffer_code"].value_counts().index[0] if len(grp) else global_top_buf[0]
        priors[str(trg)] = f"op={top_op},buf={top_buf}"
    priors_summary = "; ".join(f"{k}({v})" for k, v in priors.items()) or f"default(op={global_top_op[0]},buf={global_top_buf[0]})"

    system_prompt = f"""역할: 한국 예능 3페르소나 블라인드 대사 예측기.
80건 학습 분포 상위 전이 규칙: {priors_summary}
입력된 각 행의 masked_context를 보고, [MASK] 자리에 들어갈 직후 1문장 응답 3종과 예측된 frame_op, risk_buffer_code를 파이프(|) 구분 1줄로 출력하라. 서론·JSON 금지.
출력 규격: peak_id|pred_normal_person|pred_standard_mc|pred_tak_model|pred_frame_op|pred_risk_buffer_code"""

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    preds_map = {}
    for cf in sorted(CACHE_DIR.glob("*.json")):
        preds_map.update(json.loads(cf.read_text(encoding="utf-8")))

    pending = df_holdout[~df_holdout["peak_id"].isin(preds_map.keys())].copy()
    records = pending.to_dict("records")
    for i in range(0, len(records), BATCH_SIZE):
        if get_cumulative_tokens() >= TOKEN_HARD_CAP:
            print("HARD CAP REACHED. Stopping.", file=sys.stderr)
            break
        batch = records[i : i + BATCH_SIZE]
        bids = [r["peak_id"] for r in batch]
        bid = f"S5_{hashlib.md5(','.join(bids).encode()).hexdigest()[:8]}"

        lines = ["peak_id|era_code|trigger_code|masked_context"]
        for r in batch:
            ctx = f"상대발화: {r['opponent_line']} (의도: {r['opponent_intent']}) -> 탁재훈 응답: [MASK]".replace("|", "/")
            lines.append(f"{r['peak_id']}|{r['era_code']}|{r['trigger_code']}|{ctx}")

        raw_out, in_tok, out_tok = call_gemini(system_prompt, "\n".join(lines), api_key, MODEL_NAME)
        log_tokens("stage5_blind_eval", bid, MODEL_NAME, in_tok, out_tok, len(batch))

        parsed = {}
        for line in raw_out.replace("```", "").splitlines():
            line = line.strip()
            if not line or "|" not in line:
                continue
            parts = [p.strip() for p in line.split("|")]
            if len(parts) < 6 or parts[0] not in bids:
                continue
            parsed[parts[0]] = {
                "pred_normal_person": parts[1],
                "pred_standard_mc": parts[2],
                "pred_tak_model": parts[3],
                "pred_frame_op": parts[4],
                "pred_risk_buffer_code": parts[5],
            }
        for pid in bids:
            if pid not in parsed:
                parsed[pid] = {
                    "pred_normal_person": "UNPARSED",
                    "pred_standard_mc": "UNPARSED",
                    "pred_tak_model": "UNPARSED",
                    "pred_frame_op": "NONE",
                    "pred_risk_buffer_code": "NONE",
                }
        (CACHE_DIR / f"{bid}.json").write_text(json.dumps(parsed, ensure_ascii=False, indent=2), encoding="utf-8")
        preds_map.update(parsed)
        print(f"[{bid}] {len(batch)} rows | tok={in_tok}+{out_tok}={in_tok+out_tok} | cum={get_cumulative_tokens()}", flush=True)

    out_rows = []
    for _, r in df_holdout.iterrows():
        pid = r["peak_id"]
        p = preds_map.get(pid, {})
        op_match = 1 if str(p.get("pred_frame_op", "")).strip() == str(r["frame_op"]).strip() else 0
        buf_match = 1 if str(p.get("pred_risk_buffer_code", "")).strip() == str(r["risk_buffer_code"]).strip() else 0
        score = op_match + buf_match
        fail_note = "완벽적중" if score == 2 else f"op:{p.get('pred_frame_op')}!={r['frame_op']}" if not op_match else f"buf:{p.get('pred_risk_buffer_code')}!={r['risk_buffer_code']}"
        if score == 0:
            fail_note = f"op:{p.get('pred_frame_op')}!={r['frame_op']}; buf:{p.get('pred_risk_buffer_code')}!={r['risk_buffer_code']}"

        ctx = f"상대발화: {r['opponent_line']} (의도: {r['opponent_intent']}) -> [MASK]"
        out_rows.append(
            {
                "peak_id": pid,
                "era_code": r["era_code"],
                "masked_context": ctx,
                "pred_normal_person": p.get("pred_normal_person", ""),
                "pred_standard_mc": p.get("pred_standard_mc", ""),
                "pred_tak_model": p.get("pred_tak_model", ""),
                "actual_tak_line": r["tak_actual_line"],
                "frame_op_match": op_match,
                "buffer_match": buf_match,
                "hit_score_0to2": score,
                "failure_analysis": fail_note,
            }
        )

    out_df = pd.DataFrame(out_rows, columns=OUT_COLS)
    out_df.to_csv(OUT_CSV, index=False, encoding="utf-8-sig")

    state = json.loads(STATE_FILE.read_text(encoding="utf-8")) if STATE_FILE.exists() else {}
    state["cumulative_llm_tokens"] = get_cumulative_tokens()
    state["current_stage"] = "completed"
    if "stage5_blind_eval" not in state.get("completed_stages", []):
        state.setdefault("completed_stages", []).append("stage5_blind_eval")
    state.setdefault("stages", {})["stage5_blind_eval"] = {
        "status": "completed",
        "processed": len(out_df),
        "target": 20,
    }
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n=== Stage 5 Verification ===")
    print(f"Holdout count: {len(out_df)}")
    print(f"Avg score (0-2): {out_df['hit_score_0to2'].mean():.2f}")
    print(f"frame_op acc: {out_df['frame_op_match'].mean()*100:.1f}% | buffer acc: {out_df['buffer_match'].mean()*100:.1f}%")
    print(f"Cumulative tokens: {get_cumulative_tokens():,} / {TOKEN_HARD_CAP:,}")


if __name__ == "__main__":
    main()
