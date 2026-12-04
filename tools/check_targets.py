"""Read the open roles of your target companies straight from their job boards (zero tokens).

    python3 tools/check_targets.py              # markdown summary, remembers what it has seen
    python3 tools/check_targets.py --json       # same data as JSON
    python3 tools/check_targets.py --dry-run    # do not update the seen-state

Sources live in documents/target_careers.json (start from examples/target_careers.example.json).
Every URL passes tools/robots_check.py first; a source whose robots.txt says no (or cannot be
confirmed) is reported as "non raggiungibile", never fetched. Companies with kind "manual" are
listed for the Scout agent to check by hand.

A role is "in famiglia" when its title matches the role family and none of the exclusions.
The defaults below fit a junior business/operations profile; override them with "family" and
"exclude" regexes at the top level of target_careers.json. The Scout scores those roles.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urljoin

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "documents" / "target_careers.json"
STATE = ROOT / "reports" / "target_jobs_seen.json"
UA = "Mozilla/5.0 (compatible; ai-job-search target check)"

FAMILY = re.compile(
    r"founder|founders|chief of staff|bizops|business operations|strategy|special projects|"
    r"project (coordinator|manager)|program (coordinator|manager)|operations|ops\b|"
    r"business analyst|process analyst|implementation|onboarding|functional|consultant|"
    r"customer success|adoption|deployment|solutions|graduate|junior|associate|analyst|"
    r"area manager|automation|excellence", re.I)
EXCLUDE = re.compile(
    r"senior|\bsr\b|head of|director|\bvp\b|principal|staff engineer|lead\b|"
    r"sales development|\bsdr\b|\bbdr\b|account executive|\bae\b|inside sales|"
    r"payroll|accountant|accounting|bookkeep|tax\b|legal counsel|"
    r"engineer|developer|designer|intern\b|internship|stage\b|tirocin|"
    r"accounts payable|treasury|finance|marketing|media (buying|planner)|customer care|"
    r"(french|german|dutch|mandarin|korean|portuguese|icelandic|japanese|swedish|polish)[ -]?(speak|native)|"
    r"\b(dach|nordics|middle east|india)\b", re.I)
MANAGER_OK = re.compile(r"junior|graduate|area|shift|associate", re.I)


def in_family(title: str, family: re.Pattern = FAMILY, exclude: re.Pattern = EXCLUDE) -> bool:
    if not family.search(title) or exclude.search(title):
        return False
    # "Manager" titles want years of experience, except graduate/junior schemes
    return not re.search(r"\bmanager\b", title, re.I) or bool(MANAGER_OK.search(title))


def robots_ok(url: str) -> bool:
    r = subprocess.run([sys.executable, str(ROOT / "tools" / "robots_check.py"), url],
                       capture_output=True, text=True, timeout=60)
    return r.returncode == 0


def get(url: str) -> str:
    # curl, not urllib: some system Pythons on macOS ship without a CA bundle
    r = subprocess.run(["curl", "-sSL", "--fail", "-m", "25", "-A", UA, url],
                       capture_output=True, timeout=40)
    if r.returncode:
        raise RuntimeError(r.stderr.decode("utf-8", "replace").strip() or f"curl exit {r.returncode}")
    return r.stdout.decode("utf-8", "replace")


def loc_ok(loc: str, wanted: list[str] | None) -> bool:
    return not wanted or not loc or any(w in loc.lower() for w in wanted)


def parse(src: dict, body: str) -> list[dict]:
    kind, jobs = src["kind"], []
    if kind == "ashby":
        for j in json.loads(body).get("jobs", []):
            if j.get("isListed", True):
                jobs.append({"title": j.get("title", ""), "location": j.get("location", "") or "",
                             "url": j.get("jobUrl") or j.get("applyUrl", "")})
    elif kind == "greenhouse":
        for j in json.loads(body).get("jobs", []):
            jobs.append({"title": j.get("title", ""), "location": (j.get("location") or {}).get("name", ""),
                         "url": j.get("absolute_url", "")})
    elif kind == "teamtailor_rss":
        root = ET.fromstring(body)
        for it in root.iter("item"):
            locs = [e.text or "" for e in it.iter() if e.tag.endswith("city") or e.tag.endswith("name")]
            jobs.append({"title": (it.findtext("title") or "").strip(), "location": ", ".join(l for l in locs if l),
                         "url": (it.findtext("link") or "").strip()})
    elif kind == "html_links":
        seen = set()
        for href, text in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', body, re.S | re.I):
            if src["link_contains"] not in href or href.endswith((".avif", ".png", ".jpg")):
                continue
            url = urljoin(src["url"], html.unescape(href))
            if url in seen or url.rstrip("/") == src["url"].rstrip("/"):
                continue
            seen.add(url)
            title = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html.unescape(text))).strip()
            if not title or len(title) > 120:
                slug = url.rstrip("/").split("/")[-1]
                title = re.sub(r"[-_]+", " ", re.sub(r"-\d+$", "", slug)).strip().capitalize()
            jobs.append({"title": title, "location": "", "url": url})
    return [j for j in jobs if j["title"] and loc_ok(j["location"], src.get("locations"))]


def run(dry: bool) -> dict:
    full = json.loads(CONFIG.read_text(encoding="utf-8"))
    cfg = full["companies"]
    family = re.compile(full["family"], re.I) if full.get("family") else FAMILY
    exclude = re.compile(full["exclude"], re.I) if full.get("exclude") else EXCLUDE
    seen = json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {}
    first_run = not STATE.exists()
    out = []
    for src in cfg:
        row = {"company": src["company"], "priority": src["priority"], "kind": src["kind"], "url": src["url"],
               "status": "ok", "total": 0, "family": [], "new": []}
        if src["kind"] == "manual":
            row.update(status="manuale", note=src.get("why", ""))
            out.append(row)
            continue
        if not robots_ok(src.get("robots_url", src["url"])):
            row.update(status="non raggiungibile", note="robots.txt non lo permette")
            out.append(row)
            continue
        try:
            jobs = parse(src, get(src["url"]))
        except Exception as e:  # network, HTTP or parse error: report it, keep going
            row.update(status="non raggiungibile", note=f"{type(e).__name__}: {str(e)[:80]}")
            out.append(row)
            continue
        row["total"] = len(jobs)
        fam = [j for j in jobs if in_family(j["title"], family, exclude)]
        known = set(seen.get(src["company"], []))
        row["family"] = fam
        row["new"] = [] if first_run else [j for j in fam if j["url"] not in known]
        seen[src["company"]] = sorted(known | {j["url"] for j in jobs})
        out.append(row)
    if not dry:
        STATE.parent.mkdir(parents=True, exist_ok=True)
        STATE.write_text(json.dumps(seen, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"first_run": first_run, "companies": out}


def markdown(data: dict) -> str:
    lines = ["# Aziende target: ruoli aperti (script, 0 token)", ""]
    if data["first_run"]:
        lines += ["Primo giro: tutto quello che c'è oggi conta come già visto. Dal prossimo giro, 'NUOVO' segna i ruoli appena comparsi.", ""]
    for c in sorted(data["companies"], key=lambda c: (c["priority"], c["company"])):
        head = f"- **{c['company']}** (P{c['priority']}): "
        if c["status"] != "ok":
            lines.append(head + f"{c['status']}" + (f" ({c.get('note')})" if c.get("note") else "") + f" · {c['url']}")
            continue
        lines.append(head + f"{c['total']} ruoli aperti, {len(c['family'])} nella tua famiglia")
        new_urls = {j["url"] for j in c["new"]}
        for j in c["family"]:
            tag = "NUOVO · " if j["url"] in new_urls else ""
            loc = f" ({j['location']})" if j["location"] else ""
            lines.append(f"  - {tag}{j['title']}{loc} · {j['url']}")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if not CONFIG.exists():
        print(f"Manca {CONFIG.relative_to(ROOT)}: copia examples/target_careers.example.json e mettici le tue aziende.")
        return 1
    data = run(a.dry_run)
    print(json.dumps(data, ensure_ascii=False, indent=1) if a.json else markdown(data))
    return 0


if __name__ == "__main__":
    sys.exit(main())
