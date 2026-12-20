#!/usr/bin/env python3
"""
Stage 4: 확정 Gold 100건 × 5건 묶음 심층 역설계 부검 (LLM 20회 호출 목표)
- 입력: work/verified_gold100.csv (또는 --auto-high-conf 지정 시 L1_AUTO_HIGH_CONF), final/Tab1_Peak_Triage_300.csv
- 출력: final/Tab2_Tak_Autopsy_100.csv
"""

import argparse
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
TAB1_CSV = ROOT / "final" / "Tab1_Peak_Triage_300.csv"
GOLD_CSV = ROOT / "work" / "verified_gold100.csv"
OUT_CSV = ROOT / "final" / "Tab2_Tak_Autopsy_100.csv"
LEDGER_CSV = ROOT / "work" / "token_ledger.csv"
CACHE_DIR = ROOT / "raw_cache" / "stage4_batches"
STATE_FILE = ROOT / "STATE.json"

TOKEN_HARD_CAP = 150000
BATCH_SIZE = 5
MODEL_NAME = os.environ.get("TAK_GEMINI_MODEL", "gemini-flash-lite-latest")

SYSTEM_PROMPT = """역할: 웃음학 인지 역설계 분석기. 확정된 탁재훈 장면 5건씩을 입력받아 각 장면의 사고 전환과 위험 조절 구조를 파이프(|) 구분 1줄로 출력하라. JSON·서론 금지.
출력 규격: peak_id|outcome_type|opponent_line|opponent_intent|normal_expected_reply|tak_actual_line|premise_shifted|frame_op|risk_buffer_code|laugh_timing|opponent_next_action|nonverbal_evidence
코드 규칙:
- outcome_type: HIT_SOLO, HIT_COGEN, COUNTERED(상대 역공에 말림), FLAT(웃음 불발/정색)
- risk_buffer_code: SELF_HIT(자기약점 동반타격), ABSURD_SCALE(비현실적 과장으로 독성 제거), DEADPAN_Q(무표정 짧은 반문), ROLE_FRAME(상황극 설정 방패), PRAISE_TWIST(칭찬 형식 비틀기), NONE(완충 실패)
- laugh_timing: PRE_SPEECH, MID_SPEECH, POST_2S, COGEN_2ND, NO_LAUGH
작성 규칙:
1) premise_shifted는 반드시 '기존 전제 A -> 비튼 전제 B' 형태로 35자 이내 구체 명제로 작성할 것.
2) 화면/청취 실측 메모가 없는 행의 nonverbal_evidence는 추측하지 말고 UNVERIFIED로 적을 것."""

