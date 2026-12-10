#!/usr/bin/env python3
"""
run_queue.py — V4.0 자율 연구 작업 대기열 실행기, 품질 검증기 및 GitHub Pages 자동 배포기
"""
import argparse
import sqlite3
import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DB_PATH = ROOT_DIR / "12_DATABASE" / "gelotology.sqlite"


def get_next_pending(conn: sqlite3.Connection):
    rows = conn.execute(
        "SELECT * FROM research_tasks WHERE status = 'PENDING' ORDER BY priority ASC, task_id ASC"
    ).fetchall()
    completed = {r[0] for r in conn.execute("SELECT task_id FROM research_tasks WHERE status = 'COMPLETED'").fetchall()}
    for r in rows:
        dep = r["depends_on"]
        if not dep or dep in completed:
            return dict(r)
    return None


def run_quality_gate_and_export(push: bool = False) -> int:
    for script in ["validate_schema.py", "full_integrity_audit.py", "export_static_site.py"]:
        res = subprocess.run([sys.executable, str(ROOT_DIR / "11_AUTOMATION" / script)], cwd=ROOT_DIR)
        if res.returncode != 0:
            print(f"[FAIL] Quality gate failed at {script}")
            return res.returncode
    if push:
        subprocess.run(["git", "add", "-A"], cwd=ROOT_DIR, check=True)
        diff = subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=ROOT_DIR)
        if diff.returncode != 0:
            subprocess.run(["git", "commit", "-m", "Auto-deploy: V4.0 research batch verified & exported to docs/"], cwd=ROOT_DIR, check=True)
            subprocess.run(["git", "push", "origin", "main"], cwd=ROOT_DIR, check=True)
            print("[OK] Pushed verified research & static site to origin/main (GitHub Pages).")
        else:
            print("[OK] Working tree clean; nothing new to push.")
    return 0


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--next", action="store_true", help="Show next runnable PENDING task")
    parser.add_argument("--verify-and-deploy", action="store_true", help="Run full quality gate, export docs/, and push to GitHub")
    args = parser.parse_args()

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    if args.next:
        nxt = get_next_pending(conn)
        print("Next runnable task:", nxt if nxt else "None (all unblocked tasks completed)")
    conn.close()

    if args.verify_and_deploy:
        sys.exit(run_quality_gate_and_export(push=True))


if __name__ == "__main__":
    main()
