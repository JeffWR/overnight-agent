"""Offline tests. A fake `claude` (tests/fake_claude.py) simulates calls and the 5-hour window.

Run: python3 -m unittest discover -s tests -v
"""
import json
import os
import sys
import tempfile
from core import tomlcompat as tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core import loop  # noqa: E402
from core.budget import Meter  # noqa: E402
from core.claude import CallResult, RateReading  # noqa: E402

FAKE = ROOT / "tests" / "fake_claude.py"


def make_env(tmp: Path, probes=("stream", "tokens"), **fake):
    cfg = tomllib.loads((ROOT / "config.toml").read_text())
    cfg["agent"]["claude_bin"] = str(FAKE)
    cfg["budget"]["probes"] = list(probes)      # no oauth/statusline: offline + deterministic
    cfg["budget"]["per_window"] = False         # tests opt in to per-window budgets explicitly
    cfg["budget"]["fallback"]["window_tokens"]["pro"] = 44000   # small window so fake calls register
    (tmp / "skills").symlink_to(ROOT / "skills")
    os.environ["FAKE_STATE"] = str(tmp / "window.json")
    for k in ("FAKE_STEP", "FAKE_WORDS", "FAKE_STREAM"):
        os.environ.pop(k, None)
    for k, v in fake.items():
        os.environ[k] = str(v)
    return cfg


class LoopTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def test_per_window_share_waits_for_reset_then_continues(self):
        cfg = make_env(self.tmp, FAKE_STEP=3, FAKE_WORDS=40)
        cfg["budget"]["per_window"] = True
        state = self.tmp / "window.json"
        state.write_text(json.dumps({"pct": 10.0, "resets_at": __import__("time").time() + 3600}))
        waits = []

        def fake_sleep(sec):            # simulate the window resetting while we "sleep"
            waits.append(sec)
            state.write_text(json.dumps({"pct": 0.0, "resets_at": __import__("time").time() + 5 * 3600}))

        orig = loop.time.sleep
        loop.time.sleep = fake_sleep
        try:
            s = loop.run("T", "research", cfg, share=12, max_hours=8, root=self.tmp)
        finally:
            loop.time.sleep = orig
        self.assertGreaterEqual(len(waits), 1)          # it waited instead of stopping
        self.assertGreaterEqual(s["windows_seen"], 2)   # and kept working in the next window

    def test_first_reading_of_busy_window_is_not_the_pass_cost(self):
        # 2026-12-14: the window was already ~58% used; the first pass was logged at 94 points,
        # so every later task thought one pass cost more than its whole share.
        cfg = make_env(self.tmp, FAKE_STEP=2, FAKE_WORDS=400)
        cfg["budget"]["per_window"] = True
        cfg["budget"]["probes"] = ["stream"]
        (self.tmp / "window.json").write_text(json.dumps({"pct": 58.0, "resets_at": __import__("time").time() + 3600}))
        loop.run("T", "research", cfg, share=90, max_hours=1, root=self.tmp)
        logs = list((self.tmp / "runs").glob("*/log.jsonl"))
        passes = [json.loads(l) for l in logs[0].read_text().splitlines() if '"pass"' in l]
        self.assertLess(passes[0]["cost"], 20)

    def test_no_final_call_when_no_pass_ran(self):
        cfg = make_env(self.tmp, FAKE_STEP=2, FAKE_WORDS=400)
        cfg["budget"]["per_window"] = True
        cfg["budget"]["wait_for_reset"] = False
        (self.tmp / "window.json").write_text(json.dumps({"pct": 99.0, "resets_at": __import__("time").time() + 3600}))
        s = loop.run("T", "research", cfg, share=1, max_hours=1, root=self.tmp)   # below the reserve
        self.assertEqual(s["passes"], 0)
        self.assertFalse((Path(s["workspace"]) / "MORNING.md").exists())

    def test_finishes_when_reviewer_says_done(self):
        cfg = make_env(self.tmp, FAKE_STEP=1, FAKE_WORDS=400)
        s = loop.run("Research tapering for an Ironman", "research", cfg, share=50, root=self.tmp)
        self.assertEqual(s["stop"], "done")
        self.assertEqual(s["source"], "stream")
        self.assertTrue((Path(s["workspace"]) / "MORNING.md").exists())
        self.assertLess(s["spent"], 50)
        recs = [json.loads(l) for l in (self.tmp / "runs" / s["run_id"] / "log.jsonl").open()]
        p1 = next(r for r in recs if r["kind"] == "pass")
        self.assertEqual(p1["calls"]["build"]["cache_read"], 1000)    # per-role token breakdown
        self.assertEqual(p1["calls"]["check"]["out"], 400)
        self.assertIn("final", recs[-1]["calls"])

    def test_stops_near_share_using_real_percentage(self):
        cfg = make_env(self.tmp, FAKE_STEP=2, FAKE_WORDS=60)  # slow progress, 2% per call
        s = loop.run("Slow task", "research", cfg, share=20, root=self.tmp)
        self.assertIn(s["stop"], ("budget", "stalled"))
        self.assertEqual(s["stop"], "budget")
        self.assertLessEqual(s["spent"], 20 + 2)   # final report may use the reserve
        self.assertGreater(s["spent"], 20 - 6 - 5)  # didn't quit early: within a pass + reserve

    def test_token_fallback_when_no_percentage(self):
        cfg = make_env(self.tmp, FAKE_STREAM=0, FAKE_WORDS=60)
        s = loop.run("No usage data", "research", cfg, share=20, root=self.tmp)
        self.assertEqual(s["source"], "tokens")
        self.assertEqual(s["stop"], "budget")

    def test_tuner_learns_from_runs(self):
        cfg = make_env(self.tmp, FAKE_STEP=1, FAKE_WORDS=400)
        loop.run("A", "research", cfg, share=40, root=self.tmp)
        loop.run("B", "research", cfg, share=40, root=self.tmp)
        st = json.loads((self.tmp / "state" / "tuning.json").read_text())
        self.assertIn("pass_cost", st["skills"]["research"])
        self.assertIn("build", st["skills"]["research"]["models"])
        self.assertIn("window_tokens", st)          # calibrated from real readings
        lessons = (self.tmp / "state" / "lessons" / "research.md").read_text()
        self.assertIn("Search primary sources first", lessons)
        self.assertEqual(lessons.count("Search primary sources first"), 1)  # deduplicated


