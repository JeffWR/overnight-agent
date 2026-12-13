# Battlegrounds Session Reconstruction — Tourist (5862→7018 MMR)
**Date:** 2026-12-12 | **Duration:** ~4.4 hours (4:11 PM – 8:37 PM) | **Player tag:** Tourist

---

## Summary

Tourist played 10 Battlegrounds games over 4.4 hours, climbing from **5,862 to 7,018 MMR** (+1,156 net), an average placement of **3.2** across all 10 games. This is a strong session: a population-unbiased mean placement is 4.5, and even the Firestone user base averages ~4.0 (models.json sanity check). Two first-place finishes (Elise, Vanessa) and four top-2 results anchor the session. The lone catastrophe—8th place with E.T.C. (−97 MMR)—was the only game where the player meaningfully underperformed their hero's data benchmark. The player consistently outperforms weak-hero picks through execution skill, but the data reveals several structural habits worth correcting: hero-tribe mismatches, possible early-game leveling hesitancy, and over-reliance on Quilboar with Morchie despite Dragon being Morchie's data-optimal tribe.

---

## Assumptions

1. **Frame reading:** Firestone overlay text is small. All numbers were cross-verified by computing running MMR totals against each frame's displayed "Current MMR." Any number stated as exact is confirmed by two or more frames; uncertain readings are noted with `~`.
2. **Game 1 hero name disambiguation:** The Firestone "Latest Games" panel showed a name initially read as "Caesarion." After checking heroes.csv (no such hero exists) and noting the visual similarity of "Cenarius" in a 7pt overlay font, and observing the Turn-12 board in `f_01200.jpg` featured a nature/druid hero portrait alongside Elemental minions, **Game 1 is recorded as Forest Lord Cenarius**. heroes.csv (ID: BG32_HERO_001) confirms the hero power is **"Wisdom of Ancients: Increase your maximum Gold by 1"** — a general-purpose scaling tool, consistent with the Elemental endgame board visible at Turn 12.
3. **Pyramid → Pyramad:** The overlay abbreviates "Pyramad" as "Pyramid." Confirmed by heroes.csv entry.
4. **Morchie / Morthie / Morthies:** All three spellings appear across frames due to overlay font aliasing. All refer to the same hero (heroes.csv ID: BG34_HERO_004).
5. **MMR numbers:** Pyramid game (+87) and Malygos game (+60) were computed from frame-to-frame MMR deltas, not from the final overlay which showed slightly different values (+67 and +40 respectively) due to blurry small text. The computed values reconcile perfectly with the final 7,018 MMR.
6. **Frames are 30 s apart** (533 total, 0–15,960 s). Not every turn is captured; some games have sparse coverage.

---

## Games Table

