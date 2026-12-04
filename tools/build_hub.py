"""Build the "Hub agenti" page: reports/hub.html (zero tokens).

    python3 tools/build_hub.py                       # writes reports/hub.html
    python3 tools/build_hub.py --json                # prints the data instead
    python3 tools/build_hub.py --root examples/demo  # render another workspace (e.g. the demo)

Inputs (all optional: a missing file just leaves its panel empty):
  reports/agent_runs.jsonl              one line per agent run (written by tools/agent_log.py)
  job_search_tracker.csv                funnel, drafted applications, target-company status
  documents/applications/*/outcome.md   interview stages (same logic as the dashboard)
  documents/target_companies.md         your target companies, in a "## Tabella riassuntiva" table
                                        (see examples/target_companies.example.md)
  documents/outreach_log.md             who you contacted at each target company
Template: tools/hub_template.html (__HUB__ and __DATE__ placeholders).

The idea: agents prepare, the human approves. Every "to approve" item an agent logs, and
every tracker row still `drafted`, shows up in one queue. Nothing is sent from here.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from refresh_dashboard import build_data  # noqa: E402  same tracker + outcome logic as the dashboard

REPO = Path(__file__).resolve().parent.parent
TEMPLATE = REPO / "tools" / "hub_template.html"
TABLE_HEADING = "## Tabella riassuntiva"

# The team. `id` is the --agent name used in agent_runs.jsonl. Edit freely: rename agents,
# change models or schedules. `max_gap_h` turns the card red when a scheduled agent has
# not logged a run for that many hours (usually: it is stuck on a permission prompt).
AGENTS = [
    {"id": "direttore", "name": "Direttore", "model": "opus", "kind": "chat",
     "role": "La chat principale. Decisioni, trattative, testi importanti.",
     "schedule": "Quando scrivi tu"},
    {"id": "postino", "name": "Postino", "model": "haiku", "kind": "auto",
     "role": "Legge Gmail, aggiorna tracker e outcome.md, rigenera il dashboard. Segnala solo colloqui, offerte e risposte di persone.",
     "schedule": "Ogni giorno alle 8:00 e alle 18:00", "max_gap_h": 14},
    {"id": "scout", "name": "Scout", "model": "haiku", "kind": "auto",
     "role": "Cerca annunci nelle aziende target e nella tua famiglia di ruoli.",
     "schedule": "Ogni mattina alle 7:30", "max_gap_h": 26},
    {"id": "valutatore", "name": "Valutatore", "model": "sonnet", "kind": "auto",
     "role": "Dà un punteggio a quello che trova lo Scout e tiene solo il fit 75 o più.",
     "schedule": "Dentro il giro dello Scout", "max_gap_h": 26},
    {"id": "revisore", "name": "Revisore", "model": "sonnet", "kind": "on-demand",
     "role": "Fa da recruiter: critica CV e lettera prima dell'invio (/apply).",
     "schedule": "Quando prepari una candidatura"},
    {"id": "coach", "name": "Coach colloqui", "model": "opus", "kind": "session",
     "role": "Preparazione, simulazioni e debrief dei colloqui (/interview).",
     "schedule": "Quando hai un colloquio"},
    {"id": "script", "name": "Script Python", "model": "0 token", "kind": "script",
     "role": "Dashboard, Hub, PDF, trascrizioni delle call. Lavoro meccanico, gratis.",
     "schedule": "Lanciati dagli altri agenti"},
]

RANK = {"offer": 6, "hired": 7, "interview": 5, "applied": 4, "rejected": 3, "no_response": 3,
        "drafted": 2, "withdrawn": 1}


def load_runs(root: Path) -> list[dict]:
    path = root / "reports" / "agent_runs.jsonl"
    if not path.exists():
        return []
    runs = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            try:
                runs.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return sorted(runs, key=lambda r: r.get("ts", ""))


def clean(cell: str) -> str:
    return re.sub(r"\*\*", "", cell).strip()


def load_targets(root: Path) -> list[dict]:
    """Rows of the summary table: # | Azienda | Ruolo | RAL | Selezione | Contatti | Prossimo passo | Priorità."""
    path = root / "documents" / "target_companies.md"
    if not path.exists():
        return []
    text = path.read_text(encoding="utf-8")
    if TABLE_HEADING not in text:
        return []
    table = text.split(TABLE_HEADING, 1)[1].split("\n## ", 1)[0]
    out = []
    for line in table.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 8 and cells[0].isdigit():
            out.append({"n": int(cells[0]), "company": clean(cells[1]), "role": clean(cells[2]),
                        "pay": clean(cells[3]), "contacts": clean(cells[5]), "next": clean(cells[6]),
                        "priority": int(re.sub(r"\D", "", cells[7]) or 3)})
    return out


def load_outreach(root: Path) -> list[dict]:
    """Rows of the outreach log: Data | Azienda | Dimensione | Persona | Ruolo | Canale | Risposta."""
    path = root / "documents" / "outreach_log.md"
    rows = []
    if not path.exists():
        return rows
    for line in path.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 7 and re.match(r"\d{4}-\d{2}-\d{2}", cells[0]):
            rows.append({"date": cells[0], "company": cells[1], "person": cells[3],
                         "reply": clean(cells[6])})
    return rows


