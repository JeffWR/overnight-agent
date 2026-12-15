"""Gather all inputs for the morning brief before the Claude call.

Reads:
  - Calendar events from an ICS URL in ~/.config/overnight-agent/calendar.json
  - Recent Strava activities from data/strava/activities.jsonl (if present)
  - Open HQ orders and rules (if connected)
  - Overnight run reports from runs/

Returns a dict that the brief skill writes to brief_inputs.json in the workspace.

Usage:
    from tools.brief_inputs import gather
    inputs = gather(ROOT)

CLI:
    python3 tools/brief_inputs.py [--date YYYY-MM-DD] [--out brief_inputs.json]
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import urllib.request
import urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CALENDAR_CONF = Path(os.environ.get("OVERNIGHT_CALENDAR_CONF",
                                    "~/.config/overnight-agent/calendar.json")).expanduser()
STRAVA_ACTIVITIES = ROOT / "data" / "strava" / "activities.jsonl"


# ------------------------------------------------------------------ ICS / calendar

def load_calendar_conf(path: Path | None = None) -> dict | None:
    p = path or CALENDAR_CONF
    try:
        c = json.loads(p.read_text())
    except (OSError, ValueError):
        return None
    return c if c.get("url") else None


def fetch_ics(url: str, timeout: float = 20) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "overnight-agent/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", errors="replace")


def _unfold(text: str) -> str:
    """RFC 5545 line unfolding: CRLF / LF followed by whitespace → continue."""
    return re.sub(r"\r?\n[ \t]", "", text)


def _parse_dt(value: str, params: str = "") -> datetime.date | None:
    """Parse DTSTART/DTEND value. Returns a date (or datetime cast to date)."""
    value = value.strip()
    # DATE-only: DTSTART;VALUE=DATE:20261214
    if "VALUE=DATE" in params or (len(value) == 8 and value.isdigit()):
        try:
            return datetime.date(int(value[:4]), int(value[4:6]), int(value[6:8]))
        except ValueError:
            return None
    # DATETIME local: 20261214T083000
    # DATETIME UTC:   20261214T083000Z
    m = re.match(r"(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2})", value)
    if m:
        try:
            return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            return None
    return None


def _rrule_occurs_on(rrule: str, dtstart: datetime.date, target: datetime.date) -> bool:
    """Return True if a simple RRULE hits target.  Supports FREQ=DAILY and WEEKLY."""
    parts = dict(kv.split("=", 1) for kv in rrule.split(";") if "=" in kv)
    freq = parts.get("FREQ", "")
    until = None
    if "UNTIL" in parts:
        until = _parse_dt(parts["UNTIL"])
    count = int(parts.get("COUNT", 0)) or None
    interval = int(parts.get("INTERVAL", 1))

    if until and target > until:
        return False
    if target < dtstart:
        return False

    if freq == "DAILY":
        delta = (target - dtstart).days
        if delta < 0 or delta % interval != 0:
            return False
        if count:
            return delta // interval < count
        return True

    if freq == "WEEKLY":
        byday_str = parts.get("BYDAY", "")
        DAY_MAP = {"MO": 0, "TU": 1, "WE": 2, "TH": 3, "FR": 4, "SA": 5, "SU": 6}
        byday = {DAY_MAP[d] for d in re.findall(r"[A-Z]{2}", byday_str) if d in DAY_MAP}
        # default: same weekday as dtstart
        if not byday:
            byday = {dtstart.weekday()}
        if target.weekday() not in byday:
            return False
        week_delta = (target - dtstart).days // 7
        if week_delta < 0 or week_delta % interval != 0:
            return False
        if count:
            # rough: count occurrences of the matching weekday from dtstart up to target
            n = sum(1 for d in range((target - dtstart).days + 1)
                    if (dtstart + datetime.timedelta(days=d)).weekday() in byday
                    and ((dtstart + datetime.timedelta(days=d)) - dtstart).days % (7 * interval) == 0)
            return n <= count
        return True

    return False


def parse_ics(text: str, today: datetime.date) -> list[dict]:
    """Parse ICS text; return events (including recurrences) occurring on today."""
    text = _unfold(text)
    events = []
    in_vevent = False
    current: dict = {}

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if line == "BEGIN:VEVENT":
            in_vevent = True
            current = {}
            continue
        if line == "END:VEVENT":
            in_vevent = False
            # Determine if this event lands on today
            start_val, start_params = current.get("DTSTART", ("", ""))
            end_val, end_params = current.get("DTEND", ("", ""))
            dtstart = _parse_dt(start_val, start_params)
            dtend = _parse_dt(end_val, end_params) if end_val else dtstart
            rrule = current.get("RRULE", "")
            summary = current.get("SUMMARY", "(no title)")
            location = current.get("LOCATION", "")

            if dtstart is None:
                continue

            # Does this event occur on today?
            occurs = False
            if rrule:
                occurs = _rrule_occurs_on(rrule, dtstart, today)
            else:
                # Spans today if dtstart <= today < dtend (or == dtstart when no end)
                end = dtend or dtstart
                occurs = dtstart <= today <= end

            if occurs:
                events.append({
                    "summary": summary,
                    "start": str(dtstart),
                    "end": str(dtend) if dtend else str(dtstart),
                    "location": location,
                    "start_time": current.get("DTSTART_TIME", ""),
                    "end_time": current.get("DTEND_TIME", ""),
                })
            continue

        if not in_vevent:
            continue

        # Parse property line: NAME;PARAMS:VALUE
        m = re.match(r"^([A-Z\-]+)(;[^:]*)?:(.*)$", line)
        if not m:
            continue
        name, params_str, value = m.group(1), m.group(2) or "", m.group(3)

        if name == "DTSTART":
            current["DTSTART"] = (value, params_str)
            # Also capture time portion for display
            tm = re.match(r"\d{8}T(\d{2})(\d{2})", value)
            if tm:
                current["DTSTART_TIME"] = f"{tm.group(1)}:{tm.group(2)}"
        elif name == "DTEND":
            current["DTEND"] = (value, params_str)
            tm = re.match(r"\d{8}T(\d{2})(\d{2})", value)
            if tm:
                current["DTEND_TIME"] = f"{tm.group(1)}:{tm.group(2)}"
        elif name == "SUMMARY":
            current["SUMMARY"] = value
        elif name == "LOCATION":
            current["LOCATION"] = value
        elif name == "RRULE":
            current["RRULE"] = value

    # Sort by start_time (blank last)
    events.sort(key=lambda e: e["start_time"] or "99:99")
    return events


# ------------------------------------------------------------------ Strava

def load_recent_activities(path: Path | None = None, days: int = 7,
                           today: datetime.date | None = None) -> list[dict]:
    """Return Strava activities from the last `days` days."""
    p = path or STRAVA_ACTIVITIES
    if not p.exists():
        return []
    today = today or datetime.date.today()
    cutoff = today - datetime.timedelta(days=days)
    activities = []
    for line in p.read_text().splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            a = json.loads(line)
        except ValueError:
            continue
        # start_date is ISO 8601, e.g. "2026-12-14T07:30:00Z"
        raw_date = a.get("start_date") or a.get("start_date_local") or ""
        m = re.match(r"(\d{4}-\d{2}-\d{2})", raw_date)
        if not m:
            continue
        try:
            act_date = datetime.date.fromisoformat(m.group(1))
        except ValueError:
            continue
        if act_date >= cutoff:
            activities.append(a)
    activities.sort(key=lambda a: a.get("start_date") or "", reverse=True)
    return activities


def summarise_activity(a: dict) -> dict:
    """Slim summary suitable for prompt context."""
    dist_m = float(a.get("distance") or 0)
    t = a.get("type") or a.get("sport_type") or "unknown"
    return {
        "name": a.get("name", ""),
        "type": t,
        "date": (a.get("start_date") or "")[:10],
        "distance_km": round(dist_m / 1000, 2) if dist_m else None,
        "moving_time_min": round(float(a.get("moving_time") or 0) / 60, 1) or None,
        "avg_hr": a.get("average_heartrate"),
        "suffer_score": a.get("suffer_score"),
        "tss_estimate": a.get("tss"),  # written by training_load.py if present
    }


# ------------------------------------------------------------------ overnight runs

def _run_dirs(root: Path) -> list[Path]:
    runs = root / "runs"
    if not runs.exists():
        return []
    return sorted(runs.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True)


def recent_run_summaries(root: Path | None = None, limit: int = 10) -> list[dict]:
    """One-line summaries of recent overnight runs (from their log.jsonl finish lines)."""
    root = root or ROOT
    out = []
    for rd in _run_dirs(root)[:limit]:
        log = rd / "log.jsonl"
        if not log.exists():
            continue
        last = None
        for line in log.read_text().splitlines():
            try:
                last = json.loads(line)
            except ValueError:
                pass
        if not last:
            continue
        morning = rd / "MORNING.md"
        summary_text = ""
        if morning.exists():
            first_lines = [l.strip() for l in morning.read_text().splitlines()
                           if l.strip() and not l.startswith("#")]
            summary_text = first_lines[0][:200] if first_lines else ""
        out.append({
            "run_id": rd.name,
            "stop": last.get("stop"),
            "spent": last.get("spent"),
            "passes": last.get("n"),
            "summary": summary_text,
        })
    return out


# ------------------------------------------------------------------ HQ context

def hub_context(link) -> dict:
    """Pull open orders and rules from the HQ; return a slim dict."""
    if link is None:
        return {}
    try:
        r = link.pull({}, claim=False)
    except Exception as e:
        return {"error": str(e)}
    rules = r.get("rules", [])
    orders = r.get("orders", [])
    return {
        "rules": [{"kind": r_["kind"], "text": r_["text"]} for r_ in rules],
        "open_orders": [{"title": o["title"], "id": o["id"]} for o in orders],
        "paused": r.get("paused", False),
    }


# ------------------------------------------------------------------ main gather

def gather(root: Path | None = None,
           hub_link=None,
           today: datetime.date | None = None,
           cal_conf_path: Path | None = None) -> dict:
    """Collect all brief inputs.  Returns a dict ready to dump as JSON."""
    root = root or ROOT
    today = today or datetime.date.today()

    # Calendar
    calendar_events: list[dict] = []
    calendar_error: str = ""
    cal_conf = load_calendar_conf(cal_conf_path)
    if cal_conf:
        try:
            ics_text = fetch_ics(cal_conf["url"])
            calendar_events = parse_ics(ics_text, today)
        except Exception as e:
            calendar_error = str(e)
    else:
        calendar_error = "no calendar.json config"

    # Strava
    strava_path = root / "data" / "strava" / "activities.jsonl"
    activities_raw = load_recent_activities(strava_path, today=today)
    activities = [summarise_activity(a) for a in activities_raw]

    # HQ
    hq = hub_context(hub_link)

    # Overnight runs
    runs = recent_run_summaries(root)

    return {
        "date": str(today),
        "calendar": {
            "events": calendar_events,
            "error": calendar_error,
        },
        "training": {
            "recent_activities": activities,
        },
        "hq": hq,
        "overnight_runs": runs,
    }


# ------------------------------------------------------------------ CLI

def main():
    ap = argparse.ArgumentParser(description="Gather morning brief inputs")
    ap.add_argument("--date", help="YYYY-MM-DD (default: today)")
    ap.add_argument("--out", default="-", help="output JSON path (- for stdout)")
    args = ap.parse_args()

    today = datetime.date.fromisoformat(args.date) if args.date else datetime.date.today()

    # Try to load hub link if configured
    link = None
    try:
        from core import hub as hub_mod
        conf = hub_mod.load_conf()
        if conf:
            link = hub_mod.Hub(conf)
    except Exception:
        pass

    result = gather(today=today, hub_link=link)
    out_json = json.dumps(result, indent=2)
    if args.out == "-":
        print(out_json)
    else:
        Path(args.out).write_text(out_json)


if __name__ == "__main__":
    main()
