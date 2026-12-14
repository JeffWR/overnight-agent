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
Each pass re-reads any log that changed and adds every
game that is over (you won, died or conceded) to <archive>/games-<year>.jsonl: one compact line
per game, one file per year. Once a log is final (Hearthstone quit, or quiet for idle_sec), its
GameState lines (all the parser needs, about a tenth of the log) are appended to
<archive>/raw-<YYYY-MM>.log.gz, one file per month; months older than raw_keep_months are
deleted. Re-running is safe: games are keyed by date + start time, and the raw file only
gets the part of a log it hasn't seen.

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
            "player": "Tourist", "poll_sec": 60, "idle_sec": 300, "raw_keep_months": 6}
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


def read_games(path: Path) -> dict:
    """games-<year>.jsonl: one compact JSON game per line, keyed by date + start time."""
    if not path.exists():
        return {}
    return {key(g): g for g in map(json.loads, path.read_text().splitlines()) if g}


def merge(path: Path, games: list[dict]) -> int:
    """Add games to a year file, replacing same-key records. Returns how many were new."""
    by = read_games(path)
    new = sum(1 for g in games if key(g) not in by)
    by.update({key(g): g for g in games})
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text("".join(json.dumps(by[k], separators=(",", ":")) + "\n" for k in sorted(by)))
    tmp.replace(path)
    return new


def year_file(d: str) -> str:
    return f"games-{d[:4]}.jsonl"


def append_raw(arch: Path, log: Path, start: datetime, offset: int) -> int:
    """Append the not-yet-archived part of a log to raw-<YYYY-MM>.log.gz, keeping only the
    GameState lines the parser reads (about a tenth of the file). gzip allows appending."""
    raw = arch / f"raw-{start:%Y-%m}.log.gz"
    with log.open("rb") as src, gzip.open(raw, "ab") as dst:
        src.seek(offset)
        if offset == 0:
            dst.write(f"=== {log.parent.name}\n".encode())
        for line in src:
            if b"GameState.DebugPrint" in line:
                dst.write(line)
        return src.tell()


def prune(arch: Path, cfg: dict) -> list[str]:
    """Delete monthly raw files older than raw_keep_months, and keep capture.log short."""
    out, keep = [], int(cfg.get("raw_keep_months", 6))
    today = date.today()
    cutoff = (today.year * 12 + today.month - 1) - keep
    for f in arch.glob("raw-*.log.gz"):
        m = re.match(r"raw-(\d{4})-(\d{2})", f.name)
        if m and int(m.group(1)) * 12 + int(m.group(2)) - 1 < cutoff:
            f.unlink()
            out.append(f"pruned {f.name}")
    logf = arch / "capture.log"
    if logf.exists():
        lines = logf.read_text().splitlines()
        if len(lines) > 500:
            logf.write_text("\n".join(lines[-300:]) + "\n")
    return out


def migrate(arch: Path) -> None:
    """Fold the first version's per-day games/*.json and per-session raw/*.gz into the new
    year and month files, then remove the old ones."""
    for f in sorted((arch / "games").glob("*.json")):
        gs = json.loads(f.read_text())
        for g in gs:
            g.setdefault("date", f.stem)
        merge(arch / year_file(f.stem), gs)
        f.unlink()
    for f in sorted((arch / "raw").glob("*.Power.log.gz")):
        m = FOLDER.search(f.name)
        month = f"{m.group(1)}-{m.group(2)}" if m else datetime.fromtimestamp(f.stat().st_mtime).strftime("%Y-%m")
        with gzip.open(f, "rb") as src, gzip.open(arch / f"raw-{month}.log.gz", "ab") as dst:
            dst.write(f"=== {f.name.split('.')[0]}\n".encode())
            for line in src:
                if b"GameState.DebugPrint" in line:
                    dst.write(line)
        f.unlink()
    for d in ("games", "raw"):
        if (arch / d).is_dir() and not any((arch / d).iterdir()):
            (arch / d).rmdir()


