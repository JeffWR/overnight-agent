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


# ---------------------------------------------------------------- hooks (save tokens)
# Everything below runs in Python, so it costs no tokens. Before these hooks, every feature
# run spent its first build turns cloning, running npm ci, reading git logs and exploring the
# repo, and every one of those outputs was written into Claude's prompt cache.
import hashlib
import os
import shutil
import sys

DIFF_MAX = 40000          # chars of diff put in the reviewer's prompt (~10k tokens)
MAP_MAX = 12000           # chars of repo map put in every build prompt (~3k tokens)
SKIP_FILES = ("package-lock.json", "yarn.lock", "pnpm-lock.yaml")
SKIP_EXT = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".svg", ".woff", ".woff2",
            ".ttf", ".mp4", ".pdf", ".zip")
SYMBOLS = re.compile(r"^\s*(?:export\s+(?:default\s+)?(?:async\s+)?(?:function\*?|const|let|class)"
                     r"\s+(\w+)|def\s+(\w+)|class\s+(\w+)|create\s+table\s+(?:if\s+not\s+exists\s+)?"
                     r"([\w.]+))", re.M | re.I)


def _fields(ws: Path) -> dict:
    t = (ws / "TASK.md").read_text(errors="ignore")
    return {k: (re.search(rf"^{k}:\s*(\S+)", t, re.M) or [None, ""])[1]
            for k in ("REPO", "BASE", "BRANCH")}


def _run(cmd, cwd=None, timeout=900) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)


def _has(repo: Path, ref: str) -> bool:
    return _run(["git", "-C", str(repo), "rev-parse", "--verify", "-q", ref]).returncode == 0


def _copy_tree(src: Path, dst: Path):
    # APFS clone on macOS: instant and takes no extra disk. Plain copy elsewhere.
    if sys.platform == "darwin" and _run(["cp", "-cR", str(src), str(dst)]).returncode == 0:
        return
    shutil.copytree(src, dst, symlinks=True)


def prepare(ws: Path, task: str) -> str:
    """Clone from a local mirror, pick the start point, install deps, map the repo."""
    f = _fields(ws)
    if not f["REPO"] or not f["BRANCH"] or (ws / "repo").exists():
        return "nothing to prepare"
    # CODE_SKILL_GIT_URL lets the offline tests point at a local repo instead of GitHub.
    url = os.environ.get("CODE_SKILL_GIT_URL", "https://github.com/{repo}.git").format(repo=f["REPO"])
    cache = ws.parent / "_cache" / f["REPO"].replace("/", "__")
    cache.mkdir(parents=True, exist_ok=True)
    mirror, repo, notes = cache / "mirror.git", ws / "repo", []

    # 1. clone: refresh one bare mirror per repo, then clone locally from it (no re-download)
    r = (_run(["git", "-C", str(mirror), "remote", "update", "--prune"]) if mirror.exists()
         else _run(["git", "clone", "--mirror", url, str(mirror)]))
    if r.returncode != 0:
        return "mirror failed, build step clones itself: " + r.stderr[-200:]
    if _run(["git", "clone", "-q", str(mirror), str(repo)]).returncode != 0:
        return "local clone failed, build step clones itself"
    _run(["git", "-C", str(repo), "remote", "set-url", "origin", url])

    # 2. start point: same rules build.md used to spell out for Claude
    base, branch = f["BASE"] or "main", f["BRANCH"]
    if _has(repo, f"origin/{branch}"):
        start = f"origin/{base}" if _has(repo, f"origin/{base}") else "origin/main"
        _run(["git", "-C", str(repo), "checkout", "-q", "-b", branch, "--track", f"origin/{branch}"])
        notes.append(f"{branch} already exists on origin: checked it out")
    elif not _has(repo, f"origin/{base}") or _run(
            ["git", "-C", str(repo), "merge-base", "--is-ancestor", f"origin/{base}", "origin/main"]
    ).returncode == 0:
        start = "origin/main"
        _run(["git", "-C", str(repo), "checkout", "-q", "-b", branch, start])
        why = "" if base == "main" else f" ({base} is merged into main or gone)"
        notes.append(f"started {branch} from origin/main{why}")
    else:
        start = f"origin/{base}"
        _run(["git", "-C", str(repo), "checkout", "-q", "-b", branch, start])
        m = _run(["git", "-C", str(repo), "merge", "-q", "--no-edit", "origin/main"])
        if m.returncode != 0:
            _run(["git", "-C", str(repo), "merge", "--abort"])
            notes.append(f"started from {start}; merging origin/main CONFLICTS: run "
                         "`git merge origin/main` and resolve it first")
        else:
            notes.append(f"started from {start} and merged origin/main")
    (ws / ".start").write_text(start)

    # 3. dependencies: reuse node_modules for an unchanged package-lock.json
    lock = repo / "package-lock.json"
    if lock.exists():
        key = hashlib.sha1(lock.read_bytes()).hexdigest()[:12]
        cached = cache / f"node_modules-{key}"
        if cached.exists():
            _copy_tree(cached, repo / "node_modules")
            notes.append("node_modules installed from cache (matches package-lock.json)")
        elif shutil.which("npm"):
            r = _run(["npm", "ci", "--silent", "--no-audit", "--no-fund"], cwd=repo, timeout=1200)
            if r.returncode == 0:
                for old in cache.glob("node_modules-*"):
                    shutil.rmtree(old, ignore_errors=True)
                _copy_tree(repo / "node_modules", cached)
                notes.append("ran npm ci (node_modules now cached for later runs)")
            else:
                notes.append("npm ci FAILED: " + (r.stderr or r.stdout)[-300:])

    # 4. what Jeff did by day, and a map of the repo, so Claude doesn't spend turns finding out
    log = _run(["git", "-C", str(repo), "log", "--all", "--since=30.hours", "--date=short",
                "--format=%h %an %ad %D %s"]).stdout.strip().splitlines()
    (ws / "RECENT.md").write_text("\n".join(log[:40]) or "(no commits in the last 30 hours)")
    head = _run(["git", "-C", str(repo), "rev-parse", "--short", "HEAD"]).stdout.strip()
    cmap = cache / f"REPOMAP-{head}.md"
    if not cmap.exists():
        for old in cache.glob("REPOMAP-*.md"):
            old.unlink()
        cmap.write_text(repo_map(repo))
    shutil.copy(cmap, ws / "REPOMAP.md")
    (ws / "SETUP.md").write_text("\n".join(f"- {n}" for n in notes) + "\n")
    return "; ".join(notes)