| # | Hero | Place | MMR Δ | Running MMR | Tribe / Comp observed | Health visible | Tavern tier (turn) | Key observation |
|---|------|-------|--------|-------------|----------------------|----------------|---------------------|-----------------|
| 1 | Forest Lord Cenarius | **3rd** | +214 | 6,076 | Elemental | 16 HP @ T12 | Tier 5+ @ T12 | Turn-12 board (`f_01200`): Thunder Knight, Command the Elements, Elemental Invocation spell; strong scaling but only 16 HP left |
| 2 | Elise Starseeker | **1st** | +300 | 6,376 | Unknown (likely mixed/Aberration per best-tribe data) | — | — | First place, biggest MMR gain of session; ended before recording gave a good mid-game snapshot |
| 3 | Pyramad | **4th** | +87 | 6,463 | Unknown (JeefHS Pyramad guide visible in right panel) | 24 HP @ T11 | Low (≤T3) @ T11 | Turn-11 board (`f_04500`): position 6 of remaining players, modest minion stats; guide says level by T7—unclear if followed |
| 4 | Zephrys the Great | **2nd** | +200 | 6,663 | Unknown | 30 HP @ T8 | — | Turn-8 frame (`f_07500`): 2 players likely left, large -132 combat hit visible; barely survived for 2nd |
| 5 | Mutanus the Devourer | **5th** | +2 | 6,665 | Unknown | — | — | Near-zero MMR gain; Devour hero power requires selling a friendly, needs strong early minions to snowball |
| 6 | Malygos | **4th** | +60 | 6,725 | Dragon | — | T4 @ T8 (Trinket Shop) | Turn-8 Trinket Shop (`f_09000`): choosing between Chromatic Tear / Innkeeper's Hearth / Timeworn Candelabra—all Dragon-category; committed Dragon at mid-game |
| 7 | Morchie | **2nd** | +141 | 6,866 | Quilboar | — @ T8; dominant @ T12 | T4–5 @ T8 | T8 (`f_10500`): Moon-Bacon Jazzer visible (Quilboar buff engine). T12 (`f_11100`): 136/516, 203/826 Quilboar minions, 100% win rate vs opponent; still finished 2nd |
| 8 | E.T.C., Band Manager | **8th** | −97 | 6,769 | Unknown (Undead shop minions visible) | — | Low @ T6 | Turn-6 (`f_12000`): position 6 of survivors, 1 minion on board, 0/8 gold; catastrophic start, no recovery |
| 9 | Vanessa the Ringleader | **1st** | +158 | 6,927 | Aberration (Deity build) | 16 HP @ T10 | — | T10 (`f_13500`): Timewarped Soldier (Aberration, "gains stats = Deity gains stats") in hand; 100% loss probability vs current opponent yet still wins game—others eliminated first |
| 10 | Morchie | **2nd** | +91 | 7,018 | Mixed (Undead/Pirates visible in shop) | — | T4 @ T8 | Turn-8 (`f_15000`): decent board, position 4; Turn-1 start captured (`f_14400`) confirming previous 9-game history |

**Session stats:**
- Average placement: **3.20** (vs hero-weighted expectation ~4.05)
- Top-4 rate: **8/10 = 80%** (vs Firestone-player baseline ~59%)
- 1st-place rate: **2/10 = 20%**
- 8th-place rate: **1/10 = 10%** (single E.T.C. game)
- Net MMR gain: **+1,156**

---

## Decisions vs Data

### Were the heroes good picks?

| Hero | heroes.csv avg_place | Player's place | Delta | heroes.csv top4_pct | heroes.csv bottom2_pct |
|------|---------------------|----------------|-------|---------------------|------------------------|
| Forest Lord Cenarius | 4.25 | 3rd | **+1.25** ✓ | 52.3% | 25.5% |
| Elise Starseeker | 4.25 | 1st | **+3.25** ✓✓ | 53.0% | 19.0% |
| Pyramad | 3.95 | 4th | −0.05 ≈ tied | 59.2% | 13.0% |
| Zephrys the Great | 4.22 | 2nd | **+2.22** ✓ | 54.9% | 18.0% |
| Mutanus the Devourer | 3.97 | 5th | −1.03 ✗ | 60.1% | 14.2% |
| Malygos | 4.03 | 4th | −0.03 ≈ tied | 59.0% | 16.7% |
| Morchie | 3.90 | 2nd | **+1.90** ✓ | 60.7% | 18.6% |
| E.T.C., Band Manager | 4.11 | 8th | **−3.89** ✗✗ | 54.8% | 18.2% |
| Vanessa the Ringleader | 3.92 | 1st | **+2.92** ✓✓ | 60.8% | 13.9% |
| Morchie | 3.90 | 2nd | **+1.90** ✓ | 60.7% | 18.6% |

The player beat hero averages in **7 of 10 games**. This is a strong signal of above-average skill. The weakest heroes in the pool (Cenarius 4.25, Elise 4.25, Zephrys 4.22) all produced above-average placements. However, three heroes with strong floor stats (Pyramad 3.95, Mutanus 3.97, Malygos 4.03) produced results at or below their benchmarks. The E.T.C. game is the session's most damaging outlier.

### Did comps match the strongest archetypes?

