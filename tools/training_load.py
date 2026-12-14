"""Compute weekly training load from activities stored in data/strava/activities.jsonl.

Writes a summary JSON to data/strava/load.json and prints a human-readable table.

Run:  python3 tools/training_load.py [--input data/strava/activities.jsonl] [--out data/strava/load.json]

Output JSON structure:
{
  "weeks": [
    {
      "week":       "2026-11-30",   # Monday that starts the week
      "swim":       {"hours": 1.0, "km": 3.0, "tss": 55.0},
      "bike":       {"hours": 4.5, "km": 130.0, "tss": 220.0},
      "run":        {"hours": 2.0, "km": 20.0, "tss": 110.0},
      "other":      {"hours": 0.5, "km": 0.0, "tss": 20.0},
      "total_tss":  405.0
    }, ...
  ],
  "pmc": {
    "2026-11-30": {"ctl": 55.0, "atl": 60.0, "tsb": -5.0},
    ...
  },
  "current": {"ctl": 65.0, "atl": 70.0, "tsb": -5.0}
}
"""
from __future__ import annotations

import argparse
import datetime
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Sensible defaults for TSS estimation when no athlete config is present.
DEFAULT_LTHR = 162    # lactate threshold heart rate (bpm) — typical for a trained triathlete
DEFAULT_FTP  = 220    # functional threshold power (watts)


def _sport(activity: dict) -> str:
    t = (activity.get("type") or activity.get("sport_type") or "").lower()
    if "swim" in t:
        return "swim"
    if t in ("ride", "virtualride", "ebikeride", "mountainbikeride", "cycling"):
        return "bike"
    if t in ("run", "virtualrun", "trailrun", "treadmill"):
        return "run"
    return "other"


def estimate_tss(activity: dict, lthr: float = DEFAULT_LTHR, ftp: float = DEFAULT_FTP) -> float:
    """Estimate TSS (Training Stress Score) from an activity summary.

    Priority:
    1. Power-based TSS for cycling with weighted_average_watts.
    2. hrTSS using average_heartrate / LTHR.
    3. Duration estimate (IF ~0.775, typical Zone 2 → ~60 TSS/hr).
    """
    secs = float(activity.get("moving_time") or activity.get("elapsed_time") or 0)
    if secs <= 0:
        return 0.0
    hours = secs / 3600.0

    # 1. Power TSS (cycling)
    np_w = activity.get("weighted_average_watts") or activity.get("average_watts")
    if _sport(activity) == "bike" and np_w and ftp > 0:
        if_val = float(np_w) / ftp
        return (secs * float(np_w) * if_val) / (ftp * 3600.0) * 100.0

    # 2. hrTSS
    avg_hr = activity.get("average_heartrate")
    if avg_hr and lthr > 0:
        if_val = float(avg_hr) / lthr
        return hours * if_val * if_val * 100.0

    # 3. Duration estimate (moderate intensity)
    return hours * 60.0


def _week_key(date_str: str) -> str:
    """Return ISO date string for the Monday that starts the week containing *date_str*."""
    d = datetime.date.fromisoformat(date_str[:10])
    monday = d - datetime.timedelta(days=d.weekday())
    return monday.isoformat()


def weekly_summary(activities: list, lthr: float = DEFAULT_LTHR,
                   ftp: float = DEFAULT_FTP) -> list:
    """Return list of weekly summaries sorted ascending by week-start date."""
    weeks: dict = {}
    for a in activities:
        start = a.get("start_date_local") or a.get("start_date") or ""
        if not start:
            continue
        week = _week_key(start)
        if week not in weeks:
            weeks[week] = {
                "week": week,
                "swim":  {"hours": 0.0, "km": 0.0, "tss": 0.0},
                "bike":  {"hours": 0.0, "km": 0.0, "tss": 0.0},
                "run":   {"hours": 0.0, "km": 0.0, "tss": 0.0},
                "other": {"hours": 0.0, "km": 0.0, "tss": 0.0},
                "total_tss": 0.0,
            }
        s = _sport(a)
        secs = float(a.get("moving_time") or a.get("elapsed_time") or 0)
        dist_m = float(a.get("distance") or 0)
        tss = estimate_tss(a, lthr, ftp)
        weeks[week][s]["hours"] += secs / 3600.0
        weeks[week][s]["km"] += dist_m / 1000.0
        weeks[week][s]["tss"] += tss
        weeks[week]["total_tss"] += tss

    # Round for readability
    for w in weeks.values():
        for sport in ("swim", "bike", "run", "other"):
            for k in ("hours", "km", "tss"):
                w[sport][k] = round(w[sport][k], 1)
        w["total_tss"] = round(w["total_tss"], 1)

    return sorted(weeks.values(), key=lambda w: w["week"])


