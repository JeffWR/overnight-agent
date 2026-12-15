"""Gather inputs for the weekly CEO review.

Reads:
  - Run logs for the past N days (runs/*/log.jsonl + summary.json)
  - Git branches pushed by code-skill runs (from task text + git ls-remote)
  - HQ orders/rules via hub link if connected

Returns a dict that the review skill writes to review_inputs.json in the workspace.

Usage:
    from tools.review_inputs import gather
    inputs = gather(ROOT, days=7)

CLI:
    python3 tools/review_inputs.py [--days 7] [--out review_inputs.json]
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


# ------------------------------------------------------------------ run log parsing

def parse_runs(root: Path, days: int = 7) -> list[dict]:
    """Return one dict per run completed in the past `days` days."""
    runs_dir = root / "runs"
    if not runs_dir.exists():
        return []
    cutoff = datetime.datetime.now() - datetime.timedelta(days=days)
    results = []
    for summary_path in sorted(runs_dir.glob("*/summary.json")):
        run_dir = summary_path.parent
        log_path = run_dir / "log.jsonl"
        if not log_path.exists():
            continue
        # Parse start record for skill, task, timestamp
        start_rec = None
        pass_tokens = 0
        pass_count = 0
        final_rec = None
        for raw in log_path.read_text().splitlines():
            try:
                rec = json.loads(raw)
            except json.JSONDecodeError:
                continue
            if rec.get("kind") == "start":
                start_rec = rec
            elif rec.get("kind") == "pass":
                pass_tokens += rec.get("tokens", 0)
                pass_count += 1
            elif rec.get("kind") == "final":
                final_rec = rec
        if not start_rec:
            continue
        at_str = start_rec.get("at", "")
        try:
            at = datetime.datetime.fromisoformat(at_str)
        except (ValueError, TypeError):
            continue
        if at < cutoff:
            continue
        try:
            summary = json.loads(summary_path.read_text())
        except (OSError, json.JSONDecodeError):
            summary = {}
        results.append({
            "run_id": summary.get("run_id", run_dir.name),
            "skill": start_rec.get("skill", ""),
            "task": start_rec.get("task", ""),
            "at": at_str,
            "stop": summary.get("stop", final_rec.get("stop", "") if final_rec else ""),
            "score": summary.get("score", 0.0),
            "passes": summary.get("passes", pass_count),
            "tokens": pass_tokens,
            "spent_pct": summary.get("spent", 0.0),
            "cost_usd": summary.get("cost_usd", 0.0),
        })
    results.sort(key=lambda r: r["at"])
    return results


def aggregate_by_skill(runs: list[dict]) -> dict:
    """Group run stats by skill name."""
    skills: dict[str, dict] = {}
    for r in runs:
        sk = r["skill"] or "unknown"
        if sk not in skills:
            skills[sk] = {"count": 0, "done": 0, "partial": 0, "failed": 0,
                          "tokens": 0, "spent_pct": 0.0, "cost_usd": 0.0}
        s = skills[sk]
        s["count"] += 1
        stop = r.get("stop", "")
        if stop == "done":
            s["done"] += 1
        elif stop in ("budget", "deadline", "window_full", "stalled", "errors", "max_passes"):
            s["partial"] += 1
        else:
            s["failed"] += 1
        s["tokens"] += r.get("tokens", 0)
        s["spent_pct"] = round(s["spent_pct"] + r.get("spent_pct", 0.0), 3)
        s["cost_usd"] = round(s["cost_usd"] + r.get("cost_usd", 0.0), 4)
    return skills


# ------------------------------------------------------------------ branches pushed

_BRANCH_RE = re.compile(r"BRANCH:\s*(\S+)")
_REPO_RE = re.compile(r"REPO:\s*(\S+)")


def _extract_code_meta(task: str) -> tuple[str, str]:
    """Pull REPO: and BRANCH: from a code-skill task string."""
    repo_m = _REPO_RE.search(task)
    branch_m = _BRANCH_RE.search(task)
    return (repo_m.group(1) if repo_m else ""), (branch_m.group(1) if branch_m else "")


def gather_branches(runs: list[dict], check_remote: bool = False) -> list[dict]:
    """Return branches mentioned in code-skill runs. Optionally verify via git ls-remote."""
    seen: dict[str, dict] = {}
    for r in runs:
        if r.get("skill") != "code":
            continue
        repo, branch = _extract_code_meta(r.get("task", ""))
        if not branch:
            continue
        key = f"{repo}/{branch}"
        if key not in seen:
            seen[key] = {"repo": repo, "branch": branch, "run_id": r["run_id"],
                         "at": r["at"], "stop": r.get("stop", "")}
    branches = list(seen.values())
    if check_remote:
        for b in branches:
            repo = b["repo"]
            branch = b["branch"]
            if not repo:
                continue
            try:
                url = f"https://github.com/{repo}.git"
                out = subprocess.check_output(
                    ["git", "ls-remote", "--heads", url, branch],
                    timeout=15, stderr=subprocess.DEVNULL)
                b["exists_on_remote"] = bool(out.strip())
            except (subprocess.CalledProcessError, subprocess.TimeoutExpired, OSError):
                b["exists_on_remote"] = None
    return branches


# ------------------------------------------------------------------ HQ context

def gather_hq(root: Path) -> dict:
    """Return recent HQ rules and any orders from the hub cache."""
    hub_cache = root / "state" / "hub.json"
    try:
        cached = json.loads(hub_cache.read_text())
    except (OSError, json.JSONDecodeError):
        cached = {}
    return {
        "connected": bool(cached),
        "rules": cached.get("rules", []),
        "device": cached.get("device"),
        "paused": cached.get("paused"),
        "share": cached.get("share"),
    }


# ------------------------------------------------------------------ top-level gather

def gather(root: Path = ROOT, days: int = 7) -> dict:
    """Collect all data needed for the weekly review."""
    today = datetime.date.today()
    week_start = (today - datetime.timedelta(days=days - 1)).isoformat()

    runs = parse_runs(root, days=days)
    by_skill = aggregate_by_skill(runs)
    branches = gather_branches(runs)

    total_tokens = sum(r.get("tokens", 0) for r in runs)
    total_spent = round(sum(r.get("spent_pct", 0.0) for r in runs), 3)
    total_usd = round(sum(r.get("cost_usd", 0.0) for r in runs), 4)

    # Count window-pct vs USD runs
    hq = gather_hq(root)

    return {
        "week_start": week_start,
        "week_end": today.isoformat(),
        "days": days,
        "runs": runs,
        "by_skill": by_skill,
        "total_runs": len(runs),
        "total_tokens": total_tokens,
        "total_spent_pct": total_spent,
        "total_cost_usd": total_usd,
        "branches_pushed": branches,
        "hq": hq,
    }


# ------------------------------------------------------------------ CLI

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--days", type=int, default=7, help="how many days back to look")
    p.add_argument("--out", default="review_inputs.json", help="output file path")
    args = p.parse_args()
    inputs = gather(ROOT, days=args.days)
    out = Path(args.out)
    out.write_text(json.dumps(inputs, indent=2))
    print(f"wrote {out} ({len(inputs['runs'])} runs, {inputs['total_tokens']:,} tokens)")


if __name__ == "__main__":
    main()
