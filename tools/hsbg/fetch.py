#!/usr/bin/env python3
"""Fetch Hearthstone Battlegrounds raw data from public sources into data/hsbg/raw/<date>/.

Sources (all public, no login):
  cards        HearthstoneJSON, the community mirror of the game's card database
               https://api.hearthstonejson.com/v1/latest/enUS/cards.json
               (filtered to set == BATTLEGROUNDS before saving)
  hero-stats   Firestone (zerotoheroes) aggregated hero placements, per MMR bracket
  card-stats   Firestone per-minion "placement when played" vs "placement otherwise", per turn
  comp-stats   Firestone archetype placements (may be stale; check lastUpdateDate)

Everything is saved gzipped so the repo stays small. Re-running on the same day overwrites.
Standard library only; works on Python 3.9.

  python3 tools/hsbg/fetch.py                # all sources, MMR brackets 100 (all) and 25 (top 25%)
"""
from __future__ import annotations

import datetime as dt
import gzip
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "hsbg" / "raw"
UA = {"User-Agent": "overnight-agent-hsbg-research/1.0"}

CARDS_URL = "https://api.hearthstonejson.com/v1/latest/enUS/cards.json"
FS = "https://static.zerotoheroes.com/api/bgs"
FS_ENDPOINTS = {
    "hero-stats": "hero-stats/mmr-{mmr}/last-patch/overview-from-hourly.gz.json",
    "card-stats": "card-stats/mmr-{mmr}/last-patch/overview-from-hourly.gz.json",
    "comp-stats": "comp-stats/mmr-{mmr}/last-patch/overview-from-hourly.gz.json",
}
MMRS = (100, 25)  # 100 = every game, 25 = top 25% of rating


def get_json(url: str):
    req = urllib.request.Request(url, headers={**UA, "Accept-Encoding": "gzip"})
    with urllib.request.urlopen(req, timeout=60) as r:
        body = r.read()
    if body[:2] == b"\x1f\x8b":
        body = gzip.decompress(body)
    return json.loads(body)


def save(obj, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8") as f:
        json.dump(obj, f, separators=(",", ":"))
    print(f"saved {path.relative_to(ROOT)} ({path.stat().st_size // 1024} KB)")


def main(day: str | None = None):
    day = day or dt.date.today().isoformat()
    out = RAW / day
    manifest = {"fetched_at": dt.datetime.now().isoformat(timespec="seconds"), "files": {}}

    cards = [c for c in get_json(CARDS_URL) if c.get("set") == "BATTLEGROUNDS"]
    save(cards, out / "cards_bg.json.gz")
    manifest["files"]["cards_bg.json.gz"] = {"source": CARDS_URL, "n": len(cards)}

    for name, tpl in FS_ENDPOINTS.items():
        for mmr in MMRS:
            url = f"{FS}/{tpl.format(mmr=mmr)}"
            try:
                data = get_json(url)
            except Exception as e:  # one missing feed shouldn't stop the rest
                manifest["files"][f"{name}_mmr{mmr}"] = {"source": url, "error": str(e)}
                print(f"skip {name} mmr{mmr}: {e}", file=sys.stderr)
                continue
            fn = f"{name}_mmr{mmr}.json.gz"
            save(data, out / fn)
            manifest["files"][fn] = {"source": url, "lastUpdateDate": data.get("lastUpdateDate"),
                                     "dataPoints": data.get("dataPoints")}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2))
    print(f"manifest: {out.relative_to(ROOT)}/manifest.json")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
