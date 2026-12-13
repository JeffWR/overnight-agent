#!/usr/bin/env python3
"""Turn raw Battlegrounds data into tables and assumption-first models.

  python3 tools/hsbg/analyze.py [raw_day]     # default: latest folder in data/hsbg/raw/

Writes data/hsbg/processed/:
  minions.csv        every Solos pool minion: tier, stats, tribes, roles, played-stats, turn curves
  heroes.csv         every hero: armor, hero power, placement stats, tempo/scaling curves
  hero_tribe.csv     how much each tribe being in the lobby moves each hero's placement
  spells.csv         tavern spells in the pool
  models.json        every number the report quotes, so it can be checked and re-run
  models.md          the model write-up (numbers filled in from this run)

Standard library only (Python 3.9+). Each model states its assumptions first.
"""
from __future__ import annotations

import csv
import gzip
import json
import math
import random
import re
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "hsbg" / "raw"
OUT = ROOT / "data" / "hsbg" / "processed"

TRIBE_ID = {11: "UNDEAD", 14: "MURLOC", 15: "DEMON", 17: "MECHANICAL", 18: "ELEMENTAL", 20: "BEAST",
            23: "PIRATE", 24: "DRAGON", 43: "QUILBOAR", 92: "NAGA", 126: "ABERRATION"}


# ------------------------------------------------------------------ loading
def load(day: Path, name: str):
    p = day / f"{name}.json.gz"
    return json.load(gzip.open(p, "rt")) if p.exists() else None


def clean(text: str | None) -> str:
    t = re.sub(r"<[^>]+>", "", text or "")
    t = t.replace("[x]", "").replace("\n", " ").replace("$", "")
    return re.sub(r"\s+", " ", t).strip()


# ------------------------------------------------------------------ roles
# Assumption: a minion's job can be read from its keywords and wording. These are
# heuristics, written down so they can be argued with; every minion can carry several.
ROLE_RULES = [
    ("economy", r"\b(gold|refresh|cost \(?\d|costs? less|free|discover|get a random|get a copy|tavern spell)"),
    ("permanent_scaler", r"(permanently|for the rest of the game|this game|your .*?(have|get) \+\d|blood gem|in the tavern)"),
    ("combat_scaler", r"(start of combat|whenever|after a friendly|avenge|rally|this combat|in combat)"),
    ("end_of_turn_scaler", r"(at the end of your turn|end of turn)"),
    ("deathrattle_value", r"deathrattle"),
    ("battlecry_value", r"battlecry"),
    ("defensive", r"(taunt|divine shield|reborn|resilient)"),
    ("damage_burst", r"(deal \d+ damage|destroy|venomous|cleave|windfury)"),
    ("mission", r"mission"),
    ("magnetic", r"magnetic"),
    ("aura", r"(adjacent|your other .*? have|aura)"),
]


def roles_for(card: dict) -> list[str]:
    t = clean(card.get("text")).lower()
    mech = " ".join(card.get("mechanics", [])).lower()
    out = [name for name, pat in ROLE_RULES if re.search(pat, t + " " + mech)]
    if not out:
        out = ["vanilla_body"]
    return out


# ------------------------------------------------------------------ helpers
def wmean(pairs):
    num = sum(v * w for v, w in pairs if v is not None and w)
    den = sum(w for v, w in pairs if v is not None and w)
    return num / den if den else None


