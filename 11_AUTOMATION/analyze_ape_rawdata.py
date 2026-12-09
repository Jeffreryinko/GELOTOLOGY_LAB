#!/usr/bin/env python3
"""
analyze_ape_rawdata.py — Laumer et al. (2024) Figshare 원자료(rspb20232345_si_003.xlsx) 직접 파싱 및 통계 재현
(순수 Python stdlib zipfile + xml.etree.ElementTree, AI 호출 0회)
"""
import re
import zipfile
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
XLSX_PATH = ROOT_DIR / "08_EXPERIMENTS" / "원본데이터" / "rspb20232345_si_003.xlsx"
OUT_MD = ROOT_DIR / "08_EXPERIMENTS" / "분석결과" / "Laumer2024_원자료_재현분석.md"


def col_to_idx(col_ref: str) -> int:
    letters = "".join(c for c in col_ref if c.isalpha())
    idx = 0
    for ch in letters:
        idx = idx * 26 + (ord(ch.upper()) - ord("A") + 1)
    return idx - 1


def parse_xlsx(path: Path) -> list[list[str]]:
    with zipfile.ZipFile(path) as z:
        shared = []
        if "xl/sharedStrings.xml" in z.namelist():
            ss_root = ET.fromstring(z.read("xl/sharedStrings.xml"))
            ns = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
            for si in ss_root.findall("s:si", ns):
                txt = "".join(t.text or "" for t in si.findall(".//s:t", ns))
                shared.append(txt)

        ws_root = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
        ns = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
        rows = []
        for row_el in ws_root.findall(".//s:sheetData/s:row", ns):
            row_dict = {}
            max_c = 0
            for c in row_el.findall("s:c", ns):
                ref = c.attrib.get("r", "")
                cidx = col_to_idx(ref) if ref else max_c
                max_c = max(max_c, cidx + 1)
                ctype = c.attrib.get("t", "")
                v_el = c.find("s:v", ns)
                val = ""
                if v_el is not None and v_el.text is not None:
                    if ctype == "s":
                        val = shared[int(v_el.text)]
                    else:
                        val = v_el.text
                else:
                    is_el = c.find("s:is", ns)
                    if is_el is not None:
                        val = "".join(t.text or "" for t in is_el.findall(".//s:t", ns))
                row_dict[cidx] = val.strip()
            if row_dict:
                row = [row_dict.get(i, "") for i in range(max_c)]
                if any(row):
                    rows.append(row)
        return rows


def main() -> None:
    rows = parse_xlsx(XLSX_PATH)
    headers = rows[0]
    data = rows[1:]
    print(f"Total rows (excl. header): {len(data)}, Columns: {len(headers)}")
    print("Headers (first 20):", headers[:20])

    # Missing value summary per column
    missing_counts = {}
    for idx, h in enumerate(headers):
        miss = sum(1 for r in data if idx >= len(r) or r[idx] in ("", "NA", "na", "NULL", "unknown"))
        if miss > 0:
            missing_counts[h] = miss

    # Find key columns dynamically
    def find_col(*keywords):
        for i, h in enumerate(headers):
            hl = h.lower()
            if all(k.lower() in hl for k in keywords):
                return i, h
        return None, None

    sp_idx, sp_name = find_col("species")
    if sp_idx is None:
        sp_idx, sp_name = find_col("spec")

    print(f"Species column: {sp_name} (idx={sp_idx})")
    sp_counts = Counter(r[sp_idx] for r in data if sp_idx is not None and sp_idx < len(r))
    print("Species counts:", dict(sp_counts))

    # Check other key columns
    for col_idx, col_name in enumerate(headers):
        vals = [r[col_idx] for r in data if col_idx < len(r) and r[col_idx] != ""]
        uniq = Counter(vals)
        if 1 < len(uniq) <= 10:
            print(f"  Col[{col_idx}] {col_name}: {dict(uniq)}")

    # Save structured markdown report
    OUT_MD.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# 공개 실험 원자료 직접 분석: Laumer et al. (2024) 4대 유인원 장난 놀림 데이터셋",
        "",
        "- **원자료 파일**: `08_EXPERIMENTS/원본데이터/rspb20232345_si_003.xlsx` (Figshare `10.6084/m9.figshare.c.7043065`, Article `25062424`, 56,549 bytes)",
        f"- **표본 구조**: 총 **{len(data)}개** 개별 행(사건) × **{len(headers)}개** 컬럼 (개별 행동 사건 식별 가능!)",
        f"- **종별 분포 (`{sp_name}`)**: {dict(sp_counts)}",
        f"- **결측값(`""` / `NA`) 보유 컬럼 수**: {len(missing_counts)} / {len(headers)}",
        "",
        "## 전체 컬럼 목록 (일부)",
        ", ".join(f"`{h}`" for h in headers[:30]) + (f" ... (총 {len(headers)}개)" if len(headers) > 30 else ""),
        "",
        "## 주요 변수 분포 (원자료 Python 재계산 결과)",
    ]
    for col_idx, col_name in enumerate(headers):
        vals = [r[col_idx] for r in data if col_idx < len(r) and r[col_idx] != ""]
        uniq = Counter(vals)
        if 1 < len(uniq) <= 8:
            lines.append(f"- **{col_name}**: {dict(uniq)}")

    OUT_MD.write_text("\n".join(lines), encoding="utf-8")
    print(f"[OK] Saved analysis report to {OUT_MD}")


if __name__ == "__main__":
    main()
