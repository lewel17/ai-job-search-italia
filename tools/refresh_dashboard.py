"""Regenerate reports/application-dashboard.html from the tracker in one command.

Zero tokens: this is the scripted version of the refresh step of /html-report, so a
scheduled agent (or you) can rebuild the dashboard without spending a model call.

    python3 tools/refresh_dashboard.py            # writes reports/application-dashboard.html
    python3 tools/refresh_dashboard.py --check    # exit 1 if the current file would change
    python3 tools/refresh_dashboard.py --root examples/demo   # render a different workspace

Logic:
  1. csv.DictReader over job_search_tracker.csv (a missing field becomes "").
  2. For each row, the `- [x]` lines of documents/applications/<slug>/outcome.md become
     `outcome_stages`, where <slug> is the slug of company + role.
  3. JSON with `<` escaped fills __DATA__ / __DATE__ in tools/dashboard_template.html.

Status `withdrawn` lands in its own "Archived" bucket (prepared or withdrawn, never
counted as sent), so it does not inflate the sent and rejected numbers.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
TEMPLATE = REPO / "tools" / "dashboard_template.html"
FIELDS = ["date", "company", "sector", "role", "role_type", "channel", "status", "contact_person",
          "fit_rating", "notes", "cv_file", "cover_letter_file", "source", "deadline"]


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def outcome_index(root: Path) -> dict[str, list[str]]:
    """slug -> ticked stage lines of that application's outcome.md."""
    idx: dict[str, list[str]] = {}
    for f in sorted((root / "documents" / "applications").glob("*/outcome.md")):
        stages = [m.group(1).strip() for m in re.finditer(r"^\s*-\s*\[[xX]\]\s*(.+)$",
                                                          f.read_text(encoding="utf-8"), re.M)]
        idx[slug(f.parent.name)] = stages
    return idx


def stages_for(row: dict, idx: dict[str, list[str]]) -> list[str]:
    key = slug(f"{row['company']} {row['role']}")
    if key in idx:
        return idx[key]
    # fallback: a folder whose slug starts with the company+role slug (truncated names)
    for k, v in idx.items():
        if key and (k.startswith(key) or key.startswith(k)) and len(min(k, key, key=len)) >= 12:
            return v
    return []


def build_data(root: Path = REPO) -> list[dict]:
    tracker = root / "job_search_tracker.csv"
    if not tracker.exists():
        return []
    idx = outcome_index(root)
    rows = []
    with tracker.open(encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            row = {k: (r.get(k) or "") for k in FIELDS}
            row["outcome_stages"] = stages_for(row, idx)
            rows.append(row)
    return rows


def render(date: str, root: Path = REPO) -> str:
    data = json.dumps(build_data(root), ensure_ascii=False).replace("<", "\\u003c")
    return TEMPLATE.read_text(encoding="utf-8").replace("__DATA__", data).replace("__DATE__", date)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=dt.date.today().isoformat())
    ap.add_argument("--root", type=Path, default=REPO, help="workspace to read (default: this repo)")
    ap.add_argument("--out", type=Path, help="default: <root>/reports/application-dashboard.html")
    ap.add_argument("--check", action="store_true", help="compare with the existing file, write nothing")
    a = ap.parse_args()
    root = a.root.resolve()
    out = a.out or root / "reports" / "application-dashboard.html"
    html = render(a.date, root)
    if a.check:
        same = out.exists() and out.read_text(encoding="utf-8") == html
        print("identical" if same else "differs")
        return 0 if same else 1
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    n = html.count('"outcome_stages"')
    print(f"dashboard: {out} ({n} rows, {a.date})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
