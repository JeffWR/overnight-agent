#!/usr/bin/env python3
"""Parse Hearthstone's Power.log into Battlegrounds game records: the exact ground truth.

The game writes every state change to Power.log (macOS: /Applications/Hearthstone/Logs/
Hearthstone_<date>/Power.log, enabled by log.config). This is far more precise than video:
every buy, sell, play, reroll, freeze, tavern upgrade, hero power, health change and placement,
with timestamps.

  python3 tools/hsbg/powerlog.py <Power.log> [--me Tourist] [--out data/hsbg/games/<name>]

Writes <out>.json (one record per game, one row per round) and <out>.md (readable).
A "round" is one shop phase + its combat: GameEntity TURN 1/2 = round 1, 3/4 = round 2, ...
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ENT = re.compile(r"\[entityName=(?P<name>.*?) id=(?P<id>\d+) zone=(?P<zone>\w+) zonePos=\d+ "
                 r"cardId=(?P<card>\S*) player=(?P<player>\d+)\]")
TAG = re.compile(r"TAG_CHANGE Entity=(?P<ent>.+?) tag=(?P<tag>\w+) value=(?P<val>-?\w+)")
ACTIONS = {
    "TB_BaconShop_DragBuy": "buy", "TB_BaconShop_DragBuy_Spell": "buy_spell",
    "TB_BaconShop_DragSell": "sell", "TB_BaconShop_8p_Reroll_Button": "reroll",
    "TB_BaconShopLockAll_Button": "freeze",
}


def parse(path: str, me: str = "Tourist"):
    games, g, me_id, rnd = [], None, None, 0
    with open(path, errors="ignore") as fh:
        for line in fh:
            if "GameState.DebugPrint" not in line:
                continue
            ts = line[2:14]
            if "CREATE_GAME" in line:
                if g is not None:
                    g["ended"] = True          # a new game started, so the last one is over
                g = {"start": ts, "rounds": {}, "hero": None, "placement": None, "me_id": None}
                games.append(g)
                rnd = 0
                continue
            if g is None:
                continue
            m = re.search(r"PlayerID=(\d+), PlayerName=(.+)$", line)
            if m and m.group(2).strip().startswith(me):
                g["me_id"] = me_id = m.group(1)
                g["player"] = m.group(2).strip()
                continue
            t = TAG.search(line)
            if t:
                ent, tag, val = t.group("ent"), t.group("tag"), t.group("val")
                if ent == "GameEntity" and tag == "STATE" and val == "COMPLETE":
                    g["ended"] = True
                    continue
                if ent == "GameEntity" and tag == "TURN":
                    rnd = (int(val) + 1) // 2
                    g["rounds"].setdefault(rnd, _round(rnd, ts))
                    continue
                if ent.startswith(me) or ent == g.get("player"):
                    if tag == "PLAYER_TECH_LEVEL" and rnd:
                        g["rounds"].setdefault(rnd, _round(rnd, ts))["tier"] = int(val)
                    elif tag == "PLAYER_LEADERBOARD_PLACE":
                        g["placement"] = int(val)
                    elif tag == "PLAYSTATE" and val in ("WON", "LOST", "CONCEDED"):
                        g["ended"] = True      # you finished (won, died or conceded)
                    continue
                e = ENT.search(ent)
                if e and e.group("player") == me_id and tag == "PLAYER_LEADERBOARD_PLACE" \
                        and "_HERO_" in e.group("card"):
                    g["placement"] = int(val)
                    continue
                if e and e.group("player") == me_id and "_HERO_" in e.group("card") \
                        and not e.group("card").endswith("p") and e.group("zone") == "PLAY":
                    if tag in ("DAMAGE", "ARMOR", "HEALTH"):
                        g["hero"] = e.group("name")
                        g["hero_card"] = e.group("card")
                        g.setdefault("hero_state", {})[tag] = int(val)
                        if rnd:
                            r = g["rounds"].setdefault(rnd, _round(rnd, ts))
                            hs = g["hero_state"]
                            r["health_end"] = hs.get("HEALTH", 30) + hs.get("ARMOR", 0) - hs.get("DAMAGE", 0)
                continue
            if "BLOCK_START BlockType=PLAY" in line and me_id:
                e = ENT.search(line)
                if not e or e.group("player") != me_id or not rnd:
                    continue
                r = g["rounds"].setdefault(rnd, _round(rnd, ts))
                card = e.group("card")
                act = ACTIONS.get(card)
                tgt = re.search(r"Target=\[entityName=(.*?) id=\d+ zone=\w+ zonePos=\d+ cardId=(\S*) player", line)
                if act in ("buy", "buy_spell", "sell") and tgt:
                    r[act + "s"].append(tgt.group(1))
                elif act in ("reroll", "freeze"):
                    r[act + "s"] += 1
                elif card.startswith("TB_BaconShop_") and "Up" in card or "TechUp" in card:
                    r["upgrades"] += 1
                elif card.endswith("p") and ("HERO" in card or "HP" in card):
                    r["hero_power"] += 1
                elif e.group("zone") == "HAND":
                    r["plays"].append(e.group("name"))
    out = []
    for g in games:
        rounds = [g["rounds"][k] for k in sorted(g["rounds"])]
        prev = 30
        for r in rounds:
            if "health_end" in r:
                r["damage_taken"] = max(0, prev - r["health_end"])
                prev = r["health_end"]
        tier = 1
        for r in rounds:
            tier = r.get("tier", tier)
            r["tier"] = tier
        out.append({k: v for k, v in g.items() if k not in ("rounds", "hero_state")} | {"rounds": rounds})
    return [g for g in out if g["rounds"]]


def _round(n, ts):
    return {"round": n, "t": ts, "buys": [], "buy_spells": [], "sells": [], "plays": [],
            "rerolls": 0, "freezes": 0, "upgrades": 0, "hero_power": 0}


def write(games, out: Path):
    out.parent.mkdir(parents=True, exist_ok=True)
    out.with_suffix(".json").write_text(json.dumps(games, indent=1))
    L = ["# Battlegrounds games from Power.log", "",
         "| # | start | hero | place | rounds | final tier |", "|---|---|---|---|---|---|"]
    for i, g in enumerate(games, 1):
        L.append(f"| {i} | {g['start']} | {g.get('hero')} | {g.get('placement')} | {len(g['rounds'])} | "
                 f"{g['rounds'][-1]['tier']} |")
    for i, g in enumerate(games, 1):
        L += ["", f"## Game {i}: {g.get('hero')} — place {g.get('placement')}", "",
              "| round | tier | health after | dmg taken | buys | sells | rerolls | hero power |",
              "|---|---|---|---|---|---|---|---|"]
        for r in g["rounds"]:
            buys = ", ".join(r["buys"] + [f"(spell) {s}" for s in r["buy_spells"]])
            L.append(f"| {r['round']} | {r['tier']} | {r.get('health_end', '')} | {r.get('damage_taken', '')} | "
                     f"{buys} | {', '.join(r['sells'])} | {r['rerolls']} | {r['hero_power']} |")
    out.with_suffix(".md").write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    a = sys.argv[1:]
    me = a[a.index("--me") + 1] if "--me" in a else "Tourist"
    out = Path(a[a.index("--out") + 1]) if "--out" in a else Path("data/hsbg/games/session")
    games = parse(a[0], me)
    write(games, out)
    for i, g in enumerate(games, 1):
        print(f"game {i}: {g.get('hero')} place {g.get('placement')} rounds {len(g['rounds'])} "
              f"buys {sum(len(r['buys']) for r in g['rounds'])}")
