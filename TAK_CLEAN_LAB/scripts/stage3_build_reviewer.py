#!/usr/bin/env python3
"""
Stage 3: 로컬 일반 브라우저 원클릭 실측 검수기 생성 (LLM 0 토큰)
- 입력: final/Tab1_Peak_Triage_300.csv
- 출력: work/spot_reviewer.html
"""

import json
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
TAB1_CSV = ROOT / "final" / "Tab1_Peak_Triage_300.csv"
OUT_HTML = ROOT / "work" / "spot_reviewer.html"
STATE_FILE = ROOT / "STATE.json"


def extract_yt_id(url: str) -> str:
    m = re.search(r"v=([A-Za-z0-9_-]{11})", str(url or ""))
    return m.group(1) if m else ""


def main():
    df = pd.read_csv(TAB1_CSV)

    # Prioritize TM/TC hits (up to 95) + CONTROL/LOW-score counterexample candidates (up to 35) = ~130 items balanced by era
    hits = df[df["speaker_role"].isin(["TM", "TC"])].sort_values(
        ["confidence_1to3", "peak_score"], ascending=[False, False]
    )
    ctrls = df[df["evidence_type"].str.contains("CONTROL", na=False) | (df["peak_score"] == 0)].sort_values(
        ["era_code", "peak_id"]
    )
    # Balance across eras
    selected = []
    used = set()
    eras = sorted(df["era_code"].unique())
    per_era_hit = max(1, 95 // max(1, len(eras)))
    for era in eras:
        sub = hits[hits["era_code"] == era].head(per_era_hit)
        for _, r in sub.iterrows():
            if r["peak_id"] not in used:
                selected.append(r)
                used.add(r["peak_id"])
    for _, r in hits.iterrows():
        if len(selected) >= 95:
            break
        if r["peak_id"] not in used:
            selected.append(r)
            used.add(r["peak_id"])

    per_era_ctrl = max(1, 35 // max(1, len(eras)))
    ctrl_added = 0
    for era in eras:
        sub = ctrls[ctrls["era_code"] == era].head(per_era_ctrl)
        for _, r in sub.iterrows():
            if r["peak_id"] not in used:
                selected.append(r)
                used.add(r["peak_id"])
                ctrl_added += 1
    for _, r in ctrls.iterrows():
        if ctrl_added >= 35 or len(selected) >= 130:
            break
        if r["peak_id"] not in used:
            selected.append(r)
            used.add(r["peak_id"])
            ctrl_added += 1

    items = []
    for r in selected:
        yt_id = extract_yt_id(r["youtube_ts_url"])
        items.append(
            {
                "peak_id": str(r["peak_id"]),
                "video_id": str(r["video_id"]),
                "era_code": str(r["era_code"]),
                "yt_id": yt_id,
                "start_sec": max(0, int(r["start_sec"]) - 3),
                "peak_score": int(r["peak_score"]),
                "evidence_type": str(r["evidence_type"]),
                "comment_cue": str(r["comment_cue"]),
                "speaker_role": str(r["speaker_role"]),
                "trigger_code": str(r["trigger_code"]),
                "frame_op": str(r["frame_op"]),
                "confidence_1to3": int(r["confidence_1to3"]),
                "key_quote": str(r["key_quote"]),
                "sliced_dialogue": str(r["sliced_dialogue"]),
                "youtube_ts_url": str(r["youtube_ts_url"]),
            }
        )

    data_json = json.dumps(items, ensure_ascii=False)
    html = f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>TAK CLEAN LAB — Stage 3 실측 검수기 (Gold 100)</title>
<style>
  :root {{
    --bg: #0d1117; --panel: #161b22; --border: #30363d;
    --text: #e6edf3; --muted: #8b949e; --accent: #58a6ff;
    --ok: #238636; --warn: #d29922; --bad: #da3633; --purple: #8957e5;
  }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; background: var(--bg); color: var(--text); }}
  header {{ display: flex; justify-content: space-between; align-items: center; padding: 12px 20px; background: var(--panel); border-bottom: 1px solid var(--border); }}
  .stats {{ display: flex; gap: 12px; font-size: 13px; color: var(--muted); }}
  .stats b {{ color: var(--text); }}
  .main {{ display: grid; grid-template-columns: 1.15fr 0.85fr; gap: 16px; padding: 16px 20px; height: calc(100vh - 60px); }}
  .card {{ background: var(--panel); border: 1px solid var(--border); border-radius: 10px; padding: 14px; display: flex; flex-direction: column; overflow: hidden; }}
  iframe {{ width: 100%; flex: 1; border: none; border-radius: 8px; background: #000; min-height: 360px; }}
  .dialogue {{ background: #0b0f14; border: 1px solid var(--border); border-radius: 8px; padding: 12px; font-size: 14px; line-height: 1.6; overflow-y: auto; max-height: 220px; margin-bottom: 10px; }}
  .meta {{ font-size: 12px; color: var(--muted); margin-bottom: 8px; display: flex; flex-wrap: wrap; gap: 8px; }}
  .badge {{ background: #21262d; border: 1px solid var(--border); border-radius: 6px; padding: 2px 7px; color: #c9d1d9; }}
  .btns {{ display: grid; grid-template-columns: 1fr; gap: 8px; margin: 10px 0; }}
  button {{ cursor: pointer; border: 1px solid var(--border); border-radius: 8px; padding: 10px 12px; font-size: 13.5px; font-weight: 600; color: #fff; background: #21262d; text-align: left; }}
  button:hover {{ filter: brightness(1.12); }}
  .b1 {{ background: #1f6f3b; }} .b2 {{ background: #1f5c99; }} .b3 {{ background: #a12c2a; }}
  .b4 {{ background: #484f58; }} .b5 {{ background: #6e40c9; }}
  .nav {{ display: flex; gap: 8px; margin-top: auto; }}
  .nav button {{ text-align: center; flex: 1; }}
  input[type="text"] {{ width: 100%; padding: 9px 10px; border-radius: 8px; border: 1px solid var(--border); background: #0b0f14; color: var(--text); font-size: 13px; }}
  a {{ color: var(--accent); text-decoration: none; }}
</style>
</head>
<body>
<header>
  <div><b>TAK CLEAN LAB</b> · Stage 3 실측 검수기</div>
  <div class="stats">
    <span>진행: <b id="idxText">0/0</b></span>
    <span>성공(TM/TC): <b id="hitCnt">0</b></span>
    <span>반례(실패/역공): <b id="failCnt">0</b></span>
    <span>제외(TR/OT): <b id="exclCnt">0</b></span>
    <button onclick="exportCSV()" style="padding:5px 12px;background:#238636;">Gold CSV 내보내기</button>
  </div>
</header>
<div class="main">
  <div class="card">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
      <span id="titleMeta" style="font-weight:600;font-size:14px;"></span>
      <a id="extLink" href="#" target="_blank">새 탭에서 열기 ↗</a>
    </div>
    <iframe id="player" allow="autoplay; encrypted-media" allowfullscreen></iframe>
  </div>
  <div class="card">
    <div class="meta" id="badges"></div>
    <div class="dialogue" id="dialogue"></div>
    <input type="text" id="memo" placeholder="1줄 비언어/음성 메모 (선택 — 입력 시 nonverbal_evidence로 전달)" />
    <div class="btns">
      <button class="b1" onclick="label('TM_HIT')">[1] TM 확정 (탁재훈 단독 성공)</button>
      <button class="b2" onclick="label('TC_HIT')">[2] TC 공동생성 (성공)</button>
      <button class="b3" onclick="label('FAIL_COUNTER')">[3] 탁재훈 실패 / 역공당함 (반례)</button>
      <button class="b4" onclick="label('EXCLUDE_OTHER')">[4] TR / OT (타인 유머 · 제외)</button>
      <button class="b5" onclick="label('NONVERBAL_CORE')">[5] 비언어 시연 / 표정 핵심 (TM 성공)</button>
    </div>
    <div class="nav">
      <button onclick="go(-1)">← 이전 (A)</button>
      <button onclick="go(1)">다음 (D) →</button>
    </div>
  </div>
</div>
<script>
const ITEMS = {data_json};
const STORE_KEY = 'tak_clean_lab_spot_reviewer_v1';
let idx = 0;
let labels = JSON.parse(localStorage.getItem(STORE_KEY) || '{{}}');

function render() {{
  if (!ITEMS.length) return;
  const it = ITEMS[idx];
  document.getElementById('idxText').textContent = `${{idx + 1}}/${{ITEMS.length}}`;
  document.getElementById('titleMeta').textContent = `${{it.peak_id}} · ${{it.video_id}} · ${{it.era_code}} · t=${{it.start_sec}}s`;
  document.getElementById('extLink').href = it.youtube_ts_url;
  document.getElementById('player').src = `https://www.youtube.com/embed/${{it.yt_id}}?start=${{it.start_sec}}&autoplay=0&rel=0`;
  document.getElementById('badges').innerHTML = [
    `LLM:${{it.speaker_role}} (conf=${{it.confidence_1to3}})`,
    `trigger:${{it.trigger_code}}`,
    `op:${{it.frame_op}}`,
    `score:${{it.peak_score}}`,
    `ev:${{it.evidence_type}}`,
    labels[it.peak_id] ? `판정:${{labels[it.peak_id].decision}}` : '미판정'
  ].map(b => `<span class="badge">${{b}}</span>`).join('');
  document.getElementById('dialogue').innerHTML =
    `<div style="color:#8b949e;font-size:12px;margin-bottom:6px;">댓글 단서: ${{it.comment_cue}}</div>` +
    it.sliced_dialogue.replace('<TARGET>', '<mark style="background:#1f6feb44;color:#fff;padding:1px 3px;border-radius:4px;">').replace('</TARGET>', '</mark>');
  document.getElementById('memo').value = (labels[it.peak_id] && labels[it.peak_id].memo) || '';
  updateCounts();
}}

function updateCounts() {{
  let hit = 0, fail = 0, excl = 0;
  Object.values(labels).forEach(v => {{
    if (['TM_HIT','TC_HIT','NONVERBAL_CORE'].includes(v.decision)) hit++;
    else if (v.decision === 'FAIL_COUNTER') fail++;
    else if (v.decision === 'EXCLUDE_OTHER') excl++;
  }});
  document.getElementById('hitCnt').textContent = hit;
  document.getElementById('failCnt').textContent = fail;
  document.getElementById('exclCnt').textContent = excl;
}}

function label(decision) {{
  const it = ITEMS[idx];
  const memo = document.getElementById('memo').value.trim();
  labels[it.peak_id] = {{ decision, memo, ts: new Date().toISOString() }};
  localStorage.setItem(STORE_KEY, JSON.stringify(labels));
  if (idx < ITEMS.length - 1) idx++;
  render();
}}

function go(delta) {{
  idx = Math.max(0, Math.min(ITEMS.length - 1, idx + delta));
  render();
}}

function exportCSV() {{
  const header = ['peak_id','decision','memo','verify_level'];
  const rows = [header.join(',')];
  ITEMS.forEach(it => {{
    const l = labels[it.peak_id];
    if (!l || l.decision === 'EXCLUDE_OTHER') return;
    const esc = s => '"' + String(s || '').replace(/"/g, '""') + '"';
    rows.push([it.peak_id, l.decision, esc(l.memo), 'L2_HUMAN_VERIFIED'].join(','));
  }});
  const blob = new Blob(['\\uFEFF' + rows.join('\\n')], {{ type: 'text/csv;charset=utf-8;' }});
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = 'verified_gold100.csv';
  a.click();
}}

document.addEventListener('keydown', e => {{
  if (e.target.tagName === 'INPUT') return;
  if (e.key === '1') label('TM_HIT');
  else if (e.key === '2') label('TC_HIT');
  else if (e.key === '3') label('FAIL_COUNTER');
  else if (e.key === '4') label('EXCLUDE_OTHER');
  else if (e.key === '5') label('NONVERBAL_CORE');
  else if (e.key === 'a' || e.key === 'A' || e.key === 'ArrowLeft') go(-1);
  else if (e.key === 'd' || e.key === 'D' || e.key === 'ArrowRight') go(1);
}});

render();
</script>
</body>
</html>
"""
    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(html, encoding="utf-8")

    state = json.loads(STATE_FILE.read_text(encoding="utf-8")) if STATE_FILE.exists() else {}
    state["current_stage"] = "stage3_waiting_review"
    if "stage3_build_reviewer" not in state.get("completed_stages", []):
        state.setdefault("completed_stages", []).append("stage3_build_reviewer")
    state.setdefault("stages", {})["stage3_build_reviewer"] = {
        "status": "completed",
        "processed": len(items),
        "target": 130,
    }
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"=== Stage 3 Complete ===")
    print(f"Generated: {OUT_HTML} ({len(items)} candidates queued)")


if __name__ == "__main__":
    main()
