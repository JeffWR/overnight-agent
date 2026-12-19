"""The code skill's free checks: right branch, everything pushed."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core import skills  # noqa: E402


def sh(*a, cwd=None):
    subprocess.run(a, cwd=cwd, check=True, capture_output=True)


class CodeSkillChecks(unittest.TestCase):
    def test_branch_and_push_checks(self):
        tmp = Path(tempfile.mkdtemp())
        origin, ws = tmp / "origin.git", tmp / "ws"
        sh("git", "init", "-q", "--bare", str(origin))
        ws.mkdir()
        (ws / "TASK.md").write_text("# Task\n\nREPO: x/y\nBASE: main\nBRANCH: overnight/demo\n")
        sh("git", "clone", "-q", str(origin), str(ws / "repo"))
        repo = ws / "repo"
        for k, v in (("user.email", "t@t"), ("user.name", "t")):
            sh("git", "config", k, v, cwd=repo)
        sh("git", "checkout", "-q", "-b", "overnight/demo", cwd=repo)
        (repo / "a.txt").write_text("a")
        sh("git", "add", ".", cwd=repo)
        sh("git", "commit", "-qm", "a", cwd=repo)
        sk = skills.load("code", ROOT / "skills")
        res = {c["check"]: c["ok"] for c in sk.run_checks(ws)}
        self.assertFalse(res["branch pushed, nothing unpushed"])     # no upstream yet
        self.assertTrue(res["working on the task's branch"])
        sh("git", "push", "-q", "-u", "origin", "overnight/demo", cwd=repo)
        (ws / "BRANCH.md").write_text("# demo")
        self.assertTrue(all(c["ok"] for c in sk.run_checks(ws)))
        sh("git", "checkout", "-q", "-b", "other", cwd=repo)
        res = {c["check"]: c["ok"] for c in sk.run_checks(ws)}
        self.assertFalse(res["working on the task's branch"])

    def test_skip_passes_checks(self):
        tmp = Path(tempfile.mkdtemp())
        (tmp / "TASK.md").write_text("BRANCH: overnight/x\n")
        (tmp / "repo").mkdir()
        (tmp / "BRANCH.md").write_text("SKIP: covered by main@abc123\n")
        self.assertTrue(all(c["ok"] for c in skills.load("code", ROOT / "skills").run_checks(tmp)))


if __name__ == "__main__":
    unittest.main()