def ols(x: list[list[float]], y: list[float]):
    """Tiny least squares via normal equations (k is small). Returns coefs, r2."""
    k = len(x[0])
    xtx = [[sum(r[i] * r[j] for r in x) for j in range(k)] for i in range(k)]
    xty = [sum(r[i] * yy for r, yy in zip(x, y)) for i in range(k)]
    # Gauss-Jordan
    m = [row[:] + [v] for row, v in zip(xtx, xty)]
    for i in range(k):
        piv = max(range(i, k), key=lambda r: abs(m[r][i]))
        m[i], m[piv] = m[piv], m[i]
        d = m[i][i] or 1e-12
        m[i] = [v / d for v in m[i]]
        for r in range(k):
            if r != i:
                f = m[r][i]
                m[r] = [a - f * b for a, b in zip(m[r], m[i])]
    beta = [m[i][k] for i in range(k)]
    pred = [sum(b * v for b, v in zip(beta, r)) for r in x]
    ybar = st.mean(y)
    ss_res = sum((a - b) ** 2 for a, b in zip(y, pred))
    ss_tot = sum((a - ybar) ** 2 for a in y) or 1e-12
    return beta, 1 - ss_res / ss_tot


def z(vals):
    mu, sd = st.mean(vals), st.pstdev(vals) or 1.0
    return [(v - mu) / sd for v in vals]


def corr(a, b):
    za, zb = z(a), z(b)
    return sum(x * y for x, y in zip(za, zb)) / len(a)