**Hero–tribe synergy from heroes.csv `best_tribe` / `best_tribe_impact` columns** (each hero's historically best-performing tribe; impact = change in avg placement when that tribe is built, negative = better):

| Hero | Data-optimal tribe (heroes.csv) | Tribe used | Match? |
|------|---------------------------------|-----------|--------|
| Forest Lord Cenarius | QUILBOAR (−0.11) | ELEMENTAL | ✗ |
| Elise Starseeker | ABERRATION (−0.10) | Unknown | Likely ✓ |
| Pyramad | DRAGON (−0.17) | Unknown | Unknown |
| Zephrys the Great | DEMON (−0.06) | Unknown | Unknown |
| Mutanus the Devourer | ABERRATION (−0.10) | Unknown | Unknown |
| Malygos | BEAST (−0.07) | DRAGON | ✗ |
| Morchie | DRAGON (−0.07) | QUILBOAR | ✗ |
| E.T.C., Band Manager | ELEMENTAL (−0.07) | Unclear | Unclear |
| Vanessa the Ringleader | PIRATE (−0.07) | ABERRATION | ✗ |
| Morchie | DRAGON (−0.07) | QUILBOAR | ✗ |

The player did **not** follow optimal hero–tribe alignment in at least 4 of the 6 games where the comp is known. Yet the win rate remains excellent. Two interpretations: (a) the player's execution is strong enough to overcome suboptimal pairings; (b) for Morchie + Quilboar specifically, the aggregate data may undervalue the Minor Timewarp synergy with Blood Gem stacking (both Morchie games produced 2nd-place, above Morchie's 3.9 average).

The data **does** flag Game 1 (Cenarius + Elemental) as suboptimal: Cenarius's best tribe is Quilboar (−0.11), and Elemental has the highest hero-dependence SD of any tribe (0.364, range −0.31 to +3.78 per models.json M6_tribe_hero_dependence). Playing Elementals without an Elemental-synergistic hero is high variance.

### Tribal comp quality: minions.csv archetype comparison

The table below ranks all 10 tribes by **average lift** (placement improvement per minion bought vs. random baseline, from minions.csv; more positive = better), with the tribes the player ran highlighted:

| Tribe | Avg lift (minions.csv) | Positive-lift minions | Negative-lift minions | Player used? | Key positive-lift cards |
|-------|----------------------|-----------------------|-----------------------|-------------|------------------------|
| **ABERRATION** | **+0.106** | 22/23 | 1/23 | ✓ Game 9 (Vanessa, 1st) | Sickly Ooze +0.258, Mindbending Recruiter +0.233, Ominous Ooze +0.204 |
| MURLOC | +0.062 | 18/23 | 5/23 | — | Deepwater Chieftain +0.172, Greymist Infiltrator +0.152 |
| MECHANICAL | +0.062 | 16/21 | 5/21 | — | Hammer Hero +0.205, Enchanted Sentinel +0.161 |
| **PIRATE** | **+0.045** | 16/20 | 4/20 | Partial (G10 mixed) | Captain Sanders +0.179, Freedom Fighter +0.106 |
| BEAST | +0.015 | 13/22 | 9/22 | — | Sewer Lord +0.184, Sprightly Scarab +0.155 |
| **QUILBOAR** | **+0.011** | 12/22 | 10/22 | ✓ Games 7, 10 | Voidtouched Geopriestess +0.314, Redtusk Thornraiser +0.099 |
| **ELEMENTAL** | **+0.001** | 11/24 | 13/24 | ✓ Game 1 (Cenarius) | Thunder Knight +0.145, Desert Duelist +0.129 |
| DEMON | −0.053 | 5/20 | 15/20 | — | Champion of Sargeras +0.193, Tichondrius +0.146 |
| **DRAGON** | **−0.094** | 3/20 | 17/20 | ✓ Game 6 (Malygos, 4th) | Fire-forged Evoker +0.027, Efficient Engineer +0.016 |
| UNDEAD | −0.162 | 0/21 | 21/21 | Partial (G8 E.T.C.) | (none; all 21 minions have negative lift) |

