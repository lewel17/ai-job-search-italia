"""Build a fake demo workspace, so you can see the dashboard and the Hub before using real data.

    python3 tools/make_demo.py                      # writes demo/ (git-ignored) and renders both pages
    python3 tools/make_demo.py --out /tmp/demo      # somewhere else
    open demo/reports/application-dashboard.html demo/reports/hub.html

Every company, person and posting here is invented. The README screenshots come from this data.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import random
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
FIELDS = ["date", "company", "sector", "role", "role_type", "channel", "status", "contact_person",
          "fit_rating", "notes", "cv_file", "cover_letter_file", "source", "deadline"]

# Invented companies (name, sector).
COMPANIES = [
    ("Acme Robotics", "Robotica"), ("Lumen Data", "SaaS B2B"), ("Orbita Cloud", "SaaS B2B"),
    ("Vela Logistics", "Logistica"), ("Brezza AI", "AI"), ("Fiordo Software", "Software house"),
    ("Quadro Consulting", "Consulenza ERP"), ("Nimbus HR", "HR tech"), ("Talea Labs", "AI"),
    ("Corvo Analytics", "Data"), ("Riva Systems", "Software house"), ("Faro Payments", "Fintech"),
    ("Ginepro Tech", "SaaS B2B"), ("Pantera Ops", "Operations"), ("Solaria Energia", "Energia"),
    ("Cometa Travel", "Travel tech"), ("Aurora Fintech", "Fintech"), ("Ortica Apps", "App"),
    ("Mirto Studio", "Consulenza digitale"), ("Sestante Group", "Consulenza"),
    ("Ambra Retail", "Retail"), ("Polaris Health", "Health tech"), ("Larice Foods", "Food"),
    ("Ventura Mobility", "Mobilità"),
]
ROLES = [
    ("Junior Business Analyst", "Business Analyst"), ("Implementation Consultant", "Implementation"),
    ("Founder's Associate", "Founder associate"), ("Operations Associate", "Operations"),
    ("Junior ERP Functional Consultant", "ERP consultant"), ("Project Coordinator", "Project coordination"),
    ("Customer Onboarding Specialist", "Implementation"), ("AI Deployment Associate", "AI deployment"),
    ("Strategy & Operations Analyst", "Operations"), ("Graduate Program - Business", "Graduate program"),
]
CHANNELS = ["portal", "company site", "LinkedIn Easy Apply", "linkedin outreach", "email"]
STAGES = ["Phone screen", "Technical interview", "Case interview", "Final round", "Offer received"]


def tracker_rows(rng: random.Random, today: dt.date) -> list[dict]:
    rows = []
    plan = (["rejected"] * 14 + ["applied"] * 16 + ["withdrawn"] * 6 + ["interview"] * 4
            + ["drafted"] * 3 + ["offer"] * 1)
    rng.shuffle(plan)
    for i, status in enumerate(plan):
        company, sector = COMPANIES[i % len(COMPANIES)]
        role, rtype = ROLES[rng.randrange(len(ROLES))]
        days = rng.randint(2, 60) if status not in ("drafted",) else rng.randint(0, 3)
        if status in ("interview", "offer"):
            days = rng.randint(10, 30)
        fit = rng.randint(62, 92) if status in ("interview", "offer") else rng.randint(48, 86)
        notes = {
            "rejected": "Mail di rifiuto standard dopo lo screening",
            "applied": "Inviata dal sito; nessuna risposta per ora",
            "withdrawn": "Preparata ma non inviata: requisito di lingua non dichiarato",
            "interview": "Primo colloquio fatto; secondo step fissato per la prossima settimana",
            "drafted": "CV e lettera pronti in outbox/, aspetta il tuo OK",
            "offer": "Offerta ricevuta; in valutazione",
        }[status]
        rows.append({
            "date": (today - dt.timedelta(days=days)).isoformat(), "company": company, "sector": sector,
            "role": role, "role_type": rtype, "channel": rng.choice(CHANNELS), "status": status,
            "contact_person": "", "fit_rating": str(fit), "notes": notes, "cv_file": "", "cover_letter_file": "",
            "source": f"https://example.com/jobs/{i + 1}", "deadline": "",
        })
    return sorted(rows, key=lambda r: r["date"])


def write_outcomes(root: Path, rows: list[dict]) -> None:
    from refresh_dashboard import slug  # noqa: E402
    for r in rows:
        if r["status"] not in ("interview", "offer", "rejected"):
            continue
        reached = {"interview": 2, "offer": 5, "rejected": 1 if int(r["fit_rating"]) > 75 else 0}[r["status"]]
        lines = [f"# Outcome: {r['company']} — {r['role']}", "", f"**Status:** {r['status']}", "",
                 "## Interview stages reached"]
        lines += [f"- [{'x' if i < reached else ' '}] {s}" for i, s in enumerate(STAGES)]
        d = root / "documents" / "applications" / slug(f"{r['company']} {r['role']}")
        d.mkdir(parents=True, exist_ok=True)
        (d / "outcome.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_targets(root: Path) -> None:
    targets = [
        (1, "Brezza AI", "AI Deployment Associate", "32-36k", "Founder's Office", "CTO, 1 PM", "Messaggio al PM dopo il demo day", "P1"),
        (2, "Lumen Data", "Implementation Consultant", "30-34k", "3 step + case", "Head of CS", "Candidatura dal sito, poi nota al Head of CS", "P1"),
        (3, "Quadro Consulting", "Junior ERP Consultant", "29-32k", "Assessment + colloquio", "HR, 1 consultant", "Aspettare il nuovo annuncio di gennaio", "P1"),
        (4, "Talea Labs", "Founder's Associate", "35-40k", "Case study", "CEO", "Proof of work: mini-analisi del loro prodotto", "P2"),
        (5, "Orbita Cloud", "Business Analyst", "31-35k", "2 colloqui", "—", "Trovare un contatto nel team ops", "P2"),
        (6, "Faro Payments", "Strategy & Ops Analyst", "34-38k", "Case + panel", "Ex collega di corso", "Caffè virtuale con il contatto", "P2"),
        (7, "Nimbus HR", "Customer Onboarding", "28-31k", "1 colloquio", "—", "Monitorare la pagina careers", "P3"),
        (8, "Cometa Travel", "Operations Associate", "28-32k", "—", "—", "Monitorare la pagina careers", "P3"),
    ]
    lines = ["# Aziende target (DEMO)", "", "## Tabella riassuntiva", "",
             "| # | Azienda | Ruolo da puntare | RAL junior | Selezione | Contatti | Prossimo passo | Priorità |",
             "|---|---|---|---|---|---|---|---|"]
    lines += ["| " + " | ".join(str(c) for c in t) + " |" for t in targets]
    docs = root / "documents"
    docs.mkdir(parents=True, exist_ok=True)
    (docs / "target_companies.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    out = ["# Outreach log (DEMO)", "",
           "| Data | Azienda | Dimensione | Persona | Ruolo della persona | Canale | Risposta |",
           "|---|---|---|---|---|---|---|",
           "| 2026-11-20 | Brezza AI | 40 | Giulia R. | Product Manager | LinkedIn | Sì, call fissata |",
           "| 2026-11-22 | Lumen Data | 120 | Marco T. | Head of Customer Success | LinkedIn | In attesa |",
           "| 2026-11-25 | Faro Payments | 300 | Sara B. | Strategy Analyst | Email | Sì, consigli sul case |"]
    (docs / "outreach_log.md").write_text("\n".join(out) + "\n", encoding="utf-8")


def write_runs(root: Path, now: dt.datetime) -> None:
    def ts(hours: float) -> str:
        return (now - dt.timedelta(hours=hours)).isoformat(timespec="seconds")
    runs = [
        {"ts": ts(50), "agent": "postino", "model": "haiku", "status": "ok",
         "summary": "6 mail lette: 2 rifiuti, 1 conferma di ricezione. Tracker e dashboard aggiornati.",
         "flags": [], "to_approve": []},
        {"ts": ts(26), "agent": "scout", "model": "haiku", "status": "ok",
         "summary": "8 aziende target controllate (6 dalle bacheche, 2 a mano), 11 annunci nella famiglia di ruoli.",
         "flags": [], "to_approve": []},
        {"ts": ts(26), "agent": "valutatore", "model": "sonnet", "status": "ok",
         "summary": "11 annunci valutati, 2 con fit ≥75.", "flags": [], "to_approve": []},
        {"ts": ts(14), "agent": "direttore", "model": "opus", "status": "ok",
         "summary": "Preparato il colloquio con Acme Robotics; lettera per Lumen Data rivista.", "flags": [], "to_approve": []},
        {"ts": ts(3), "agent": "scout", "model": "haiku", "status": "ok",
         "summary": "8 aziende target controllate, 2 ruoli NUOVI (Brezza AI, Orbita Cloud). 14 candidati fuori target.",
         "flags": ["Brezza AI (priorità 1) ha aperto un ruolo nella tua famiglia"], "to_approve": []},
        {"ts": ts(3), "agent": "valutatore", "model": "sonnet", "status": "ok",
         "summary": "14 annunci valutati, 3 con fit ≥75.", "flags": [],
         "to_approve": [
             {"type": "application", "title": "Brezza AI · AI Deployment Associate (fit 86)",
              "detail": "Il tuo progetto di analisi dati è proprio il loro caso d'uso", "link": "https://example.com/jobs/brezza"},
             {"type": "application", "title": "Orbita Cloud · Business Analyst (fit 79)",
              "detail": "Clienti PMI e processi: aggancio con l'esperienza di gestione clienti", "link": "https://example.com/jobs/orbita"},
             {"type": "linkedin", "title": "Nota a Giulia R. (Brezza AI)",
              "detail": "Bozza di 180 caratteri pronta, da inviare tu"}]},
        {"ts": ts(1), "agent": "postino", "model": "haiku", "status": "ok",
         "summary": "4 mail lette: invito a colloquio da Pantera Ops, 1 rifiuto. Tracker aggiornato.",
         "flags": ["Pantera Ops propone il colloquio giovedì alle 11:00"],
         "to_approve": [{"type": "email", "title": "Rispondere a Pantera Ops",
                         "detail": "Conferma per giovedì 11:00. Bozza: \"Grazie, confermo volentieri...\""}]},
    ]
    rep = root / "reports"
    rep.mkdir(parents=True, exist_ok=True)
    (rep / "agent_runs.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in runs),
                                          encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=REPO / "demo")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--no-render", action="store_true", help="write the data only")
    a = ap.parse_args()
    root = a.out.resolve()
    rng = random.Random(a.seed)
    now = dt.datetime.now().astimezone()
    rows = tracker_rows(rng, now.date())
    root.mkdir(parents=True, exist_ok=True)
    with (root / "job_search_tracker.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    write_outcomes(root, rows)
    write_targets(root)
    write_runs(root, now)
    print(f"demo workspace: {root} ({len(rows)} candidature inventate)")
    if not a.no_render:
        for script in ("refresh_dashboard.py", "build_hub.py"):
            subprocess.run([sys.executable, str(REPO / "tools" / script), "--root", str(root)], check=True)
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    sys.exit(main())
