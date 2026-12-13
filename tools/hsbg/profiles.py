#!/usr/bin/env python3
"""Build a profile for every Battlegrounds card in the current Solos pool.

  python3 tools/hsbg/profiles.py [raw_day]

Reads data/hsbg/raw/<day>/ (cards + Firestone card stats) and data/hsbg/processed/minions.csv
(lift numbers from analyze.py; run that first). Writes data/hsbg/profiles/:
  cards.json   one record per card: categories, parsed numbers, ranks, labels
  cards.csv    the same, flat
  CARDS.md     a readable profile per card, grouped by tier

Categories (a card can sit in several):
  tier, tribe(s), keywords (Taunt, Divine Shield, Reborn, Windfury, Venomous, Resilient, Magnetic...)
  trigger: battlecry, deathrattle, rally, avenge, end_of_turn, start_of_turn, start_of_combat,
           on_sell, on_buy, on_play_tribe, on_spell, aura, mission, choose_one
  effect families, each with a parsed size where the text gives one:
    economy.gold        gold gained; frequency (per_turn / per_trigger / once / on_sell)
    economy.cards       cards generated (discover / get a random / tavern spells / blood gems)
    economy.shop        refresh, freeze, discounts, shop buffs
    spawn               summons tokens; count and stats
    scale.permanent     lasting stat gains (blood gems, "permanently", tavern-wide buffs)
    scale.combat        stat gains that only last a combat
    scale.self / team / tribe / adjacent / random   who the buff hits
    damage              direct damage, destroy, venomous, cleave
    deity               feeds an Aberration Deity
Ranks use Firestone "lift" (placement vs other minions of the same tier played the same turn).
Standard library only.
"""
from __future__ import annotations

import csv
import gzip
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "hsbg" / "raw"
PROC = ROOT / "data" / "hsbg" / "processed"
OUT = ROOT / "data" / "hsbg" / "profiles"

KEYWORDS = {
    "TAUNT": "Taunt", "DIVINE_SHIELD": "Divine Shield", "REBORN": "Reborn", "WINDFURY": "Windfury",
    "VENOMOUS": "Venomous", "KEYWORD_RESILIENT": "Resilient", "MAGNETIC": "Magnetic",
    "STEALTH": "Stealth", "CLEAVE": "Cleave", "POISONOUS": "Poisonous",
}
TRIGGERS = [
    ("battlecry", r"battlecry"), ("deathrattle", r"deathrattle"), ("rally", r"\brally\b"),
    ("avenge", r"avenge"), ("end_of_turn", r"end of (your )?turn"), ("start_of_turn", r"start of (your|each) turn"),
    ("start_of_combat", r"start of combat"), ("on_sell", r"(when you sell|after you sell|sell this)"),
    ("on_buy", r"(after you buy|when you buy)"), ("on_spell", r"(after you cast|tavern spell)"),
    ("on_play_tribe", r"(after you play|after you summon|whenever you summon|whenever you play)"),
    ("aura", r"(your other .{0,30}have|adjacent minions have)"), ("mission", r"mission"),
    ("choose_one", r"choose one"), ("spellcraft", r"spellcraft"),
]
TRIBE_WORDS = ["Beast", "Demon", "Dragon", "Elemental", "Mech", "Murloc", "Naga", "Pirate",
               "Quilboar", "Undead", "Aberration"]


def clean(t: str | None) -> str:
    t = re.sub(r"<[^>]+>", "", t or "").replace("[x]", "").replace("$", "")
    return re.sub(r"\s+", " ", t.replace("\n", " ")).strip()


