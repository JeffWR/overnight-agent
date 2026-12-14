#!/usr/bin/env python3
"""Capture every Battlegrounds game automatically from Hearthstone's Power.log.

Hearthstone starts a new Logs/Hearthstone_<date>/Power.log each time it launches and keeps
only the last few, so games are lost unless something copies them. This tool does that.

  python3 tools/hsbg/capture.py install   # once: set up the launchd job (macOS)
  python3 tools/hsbg/capture.py watch     # what the job runs: capture while Hearthstone is open
  python3 tools/hsbg/capture.py run       # one capture pass
  python3 tools/hsbg/capture.py status    # what has been captured, and the job's state
  python3 tools/hsbg/capture.py sync      # copy captured games into data/hsbg/games/
  python3 tools/hsbg/capture.py uninstall

Nothing runs while you're not playing. launchd watches the Logs folder, and Hearthstone adds a
folder there each time it launches, which starts `watch`. `watch` does a capture pass every
[hsbg].poll_sec while Hearthstone is running, one last pass after you quit, then exits.
Each pass re-reads any log that changed and writes every
game that is over (you won, died or conceded) to <archive>/games/<date>.json, so a game shows
up within one interval of ending, even while Hearthstone stays open. Once a log has been quiet
for idle_sec, a gzipped copy goes to <archive>/raw/. Re-running is safe: games are keyed
by date + start time, so nothing is duplicated.

macOS privacy: a launchd job can't read ~/Desktop, ~/Documents or ~/Downloads. So `install`
copies this script and powerlog.py to <archive>/bin/ and the job runs from there; it only
reads the Hearthstone logs folder and writes the archive. `sync` runs from your terminal or
the agent, which can reach the repo.
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import time
from datetime import date, datetime, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import powerlog  # noqa: E402  (copied next to this file by `install`)

LABEL = "com.overnight-agent.hsbg-capture"
DEFAULTS = {"logs_dir": "/Applications/Hearthstone/Logs", "archive_dir": "~/hsbg-archive",
            "player": "Tourist", "poll_sec": 60, "idle_sec": 300}
FOLDER = re.compile(r"Hearthstone_(\d{4})_(\d{2})_(\d{2})_(\d{2})_(\d{2})_(\d{2})")


def load_cfg(path: Path | None) -> dict:
    cfg = dict(DEFAULTS)
    if path and path.exists():
        root = path.resolve().parent
        sys.path.insert(0, str(root))
        from core import tomlcompat
        cfg.update(tomlcompat.loads(path.read_text()).get("hsbg", {}))
    return cfg


def find_logs(logs_dir: Path) -> list[Path]:
    """Newer clients: Logs/Hearthstone_<date>/Power.log. Older: Logs/Power.log."""
    found = sorted(logs_dir.glob("Hearthstone_*/Power.log"))
    if (logs_dir / "Power.log").exists():
        found.append(logs_dir / "Power.log")
    return found


def session_start(log: Path) -> datetime:
    m = FOLDER.search(log.parent.name)
    if m:
        return datetime(*map(int, m.groups()))
    return datetime.fromtimestamp(log.stat().st_mtime)   # old layout: best effort


def game_date(start: datetime, hhmmss: str) -> date:
    """Power.log only has times of day; a game that starts after midnight belongs to the next day."""
    t = datetime.strptime(hhmmss[:8], "%H:%M:%S").time()
    d = start.date()
    return d + timedelta(days=1) if t < start.time() else d


def key(g: dict) -> str:
    return f"{g.get('date', '')} {g['start']}"


def merge(path: Path, games: list[dict]) -> int:
    """Add games to a day file, replacing same-key records. Returns how many were new."""
    have = json.loads(path.read_text()) if path.exists() else []
    by = {key(g): g for g in have}
    new = sum(1 for g in games if key(g) not in by)
    by.update({key(g): g for g in games})
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(sorted(by.values(), key=key), indent=1))
    return new


def hearthstone_running() -> bool:
    r = subprocess.run(["pgrep", "-f", "Hearthstone.app/Contents/MacOS"], capture_output=True)
    return r.returncode == 0


def watch(cfg: dict, running=hearthstone_running, sleep=time.sleep) -> None:
    """Capture while Hearthstone is open, once more after it quits, then exit."""
    import fcntl
    arch = Path(os.path.expanduser(cfg["archive_dir"]))
    arch.mkdir(parents=True, exist_ok=True)
    lock = (arch / "watch.lock").open("w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return                                         # another watch is already running
    while running():
        run(cfg)
        sleep(float(cfg["poll_sec"]))
    run(cfg, closed=True)                              # Hearthstone quit: logs are final


def run(cfg: dict, now: float | None = None, closed: bool = False) -> list[str]:
    now = now or time.time()
    logs_dir = Path(os.path.expanduser(cfg["logs_dir"]))
    arch = Path(os.path.expanduser(cfg["archive_dir"]))
    state_p = arch / "state.json"
    state = json.loads(state_p.read_text()) if state_p.exists() else {}
    out = []
    for log in find_logs(logs_dir):
        st = log.stat()
        sig = f"{st.st_size}:{int(st.st_mtime)}"
        name = log.parent.name if log.parent != logs_dir else f"Power_{int(st.st_mtime)}"
        if state.get(name) == sig:
            continue                                   # unchanged since last capture
        idle = closed or now - st.st_mtime >= float(cfg["idle_sec"])
        start = session_start(log)
        # Save only games that are over (you won, died or conceded, or a new game began).
        # A game still being played is picked up on a later run.
        games = [g for g in powerlog.parse(str(log), cfg["player"])
                 if g.get("ended") and g.get("placement")]
        raw = arch / "raw" / f"{name}.Power.log.gz"
        by_day: dict[str, list] = {}
        for g in games:
            g["date"] = game_date(start, g["start"]).isoformat()
            g["source"] = raw.name
            by_day.setdefault(g["date"], []).append(g)
        new = sum(merge(arch / "games" / f"{d}.json", gs) for d, gs in by_day.items())
        if idle:
            # Hearthstone is closed or idle: keep a compressed copy of the whole log and mark
            # it done. While you're playing, the log keeps growing, so it's re-read next pass.
            raw.parent.mkdir(parents=True, exist_ok=True)
            with log.open("rb") as src, gzip.open(raw, "wb") as dst:
                shutil.copyfileobj(src, dst)
            state[name] = sig
        out.append(f"{name}: {len(games)} finished games, {new} new")
    arch.mkdir(parents=True, exist_ok=True)
    state_p.write_text(json.dumps(state, indent=1))
    stamp = datetime.fromtimestamp(now).isoformat(timespec="seconds")
    with (arch / "capture.log").open("a") as fh:
        for line in out or ["nothing new"]:
            fh.write(f"{stamp} {line}\n")
    return out


def sync(cfg: dict, repo: Path) -> list[str]:
    """Copy captured games into the repo's data/hsbg/games/ and refresh the readable .md."""
    arch = Path(os.path.expanduser(cfg["archive_dir"]))
    out = []
    for f in sorted((arch / "games").glob("*.json")):
        dest = repo / "data" / "hsbg" / "games" / f.name
        before = len(json.loads(dest.read_text())) if dest.exists() else 0
        games = json.loads(f.read_text())
        if dest.exists():     # older day files have no "date"; tag them so keys line up
            old = json.loads(dest.read_text())
            for g in old:
                g.setdefault("date", f.stem)
            dest.write_text(json.dumps(old, indent=1))
        merge(dest, games)
        merged = json.loads(dest.read_text())
        powerlog.write(merged, dest.with_suffix(""))
        out.append(f"{f.name}: {len(merged) - before} new, {len(merged)} total")
    return out


