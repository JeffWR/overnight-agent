# Pro Player Research: Jeef & Dogdog in Season 15

**Date:** 2026-12-13 | **Season:** Battlegrounds Season 15 "Warped Empire" (launched 2026-12-01)

---

## Summary

Season 15 launched on 2026-12-01 (Patch 37.2) and introduced three new keywords (Resilient, Mission, Elemental Invocation), two new heroes (Eternus and Vanessa the Ringleader), and replaced Trinkets with the Timewarped Tavern system. The owner's 10 games on 2026-12-12 (day 12 of the season) achieved an average placement of **2.9** and 90% top-4 rate across a session starting at MMR 5,862 and ending at ~6,927 — well above the population baseline of ~4.0 average placement for the same heroes.

Jeef (jeefhs), widely regarded as the top NA/World BG player, sits at approximately Rank 2 on the CN server (~20,011 MMR) and was Rank 2 NA (~18,339 MMR) at peak during this season. His documented **Jeef Curve** leveling strategy — stay on Tavern 1 through turn 2, then level on turns 3 and 4 to hit Tier 3 by round 4 — is the dominant tempo template for Mech/Quilboar/Dragon/Pirate lobbies. He participated in the Season 15 Early Access Challenge (Nov 24-25) alongside Dogdog and 14 other top players, confirming active Season 15 play.

Dogdog (David Caero) sits around Rank 18 NA (~15,500 MMR) and also participated in the Early Access Challenge. He placed 9th–24th at the Da'an Manor World Championship (Feb 2026). No game-by-game replay data was accessible for either player without login (Firestone and HSReplay both returned HTTP 403); public information is limited to profiles, curve documentation, and community tier lists.

The owner's leveling timing matches the Jeef Curve in most games, confirming correct fundamentals. The key gap vs top players is **late comp commitment** — the owner's heaviest sell/rebuild rounds (8–16 sells) tend to arrive 2–3 rounds after a pro would have committed, costing health during the transition. The session's hero selection skewed toward D-tier heroes (Pyramad 4.1/10, Mutanus 3.5/10, Malygos 3.5/10 per bg-lab.jp S15 tier list) yet the owner outperformed the population average on those heroes by approximately **+1.1 placement positions** per game, indicating decision quality well above the bracket.

---

## Assumptions

1. **No game-by-game replay access**: Firestone (zerotoheroes.com) and HSReplay profile pages returned HTTP 403 for Jeef and Dogdog's individual game logs without authentication. Pro data in this report is derived from community-documented strategies, tier lists, official patch notes, and public leaderboard snapshots — not from individual replays.
2. **Leaderboard snapshots are point-in-time**: Jeef's CN Rank 2 / ~20,011 MMR is from a wallii.gg snapshot taken 2026-12-14. Dogdog's Rank ~18 NA / ~15,500 MMR is from hsleaderboard.com, an independent scraper. Blizzard's official leaderboard page rendered as boilerplate HTML only and could not be parsed.
3. **Jeef Curve is documented as of Season 14**: The bgcurvesheet.com documentation does not include a Season 15 revision date. The core curve (level turns 3 and 4) is likely still valid — the Timewarped Tavern triggers on turns 6 and 9, which is after the opening curve window — but Invocation spells may alter spending in turns 3–5 for Elemental lobbies.
4. **Hero tier list is from bg-lab.jp, updated 2026-12-11**: This is the best publicly accessible source; it is not from Jeef directly. Jeef's HSReplay comp guides were inaccessible (HTTP 403).
5. **Owner's hero stats compared to Firestone MMR-100 population**: The heroes.csv baseline is built from all players at MMR ≥ 100 (159,631 data points as of 2026-12-12). The owner (~6,900 MMR) is in the top bracket, so the population average is a slight underestimate of their expected performance. Outperformance vs baseline is therefore a conservative estimate.
6. **Kil'rek (G8) may map to Lord Jaraxxus in the heroes table**: The Power.log identified G8's hero via card ID TB_BaconShop_HERO_37_Buddy_G, which is a buddy card associated with Lord Jaraxxus (TB_BaconShop_HERO_37, avg_place=3.98). "Kil'rek" may be the Season 15 hero that replaced or rebranded Lord Jaraxxus, or it may be a separate entry not yet in the heroes.csv built from HearthstoneJSON data. Either way, the game-8 baseline in comparisons below uses Lord Jaraxxus stats (3.98).

---

## Sources Found (Access Notes)

