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
  python3 agent.py hq connect --url .. --key .. --token ..   # link to project-hubs.com/hq
  python3 agent.py hq install                    # check the HQ for orders every 10 min
  python3 agent.py hq tick | status              # one check-in now / what the link sees
  python3 agent.py hq pitch --repo R --branch B --title T [--pitch ..] [--pr N] [--evidence URL]
  python3 agent.py hq decisions [--mark]         # Keep/Drop verdicts from the HQ pitch desk
  python3 agent.py hq company                    # the branch/manager tree and tonight's pay
  python3 agent.py hq shift [--dry-run]          # queue a night shift for every paid manager now
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import sys
import time
from core import tomlcompat as tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from core import company, detach, hub, loop, skills  # noqa: E402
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
    elif args.action == "import":       # a JSON list of {"task", "skill"} (e.g. plans/*.json)
        new = json.loads(Path(args.task).read_text())
        q += [{"task": t["task"], "skill": t.get("skill", "research"), "status": "pending",
               "title": t.get("title", t["task"][:60])} for t in new]
        QUEUE.write_text(json.dumps(q, indent=2))
        print(f"queued {len(new)} task(s); {sum(t['status'] == 'pending' for t in q)} pending")
    elif args.action == "list":
        for i, t in enumerate(q, 1):
            print(f"{i:>2}. {t['status']:<8} [{t['skill']}] {t['task']}")
    elif args.action == "run":
        detach.guard(args.foreground)
        what = f"queue run (waiting until {args.not_before})" if args.not_before else "queue run"
        detach.acquire(ROOT, cfg, what)
        try:
            if args.not_before:
                detach.wait_until(args.not_before)
                detach.acquire(ROOT, cfg, "queue run")   # same pid: just updates the label
                detach.hold_awake_from_now()
                q = _queue()                             # pick up edits made while waiting
            _queue_run(args, cfg, q)
        finally:
            detach.release(ROOT, cfg)


def _until_ts(hhmm):
    """Next occurrence of local HH:MM as a timestamp (today, or tomorrow if already past)."""
    import datetime as dt
    h, m = (int(x) for x in hhmm.split(":"))
    now = dt.datetime.now()
    t = now.replace(hour=h, minute=m, second=0, microsecond=0)
    return (t if t > now else t + dt.timedelta(days=1)).timestamp()


def _queue_run(args, cfg, q):
    # One shared budget across the night's tasks, in queue order.
    share = float(args.share if args.share is not None else cfg["budget"]["share"])
    until = _until_ts(args.until) if getattr(args, "until", None) else None
    if getattr(args, "no_wait", False):
        cfg["budget"]["wait_for_reset"] = False   # stop at the cap; never continue into a new window
    left = share
    link = _hub_link()
    cache = _hub_cache()
    org = _company(link) if any(t.get("manager") for t in q) else None
    for i, t in enumerate(q):          # enumerate keeps up as managers insert their workers
        if t["status"] != "pending":
            continue
        per_window = cfg["budget"].get("per_window") and (args.unit or cfg["budget"]["unit"]) == "window_pct"
        if per_window:
            left = share       # the shared cap lives in state/windows.json, per window
        if left <= cfg["budget"]["reserve"]:
            print(f"budget used up ({share - left:.1f} of {share}); stopping queue")
            break
        hours = args.hours
        if until:
            left_h = (until - time.time()) / 3600
            if left_h < 0.25:
                print(f"reached --until {args.until}; leaving the rest queued")
                break
            hours = min(hours or left_h, left_h)
        hid = t.get("hub_id")
        if hid and link:
            try:                       # skip orders cancelled on the website since they were claimed
                fresh = link.pull({"running": t.get("title", t["task"][:60])}, claim=False)
                cache = _hub_cache(fresh)
                if hid in fresh.get("cancelled", []):
                    t["status"] = "cancelled"
                    QUEUE.write_text(json.dumps(q, indent=2))
                    link.report(hid, "failed", summary="Cancelled before it started.")
                    continue
                link.report(hid, "running")
            except hub.HubError as e:
                print(f"hub: {e}")
        t["status"] = "running"
        QUEUE.write_text(json.dumps(q, indent=2))
        cap = min(left, float(t["share"])) if t.get("share") else left
        rules = hub.rules_text(cache.get("rules", []), t.get("agent_id")) if hid else ""
        try:
            s = loop.run(t["task"], t["skill"], cfg, share=cap, unit=args.unit,
                         max_hours=hours, rules=rules)
        except Exception as e:
            t.update(status="failed", error=str(e)[:500])
            QUEUE.write_text(json.dumps(q, indent=2))
            if hid and link:
                _hub_try(link.report, hid, "failed", summary=f"Run crashed: {str(e)[:200]}")
            continue
        if not s.get("passes"):
            # Nothing ran (budget or window full before the first pass): keep it for later.
            t.update(status="pending", last_try=s)
            QUEUE.write_text(json.dumps(q, indent=2))
            if hid and link:
                _hub_try(link.report, hid, "queued", summary=f"Not started: {s['stop']}")
            continue
        t.update(status="done" if s["stop"] == "done" else "partial", result=s)
        left -= s["spent"]
        QUEUE.write_text(json.dumps(q, indent=2))
        if hid and link:
            deliverable = skills.load(t["skill"], ROOT / "skills").spec.get("deliverable", "")
            summary, body = hub.report_body(Path(s["workspace"]), deliverable)
            _hub_try(link.report, hid, t["status"], summary=summary, body=body,
                     spent=round(float(s["spent"]), 2), stop=s["stop"])
        if link and t["skill"] == "code":     # put the branch on the HQ pitch desk
            p = hub.pitch_from_run(t["task"], Path(s["workspace"]))
            if p:
                _hub_try(link.pitch, p["repo"], p["branch"], p["title"], p["pitch"],
                         manager=t.get("manager"), spent=round(float(s["spent"]), 2) if t.get("manager") else None)
        if t.get("manager"):                  # company: hire workers, send memos, pitch in beats
            added = company.after_run(t, Path(s["workspace"]), link, org, q, i, s["spent"])
            if added:
                print(f"{t['manager']} hired {len(added)} worker(s): " + "; ".join(w["title"] for w in added))
            QUEUE.write_text(json.dumps(q, indent=2))