def plist(cfg: dict, py: str, script: Path, cfg_json: Path, log: Path) -> str:
    esc = lambda s: str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    args = "".join(f"<string>{esc(a)}</string>" for a in
                   (py, script, "watch", "--cfg-json", cfg_json))
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>{LABEL}</string>
  <key>ProgramArguments</key><array>{args}</array>
  <key>WorkingDirectory</key><string>{esc(script.parent)}</string>
  <key>WatchPaths</key><array><string>{esc(os.path.expanduser(cfg["logs_dir"]))}</string></array>
  <key>RunAtLoad</key><true/>
  <key>StandardOutPath</key><string>{esc(log)}</string>
  <key>StandardErrorPath</key><string>{esc(log)}</string>
</dict></plist>
"""


def install(cfg: dict, dry_run=False) -> str:
    arch = Path(os.path.expanduser(cfg["archive_dir"]))
    bin_dir = arch / "bin"
    py = "/usr/bin/python3" if Path("/usr/bin/python3").exists() else sys.executable
    body = plist(cfg, py, bin_dir / "capture.py", bin_dir / "config.json", arch / "job.log")
    if dry_run:
        return body
    bin_dir.mkdir(parents=True, exist_ok=True)
    for f in ("capture.py", "powerlog.py"):
        shutil.copy(HERE / f, bin_dir / f)
    (bin_dir / "config.json").write_text(json.dumps(cfg, indent=1))
    if platform.system() != "Darwin":
        return (f"Not macOS. Add to `crontab -e`:\n*/10 * * * * "
                f"{py} {bin_dir / 'capture.py'} run --cfg-json {bin_dir / 'config.json'}")
    p = Path.home() / f"Library/LaunchAgents/{LABEL}.plist"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(body)
    uid = os.getuid()
    subprocess.run(["launchctl", "bootout", f"gui/{uid}/{LABEL}"], capture_output=True)
    r = subprocess.run(["launchctl", "bootstrap", f"gui/{uid}", str(p)], capture_output=True, text=True)
    msg = (f"Installed {p}; starts when Hearthstone launches and exits when you quit it. "
           f"Games go to {arch}/games/.")
    return msg + (f"\nlaunchctl said: {r.stderr.strip()}" if r.returncode else "")


def uninstall() -> str:
    p = Path.home() / f"Library/LaunchAgents/{LABEL}.plist"
    subprocess.run(["launchctl", "bootout", f"gui/{os.getuid()}/{LABEL}"], capture_output=True)
    if p.exists():
        p.unlink()
    return f"Removed {LABEL}. The archive is kept."


def status(cfg: dict) -> str:
    arch = Path(os.path.expanduser(cfg["archive_dir"]))
    L = [f"archive: {arch}"]
    for f in sorted((arch / "games").glob("*.json")):
        gs = json.loads(f.read_text())
        L.append(f"  {f.stem}: {len(gs)} games, places " + " ".join(str(g['placement']) for g in gs))
    logf = arch / "capture.log"
    if logf.exists():
        L.append("last runs:\n  " + "\n  ".join(logf.read_text().splitlines()[-5:]))
    if platform.system() == "Darwin":
        r = subprocess.run(["launchctl", "print", f"gui/{os.getuid()}/{LABEL}"],
                           capture_output=True, text=True)
        L.append("launchd job: " + ("loaded" if r.returncode == 0 else "NOT loaded (run install)"))
    return "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["watch", "run", "sync", "install", "uninstall", "status"])
    ap.add_argument("--config", type=Path, default=HERE.parent.parent / "config.toml")
    ap.add_argument("--cfg-json", type=Path, help="(used by the launchd job)")
    ap.add_argument("--repo", type=Path, default=HERE.parent.parent)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    cfg = dict(DEFAULTS, **json.loads(a.cfg_json.read_text())) if a.cfg_json else load_cfg(a.config)
    if a.cmd == "watch":
        watch(cfg)
    elif a.cmd == "run":
        print("\n".join(run(cfg)) or "nothing new")
    elif a.cmd == "sync":
        print("\n".join(sync(cfg, a.repo)) or "no captured games yet")
    elif a.cmd == "install":
        print(install(cfg, a.dry_run))
    elif a.cmd == "uninstall":
        print(uninstall())
    else:
        print(status(cfg))


if __name__ == "__main__":
    main()
