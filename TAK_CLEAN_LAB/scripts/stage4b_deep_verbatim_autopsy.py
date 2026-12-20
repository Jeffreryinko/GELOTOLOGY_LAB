#!/usr/bin/env python3
"""
Stage 4-B: 실제 한국어 자막 원문 25장면 심층 인지 부검 (5건 × 5회 호출 ≈ 12K 토큰)
- 입력: work/real_transcript_25.json
- 출력: work/real_transcript_autopsy_25.json
"""

import csv
import json
import os
import sys
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
IN_JSON = ROOT / "work" / "real_transcript_25.json"
OUT_JSON = ROOT / "work" / "real_transcript_autopsy_25.json"
LEDGER_CSV = ROOT / "work" / "token_ledger.csv"

MODEL_NAME = os.environ.get("TAK_GEMINI_MODEL", "gemini-flash-lite-latest")
BATCH_SIZE = 5
TOKEN_HARD_CAP = 150000

SYSTEM_PROMPT = """역할: 한국 예능 웃음학(Gelotology) 수석 연구원.
입력된 5개 실제 유튜브 한국어 자막 원문(자동자막 오탈자 감안)과 시청자 댓글 단서를 바탕으로, 각 장면의 유머 작동 원리를 깊이 있게 해부해 파이프(|) 구분 1줄로 출력하라. 서론·JSON·코드블록 금지.
출력 규격(정확히 8개 필드, 파이프 | 구분):
scene_id|frame_op|risk_buffer_code|premise_formula|situation_detail|why_it_works_deep|expected_vs_tak_diff|counterfactual_fail

허용 코드:
- frame_op: BREAK_PREMISE, ELEVATE, DOWNGRADE, REINTERPRET, LITERALIZE, SWAP_TARGET, SELF_MOCK
- risk_buffer_code: SELF_HIT, ABSURD_SCALE, DEADPAN_Q, ROLE_FRAME, PRAISE_TWIST

작성 기준 (부실한 단답 금지, 구체적이고 설득력 있게 작성):
- premise_formula: '기존 전제 A -> 비튼 전제 B' (구체적 명제)
- situation_detail: 방송 맥락과 직전 상황을 2문장으로 구체 서술 (80~140자)
- why_it_works_deep: 어떤 인지적 부조화와 타이밍, 안전장치 결합으로 웃음이 폭발하는지 2~3문장 심층 해설 (120~220자)
- expected_vs_tak_diff: 일반인/정석 MC의 예상 반응과 탁재훈의 이탈 경로를 구체 비교 (80~140자)
- counterfactual_fail: 이 장면에서 안전장치나 리듬이 빠졌을 때 왜 정색·역공으로 실패하는지 1~2문장 분석 (70~130자)"""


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
            "stage4b_verbatim_deep", batch_id, MODEL_NAME, in_tok, out_tok, in_tok + out_tok, rows,
        ])


def call_gemini(user_text: str, api_key: str) -> tuple[str, int, int]:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL_NAME}:generateContent"
    headers = {"x-goog-api-key": api_key, "Content-Type": "application/json"}
    payload = {
        "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [{"role": "user", "parts": [{"text": user_text}]}],
        "generationConfig": {"temperature": 0.25, "maxOutputTokens": 4096},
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

    scenes = json.loads(IN_JSON.read_text(encoding="utf-8"))
    results = {}

    for i in range(0, len(scenes), BATCH_SIZE):
        if get_cumulative_tokens() >= TOKEN_HARD_CAP:
            print("HARD CAP REACHED", file=sys.stderr)
            break
        batch = scenes[i : i + BATCH_SIZE]
        sids = [s["scene_id"] for s in batch]
        bid = f"S4B_V{i // BATCH_SIZE + 1}"

        lines = ["scene_id|era_code|program|title|top_comment|verbatim_transcript"]
        for s in batch:
            lines.append(
                f"{s['scene_id']}|{s['era_code']}|{s['program_name']}|{s['title'].replace('|','/')[:60]}|{s['top_comment'].replace('|','/')[:80]}|{s['verbatim_transcript'].replace('|','/')[:360]}"
            )
        raw, in_t, out_t = call_gemini("\n".join(lines), api_key)
        log_tokens(bid, in_t, out_t, len(batch))

        for line in raw.replace("```", "").splitlines():
            parts = [p.strip() for p in line.strip().split("|")]
            if len(parts) >= 8 and parts[0] in sids:
                results[parts[0]] = {
                    "frame_op": parts[1],
                    "risk_buffer_code": parts[2],
                    "premise_formula": parts[3],
                    "situation_detail": parts[4],
                    "why_it_works_deep": parts[5],
                    "expected_vs_tak_diff": parts[6],
                    "counterfactual_fail": parts[7],
                }
        print(f"[{bid}] parsed {sum(1 for x in sids if x in results)}/{len(batch)} | tok={in_t}+{out_t}={in_t+out_t} | cum={get_cumulative_tokens()}", flush=True)
        time.sleep(1.0)

    merged = []
    for s in scenes:
        d = results.get(s["scene_id"], {})
        merged.append({**s, **d})

    OUT_JSON.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nSaved {OUT_JSON} ({len(merged)} deep verbatim scenes) | cum_tok={get_cumulative_tokens():,}")


if __name__ == "__main__":
    main()