# ---------------------------------------------------------------- hub (project-hubs.com/hq)
HUB_CACHE = ROOT / "state" / "hub.json"
COMPANY_STATE = ROOT / "state" / "company.json"


def _company(link) -> dict | None:
    """The branch/manager tree from the HQ, or None (not connected, or the company SQL
    isn't applied yet: then everything works as before)."""
    if not link:
        return None
    try:
        return link.company()
    except hub.HubError as e:
        if "hq_agent_company" not in str(e):
            print(f"hub: {e}")
        return None


def _company_state(update: dict | None = None) -> dict:
    try:
        st = json.loads(COMPANY_STATE.read_text())
    except (OSError, ValueError):
        st = {}
    if update:
        st.update(update)
        COMPANY_STATE.parent.mkdir(parents=True, exist_ok=True)
        COMPANY_STATE.write_text(json.dumps(st, indent=2))
    return st
LABEL_HUB = "com.overnight-agent.hq"


def _hub_link():
    conf = hub.load_conf()
    return hub.Hub(conf) if conf else None


def _hub_cache(fresh: dict | None = None) -> dict:
    """Last rules/budget seen from the HQ, so runs follow them even if the site is unreachable."""
    if fresh is not None:
        HUB_CACHE.parent.mkdir(parents=True, exist_ok=True)
        keep = {k: fresh.get(k) for k in ("rules", "share", "ceiling", "paused", "device")}
        HUB_CACHE.write_text(json.dumps(keep, indent=2))
        return keep
    try:
        return json.loads(HUB_CACHE.read_text())
    except (OSError, ValueError):
        return {}


def _hub_try(fn, *a, **kw):
    try:
        return fn(*a, **kw)
    except hub.HubError as e:
        print(f"hub: {e}")


def _apply_hub_limits(cfg):
    c = _hub_cache()
    if c.get("ceiling"):
        cfg["budget"]["ceiling"] = min(float(cfg["budget"]["ceiling"]), float(c["ceiling"]))


