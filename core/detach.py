"""Keep long runs alive after the chat that started them ends.

Lesson from night 1 (2026-12-13): a run started from a Claude chat / Remote Control
session is a child of that session. When the session ended around 1 AM, the run died
with it, even though caffeinate kept the Mac awake. So:

  * long runs are started by the OS, never as a child of a chat:
      macOS  -> a launchd job (`agent.py start`, `agent.py schedule`)
      Linux  -> a new session via setsid/nohup (`agent.py start`), or cron
  * `run` / `queue run` refuse to start inside a Claude Code session unless
    --foreground is given (fine for a short supervised test, not for a night)
  * one run at a time: a pid file in state/ acts as a lock; `status` and `stop` use it
"""
from __future__ import annotations

import json
import os
import platform
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

DETACHED_ENV = "OVERNIGHT_DETACHED"
# Env vars Claude Code sets in the shells it runs. Their presence means "child of a chat".
CHAT_ENV = ("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT", "CLAUDE_CODE_SESSION_ID")
LABEL_NOW = "com.overnight-agent.now"
LABEL_NIGHTLY = "com.overnight-agent.nightly"


def in_chat_session() -> bool:
    if os.environ.get(DETACHED_ENV) == "1":
        return False
    return any(os.environ.get(k) for k in CHAT_ENV)


def guard(foreground: bool):
    """Stop a long run from being started as a child of a chat session."""
    if in_chat_session() and not foreground:
        raise SystemExit(
            "Refusing to run inside a Claude Code / Remote Control session: the run would die "
            "when the session ends.\n"
            "  Overnight:  python3 agent.py start ...   (detached, survives the chat)\n"
            "  Scheduled:  python3 agent.py schedule --at 23:30 --share 50\n"
            "  Short supervised test only: add --foreground")


# ------------------------------------------------------------------ lock / pid file
def _pid_path(root: Path, cfg: dict) -> Path:
    return root / cfg["agent"]["state_dir"] / "agent.pid"


def alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except (ProcessLookupError, PermissionError, OSError):
        return False


def current(root: Path, cfg: dict) -> dict | None:
    p = _pid_path(root, cfg)
    try:
        info = json.loads(p.read_text())
    except (OSError, ValueError):
        return None
    if alive(int(info["pid"])):
        return info
    p.unlink(missing_ok=True)        # stale lock from a crashed run
    return None


def acquire(root: Path, cfg: dict, what: str):
    other = current(root, cfg)
    if other and int(other["pid"]) != os.getpid():
        raise SystemExit(f"Another run is active (pid {other['pid']}, {other['what']}, since "
                         f"{other['started']}). `python3 agent.py stop` to end it.")
    p = _pid_path(root, cfg)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"pid": os.getpid(), "what": what,
                             "started": time.strftime("%Y-%m-%d %H:%M:%S"),
                             "detached": not in_chat_session()}))


def release(root: Path, cfg: dict):
    p = _pid_path(root, cfg)
    try:
        if json.loads(p.read_text())["pid"] == os.getpid():
            p.unlink()
    except (OSError, ValueError, KeyError):
        pass


# ------------------------------------------------------------------ launching
def detached_env(cfg: dict) -> dict:
    env = {k: v for k, v in os.environ.items() if k not in CHAT_ENV}
    env[DETACHED_ENV] = "1"
    claude_dir = os.path.dirname(shutil.which(cfg["agent"]["claude_bin"]) or "")
    env["PATH"] = ":".join(d for d in [claude_dir, "/opt/homebrew/bin", "/usr/local/bin",
                                       "/usr/bin", "/bin", env.get("PATH", "")] if d)
    return env


def keep_awake(cmd: list[str]) -> list[str]:
    """On macOS, hold an idle-sleep assertion for exactly as long as the run lives."""
    if platform.system() == "Darwin" and Path("/usr/bin/caffeinate").exists():
        return ["/usr/bin/caffeinate", "-i", *cmd]
    return cmd


def hold_awake_from_now():
    """macOS: keep the Mac from idle-sleeping for as long as this process lives."""
    if platform.system() == "Darwin" and Path("/usr/bin/caffeinate").exists():
        subprocess.Popen(["/usr/bin/caffeinate", "-i", "-w", str(os.getpid())],
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def wait_until(hhmm: str, now=None, sleep=time.sleep) -> float:
    """Sleep until the next HH:MM (local time). Checks the wall clock every minute, so a
    Mac that slept through part of the wait still starts on time. Returns seconds waited."""
    import datetime as dt
    now = now or dt.datetime.now
    h, m = (int(x) for x in hhmm.split(":"))
    start = now()
    target = start.replace(hour=h, minute=m, second=0, microsecond=0)
    if target <= start:
        target += dt.timedelta(days=1)
    while now() < target:
        sleep(min(60.0, max(1.0, (target - now()).total_seconds())))
    return (now() - start).total_seconds()


def launchd_plist(root: Path, label: str, cmd: list[str], log: Path, env: dict,
                  when: str) -> str:
    tpl = (root / "schedule" / "launchd.plist").read_text()
    esc = lambda s: (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))
    return tpl.format(label=label, when=when, cwd=esc(root), log=esc(log),
                      args="\n".join(f"    <string>{esc(c)}</string>" for c in cmd),
                      env="\n".join(f"    <key>{k}</key><string>{esc(env[k])}</string>"
                                    for k in ("PATH", DETACHED_ENV, "HOME") if k in env))


