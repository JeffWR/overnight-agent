#!/usr/bin/env python3
"""Video analysis, stage 2: turn OCR samples (ocr.swift output) into games, turns and combats.

  python3 tools/hsbg/video/timeline.py <ocr.jsonl> [more.jsonl ...] [--out data/hsbg/recordings/timeline]

What it reads off the Firestone overlay and the game screen (positions are fractions of the
screen, tuned on a 4096x1810 ultrawide recording and a 1600px downscale of it):
  turn            "Turn N" top centre-right
  combat odds     WIN / TIE / LOSS % and LETHAL % of the last combat, from Firestone's
                  battle simulator, top strip ("Previous Combat" / "Final Combat")
  avg damage      "AVG DMG" ranges either side of the odds
  health, armor   the numbers on the hero portrait (full-res only; often missed at 1600px)
  rating          the MMR in the overlay ("5,862"), and "Rating 6376+300" on the result screen
  placement       "1st Place!!!" etc. on the result screen
Writes <out>.json (all games with per-turn rows) and <out>.md (a readable game-by-game table).

Luck vs decisions (the first, simple version):
  decision quality of a combat = the simulator's win% for the board you built (before dice)
  luck of a combat             = actual result - expected result (win=1, tie=0.5, loss=0)
The actual result is read from health: lost health between turns = lost combat.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

PCT = re.compile(r"(\d{1,3}(?:\.\d)?)%")


def load(paths):
    rows = []
    for p in paths:
        for line in Path(p).read_text().splitlines():
            if line.strip():
                rows.append(json.loads(line))
    rows.sort(key=lambda r: r["t"])
    return rows


def parse(sample: dict) -> dict:
    items = sample["text"]
    out = {"t": sample["t"]}
    top = []
    for it in items:
        s, x, y = it["s"], it["x"], it["y"]
        if y < 0.04 and 0.30 <= x <= 0.47:
            for m in PCT.finditer(s):
                top.append((x + 0.001 * m.start(), float(m.group(1))))
        m = re.search(r"\bTurn (\d{1,2})\b", s)
        if m and y < 0.05 and x > 0.55:
            out["turn"] = int(m.group(1))
        if s in ("Previous Combat", "Final Combat"):
            out["combat_label"] = s
        m = re.match(r"^(\d)(st|nd|rd|th) Place", s)
        if m:
            out["placement"] = int(m.group(1))
        m = re.match(r"^(\d{4,5})\s*([+-]\d{1,3})$", s.replace(" ", ""))
        if m and 0.3 < x < 0.45:
            out["rating_after"], out["rating_delta"] = int(m.group(1)), int(m.group(2))
        m = re.match(r"^(\d),(\d{3})$", s)
        if m and x < 0.12 and 0.15 < y < 0.45:
            out.setdefault("mmr_seen", []).append(int(m.group(1) + m.group(2)))
        if re.fullmatch(r"\d{1,2}", s) and 0.40 <= x <= 0.43 and 0.80 <= y <= 0.85:
            out["health"] = int(s)
        if re.fullmatch(r"\d{1,2}", s) and 0.41 <= x <= 0.43 and 0.74 <= y <= 0.79:
            out["armor"] = int(s)
        m = re.fullmatch(r"(\d{1,2})-(\d{1,2})", s)
        if m and y < 0.04:
            out.setdefault("avg_dmg", []).append((round(x, 2), int(m.group(1)), int(m.group(2))))
    top.sort()
    vals = [v for _, v in top]
    # Usual order left to right: LETHAL(us), WIN, TIE, LOSS, LETHAL(them)
    if len(vals) == 5:
        out["odds"] = dict(zip(("lethal_for", "win", "tie", "loss", "lethal_against"), vals))
    elif len(vals) == 3:
        out["odds"] = dict(zip(("win", "tie", "loss"), vals))
    return out


def build(rows):
    games, cur, last_turn = [], None, None
    for r in rows:
        p = parse(r)
        turn = p.get("turn")
        new_game = (turn is not None and last_turn is not None and turn < last_turn - 2) or \
                   (turn is not None and cur is None)
        if new_game:
            cur = {"start_t": p["t"], "turns": {}, "samples": 0}
            games.append(cur)
        if cur is None:
            continue
        cur["samples"] += 1
        cur["end_t"] = p["t"]
        if turn is not None:
            last_turn = turn
            row = cur["turns"].setdefault(turn, {"turn": turn, "t_first": p["t"]})
            for k in ("health", "armor"):
                if k in p:
                    row[k] = p[k]
            if "odds" in p and p.get("combat_label") == "Previous Combat":
                # odds shown during turn N's shop describe the combat at the end of turn N-1
                cur["turns"].setdefault(turn - 1, {"turn": turn - 1})["odds"] = p["odds"]
            if "odds" in p and p.get("combat_label") == "Final Combat":
                cur["final_odds"] = p["odds"]
            if "mmr_seen" in p:
                cur.setdefault("mmr_start", p["mmr_seen"][-1])
        if "placement" in p:
            cur["placement"] = p["placement"]
        if "rating_delta" in p:
            cur["rating_after"], cur["rating_delta"] = p["rating_after"], p["rating_delta"]

    for g in games:
        turns = [g["turns"][k] for k in sorted(g["turns"])]
        g["turns"] = turns
        luck, exp_wins, act_wins = 0.0, 0.0, 0.0
        for a, b in zip(turns, turns[1:]):
            if "odds" not in a:
                continue
            o = a["odds"]
            expected = (o["win"] + 0.5 * o["tie"]) / 100
            ha = (a.get("health") or 0) + (a.get("armor") or 0)
            hb = (b.get("health") or 0) + (b.get("armor") or 0)
            if a.get("health") is not None and b.get("health") is not None:
                actual = 0.0 if hb < ha else 1.0 if o["win"] >= o["loss"] else 0.5
                a["result_from_health"] = actual
                a["luck"] = round(actual - expected, 2)
                luck += actual - expected
                exp_wins += expected
                act_wins += actual
        g["max_turn"] = turns[-1]["turn"] if turns else None
        g["expected_combat_wins"] = round(exp_wins, 2)
        g["actual_combat_wins"] = round(act_wins, 2)
        g["luck_total"] = round(luck, 2)
    return [g for g in games if g["samples"] >= 5]


def write(games, out: Path):
    out.parent.mkdir(parents=True, exist_ok=True)
    out.with_suffix(".json").write_text(json.dumps(games, indent=1))
    L = ["# Game timeline (from video OCR)", "",
         "| # | start | turns | place | rating Δ | sim-expected combat wins | actual | luck |",
         "|---|---|---|---|---|---|---|---|"]
    for i, g in enumerate(games, 1):
        mm = f"{int(g['start_t'] // 60)}:{int(g['start_t'] % 60):02d}"
        L.append(f"| {i} | {mm} | {g['max_turn']} | {g.get('placement', '?')} | {g.get('rating_delta', '?')} | "
                 f"{g['expected_combat_wins']} | {g['actual_combat_wins']} | {g['luck_total']:+} |")
    for i, g in enumerate(games, 1):
        L += ["", f"## Game {i}", "", "| turn | health | armor | win% | tie% | loss% | result | luck |",
              "|---|---|---|---|---|---|---|---|"]
        for t in g["turns"]:
            o = t.get("odds", {})
            L.append(f"| {t['turn']} | {t.get('health', '')} | {t.get('armor', '')} | {o.get('win', '')} | "
                     f"{o.get('tie', '')} | {o.get('loss', '')} | {t.get('result_from_health', '')} | {t.get('luck', '')} |")
    out.with_suffix(".md").write_text("\n".join(L) + "\n")


def main(argv):
    out = Path("data/hsbg/recordings/timeline")
    if "--out" in argv:
        i = argv.index("--out")
        out = Path(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
    games = build(load(argv))
    write(games, out)
    print(f"{len(games)} games -> {out}.json / .md")
    for i, g in enumerate(games, 1):
        print(f"  game {i}: turns {g['max_turn']}, place {g.get('placement')}, Δ {g.get('rating_delta')}, "
              f"luck {g['luck_total']:+}")


if __name__ == "__main__":
    main(sys.argv[1:])