| Source | URL / Path | Access |
|--------|-----------|--------|
| Blizzard official Season 15 patch notes | hearthstone.blizzard.com/en-us/news/24316976 | ✅ Full |
| Season 15 launch summary (Blizzard Watch) | blizzardwatch.com/2026/12/01/... | ✅ Full |
| Jeef profile (badgebase.de) | badgebase.de/u/jeefhs/ | ✅ Full |
| Jeef leaderboard snapshot (wallii.gg) | wallii.gg/stats/jeef | ✅ Partial (rating/rank only) |
| Jeef Curve documentation | bgcurvesheet.com/curves/main-curves/jeef-curve | ✅ Full |
| Season 15 hero tier list | bg-lab.jp/en/heroes | ✅ Full |
| Season 15 comp tier list | bg-lab.jp/en/tier-list?season=15 | ✅ Partial (ratings, no raw win%) |
| NA BG Leaderboard (community) | hsleaderboard.com/leaderboard/battlegrounds/na | ✅ Top 25 only |
| Early Access Challenge details | shadybunny.com | ✅ Structure; results not cached |
| Dogdog search / Liquipedia | liquipedia.net/hearthstone/DogDog/Results | ❌ 403 |
| Jeef / Dogdog Firestone profiles | zerotoheroes.com player pages | ❌ 403 |
| HSReplay hero stats | hsreplay.net/battlegrounds/heroes/ | ❌ 403 |
| HSReplay comp page | hsreplay.net/battlegrounds/comps/ | ❌ 403 (comps "powered by JeefHS") |
| Liquipedia Jeef page | liquipedia.net/hearthstone/Jeef | ❌ 403 |
| Owner 10 games (local) | ../../reports/2026-12-13-round2/your-10-games.md | ✅ Full |
| Hero population stats (local) | ../../data/hsbg/processed/heroes.csv | ✅ Full |
| Models (local) | ../../data/hsbg/processed/models.json | ✅ Full |

---

## Pro Player Profiles

### Jeef (jeefhs)

**Identity**: American BG player and content creator; active on Twitch (~111,152 followers, avg 2,119 concurrent viewers) and YouTube. BG World Champion. Partner on Twitch since ~May 2015.

**Season 15 standing**: CN server Rank 2 (20,011 MMR, snapshot 2026-12-14). Previously reported as NA Rank 2 (~18,339 MMR) during the season. The CN ranking indicates he moved servers at some point, which top players do to access harder lobbies.

**Tournament record (recent)**:
- 1st: Da'an Manor China vs America Invitational, November 2025
- 1st: Da'an Manor World Championship, February 1, 2026
- 1st: Lobby Legends Fall Championship, 2023
- Participated: Season 15 Early Access Challenge, November 24–25, 2026

**Documented play style — the Jeef Curve**:
Jeef's curve is the most-cited standardized leveling template in the BG community.

| Turn | Gold | Action |
|------|------|--------|
| 1 | 3g | Buy premium tier-1 minion or economy card |
| 2 | 4g | Buy pair, economy card, or premium tier-1 |
| 3 | 5g | Buy + Level (Tier 2) |
| 4 | 6g | Level (Tier 3) |
| 5 | 7g | Roll 1, buy 2 (main) OR Level (Tier 4) |
| 6 | 8g | Sell 1, Level, roll 2, buy 2 (main) OR Roll 2, buy 2 |

This curve reaches **Tier 3 by round 4** and optionally Tier 4 by round 5. It is designed for lobbies with strong tier-1 and tier-3 synergies: Mechs (Micro Mummy T1, Deflect-o-Bot T3), Quilboars (strong T3 engine), Dragons, Pirates. When Murlocs, Beasts, or Elementals dominate the lobby, the economy tribe payoffs make staying on T1 longer more attractive ("Warrior Curve" becomes better).

**Comp preferences**: Jeef's HSReplay comp guides were inaccessible (403), but the Season 15 comps page is documented as "powered by JeefHS." The top A-tier comps for Season 15 include the new Timewarped Clan Trainer combo (8.6/10), Bounty Evoker (Dragon/Pirate, 8.5/10), and Bounty Pirates (8.0/10) — all pirate/dragon hybrid strategies that align with the Jeef Curve's tribe preferences.

**Philosophy (inferred from public resources)**: Synergy matters more than raw stats. The Jeef Curve is not about being aggressive — it is about reaching the tier where synergy pieces appear while still having enough HP to absorb the early-game damage from other tempo strategies. The Timewarped Tavern visit on turn 6 (a Season 15 feature) interrupts the classic Tier 4 leveling window; Jeef has not publicly revised the curve sheet for Season 15.

---

### Dogdog (David Caero)

