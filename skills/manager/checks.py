"""Free checks for the manager skill: is PLAN.json a usable hiring plan?"""
import json
from pathlib import Path

SKILLS = ("research", "produce", "code", "manager")


def plan_valid(ws: Path):
    try:
        plan = json.loads((ws / "PLAN.json").read_text())
    except (OSError, ValueError) as e:
        return False, f"PLAN.json unreadable: {e}"
    workers = plan.get("workers") if isinstance(plan, dict) else None
    if not isinstance(workers, list):
        return False, 'PLAN.json needs {"workers": [...]}'
    bad = []
    for i, w in enumerate(workers):
        if not isinstance(w, dict) or not str(w.get("title", "")).strip():
            bad.append(f"worker {i}: no title")
        elif w.get("skill") not in SKILLS:
            bad.append(f"worker {i}: skill must be one of {', '.join(SKILLS)}")
        elif w.get("skill") == "code" and not all(k in str(w.get("instructions", "")) for k in ("REPO:", "BASE:", "BRANCH:")):
            bad.append(f"worker {i}: code jobs need REPO:, BASE:, BRANCH: lines")
    total = sum(float(w.get("share_pct") or 0) for w in workers if isinstance(w, dict))
    if total > 100.5:
        bad.append(f"share_pct adds up to {total:.0f} (max 100)")
    return not bad, "; ".join(bad) if bad else f"{len(workers)} worker(s), {total:.0f}% of budget"


def memos_valid(ws: Path):
    p = ws / "MEMOS.json"
    if not p.exists():
        return True, "no memos"
    try:
        memos = json.loads(p.read_text())
    except ValueError as e:
        return False, f"MEMOS.json unreadable: {e}"
    ok = isinstance(memos, list) and all(isinstance(m, dict) and m.get("to") and m.get("body") for m in memos)
    return ok, f"{len(memos)} memo(s)" if ok else "MEMOS.json must be a list of {to, body}"