def cmd_hub(args, cfg):
    if args.action == "connect":
        if not (args.url and args.key and args.token):
            raise SystemExit("hq connect needs --url, --key and --token (copy the line from the HQ page)")
        hub.save_conf(args.url, args.key, args.token)
        r = hub.Hub(hub.load_conf()).pull({"version": "overnight-agent", "connected": True}, claim=False)
        _hub_cache(r)
        print(f"Connected as \"{r.get('device')}\". Saved to {hub.CONF} (only you can read it).\n"
              "Next: `python3 agent.py hq install` so this computer checks for orders every 10 min.")
        return
    link = _hub_link()
    if not link:
        raise SystemExit("Not connected. On project-hubs.com/hq press \"Connect a computer\" and run the line it shows.")
    if args.action == "status":
        r = link.pull({}, claim=False)
        _hub_cache(r)
        print(f"Connected as {r.get('device')}. paused={r.get('paused')} share={r.get('share')}% "
              f"ceiling={r.get('ceiling')}%  rules={len(r.get('rules', []))}")
        print(hub.rules_text(r.get("rules", [])) or "(no rules yet)")
    elif args.action == "tick":
        _hub_tick(link, cfg, args)
    elif args.action == "install":
        _hub_install(cfg, args)
    elif args.action == "pitch":
        if not (args.repo and args.branch and args.title):
            raise SystemExit("hq pitch needs --repo, --branch and --title")
        pr_url = f"https://github.com/{args.repo}/pull/{args.pr}" if args.pr else None
        pid = link.pitch(args.repo, args.branch, args.title, args.pitch or "", args.pr, pr_url,
                         args.evidence)
        print(f"pitched {args.repo} {args.branch} ({pid}); answer it on project-hubs.com/hq")
    elif args.action == "decisions":
        ds = link.decisions(mark=args.mark)
        print(hub.decisions_text(ds) or "no new verdicts")
    elif args.action == "company":
        org = _company(link)
        print(company.tree_text(org) if org else "No company yet: run supabase-hq-company.sql and open /hq/company.")
    elif args.action == "shift":
        org = _company(link)
        if not org:
            raise SystemExit("No company yet: run supabase-hq-company.sql and open /hq/company.")
        share = args.share if args.share is not None else (org.get("share") or cfg["budget"]["share"])
        shift = company.plan_shift(org, share)
        for t in shift:
            print(f"- {t['title']}: {t['share']} pts")
        if args.dry_run:
            print("dry run: nothing queued")
            return
        QUEUE.write_text(json.dumps(shift + _queue(), indent=2))
        _company_state({"last_shift": company.shift_night()})
        print(f"queued {len(shift)} shift(s). Start them detached: python3 agent.py start --share {share}")


def _hub_tick(link, cfg, args):
    running = detach.current(ROOT, cfg)
    if running:                                     # busy: just check in, claim nothing
        _hub_cache(link.pull({"running": running["what"]}, claim=False))
        print(f"busy ({running['what']}); checked in")
        return
    if args.dry_run:                                # check in only: claim nothing, start nothing
        r = link.pull({"running": None}, claim=False)
        share = r.get("share") or cfg["budget"]["share"]
        print("dry run: paused on the HQ, would claim nothing" if r.get("paused") else
              f"dry run: would claim any due orders and start `queue run --share {share}`; "
              "nothing was claimed or started")
        return
    r = link.pull({"running": None}, claim=True)
    _hub_cache(r)
    orders = r.get("orders", [])
    if r.get("paused"):
        print("paused on the HQ")
        return
    org = _company(link)
    shift = []
    if org and company.shift_due(org, _company_state().get("last_shift")):
        shift = company.plan_shift(org, r.get("share") or cfg["budget"]["share"])
        print(f"night shift: {len(shift)} manager(s): " + "; ".join(t["title"] for t in shift))
    if not orders and not shift:
        print("no orders due")
        return
    # Orders from the CEO go ahead of leftover local tasks (learned 2026-12-18: the first HQ
    # test order sat behind old plan tasks waiting for a window reset). Shifts come next.
    q = hub.to_queue(orders, hub.manager_ids(org)) + shift + _queue()
    QUEUE.write_text(json.dumps(q, indent=2))
    if orders:
        print(f"claimed {len(orders)} order(s): " + "; ".join(o["title"] for o in orders))
    agent_args = ["--config", str(Path(args.config).resolve()), "queue", "run",
                  "--share", str(r.get("share") or cfg["budget"]["share"])]
    try:
        out = detach.start(ROOT, cfg, agent_args, use_nohup=args.nohup)
        print(f"started via {out['how']}; log {out['log']}")
        if shift:                                   # tonight's shift is handed out; once a night
            _company_state({"last_shift": company.shift_night()})
    except SystemExit as e:                         # could not start: hand the orders back
        for o in orders:
            _hub_try(link.report, o["id"], "queued", summary=f"Computer could not start: {e}")
        raise


