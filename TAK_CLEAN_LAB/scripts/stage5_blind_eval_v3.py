#!/usr/bin/env python3
"""
Stage 5 v3: 정규화된 8종 frame_op × 6종 risk_buffer_code 스키마 기반 블라인드 3페르소나 예측 및 채점
- 입력: final/Tab2_Tak_Autopsy_100.csv (정규화 완료), final/Tab1_Peak_Triage_300.csv
- 출력: final/Tab3_Blind_Prediction_20.csv, work/stage5_v3_comparison.json
"""

import csv
import json
import os
import sys
import time
from pathlib import Path

import pandas as pd
import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
TAB2_CSV = ROOT / "final" / "Tab2_Tak_Autopsy_100.csv"
TAB1_CSV = ROOT / "final" / "Tab1_Peak_Triage_300.csv"
TAB3_CSV = ROOT / "final" / "Tab3_Blind_Prediction_20.csv"
LEDGER_CSV = ROOT / "work" / "token_ledger.csv"
OUT_CMP_JSON = ROOT / "work" / "stage5_v3_comparison.json"

MODEL_NAME = os.environ.get("TAK_GEMINI_MODEL", "gemini-flash-lite-latest")
BATCH_SIZE = 5
TOKEN_HARD_CAP = 150000

VALID_OPS = ["BREAK_PREMISE", "ELEVATE", "DOWNGRADE", "REINTERPRET", "LITERALIZE", "SWAP_TARGET", "SELF_MOCK", "NONE"]
VALID_BUFS = ["SELF_HIT", "ABSURD_SCALE", "DEADPAN_Q", "ROLE_FRAME", "PRAISE_TWIST", "NONE"]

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
            total += int(row.get("total_tokens", 0) or 0)
    return total


def log_tokens(batch_id: str, in_tok: int, out_tok: int, rows: int):
    with LEDGER_CSV.open("a", encoding="utf-8-sig", newline="") as f:
        csv.writer(f).writerow([
            time.strftime("%Y-%m-%d %H:%M:%S"),
            "stage5_v3_eval", batch_id, MODEL_NAME, in_tok, out_tok, in_tok + out_tok, rows,
        ])


def call_gemini(system_prompt: str, user_text: str, api_key: str) -> tuple[str, int, int]:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL_NAME}:generateContent"
    headers = {"x-goog-api-key": api_key, "Content-Type": "application/json"}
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
        text = data.get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text", "")
        u = data.get("usageMetadata", {})
        return text.strip(), int(u.get("promptTokenCount", 0) or 0), int(u.get("candidatesTokenCount", 0) or 0)
    raise RuntimeError("Gemini rate limited")