def pmc_from_activities(activities: list, lthr: float = DEFAULT_LTHR,
                        ftp: float = DEFAULT_FTP) -> dict:
    """Compute CTL/ATL/TSB from individual activities.

    Returns {date_str: {"ctl": float, "atl": float, "tsb": float}} for every day
    from the first to the last activity.
    """
    daily: dict = {}
    for a in activities:
        start = a.get("start_date_local") or a.get("start_date") or ""
        if not start:
            continue
        day = start[:10]
        daily[day] = daily.get(day, 0.0) + estimate_tss(a, lthr, ftp)

    if not daily:
        return {}

    dates = sorted(daily)
    start_d = datetime.date.fromisoformat(dates[0])
    end_d = datetime.date.fromisoformat(dates[-1])
    tau_ctl = 42.0
    tau_atl = 7.0
    decay_ctl = math.exp(-1.0 / tau_ctl)
    decay_atl = math.exp(-1.0 / tau_atl)
    ctl = atl = 0.0
    result: dict = {}
    cur = start_d
    while cur <= end_d:
        ds = cur.isoformat()
        tss = daily.get(ds, 0.0)
        ctl = ctl * decay_ctl + tss * (1.0 - decay_ctl)
        atl = atl * decay_atl + tss * (1.0 - decay_atl)
        result[ds] = {"ctl": round(ctl, 1), "atl": round(atl, 1), "tsb": round(ctl - atl, 1)}
        cur += datetime.timedelta(days=1)
    return result


def _fmt_row(w: dict) -> str:
    def cell(s): return f"{s['hours']:>4.1f}h/{s['km']:>5.0f}km/{s['tss']:>4.0f}tss"
    return (f"{w['week']}  swim:{cell(w['swim'])}  bike:{cell(w['bike'])}"
            f"  run:{cell(w['run'])}  total:{w['total_tss']:>5.0f} TSS")


def compute(input_path: Path, output_path: Path | None = None,
            lthr: float = DEFAULT_LTHR, ftp: float = DEFAULT_FTP) -> dict:
    """Read activities JSONL, compute load, write JSON, return the result dict."""
    activities = []
    for line in input_path.read_text(errors="ignore").splitlines():
        line = line.strip()
        if line:
            try:
                activities.append(json.loads(line))
            except json.JSONDecodeError:
                pass

    weeks = weekly_summary(activities, lthr, ftp)
    pmc = pmc_from_activities(activities, lthr, ftp)
    current = list(pmc.values())[-1] if pmc else {}
    result = {"weeks": weeks, "pmc": pmc, "current": current}

    if output_path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(result, indent=2))

    return result


def _cli():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--input", default=str(ROOT / "data" / "strava" / "activities.jsonl"))
    p.add_argument("--out",   default=str(ROOT / "data" / "strava" / "load.json"))
    p.add_argument("--lthr",  type=float, default=DEFAULT_LTHR,
                   help="lactate threshold heart rate (default %(default)s)")
    p.add_argument("--ftp",   type=float, default=DEFAULT_FTP,
                   help="functional threshold power in watts (default %(default)s)")
    args = p.parse_args()

    inp = Path(args.input)
    if not inp.exists():
        sys.exit(f"Input not found: {inp}  (run `python3 agent.py strava pull` first)")

    result = compute(inp, Path(args.out), lthr=args.lthr, ftp=args.ftp)
    for w in result["weeks"]:
        print(_fmt_row(w))
    cur = result.get("current") or {}
    if cur:
        print(f"\nCurrent PMC  CTL={cur['ctl']}  ATL={cur['atl']}  TSB={cur['tsb']}")
    print(f"Wrote {args.out}")


if __name__ == "__main__":
    _cli()
