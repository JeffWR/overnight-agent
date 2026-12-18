"""Tests for the content skill's free checks: hook_present and duration_fits_channel."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core import skills  # noqa: E402


def _ws(script: str, shotlist: str = "# Shotlist\n") -> Path:
    tmp = Path(tempfile.mkdtemp())
    (tmp / "script.md").write_text(script)
    (tmp / "shotlist.md").write_text(shotlist)
    return tmp


class HookPresentCheck(unittest.TestCase):
    sk = None

    @classmethod
    def setUpClass(cls):
        cls.sk = skills.load("content", ROOT / "skills")

    def _run(self, ws):
        return {c["check"]: c for c in self.sk.run_checks(ws)}

    def test_hook_heading_passes(self):
        ws = _ws("# Title\n\n**Channel:** TikTok\n**Duration:** ~30s\n\n## Hook (0-2s)\nWatch this.\n")
        c = self._run(ws)
        self.assertTrue(c["hook section in script.md"]["ok"])

    def test_hook_bold_passes(self):
        ws = _ws("**Channel:** TikTok\n**Duration:** ~30s\n**Hook:** Grab attention now\n\nBody text.\n")
        c = self._run(ws)
        self.assertTrue(c["hook section in script.md"]["ok"])

    def test_no_hook_fails(self):
        ws = _ws("**Channel:** TikTok\n**Duration:** ~30s\n\n## Beat 1\nSomething.\n")
        c = self._run(ws)
        self.assertFalse(c["hook section in script.md"]["ok"])

    def test_missing_script_fails(self):
        tmp = Path(tempfile.mkdtemp())
        (tmp / "shotlist.md").write_text("# Shotlist\n")
        checks = {r["check"]: r for r in self.sk.run_checks(tmp)}
        self.assertFalse(checks["script.md exists"]["ok"])


class DurationFitsChannelCheck(unittest.TestCase):
    sk = None

    @classmethod
    def setUpClass(cls):
        cls.sk = skills.load("content", ROOT / "skills")

    def _run(self, ws):
        return {c["check"]: c for c in self.sk.run_checks(ws)}

    def _script(self, channel, duration):
        return (
            f"# Title\n\n**Channel:** {channel}\n**Duration:** {duration}\n\n"
            "## Hook (0-2s)\nWatch this.\n\n## Caption\nGreat video.\n\n## Hashtags\n#run\n"
        )

    def test_tiktok_valid_seconds(self):
        ws = _ws(self._script("TikTok", "~30s"))
        c = self._run(ws)
        self.assertTrue(c["duration estimate fits channel"]["ok"])

    def test_tiktok_too_short(self):
        ws = _ws(self._script("TikTok", "~15s"))
        c = self._run(ws)
        self.assertFalse(c["duration estimate fits channel"]["ok"])

    def test_tiktok_too_long(self):
        ws = _ws(self._script("Reels", "~60s"))
        c = self._run(ws)
        self.assertFalse(c["duration estimate fits channel"]["ok"])

    def test_tiktok_boundary_low(self):
        ws = _ws(self._script("TikTok", "~20s"))
        c = self._run(ws)
        self.assertTrue(c["duration estimate fits channel"]["ok"])

    def test_tiktok_boundary_high(self):
        ws = _ws(self._script("Instagram", "~45s"))
        c = self._run(ws)
        self.assertTrue(c["duration estimate fits channel"]["ok"])

    def test_youtube_valid_range(self):
        ws = _ws(self._script("YouTube", "7-8 min"))
        c = self._run(ws)
        self.assertTrue(c["duration estimate fits channel"]["ok"])

    def test_youtube_too_short(self):
        ws = _ws(self._script("YouTube", "3-4 min"))
        c = self._run(ws)
        self.assertFalse(c["duration estimate fits channel"]["ok"])

    def test_youtube_too_long(self):
        ws = _ws(self._script("YouTube", "12-15 min"))
        c = self._run(ws)
        self.assertFalse(c["duration estimate fits channel"]["ok"])

    def test_youtube_exact_boundary(self):
        ws = _ws(self._script("YouTube", "6 min"))
        c = self._run(ws)
        self.assertTrue(c["duration estimate fits channel"]["ok"])

    def test_no_channel_line_skips(self):
        ws = _ws("## Hook (0-2s)\nWatch this.\n\n**Duration:** ~30s\n")
        c = self._run(ws)
        self.assertTrue(c["duration estimate fits channel"]["ok"])
        self.assertIn("skipped", c["duration estimate fits channel"]["msg"])

    def test_missing_duration_line_fails(self):
        ws = _ws("**Channel:** TikTok\n\n## Hook (0-2s)\nWatch this.\n")
        c = self._run(ws)
        self.assertFalse(c["duration estimate fits channel"]["ok"])

    def test_unknown_channel_skips(self):
        ws = _ws(self._script("LinkedIn", "2-3 min"))
        c = self._run(ws)
        self.assertTrue(c["duration estimate fits channel"]["ok"])
        self.assertIn("skipped", c["duration estimate fits channel"]["msg"])

    # YouTube Shorts: 15-60 s range, must not fall into TikTok (20-45s) or YouTube (6-10 min)
    def test_youtube_shorts_valid(self):
        ws = _ws(self._script("YouTube Shorts", "~45s"))
        c = self._run(ws)
        self.assertTrue(c["duration estimate fits channel"]["ok"])
        self.assertIn("Shorts", c["duration estimate fits channel"]["msg"])

    def test_youtube_shorts_boundary_low(self):
        ws = _ws(self._script("YouTube Shorts", "~15s"))
        c = self._run(ws)
        self.assertTrue(c["duration estimate fits channel"]["ok"])

    def test_youtube_shorts_boundary_high(self):
        ws = _ws(self._script("YouTube Shorts", "~60s"))
        c = self._run(ws)
        self.assertTrue(c["duration estimate fits channel"]["ok"])

    def test_youtube_shorts_too_short(self):
        ws = _ws(self._script("YouTube Shorts", "~10s"))
        c = self._run(ws)
        self.assertFalse(c["duration estimate fits channel"]["ok"])

    def test_youtube_shorts_too_long(self):
        ws = _ws(self._script("YouTube Shorts", "~90s"))
        c = self._run(ws)
        self.assertFalse(c["duration estimate fits channel"]["ok"])

    def test_youtube_shorts_not_treated_as_long_youtube(self):
        # "YouTube Shorts" must NOT be routed into the 6-10 min YouTube check
        ws = _ws(self._script("YouTube Shorts", "~45s"))
        c = self._run(ws)
        # Should pass and report Shorts range, not minutes
        self.assertTrue(c["duration estimate fits channel"]["ok"])
        self.assertNotIn("min", c["duration estimate fits channel"]["msg"])


class SkillLoadable(unittest.TestCase):
    def test_content_skill_loads(self):
        sk = skills.load("content", ROOT / "skills")
        self.assertEqual(sk.name, "content")
        self.assertIn("build", sk.roles)
        self.assertIn("check", sk.roles)
        self.assertEqual(sk.spec["deliverable"], "script.md")

    def test_content_in_available(self):
        self.assertIn("content", skills.available(ROOT / "skills"))


if __name__ == "__main__":
    unittest.main()