class MeterTests(unittest.TestCase):
    def cfg(self):
        c = tomllib.loads((ROOT / "config.toml").read_text())
        c["budget"]["probes"] = ["stream", "tokens"]
        c["budget"]["per_window"] = False
        return c

    def test_per_window_cap_is_absolute(self):
        c = self.cfg()
        c["budget"]["per_window"] = True
        m = Meter(c, "window_pct", 80, window_tokens=1e12)
        m.observe(self.call(60, 1000))      # others already used 60% of this window
        self.assertAlmostEqual(m.remaining(), 20, places=3)

    def call(self, pct, resets_at, tokens=1000):
        return CallResult(ok=True, text="", model="x",
                          usage={"input_tokens": tokens},
                          readings=[RateReading("five_hour", pct, resets_at, "allowed", "stream")])

    def test_window_reset_mid_run_is_counted(self):
        m = Meter(self.cfg(), "window_pct", 50, window_tokens=1e12)
        m.observe(self.call(60, 1000))
        m.observe(self.call(80, 1000))      # +20 in the first window
        m.observe(self.call(5, 19000))      # window reset; new one started from 0
        m.observe(self.call(15, 19000))
        self.assertAlmostEqual(m.spent(), 20 + 15, places=3)

    def test_usd_unit(self):
        m = Meter(self.cfg(), "usd", 1.0, window_tokens=44000)
        r = self.call(10, 1000)
        r.cost_usd = 0.25
        m.observe(r); m.observe(r)
        self.assertAlmostEqual(m.spent(), 0.5)


class StreamParsing(unittest.TestCase):
    def test_usage_survives_a_missing_result_event(self):
        from core.claude import parse_stream
        u = {"input_tokens": 5, "output_tokens": 7, "cache_creation_input_tokens": 100,
             "cache_read_input_tokens": 1000}
        lines = [json.dumps({"type": "assistant", "message": {"id": i, "usage": u}})
                 for i in ("a", "a", "b")]               # "a" repeats: one entry per message
        r = parse_stream(lines, "sonnet")
        self.assertFalse(r.ok)
        self.assertEqual(r.usage["cache_creation_input_tokens"], 200)
        self.assertTrue(r.usage["partial"])


class ReviewParsing(unittest.TestCase):
    def test_takes_last_json(self):
        r = loop.parse_review('notes {"x":1}\n{"score": 7.5, "done": false, "issues": ["a"], "next_step": "b"}')
        self.assertEqual(r["score"], 7.5)

    def test_bad_json(self):
        self.assertTrue(loop.parse_review("no json here").get("parse_error"))


class DetachTests(unittest.TestCase):
    """Night 1 lesson: runs launched as children of a chat died with it."""

    def setUp(self):
        self.saved = {k: os.environ.get(k) for k in ("CLAUDECODE", "OVERNIGHT_DETACHED")}

    def tearDown(self):
        for k, v in self.saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    def test_refuses_inside_chat_session(self):
        from core import detach
        os.environ["CLAUDECODE"] = "1"; os.environ.pop("OVERNIGHT_DETACHED", None)
        with self.assertRaises(SystemExit):
            detach.guard(foreground=False)
        detach.guard(foreground=True)                 # explicit short test is allowed
        os.environ["OVERNIGHT_DETACHED"] = "1"
        detach.guard(foreground=False)                # launched by start/schedule: fine

    def test_detached_env_drops_chat_markers(self):
        from core import detach
        os.environ["CLAUDECODE"] = "1"
        env = detach.detached_env({"agent": {"claude_bin": "claude"}})
        self.assertNotIn("CLAUDECODE", env)
        self.assertEqual(env["OVERNIGHT_DETACHED"], "1")

    def test_launchd_plist_is_valid(self):
        import plistlib
        from core import detach
        x = detach.launchd_plist(ROOT, detach.LABEL_NOW, ["py", "agent.py", "run", "a & <b>"],
                                 Path("/tmp/x.log"), {"PATH": "/bin", "OVERNIGHT_DETACHED": "1"},
                                 "<key>RunAtLoad</key><true/>")
        d = plistlib.loads(x.encode())
        self.assertEqual(d["ProgramArguments"][-1], "a & <b>")
        self.assertTrue(d["RunAtLoad"])


if __name__ == "__main__":
    unittest.main()