def launchctl_load(plist: Path, label: str) -> str:
    uid = os.getuid()
    subprocess.run(["launchctl", "bootout", f"gui/{uid}/{label}"], capture_output=True)
    r = subprocess.run(["launchctl", "bootstrap", f"gui/{uid}", str(plist)],
                       capture_output=True, text=True)
    if r.returncode != 0:            # older macOS
        subprocess.run(["launchctl", "unload", str(plist)], capture_output=True)
        r = subprocess.run(["launchctl", "load", str(plist)], capture_output=True, text=True)
    return (r.stderr or "").strip()


def _tcc_protected(root: Path) -> bool:
    home = Path.home()
    return any(str(root.resolve()).startswith(str(home / d)) for d in ("Desktop", "Documents", "Downloads"))


def start(root: Path, cfg: dict, agent_args: list[str], use_nohup: bool = False,
          awake: bool = True) -> dict:
    """Start `agent.py <agent_args>` owned by the OS, not by this shell."""
    other = current(root, cfg)
    if other:
        raise SystemExit(f"Already running (pid {other['pid']}, {other['what']}). "
                         "`python3 agent.py status` / `stop`.")
    logs = root / cfg["agent"]["runs_dir"]
    logs.mkdir(parents=True, exist_ok=True)
    log = logs / f"detached-{time.strftime('%Y%m%d-%H%M%S')}.log"
    cmd = [sys.executable, str(root / "agent.py"), *agent_args]
    cmd = keep_awake(cmd) if awake else cmd   # a delayed run holds caffeinate only once it starts
    env = detached_env(cfg)

    if platform.system() == "Darwin" and not use_nohup and _tcc_protected(root):
        # Learned 2026-12-13: a launchd job has no permission for ~/Desktop, ~/Documents or
        # ~/Downloads (macOS privacy, TCC). It silently waits on a permission prompt nobody
        # sees. A setsid process keeps the launching app's permission and still outlives it.
        print(f"note: {root} is in a macOS-protected folder; using a setsid process, not launchd.")
        use_nohup = True
    if platform.system() == "Darwin" and not use_nohup:
        # A one-shot launchd job: launchd is the parent, so closing the chat, the app or
        # the terminal can't kill it. The plist lives in state/, not ~/Library/LaunchAgents,
        # so it does not re-run at the next login.
        plist = root / cfg["agent"]["state_dir"] / "launchd" / f"{LABEL_NOW}.plist"
        plist.parent.mkdir(parents=True, exist_ok=True)
        plist.write_text(launchd_plist(root, LABEL_NOW, cmd, log, env,
                                       "<key>RunAtLoad</key><true/>"))
        err = launchctl_load(plist, LABEL_NOW)
        if err:
            raise SystemExit(f"launchctl failed: {err}\nRetry with --nohup.")
        how = f"launchd job {LABEL_NOW}"
    else:
        # New session (setsid): no controlling terminal, own process group, immune to the
        # SIGHUP / group kill that ends a chat's shell.
        with open(log, "ab") as out:
            subprocess.Popen(cmd, cwd=root, env=env, stdin=subprocess.DEVNULL, stdout=out,
                             stderr=subprocess.STDOUT, start_new_session=True, close_fds=True)
        how = "setsid/nohup process"
    for _ in range(20):              # wait briefly for the child to take the lock
        if current(root, cfg):
            break
        time.sleep(0.5)
    return {"how": how, "log": str(log), "running": current(root, cfg)}


def stop(root: Path, cfg: dict) -> str:
    info = current(root, cfg)
    if not info:
        return "Nothing running."
    pid = int(info["pid"])
    try:
        if os.getpgid(pid) == pid:   # detached run leads its own group: stop its claude calls too
            os.killpg(pid, signal.SIGTERM)
        else:                        # a --foreground run shares a group with its shell; spare it
            os.kill(pid, signal.SIGTERM)
    except (ProcessLookupError, PermissionError, OSError):
        return f"Could not signal pid {pid}."
    return f"Sent SIGTERM to pid {pid} ({info['what']})."
