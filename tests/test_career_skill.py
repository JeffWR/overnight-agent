"""Tests for the career skill's free checks (offline, no network or Claude calls)."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core import skills  # noqa: E402


def _load():
    return skills.load("career", ROOT / "skills")


def _ws(tmp: Path, resume: str = "", cover: str = "", questions: str = "",
        base: str = "") -> Path:
    if resume:
        (tmp / "resume.md").write_text(resume)
    if cover:
        (tmp / "cover.md").write_text(cover)
    if questions:
        (tmp / "questions.md").write_text(questions)
    if base:
        (tmp / "base_resume.md").write_text(base)
    return tmp


BASE = """\
# Jane Doe

## Experience

**Acme Corp** | Software Engineer Intern | Jun 2024 – Aug 2024
- Built REST API endpoints in Python/FastAPI
- Wrote unit tests with pytest

**Beta Labs** | Research Assistant | Sep 2023 – Dec 2023
- Analysed datasets with pandas and NumPy

## Education
University of California, Irvine – B.S. Computer Science (expected 2026)

## Skills
Python, Go, TypeScript, SQL, Git
"""


class ResumeChecksTest(unittest.TestCase):
    def setUp(self):
        self.sk = _load()

    def _checks(self, ws):
        return {c["check"]: c for c in self.sk.run_checks(ws)}

    def test_all_files_missing(self):
        with tempfile.TemporaryDirectory() as d:
            res = self._checks(Path(d))
            self.assertFalse(res["resume.md exists"]["ok"])
            self.assertFalse(res["cover.md exists"]["ok"])
            self.assertFalse(res["questions.md exists"]["ok"])

    def test_all_files_present_pass(self):
        with tempfile.TemporaryDirectory() as d:
            ws = _ws(Path(d),
                     resume=BASE + "\n" + "word " * 250,
                     cover="Dear Hiring Manager,\n\n" + "word " * 90 + "\n\nSincerely, Jane",
                     questions="1. Tell me about yourself.\n" * 5,
                     base=BASE)
            res = self._checks(ws)
            self.assertTrue(res["resume.md exists"]["ok"])
            self.assertTrue(res["cover.md exists"]["ok"])
            self.assertTrue(res["questions.md exists"]["ok"])
            self.assertTrue(res["resume fits one page (<=700 words)"]["ok"])
            self.assertTrue(res["no invented employers"]["ok"])

    def test_resume_too_long(self):
        with tempfile.TemporaryDirectory() as d:
            ws = _ws(Path(d), resume="word " * 800, base=BASE)
            res = self._checks(ws)
            self.assertFalse(res["resume fits one page (<=700 words)"]["ok"])

    def test_resume_length_exactly_at_limit(self):
        with tempfile.TemporaryDirectory() as d:
            ws = _ws(Path(d), resume="word " * 700, base=BASE)
            res = self._checks(ws)
            self.assertTrue(res["resume fits one page (<=700 words)"]["ok"])

    def test_no_invented_employers_passes_when_all_known(self):
        resume = """\
# Jane Doe
**Acme Corp** | Software Engineer Intern
- Built REST API endpoints in Python
**Beta Labs** | Research Assistant
- Analysed datasets
"""
        with tempfile.TemporaryDirectory() as d:
            ws = _ws(Path(d), resume=resume, base=BASE)
            res = self._checks(ws)
            self.assertTrue(res["no invented employers"]["ok"])

    def test_invented_employer_fails(self):
        resume = """\
# Jane Doe
**FakeCo Industries** | CTO
- Founded a unicorn
"""
        with tempfile.TemporaryDirectory() as d:
            ws = _ws(Path(d), resume=resume, base=BASE)
            res = self._checks(ws)
            self.assertFalse(res["no invented employers"]["ok"])
            self.assertIn("FakeCo", res["no invented employers"]["msg"])

    def test_no_base_resume_skips_employer_check(self):
        """When base_resume.md is absent the employer check passes with a warning."""
        with tempfile.TemporaryDirectory() as d:
            ws = _ws(Path(d), resume="**MysteryInc** | Wizard\n- Did magic\n")
            res = self._checks(ws)
            self.assertTrue(res["no invented employers"]["ok"])
            self.assertIn("skipped", res["no invented employers"]["msg"])

    def test_cover_too_short(self):
        with tempfile.TemporaryDirectory() as d:
            ws = _ws(Path(d),
                     resume="word " * 300,
                     cover="Too short.",
                     questions="q\n" * 5,
                     base=BASE)
            res = self._checks(ws)
            self.assertFalse(res["cover min words"]["ok"])

    def test_skill_toml_loads(self):
        self.assertEqual(self.sk.name, "career")
        self.assertIn("build", self.sk.roles)
        self.assertIn("check", self.sk.roles)
        self.assertIn("compress", self.sk.roles)
        self.assertIn("final", self.sk.roles)


if __name__ == "__main__":
    unittest.main()