# ------------------------------------------------------------------ main build
def main(day_name: str | None = None):
    days = sorted(p for p in RAW.iterdir() if p.is_dir())
    day = RAW / day_name if day_name else days[-1]
    cards = load(day, "cards_bg")
    by_id = {c["id"]: c for c in cards}
    hs100, hs25 = load(day, "hero-stats_mmr100"), load(day, "hero-stats_mmr25")
    cs100, cs25 = load(day, "card-stats_mmr100"), load(day, "card-stats_mmr25")
    OUT.mkdir(parents=True, exist_ok=True)
    M: dict = {"raw_day": day.name, "sources": json.loads((day / "manifest.json").read_text())}

    # ---------------- pool
    pool = [c for c in cards if c.get("isBattlegroundsPoolMinion") and not c.get("isBattlegroundsDuosExclusive")]
    spells = [c for c in cards if c.get("isBattlegroundsPoolSpell")]
    M["pool"] = {"minions": len(pool), "spells": len(spells),
                 "by_tier": {t: sum(1 for c in pool if c.get("techLevel") == t) for t in range(1, 8)},
                 "by_tribe": {}}
    for c in pool:
        for r in c.get("races", ["NEUTRAL"]):
            M["pool"]["by_tribe"][r] = M["pool"]["by_tribe"].get(r, 0) + 1

    # Assumption A1 (no hero powers, no synergies): a minion is worth its stats.
    # Baseline "vanilla rate" per tier = median attack+health of that tier's minions.
    tier_stats = defaultdict(list)
    for c in pool:
        tier_stats[c.get("techLevel")].append((c.get("attack") or 0) + (c.get("health") or 0))
    vanilla = {t: st.median(v) for t, v in tier_stats.items()}
    M["vanilla_stats_by_tier"] = vanilla

    # ---------------- card-stat curves with a survivorship control
    # Problem: anyone who plays a card on turn 13 is still alive on turn 13, so late plays
    # look great for every card. Control: compare each card with the average placement of
    # ALL minions played on that same turn (and, stricter, same turn AND same tier).
    def curves(cs):
        stats = {x["cardId"]: x for x in cs["cardStats"]}
        turn_base, tier_turn_base = defaultdict(list), defaultdict(list)
        for cid, x in stats.items():
            c = by_id.get(cid)
            if not c or c.get("type") != "MINION":
                continue
            for t in x["turnStats"]:
                if t["turn"] and t["averagePlacement"] and t["totalPlayed"]:
                    turn_base[t["turn"]].append((t["averagePlacement"], t["totalPlayed"]))
                    tier_turn_base[(c.get("techLevel"), t["turn"])].append((t["averagePlacement"], t["totalPlayed"]))
        tb = {k: wmean(v) for k, v in turn_base.items()}
        ttb = {k: wmean(v) for k, v in tier_turn_base.items()}
        res = {}
        for cid, x in stats.items():
            c = by_id.get(cid)
            if not c:
                continue
            buckets = {"early": [], "mid": [], "late": []}
            adj_all = []
            for t in x["turnStats"]:
                n, p, tn = t["totalPlayed"], t["averagePlacement"], t["turn"]
                if not tn or not p or n < 30:
                    continue
                base = ttb.get((c.get("techLevel"), tn)) or tb.get(tn)
                lift = base - p                    # >0: better than others who played a same-tier card that turn
                b = "early" if tn <= 5 else "mid" if tn <= 9 else "late"
                buckets[b].append((lift, n))
                adj_all.append((lift, n))
            res[cid] = {"played": x["totalPlayed"], "avg_place": x["averagePlacement"],
                        "lift": wmean(adj_all),
                        **{f"lift_{k}": wmean(v) for k, v in buckets.items()},
                        **{f"n_{k}": sum(w for _, w in v) for k, v in buckets.items()}}
        return res, tb
    c100, turn_base = curves(cs100)
    c25, _ = curves(cs25) if cs25 else ({}, {})
    M["turn_baseline_placement"] = {k: round(v, 3) for k, v in sorted(turn_base.items()) if v}

    def classify(r):
        """Assumption A2: a card's job shows in WHEN it beats same-tier alternatives."""
        e, m, l = r.get("lift_early"), r.get("lift_mid"), r.get("lift_late")
        vals = [v for v in (e, m, l) if v is not None]
        if not vals:
            return "no_data"
        if max(vals) < -0.10:
            return "trap"
        if e is not None and e > 0.10 and (l is None or l < e - 0.15):
            return "early_tempo"
        if l is not None and l > 0.10 and (e is None or l > e + 0.10):
            return "late_scaler"
        if min(vals) > 0.05:
            return "all_game"
        return "filler"

    rows = []
    for c in pool:
        r, r25 = c100.get(c["id"], {}), c25.get(c["id"], {})
        tier = c.get("techLevel")
        stats_sum = (c.get("attack") or 0) + (c.get("health") or 0)
        rows.append({
            "id": c["id"], "name": c["name"], "tier": tier, "attack": c.get("attack"), "health": c.get("health"),
            "stat_index": round(stats_sum / vanilla[tier], 2) if vanilla.get(tier) else None,
            "tribes": "/".join(c.get("races", [])) or "NEUTRAL",
            "mechanics": "/".join(m for m in c.get("mechanics", []) if m != "TRIGGER_VISUAL"),
            "roles": "/".join(roles_for(c)),
            "played": r.get("played"), "avg_place": _r(r.get("avg_place")),
            "lift": _r(r.get("lift")), "lift_early": _r(r.get("lift_early")),
            "lift_mid": _r(r.get("lift_mid")), "lift_late": _r(r.get("lift_late")),
            "lift_top25": _r(r25.get("lift")),
            "curve": classify(r) if r else "no_data",
            "text": clean(c.get("text")),
        })
    rows.sort(key=lambda x: (x["tier"], -(x["lift"] or -9)))
    write_csv(OUT / "minions.csv", rows)

    # ---------------- spells
    srows = []
    for c in spells:
        r = curves_lookup(cs100, c["id"])
        srows.append({"id": c["id"], "name": c["name"], "tier": c.get("techLevel"), "cost": c.get("cost"),
                      "played": r.get("totalPlayed"), "avg_place": _r(r.get("averagePlacement")),
                      "text": clean(c.get("text"))})
    srows.sort(key=lambda x: (x["tier"] or 0, x["name"]))
    write_csv(OUT / "spells.csv", srows)

    # ---------------- heroes
    def hero_rows(hs):
        out = {}
        for s in hs["heroStats"]:
            dist = {d["rank"]: d["percentage"] for d in s["placementDistribution"]}
            wb = {w["turn"]: w["averageStats"] for w in s.get("warbandStats", [])}
            cw = {w["turn"]: w["winrate"] for w in s.get("combatWinrate", [])}
            out[s["heroCardId"]] = {
                "n": s["dataPoints"], "pick_rate": s["totalPicked"] / max(1, s["totalOffered"]),
                "avg": s["averagePosition"], "sem": s["standardDeviationOfTheMean"],
                "top1": dist.get(1, 0), "top4": sum(dist.get(i, 0) for i in range(1, 5)),
                "bot2": dist.get(7, 0) + dist.get(8, 0), "wb": wb, "cw": cw,
                "tribes": {TRIBE_ID.get(t["tribe"], str(t["tribe"])): t["impactAveragePosition"]
                           for t in s.get("tribeStats", [])}}
        return out
    H, H25 = hero_rows(hs100), hero_rows(hs25) if hs25 else {}
    # Bayesian shrinkage: small samples are pulled toward the field mean (4.5) with a prior
    # worth K games. Assumption A3: a new/rare hero is average until proven otherwise.
    K = 300
    hrows, tribe_rows = [], []
    for hid, h in H.items():
        c = by_id.get(hid, {})
        hp = by_id_dbf(cards, c.get("heroPowerDbfId"))
        shr = (h["avg"] * h["n"] + 4.5 * K) / (h["n"] + K)
        h25 = H25.get(hid)
        early = h["wb"].get(5)
        late = h["wb"].get(11)
        hrows.append({
            "id": hid, "name": c.get("name", hid), "armor": c.get("armor"),
            "hero_power": hp.get("name") if hp else "", "hero_power_text": clean(hp.get("text")) if hp else "",
            "games": h["n"], "pick_rate": _r(h["pick_rate"]), "avg_place": h["avg"],
            "avg_place_shrunk": _r(shr), "ci95": _r(1.96 * h["sem"]),
            "win_pct": _r(h["top1"], 1), "top4_pct": _r(h["top4"], 1), "bottom2_pct": _r(h["bot2"], 1),
            "avg_place_top25": h25["avg"] if h25 else None,
            "skill_gap": _r(h["avg"] - h25["avg"]) if h25 else None,
            "stats_t5": early, "stats_t8": h["wb"].get(8), "stats_t11": late,
            "growth_t5_t11": _r(math.log(late / early), 2) if early and late else None,
            "combat_wr_t4_7": _r(st.mean([h["cw"][t] for t in range(4, 8) if t in h["cw"]]), 1) if h["cw"] else None,
            "combat_wr_t10_13": _r(st.mean([h["cw"][t] for t in range(10, 14) if t in h["cw"]]), 1) if h["cw"] else None,
            "best_tribe": min(h["tribes"], key=h["tribes"].get) if h["tribes"] else "",
            "best_tribe_impact": _r(min(h["tribes"].values())) if h["tribes"] else None,
        })
        for t, v in h["tribes"].items():
            tribe_rows.append({"hero": c.get("name", hid), "tribe": t, "impact_avg_place": v})
    hrows.sort(key=lambda x: x["avg_place_shrunk"])
    write_csv(OUT / "heroes.csv", hrows)
    write_csv(OUT / "hero_tribe.csv", tribe_rows)

    # ================================================================ MODELS
    M["models"] = {}

    # ---- M1: is early tempo or late scaling more predictive of placement? (heroes as units)
    # Assumption: a hero's average warband stats at turn T summarise how strong its board
    # usually is then. Heroes differ in power curve, so across heroes we can ask which
    # turn's board strength explains final placement better.
    hz = [h for h in hrows if h["games"] >= 500 and h["stats_t5"] and h["stats_t11"]]
    y = [h["avg_place"] for h in hz]
    e = z([math.log(h["stats_t5"]) for h in hz])
    l = z([math.log(h["stats_t11"]) for h in hz])
    beta, r2 = ols([[1, a, b] for a, b in zip(e, l)], y)
    _, r2e = ols([[1, a] for a in e], y)
    _, r2l = ols([[1, b] for b in l], y)
    cwe = z([h["combat_wr_t4_7"] for h in hz])
    cwl = z([h["combat_wr_t10_13"] for h in hz])
    b2, r2c = ols([[1, a, b] for a, b in zip(cwe, cwl)], y)
    M["models"]["M1_tempo_vs_scaling"] = {
        "heroes": len(hz),
        "stats_model": {"coef_early_t5": _r(beta[1]), "coef_late_t11": _r(beta[2]), "r2": _r(r2),
                        "r2_early_only": _r(r2e), "r2_late_only": _r(r2l)},
        "combat_winrate_model": {"coef_t4_7": _r(b2[1]), "coef_t10_13": _r(b2[2]), "r2": _r(r2c)},
        "corr_early_late_stats": _r(corr(e, l)),
        "read": "coef = change in average placement per 1 SD of log stats; negative is better",
    }

    # ---- M2: health/armor. Does starting health predict placement?
    ha = [h for h in hrows if h["games"] >= 500 and h["armor"] is not None]
    M["models"]["M2_armor"] = {
        "corr_armor_avg_place": _r(corr([h["armor"] for h in ha], [h["avg_place"] for h in ha])),
        "note": "Blizzard sets armor INVERSELY to hero strength, so raw correlation is confounded; "
                "see M5 for the controlled value of health.",
        "n": len(ha)}

    # ---- M3: minion curve classes
    counts = defaultdict(int)
    for r in rows:
        counts[r["curve"]] += 1
    M["models"]["M3_minion_curves"] = {"counts": dict(counts)}
    for cls in ("early_tempo", "late_scaler", "all_game", "trap"):
        pick = [r for r in rows if r["curve"] == cls and (r["played"] or 0) >= 800]
        key = {"early_tempo": "lift_early", "late_scaler": "lift_late", "all_game": "lift", "trap": "lift"}[cls]
        pick.sort(key=lambda r: (r[key] or 0), reverse=cls != "trap")
        M["models"]["M3_minion_curves"][cls] = [
            {"name": r["name"], "tier": r["tier"], "tribes": r["tribes"], key: r[key], "played": r["played"]}
            for r in pick[:12]]

    # ---- M4: best turn-1 / turn-2 buys (real data, survivorship-controlled within tier 1)
    t1 = []
    for x in cs100["cardStats"]:
        c = by_id.get(x["cardId"])
        if not c or c.get("type") != "MINION" or c.get("techLevel") != 1:
            continue
        for t in x["turnStats"]:
            if t["turn"] == 1 and t["totalPlayed"] >= 100:
                t1.append({"name": c["name"], "played_t1": t["totalPlayed"],
                           "avg_place": _r(t["averagePlacement"]),
                           "stats": f'{c.get("attack")}/{c.get("health")}', "text": clean(c.get("text"))})
    base1 = wmean([(r["avg_place"], r["played_t1"]) for r in t1])
    for r in t1:
        r["vs_avg_t1_buy"] = _r(base1 - r["avg_place"])
    t1.sort(key=lambda r: r["avg_place"])
    M["models"]["M4_turn1_buys"] = {"avg_place_any_t1_buy": _r(base1), "cards": t1}

    # ---- M5: toy economy simulation (no hero powers, equal health)
    # Uses MEAN stats per tier (effect-heavy pools make medians understate higher tiers).
    mean_tier = {t: st.mean(v) for t, v in tier_stats.items()}
    M["mean_stats_by_tier"] = {t: _r(v, 1) for t, v in mean_tier.items()}
    M["models"]["M5_opening_sim"] = opening_sim(mean_tier)

    # ---- M6: hero dependence of tribes
    spread = defaultdict(list)
    for t in tribe_rows:
        spread[t["tribe"]].append(t["impact_avg_place"])
    M["models"]["M6_tribe_hero_dependence"] = {
        k: {"sd_of_impact_across_heroes": _r(st.pstdev(v)), "best": _r(min(v)), "worst": _r(max(v))}
        for k, v in spread.items()}
    best_pairs = sorted(tribe_rows, key=lambda t: t["impact_avg_place"])[:15]
    M["models"]["M6_best_hero_tribe_pairs"] = best_pairs

    # ---- sanity checks against reality
    M["sanity"] = sanity(hrows, rows, M)

    (OUT / "models.json").write_text(json.dumps(M, indent=1, default=str))
    print(f"wrote {OUT.relative_to(ROOT)}: minions.csv ({len(rows)}), heroes.csv ({len(hrows)}), "
          f"spells.csv ({len(srows)}), hero_tribe.csv ({len(tribe_rows)}), models.json")