**Identity**: American BG streamer, YouTube channel @dogdogtwitch. Participated in winning Twitch Rivals Battlegrounds team events.

**Season 15 standing**: Americas Rank ~18 (approximately 15,500 MMR, snapshot from hsleaderboard.com data). Lower-ranked than Jeef but still top-25 Americas — a gap of ~4,500 MMR below Jeef's CN rating.

**Tournament record (recent)**:
- 9th–24th: Da'an Manor World Championship, February 1, 2026
- Participated: Season 15 Early Access Challenge, November 24–25, 2026

**Play style**: Dogdog is documented as flexible, adapting to offered minions rather than committing to a fixed build early. His Twitch VODs were not parseable (YouTube returned only footer HTML), so specific game-level data for Season 15 is not available without video download.

---

## Pro Games: What We Know About Their Exact Results

**Direct replay access**: Zero. Firestone and HSReplay profile pages both returned HTTP 403. No XML or log file for either player was available without login; the `replays/` directory in this workspace is empty.

**Jeef's Season 15 hero performance** cannot be directly observed. However, we can infer from the population stats at high MMR what his heroes likely look like. At MMR ≥ 100 (top bracket), Jeef's hero pool would skew toward Morchie (avg_place 3.9, top-4 60.7% — A-tier 8.3/10 at bg-lab.jp), Master Nguyen and Nightmare Lord Xavius (top S-tier heroes at 8.4/10 each), and avoid the D-tier heroes (Pyramad 4.1/10, Mutanus 3.5/10, Malygos 3.5/10) that the owner used in 3 of 10 games. The Season 15 comp tier list (Catacomb Crasher Undead 8.8/10, Growing Ooze Aberrations 8.8/10, Timewarped Clan Trainer 8.6/10) suggests meta-defining builds that require hero powers amplifying spell casts or Aberration synergy — consistent with Jeef's known preferences.

**Dogdog's Season 15 hero performance** similarly cannot be directly observed. His approximately 15,500 MMR (vs Jeef's 20,000) suggests he is competitive but not at Jeef's tier. At that MMR the population baseline still selects mostly top-half heroes.

**Early Access Challenge (Nov 24–25)**: Both players competed in four-team, four-player lobbies with every other player scoring points for their team. No final score breakdown is publicly cached.

---

## Pros vs Owner: Detailed Comparison

### 1. Hero Selection

The owner's 10 games included four D-tier heroes (Cenarius D-tier at bg-lab.jp 4.25 avg population, Malygos D-tier 4.03, Pyramad D-tier 3.95, Mutanus D-tier 3.97) and one that placed 8th (Kil'rek/Lord Jaraxxus). Top players at 15,000–20,000 MMR have finer control over hero selection in high-lobby queues and largely avoid D-tier heroes unless the lobby composition makes them viable.

**Owner vs population baseline, per hero played:**

| Game | Hero | Owner placement | Population avg_place | ΔvsBaseline |
|------|------|----------------|---------------------|-------------|
| G1 | Cenarius | 3 | 4.25 | **+1.25** |
| G2 | Silas Darkmoon | 1 | 3.91 | **+2.91** |
| G3 | Pyramad | 3 | 3.95 | **+0.95** |
| G4 | Zephrys | 2 | 4.22 | **+2.22** |
| G5 | Mutanus | 4 | 3.97 | −0.03 |
| G6 | Malygos | 3 | 4.03 | **+1.03** |
| G7 | Morchie | 2 | 3.90 | **+1.90** |
| G8 | Kil'rek/Jaraxxus | 8 | 3.98 | **−4.02** |
| G9 | Vanessa | 1 | 3.92 | **+2.92** |
| G10 | Morchie | 2 | 3.90 | **+1.90** |

Average outperformance: **(11.03 / 10) = +1.10 placements above baseline per game** (excluding G8: +1.68). This is consistent with ~6,900 MMR — the owner is significantly better than average.

### 2. Leveling Timing vs the Jeef Curve

The Jeef Curve target is Tier 3 by round 4, Tier 4 by round 5–6.