def parse_effects(text: str) -> dict:
    t = text.lower()
    e: dict = {}
    # ---- economy: gold
    g = re.findall(r"(?:gain|get|give you|refresh) (\d+) (?:extra )?gold", t)
    if g or re.search(r"\bgold\b", t):
        freq = ("per_turn" if re.search(r"(start of your turn|end of your turn|each turn|next turn)", t)
                else "on_sell" if "sell" in t else "per_trigger" if re.search(r"(after|whenever|avenge|rally)", t)
                else "once")
        e["economy.gold"] = {"amount": int(g[0]) if g else None, "freq": freq}
    # ---- economy: cards
    if re.search(r"(discover|get a random|get an? |get \d+|add .* to your hand|tavern spell|blood gem)", t):
        n = re.findall(r"get (\d+)", t)
        e["economy.cards"] = {"count": int(n[0]) if n else 1,
                              "kind": ("blood_gem" if "blood gem" in t else "spell" if "spell" in t
                                       else "discover" if "discover" in t else "minion")}
    if re.search(r"(refresh|freeze|costs? \(?\d|cost less|tavern's minions|minions in the tavern|shop)", t):
        e["economy.shop"] = True
    # ---- spawn
    m = re.search(r"summon (a|an|one|two|three|\d+)?\s*(\d+)/(\d+)", t)
    if "summon" in t:
        word = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3}
        cnt = (m.group(1) if m else None)
        cnt = word.get(cnt, int(cnt) if cnt and cnt.isdigit() else 1)
        e["spawn"] = {"count": cnt, "stats": f"{m.group(2)}/{m.group(3)}" if m else None}
    # ---- scaling
    buffs = re.findall(r"\+(\d+)/\+(\d+)", t) + [(a, "0") for a in re.findall(r"\+(\d+) attack", t)] \
        + [("0", h) for h in re.findall(r"\+(\d+) health", t)]
    if buffs:
        size = max(int(a) + int(h) for a, h in buffs)
        permanent = bool(re.search(r"(permanently|blood gem|in the tavern|for the rest of the game|"
                                    r"this game|your (?:minions|\w+s) (?:have|get) \+)", t)) or \
            not re.search(r"(this combat|in combat|until next turn|start of combat|whenever|avenge|rally)", t)
        who = ("team" if re.search(r"your (other )?minions|all your|friendly minions", t)
               else "tribe" if re.search(r"your (other )?(" + "|".join(w.lower() for w in TRIBE_WORDS) + ")s?", t)
               else "adjacent" if "adjacent" in t else "random" if "random" in t
               else "self" if re.search(r"(this|gain) \+", t) else "target")
        e["scale.permanent" if permanent else "scale.combat"] = {"size": size, "who": who}
    if "blood gem" in t:
        e["scale.blood_gem"] = True
    # ---- damage
    if re.search(r"(deal \d+ damage|destroy|venomous|cleave)", t):
        d = re.findall(r"deal (\d+) damage", t)
        e["damage"] = {"amount": int(d[0]) if d else None}
    if "deity" in t:
        e["deity"] = True
    return e


def value_tags(effects: dict) -> list[str]:
    tags = []
    if "economy.gold" in effects or "economy.cards" in effects or "economy.shop" in effects:
        tags.append("value_generation")
    if "scale.permanent" in effects or "scale.blood_gem" in effects:
        tags.append("permanent_scaling")
    if "scale.combat" in effects:
        tags.append("combat_scaling")
    if "spawn" in effects:
        tags.append("spawning")
    if "damage" in effects:
        tags.append("removal")
    if "deity" in effects:
        tags.append("deity")
    return tags or ["stats_only"]


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def main(day_name: str | None = None):
    days = sorted(p for p in RAW.iterdir() if p.is_dir())
    day = RAW / day_name if day_name else days[-1]
    cards = json.load(gzip.open(day / "cards_bg.json.gz", "rt"))
    lift = {r["id"]: r for r in csv.DictReader((PROC / "minions.csv").open())}
    cstats = {x["cardId"]: x for x in json.load(gzip.open(day / "card-stats_mmr100.json.gz", "rt"))["cardStats"]}

    pool = [c for c in cards if (c.get("isBattlegroundsPoolMinion") or c.get("isBattlegroundsPoolSpell"))
            and not c.get("isBattlegroundsDuosExclusive")]
    recs = []
    for c in pool:
        text = clean(c.get("text"))
        low = text.lower()
        mech = c.get("mechanics", [])
        kw = sorted({KEYWORDS[m] for m in mech if m in KEYWORDS} |
                    {v for k, v in KEYWORDS.items() if re.search(r"\b" + v.lower() + r"\b", low)
                     and v in ("Taunt", "Divine Shield", "Reborn", "Windfury", "Venomous", "Resilient", "Magnetic", "Cleave")})
        trig = [n for n, p in TRIGGERS if re.search(p, low)]
        eff = parse_effects(text)
        L = lift.get(c["id"], {})
        cs = cstats.get(c["id"], {})
        t1 = next((t for t in cs.get("turnStats", []) if t["turn"] == 1), None)
        recs.append({
            "id": c["id"], "name": c["name"],
            "kind": "minion" if c.get("type") == "MINION" else "spell",
            "tier": c.get("techLevel"), "cost": c.get("cost"),
            "attack": c.get("attack"), "health": c.get("health"),
            "tribes": c.get("races", []) or (["NEUTRAL"] if c.get("type") == "MINION" else []),
            "keywords": kw, "triggers": trig, "effects": eff, "tags": value_tags(eff),
            "played": cs.get("totalPlayed"), "avg_place": num(cs.get("averagePlacement")),
            "lift": num(L.get("lift")), "lift_early": num(L.get("lift_early")),
            "lift_late": num(L.get("lift_late")), "curve": L.get("curve") or "",
            "t1_played": t1["totalPlayed"] if t1 else None,
            "t1_avg_place": num(t1["averagePlacement"]) if t1 else None,
            "text": text,
        })

    # ---- ranks and labels
    by_tier = defaultdict(list)
    for r in recs:
        if r["kind"] == "minion":
            by_tier[r["tier"]].append(r)
    for tier, rs in by_tier.items():
        ranked = sorted([r for r in rs if r["lift"] is not None and (r["played"] or 0) >= 500],
                        key=lambda r: -r["lift"])
        for i, r in enumerate(ranked, 1):
            r["rank_in_tier"] = f"{i}/{len(ranked)}"
        for tag in ("value_generation", "permanent_scaling", "combat_scaling", "spawning", "removal", "deity"):
            sub = [r for r in ranked if tag in r["tags"]]
            for i, r in enumerate(sub[:3], 1):
                r.setdefault("labels", []).append(f"#{i} {tag.replace('_', ' ')} in tier {tier}")
        for key, label in (("lift_early", "best early-game (turns 1-5)"), ("lift_late", "best late-game (turn 10+)")):
            sub = sorted([r for r in ranked if r[key] is not None], key=lambda r: -r[key])
            for i, r in enumerate(sub[:3], 1):
                r.setdefault("labels", []).append(f"#{i} {label} in tier {tier}")
        if ranked:
            ranked[-1].setdefault("labels", []).append(f"weakest by data in tier {tier}")
    t1 = sorted([r for r in recs if r["tier"] == 1 and r["kind"] == "minion" and (r["t1_played"] or 0) >= 300],
                key=lambda r: r["t1_avg_place"])
    for i, r in enumerate(t1[:3], 1):
        r.setdefault("labels", []).append(f"#{i} turn-1 buy (avg place {r['t1_avg_place']:.2f})")
    for r in recs:
        if r["curve"] == "trap":
            r.setdefault("labels", []).append("trap: below same-tier alternatives at every stage")
        r.setdefault("labels", [])
        r.setdefault("rank_in_tier", "")

    OUT.mkdir(parents=True, exist_ok=True)
    recs.sort(key=lambda r: (r["kind"], r["tier"] or 0, -(r["lift"] or -9)))
    (OUT / "cards.json").write_text(json.dumps({"source_day": day.name, "cards": recs}, indent=1))
    flat = []
    for r in recs:
        f = {k: v for k, v in r.items() if k not in ("effects",)}
        for k in ("tribes", "keywords", "triggers", "tags", "labels"):
            f[k] = "/".join(r[k])
        f["effects"] = json.dumps(r["effects"])
        flat.append(f)
    with (OUT / "cards.csv").open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(flat[0].keys()))
        w.writeheader()
        w.writerows(flat)
    write_md(recs, day.name)
    print(f"profiled {len(recs)} cards -> {OUT.relative_to(ROOT)}/cards.json, cards.csv, CARDS.md")