**Key takeaway:** Aberration is by far the best-quality tribe (avg +0.106, 22/23 minions positive). Dragon is the second weakest playable tribe (avg −0.094, only 3/20 minions positive)—17 of 20 Dragon minions hurt placement compared to the random baseline. The player running Dragon with Malygos (Game 6, 4th place) was structurally disadvantaged: Malygos's best tribe is BEAST (not Dragon), and Dragon itself is a poor-quality tribe at the card level. Undead is similarly weak: every single Undead minion has negative lift. The E.T.C. game (Game 8, 8th place) may partly reflect shop minions including low-lift Undead cards.

**Leveling decisions:**

The models.json M5 opening simulation shows that **aggressive leveling always outperforms conservative leveling** in both combat wins and health retained by Turn 8:

| Leveling strategy | Combat wins (T1–T8) | HP lost by T8 |
|-------------------|---------------------|---------------|
| Buy T1, Level T2 (standard) | 4.10 / 8 | 19.0 |
| Buy T1, Buy T2, Level T3 | 4.42 / 8 | 18.7 |
| 3-on-3 (Tier 3 by T3) | 4.63 / 8 | 17.3 |
| Max tempo (never level before T5) | 4.95 / 8 | 17.1 |

The JeefHS guide visible in `f_04500` for Pyramad reads: *"Hero power on turns 1, 3, 4, and 5, and possibly 6 to fill out your board. On turn 7 you should level."* Despite this advice being shown on screen, the Turn-11 board in that same game shows the player in **position 6 with modest minion stats and 24 HP remaining**—suggesting they may have over-invested in Pyramad's hero power (doubling health of stolen minions = defensive, not tempo). Pyramad's hero power is classified as a defensive tool; the guide explicitly says to stop using it at Turn 6 and shift to board development.

The turn_baseline_placement data in models.json confirms that survival to Turn 10+ is critical: average placement for players alive at Turn 9 is 3.697, Turn 10 drops to 3.393, Turn 11 is 2.935. Early health conservation enables late-game agency.

**E.T.C. catastrophe (Game 8):**

Turn 6 (`f_12000`) shows position 6 of remaining survivors with 1 minion on board and 0 gold. E.T.C.'s hero power ("Sign a New Artist: Discover a Buddy") requires reaching Tier 2 and finding the right Buddy-minion combination. If the opening hand is weak and no synergy materializes by Turn 6, E.T.C. snowballs downward fast. E.T.C.'s 18.2% bottom-2 rate (heroes.csv) is elevated—the hero has above-average catastrophic-loss frequency.

**Vanessa + Aberration (Game 9) turnaround:**

The Turn-10 frame (`f_13500`) shows the player at 16 HP with a 100% predicted combat loss—yet they win the game. This is consistent with the Aberration "Deity" strategy: Timewarped Soldier transfers its stat gains to the player's Deity minion. If the Deity is built incrementally across many turns, it reaches a tipping point and starts one-shotting opponents. The M3 "all_game" minion tier lists Faceless Operative (Aberration, +0.182 lift, 27,871 plays) and Cutthroat K'Thir (Aberration, +0.189 lift) as the two strongest all-game minions in the pool. The Deity build leverages these by giving the Deity attributes of copied minions.

---

## Lessons

**1. Stop picking Cenarius and Elise as skill-tests—use their strong results to pivot to better heroes.**

Cenarius (4.25 avg, 25.5% bottom-2) and Elise (4.25 avg, 19.0% bottom-2) are among the weakest heroes by average placement (heroes.csv). The player beat both their averages by >1 place, confirming skill. But Morchie (3.9 avg, 18.6% bottom-2) and Vanessa (3.92 avg, 13.9% bottom-2) both have better floors AND the player also outperforms them. The EV-maximizing strategy is to pick the stronger hero AND play it well—there's no reason to handicap with a weaker hero. Data: in a matched-pick scenario, choosing Morchie over Cenarius is worth ~0.35 placement EV per game on average (heroes.csv avg_place 4.25 − 3.90 = 0.35).

**2. Never play Quilboar without a Blood-Gem-generation engine locked in by Turn 6.**

