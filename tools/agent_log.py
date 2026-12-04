"""Append one agent run to reports/agent_runs.jsonl (the Hub's run log).

Every agent (Postino, Scout, Valutatore, ...) calls this once, at the end of its run:

    python3 tools/agent_log.py --agent postino --model haiku \
        --summary "3 mail lette, 1 colloquio fissato (Acme)" \
        --flag "Colloquio Acme giovedì 11:00" \
        --approve '{"type":"email","title":"Rispondere ad Acme","detail":"bozza pronta"}'

--flag and --approve can repeat. An --approve item is JSON with:
  type   application | linkedin | email | other
  title  one line, what the user approves
  detail optional, where the draft is / why
  link   optional, an https URL or a repo path

Clear one queue item by hand (e.g. the mail was already answered):

    python3 tools/agent_log.py --dismiss "Rispondere ad Acme"

The newest run of each agent defines that agent's open "da approvare" items in the Hub,
so a run with nothing pending clears that agent's queue.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
TYPES = {"application", "linkedin", "email", "other"}


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dismiss", help="title of a 'da approvare' item to remove from the Hub")
    ap.add_argument("--agent")
    ap.add_argument("--model")
    ap.add_argument("--summary")
    ap.add_argument("--status", default="ok", choices=["ok", "partial", "error"])
    ap.add_argument("--flag", action="append", default=[], help="something the user must know")
    ap.add_argument("--approve", action="append", default=[], help="JSON item waiting for approval")
    ap.add_argument("--root", type=Path, default=REPO, help="workspace (default: this repo)")
    a = ap.parse_args(argv)
    log = a.root.resolve() / "reports" / "agent_runs.jsonl"
    log.parent.mkdir(parents=True, exist_ok=True)
    now = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    if a.dismiss:
        rec = {"ts": now, "dismiss": a.dismiss.strip()}
        with log.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
        print(f"dismissed: {rec['dismiss']}")
        return
    if not (a.agent and a.model and a.summary):
        ap.error("--agent, --model and --summary are required")
    items = []
    for raw in a.approve:
        try:
            it = json.loads(raw)
        except json.JSONDecodeError as e:
            raise SystemExit(f"--approve is not valid JSON ({e}): {raw}")
        if not isinstance(it, dict) or not it.get("title"):
            raise SystemExit(f"--approve needs a JSON object with a title: {raw}")
        it["type"] = it.get("type") if it.get("type") in TYPES else "other"
        items.append({k: str(it[k]) for k in ("type", "title", "detail", "link") if it.get(k)})
    rec = {
        "ts": now,
        "agent": a.agent.strip().lower(),
        "model": a.model.strip().lower(),
        "status": a.status,
        "summary": a.summary.strip(),
        "flags": [f.strip() for f in a.flag if f.strip()],
        "to_approve": items,
    }
    with log.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"logged {rec['agent']} ({len(items)} da approvare)")


if __name__ == "__main__":
    main()
