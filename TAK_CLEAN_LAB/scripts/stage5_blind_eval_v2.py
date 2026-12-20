#!/usr/bin/env python3
"""
Stage 5 v2: 시대별+자극별 전이 확률 + 허용 코드 제약 적용 블라인드 예측 재실험
- v1 (0.30/2.00)과 동일한 홀드아웃 20건 대상 비교 검증
- 출력: work/stage5_v2_results.csv, work/stage5_v2_comparison.json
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
TAB3_V1_CSV = ROOT / "final" / "Tab3_Blind_Prediction_20.csv"
LEDGER_CSV = ROOT / "work" / "token_ledger.csv"
OUT_V2_CSV = ROOT / "work" / "stage5_v2_results.csv"
OUT_CMP_JSON = ROOT / "work" / "stage5_v2_comparison.json"

MODEL_NAME = os.environ.get("TAK_GEMINI_MODEL", "gemini-flash-lite-latest")
BATCH_SIZE = 5
TOKEN_HARD_CAP = 150000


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
            "stage5_v2_eval", batch_id, MODEL_NAME, in_tok, out_tok, in_tok + out_tok, rows,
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
    v1 = pd.read_csv(TAB3_V1_CSV)
    holdout_ids = v1["peak_id"].tolist()

    df = df2.merge(df1, on="peak_id", how="left")
    df_hold = df[df["peak_id"].isin(holdout_ids)].copy()
    df_train = df[~df["peak_id"].isin(holdout_ids)].copy()

    train_hits = df_train[df_train["outcome_type"].isin(["HIT_SOLO", "HIT_COGEN"])]
    valid_ops = sorted(train_hits["frame_op"].dropna().unique().tolist())
    valid_bufs = sorted(train_hits["risk_buffer_code"].dropna().unique().tolist())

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

    system_prompt = f"""역할: 한국 예능 탁재훈 웃음 기제 블라인드 예측기 v2.
입력된 각 행은 실제로 웃음(HIT)이 발생했거나 반응이 난 장면의 [MASK] 직전 맥락이다. 따라서 상대 발화가 비일상적이지 않더라도 절대 습관적으로 NONE을 찍지 말고, 아래 80건 학습 분포(시대별·자극별)와 허용 코드 집합 안에서 가장 확률 높은 frame_op과 risk_buffer_code를 예측하라.
허용 frame_op 목록: {', '.join(valid_ops)}
허용 risk_buffer_code 목록: {', '.join(valid_bufs)}
[시대별 학습 분포]
{chr(10).join(era_priors)}
[자극별 학습 분포]
{chr(10).join(trg_priors)}
출력 규격(서론·JSON 금지, 입력 행 수와 동일 줄 수, 파이프 구분):
peak_id|pred_tak_model_line|pred_frame_op|pred_risk_buffer_code"""

    preds = {}
    records = df_hold.to_dict("records")
    for i in range(0, len(records), BATCH_SIZE):
        if get_cumulative_tokens() >= TOKEN_HARD_CAP:
            break
        batch = records[i : i + BATCH_SIZE]
        bids = [r["peak_id"] for r in batch]
        bid = f"S5v2_B{i // BATCH_SIZE + 1}"
        lines = ["peak_id|era_code|trigger_code|opponent_line|opponent_intent"]
        for r in batch:
            lines.append(
                f"{r['peak_id']}|{r['era_code']}|{r['trigger_code']}|{str(r['opponent_line']).replace('|','/')}|{str(r['opponent_intent']).replace('|','/')}"
            )
        raw, in_t, out_t = call_gemini(system_prompt, "\n".join(lines), api_key)
        log_tokens(bid, in_t, out_t, len(batch))
        for line in raw.replace("```", "").splitlines():
            parts = [p.strip() for p in line.strip().split("|")]
            if len(parts) >= 4 and parts[0] in bids:
                preds[parts[0]] = {
                    "pred_tak_model": parts[1],
                    "pred_frame_op": parts[2],
                    "pred_risk_buffer_code": parts[3],
                }
        print(f"[{bid}] {len(batch)} rows | tok={in_t}+{out_t}={in_t+out_t} | cum={get_cumulative_tokens()}", flush=True)

    rows = []
    for _, r in df_hold.iterrows():
        pid = r["peak_id"]
        p = preds.get(pid, {"pred_tak_model": "", "pred_frame_op": "NONE", "pred_risk_buffer_code": "NONE"})
        op_m = int(p["pred_frame_op"] == str(r["frame_op"]).strip())
        buf_m = int(p["pred_risk_buffer_code"] == str(r["risk_buffer_code"]).strip())
        rows.append({
            "peak_id": pid,
            "era_code": r["era_code"],
            "actual_frame_op": r["frame_op"],
            "pred_frame_op_v2": p["pred_frame_op"],
            "frame_op_match_v2": op_m,
            "actual_buf": r["risk_buffer_code"],
            "pred_buf_v2": p["pred_risk_buffer_code"],
            "buf_match_v2": buf_m,
            "hit_score_v2": op_m + buf_m,
            "pred_tak_model_v2": p["pred_tak_model"],
        })

    out_df = pd.DataFrame(rows)
    out_df.to_csv(OUT_V2_CSV, index=False, encoding="utf-8-sig")

    cmp_data = {
        "v1_avg_score": round(float(v1["hit_score_0to2"].mean()), 2),
        "v1_op_acc": round(float(v1["frame_op_match"].mean() * 100), 1),
        "v1_buf_acc": round(float(v1["buffer_match"].mean() * 100), 1),
        "v2_avg_score": round(float(out_df["hit_score_v2"].mean()), 2),
        "v2_op_acc": round(float(out_df["frame_op_match_v2"].mean() * 100), 1),
        "v2_buf_acc": round(float(out_df["buf_match_v2"].mean() * 100), 1),
        "cumulative_tokens": get_cumulative_tokens(),
    }
    OUT_CMP_JSON.write_text(json.dumps(cmp_data, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n=== Stage 5 v1 vs v2 Comparison ===")
    print(json.dumps(cmp_data, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
