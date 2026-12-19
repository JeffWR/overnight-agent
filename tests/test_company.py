"""Offline tests for the company model (core/company.py, skills/manager, hq company/shift).

No network and no Claude: a fake link records what would be sent to the HQ, and the
RPC wiring is checked against the fake server from test_hub.py.
"""
import datetime as dt
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from core import company, hub  # noqa: E402
from core.skills import load  # noqa: E402

ORG = {
    "shift_auto": True, "night_at": "23:30:00", "share": 90, "paused": False,
    "branches": [
        {"id": "b1", "slug": "ironman", "name": "Ironman", "status": "active", "pay_share": 40,
         "connections": [{"to": "content", "gives": "ride schedule"}],
         "partner_pitches": [{"branch": "content", "manager": "content-ideas", "title": "Reel idea",
                              "pitch": "Film the climb", "decision": "keep"}],
         "managers": [
             {"id": "m1", "slug": "ironman-coach", "name": "Kona", "title": "Coach", "persona": "Calm.",
              "status": "active", "pay_share": 30, "max_workers": 2,
              "verdicts": [{"title": "Zone 2 week", "decision": "keep", "standout": True, "note": "more of this"},
                           {"title": "Junk miles", "decision": "drop", "note": "no"}],
              "memos": [{"from": "content-ideas", "body": "Need Saturday times"}]},
             {"id": "m2", "slug": "ironman-data", "name": "Vector", "title": "Data analyst",
              "status": "active", "pay_share": 1, "verdicts": [], "memos": []}]},
        {"id": "b2", "slug": "content", "name": "Content", "status": "active", "pay_share": 30,
         "connections": [], "partner_pitches": [],
         "managers": [{"id": "m3", "slug": "content-ideas", "name": "Echo", "title": "Ideas",
                       "status": "active", "pay_share": 30, "verdicts": [], "memos": []}]},
        {"id": "b3", "slug": "finances", "name": "Finances", "status": "paused", "pay_share": 0,
         "connections": [], "managers": [{"id": "m4", "slug": "fin", "name": "Ledger", "title": "Analyst",
                                          "status": "active", "pay_share": 20}]}]}


class FakeLink:
    def __init__(self):
        self.calls = []

    def delegate(self, *a):
        self.calls.append(("delegate",) + a)
        return f"w{len(self.calls)}"

    def memo(self, *a):
        self.calls.append(("memo",) + a)

    def pitch(self, *a, **kw):
        self.calls.append(("pitch", a, kw))


class ShiftTests(unittest.TestCase):
    def test_shift_due_once_per_night(self):
        late = dt.datetime(2026, 12, 19, 23, 40)
        early = dt.datetime(2026, 12, 20, 2, 0)
        self.assertFalse(company.shift_due(ORG, None, dt.datetime(2026, 12, 19, 18, 0)), "before night_at")
        self.assertTrue(company.shift_due(ORG, None, late))
        self.assertTrue(company.shift_due(ORG, "2026-12-18", early), "2 AM still belongs to the 19th")
        self.assertFalse(company.shift_due(ORG, "2026-12-19", early), "already ran tonight")
        self.assertEqual(company.shift_night(early), "2026-12-19")
        self.assertFalse(company.shift_due({**ORG, "shift_auto": False}, None, late))
        self.assertFalse(company.shift_due({**ORG, "paused": True}, None, late))

    def test_plan_shift_pays_by_share_and_skips_paused_and_tiny(self):
        tasks = company.plan_shift(ORG, 90)
        self.assertEqual([t["manager"] for t in tasks], ["ironman-coach", "content-ideas"])
        self.assertEqual(tasks[0]["share"], 27.0)                   # 90 x 30%
        self.assertEqual(tasks[0]["skill"], "manager")
        brief = tasks[0]["task"]
        for bit in ("You are Kona, Coach", "KEEP ★ standout: Zone 2 week (Jeff: more of this)",
                    "DROP: Junk miles", "gives Content: ride schedule", "from content-ideas: Need Saturday times",
                    "Reel idea", "hire up to 2 workers", "Never ask Jeff to type data in"):
            self.assertIn(bit, brief)
        echo = company.manager_brief(ORG["branches"][1]["managers"][0], ORG["branches"][1], ORG)
        self.assertIn("gets from Ironman: ride schedule", echo, "connections show on both ends")


class AfterRunTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, obj):
        (self.ws / name).write_text(obj if isinstance(obj, str) else json.dumps(obj))

    def test_read_plan_cleans_and_normalises(self):
        self.write("PLAN.json", {"workers": [{"title": "A", "skill": "hack"}, {"title": "B", "share_pct": 0},
                                             {"title": ""}, {"title": "C"}]})
        plan = company.read_plan(self.ws, 2)
        self.assertEqual([w["title"] for w in plan], ["A", "B"])
        self.assertEqual(plan[0]["skill"], "research")
        self.assertEqual([w["share_pct"] for w in plan], [50.0, 50.0])
        self.write("PLAN.json", {"workers": [{"title": "A", "share_pct": 150}, {"title": "B", "share_pct": 50}]})
        self.assertEqual(sum(w["share_pct"] for w in company.read_plan(self.ws, 3)), 100)
        self.write("PLAN.json", "not json")
        self.assertEqual(company.read_plan(self.ws, 3), [])

    def test_manager_hires_workers_posts_memos(self):
        t = {"task": "brief", "skill": "manager", "manager": "ironman-coach", "branch": "ironman",
             "share": 27, "depth": 0, "hub_id": "o-shift"}
        self.write("PLAN.json", {"workers": [
            {"title": "Plan build block 2", "skill": "produce", "instructions": "From Strava", "share_pct": 60},
            {"title": "Big audit", "skill": "manager", "instructions": "split it", "share_pct": 40}]})
        self.write("MEMOS.json", [{"to": "content", "body": "Saturday 8 AM climbs"}, {"to": "x"}])
        q = [t, {"task": "later", "skill": "research", "status": "pending"}]
        link = FakeLink()
        added = company.after_run(t, self.ws, link, ORG, q, 0, spent=2, log=lambda *_: None)
        self.assertEqual([w["title"] for w in added], ["Plan build block 2", "Big audit"])
        self.assertEqual([x.get("title") for x in q[1:3]], ["Plan build block 2", "Big audit"], "workers run next")
        self.assertEqual(q[3]["task"], "later")
        self.assertEqual(added[0]["share"], 15.0)                   # (27 - 2) x 60%
        self.assertIn("PITCH.json", added[0]["task"], "workers are told how to pitch")
        self.assertEqual(added[1]["skill"], "manager")
        self.assertIn("Jeff's order for you tonight", added[1]["task"], "sub-manager gets a brief")
        self.assertEqual(added[1]["depth"], 1)
        delegates = [c for c in link.calls if c[0] == "delegate"]
        self.assertEqual(delegates[0][1:3], ("ironman-coach", "Plan build block 2"))
        self.assertEqual(delegates[0][-1], "o-shift", "workers hang under the shift order")
        self.assertEqual(added[0]["hub_id"], "w1")
        self.assertEqual([c[1:] for c in link.calls if c[0] == "memo"],
                         [("ironman-coach", "content", "Saturday 8 AM climbs")])
        # a sub-manager's own hires stop at MAX_DEPTH
        deeper = company.worker_tasks({**added[1], "manager": "ironman-coach"},
                                      [{"title": "x", "skill": "manager", "instructions": "", "share_pct": 100}], 10, ORG)
        self.assertEqual(deeper[0]["skill"], "research")

    def test_worker_pitches_in_beats(self):
        t = {"task": "w", "skill": "produce", "manager": "ironman-coach", "title": "Plan build block 2", "depth": 1}
        self.write("MORNING.md", "# Build block 2 is ready\nmore")
        self.write("PITCH.json", [{"say": "Fitness up 11%", "show": {"kind": "stat", "value": "+11%"}}, {"no": 1}])
        link = FakeLink()
        company.after_run(t, self.ws, link, ORG, [t], 0, spent=6.5, log=lambda *_: None)
        (_, args, kw), = [c for c in link.calls if c[0] == "pitch"]
        self.assertEqual(args, ("", "ironman-coach/build-block-2-is-ready", "Build block 2 is ready"))
        self.assertEqual(kw["manager"], "ironman-coach")
        self.assertEqual(len(kw["beats"]), 1)
        self.assertEqual(kw["spent"], 6.5)

    def test_no_manager_no_action(self):
        link = FakeLink()
        self.assertEqual(company.after_run({"skill": "research"}, self.ws, link, ORG, [], 0, 1), [])
        self.assertEqual(link.calls, [])

    def test_manager_skill_checks(self):
        sk = load("manager", ROOT / "skills")
        self.write("PLAN.json", {"workers": [{"title": "Build", "skill": "code", "instructions": "do it", "share_pct": 60},
                                             {"title": "B", "skill": "research", "share_pct": 50}]})
        res = {c["check"]: c for c in sk.run_checks(self.ws)}
        msg = res["PLAN.json lists workers with title, skill, instructions, share_pct"]
        self.assertFalse(msg["ok"])
        self.assertIn("REPO:", msg["msg"])
        self.assertIn("110", msg["msg"])
        self.write("PLAN.json", {"workers": [{"title": "B", "skill": "research", "share_pct": 50}]})
        self.assertTrue(all(c["ok"] for c in sk.run_checks(self.ws)))

    def test_tree_text(self):
        txt = company.tree_text(ORG)
        self.assertIn("Kona, Coach: 30% ≈ 27.0 pts", txt)
        self.assertIn("Finances (0%) [paused]", txt)


class QueueTagging(unittest.TestCase):
    def test_orders_to_managers_are_tagged(self):
        q = hub.to_queue([{"id": "o1", "title": "Plan", "agent_id": "m1"},
                          {"id": "o2", "title": "Other", "agent_id": None}], hub.manager_ids(ORG))
        self.assertEqual((q[0]["manager"], q[0]["branch"]), ("ironman-coach", "ironman"))
        self.assertNotIn("manager", q[1])


if __name__ == "__main__":
    unittest.main()
