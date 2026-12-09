#!/usr/bin/env python3
"""
acquire_fulltext.py — PMC / Europe PMC / PubMed / Crossref 기반 초록·전문 확보 파이프라인 (AI 호출 0회)
- HTTP 429 시 Retry-After 헤더 및 지수 백오프 준수
- 로컬 캐시(02_SOURCE_LIBRARY/논문/) 우선 확인하여 중복 요청 방지
- 유료 장벽 등으로 전문 확보 불가 시 사유를 access_notes에 정확히 기록
"""
import json
import sqlite3
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DB_PATH = ROOT_DIR / "12_DATABASE" / "gelotology.sqlite"
PAPER_DIR = ROOT_DIR / "02_SOURCE_LIBRARY" / "논문"
CACHE_DIR = ROOT_DIR / "02_SOURCE_LIBRARY" / "출처메타데이터"
USER_AGENT = "GelotologyLab/1.1 (mailto:research@gelotology.local)"

PRIORITY_PAPERS = [
    {
        "source_id": "SRC-PRI-01",
        "title": "Laughter Punctuates Speech: Linguistic, Social and Gender Contexts of Laughter",
        "authors": "Robert R. Provine",
        "year": 1993,
        "venue": "Ethology",
        "doi": "10.1111/j.1439-0310.1993.tb00478.x",
        "url": "https://doi.org/10.1111/j.1439-0310.1993.tb00478.x",
        "pmid": None,
        "pmcid": None,
    },
    {
        "source_id": "SRC-PRI-02",
        "title": "The functional anatomy of humor: segregating cognitive and affective components",
        "authors": "Vinod Goel, Raymond J. Dolan",
        "year": 2001,
        "venue": "Nature Neuroscience",
        "doi": "10.1038/85076",
        "url": "https://www.nature.com/articles/nn0301_237",
        "pmid": "11224538",
        "pmcid": None,
    },
    {
        "source_id": "SRC-PRI-03",
        "title": "'Laughing' rats and the evolutionary antecedents of human joy?",
        "authors": "Jaak Panksepp, Jeff Burgdorf",
        "year": 2003,
        "venue": "Physiology & Behavior",
        "doi": "10.1016/s0031-9384(03)00159-8",
        "url": "https://pubmed.ncbi.nlm.nih.gov/12954448/",
        "pmid": "12954448",
        "pmcid": None,
    },
    {
        "source_id": "SRC-PRI-04",
        "title": "Benign Violations: Making Immoral Behavior Funny",
        "authors": "A. Peter McGraw, Caleb Warren",
        "year": 2010,
        "venue": "Psychological Science",
        "doi": "10.1177/0956797610376073",
        "url": "https://doi.org/10.1177/0956797610376073",
        "pmid": "20587696",
        "pmcid": None,
    },
    {
        "source_id": "SRC-PRI-05",
        "title": "Rat 50 kHz Calls Reflect Graded Tickling-Induced Positive Emotion",
        "authors": "Unknown (verify via PMC)",
        "year": 2020,
        "venue": "PMC",
        "doi": None,
        "url": "https://pmc.ncbi.nlm.nih.gov/articles/PMC7533284/",
        "pmid": None,
        "pmcid": "PMC7533284",
    },
    {
        "source_id": "SRC-PRI-06",
        "title": "Who's Laughing? Play, Tickling and Ultrasonic Vocalizations in Rats",
        "authors": "Unknown (verify via PMC)",
        "year": 2022,
        "venue": "PMC",
        "doi": None,
        "url": "https://pmc.ncbi.nlm.nih.gov/articles/PMC9489288/",
        "pmid": None,
        "pmcid": "PMC9489288",
    },
    {
        "source_id": "SRC-PRI-07",
        "title": "Spontaneous Playful Teasing in Four Great Ape Species",
        "authors": "Isabelle B. Laumer et al.",
        "year": 2024,
        "venue": "Proceedings of the Royal Society B",
        "doi": None,
        "url": "https://pmc.ncbi.nlm.nih.gov/articles/PMC10864999/",
        "pmid": None,
        "pmcid": "PMC10864999",
    },
]


