"""The agent-team scripts: agent_log -> build_hub, refresh_dashboard, check_targets, make_demo.

All of them run on a throwaway workspace (--root), never on the repo's own files.
"""
import csv
import datetime as dt
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
TOOLS = REPO / "tools"
sys.path.insert(0, str(TOOLS))

import build_hub  # noqa: E402
import check_targets  # noqa: E402
import refresh_dashboard  # noqa: E402


def run(script, *args):
    return subprocess.run([sys.executable, str(TOOLS / script), *args],
                          capture_output=True, text=True, check=True)


def write_tracker(root: Path, rows):
    with (root / "job_search_tracker.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=refresh_dashboard.FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in refresh_dashboard.FIELDS})


class WorkspaceTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()


class TestAgentLog(WorkspaceTest):
    def test_logs_a_run_with_queue_items(self):
        run("agent_log.py", "--root", str(self.root), "--agent", "Scout", "--model", "Haiku",
            "--summary", "  5 annunci  ", "--flag", "nuovo ruolo",
            "--approve", '{"type":"application","title":"Acme · BA","link":"https://example.com"}',
            "--approve", '{"type":"weird","title":"Altro"}')
        rec = json.loads((self.root / "reports" / "agent_runs.jsonl").read_text(encoding="utf-8"))
        self.assertEqual(rec["agent"], "scout")
        self.assertEqual(rec["model"], "haiku")
        self.assertEqual(rec["summary"], "5 annunci")
        self.assertEqual(rec["flags"], ["nuovo ruolo"])
        self.assertEqual([i["type"] for i in rec["to_approve"]], ["application", "other"])

    def test_approve_without_title_is_rejected(self):
        p = subprocess.run([sys.executable, str(TOOLS / "agent_log.py"), "--root", str(self.root),
                            "--agent", "x", "--model", "y", "--summary", "z", "--approve", '{"type":"email"}'],
                           capture_output=True, text=True)
        self.assertNotEqual(p.returncode, 0)
        self.assertFalse((self.root / "reports" / "agent_runs.jsonl").exists())


class TestRefreshDashboard(WorkspaceTest):
    def test_outcome_stages_and_escaping(self):
        write_tracker(self.root, [{"date": "2026-11-01", "company": "Acme", "role": "Analyst",
                                   "status": "interview", "notes": "</script><b>x"}])
        d = self.root / "documents" / "applications" / "acme_analyst"
        d.mkdir(parents=True)
        (d / "outcome.md").write_text("- [x] Phone screen\n- [ ] Final round\n", encoding="utf-8")
        rows = refresh_dashboard.build_data(self.root)
        self.assertEqual(rows[0]["outcome_stages"], ["Phone screen"])
        html = refresh_dashboard.render("2026-12-01", self.root)
        self.assertNotIn("</script><b>", html)
        self.assertNotIn("__DATA__", html)

    def test_missing_tracker_renders_empty(self):
        self.assertEqual(refresh_dashboard.build_data(self.root), [])

    def test_template_keeps_withdrawn_out_of_sent(self):
        t = (TOOLS / "dashboard_template.html").read_text(encoding="utf-8")
        self.assertIn('"withdrawn":"Archived"', t)
        self.assertIn('r.bucket !== "Archived"', t)


class TestBuildHub(WorkspaceTest):
    def test_queue_flags_funnel_and_dismiss(self):
        write_tracker(self.root, [
            {"date": "2026-11-01", "company": "Acme", "role": "BA", "status": "rejected"},
            {"date": "2026-11-02", "company": "Beta", "role": "Ops", "status": "interview"},
            {"date": "2026-11-03", "company": "Gamma", "role": "PM", "status": "drafted",
             "source": "https://example.com/g"},
            {"date": "2026-11-04", "company": "Delta", "role": "PM", "status": "withdrawn"},
        ])
        run("agent_log.py", "--root", str(self.root), "--agent", "postino", "--model", "haiku",
            "--summary", "2 mail", "--flag", "Colloquio Beta",
            "--approve", '{"type":"email","title":"Rispondere a Beta"}',
            "--approve", '{"type":"email","title":"Rispondere a Acme"}')
        run("agent_log.py", "--root", str(self.root), "--dismiss", "Rispondere a Acme")
        data = build_hub.build("2026-12-01", self.root)
        titles = [q["title"] for q in data["queue"]]
        self.assertIn("Rispondere a Beta", titles)
        self.assertNotIn("Rispondere a Acme", titles)
        self.assertIn("Gamma · PM", titles)
        self.assertEqual(data["funnel"], {"sent": 2, "replies": 2, "interviews": 1, "offers": 0})
        self.assertEqual([f["text"] for f in data["flags"]], ["Colloquio Beta"])

    def test_late_agent_is_marked(self):
        old = (dt.datetime.now().astimezone() - dt.timedelta(hours=40)).isoformat(timespec="seconds")
        (self.root / "reports").mkdir()
        (self.root / "reports" / "agent_runs.jsonl").write_text(
            json.dumps({"ts": old, "agent": "postino", "model": "haiku", "summary": "ok"}) + "\n", encoding="utf-8")
        agents = {a["id"]: a for a in build_hub.build("x", self.root)["agents"]}
        self.assertTrue(agents["postino"]["late"])
        self.assertFalse(agents["scout"]["late"], "an agent that never ran is not 'late'")

    def test_targets_table_and_outreach(self):
        docs = self.root / "documents"
        docs.mkdir()
        (docs / "target_companies.md").write_text(
            (REPO / "examples" / "target_companies.example.md").read_text(encoding="utf-8"), encoding="utf-8")
        (docs / "outreach_log.md").write_text(
            (REPO / "examples" / "outreach_log.example.md").read_text(encoding="utf-8"), encoding="utf-8")
        write_tracker(self.root, [{"date": "2026-11-01", "company": "Example Co Srl", "role": "BA", "status": "applied"}])
        targets = build_hub.build("x", self.root)["targets"]
        self.assertEqual([t["n"] for t in targets], [1, 2, 3])
        self.assertEqual(targets[0]["status"], "applied")
        self.assertEqual(len(targets[0]["outreach"]), 1)
        self.assertEqual(targets[2]["priority"], 3)

    def test_page_renders_without_placeholders(self):
        out = self.root / "hub.html"
        run("build_hub.py", "--root", str(self.root), "--out", str(out), "--date", "2026-12-01")
        html = out.read_text(encoding="utf-8")
        self.assertNotIn("__HUB__", html)
        self.assertTrue(html.lstrip().lower().startswith("<!doctype html>"))


class TestCheckTargets(unittest.TestCase):
    def test_role_family(self):
        self.assertTrue(check_targets.in_family("Junior Business Analyst"))
        self.assertTrue(check_targets.in_family("Founder's Associate"))
        self.assertFalse(check_targets.in_family("Senior Business Analyst"))
        self.assertFalse(check_targets.in_family("Account Executive"))
        self.assertFalse(check_targets.in_family("Product Manager"), "manager titles need a junior marker")
        self.assertTrue(check_targets.in_family("Graduate Area Manager"))

    def test_custom_family_from_config(self):
        fam, exc = re.compile("designer", re.I), re.compile("senior", re.I)
        self.assertTrue(check_targets.in_family("Product Designer", fam, exc))
        self.assertFalse(check_targets.in_family("Senior Product Designer", fam, exc))

    def test_parsers(self):
        gh = json.dumps({"jobs": [{"title": "Ops Associate", "location": {"name": "Milan"}, "absolute_url": "https://x/1"},
                                  {"title": "Ops Associate", "location": {"name": "Tokyo"}, "absolute_url": "https://x/2"}]})
        jobs = check_targets.parse({"kind": "greenhouse", "locations": ["milan"]}, gh)
        self.assertEqual([j["url"] for j in jobs], ["https://x/1"])
        page = '<a href="/careers/ba-junior">Junior <b>BA</b></a><a href="/about">About</a>'
        jobs = check_targets.parse({"kind": "html_links", "url": "https://example.com/careers",
                                    "link_contains": "/careers/"}, page)
        self.assertEqual(jobs, [{"title": "Junior BA", "location": "", "url": "https://example.com/careers/ba-junior"}])

    def test_example_config_is_valid(self):
        cfg = json.loads((REPO / "examples" / "target_careers.example.json").read_text(encoding="utf-8"))
        kinds = {"ashby", "greenhouse", "teamtailor_rss", "html_links", "manual"}
        for c in cfg["companies"]:
            self.assertIn(c["kind"], kinds)
        re.compile(cfg["family"])
        re.compile(cfg["exclude"])


class TestMakeDemo(unittest.TestCase):
    def test_demo_renders_both_pages(self):
        with tempfile.TemporaryDirectory() as tmp:
            run("make_demo.py", "--out", tmp)
            for page in ("application-dashboard.html", "hub.html"):
                self.assertTrue((Path(tmp) / "reports" / page).is_file(), page)
            data = build_hub.build("x", Path(tmp))
            self.assertGreater(len(data["queue"]), 0)
            self.assertGreater(len(data["targets"]), 0)


if __name__ == "__main__":
    unittest.main()