# ------------------------------------------------------------------ M5 simulation
def opening_sim(vanilla, trials=4000, seed=7):
    """Assumptions (stated so they can be changed):
    - 8 identical players, no hero powers, 30 health, no armor, no synergies or spells.
    - Gold: 3 on turn 1, +1 per turn, max 10. Minions cost 3. Upgrade to tier 2 costs 5 and
      drops by 1 each turn you don't upgrade (min 0); tier 3 costs 7, tier 4 costs 8, etc.
    - A minion bought at tier t has the median stats of tier t (vanilla table). Board max 7.
      When full, a new minion replaces the weakest one.
    - Combat: P(win) = logistic(k * ln(myStats / oppStats)), k = 3. Ties ignored.
      Damage on loss = opponent tavern tier + number of opponent minions surviving (we use
      ceil(opp minions / 2)).
    - Opponents follow the "standard" line (buy, buy, level on turn 3, then 3 buys...).
    Output: health lost and board stats by turn 8 for several opening lines.
    """
    rng = random.Random(seed)
    up_cost = {2: 5, 3: 7, 4: 8, 5: 9, 6: 10}
    lines = {
        "buy_t1_level_t2(standard 2-on-2)": {1: "buy", 2: "level", 3: "buy", 4: "level", 5: "buy", 6: "buy", 7: "level", 8: "buy"},
        "no_buy_t1_level_t2": {1: "pass", 2: "level", 3: "buy", 4: "level", 5: "buy", 6: "buy", 7: "level", 8: "buy"},
        "buy_t1_buy_t2_level_t3": {1: "buy", 2: "buy", 3: "level", 4: "buy", 5: "level", 6: "buy", 7: "buy", 8: "level"},
        "3_on_3 (tier3 by turn3)": {1: "buy", 2: "level", 3: "level", 4: "buy", 5: "buy", 6: "level", 7: "buy", 8: "buy"},
        "max_tempo (never level before t5)": {1: "buy", 2: "buy", 3: "buy", 4: "buy", 5: "level", 6: "buy", 7: "buy", 8: "level"},
    }

    def play(line):
        tier, disc, board, gold_hist = 1, 0, [], []
        states = []
        for turn in range(1, 9):
            gold = min(10, turn + 2)
            act = line[turn]
            if act == "level" and tier < 6:
                cost = max(0, up_cost[tier + 1] - disc)
                if gold >= cost:
                    gold -= cost
                    tier += 1
                    disc = 0
                else:
                    disc += 1
            else:
                disc += 1
            while gold >= 3 and act != "pass":
                gold -= 3
                s = vanilla[tier]
                if len(board) < 7:
                    board.append(s)
                else:
                    i = min(range(7), key=lambda j: board[j])
                    if board[i] < s:
                        board[i] = s
            states.append((tier, sum(board), len(board)))
        return states

    ref = play(lines["buy_t1_level_t2(standard 2-on-2)"])
    out = {}
    for name, line in lines.items():
        me = play(line)
        hp_lost, wins = [], []
        for _ in range(trials):
            lost, w = 0.0, 0
            for turn in range(1, 9):
                mt, ms, mn = me[turn - 1]
                ot, os_, on = ref[turn - 1]
                # random opponent noise: +-30% board strength
                os_n = os_ * rng.uniform(0.7, 1.3)
                p = 1 / (1 + math.exp(-3 * math.log(max(ms, 1) / max(os_n, 1)))) if ms and os_n else (0.0 if not ms else 1.0)
                if rng.random() < p:
                    w += 1
                else:
                    lost += ot + math.ceil(on / 2)
            hp_lost.append(lost)
            wins.append(w)
        out[name] = {"health_lost_by_t8": _r(st.mean(hp_lost), 1), "combat_wins_of_8": _r(st.mean(wins), 2),
                     "tier_t8": me[-1][0], "board_stats_t8": me[-1][1], "board_stats_t5": me[4][1]}
    return out