def repo_map(repo: Path) -> str:
    """Tracked files with size and their top-level names: a cheap table of contents."""
    files = _run(["git", "-C", str(repo), "ls-files"]).stdout.split("\n")
    out = []
    for f in files:
        if not f or f.endswith(SKIP_FILES) or f.lower().endswith(SKIP_EXT):
            continue
        p = repo / f
        try:
            size, text = p.stat().st_size, p.read_text(errors="ignore")
        except OSError:
            continue
        names = [next(g for g in m.groups() if g) for m in SYMBOLS.finditer(text)][:8]
        out.append(f"{f} ({size / 1024:.1f} KB)" + (f": {', '.join(names)}" if names else ""))
    text = "\n".join(out)
    return text if len(text) <= MAP_MAX else text[:MAP_MAX] + "\n... (map truncated)"


def context(ws: Path) -> dict:
    """Prompt parts for build and check. Missing files just leave the placeholder empty."""
    def rd(name, missing=""):
        p = ws / name
        return p.read_text(errors="ignore") if p.exists() else missing
    ctx = {"repomap": rd("REPOMAP.md", "(no map: look around the repo yourself)"),
           "recent": rd("RECENT.md", "(not collected: run the git log yourself)"),
           "setup": rd("SETUP.md", "(nothing prepared: ./repo may be missing)"),
           "branch_md": rd("BRANCH.md", "(missing)")}
    start = rd(".start").strip()
    if start and (ws / "repo").exists():
        args = ["git", "-C", str(ws / "repo"), "diff", f"{start}...HEAD", "--", "."] + \
               [f":(exclude){x}" for x in SKIP_FILES]
        diff = _run(args, timeout=60).stdout
        if len(diff) > DIFF_MAX:
            stat = _run(args[:5] + ["--stat"] + args[5:], timeout=60).stdout
            diff = stat + "\n" + diff[:DIFF_MAX] + "\n... (diff truncated: read the files for the rest)"
        ctx["diff"] = diff or "(no changes yet)"
        ctx["start"] = start
    else:
        ctx["diff"], ctx["start"] = "(no diff available: run git diff yourself)", ""
    return ctx


def final_in_code(ws: Path, stop: str, review: dict) -> bool:
    """A clean finish needs no Claude call: MORNING.md comes from BRANCH.md and the review."""
    if stop != "done" or not (ws / "BRANCH.md").exists():
        return False
    ok, _ = pushed(ws)
    if not ok:
        return False                 # uncommitted work: let the final step rescue it
    body = (ws / "BRANCH.md").read_text(errors="ignore").strip()
    f = _fields(ws)
    if body.upper().startswith("SKIP"):
        verdict = "SKIP " + body.splitlines()[0][5:].strip()
    else:
        m = re.search(r"https://github\.com/\S+/compare/\S+", body)
        link = m.group(0) if m else f"https://github.com/{f['REPO']}/compare/{f['BASE']}...{f['BRANCH']}"
        verdict = f"{'KEEP' if review.get('score', 0) >= 8 else 'MAYBE'} {f['BRANCH']} {link}"
    lines = body.splitlines()
    if lines and lines[0].startswith("#"):
        lines = lines[1:]
    issues = "".join(f"- {i}\n" for i in review.get("issues", []))
    (ws / "MORNING.md").write_text(
        f"{verdict}\n\nReview score {review.get('score', 0):.0f}/10. Written from BRANCH.md "
        f"by code, no final Claude call.\n\n" + "\n".join(lines[:60]).strip() + "\n"
        + (f"\n## Reviewer notes\n{issues}" if issues else ""))
    return True
