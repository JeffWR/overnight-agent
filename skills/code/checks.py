"""Free checks for the code skill: is the work on the right branch, and is it pushed?"""
import re
import subprocess
from pathlib import Path


def _git(ws: Path, *args) -> str:
    r = subprocess.run(["git", "-C", str(ws / "repo"), *args], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def _branch(ws: Path) -> str:
    m = re.search(r"^BRANCH:\s*(\S+)", (ws / "TASK.md").read_text(errors="ignore"), re.M)
    return m.group(1) if m else ""


def _skipped(ws: Path) -> bool:
    p = ws / "BRANCH.md"
    return p.exists() and p.read_text(errors="ignore").lstrip().upper().startswith("SKIP")


def only_on_branch(ws: Path):
    if _skipped(ws):
        return True, "skipped: Jeff already covered this"
    want, have = _branch(ws), _git(ws, "rev-parse", "--abbrev-ref", "HEAD")
    if not (ws / "repo").exists():
        return False, "repo/ not cloned yet"
    return have == want, f"on {have or '?'} (want {want})"


def pushed(ws: Path):
    if _skipped(ws):
        return True, "skipped: nothing to push"
    if not (ws / "repo").exists():
        return False, "repo/ not cloned yet"
    dirty = _git(ws, "status", "--porcelain")
    ahead = _git(ws, "rev-list", "--count", "@{u}..HEAD")
    if ahead == "":
        return False, "branch has no upstream yet: git push -u origin <branch>"
    if dirty:
        return False, "uncommitted changes"
    return ahead == "0", f"{ahead} commit(s) not pushed" if ahead != "0" else "all pushed"
