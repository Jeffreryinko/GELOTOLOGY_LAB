#!/usr/bin/env python3
"""
fetch_day2_data.py — PMC9489288 HTML 확인 및 Figshare 공개 실험 원자료 2건 조회/다운로드 (AI 호출 0회)
"""
import json
import re
import urllib.error
import urllib.request
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
PAPER_DIR = ROOT_DIR / "02_SOURCE_LIBRARY" / "논문"
DATA_DIR = ROOT_DIR / "08_EXPERIMENTS" / "원본데이터"
UA = "Mozilla/5.0 (X11; Linux x86_64) GelotologyLab/1.1"


def try_fetch(url: str, label: str) -> tuple[int, str]:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            body = resp.read().decode("utf-8", errors="replace")
            print(f"[{label}] HTTP {resp.status}, len={len(body)}, final_url={resp.geturl()}")
            return resp.status, body
    except urllib.error.HTTPError as e:
        print(f"[{label}] HTTPError {e.code}: {e.reason} ({url})")
        return e.code, ""
    except Exception as e:
        print(f"[{label}] Error: {e} ({url})")
        return 0, ""


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    PAPER_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Try PMC9489288 HTML
    print("=== 1. PMC9489288 HTML Check ===")
    code, html = try_fetch("https://pmc.ncbi.nlm.nih.gov/articles/PMC9489288/", "PMC9489288_HTML")
    if code == 200 and len(html) > 5000:
        # Strip scripts/styles and extract readable text
        clean = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", html, flags=re.S | re.I)
        clean = re.sub(r"<[^>]+>", "\n", clean)
        clean = "\n".join(line.strip() for line in clean.splitlines() if line.strip())
        out_path = PAPER_DIR / "PMC9489288_html.txt"
        out_path.write_text(clean, encoding="utf-8")
        print(f"  -> Saved extracted HTML text to {out_path} ({len(clean)} chars)")

    # 2. Figshare 1: Rat 50 kHz private link (https://figshare.com/s/ab8f75ecfdeaea5153b0)
    print("\n=== 2. Figshare 1: Rat 50 kHz ===")
    c1, h1 = try_fetch("https://figshare.com/s/ab8f75ecfdeaea5153b0", "Figshare_Rat_Page")
    if c1 == 200:
        # Find article id or download links in page HTML
        art_ids = set(re.findall(r'"article_id":\s*(\d+)', h1)) or set(re.findall(r'ndownloader\.figshare\.com/files/(\d+)', h1))
        file_ids = set(re.findall(r'ndownloader\.figshare\.com/files/(\d+)', h1))
        lic = re.findall(r'"license":\s*\{[^}]*"name":\s*"([^"]+)"', h1)
        print("  article_ids:", art_ids, "file_ids:", file_ids, "license:", lic)
        (DATA_DIR / "figshare_rat_meta.html").write_text(h1[:30000], encoding="utf-8")
        # Try Figshare API for private article or file download
        for fid in list(file_ids)[:10]:
            furl = f"https://ndownloader.figshare.com/files/{fid}"
            try:
                req = urllib.request.Request(furl, headers={"User-Agent": UA})
                with urllib.request.urlopen(req, timeout=20) as resp:
                    cd = resp.headers.get("Content-Disposition", "")
                    fname_m = re.search(r'filename="?([^";]+)"?', cd)
                    fname = fname_m.group(1) if fname_m else f"rat_file_{fid}"
                    raw = resp.read()
                    (DATA_DIR / fname).write_bytes(raw)
                    print(f"  -> Downloaded {fname} ({len(raw)} bytes)")
            except Exception as e:
                print(f"  -> File {fid} download error: {e}")

    # 3. Figshare 2: Great Ape Playful Teasing collection (10.6084/m9.figshare.c.7043065)
    print("\n=== 3. Figshare 2: Great Ape Collection ===")
    c2, h2 = try_fetch("https://api.figshare.com/v2/collections/7043065", "Figshare_Ape_Collection_API")
    if c2 == 200:
        col_meta = json.loads(h2)
        print("  Title:", col_meta.get("title"), "| License:", col_meta.get("license"))
        (DATA_DIR / "figshare_ape_collection.json").write_text(json.dumps(col_meta, indent=2), encoding="utf-8")
        c2a, h2a = try_fetch("https://api.figshare.com/v2/collections/7043065/articles", "Figshare_Ape_Articles")
        if c2a == 200:
            arts = json.loads(h2a)
            for a in arts:
                print(f"  Article {a.get('id')}: {a.get('title')}")
                c2d, h2d = try_fetch(f"https://api.figshare.com/v2/articles/{a['id']}", f"Ape_Art_{a['id']}")
                if c2d == 200:
                    adet = json.loads(h2d)
                    for f in adet.get("files", []):
                        print(f"    File: {f.get('name')} ({f.get('size')} bytes) -> {f.get('download_url')}")
                        if f.get("size", 0) < 5_000_000 and any(f.get("name", "").lower().endswith(ext) for ext in [".csv", ".tsv", ".xlsx", ".xls", ".txt", ".r", ".rmd", ".json"]):
                            try:
                                raw = urllib.request.urlopen(urllib.request.Request(f["download_url"], headers={"User-Agent": UA}), timeout=20).read()
                                out_f = DATA_DIR / f["name"]
                                out_f.write_bytes(raw)
                                print(f"      -> Downloaded {out_f.name} ({len(raw)} bytes)")
                            except Exception as e:
                                print(f"      -> Download failed: {e}")


if __name__ == "__main__":
    main()