def hearthstone_running() -> bool:
    r = subprocess.run(["pgrep", "-f", "Hearthstone.app/Contents/MacOS"], capture_output=True)
    return r.returncode == 0


def watch(cfg: dict, running=hearthstone_running, sleep=time.sleep) -> None:
    """Capture while Hearthstone is open, once more after it quits, then exit."""
    import fcntl
    arch = Path(os.path.expanduser(cfg["archive_dir"]))
    arch.mkdir(parents=True, exist_ok=True)
    with (arch / "watch.lock").open("w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return                                     # another watch is already running
        while running():
            run(cfg)
            sleep(float(cfg["poll_sec"]))
        run(cfg, closed=True)                          # Hearthstone quit: logs are final


def run(cfg: dict, now: float | None = None, closed: bool = False) -> list[str]:
    now = now or time.time()
    logs_dir = Path(os.path.expanduser(cfg["logs_dir"]))
    arch = Path(os.path.expanduser(cfg["archive_dir"]))
    arch.mkdir(parents=True, exist_ok=True)
    migrate(arch)
    state_p = arch / "state.json"
    state = json.loads(state_p.read_text()) if state_p.exists() else {}
    out = []
    for log in find_logs(logs_dir):
        st = log.stat()
        sig = f"{st.st_size}:{int(st.st_mtime)}"
        name = log.parent.name if log.parent != logs_dir else f"Power_{int(st.st_mtime)}"
        rec = state.get(name)
        rec = rec if isinstance(rec, dict) else {"sig": rec, "offset": st.st_size if rec else 0}
        if rec.get("sig") == sig:
            continue                                   # unchanged since last capture
        idle = closed or now - st.st_mtime >= float(cfg["idle_sec"])
        start = session_start(log)
        # Save only games that are over (you won, died or conceded). A game still being
        # played is picked up on a later pass.
        games = [g for g in powerlog.parse(str(log), cfg["player"])
                 if g.get("ended") and g.get("placement")]
        by_year: dict[str, list] = {}
        for g in games:
            g["date"] = game_date(start, g["start"]).isoformat()
            by_year.setdefault(year_file(g["date"]), []).append(g)
        new = sum(merge(arch / f, gs) for f, gs in by_year.items())
        if idle:
            # Hearthstone is closed or idle: append the new part of the log to this month's
            # raw file and mark it done. While you're playing, it's re-read next pass.
            rec = {"sig": sig, "offset": append_raw(arch, log, start, int(rec.get("offset") or 0))}
            state[name] = rec
        out.append(f"{name}: {len(games)} finished games, {new} new")
    out += prune(arch, cfg)
    state_p.write_text(json.dumps(state, indent=1))
    stamp = datetime.fromtimestamp(now).isoformat(timespec="seconds")
    with (arch / "capture.log").open("a") as fh:
        for line in out or ["nothing new"]:
            fh.write(f"{stamp} {line}\n")
    return out


def sync(cfg: dict, repo: Path) -> list[str]:
    """Merge captured games into the repo's data/hsbg/games/games-<year>.jsonl."""
    arch = Path(os.path.expanduser(cfg["archive_dir"]))
    migrate(arch)
    out = []
    for f in sorted(arch.glob("games-*.jsonl")):
        dest = repo / "data" / "hsbg" / "games" / f.name
        before = len(read_games(dest))
        merge(dest, list(read_games(f).values()))
        total = len(read_games(dest))
        out.append(f"{f.name}: {total - before} new, {total} total")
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
           f"Games go to {arch}/games-<year>.jsonl.")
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
    for f in sorted(arch.glob("*.jsonl")) + sorted(arch.glob("raw-*.log.gz")):
        L.append(f"  {f.name}: {f.stat().st_size / 1e6:.2f} MB")
    for f in sorted(arch.glob("games-*.jsonl")):
        days: dict[str, list] = {}
        for g in read_games(f).values():
            days.setdefault(g["date"], []).append(str(g["placement"]))
        L += [f"  {d}: {len(p)} games, places {' '.join(p)}" for d, p in sorted(days.items())]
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