OUT_COLS = [
    "peak_id", "video_id", "era_code", "outcome_type", "opponent_line",
    "opponent_intent", "normal_expected_reply", "tak_actual_line",
    "premise_shifted", "frame_op", "risk_buffer_code", "laugh_timing",
    "opponent_next_action", "nonverbal_evidence",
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
        w.writerow([
            time.strftime("%Y-%m-%d %H:%M:%S"),
            stage, batch_id, model, in_tok, out_tok, in_tok + out_tok, rows_processed,
        ])


def call_gemini(system_prompt: str, user_text: str, api_key: str, model: str) -> tuple[str, int, int]:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    headers = {"x-goog-api-key": api_key, "Content-Type": "application/json"}
    payload = {
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": user_text}]}],
        "generationConfig": {"temperature": 0.15, "maxOutputTokens": 2560},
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


def build_auto_gold100(df_tab1: pd.DataFrame) -> pd.DataFrame:
    """Fallback only when user explicitly authorizes L1_AUTO_HIGH_CONF."""
    hits = df_tab1[df_tab1["speaker_role"].isin(["TM", "TC"])].sort_values(
        ["confidence_1to3", "peak_score"], ascending=[False, False]
    )
    ctrls = df_tab1[df_tab1["evidence_type"].str.contains("CONTROL", na=False) | (df_tab1["peak_score"] == 0)]

    chosen_rows = []
    used = set()
    eras = sorted(df_tab1["era_code"].unique())

    # 75 hits balanced across eras
    per_era_hit = max(1, 75 // max(1, len(eras)))
    for era in eras:
        for _, r in hits[hits["era_code"] == era].head(per_era_hit).iterrows():
            if r["peak_id"] not in used:
                chosen_rows.append({"peak_id": r["peak_id"], "decision": "TC_HIT" if r["speaker_role"] == "TC" else "TM_HIT", "memo": "", "verify_level": "L1_AUTO_HIGH_CONF"})
                used.add(r["peak_id"])
    for _, r in hits.iterrows():
        if len(chosen_rows) >= 75:
            break
        if r["peak_id"] not in used:
            chosen_rows.append({"peak_id": r["peak_id"], "decision": "TC_HIT" if r["speaker_role"] == "TC" else "TM_HIT", "memo": "", "verify_level": "L1_AUTO_HIGH_CONF"})
            used.add(r["peak_id"])

    # 25 counterexamples balanced across eras
    per_era_ctrl = max(1, 25 // max(1, len(eras)))
    ctrl_cnt = 0
    for era in eras:
        for _, r in ctrls[ctrls["era_code"] == era].head(per_era_ctrl).iterrows():
            if r["peak_id"] not in used and ctrl_cnt < 25:
                chosen_rows.append({"peak_id": r["peak_id"], "decision": "FAIL_COUNTER", "memo": "", "verify_level": "L1_AUTO_HIGH_CONF"})
                used.add(r["peak_id"])
                ctrl_cnt += 1
    for _, r in ctrls.iterrows():
        if ctrl_cnt >= 25 or len(chosen_rows) >= 100:
            break
        if r["peak_id"] not in used:
            chosen_rows.append({"peak_id": r["peak_id"], "decision": "FAIL_COUNTER", "memo": "", "verify_level": "L1_AUTO_HIGH_CONF"})
            used.add(r["peak_id"])
            ctrl_cnt += 1

    # If still short of 100, top up from remaining rows
    for _, r in df_tab1.iterrows():
        if len(chosen_rows) >= 100:
            break
        if r["peak_id"] not in used:
            chosen_rows.append({"peak_id": r["peak_id"], "decision": "FAIL_COUNTER" if r["peak_score"] == 0 else "TM_HIT", "memo": "", "verify_level": "L1_AUTO_HIGH_CONF"})
            used.add(r["peak_id"])

    return pd.DataFrame(chosen_rows[:100])


def parse_autopsy_lines(raw_text: str, expected_ids: list[str], memo_map: dict[str, str]) -> dict[str, dict]:
    cleaned = raw_text.replace("```", "").strip()
    parsed = {}
    for line in cleaned.splitlines():
        line = line.strip()
        if not line or "|" not in line:
            continue
        parts = [p.strip() for p in line.split("|")]
        if len(parts) < 12:
            continue
        pid = parts[0]
        if pid not in expected_ids:
            continue
        nv = parts[11]
        if not memo_map.get(pid):
            nv = "UNVERIFIED"
        parsed[pid] = {
            "outcome_type": parts[1],
            "opponent_line": parts[2],
            "opponent_intent": parts[3],
            "normal_expected_reply": parts[4],
            "tak_actual_line": parts[5],
            "premise_shifted": parts[6][:45],
            "frame_op": parts[7],
            "risk_buffer_code": parts[8],
            "laugh_timing": parts[9],
            "opponent_next_action": parts[10],
            "nonverbal_evidence": nv,
        }
    return parsed


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--auto-high-conf", action="store_true", help="Use L1_AUTO_HIGH_CONF selection when explicitly authorized")
    args = parser.parse_args()

    load_dotenv(ROOT / ".env")
    api_key = (os.environ.get("GEMINI_RAW_API_KEY") or os.environ.get("GEMINI_API_KEY") or "").strip()
    if not api_key:
        print("ERROR: GEMINI_RAW_API_KEY is not set.", file=sys.stderr)
        sys.exit(1)

    df_tab1 = pd.read_csv(TAB1_CSV)
    if GOLD_CSV.exists():
        df_gold = pd.read_csv(GOLD_CSV)
    elif args.auto_high_conf:
        df_gold = build_auto_gold100(df_tab1)
        df_gold.to_csv(GOLD_CSV, index=False, encoding="utf-8-sig")
        print(f"Generated L1_AUTO_HIGH_CONF Gold 100 at {GOLD_CSV}")
    else:
        print("CHECKPOINT: work/verified_gold100.csv not found. Waiting for human review CSV or --auto-high-conf.", file=sys.stderr)
        sys.exit(2)

    df_merged = df_gold.merge(df_tab1, on="peak_id", how="inner")
    memo_map = {str(r["peak_id"]): str(r.get("memo", "") or "").strip() for _, r in df_merged.iterrows() if str(r.get("memo", "") or "").strip() not in ("", "nan")}

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    results_map = {}
    for cf in sorted(CACHE_DIR.glob("*.json")):
        results_map.update(json.loads(cf.read_text(encoding="utf-8")))

    pending = df_merged[~df_merged["peak_id"].isin(results_map.keys())].copy()
    if len(pending) == 0 and OUT_CSV.exists():
        sys.exit(0)

    records = pending.to_dict("records")
    for i in range(0, len(records), BATCH_SIZE):
        cum_tok = get_cumulative_tokens()
        if cum_tok >= TOKEN_HARD_CAP:
            print(f"HARD CAP REACHED: {cum_tok} >= {TOKEN_HARD_CAP}", file=sys.stderr)
            break
        batch = records[i : i + BATCH_SIZE]
        bids = [r["peak_id"] for r in batch]
        bid = f"S4_{hashlib.md5(','.join(bids).encode()).hexdigest()[:8]}"

        lines = ["peak_id|era_code|decision_hint|trigger_code|frame_op_hint|human_memo|sliced_dialogue"]
        for r in batch:
            dlg = str(r["sliced_dialogue"]).replace("|", "/").replace("\n", " ")
            memo = memo_map.get(str(r["peak_id"]), "")
            lines.append(f"{r['peak_id']}|{r['era_code']}|{r.get('decision','TM_HIT')}|{r['trigger_code']}|{r['frame_op']}|{memo}|{dlg}")
        user_text = "\n".join(lines)

        raw_out, in_tok, out_tok = call_gemini(SYSTEM_PROMPT, user_text, api_key, MODEL_NAME)
        log_tokens("stage4_autopsy", bid, MODEL_NAME, in_tok, out_tok, len(batch))
        parsed = parse_autopsy_lines(raw_out, bids, memo_map)

        for pid in bids:
            if pid not in parsed:
                parsed[pid] = {
                    "outcome_type": "FLAT",
                    "opponent_line": "UNPARSED",
                    "opponent_intent": "UNPARSED",
                    "normal_expected_reply": "UNPARSED",
                    "tak_actual_line": "UNPARSED",
                    "premise_shifted": "UNPARSED",
                    "frame_op": "NONE",
                    "risk_buffer_code": "NONE",
                    "laugh_timing": "NO_LAUGH",
                    "opponent_next_action": "UNPARSED",
                    "nonverbal_evidence": "UNVERIFIED",
                }
        (CACHE_DIR / f"{bid}.json").write_text(json.dumps(parsed, ensure_ascii=False, indent=2), encoding="utf-8")
        results_map.update(parsed)
        print(f"[{bid}] {len(batch)} rows | tok={in_tok}+{out_tok}={in_tok+out_tok} | cum={get_cumulative_tokens()}", flush=True)
        time.sleep(1.0)

    out_rows = []
    for _, r in df_merged.iterrows():
        pid = r["peak_id"]
        res = results_map.get(pid, {})
        out_rows.append(
            {
                "peak_id": pid,
                "video_id": r["video_id"],
                "era_code": r["era_code"],
                "outcome_type": res.get("outcome_type", "FLAT"),
                "opponent_line": res.get("opponent_line", ""),
                "opponent_intent": res.get("opponent_intent", ""),
                "normal_expected_reply": res.get("normal_expected_reply", ""),
                "tak_actual_line": res.get("tak_actual_line", ""),
                "premise_shifted": res.get("premise_shifted", ""),
                "frame_op": res.get("frame_op", "NONE"),
                "risk_buffer_code": res.get("risk_buffer_code", "NONE"),
                "laugh_timing": res.get("laugh_timing", "NO_LAUGH"),
                "opponent_next_action": res.get("opponent_next_action", ""),
                "nonverbal_evidence": res.get("nonverbal_evidence", "UNVERIFIED"),
            }
        )

    out_df = pd.DataFrame(out_rows, columns=OUT_COLS)
    out_df.to_csv(OUT_CSV, index=False, encoding="utf-8-sig")

    state = json.loads(STATE_FILE.read_text(encoding="utf-8")) if STATE_FILE.exists() else {}
    state["cumulative_llm_tokens"] = get_cumulative_tokens()
    state["current_stage"] = "stage5_blind_eval" if len(results_map) >= len(df_merged) else "stage4_autopsy_llm"
    if len(results_map) >= len(df_merged) and "stage4_autopsy_llm" not in state.get("completed_stages", []):
        state.setdefault("completed_stages", []).append("stage4_autopsy_llm")
    state.setdefault("stages", {})["stage4_autopsy_llm"] = {
        "status": "completed" if len(results_map) >= len(df_merged) else "partial",
        "processed": len(results_map),
        "target": len(df_merged),
    }
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n=== Stage 4 Verification ===")
    print(f"Autopsy rows: {len(out_df)}")
    print("Outcome counts:", dict(Counter(out_df["outcome_type"])))
    print("Cumulative tokens:", get_cumulative_tokens())


if __name__ == "__main__":
    main()