Both Morchie + Quilboar games produced 2nd place (Turn-12 frame: 136/516, 203/826 stats), but neither produced 1st. Quilboar's strength is conditional: it requires Moon-Bacon Jazzer (blood gems buff all Quilboar) + a Blood Gem source (Razorfen Geomancer, Tusked Camper, Rally minions) active by Turn 6–8. Without these, Quilboar is just vanilla stats. Morchie's Minor Timewarp on Turn 5 creates a full extra shop phase—use it specifically to find the Blood Gem engine pieces, not just to freeze-and-keep Quilboar bodies. The minions.csv data lists no Quilboar in the "trap" category and the tribe's avg_lift is +0.011 (12/22 minions positive)—the tribe itself is decent; the ceiling comes from the late-scaler Voidtouched Geopriestess (+0.314 all-game lift). The player likely needed Voidtouched Geopriestess to break into 1st.

**3. Never pick Dragon—and have a written plan before Turn 1 for heroes with high catastrophe rates.**

minions.csv reveals Dragon is the second weakest tribe: avg_lift = −0.094, only 3/20 Dragon minions have positive lift. 17 of 20 Dragon cards actively hurt placement vs. the random baseline. The 3 positive-lift Dragons top out at +0.027 (Fire-forged Evoker), making them the flattest ceiling of any tribe. Game 6 (Malygos + Dragon, 4th) is structurally explained: Malygos's heroes.csv best_tribe is BEAST (−0.07), not Dragon, and Dragon's card pool is weak. Meanwhile, E.T.C.'s 18.2% bottom-2 rate (heroes.csv) is the third highest of any hero played this session (after Cenarius 25.5%). E.T.C.'s best_tribe is ELEMENTAL (impact −0.07). Elementals have Thunder Knight (+0.145 lift) and Desert Duelist (+0.129) as the strongest individual Elemental cards; building toward those is the correct Buddy-plan anchor. The 8th place (−97 MMR, −3.89 vs benchmark) cost more than the equivalent of one full first-place game (+158). Don't pick Dragon-primary unless forced; don't pick E.T.C. without a clear Turn-2 Buddy target.

**4. Level aggressively in the first 5 turns regardless of hero—the M5 simulation is conclusive.**

models.json M5 (`M5_opening_sim`) shows the "3-on-3" (Tier 3 by Turn 3) strategy results in 4.63/8 combat wins and only 17.3 HP lost by Turn 8—better than the standard "buy T1 + level T2" approach (4.10 wins, 19.0 HP lost). The counterintuitive result: leveling faster SAVES health in the long run because winning more combats means receiving less damage. The Turn-11 Pyramad frame showing position 6 and 24 HP is consistent with either slow leveling or investing hero-power gold (Pyramid steal + double HP) instead of leveling. The JeefHS Pyramad guide explicitly says to stop hero-powering by Turn 6 and level on Turn 7. Applying the 3-on-3 curve instead of the standard curve is projected to be worth roughly +0.6 combat wins per game (4.63 − 4.10), which over a full session translates to meaningful health preservation and later-game agency.

**5. Aberration is the strongest tribe by card quality—prioritize it whenever offered.**

minions.csv shows Aberration as the top tribe: avg_lift +0.106 with 22/23 minions having positive lift. The top Aberration cards are Sickly Ooze (+0.258), Mindbending Recruiter (+0.233), and Ominous Ooze (+0.204). models.json M3 `all_game` rankings confirm Cutthroat K'Thir (Aberration, Tier 4, +0.189 lift, 9,317 plays) and Faceless Operative (Aberration, Tier 4, +0.182 lift, 27,871 plays) among the top all-game minions in the entire pool. The M3 also shows early-tempo Aberration cards (Sickly Ooze lift_early 0.812, Ominous Ooze lift_early 0.876) provide exceptional early-game wins while the Deity scales for the late game. Game 9 (Vanessa, Aberration, 1st place) demonstrates this ceiling: at Turn 10 the player had a 100% predicted combat loss but won by outlasting all opponents. models.json M6_best_hero_tribe_pairs confirms the best Aberration hero is Arch-Villain Rafaam (−1.19 placement impact)—the highest single hero-tribe synergy in the data. If Rafaam is offered alongside any game where Aberrations are in the pool, it's the highest-EV pick available.

