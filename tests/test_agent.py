"""Offline tests. A fake `claude` (tests/fake_claude.py) simulates calls and the 5-hour window.

Run: python3 -m unittest discover -s tests -v
"""
import json
import os
import sys
import tempfile
import tomllib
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

    def test_finishes_when_reviewer_says_done(self):
        cfg = make_env(self.tmp, FAKE_STEP=1, FAKE_WORDS=400)
        s = loop.run("Research tapering for an Ironman", "research", cfg, share=50, root=self.tmp)
        self.assertEqual(s["stop"], "done")
        self.assertEqual(s["source"], "stream")
        self.assertTrue((Path(s["workspace"]) / "MORNING.md").exists())
        self.assertLess(s["spent"], 50)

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
        return c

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


class ReviewParsing(unittest.TestCase):
    def test_takes_last_json(self):
        r = loop.parse_review('notes {"x":1}\n{"score": 7.5, "done": false, "issues": ["a"], "next_step": "b"}')
        self.assertEqual(r["score"], 7.5)

    def test_bad_json(self):
        self.assertTrue(loop.parse_review("no json here").get("parse_error"))


if __name__ == "__main__":
    unittest.main()
