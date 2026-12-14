#!/usr/bin/env python3
"""overnight-agent: one command to run a budgeted, self-tuning Claude Code agent.

  python3 agent.py run "Research X" --skill research --share 50
  python3 agent.py queue add "Research Y" --skill research
  python3 agent.py start --share 50              # run the queue NOW, detached (survives the chat)
  python3 agent.py status | stop                  # check on / end the detached run
  python3 agent.py queue run --share 50          # what start and the schedule call
  python3 agent.py usage                          # what the meter can see right now
  python3 agent.py tune                           # learn from past runs, show changes
  python3 agent.py schedule --at 23:30 --share 50 # install the nightly job
  python3 agent.py skills                         # list installed skills
  python3 agent.py hub --fetch                    # rebuild the web dashboard from Notion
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

from core import detach, loop, skills  # noqa: E402
from core.budget import Meter  # noqa: E402
from core.tuner import Tuner  # noqa: E402


def load_config(path: Path) -> dict:
    return tomllib.loads(path.read_text())


def cmd_run(args, cfg):
    detach.guard(args.foreground)
    detach.acquire(ROOT, cfg, f"run: {args.task[:60]}")
    try:
        s = loop.run(args.task, args.skill, cfg, share=args.share, unit=args.unit, max_hours=args.hours)
    finally:
        detach.release(ROOT, cfg)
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
        detach.guard(args.foreground)
        detach.acquire(ROOT, cfg, "queue run")
        try:
            _queue_run(args, cfg, q)
        finally:
            detach.release(ROOT, cfg)


def _queue_run(args, cfg, q):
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


def cmd_start(args, cfg):
    agent_args = ["queue", "run"] if not args.task else ["run", args.task, "--skill", args.skill]
    for flag in ("share", "unit", "hours"):
        if getattr(args, flag) is not None:
            agent_args += [f"--{flag}", str(getattr(args, flag))]
    agent_args = ["--config", str(Path(args.config).resolve()), *agent_args]
    r = detach.start(ROOT, cfg, agent_args, use_nohup=args.nohup)
    state = f"running as pid {r['running']['pid']}" if r["running"] else "launched (not yet holding the lock)"
    print(f"Started via {r['how']}: {state}.\nLog: {r['log']}\n"
          "It no longer depends on this terminal or chat. Check with `python3 agent.py status`.")


def cmd_status(args, cfg):
    info = detach.current(ROOT, cfg)
    print(f"Running: pid {info['pid']}, {info['what']}, since {info['started']}, "
          f"{'detached' if info.get('detached') else 'NOT detached (dies with its session)'}"
          if info else "Nothing running.")
    logs = sorted((ROOT / cfg["agent"]["runs_dir"]).glob("*/log.jsonl"), key=lambda p: p.stat().st_mtime)
    if logs:
        print(f"\nLatest run log ({logs[-1].parent.name}):")
        for line in logs[-1].read_text().splitlines()[-5:]:
            rec = json.loads(line)
            print(f"  {rec.get('at', '')} {rec['kind']} " + " ".join(
                f"{k}={rec[k]}" for k in ("n", "score", "spent", "stop") if k in rec))


def cmd_stop(args, cfg):
    print(detach.stop(ROOT, cfg))


def cmd_schedule(args, cfg):
    hh, mm = (int(x) for x in args.at.split(":"))
    cmd = detach.keep_awake([sys.executable, str(ROOT / "agent.py"), "queue", "run",
                             "--share", str(args.share)])
    log = ROOT / cfg["agent"]["runs_dir"] / "nightly.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    if platform.system() == "Darwin":
        plist = Path.home() / f"Library/LaunchAgents/{detach.LABEL_NIGHTLY}.plist"
        body = detach.launchd_plist(
            ROOT, detach.LABEL_NIGHTLY, cmd, log, detach.detached_env(cfg),
            "<key>StartCalendarInterval</key>\n  <dict><key>Hour</key><integer>"
            f"{hh}</integer><key>Minute</key><integer>{mm}</integer></dict>")
        if args.dry_run:
            print(body); return
        plist.parent.mkdir(parents=True, exist_ok=True)
        plist.write_text(body)
        err = detach.launchctl_load(plist, detach.LABEL_NIGHTLY)
        print(f"wrote and loaded {plist}" + (f"\nlaunchctl said: {err}" if err else "") +
              f"\nRuns nightly at {hh:02d}:{mm:02d} under launchd, independent of any chat."
              "\nThe Mac must be awake then: System Settings > Battery > Options, or "
              "`sudo pmset repeat wakeorpoweron MTWRFSU <time>`.")
    else:
        line = (f"{mm} {hh} * * * cd {ROOT} && {detach.DETACHED_ENV}=1 "
                f"{' '.join(cmd)} >> {log} 2>&1")
        print("Add this line with `crontab -e` (cron is not tied to any session):\n" + line)


def cmd_hub(args, cfg):
    from hub import build, notion
    hub = cfg["hub"]
    snap_path = ROOT / hub["snapshot"]
    if args.fetch:
        notion.save(notion.fetch_snapshot(cfg), snap_path)
        print(f"snapshot: {snap_path}")
    if not snap_path.exists():
        raise SystemExit(f"No snapshot at {snap_path}. Run with --fetch (needs {hub['token_env']}).")
    from datetime import date
    today = date.fromisoformat(args.date) if args.date else None
    out = ROOT / hub["output"]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build.build(json.loads(snap_path.read_text()), hub, today))
    print(f"dashboard: {out}")
    if args.open:
        import webbrowser
        webbrowser.open(out.as_uri())


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--config", default=str(ROOT / "config.toml"))
    sub = p.add_subparsers(dest="cmd", required=True)

    def budget_flags(sp):
        sp.add_argument("--share", type=float, help="budget share, e.g. 50 (= 50%% of a 5-hour window)")
        sp.add_argument("--unit", choices=["window_pct", "usd"])
        sp.add_argument("--hours", type=float, help="wall-clock limit")

    def fg_flag(sp):
        sp.add_argument("--foreground", action="store_true",
                        help="allow running inside a chat session (short supervised tests only)")

    r = sub.add_parser("run"); r.add_argument("task"); r.add_argument("--skill", default="research")
    budget_flags(r); fg_flag(r); r.set_defaults(fn=cmd_run)
    q = sub.add_parser("queue"); q.add_argument("action", choices=["add", "list", "run"])
    q.add_argument("task", nargs="?"); q.add_argument("--skill", default="research")
    budget_flags(q); fg_flag(q); q.set_defaults(fn=cmd_queue)
    st = sub.add_parser("start", help="run the queue (or one --task) detached from this session")
    st.add_argument("--task"); st.add_argument("--skill", default="research")
    st.add_argument("--nohup", action="store_true", help="use setsid/nohup instead of launchd")
    budget_flags(st); st.set_defaults(fn=cmd_start)
    sub.add_parser("status").set_defaults(fn=cmd_status)
    sub.add_parser("stop").set_defaults(fn=cmd_stop)
    sub.add_parser("usage").set_defaults(fn=cmd_usage)
    sub.add_parser("tune").set_defaults(fn=cmd_tune)
    sub.add_parser("skills").set_defaults(fn=cmd_skills)
    s = sub.add_parser("schedule"); s.add_argument("--at", default="23:30")
    s.add_argument("--share", type=float, default=50); s.add_argument("--dry-run", action="store_true")
    s.set_defaults(fn=cmd_schedule)
    h = sub.add_parser("hub", help="build the web dashboard (hub/site/index.html) from a Notion snapshot")
    h.add_argument("--fetch", action="store_true", help="pull a fresh snapshot from Notion first")
    h.add_argument("--date", help="build as of this date (YYYY-MM-DD), default today")
    h.add_argument("--open", action="store_true", help="open the page in the browser")
    h.set_defaults(fn=cmd_hub)

    args = p.parse_args(argv)
    args.fn(args, load_config(Path(args.config)))


if __name__ == "__main__":
    main()