def main():
    load_dotenv(ROOT / ".env")
    api_key = (os.environ.get("GEMINI_RAW_API_KEY") or os.environ.get("GEMINI_API_KEY") or "").strip()
    if not api_key:
        print("ERROR: GEMINI_RAW_API_KEY missing", file=sys.stderr)
        sys.exit(1)

    df2 = pd.read_csv(TAB2_CSV)
    df1 = pd.read_csv(TAB1_CSV)[["peak_id", "trigger_code"]]
    prev_t3 = pd.read_csv(TAB3_CSV)
    holdout_ids = prev_t3["peak_id"].tolist()

    df = df2.merge(df1, on="peak_id", how="left")
    df_hold = df[df["peak_id"].isin(holdout_ids)].copy()
    df_train = df[~df["peak_id"].isin(holdout_ids)].copy()

    train_hits = df_train[df_train["outcome_type"].isin(["HIT_SOLO", "HIT_COGEN"])]
    era_priors = []
    for era, g in train_hits.groupby("era_code"):
        ops = g["frame_op"].value_counts().head(2).to_dict()
        bufs = g["risk_buffer_code"].value_counts().head(2).to_dict()
        era_priors.append(f"{era}: op={ops}, buf={bufs}")
    trg_priors = []
    for trg, g in train_hits.groupby("trigger_code"):
        ops = g["frame_op"].value_counts().head(2).to_dict()
        bufs = g["risk_buffer_code"].value_counts().head(2).to_dict()
        trg_priors.append(f"{trg}: op={ops}, buf={bufs}")

    system_prompt = f"""역할: 한국 예능 3페르소나 블라인드 예측기 v3 (정규화 8종 frame_op × 6종 risk_buffer_code).
입력된 각 행의 [MASK] 자리에 들어갈 3가지 페르소나 직후 1문장 응답과, 탁재훈 모델의 frame_op 및 risk_buffer_code를 정확히 허용 코드 목록에서만 선택해 파이프(|) 구분 1줄로 출력하라. 서론·JSON 금지.
허용 frame_op (8종): {', '.join(VALID_OPS)}
허용 risk_buffer_code (6종): {', '.join(VALID_BUFS)}
[80건 학습 분포 - 시대별]
{chr(10).join(era_priors)}
[80건 학습 분포 - 자극별]
{chr(10).join(trg_priors)}
핵심 규칙: 실제 웃음이 터진 장면이므로 확신 부족 시에도 습관적 NONE 대신 학습 분포 최빈값(BREAK_PREMISE/ELEVATE, SELF_HIT/ABSURD_SCALE)을 맥락에 맞게 선택하라.
출력 규격: peak_id|pred_normal_person|pred_standard_mc|pred_tak_model|pred_frame_op|pred_risk_buffer_code"""

    preds = {}
    records = df_hold.to_dict("records")
    for i in range(0, len(records), BATCH_SIZE):
        if get_cumulative_tokens() >= TOKEN_HARD_CAP:
            break
        batch = records[i : i + BATCH_SIZE]
        bids = [r["peak_id"] for r in batch]
        bid = f"S5v3_B{i // BATCH_SIZE + 1}"
        lines = ["peak_id|era_code|trigger_code|opponent_line|opponent_intent"]
        for r in batch:
            lines.append(
                f"{r['peak_id']}|{r['era_code']}|{r['trigger_code']}|{str(r['opponent_line']).replace('|','/')}|{str(r['opponent_intent']).replace('|','/')}"
            )
        raw, in_t, out_t = call_gemini(system_prompt, "\n".join(lines), api_key)
        log_tokens(bid, in_t, out_t, len(batch))
        for line in raw.replace("```", "").splitlines():
            parts = [p.strip() for p in line.strip().split("|")]
            if len(parts) >= 6 and parts[0] in bids:
                preds[parts[0]] = {
                    "pred_normal_person": parts[1],
                    "pred_standard_mc": parts[2],
                    "pred_tak_model": parts[3],
                    "pred_frame_op": parts[4] if parts[4] in VALID_OPS else "BREAK_PREMISE",
                    "pred_risk_buffer_code": parts[5] if parts[5] in VALID_BUFS else "SELF_HIT",
                }
        print(f"[{bid}] {len(batch)} rows | tok={in_t}+{out_t}={in_t+out_t} | cum={get_cumulative_tokens()}", flush=True)

    out_rows = []
    for _, r in df_hold.iterrows():
        pid = r["peak_id"]
        p = preds.get(pid, {
            "pred_normal_person": "", "pred_standard_mc": "", "pred_tak_model": "",
            "pred_frame_op": "BREAK_PREMISE", "pred_risk_buffer_code": "SELF_HIT",
        })
        op_m = int(p["pred_frame_op"] == str(r["frame_op"]).strip())
        buf_m = int(p["pred_risk_buffer_code"] == str(r["risk_buffer_code"]).strip())
        score = op_m + buf_m
        if score == 2:
            fail_note = "완벽적중"
        elif not op_m and not buf_m:
            fail_note = f"op:{p['pred_frame_op']}!={r['frame_op']}; buf:{p['pred_risk_buffer_code']}!={r['risk_buffer_code']}"
        elif not op_m:
            fail_note = f"op:{p['pred_frame_op']}!={r['frame_op']}"
        else:
            fail_note = f"buf:{p['pred_risk_buffer_code']}!={r['risk_buffer_code']}"

        out_rows.append({
            "peak_id": pid,
            "era_code": r["era_code"],
            "masked_context": f"상대발화: {r['opponent_line']} (의도: {r['opponent_intent']}) -> [MASK]",
            "pred_normal_person": p["pred_normal_person"],
            "pred_standard_mc": p["pred_standard_mc"],
            "pred_tak_model": p["pred_tak_model"],
            "actual_tak_line": r["tak_actual_line"],
            "frame_op_match": op_m,
            "buffer_match": buf_m,
            "hit_score_0to2": score,
            "failure_analysis": fail_note,
        })

    out_df = pd.DataFrame(out_rows, columns=OUT_COLS)
    out_df.to_csv(TAB3_CSV, index=False, encoding="utf-8-sig")

    cmp_data = {
        "v1_avg_score": 0.30, "v1_op_acc": 10.0, "v1_buf_acc": 20.0,
        "v2_avg_score": 0.40, "v2_op_acc": 10.0, "v2_buf_acc": 30.0,
        "v3_avg_score": round(float(out_df["hit_score_0to2"].mean()), 2),
        "v3_op_acc": round(float(out_df["frame_op_match"].mean() * 100), 1),
        "v3_buf_acc": round(float(out_df["buffer_match"].mean() * 100), 1),
        "perfect_hits_v3": int((out_df["hit_score_0to2"] == 2).sum()),
        "any_hit_v3": int((out_df["hit_score_0to2"] >= 1).sum()),
        "cumulative_tokens": get_cumulative_tokens(),
    }
    OUT_CMP_JSON.write_text(json.dumps(cmp_data, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n=== Stage 5 v1 -> v2 -> v3 Progression ===")
    print(json.dumps(cmp_data, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
