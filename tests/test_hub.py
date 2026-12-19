"""Offline tests for the ProjectHub HQ link (core/hub.py + `agent.py hub`).

A tiny local HTTP server plays the Supabase RPC endpoints, so nothing leaves the machine.
"""
import json
import os
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from core import hub  # noqa: E402


class FakeHQ:
    """In-memory hq_agent_pull / hq_agent_report."""

    def __init__(self):
        self.orders = []          # dicts with id, title, status...
        self.rules = [{"kind": "rule", "text": "Cite sources", "agent_id": None},
                      {"kind": "focus", "text": "Ironman base build", "agent_id": None},
                      {"kind": "rule", "text": "Only for coach", "agent_id": "coach"}]
        self.paused = False
        self.reports = []
        self.heartbeats = []
        self.pitches = {}
        fake = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                if self.headers.get("apikey") != "anon" or body.get("p_token") != "tok":
                    self.send_response(401); self.end_headers(); self.wfile.write(b'{"message":"bad token"}')
                    return
                fn = self.path.rsplit("/", 1)[-1]
                out = {"hq_agent_pull": fake.pull, "hq_agent_report": fake.report,
                       "hq_agent_pitch": fake.pitch, "hq_agent_decisions": fake.decisions,
                       "hq_agent_company": fake.company, "hq_agent_memo": fake.memo,
                       "hq_agent_delegate": fake.delegate}[fn](body)
                data = json.dumps(out).encode() if out is not None else b""
                self.send_response(200); self.end_headers(); self.wfile.write(data)

        self.server = HTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.server.server_port}"

    def pull(self, b):
        self.heartbeats.append(b["p_status"])
        claimed = []
        if b["p_claim"] and not self.paused:
            for o in self.orders:
                if o["status"] == "queued":
                    o["status"] = "claimed"
                    claimed.append(o)
        return {"device": "Test Mac", "paused": self.paused, "share": 30, "ceiling": 80,
                "orders": claimed, "rules": self.rules,
                "cancelled": [o["id"] for o in self.orders if o["status"] == "cancelled"]}

    def report(self, b):
        o = next(o for o in self.orders if o["id"] == b["p_order_id"])
        if o["status"] != "cancelled":
            o["status"] = b["p_status"]
        o["summary"] = b["p_summary"] or o.get("summary")
        if b["p_body"] is not None:
            self.reports.append(b)
        return None


    def pitch(self, b):
        key = (b["p_repo"], b["p_branch"])
        p = self.pitches.setdefault(key, {"id": f"p{len(self.pitches) + 1}", "decision": "pending",
                                          "note": "", "acted": False})
        p.update(repo=b["p_repo"], branch=b["p_branch"], title=b["p_title"],
                 pr_number=b["p_pr_number"])
        return p["id"]

    def company(self, b):
        self.calls_company = getattr(self, "calls_company", 0) + 1
        return {"shift_auto": False, "branches": []}

    def memo(self, b):
        self.memos = getattr(self, "memos", []) + [b]
        return "memo1"

    def delegate(self, b):
        self.delegated = getattr(self, "delegated", []) + [b]
        return "w1"

    def decisions(self, b):
        out = [dict(p) for p in self.pitches.values()
               if p["decision"] in ("keep", "drop") and not p["acted"]]
        if b["p_mark"]:
            for p in self.pitches.values():
                if p["decision"] in ("keep", "drop"):
                    p["acted"] = True
        return out