def _hub_install(cfg, args):
    cmd = [sys.executable, str(ROOT / "agent.py"), "hq", "tick"]
    log = ROOT / cfg["agent"]["runs_dir"] / "hq.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    every = int(args.every) * 60
    if platform.system() == "Darwin":
        if detach._tcc_protected(ROOT):
            print(f"warning: {ROOT} is in ~/Desktop, ~/Documents or ~/Downloads. launchd jobs can't "
                  "read those (macOS privacy) and would hang. Move the repo, e.g. to ~/overnight-agent, "
                  "then run this again.")
            if not args.dry_run:
                return
        plist = Path.home() / f"Library/LaunchAgents/{LABEL_HUB}.plist"
        body = detach.launchd_plist(ROOT, LABEL_HUB, cmd, log, detach.detached_env(cfg),
                                    f"<key>StartInterval</key><integer>{every}</integer>\n"
                                    "  <key>RunAtLoad</key><true/>")
        if args.dry_run:
            print(body); return
        plist.parent.mkdir(parents=True, exist_ok=True)
        plist.write_text(body)
        err = detach.launchctl_load(plist, LABEL_HUB)
        print(f"wrote and loaded {plist}" + (f"\nlaunchctl said: {err}" if err else "") +
              f"\nChecks project-hubs.com/hq every {args.every} min. Each check is a few seconds, "
              "then it exits (nothing idles in the background).\n"
              f"Undo: launchctl bootout gui/{os.getuid()}/{LABEL_HUB} && rm {plist}")
    else:
        line = (f"*/{args.every} * * * * cd {ROOT} && {detach.DETACHED_ENV}=1 "
                f"{' '.join(cmd)} --nohup >> {log} 2>&1")
        print("Add this line with `crontab -e`:\n" + line)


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
    if args.until and not args.task:
        agent_args += ["--until", args.until]
    if args.no_wait and not args.task:
        agent_args += ["--no-wait"]
    if args.at:
        if args.task:
            raise SystemExit("--at works with the queue; queue the task first (`queue add`)")
        agent_args += ["--not-before", args.at]
    agent_args = ["--config", str(Path(args.config).resolve()), *agent_args]
    r = detach.start(ROOT, cfg, agent_args, use_nohup=args.nohup, awake=not args.at)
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
    q = sub.add_parser("queue"); q.add_argument("action", choices=["add", "list", "run", "import"])
    q.add_argument("task", nargs="?"); q.add_argument("--skill", default="research")
    q.add_argument("--not-before", help="run: wait until this local HH:MM before starting")
    q.add_argument("--until", help="run: hard stop at this local HH:MM; the rest stays queued")
    q.add_argument("--no-wait", action="store_true", help="run: stop at the cap, don't wait for a reset")
    budget_flags(q); fg_flag(q); q.set_defaults(fn=cmd_queue)
    st = sub.add_parser("start", help="run the queue (or one --task) detached from this session")
    st.add_argument("--task"); st.add_argument("--skill", default="research")
    st.add_argument("--nohup", action="store_true", help="use setsid/nohup instead of launchd")
    st.add_argument("--at", help="HH:MM: launch now, detached, and start the queue at this local time")
    st.add_argument("--until", help="HH:MM: hard stop; tasks not started by then stay queued")
    st.add_argument("--no-wait", action="store_true", help="stop at the share cap instead of waiting for the reset")
    budget_flags(st); st.set_defaults(fn=cmd_start)
    sub.add_parser("status").set_defaults(fn=cmd_status)
    sub.add_parser("stop").set_defaults(fn=cmd_stop)
    sub.add_parser("usage").set_defaults(fn=cmd_usage)
    sub.add_parser("tune").set_defaults(fn=cmd_tune)
    sub.add_parser("skills").set_defaults(fn=cmd_skills)
    s = sub.add_parser("schedule"); s.add_argument("--at", default="23:30")
    s.add_argument("--share", type=float, default=50); s.add_argument("--dry-run", action="store_true")
    s.set_defaults(fn=cmd_schedule)
    h = sub.add_parser("hq", help="link to the ProjectHub HQ website (project-hubs.com/hq)")
    h.add_argument("action", choices=["connect", "tick", "status", "install", "pitch", "decisions",
                                      "company", "shift"])
    h.add_argument("--share", type=float, help="shift: nightly budget to split by pay (default: HQ share)")
    h.add_argument("--repo"); h.add_argument("--branch"); h.add_argument("--title")
    h.add_argument("--pitch", help="pitch: the 30-second case"); h.add_argument("--pr", type=int)
    h.add_argument("--evidence", help="pitch: link to screenshots / demo")
    h.add_argument("--mark", action="store_true", help="decisions: mark them as acted on")
    h.add_argument("--url"); h.add_argument("--key"); h.add_argument("--token")
    h.add_argument("--every", type=int, default=10, help="install: minutes between check-ins")
    h.add_argument("--nohup", action="store_true", help="tick: start runs with setsid, not launchd")
    h.add_argument("--dry-run", action="store_true", help="install: print the job; tick: check in only")
    h.set_defaults(fn=cmd_hub)

    args = p.parse_args(argv)
    cfg = load_config(Path(args.config))
    _apply_hub_limits(cfg)          # the HQ's ceiling can only lower the config's, never raise it
    args.fn(args, cfg)


if __name__ == "__main__":
    main()