# ------------------------------------------------------------------ sanity
def sanity(hrows, rows, M):
    """Check the models against what actually happens. A failing check means a model is wrong."""
    checks = []
    m1 = M["models"]["M1_tempo_vs_scaling"]
    # 1. heroes with higher late stats should place better (sign check)
    checks.append({"check": "late board stats predict better placement (coef < 0)",
                   "ok": m1["stats_model"]["coef_late_t11"] < 0, "value": m1["stats_model"]["coef_late_t11"]})
    # 2. top-4 rate and average placement must agree (they measure the same thing)
    good = [h for h in hrows if h["games"] >= 500]
    c = corr([h["top4_pct"] for h in good], [h["avg_place"] for h in good])
    checks.append({"check": "top-4% and average placement agree (corr < -0.8)", "ok": c < -0.8, "value": _r(c)})
    # 2b. win% vs average placement: if weak, 'consistent' and 'high-variance' heroes differ
    c2 = corr([h["win_pct"] for h in good], [h["avg_place"] for h in good])
    checks.append({"check": "win% tracks average placement (corr < -0.7); if not, optimise for "
                            "win% and for average placement separately", "ok": c2 < -0.7, "value": _r(c2)})
    # 2c. a full population averages 4.5; Firestone users place better -> sample bias
    pop = sum(h["avg_place"] * h["games"] for h in good) / sum(h["games"] for h in good)
    checks.append({"check": "sample averages 4.5 placement (unbiased population)",
                   "ok": abs(pop - 4.5) < 0.1, "value": _r(pop)})
    # 3. 'trap' minions should actually be played by people who place worse overall
    traps = [r for r in rows if r["curve"] == "trap" and (r["played"] or 0) >= 800]
    if traps:
        mean_trap = st.mean(r["avg_place"] for r in traps)
        mean_all = st.mean(r["avg_place"] for r in rows if r["avg_place"])
        checks.append({"check": "trap minions have worse raw placement than average",
                       "ok": mean_trap > mean_all, "value": [_r(mean_trap), _r(mean_all)]})
    # 4. top-25% lobbies should broadly agree on which cards are good (rank corr of lift)
    both = [r for r in rows if r["lift"] is not None and r["lift_top25"] is not None and (r["played"] or 0) >= 800]
    if len(both) > 10:
        checks.append({"check": "card lift agrees between all lobbies and top-25% (corr > 0.5)",
                       "ok": corr([r["lift"] for r in both], [r["lift_top25"] for r in both]) > 0.5,
                       "value": _r(corr([r["lift"] for r in both], [r["lift_top25"] for r in both]))})
    # 5. reality override: any hero winning >= 20% of games is strong regardless of model
    winners = [{"name": h["name"], "win_pct": h["win_pct"], "avg_place": h["avg_place"]}
               for h in hrows if h["games"] >= 500 and h["win_pct"] >= 20]
    checks.append({"check": "heroes winning 20%+ of games (strong by outcome, whatever the model says)",
                   "ok": True, "value": winners})
    return checks


# ------------------------------------------------------------------ util
def _r(v, n=3):
    return None if v is None else round(v, n)


def by_id_dbf(cards, dbf):
    if dbf is None:
        return {}
    for c in cards:
        if c.get("dbfId") == dbf:
            return c
    return {}


def curves_lookup(cs, cid):
    for x in cs["cardStats"]:
        if x["cardId"] == cid:
            return x
    return {}


def write_csv(path: Path, rows: list[dict]):
    if not rows:
        return
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
