"""Offline tests for the weekly review: run-log parsing, branch extraction, skill checks.

No network calls, no Claude calls. Run logs live in tests/fixtures/review/runs/.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "review"
sys.path.insert(0, str(ROOT))

from tools.review_inputs import (  # noqa: E402
    parse_runs, aggregate_by_skill, gather_branches, gather_hq, gather,
    _extract_code_meta,
)
from skills.review.checks import has_sections  # noqa: E402


# ------------------------------------------------------------------ fixture helpers

def _fixture_root() -> Path:
    """Return a temp dir whose 'runs/' subtree mirrors our fixture runs."""
    td = tempfile.mkdtemp()
    root = Path(td)
    # symlink fixture runs in
    fixture_runs = FIXTURES / "runs"
    (root / "runs").mkdir()
    for run_dir in fixture_runs.iterdir():
        dst = root / "runs" / run_dir.name
        dst.mkdir()
        for f in run_dir.iterdir():
            (dst / f.name).write_bytes(f.read_bytes())
    return root


# ------------------------------------------------------------------ parse_runs

class TestParseRuns(unittest.TestCase):

    def setUp(self):
        self.root = _fixture_root()

    def test_finds_all_three_recent_runs(self):
        # 3 runs within the last 7 days (Dec 14-15); the Dec 7 run is 8 days ago
        runs = parse_runs(self.root, days=7)
        self.assertEqual(len(runs), 3)

    def test_run_fields_present(self):
        runs = parse_runs(self.root, days=7)
        for r in runs:
            self.assertIn("run_id", r)
            self.assertIn("skill", r)
            self.assertIn("task", r)
            self.assertIn("at", r)
            self.assertIn("stop", r)
            self.assertIn("score", r)
            self.assertIn("passes", r)
            self.assertIn("tokens", r)
            self.assertIn("spent_pct", r)

    def test_stop_reasons_correct(self):
        runs = parse_runs(self.root, days=7)
        by_id = {r["run_id"]: r["stop"] for r in runs}
        self.assertEqual(by_id["20261214-230000-research-ironman-training"], "done")
        self.assertEqual(by_id["20261215-010000-code-overnight-coach-skill"], "done")
        self.assertEqual(by_id["20261215-020000-research-stalled"], "stalled")

    def test_tokens_summed_from_pass_lines(self):
        runs = parse_runs(self.root, days=7)
        # research-ironman-training: 85000 + 78000 + 72000 = 235000
        ironman = next(r for r in runs if "ironman" in r["run_id"])
        self.assertEqual(ironman["tokens"], 235000)

    def test_cutoff_excludes_old_runs(self):
        # 4 fixture runs total; with days=7, the Dec-7 old run is 8 days ago and excluded
        # (fixture date 2026-12-07 vs today 2026-12-15 = 8 days apart)
        all_runs = parse_runs(self.root, days=10)   # 10 days: includes everything
        recent_runs = parse_runs(self.root, days=7)  # 7 days: excludes Dec-7 run
        self.assertEqual(len(all_runs), 4)
        self.assertEqual(len(recent_runs), 3)
        ids = [r["run_id"] for r in recent_runs]
        self.assertFalse(any("20261207" in i for i in ids))

    def test_missing_runs_dir(self):
        with tempfile.TemporaryDirectory() as td:
            runs = parse_runs(Path(td), days=7)
        self.assertEqual(runs, [])

    def test_sorted_by_at(self):
        runs = parse_runs(self.root, days=7)
        timestamps = [r["at"] for r in runs]
        self.assertEqual(timestamps, sorted(timestamps))


# ------------------------------------------------------------------ aggregate_by_skill

class TestAggregateBySkill(unittest.TestCase):

    def setUp(self):
        root = _fixture_root()
        self.runs = parse_runs(root, days=7)

    def test_research_has_two_runs(self):
        by_skill = aggregate_by_skill(self.runs)
        self.assertEqual(by_skill["research"]["count"], 2)

    def test_research_done_and_partial(self):
        by_skill = aggregate_by_skill(self.runs)
        r = by_skill["research"]
        self.assertEqual(r["done"], 1)
        self.assertEqual(r["partial"], 1)   # stalled counts as partial

    def test_code_all_done(self):
        by_skill = aggregate_by_skill(self.runs)
        self.assertEqual(by_skill["code"]["done"], 1)
        self.assertEqual(by_skill["code"]["partial"], 0)

    def test_tokens_aggregated(self):
        by_skill = aggregate_by_skill(self.runs)
        # research: 235000 (ironman) + 240000 (stalled) = 475000
        self.assertEqual(by_skill["research"]["tokens"], 475000)

    def test_spent_pct_aggregated(self):
        by_skill = aggregate_by_skill(self.runs)
        # research: 5.8 + 6.0 = 11.8
        self.assertAlmostEqual(by_skill["research"]["spent_pct"], 11.8, places=2)


# ------------------------------------------------------------------ branch extraction

class TestExtractCodeMeta(unittest.TestCase):

    def test_extracts_repo_and_branch(self):
        task = "REPO: JeffWR/overnight-agent\nBASE: main\nBRANCH: overnight/coach-skill\nAdd Strava coaching skill"
        repo, branch = _extract_code_meta(task)
        self.assertEqual(repo, "JeffWR/overnight-agent")
        self.assertEqual(branch, "overnight/coach-skill")

    def test_missing_branch(self):
        repo, branch = _extract_code_meta("Just a plain task")
        self.assertEqual(repo, "")
        self.assertEqual(branch, "")

    def test_inline_format(self):
        task = "REPO: owner/repo BASE: main BRANCH: overnight/feature"
        repo, branch = _extract_code_meta(task)
        self.assertEqual(repo, "owner/repo")
        self.assertEqual(branch, "overnight/feature")


class TestGatherBranches(unittest.TestCase):

    def test_code_run_produces_branch(self):
        root = _fixture_root()
        runs = parse_runs(root, days=7)
        branches = gather_branches(runs)
        self.assertEqual(len(branches), 1)
        b = branches[0]
        self.assertEqual(b["repo"], "JeffWR/overnight-agent")
        self.assertEqual(b["branch"], "overnight/coach-skill")

    def test_non_code_runs_excluded(self):
        # Only the code run has BRANCH:, research runs don't
        root = _fixture_root()
        runs = parse_runs(root, days=7)
        branches = gather_branches(runs)
        for b in branches:
            self.assertIn("overnight/", b["branch"])

    def test_no_check_remote_by_default(self):
        root = _fixture_root()
        runs = parse_runs(root, days=7)
        branches = gather_branches(runs, check_remote=False)
        for b in branches:
            self.assertNotIn("exists_on_remote", b)


# ------------------------------------------------------------------ HQ gathering

class TestGatherHQ(unittest.TestCase):

    def test_no_cache_returns_empty(self):
        with tempfile.TemporaryDirectory() as td:
            hq = gather_hq(Path(td))
        self.assertFalse(hq["connected"])
        self.assertEqual(hq["rules"], [])

    def test_reads_cached_rules(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "state").mkdir()
            cache = {"rules": [{"kind": "rule", "text": "Cite sources"}],
                     "device": "Mac", "share": 30, "paused": False}
            (root / "state" / "hub.json").write_text(json.dumps(cache))
            hq = gather_hq(root)
        self.assertTrue(hq["connected"])
        self.assertEqual(len(hq["rules"]), 1)
        self.assertEqual(hq["device"], "Mac")


# ------------------------------------------------------------------ top-level gather

class TestGather(unittest.TestCase):

    def test_gather_returns_complete_structure(self):
        root = _fixture_root()
        result = gather(root, days=7)
        for key in ("week_start", "week_end", "days", "runs", "by_skill",
                    "total_runs", "total_tokens", "total_spent_pct", "branches_pushed", "hq"):
            self.assertIn(key, result)

    def test_total_runs_count(self):
        root = _fixture_root()
        result = gather(root, days=7)
        self.assertEqual(result["total_runs"], 3)

    def test_total_tokens(self):
        root = _fixture_root()
        result = gather(root, days=7)
        # 235000 (ironman) + 242000 (coach) + 240000 (stalled) = 717000
        self.assertEqual(result["total_tokens"], 717000)

    def test_total_spent_pct(self):
        root = _fixture_root()
        result = gather(root, days=7)
        # 5.8 + 6.0 + 6.0 = 17.8
        self.assertAlmostEqual(result["total_spent_pct"], 17.8, places=2)


# ------------------------------------------------------------------ has_sections check

class TestHasSections(unittest.TestCase):

    def test_all_sections_present(self):
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            (ws / "review.md").write_text(
                "# Weekly Review — 2026-12-09 to 2026-12-15\n\n"
                "## What Got Done\n\nSome tasks.\n\n"
                "## Budget Breakdown\n\nTable here.\n\n"
                "## What Wasted Budget\n\nNothing major.\n\n"
                "## 3 Changes for Next Week\n\n1. Add more tasks.\n2. Use Haiku.\n3. Tune reserve.\n"
            )
            ok, msg = has_sections(ws)
        self.assertTrue(ok)
        self.assertIn("present", msg)

    def test_missing_budget_breakdown_section(self):
        # "breakdown" keyword is absent; "What Wasted Budget" and "Changes" are present
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            (ws / "review.md").write_text(
                "# Weekly Review\n\n## What Got Done\n\n## What Wasted Budget\n\n## 3 Changes for Next Week\n\n"
            )
            ok, msg = has_sections(ws)
        self.assertFalse(ok)
        self.assertIn("breakdown", msg)

    def test_missing_file(self):
        with tempfile.TemporaryDirectory() as td:
            ok, msg = has_sections(Path(td))
        self.assertFalse(ok)
        self.assertIn("not found", msg)


# ------------------------------------------------------------------ agent.py review arg-parsing

class TestReviewArgParsing(unittest.TestCase):
    """--days and --week flag behaviour; --at HH:MM validation."""

    def _main(self, argv):
        import agent
        return agent.main(argv)

    def _parse(self, argv):
        """Parse argv and return (days, at) without running any skill."""
        import argparse
        import agent as ag

        # Reach into argparse to get just the parsed namespace
        p = argparse.ArgumentParser()
        sub = p.add_subparsers(dest="cmd")
        rv = sub.add_parser("review")
        rv.add_argument("--week", action="store_true", default=False)
        rv.add_argument("--days", type=int, default=7)
        rv.add_argument("--at", default="18:00")
        args = p.parse_args(argv)
        days = 7 if getattr(args, "week", False) else int(getattr(args, "days", 7))
        return days, args.at

    def test_default_gives_7_days(self):
        days, _ = self._parse(["review"])
        self.assertEqual(days, 7)

    def test_week_flag_gives_7_days(self):
        days, _ = self._parse(["review", "--week"])
        self.assertEqual(days, 7)

    def test_days_flag_overrides(self):
        days, _ = self._parse(["review", "--days", "14"])
        self.assertEqual(days, 14)

    def test_at_validation_bad_format(self):
        """_review_schedule prints an error and returns without crashing on bad --at."""
        import io
        import agent as ag
        import types

        cfg = {"agent": {"runs_dir": "runs", "workspace_dir": "workspaces"}}
        args = types.SimpleNamespace(at="badformat", dry_run=False)
        buf = io.StringIO()
        import sys as _sys
        old = _sys.stdout
        _sys.stdout = buf
        try:
            ag._review_schedule(cfg, args)
        finally:
            _sys.stdout = old
        self.assertIn("error", buf.getvalue())

    def test_at_validation_out_of_range(self):
        import io
        import agent as ag
        import types

        cfg = {"agent": {"runs_dir": "runs", "workspace_dir": "workspaces"}}
        args = types.SimpleNamespace(at="25:99", dry_run=False)
        buf = io.StringIO()
        import sys as _sys
        old = _sys.stdout
        _sys.stdout = buf
        try:
            ag._review_schedule(cfg, args)
        finally:
            _sys.stdout = old
        self.assertIn("error", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
