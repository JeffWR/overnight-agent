"""Where did the tokens go? Sums the per-role `calls` records in runs/*/log.jsonl.

Run: python3 tools/token_report.py [runs_dir]
Weighted = in + out + cache_write + 0.1 * cache_read (the weights in config.toml).
Runs logged before per-role records existed (before 2026-12-14) are skipped.
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

KEYS = ("in", "out", "cache_write", "cache_read")


def main(runs: Path):
    tot = defaultdict(lambda: defaultdict(float))
    for log in sorted(runs.glob("*/log.jsonl")):
        for line in log.open():
            rec = json.loads(line)
            for role, row in (rec.get("calls") or {}).items():
                t = tot[(role, row.get("model", "?"))]
                t["calls"] += 1
                t["turns"] += row.get("turns", 0)
                for k in KEYS:
                    t[k] += row.get(k, 0)
    if not tot:
        print("no per-role records yet: run a task with the updated agent first")
        return
    w = {k: v["in"] + v["out"] + v["cache_write"] + 0.1 * v["cache_read"] for k, v in tot.items()}
    allw = sum(w.values()) or 1
    print(f"{'role':10} {'model':7} {'calls':>5} {'turns':>6} {'in':>8} {'out':>8} "
          f"{'c.write':>9} {'c.read':>10} {'weighted':>9} {'share':>6} {'hit%':>5}")
    for key in sorted(tot, key=lambda k: -w[k]):
        t = tot[key]
        hit = t["cache_read"] / max(1, t["cache_read"] + t["cache_write"] + t["in"])
        print(f"{key[0]:10} {key[1]:7} {t['calls']:5.0f} {t['turns']:6.0f} {t['in']:8.0f} "
              f"{t['out']:8.0f} {t['cache_write']:9.0f} {t['cache_read']:10.0f} {w[key]:9.0f} "
              f"{w[key] / allw:6.0%} {hit:5.0%}")


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "runs"))