def fmt_eff(e: dict) -> str:
    parts = []
    for k, v in e.items():
        if v is True:
            parts.append(k)
        else:
            parts.append(k + "(" + ", ".join(f"{a}={b}" for a, b in v.items() if b is not None) + ")")
    return "; ".join(parts) or "-"


def write_md(recs, day):
    L = [f"# Battlegrounds card profiles (Solos pool, data {day})", "",
         "Generated by `tools/hsbg/profiles.py`. Lift = placement gained vs other minions of the same tier "
         "played on the same turn (Firestone, all MMRs; + is better). Effects are parsed from card text, "
         "so check odd ones against the text.", ""]
    for kind in ("minion", "spell"):
        L.append(f"## {'Minions' if kind == 'minion' else 'Tavern spells'}")
        tiers = sorted({r["tier"] for r in recs if r["kind"] == kind and r["tier"]})
        for t in tiers:
            L += ["", f"### Tier {t}", ""]
            for r in [r for r in recs if r["kind"] == kind and r["tier"] == t]:
                stats = f"{r['attack']}/{r['health']}" if kind == "minion" else f"cost {r['cost']}"
                lift = f"{r['lift']:+.2f}" if r["lift"] is not None else "n/a"
                L.append(f"**{r['name']}** ({stats}, {'/'.join(r['tribes']) or '-'}) — lift {lift}"
                         + (f", rank {r['rank_in_tier']}" if r["rank_in_tier"] else "")
                         + (f", curve: {r['curve']}" if r["curve"] else ""))
                L.append(f"- {r['text']}")
                L.append(f"- keywords: {', '.join(r['keywords']) or '-'} · triggers: {', '.join(r['triggers']) or '-'}"
                         f" · roles: {', '.join(r['tags'])}")
                L.append(f"- effects: {fmt_eff(r['effects'])}")
                if r["labels"]:
                    L.append(f"- **{'; '.join(r['labels'])}**")
                L.append("")
    (OUT / "CARDS.md").write_text("\n".join(L))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