class HubTests(unittest.TestCase):
    def setUp(self):
        self.hq = FakeHQ()
        self.link = hub.Hub({"url": self.hq.url, "key": "anon", "token": "tok"})

    def tearDown(self):
        self.hq.server.shutdown()

    def test_bad_token_is_an_error(self):
        with self.assertRaises(hub.HubError):
            hub.Hub({"url": self.hq.url, "key": "anon", "token": "nope"}).pull()

    def test_claim_and_report_round_trip(self):
        self.hq.orders.append({"id": "o1", "title": "Plan week 3", "instructions": "Zone 2 heavy",
                               "skill": "research", "status": "queued", "agent_id": None, "share": 10})
        r = self.link.pull({"running": None})
        self.assertEqual([o["id"] for o in r["orders"]], ["o1"])
        q = hub.to_queue(r["orders"])
        self.assertEqual(q[0]["hub_id"], "o1")
        self.assertIn("Zone 2 heavy", q[0]["task"])
        self.assertEqual(self.link.pull(claim=True)["orders"], [])   # claimed only once
        self.link.report("o1", "done", summary="ok", body="# Report", spent=4.2, stop="done")
        self.assertEqual(self.hq.orders[0]["status"], "done")
        self.assertEqual(self.hq.reports[0]["p_body"], "# Report")

    def test_pitch_then_read_verdicts_once(self):
        pid = self.link.pitch("JeffWR/ProjectHub", "claude/x", "Feature X", "Why it helps", pr_number=7)
        self.assertEqual(pid, "p1")
        self.assertEqual(self.link.decisions(), [])                  # nothing decided yet
        self.hq.pitches[("JeffWR/ProjectHub", "claude/x")].update(decision="keep", note="ship it")
        ds = self.link.decisions(mark=True)
        self.assertEqual([d["decision"] for d in ds], ["keep"])
        self.assertIn("KEEP: JeffWR/ProjectHub claude/x PR #7: Feature X (note: ship it)",
                      hub.decisions_text(ds))
        self.assertEqual(self.link.decisions(), [])                  # marked: not returned again

    def test_company_rpcs(self):
        self.assertEqual(self.link.company(), {"shift_auto": False, "branches": []})
        self.assertEqual(self.link.memo("ironman-coach", "content", "hi"), "memo1")
        self.assertEqual(self.hq.memos[0]["p_to"], "content")
        self.assertEqual(self.link.delegate("ironman-coach", "Job", "do it", "produce", 5.0, "o1"), "w1")
        self.assertEqual((self.hq.delegated[0]["p_manager"], self.hq.delegated[0]["p_parent"]), ("ironman-coach", "o1"))
        self.link.pitch("", "k", "T", "say", manager="ironman-coach", beats=[{"say": "x"}], spent=2)
        self.assertIn(("", "k"), self.hq.pitches)

    def test_pitch_from_run(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            ws = Path(d)
            task = "Add /study\nREPO: JeffWR/ProjectHub  BASE: main  BRANCH: overnight/study-page"
            self.assertIsNone(hub.pitch_from_run(task, ws))            # no BRANCH.md yet
            (ws / "BRANCH.md").write_text("# Study page\nbranch overnight/study-page")
            (ws / "MORNING.md").write_text("KEEP overnight/study-page\nAdds /study.\n")
            p = hub.pitch_from_run(task, ws)
            self.assertEqual((p["repo"], p["branch"], p["title"]),
                             ("JeffWR/ProjectHub", "overnight/study-page", "Study page"))
            self.assertIn("Adds /study.", p["pitch"])
            (ws / "BRANCH.md").write_text("SKIP: covered by main")
            self.assertIsNone(hub.pitch_from_run(task, ws))
            self.assertIsNone(hub.pitch_from_run("no repo here", ws))

    def test_paused_claims_nothing(self):
        self.hq.paused = True
        self.hq.orders.append({"id": "o1", "title": "x", "status": "queued"})
        self.assertEqual(self.link.pull()["orders"], [])

    def test_rules_text_filters_by_agent(self):
        general = hub.rules_text(self.hq.rules)
        self.assertIn("Cite sources", general)
        self.assertIn("Current focus", general)
        self.assertNotIn("Only for coach", general)
        self.assertIn("Only for coach", hub.rules_text(self.hq.rules, "coach"))
        self.assertEqual(hub.rules_text([]), "")

    def test_rules_reach_every_prompt(self):
        from core import skills
        sk = skills.load("research", ROOT / "skills")
        p = sk.prompt("build", task="T", rules="Rules (always follow):\n- Cite sources")
        self.assertIn("Standing orders from Jeff", p)
        self.assertIn("- Cite sources", p)
        self.assertNotIn("Standing orders", sk.prompt("build", task="T"))

    def test_report_body_prefers_morning_then_deliverable(self):
        ws = Path(tempfile.mkdtemp())
        (ws / "MORNING.md").write_text("# Morning\n\nThe answer is 42.\n")
        (ws / "report.md").write_text("## Summary\nlong report")
        summary, body = hub.report_body(ws, "report.md")
        self.assertEqual(summary, "The answer is 42.")
        self.assertIn("long report", body)

    def test_conf_saved_private(self):
        p = Path(tempfile.mkdtemp()) / "hub.json"
        hub.save_conf("https://x.supabase.co/", "anon", "tok", p)
        self.assertEqual(oct(p.stat().st_mode & 0o777), "0o600")
        self.assertEqual(hub.load_conf(p)["url"], "https://x.supabase.co")


class QueueHubTests(unittest.TestCase):
    """queue run reports a hub order's progress and finishing report back to the HQ."""

    def setUp(self):
        self.hq = FakeHQ()
        self.tmp = Path(tempfile.mkdtemp())
        conf = self.tmp / "hub.json"
        hub.save_conf(self.hq.url, "anon", "tok", conf)
        os.environ["OVERNIGHT_HUB_CONF"] = str(conf)

    def tearDown(self):
        self.hq.server.shutdown()
        os.environ.pop("OVERNIGHT_HUB_CONF", None)

    def test_queue_run_reports_to_hq(self):
        import agent
        from test_agent import make_env
        cfg = make_env(self.tmp, FAKE_STEP=4, FAKE_WORDS=400)
        self.hq.orders += [
            {"id": "o1", "title": "Plan week 3", "instructions": "", "skill": "research",
             "status": "queued", "agent_id": None, "share": None},
            {"id": "o2", "title": "Cancelled one", "instructions": "", "skill": "research",
             "status": "queued", "agent_id": None, "share": None}]
        orig = (agent.QUEUE, agent.HUB_CACHE, hub.CONF, agent.ROOT)
        agent.QUEUE, agent.HUB_CACHE = self.tmp / "queue.json", self.tmp / "hub_cache.json"
        hub.CONF = Path(os.environ["OVERNIGHT_HUB_CONF"])
        seen_rules = []
        orig_run = agent.loop.run

        def run(task, skill, cfg, **kw):
            seen_rules.append(kw.get("rules"))
            return orig_run(task, skill, cfg, root=self.tmp, **kw)

        agent.loop.run = run
        try:
            link = agent._hub_link()
            r = link.pull({}, claim=True)
            agent._hub_cache(r)
            q = hub.to_queue(r["orders"])
            self.hq.orders[1]["status"] = "cancelled"          # cancelled on the website meanwhile
            args = type("A", (), {"share": 40, "unit": None, "hours": 1})()
            agent._queue_run(args, cfg, q)
        finally:
            agent.QUEUE, agent.HUB_CACHE, hub.CONF, agent.ROOT = orig
            agent.loop.run = orig_run
        self.assertIn(self.hq.orders[0]["status"], ("done", "partial"))
        self.assertEqual(self.hq.orders[1]["status"], "cancelled")
        self.assertEqual(len(self.hq.reports), 1)
        self.assertEqual(self.hq.reports[0]["p_order_id"], "o1")
        self.assertIn("Cite sources", seen_rules[0])
        self.assertEqual(len(seen_rules), 1)                  # the cancelled order never ran


    def test_tick_dry_run_claims_and_starts_nothing(self):
        import agent
        from test_agent import make_env
        cfg = make_env(self.tmp, FAKE_STEP=4, FAKE_WORDS=400)
        self.hq.orders.append({"id": "o1", "title": "Plan week 3", "instructions": "", "skill": "research",
                               "status": "queued", "agent_id": None, "share": None})
        orig = (agent.QUEUE, agent.HUB_CACHE, agent.detach.start)
        agent.QUEUE, agent.HUB_CACHE = self.tmp / "queue.json", self.tmp / "hub_cache.json"
        started = []
        agent.detach.start = lambda *a, **kw: started.append(a)
        try:
            args = type("A", (), {"dry_run": True, "nohup": False, "config": str(self.tmp / "config.toml")})()
            agent._hub_tick(hub.Hub({"url": self.hq.url, "key": "anon", "token": "tok"}), cfg, args)
        finally:
            agent.QUEUE, agent.HUB_CACHE, agent.detach.start = orig
        self.assertEqual(self.hq.orders[0]["status"], "queued")
        self.assertFalse((self.tmp / "queue.json").exists())
        self.assertEqual(started, [])
        self.assertEqual(len(self.hq.heartbeats), 1)          # it did check in


    def test_tick_puts_hq_orders_ahead_of_local_tasks(self):
        import agent
        from test_agent import make_env
        cfg = make_env(self.tmp, FAKE_STEP=4, FAKE_WORDS=400)
        self.hq.orders.append({"id": "o1", "title": "Test order", "instructions": "", "skill": "research",
                               "status": "queued", "agent_id": None, "share": None})
        orig = (agent.QUEUE, agent.HUB_CACHE, agent.detach.start)
        agent.QUEUE, agent.HUB_CACHE = self.tmp / "queue.json", self.tmp / "hub_cache.json"
        agent.QUEUE.write_text(json.dumps([{"task": "old plan task", "skill": "research", "status": "pending"}]))
        agent.detach.start = lambda *a, **kw: {"how": "test", "log": "-"}
        try:
            args = type("A", (), {"dry_run": False, "nohup": False, "config": str(self.tmp / "config.toml")})()
            agent._hub_tick(hub.Hub({"url": self.hq.url, "key": "anon", "token": "tok"}), cfg, args)
            q = json.loads(agent.QUEUE.read_text())
        finally:
            agent.QUEUE, agent.HUB_CACHE, agent.detach.start = orig
        self.assertEqual([t.get("hub_id") for t in q], ["o1", None])


if __name__ == "__main__":
    unittest.main()