def key_of(name: str) -> re.Pattern:
    """Match a target company in free-text tracker rows by the first word of its name."""
    base = re.split(r"[ ,(]", name.replace(".ai", ""))[0].lower()
    return re.compile(rf"\b{re.escape(base)}\b", re.I)


def target_status(targets, rows, outreach) -> None:
    for t in targets:
        pat = key_of(t["company"])
        mine = [r for r in rows if pat.search(r["company"])]
        best = max(mine, key=lambda r: (RANK.get(r["status"].lower(), 0), r["date"]), default=None)
        t["apps"] = len(mine)
        t["status"] = best["status"].lower() if best else ""
        t["status_role"] = best["role"] if best else ""
        touched = [o for o in outreach if pat.search(o["company"])]
        t["outreach"] = [{"date": o["date"], "person": o["person"], "reply": o["reply"]} for o in touched]


def reached_interview(r: dict) -> bool:
    s = r["status"].lower()
    return s in ("interview", "offer", "hired") or any("interview" in x.lower() or "colloquio" in x.lower()
                                                       for x in r["outcome_stages"])


def funnel(rows) -> dict:
    sent = [r for r in rows if r["status"].lower() not in ("drafted", "withdrawn")]
    replies = [r for r in sent if r["status"].lower() in ("rejected", "interview", "offer", "hired")
               or reached_interview(r)]
    return {"sent": len(sent), "replies": len(replies),
            "interviews": sum(reached_interview(r) for r in sent),
            "offers": sum(r["status"].lower() in ("offer", "hired") for r in sent)}


def build(date: str, root: Path = REPO, now: dt.datetime | None = None) -> dict:
    now = now or dt.datetime.now().astimezone()
    rows = build_data(root)
    runs = load_runs(root)
    dismissed = {r["dismiss"] for r in runs if r.get("dismiss")}
    runs = [r for r in runs if not r.get("dismiss")]
    last = {}
    for r in runs:
        last[r.get("agent", "")] = r
    agents = []
    queue = []
    for a in AGENTS:
        lr = last.get(a["id"])
        late = False
        if a.get("max_gap_h") and lr:
            try:
                age = now - dt.datetime.fromisoformat(lr["ts"])
                late = age.total_seconds() > a["max_gap_h"] * 3600
            except (KeyError, ValueError, TypeError):
                late = False
        agents.append({**a, "late": late, "last": lr and {"ts": lr.get("ts", ""), "status": lr.get("status", "ok"),
                                           "summary": lr.get("summary", ""), "flags": lr.get("flags", []),
                                           "pending": len(lr.get("to_approve", []))},
                       "runs": sum(1 for r in runs if r.get("agent") == a["id"])})
        for it in (lr or {}).get("to_approve", []):
            if it.get("title") in dismissed:
                continue
            queue.append({**it, "from": a["name"], "ts": lr.get("ts", "")})
    for r in rows:
        if r["status"].lower() == "drafted":
            queue.append({"type": "application", "title": f"{r['company']} · {r['role']}",
                          "detail": "Candidatura preparata nel tracker, non ancora inviata",
                          "link": r["source"] if r["source"].startswith("http") else "",
                          "from": "Tracker", "ts": r["date"]})
    targets = load_targets(root)
    target_status(targets, rows, load_outreach(root))
    flags = [{"from": a["name"], "text": f, "ts": a["last"]["ts"]}
             for a in agents if a["last"] for f in a["last"]["flags"]
             if not any(d in f for d in dismissed)]
    recent = [{"ts": r.get("ts", ""), "agent": r.get("agent", ""), "model": r.get("model", ""),
               "status": r.get("status", "ok"), "summary": r.get("summary", "")} for r in runs[-12:]][::-1]
    return {"date": date, "agents": agents, "queue": queue, "flags": flags, "targets": targets,
            "funnel": funnel(rows), "recent": recent}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=dt.datetime.now().strftime("%Y-%m-%d %H:%M"))
    ap.add_argument("--root", type=Path, default=REPO, help="workspace to read (default: this repo)")
    ap.add_argument("--out", type=Path, help="default: <root>/reports/hub.html")
    ap.add_argument("--json", action="store_true", help="print the data instead of writing the page")
    a = ap.parse_args()
    root = a.root.resolve()
    data = build(a.date, root)
    if a.json:
        print(json.dumps(data, ensure_ascii=False, indent=1))
        return 0
    out = a.out or root / "reports" / "hub.html"
    blob = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    html = TEMPLATE.read_text(encoding="utf-8").replace("__HUB__", blob).replace("__DATE__", a.date)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    f = data["funnel"]
    print(f"hub: {out} · {len(data['queue'])} da approvare · funnel {f['sent']}/{f['replies']}/"
          f"{f['interviews']}/{f['offers']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
