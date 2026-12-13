#!/usr/bin/env python3
"""overnight-agent: one command to run a budgeted, self-tuning Claude Code agent.

  python3 agent.py run "Research X" --skill research --share 50
  python3 agent.py queue add "Research Y" --skill research
  python3 agent.py queue run --share 50          # what the overnight schedule calls
  python3 agent.py usage                          # what the meter can see right now
  python3 agent.py tune                           # learn from past runs, show changes
  python3 agent.py schedule --at 23:30 --share 50 # install the nightly job
  python3 agent.py skills                         # list installed skills
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import sys
from core import tomlcompat as tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from core import loop, skills  # noqa: E402
from core.budget import Meter  # noqa: E402
from core.tuner import Tuner  # noqa: E402


def load_config(path: Path) -> dict:
    return tomllib.loads(path.read_text())


def cmd_run(args, cfg):
    s = loop.run(args.task, args.skill, cfg, share=args.share, unit=args.unit, max_hours=args.hours)
    print(json.dumps(s, indent=2))


# ---------------------------------------------------------------- queue
QUEUE = ROOT / "queue.json"


def _queue() -> list:
    return json.loads(QUEUE.read_text()) if QUEUE.exists() else []


def cmd_queue(args, cfg):
    q = _queue()
    if args.action == "add":
        q.append({"task": args.task, "skill": args.skill, "status": "pending"})
        QUEUE.write_text(json.dumps(q, indent=2))
        print(f"queued #{len(q)}: [{args.skill}] {args.task}")
    elif args.action == "list":
        for i, t in enumerate(q, 1):
            print(f"{i:>2}. {t['status']:<8} [{t['skill']}] {t['task']}")
    elif args.action == "run":
        # One shared budget across the night's tasks, in queue order.
        share = float(args.share if args.share is not None else cfg["budget"]["share"])
        left = share
        for t in q:
            if t["status"] != "pending":
                continue
            per_window = cfg["budget"].get("per_window") and (args.unit or cfg["budget"]["unit"]) == "window_pct"
            if per_window:
                left = share       # the shared cap lives in state/windows.json, per window
            if left <= cfg["budget"]["reserve"]:
                print(f"budget used up ({share - left:.1f} of {share}); stopping queue")
                break
            t["status"] = "running"
            QUEUE.write_text(json.dumps(q, indent=2))
            s = loop.run(t["task"], t["skill"], cfg, share=left, unit=args.unit, max_hours=args.hours)
            t.update(status="done" if s["stop"] == "done" else "partial", result=s)
            left -= s["spent"]
            QUEUE.write_text(json.dumps(q, indent=2))


# ---------------------------------------------------------------- other
def cmd_usage(args, cfg):
    tuner = Tuner(cfg, ROOT)
    m = Meter(cfg, "window_pct", 0, tuner.window_tokens())
    r = m.refresh()
    if r:
        print(f"5-hour window: {r.pct:.1f}% used (source: {r.source}, resets at {r.resets_at})")
    else:
        print("No out-of-band reading available (oauth / statusline cache).")
        print("The agent will still read % from rate_limit_event lines during calls if Claude Code")
        print(f"emits them, else estimate from tokens (window ~{tuner.window_tokens():,.0f} tokens).")


def cmd_tune(args, cfg):
    changes = Tuner(cfg, ROOT).update()
    print("\n".join(changes) or "No changes: nothing new to learn from.")


def cmd_skills(args, cfg):
    for name in skills.available(ROOT / "skills"):
        sk = skills.load(name, ROOT / "skills")
        print(f"{name:<12} {sk.spec.get('description', '')}")


def cmd_schedule(args, cfg):
    hh, mm = (int(x) for x in args.at.split(":"))
    py, script = sys.executable, ROOT / "agent.py"
    cmd = [py, str(script), "queue", "run", "--share", str(args.share)]
    log = ROOT / "runs" / "nightly.log"
    if platform.system() == "Darwin":
        plist = Path.home() / "Library/LaunchAgents/com.overnight-agent.nightly.plist"
        tpl = (ROOT / "schedule" / "launchd.plist").read_text()
        claude_dir = os.path.dirname(shutil.which(cfg["agent"]["claude_bin"]) or "")
        path = ":".join(d for d in [claude_dir, "/opt/homebrew/bin", "/usr/local/bin", "/usr/bin", "/bin"] if d)
        body = tpl.format(args="\n".join(f"    <string>{c}</string>" for c in cmd),
                          hour=hh, minute=mm, cwd=ROOT, log=log, path=path)
        if args.dry_run:
            print(body); return
        plist.parent.mkdir(parents=True, exist_ok=True)
        plist.write_text(body)
        print(f"wrote {plist}\nload it with:\n  launchctl unload {plist} 2>/dev/null; launchctl load {plist}")
    else:
        line = f"{mm} {hh} * * * cd {ROOT} && {' '.join(cmd)} >> {log} 2>&1"
        print("Add this line with `crontab -e`:\n" + line)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--config", default=str(ROOT / "config.toml"))
    sub = p.add_subparsers(dest="cmd", required=True)

    def budget_flags(sp):
        sp.add_argument("--share", type=float, help="budget share, e.g. 50 (= 50%% of a 5-hour window)")
        sp.add_argument("--unit", choices=["window_pct", "usd"])
        sp.add_argument("--hours", type=float, help="wall-clock limit")

    r = sub.add_parser("run"); r.add_argument("task"); r.add_argument("--skill", default="research")
    budget_flags(r); r.set_defaults(fn=cmd_run)
    q = sub.add_parser("queue"); q.add_argument("action", choices=["add", "list", "run"])
    q.add_argument("task", nargs="?"); q.add_argument("--skill", default="research")
    budget_flags(q); q.set_defaults(fn=cmd_queue)
    sub.add_parser("usage").set_defaults(fn=cmd_usage)
    sub.add_parser("tune").set_defaults(fn=cmd_tune)
    sub.add_parser("skills").set_defaults(fn=cmd_skills)
    s = sub.add_parser("schedule"); s.add_argument("--at", default="23:30")
    s.add_argument("--share", type=float, default=50); s.add_argument("--dry-run", action="store_true")
    s.set_defaults(fn=cmd_schedule)

    args = p.parse_args(argv)
    args.fn(args, load_config(Path(args.config)))


if __name__ == "__main__":
    main()
