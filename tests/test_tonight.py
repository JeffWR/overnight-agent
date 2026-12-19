"""Tonight's path: start later, hit the share cap, wait for the reset, carry on (all fake)."""
import datetime as dt
import json
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from core import detach, loop  # noqa: E402


class WaitUntil(unittest.TestCase):
    def test_waits_to_the_next_time_and_survives_a_sleeping_mac(self):
        clock = [dt.datetime(2026, 12, 14, 7, 0)]
        sleeps = []

        def sleep(sec):
            sleeps.append(sec)
            clock[0] += dt.timedelta(seconds=sec if len(sleeps) != 3 else 6 * 3600)  # Mac asleep 6 h

        waited = detach.wait_until("23:30", now=lambda: clock[0], sleep=sleep)
        self.assertGreaterEqual(clock[0], dt.datetime(2026, 12, 14, 23, 30))
        self.assertLess(clock[0], dt.datetime(2026, 12, 14, 23, 32))
        self.assertTrue(all(s <= 60 for s in sleeps))
        self.assertGreater(waited, 16 * 3600)

    def test_past_time_means_tomorrow(self):
        clock = [dt.datetime(2026, 12, 14, 23, 45)]
        detach.wait_until("23:30", now=lambda: clock[0],
                          sleep=lambda s: clock.__setitem__(0, clock[0] + dt.timedelta(seconds=s)))
        self.assertEqual(clock[0].day, 15)


class CapThenResume(unittest.TestCase):
    def test_queue_hits_cap_waits_for_reset_then_finishes_every_task(self):
        import agent
        from test_agent import make_env
        tmp = Path(tempfile.mkdtemp())
        cfg = make_env(tmp, FAKE_STEP=6, FAKE_WORDS=60)       # slow progress, 6 points per call
        cfg["budget"]["per_window"] = True
        state = tmp / "window.json"
        state.write_text(json.dumps({"pct": 70.0, "resets_at": time.time() + 3600}))   # busy window
        waits = []

        def fake_sleep(sec):          # the window resets while we "sleep"
            waits.append(sec)
            state.write_text(json.dumps({"pct": 0.0, "resets_at": time.time() + 5 * 3600}))

        orig = (loop.time.sleep, agent.QUEUE, loop.run)
        loop.time.sleep = fake_sleep
        agent.QUEUE = tmp / "queue.json"
        agent.loop.run = lambda task, skill, cfg, **kw: orig[2](task, skill, cfg, root=tmp, **kw)
        try:
            q = [{"task": f"T{i}", "skill": "research", "status": "pending"} for i in range(3)]
            args = type("A", (), {"share": 40, "unit": None, "hours": 1})()
            agent._queue_run(args, cfg, q)
        finally:
            loop.time.sleep, agent.QUEUE, agent.loop.run = orig
        self.assertGreaterEqual(len(waits), 1)                       # it waited, didn't quit
        self.assertTrue(all(t["status"] in ("done", "partial") for t in q), [t["status"] for t in q])
        self.assertTrue(all(t["result"]["passes"] >= 1 for t in q))  # every task actually worked
        finals = []
        for log in (tmp / "runs").glob("*/log.jsonl"):
            finals += [json.loads(l) for l in log.read_text().splitlines() if '"final"' in l]
        self.assertEqual(len(finals), 3)                             # no wasted summaries

    def test_until_leaves_tasks_queued_and_no_wait_stops_at_cap(self):
        import agent
        from test_agent import make_env
        tmp = Path(tempfile.mkdtemp())
        cfg = make_env(tmp, FAKE_STEP=6, FAKE_WORDS=60)
        cfg["budget"]["per_window"] = True
        (tmp / "window.json").write_text(json.dumps({"pct": 70.0, "resets_at": time.time() + 3600}))
        slept = []
        orig = (loop.time.sleep, agent.QUEUE, loop.run)
        loop.time.sleep = slept.append
        agent.QUEUE = tmp / "queue.json"
        agent.loop.run = lambda task, skill, cfg, **kw: orig[2](task, skill, cfg, root=tmp, **kw)
        try:
            q = [{"task": "T0", "skill": "research", "status": "pending"}]
            args = type("A", (), {"share": 40, "unit": None, "hours": 1, "until": None, "no_wait": True})()
            agent._queue_run(args, cfg, q)
            self.assertEqual(slept, [])                       # --no-wait: never slept for a reset
            past = (dt.datetime.now() + dt.timedelta(minutes=5)).strftime("%H:%M")
            q2 = [{"task": "T1", "skill": "research", "status": "pending"}]
            args.until = past                                 # < 15 min left: start nothing
            agent._queue_run(args, cfg, q2)
            self.assertEqual(q2[0]["status"], "pending")
        finally:
            loop.time.sleep, agent.QUEUE, agent.loop.run = orig


if __name__ == "__main__":
    unittest.main()