def polite_get(url: str, max_retries: int = 3) -> bytes:
    delay = 1.5
    for attempt in range(max_retries):
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                return resp.read()
        except urllib.error.HTTPError as e:
            if e.code == 429:
                ra = e.headers.get("Retry-After")
                wait = float(ra) if ra and ra.isdigit() else delay * (2 ** attempt)
                print(f"  [429] Waiting {wait}s per server Retry-After/backoff...")
                time.sleep(wait)
                continue
            raise
        except Exception:
            if attempt < max_retries - 1:
                time.sleep(delay * (2 ** attempt))
                continue
            raise
    raise RuntimeError(f"Failed after {max_retries} retries: {url}")


def fetch_pubmed_abstract(pmid: str) -> dict:
    cache_file = CACHE_DIR / f"pmid_{pmid}.xml"
    if cache_file.exists():
        xml_bytes = cache_file.read_bytes()
    else:
        url = f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pubmed&id={pmid}&retmode=xml"
        xml_bytes = polite_get(url)
        cache_file.write_bytes(xml_bytes)
        time.sleep(0.5)
    root = ET.fromstring(xml_bytes)
    title = "".join(root.find(".//ArticleTitle").itertext()) if root.find(".//ArticleTitle") is not None else ""
    abs_parts = ["".join(el.itertext()) for el in root.findall(".//AbstractText")]
    abstract = "\n".join(abs_parts).strip()
    return {"title": title, "abstract": abstract}


def fetch_europepmc_meta(query: str) -> dict | None:
    params = urllib.parse.urlencode({"query": query, "format": "json", "resultType": "core", "pageSize": 1})
    url = f"https://www.ebi.ac.uk/europepmc/webservices/rest/search?{params}"
    data = json.loads(polite_get(url).decode("utf-8"))
    results = data.get("resultList", {}).get("result", [])
    return results[0] if results else None


def fetch_pmc_fulltext(pmcid: str) -> tuple[str, Path]:
    xml_path = PAPER_DIR / f"{pmcid}.xml"
    txt_path = PAPER_DIR / f"{pmcid}.txt"
    if not xml_path.exists():
        url = f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pmc&id={pmcid}&retmode=xml"
        xml_bytes = polite_get(url)
        xml_path.write_bytes(xml_bytes)
        time.sleep(0.6)
    else:
        xml_bytes = xml_path.read_bytes()

    root = ET.fromstring(xml_bytes)
    # Extract clean structured text
    lines = []
    title_el = root.find(".//article-title")
    if title_el is not None:
        lines.append("# " + "".join(title_el.itertext()).strip())
    abs_el = root.find(".//abstract")
    if abs_el is not None:
        lines.append("\n## ABSTRACT\n" + " ".join("".join(abs_el.itertext()).split()))
    body_el = root.find(".//body")
    if body_el is not None:
        for sec in body_el.findall("./sec"):
            sec_title = sec.find("./title")
            if sec_title is not None:
                lines.append("\n## " + "".join(sec_title.itertext()).strip())
            for p in sec.findall(".//p"):
                lines.append(" ".join("".join(p.itertext()).split()))
        if not body_el.findall("./sec"):
            for p in body_el.findall(".//p"):
                lines.append(" ".join("".join(p.itertext()).split()))
    # Extract table captions & footnotes
    for tw in root.findall(".//table-wrap"):
        tid = tw.attrib.get("id", "table")
        cap = tw.find(".//caption")
        cap_txt = " ".join("".join(cap.itertext()).split()) if cap is not None else ""
        lines.append(f"\n[TABLE {tid}] {cap_txt}")
    for fig in root.findall(".//fig"):
        fid = fig.attrib.get("id", "fig")
        cap = fig.find(".//caption")
        cap_txt = " ".join("".join(cap.itertext()).split()) if cap is not None else ""
        lines.append(f"\n[FIG {fid}] {cap_txt}")

    full_text = "\n".join(lines)
    txt_path.write_text(full_text, encoding="utf-8")
    return full_text, txt_path