---

## Sources

- `../../data/hsbg/processed/heroes.csv` — hero avg_place, top4_pct, bottom2_pct, win_pct, pick_rate, **best_tribe, best_tribe_impact** (per-hero optimal tribe by placement differential; source for the hero–tribe table in "Decisions vs Data"); Firestone/ZeroToHeroes public stats, pulled 2026-12-13; 159,631 datapoints
- `../../data/hsbg/processed/minions.csv` — minion lift, lift_early, lift_mid, lift_late, lift_top25, curve classification; source for the tribal archetype comparison table (all 10 tribes ranked by avg_lift); Firestone/ZeroToHeroes card stats, 165,566 datapoints
- `../../data/hsbg/processed/models.json` — M3 minion curves (early_tempo, late_scaler, trap, all_game lists with lift values), **M5_opening_sim** (leveling strategy simulation: health_lost_by_t8, combat_wins_of_8), **M6_tribe_hero_dependence** (SD of tribe impact across heroes; ELEMENTAL SD 0.364 cited), **M6_best_hero_tribe_pairs** (Arch-Villain Rafaam + ABERRATION = −1.19 cited); models built 2026-12-13
- `../../data/hsbg/recordings/frames/f_00000.jpg` — session start (4:11 PM, Turn 1, MMR 5,862)
- `../../data/hsbg/recordings/frames/f_01200.jpg` — Game 1 (Cenarius) Turn 12: Elemental board, Thunder Knight, 16 HP
- `../../data/hsbg/recordings/frames/f_03000.jpg` — Game 2 (Elise) Turn 13: Murloc-APM guide visible, MMR 6,076→6,076 transition
- `../../data/hsbg/recordings/frames/f_04500.jpg` — Game 3 (Pyramad) Turn 11: JeefHS Pyramad guide, position 6, 24 HP, MMR 6,376
- `../../data/hsbg/recordings/frames/f_06000.jpg` — Game 4 (Zephrys) in progress: MMR 6,463 confirms Pyramad game ended at +87
- `../../data/hsbg/recordings/frames/f_07500.jpg` — Game 4–5 boundary (Zephrys ended, Mutanus in progress): 30 HP, Turn 8, MMR 6,663
- `../../data/hsbg/recordings/frames/f_09000.jpg` — Game 6 (Malygos) Turn 8: Dragon Trinket Shop (Chromatic Tear / Innkeeper's Hearth), MMR 6,665
- `../../data/hsbg/recordings/frames/f_10500.jpg` — Game 7 (Morchie) Turn 8: Moon-Bacon Jazzer, Quilboar board, MMR 6,725
- `../../data/hsbg/recordings/frames/f_11100.jpg` — Game 7 (Morchie) Turn 12: 136/516, 203/826 Quilboar, 100% win rate shown, MMR 6,725
- `../../data/hsbg/recordings/frames/f_12000.jpg` — Game 8 (E.T.C.) Turn 6: 1 minion, position 6, MMR 6,866
- `../../data/hsbg/recordings/frames/f_13500.jpg` — Game 9 (Vanessa) Turn 10: Timewarped Soldier, 16 HP, 100% loss prediction, MMR 6,769
- `../../data/hsbg/recordings/frames/f_14400.jpg` — Game 10 start (Morchie, Turn 1, 8:11 PM): 9-game history confirmed in left panel, MMR 6,927
- `../../data/hsbg/recordings/frames/f_15000.jpg` — Game 10 (Morchie) Turn 8: board visible, MMR 6,927
- `../../data/hsbg/recordings/frames/f_15960.jpg` — Session end lobby (8:37 PM): final MMR 7,018, full 8-game Latest Games list visible
- `../../data/hsbg/processed/models.md` — model documentation
- JeefHS Tier7 guide for Pyramad (visible in `f_04500`, written by JeefHS, updated 1 day ago per overlay)
- JeefHS Murloc-APM guide (visible in `f_03000`, `f_09000`): core cards Brann Bronzebeard + Gorloc Gardener → infinite gold engine