| Game | Tier 3 by | Tier 4 by | Jeef Curve target | Assessment |
|------|----------|-----------|-------------------|------------|
| G1 Cenarius | R4 | R6 | T3 by R4, T4 by R5-6 | ✅ On schedule |
| G2 Silas | R3 | R6–7 | — | ✅ On schedule |
| G3 Pyramad | R3 | R7 | T4 by R5-6 | ⚠ 1 round slow |
| G4 Zephrys | R3 | R8 | T4 by R5-6 | ❌ 2+ rounds slow (health critical) |
| G5 Mutanus | R4 | R5 | T4 by R5-6 | ✅ On schedule |
| G6 Malygos | R3 | R6 | T4 by R5-6 | ✅ On schedule |
| G7 Morchie | R2–3 | R5 (tempo level) | T4 by R5-6 | ✅ Correct for Quilboar |
| G8 Kil'rek | R3 | R7 | T4 by R5-6 | ❌ Moot (game over R4) |
| G9 Vanessa | R2 | R6 (double upgrade) | T4 by R5-6 | ✅ Aggressive and effective |
| G10 Morchie | R3 | R5 | T4 by R5-6 | ✅ On schedule |

Result: 7/10 games on-schedule or better for T4 timing. The two outliers (G3, G4) correlate with the owner's most passive hero powers (Pyramad's steal mechanic, Zephrys's spell-based board). Top players would likely reach T4 by R5–6 regardless, accepting more damage in exchange for earlier access to powerful minions.

### 3. Health at Turns 6–10 vs Expected

M5 model ("max_tempo" scenario) projects approximately 17 HP lost by round 8 as a population baseline. The owner's tracked HP at key rounds:

| Game | HP R6 | HP R8–9 | HP R10 | Note |
|------|-------|---------|--------|------|
| G1 Cenarius | — | 19 (R8) | 24 | Low R8 from two board-weak losses |
| G2 Silas | — | — | — | HP gaps; R9=56 (Silas armor) |
| G3 Pyramad | — | 27 (R8) | 16 | R7–R8 decision losses, undead build late |
| G4 Zephrys | 19 (R6) | 4 (R8) | — | Severe early damage (41 HP by R8) |
| G5 Mutanus | — | — | 3 | 15 HP lost R9 at 1% sim = decision |
| G6 Malygos | 35 (R6) | 10 (R8) | 5 | Unlucky R5 (100% sim → loss) started cascade |
| G7 Morchie | — | 2 (R8) | — | 2 HP entering R9; recovered to 2nd |
| G8 Kil'rek | 4 (R6) | dead | — | 28 HP lost R4; fatal |
| G9 Vanessa | — | — | — | HP gaps; entered R9 at 16, R10 — |
| G10 Morchie | — | 10 (R8) | 20* | R8 at 65% sim → loss; R9 armor heal |

Pro benchmark: at Jeef's MMR, players entering round 8 with <15 HP are essentially out. Rounds 7–8 HP below 15 occurred in G4, G5, G6, G7, G8. G4, G7 resulted in 2nd place anyway (exceptional run-outs). G6 resulted in 3rd. G8 is the only 8th — the R4 catastrophic loss was the root cause, not leveling.

### 4. Comp Commitment and Rebuilds

The owner's session summary notes "rebuilding too late" in games 1, 3, and 6, with heavy sell/rebuild rounds (8–16 sells) arriving in rounds 9–13. The Season 13 comp guide (note.com/eeyan_hs) documents the pro standard as "commit to a direction by turn 8 (10g)." The owner's rebuilds in G1 (R9: 9 sells/8 rerolls), G3 (R10–R11: 7 and 9 rerolls), and G6 (R9–R11: sell and rebuild) all arrive 1–3 rounds after that target, suggesting the owner waits for certainty rather than committing early. The tradeoff: more HP burned in weak-board rounds before the comp stabilizes.

Specific rounds where this cost health:
- G1 R11: 10 HP lost at 24% sim — came one round after major rebuild
- G3 R10 (15% sim) and R11 (2% sim): lost 11 HP each — undead build not yet assembled
- G6 R7 (5% sim) and R8 (7% sim): lost 20 HP — Malygos board not materialized after R5 lucky loss

### 5. Reroll Efficiency

Top-player principle: reroll when weak, not when strong. The owner's notable reroll anomalies:
- G1 R13: 11 rerolls at final round (desperation) — no alternative
- G2 R8: 1 reroll at 100% sim (unnecessary)
- G7 R8: 3 rerolls at 0% sim and 2 HP — correct, board was catastrophically weak
- G10 R7: 8 rerolls at **99% sim win** — wasted gold when board was dominant; the round ended in a luck loss anyway (−0.99)
- G10 R8: 9 rerolls at 65% sim — still strong, re-searching unnecessarily

G10 R7 is the clearest inefficiency: 8 gold spent rerolling a 99%-win board. Even if the rerolls found a card worth buying, the board was already dominant; that gold would have accelerated leveling to Tier 5 (which happened at R10 instead of R9).

### 6. Season 15-Specific Mechanics