def main() -> None:
    PAPER_DIR.mkdir(parents=True, exist_ok=True)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    today = datetime.now().strftime("%Y-%m-%d")

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")

    for p in PRIORITY_PAPERS:
        sid = p["source_id"]
        print(f"Processing {sid}: {p['title'][:50]}...")
        abstract = ""
        license_info = "unknown"
        status = "METADATA_VERIFIED"
        access_scope = "abstract_only"
        ft_path_str = None
        access_notes = ""
        authors = p["authors"]
        year = p["year"]
        venue = p["venue"]
        doi = p["doi"]
        title = p["title"]

        if p["pmcid"]:
            epmc = fetch_europepmc_meta(f"PMCID:{p['pmcid']}")
            if epmc:
                title = epmc.get("title") or title
                authors = epmc.get("authorString") or authors
                year = int(epmc["pubYear"]) if epmc.get("pubYear") else year
                venue = epmc.get("journalTitle") or venue
                doi = epmc.get("doi") or doi
                abstract = epmc.get("abstractText") or ""
                license_info = epmc.get("license") or "PMC Open Access"
            ft_text, ft_path = fetch_pmc_fulltext(p["pmcid"])
            ft_path_str = str(ft_path)
            if len(ft_text) > 1000:
                status = "FULLTEXT_ACQUIRED"
                access_scope = "full_text_verified"
                access_notes = f"Open Access full text acquired from NCBI PMC ({p['pmcid']}), {len(ft_text)} chars."
            else:
                status = "ABSTRACT_REVIEWED"
                access_notes = "PMC XML returned minimal text; abstract reviewed."
        else:
            # Non-PMC priority papers: check PubMed or EuropePMC for abstract & OA availability
            if p["pmid"]:
                pm = fetch_pubmed_abstract(p["pmid"])
                abstract = pm.get("abstract", "")
                if abstract:
                    status = "ABSTRACT_REVIEWED"
            epmc_q = f'DOI:"{doi}"' if doi else f'TITLE:"{title}"'
            epmc = fetch_europepmc_meta(epmc_q)
            if epmc:
                if not abstract:
                    abstract = epmc.get("abstractText") or ""
                    if abstract:
                        status = "ABSTRACT_REVIEWED"
                is_oa = epmc.get("isOpenAccess") == "Y"
                license_info = epmc.get("license") or ("Open Access" if is_oa else "Subscription / Paywalled")
                access_notes = f"EuropePMC isOpenAccess={is_oa}; full text not open-access in PMC/EuropePMC (paywalled publisher site)."
            else:
                access_notes = "Publisher paywall / no open-access full text in EuropePMC."

        existing_row = None
        if doi:
            existing_row = conn.execute("SELECT source_id FROM sources WHERE doi = ?", (doi,)).fetchone()
        target_sid = existing_row[0] if existing_row else sid

        conn.execute(
            """INSERT INTO sources
               (source_id, title, authors, year, venue, doi, url, source_type, access_scope, citation_text,
                notes, source_status, license, verified_date, abstract_text, fulltext_path, access_notes)
               VALUES (?, ?, ?, ?, ?, ?, ?, 'paper', ?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(source_id) DO UPDATE SET
                 title=excluded.title, authors=excluded.authors, year=excluded.year, venue=excluded.venue,
                 doi=COALESCE(excluded.doi, sources.doi), access_scope=excluded.access_scope,
                 source_status=excluded.source_status, license=excluded.license,
                 verified_date=excluded.verified_date, abstract_text=excluded.abstract_text,
                 fulltext_path=excluded.fulltext_path, access_notes=excluded.access_notes""",
            (
                target_sid, title, authors, year, venue, doi, p["url"], access_scope,
                f"{authors} ({year}). {title}. {venue}.",
                "Priority literature (Day 01 Audit)",
                status, license_info, today, abstract, ft_path_str, access_notes,
            ),
        )
        print(f"  -> {target_sid} status={status}, license={license_info}, abs_len={len(abstract)}")

    conn.commit()
    conn.close()
    print("[OK] Priority 7 papers processed.")


if __name__ == "__main__":
    main()