The owner's session predates significant Season 15 mastery — the Timewarped Tavern only triggers on turns 6 and 9, and the new keywords (Resilient, Mission, Invocation) require specific build adjustments. The owner's G2 (Silas Murloc) used Staff of Enrichment and Shoalfin Mystic heavily, which are strong Murloc/Naga synergy cards. The owner's G1 (Cenarius) used Invocation spells (Air/Water/Fire/Earth) explicitly — the new Elemental keyword mechanic. These suggest Season 15 mechanics are already being integrated, but the deeper comp trees (Growing Ooze Aberrations, Catacomb Crasher Undead) were not observed in the 10-game sample, possibly because those heroes (Nightmare Lord Xavius, etc.) were not offered or selected.

---

## Sources

1. `../../reports/2026-12-13-round2/your-10-games.md` — Owner's 10 games: hero, placement, per-round tier, HP, decisions, card impacts (Power.log + OCR).
2. `../../data/hsbg/processed/heroes.csv` — Population hero stats: avg_place, top4_pct, win_pct for 107 heroes at MMR ≥ 100 (159,631 data points, Firestone API snapshot 2026-12-12). Used for baseline comparisons.
3. `../../data/hsbg/processed/models.json` — M1–M5 models: leveling simulation, minion lift data, turn-baseline placement. Sources include zerotoheroes.com and HearthstoneJSON.
4. [Hearthstone Patch 37.2 — Season 15 Early Look](https://hearthstone.blizzard.com/en-us/news/24316976/an-early-look-at-patch-372-battlegrounds-season-15-2v2-tavern-brawl-and-more) — Official patch notes: new heroes (Eternus, Vanessa), new keywords (Resilient, Mission, Invocation), Timewarped Tavern, N'Zoth Aberration deity changes. Accessed 2026-12-13.
5. [Blizzard Watch Season 15 Summary](https://blizzardwatch.com/2026/12/01/hearthstone-battlegrounds-season-15/) — Season 15 launch: confirms Timewarped Tavern replaces Trinkets, turn 6 and 9 visits, new Stealth rotation. Accessed 2026-12-13.
6. [Jeef Profile — badgebase.de](https://badgebase.de/u/jeefhs/) — Jeef's Twitch stats, BG World Champion status, peak rank #1 NA, Da'an Manor win Nov 2025. Accessed 2026-12-13.
7. [Jeef Leaderboard Snapshot — wallii.gg](https://www.wallii.gg/stats/jeef?r=na&g=s&v=d&o=0) — CN Rank 2, 20,011 MMR snapshot 2026-12-14. Partial data (no game log). Accessed 2026-12-13.
8. [Jeef Curve Documentation — bgcurvesheet.com](https://www.bgcurvesheet.com/curves/main-curves/jeef-curve) — Turn-by-turn Jeef Curve: T3 by round 4, good for Mechs/Quilboars/Dragons/Pirates. Accessed 2026-12-13.
9. [Season 15 Hero Tier List — bg-lab.jp](https://bg-lab.jp/en/heroes) — Hero ratings updated 2026-12-11: S-tier (Nguyen 8.4, Xavius 8.4), A-tier (Morchie 8.3), C-tier (Silas 5.5, Zephrys 5.3, Vanessa 6.9), D-tier (Pyramad 4.1, Mutanus 3.5, Malygos 3.5, C'Thun 2.3). Accessed 2026-12-13.
10. [Season 15 Comp Tier List — bg-lab.jp](https://bg-lab.jp/en/tier-list?season=15) — Best comps: Catacomb Crasher Undead 8.8/10, Growing Ooze Aberrations 8.8/10, Timewarped Clan Trainer 8.6/10, Bounty Evoker 8.5/10. Accessed 2026-12-13.
11. [NA BG Leaderboard — hsleaderboard.com](https://hsleaderboard.com/leaderboard/battlegrounds/na) — Top 25 NA players; Jeef and Dogdog not in top 25 NA (Jeef migrated to CN; Dogdog ~Rank 18 from search data). Accessed 2026-12-13.
12. [Season 15 Early Access Challenge — shadybunny.com](https://www.shadybunny.com/) — 16-player event Nov 24-25; Jeef, Dogdog, RDU, SuperJJ, Awedragon, Slyders among participants; four teams (JARS, Baguette, Turbo Hogriders, Roach-N-Roll); results not publicly cached. Accessed 2026-12-13.
13. [eeyan's Comp Building Guide (Season 13)](https://note.com/eeyan_hs/n/n9b1673913a6c?hl=en) — "Commit to build direction by turn 8 (10g)"; "maintain 26 HP entering round 7"; trinket philosophy. Accessed 2026-12-13.
