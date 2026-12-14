# Season 15 "Warped Empire" Battlegrounds Playbook
## Patches 37.2 + 37.2.2 — data as of 2026-12-13

---

## Summary

Season 15 (Warped Empire, launched Dec 1 2026) is defined by three mechanical innovations that reshape the tempo/scaling trade-off: **Resilient** rewards defensive boards, **Mission** rewards structured early investment, and **Elemental Invocations** make Elementals the strongest spell-synergy tribe. The **Timewarped Tavern** (turns 6 and 9) introduces a Chronum economy that rewards heroes and comps built around it. Aberration Deities now have variable thresholds, with N'Zoth triggering faster (3 deaths) than C'Thun and Y'Shaarj (4).

Placement data (N=159k lobbies, Firestone/Zerotoheroes, patch 37.2) shows **C'Thun and Drest'agath as the top-performing heroes** at avg_place 3.78–3.79; both rely heavily on Aberration synergy. Pirates are over-represented as the best tribe for most heroes (9/15 of the top heroes). Patch 37.2.2 (Dec 10 2026) buffed Beasts, Mechs, and Elementals while nerfing Undead, Quilboar, Pirates, Aberrations, and Dragons — these nerfs are not yet reflected in the placement data snapshot used here.

The strongest comps per bg-lab (A-tier) are Catacomb Crasher Undead, Growing Ooze Aberrations, Timewarped Clan Trainer, Bounty Evoker/Pirates, and Bonus Keyword Elementals. Three of the five involve the Timewarped Tavern or new S15 mechanics. See **Disagreements** for where our placement lift data pushes back on the tier list.

---

## Assumptions

1. Hero placement data: Firestone/Zerotoheroes `overview-from-hourly`, MMR≥100, 159k data points as of 2026-12-13 — reflects patches 37.2 and 37.2.1 but not the Dec 10 balance patch (37.2.2).
2. `avg_place_shrunk` (Bayesian-shrunk placement) is used as the primary hero ranking metric. `skill_gap` = `avg_place_top25 − avg_place_shrunk`; negative means top-25% players do worse relative to average (consistent with high-variance heroes).
3. Comp tier list sourced from bg-lab.jp (last updated Dec 2026) which aggregates Firestone, HSReplay, and player votes. HSReplay's public comp pages (`hsreplay.net/battlegrounds/comps/` and `hsreplay.net/battlegrounds/tier7/`) both returned **HTTP 403 Forbidden** — no content was retrieved from these pages. Comp data attributed to Tier7/JeefHS was obtained from third-party aggregators (coachityourself.com, search-result inference) and YouTube video titles only; no direct page content was read.
4. Minion lift values are placement-change estimates from the processed minions.csv; lift_early and lift_late measure impact in turns 1–8 and turns 9–13 respectively, with negative = missing data/no classification.
5. The comp-stats data in models.json is from July 2025 (prior season) and is **not used** for comp rankings; public tier lists fill that gap.
6. Patch 37.2.2 balance direction (Beasts/Mechs/Elementals buffed; Undead/Pirates/Aberrations nerfed) is noted but not yet incorporated in stats.

---

## Mechanics

### Resilient
**What it does:** A minion with Resilient takes half damage when attacked (rounded up). A hit from a 9-attack minion deals 5 damage; a hit from 1 attack deals 1 damage (minimum 1, so it cannot prevent damage entirely). Resilient replaces Stealth in the Bonus Keyword pool.

**Tempo vs scaling:** Resilient is a defensive keyword that extends a minion's lifespan — especially against high-attack attackers. It favors **late-scaling comps** that need a tank to survive until the engine is assembled. It weakens aggressive sniping strategies (like Illidan's wingmen or high-attack leadoff). Early in the game, Resilient provides less value since attack values are low.

**Key minions:** Hardy Felhound (T2 Demon), Imp-erial (T3 Demon), Nonchalant Napper (T5 Demon). Note: Hardy Felhound shows lift_early=−0.297 and overall lift=−0.200 — in isolation it underperforms, suggesting Resilient Demons need the full package.

---

### Mission
**What it does:** Minions with Mission carry a one-time objective; completing it grants a payoff. Progress resets on a triple, allowing a second completion. Example: **Patron Gatherer** (T1) — "Fill your warband to give your minions +2/+1 permanently." **Scarlet Survivor** (T1 Dragon) — "Once this reaches 6 Attack, gain Divine Shield permanently."

**Tempo vs scaling:** Mission is primarily a **tempo tool** when objectives are achievable in the first few turns (Patron Gatherer's fill warband condition can fire turn 1–2). Later Mission cards (e.g. Loti, Bot Launcher) require longer investment and function more as mid-game pivot triggers. Data: Patron Gatherer lift_early=+0.001 (essentially neutral early) and Scarlet Survivor lift_early=−0.019 — suggesting Mission T1 minions do not provide above-baseline early value on their own; the payoff only matters if the mission fires promptly.

---

### Elemental Invocation Spells
Four Tavern spells granting stats plus a temporary Bonus Keyword for Elementals until next turn:

| Spell | Tier | Cost | Stats | Elemental bonus |
|-------|------|------|-------|-----------------|
| Invocation of Earth | 2 | 1 | +3/+3 | Taunt |
| Invocation of Fire | 3 | 1 | +4/+4 | Reborn |
| Invocation of Air | 4 | 1 | +5/+5 | Windfury |
| Invocation of Water | 5 | 1 | +6/+6 | Divine Shield |
| Command the Elements | 5 | 3 | all 4 | all 4 |

All are cost 1 (except Command at 3) with strong stat returns. This makes Elementals among the best spell-synergy tribes in the patch. The low cost of Invocations (each just 1 gold) is a pure **tempo accelerant** — buying one per turn is essentially free stat injection. For non-Elemental minions they are stat spells; for Elementals they are stat spells + keyword spells simultaneously.

**Combo with Rakanishu:** His HP gives an extra +1/+1 per Tavern spell, so each Invocation becomes +4/+4 on a target.
**Key minion Desert Duelist** (T6 ELEMENTAL): lift_early=+0.478, classified as early_tempo — it scales off every Bonus Keyword granted, making Invocations its engine.

---

### Timewarped Tavern + Chronum
On **Turn 6** (Minor Timewarp) and **Turn 9** (Major Timewarp) every player visits a separate shop and spends Chronum on exclusive cards not available in Bob's tavern. 70+ new Timewarped cards exist across the two pools. The Minor pool includes "Power of" hero power spells; the Major pool includes high-power minions like Timewarped Clan Trainer and Timewarped Amalgadon.

**Tempo vs scaling:** Timewarped cards are a **scaling inflection point** — the Turn 6 Minor visit provides utility tools (economy, keywords) that accelerate the comp, while the Turn 9 Major visit can drop gamechanging minions mid-game. Heroes who arrive at these turns in strong board positions spend Chronum more impactfully.

**Heroes with early access:** Morchie visits Minor on Turn 5 (avg_place 3.951, #11); Murozond visits Major on Turn 8 (avg_place 3.911, #8); Eternus skips Turn 1 to visit Major on Turn 1 (avg_place 4.131, #51 — paying a heavy early price for a huge power spike). Eternus locks purchased cards until 45 gold is spent, which creates a unique early economy constraint.

---

### Deity / N'Zoth Aberrations
Three Deities can be summoned via Aberration deaths: C'Thun, Y'Shaarj, and (new this season) N'Zoth.

| Deity | Death threshold | Summon position |
|-------|----------------|-----------------|
| C'Thun | 4 | Where most recent Aberration died |
| Y'Shaarj | 4 | Where most recent Aberration died |
| N'Zoth | **3** | Where most recent Aberration died |

Previously all Deities summoned at a fixed position and all required 4 deaths; both rules changed in 37.2. N'Zoth's lower threshold (3) makes it the fastest-triggering Deity. The updated placement rule (appearing where the last Aberration died) means you can position the Deity to attack a specific slot by controlling which Aberration dies last.

**Tempo vs scaling:** Deities front-load a large body into combat once activated — this is a **mid-game tempo spike**, not a gradual late scaler. The Aberration package (Zoatroid T1, Wandering Willbreaker T2, Brain Rotter T2, Sickly Ooze T4, Ominous Ooze T5, Shambling Shadowfiend T5) provides raw stats and discard fodder for Drest'agath. Sickly Ooze has lift_early=+0.812, Ominous Ooze lift_early=+0.876 — both strong early_tempo, confirming the Aberration comp hits hard early.

---

## Heroes (Top 15 by avg_place_shrunk)

Stats: `ap` = avg_place_shrunk; `w%` = win_pct; `t4%` = top4_pct; `sg` = skill_gap (negative = top players do worse, i.e. high-variance hero); `best` = best tribe from hero_tribe.csv (most negative impact_avg_place).

---

### 1. C'Thun — avg_place 3.779 | w% 16.2 | t4% 67.5 | sg −0.14 | Best tribe: PIRATE (−0.06)
**HP:** "At the end of your turn, give a friendly minion +1/+1. Repeat 0 times. (Improves each turn!)"
Every turn the repeats increase by 1, so by turn 8 the HP fires 7 times on one minion for +7/+7. The HP doubles as C'Thun Deity setup (C'Thun is both a hero and an Aberration Deity target).
**Winning line:** Stack the HP buff on a high-value target (preferably a Deathrattle or high-stat minion) for 4–5 turns, then deploy the Aberration package; the C'Thun Deity arrives mid-game as an additional board threat. Best tribe is PIRATE despite being an Aberration-synergy hero — Pirates provide the econ (Crooked Banker, Blade Collector late lift) to find the core pieces faster.
**Note:** sg=−0.14; high-variance hero — top-25% players don't get extra value from skill, suggesting the HP can snowball randomly.

---

### 2. Drest'agath — avg_place 3.789 | w% 18.3 | t4% 66.1 | sg +0.15 | Best tribe: PIRATE (−0.08)
**HP:** "Incubate: Discard a card to get a random Aberration."
Generates Aberrations on demand by paying a card; feeds Deity death counters while maintaining board options.
**Winning line:** Use Incubate early to build Aberration count (each discard + play = death potential), pivot to Growing Ooze Aberration comp once you have 4–5 Aberrations in hand, summon Deity mid-game. sg=+0.15 is the strongest positive skill_gap in the top 15 — experienced players extract more value via smart Incubate timing.

---

### 3. Cariel Roame — avg_place 3.826 | w% 15.1 | t4% 65.0 | sg −0.32 | Best tribe: QUILBOAR (−0.06)
**HP:** "Conviction: Give 1 random friendly minion +1/+1. Passive: After each combat, choose an improvement to this Hero Power."
Improvements include doubling the buff, targeting instead of random, adding Divine Shield, etc. Each combat adds an upgrade, making the HP exponentially stronger late.
**Winning line:** The best path is to get the "Give to highest-Attack minion" or "also give Divine Shield" improvement within the first 2 combats, then stack buffs on a central Quilboar Blood Gem target (Voidtouched Geopriestess lift_late=+0.18, Brutal Bristlethorn lift_late=+0.157). sg=−0.32 (most negative of top 15) — this hero is high-variance and doesn't respond to skill improvement.

---

### 4. Nightmare Lord Xavius — avg_place 3.883 | w% 20.3 | t4% 61.5 | sg −0.09 | Best tribe: UNDEAD (−0.05)
**HP:** "Feel Devastation: Every 4 turns, Discover a minion with a Dark Gift. (Resets timer.)"
Dark Gifts are powerful keyword enchantments applied to discovered minions. Fires on turns 4, 8, 12 — aligning with key tempo windows.
**Winning line:** Prioritize Dark Gift minions with strong bodies (high-tier Undead or Aberration pieces), then compound the gifts into a dominant late board. w%=20.3 is the second highest win% of any hero in the pool — Xavius wins outright frequently. UNDEAD tribe is best, offering Forsaken Weaver (lift_early=+0.612) and Catacomb Crasher for the late combo.

---

### 5. Patchwerk — avg_place 3.892 | w% 13.1 | t4% 63.8 | sg −0.14 | Best tribe: UNDEAD (−0.09)
**HP:** "All Patched Up: Start the game with 30 extra Health." (No active HP.)
The 30 extra HP is not armor — it is actual health, making Patchwerk start at 70 HP (or more with armor). He can absorb losses early that would eliminate other heroes.
**Winning line:** Play the highest expected-value comp with no hero constraints. The extra health allows losing 2–3 extra combats, extending the window to find the late-scaling comp's key pieces. UNDEAD is best, as the Catacomb Crasher engine needs time to assemble (Scaretaker lift_early=−0.716, very bad alone). w%=13.1 is the third-lowest among top 15 — Patchwerk never wins, but consistently top-4s.

---

### 6. Tras'tath, Soul Parasite — avg_place 3.904 | w% 18.6 | t4% 62.6 | sg −0.15 | Best tribe: PIRATE (−0.09)
**HP:** "Void Power: At the start of the game, Discover a Tier 5 minion with a Dark Gift. It unlocks on Turn 7."
Free T5 Dark Gift piece from turn 1, unlocked mid-game; essentially a tempo booster that fires once.
**Winning line:** Identify the strongest available T5 Dark Gift minion at game start, build toward the comp that maximizes it (the unlocked minion is free, so you can afford to build around it). Pirates provide econ flexibility to reach Turn 7 with a strong board. Best turn 7 targets are stat-generating T5 minions like Ominous Ooze or Brann.

---

### 7. A. F. Kay — avg_place 3.908 | w% 15.5 | t4% 62.8 | sg −0.02 | Best tribe: MURLOC (−0.05)
**HP:** "Procrastinate: Skip your first two turns, then Discover a minion from Tier 3 and Tier 4."
Loses turns 1 and 2 (taking hits), gains two strong mid-tier minions on Turn 3.
**Winning line:** The key is what two minions Kay selects on Turn 3. High-value T3/T4 targets include Deepwater Chieftain (T4 MURLOC, lift=+0.172 all_game) and Faceless Operative (T4 ABERRATION, lift=+0.182 all_game). MURLOC best tribe leverages the Chieftain and Greymist Infiltrator late-scaler (+0.165 lift_late). sg=−0.02 is nearly flat — this hero is not skill-sensitive.

---

### 8. Murozond, Unbounded — avg_place 3.911 | w% 19.5 | t4% 61.2 | sg −0.11 | Best tribe: PIRATE (−0.10)
**HP:** "Alternate Timeline: On Turn 8, visit the Major Timewarp."
One turn before the Turn 9 Major Timewarp, Murozond gets exclusive access to the Major pool's high-power cards.
**Winning line:** Build toward a comp that is good by Turn 8 (above-average board), then spend Chronum on the Major Timewarp card that best complements it. Pirates allow economic flexibility to afford strong Turn 7–8 boards. w%=19.5 is strong. Turn 8 Major is especially valuable because all 8 remaining players haven't been eliminated yet, so the comp needs to hold up against full lobbies.

---

### 9. Dancin' Deryl — avg_place 3.930 | w% 13.5 | t4% 64.5 | sg −0.08 | Best tribe: PIRATE (−0.09)
**HP:** "Hat Trick: When you play a minion, give it a +1/+1 hat that passes to a friendly minion when sold."
Each minion bought and immediately sold (or intentionally cycled) moves the hat to another minion; the hat grows indefinitely.
**Winning line:** Buy and sell cheap minions to accumulate hat stacks on a single high-value target. The key is finding a target minion that benefits from extreme stats (e.g., a Divine Shield minion that can hit repeatedly). PIRATE econ (Crooked Banker, Captain Sanders) enables cheap cycling. sg=−0.08 suggests modest skill-dependence.

---

### 10. Vanessa the Ringleader — avg_place 3.944 | w% 14.6 | t4% 60.8 | sg −0.01 | Best tribe: PIRATE (−0.07)
**HP:** "Strategic Edge: Discover a Tier 1 minion. (Improved by each minion you've bought this turn!)"
New S15 hero. The more minions you buy before activating HP, the higher-quality the Tier 1 options. Pairs with high-buy-volume turns.
**Winning line:** Buy as many minions as possible before using HP to get the best Tier 1 discover options. Pairs naturally with Pirates (many cheap Pirates available on turns 1–3). The HP becomes a cycle/generation tool in the late game. sg=−0.01 (essentially flat) — probably the most "honest" hero in the top 15.

---

### 11. Morchie — avg_place 3.951 | w% 19.5 | t4% 60.7 | sg −0.07 | Best tribe: DRAGON (−0.07)
**HP:** "Warped Conflux: On Turn 5, visit the Minor Timewarp."
Gets Minor Timewarp one turn early (Turn 5 vs Turn 6 for everyone else). Best Dragon hero.
**Winning line:** Spend Chronum on Turn 5 Minor pool for economy or utility tools, then build Dragon comp leveraging Fire-forged Evoker (T6, lift_early=+0.450) for early tempo or Scaled Sovereign for end-of-turn scaling. The Turn 5 Timewarp advantage is especially impactful since it fires before any opponent has seen the Minor pool.

---

### 12. Thorim, Stormlord — avg_place 3.963 | w% 18.6 | t4% 60.3 | sg 0.0 | Best tribe: DEMON (−0.06)
**HP:** "Passive. At the start of the game, Discover a Tier 7 minion to get after you spend 60 Gold."
Free T7 minion delivered mid-game once 60 gold threshold is crossed. The T7 pool in this patch includes Champion of Sargeras (T7 DEMON, lift=+0.193), Captain Sanders (T7 PIRATE, lift=+0.179), Stalwart Kodo (T7 BEAST, lift=+0.152).
**Winning line:** Identify the strongest T7 from your Discover, then build toward the tribe that maximizes it. With DEMON best tribe: pick Champion of Sargeras (T7 Demon), then build Demons (Tichondrius T6, lift_early=+1.414) to hit 60 gold and deploy it. sg=0.0 — perfectly skill-neutral.

---

### 13. The Curator — avg_place 3.964 | w% 15.3 | t4% 63.7 | sg −0.01 | Best tribe: MURLOC (−0.07)
**HP:** "Menagerist: Start the game with a 2/2 Amalgam with Venomous and all minion types."
The Amalgam counts as every tribe, activating all tribe-specific synergies simultaneously.
**Winning line:** The Amalgam is best in Murloc comps because Murloc buffs (Deepwater Chieftain, Primalfin Lookout) apply to it, plus it has Venomous (kills anything it touches). Build toward a Murloc late-scaler comp (Greymist Infiltrator T4 lift_late=+0.165) with the Amalgam as a flex piece.

---

### 14. King Mukla — avg_place 3.975 | w% 15.5 | t4% 65.6 | sg −0.09 | Best tribe: ELEMENTAL (−0.20)
**HP:** "Bananarama: At the start of each turn, get 2 Tavern Dish Bananas (+2/+2 each) and give everyone else one."
Every turn Mukla gets +4/+4 worth of stats for free and forces opponents to hold a suboptimal banana.
**Winning line:** Use bananas on Elemental minions to maximize the Invocation synergy (Elementals already benefit from spell-casting). By turn 10, free banana buffs amount to ~40 total attack/health added to the board. ELEMENTAL is the strongest tribe with the biggest impact gap (−0.20 vs next-best −0.07) — the banana spam on Invocation targets is exceptionally efficient.

---

### 15. Infinite Toki — avg_place 3.982 | w% 17.0 | t4% 61.2 | sg −0.15 | Best tribe: ELEMENTAL (−0.07)
**HP:** "Temporal Tavern: Refresh the Tavern. Include two minions from a Tier higher than yours."
Toki's refresh includes two minions from the tier above — powerful for finding higher-tier combo pieces before leveling.
**Winning line:** Use Temporal Tavern on turns 2–5 to find key T3–T5 Elemental pieces (Desert Duelist, Gentle Djinni, Thunder Knight lift_late=+0.111) before reaching their native tier. The earlier you find comp-defining pieces, the more Invocations you can cast on them. ELEMENTAL synergizes because Invocation targets are T2–T5 and Toki can find them a turn early.

---

## Comps

Tier list source: bg-lab.jp (Dec 2026, aggregates Firestone/HSReplay/player votes). Minion lift values from local minions.csv. Early/late classification cross-checked against lift_early / lift_late.

---

### A-Tier Comps

**1. Catacomb Crasher Activate Undead** (A-tier 8.9/10)
- **Tribe:** Undead
- **Core minions:** Catacomb Crasher (T6, lift_early=−0.373, lift_late=−0.032), Titus Rivendare (T5, lift_early=+0.081), Scaretaker (T4, lift_early=−0.716)
- **Engine:** Activate Scaretaker's Deathrattle via Catacomb Crasher trigger, permanently buffing all minions. Titus doubles the trigger.
- **Tempo vs scaling:** **Late-scaling.** Catacomb Crasher and Scaretaker both have strong negative lift_early values — these pieces do nothing alone and are dead until the full combo is assembled. The comp needs turns 8–10+ to deliver payoffs. Data confirms: lift_early=−0.373 for the namesake piece.

**2. Growing Ooze Aberrations** (A-tier 8.8/10)
- **Tribe:** Aberration + Deity
- **Core minions:** Growing Ooze (new S15 minion, not in minions.csv), Aberration Deities (C'Thun/Y'Shaarj/N'Zoth), Sickly Ooze (T4, lift_early=+0.812), Ominous Ooze (T5, lift_early=+0.876)
- **Engine:** Collect and discard Growing Oozes; each Growing Ooze sold/discarded scales surrounding Aberrations and feeds the Deity counter. N'Zoth fires fastest (3 Aberration deaths).
- **Tempo vs scaling:** **Early-to-mid tempo with late compounding.** Sickly Ooze and Ominous Ooze are top-5 early_tempo minions in the pool. The Deity component is a one-time mid-game spike, while the Growing Ooze chain continues to accumulate. Drest'agath is the natural hero for this comp (sg=+0.15).

**3. Timewarped Clan Trainer** (A-tier 8.5/10)
- **Tribe:** Neutral (Timewarped)
- **Core minions:** Timewarped Clan Trainer (Timewarped card, not in Bob's tavern — only acquirable via Chronum at Turns 6/9)
- **Engine:** Keep two Clan Trainers; repeatedly Activate to double their stats. Doubles compound rapidly.
- **Tempo vs scaling:** **Late-scaling.** The Trainers are only available at Turns 6 and 9 via the Timewarped Tavern. Full power requires both trainers assembled and activated repeatedly in the second half of the game. Heroes with Timewarped advantages (Morchie, Murozond, Eternus) execute this comp more reliably.

**4. Bounty Evoker / Bounty Pirates** (A-tier 8.5/8.0/10)
- **Tribe:** Dragon + Pirate
- **Core minions:** Fire-forged Evoker (T6 Dragon, lift_early=+0.450, curve=early_tempo), Proud Privateer or other Pirate Bounty casters
- **Engine:** Cast Bounty spells to trigger Fire-forged Evoker's Start of Combat buffs; Pirates double-dip by scaling from spell casts.
- **Tempo vs scaling:** **Early-to-mid tempo.** Fire-forged Evoker is classified as early_tempo (lift_early=+0.450). Bounty spells are T2–T5, available early. This comp stabilizes fast and compounds through the mid-game.

**5. Bonus Keyword Elementals** (A-tier 8.0/10)
- **Tribe:** Elemental
- **Core minions:** Desert Duelist (T6, lift_early=+0.478, early_tempo), Temple Keeper (T5 Neutral, lift_early=−0.166, filler)
- **Engine:** Cast Elemental Invocations (T2–T5, cost 1 gold each) to repeatedly grant Bonus Keywords; Desert Duelist scales with each keyword granted.
- **Tempo vs scaling:** **Primarily late-scaling, with early access.** Desert Duelist itself is a T6 minion; the Invocations are available from T2 onward. The comp scales throughout the game but requires Desert Duelist in play — which means mid-to-late comp. King Mukla (#14) and Rakanishu are the natural heroes.

---

### B-Tier Comps

**6. Deathrattle Elementals / Land Upheaver** (B-tier 7.8/10)
- **Tribe:** Elemental
- **Core minions:** Land Upheaver (T6, lift_early=+0.364, early_tempo), Gentle Djinni (T5, lift_early=+0.289, early_tempo), Titus Rivendare (T5)
- **Engine:** Trigger Land Upheaver's Deathrattle with Titus to scale Elementals permanently.
- **Tempo vs scaling:** **Data says early_tempo; guides say late-scaling.** Both Land Upheaver and Gentle Djinni are classified early_tempo in minions.csv (high lift_early). The guide describes this as a "late-scaling" comp. The resolution: both pieces drive strong early boards independently (hence high lift_early) while also synergizing in the Deathrattle chain late game — this is an all-game comp with early strength. See Disagreements.

**7. Goldrinn Deathrattle Beasts** (B-tier 7.7/10)
- **Tribe:** Beast
- **Core minions:** Goldrinn the Great Wolf (T6, lift_early=+1.424, early_tempo — highest in pool), Monstrous Macaw (T4, lift_late=+0.106, late_scaler), Sewer Lord (T5, lift_late=+0.150, late_scaler)
- **Engine:** Goldrinn gives +1/+1 to all Beasts when it dies; Macaw triggers Deathrattles repeatedly for massive scaling.
- **Tempo vs scaling:** **Early pickup, late scaling.** Goldrinn has the single highest lift_early (+1.424) of any minion in the pool — it crushes early once found. But the final comp scales via Macaw + Sewer Lord which are late_scalers. Patch 37.2.2 buffed Beasts, suggesting this comp may be stronger post-balance.

**8. Divine Shield Mechs** (B-tier 7.6/10)
- **Tribe:** Mechanical
- **Core minions:** Defense Mechanism (T5, lift=−0.096, filler), Surging Sanctifier (T6, lift=−0.069, filler), Light Generator (T6, lift=−0.038, filler)
- **Engine:** Destroy and reapply Divine Shields to buff the board permanently.
- **Tempo vs scaling:** **Late-scaling.** All three core minions have negative lift in isolation (they do nothing alone). The comp requires finding all three pieces — typically late game. Post-37.2.2 Mech buffs may improve these numbers.

---

### Jeef / Tier7 Guidance

**Who Jeef is:** JeefHS is a top-ranked Hearthstone Battlegrounds player and the creator of the **Tier7** overlay, a data-driven in-game guide integrated into HSReplay.net. Tier7 surfaces real-time comp recommendations based on the current lobby state.

**Access limitations:** Both `hsreplay.net/battlegrounds/tier7/` and `hsreplay.net/battlegrounds/comps/` returned **HTTP 403 Forbidden** when fetched. JeefHS's YouTube VODs for Season 15 exist (a December 5, 2026 session at +3,276 MMR; a "HURANS SEASON 15 REVIEW" video) but video content is not accessible via automated fetch. The guidance below is reconstructed from search result snippets, third-party aggregators (coachityourself.com, hspulse.net), and the HSReplay comp page for Aberrations-Ooze — none of it is a direct quote from a Jeef VOD or article.

**Jeef/Tier7's S15 comp rankings** (inferred from Tier7-powered data surfaces, patch 37.2, ~344k games):

| Rank | Comp | Avg place | Top4% | Core minions |
|------|------|-----------|-------|--------------|
| 1 | Aberration Ooze | 2.93 | 77.8 | Ominous Ooze, Titus Rivendare, Shambling Shadowfiend, Faceless Necromancer |
| 2 | Undead Overflow (Catacomb Crasher) | 3.14 | 71.7 | Catacomb Crasher, Titus Rivendare, Scaretaker, Wintergrasp Ghoul |
| 3 | Elemental Deathrattle | 3.15 | 77.2 | Land Upheaver, Gentle Djinni, Titus Rivendare |
| 4 | Quilboar Bonus Keyword | 3.18 | — | Earthsong Shaman, Sanguine Refiner, Temple Keeper |
| 5 | Pirate Bounty | 3.20 | — | Fire-forged Evoker, Proud Privateer |

**Key inferences from search-result descriptions:**
- **Aberration Ooze** strategy: generate Growing Oozes via Ominous Ooze, re-board them via Faceless Necromancer, discard via Shambling Shadowfiend to continuously stack Aberration deaths and feed the N'Zoth Deity counter. Jeef/Tier7 describes this as the strongest S15 comp at 2.93 avg place — consistent with our local data showing Sickly Ooze (lift_early=+0.812) and Ominous Ooze (lift_early=+0.876) as the top two early_tempo minions.
- **Catacomb Crasher** is the #2 comp per Tier7-powered data (3.14), which agrees with bg-lab's A-tier 8.9/10 rating and our model's late-scaling classification.
- **Elemental Deathrattle** at 3.15 avg place with 77.2% top4 (the highest top4 rate of any comp) aligns with our Disagreement #1: Land Upheaver and Gentle Djinni carry the board early *and* late.
- Jeef's Early Access Challenge participation (Dec 1, 2026) means his initial meta assessments shaped the Tier7 overlay's first week of Season 15 recommendations.

**Caveat:** Because Tier7 and HSReplay comps both returned 403, the comp rankings above cannot be verified as the current Tier7 output. They may reflect snapshot data from aggregators and could differ from the live Tier7 rankings.

---

## Disagreements

The following are cases where public tier lists and local placement data contradict each other. **Data wins when in conflict.**

**1. Deathrattle Elementals — "late-scaling" vs data says early_tempo**
bg-lab and multiple guides describe Land Upheaver / Gentle Djinni as a late-scaling comp. Our minions.csv shows both Land Upheaver (lift_early=+0.364) and Gentle Djinni (lift_early=+0.289) classified as early_tempo. These minions independently add board value early regardless of the full combo. Resolution: this is an all-game comp with early-game flexibility that the "late-scaling" label undersells. Players who pick up Land Upheaver early (turns 4–6) and transition into the Deathrattle engine outperform those who wait.

**2. Devilish Distractor — guide calls it B-tier core; data calls it a trap**
The "Tavern Spell Buff Demons" B-tier comp lists Devilish Distractor as a core piece. Our model classifies it as a **trap** (lift=−0.135, curve=trap — meaning high play rate but below-average outcomes). This suggests the Demons-consume-tavern-buffed-minions line is weaker than it appears. Players who lean into this comp on the strength of Distractor alone underperform. The comp likely requires a specific supporting cast that is not always available.

**3. Eclectic Musician — extremely high lift_early (+0.996) but overall negative lift (−0.152)**
Eclectic Musician (T5 NEUTRAL) has the second-highest lift_early in the entire pool — suggesting players who buy it early see strong immediate results. Yet its overall lift is −0.152 (below baseline), and bg-lab rates the Eclectic Musician menagerie comp C-tier (6.7/10). This is a classic "looks great when you find it early, then can't complete the comp" card. The public C-tier rating aligns with the negative overall lift. Do not hold Eclectic Musician past turn 8 hoping the comp comes together.

**4. Scaled Sovereign Dragons — B-tier 7.7/10 but negative data lift**
Scaled Sovereign (T6 DRAGON) shows lift=−0.088, lift_early=−0.179 — below baseline in both windows. bg-lab gives the comp a 7.7/10 B-tier. This is likely because the comp requires Drakkari Enchanter (lift=+0.093 overall) + the Dragonstorm spell (avg_place 2.931) to deliver. Scaled Sovereign in isolation underperforms, but as the target of repeated Dragonstorm casts it compounds quickly. The lift metric doesn't capture conditional combo value. Buy Scaled Sovereign only when you have Drakkari Enchanter + Dragonstorm lined up.

**5. Nether Drake — high lift_early (+0.518) but terrible overall lift (−0.21)**
Nether Drake (T5 DRAGON) is classified early_tempo but has the most negative overall lift of any early_tempo minion (−0.21). It provides strong early board presence but falls off sharply late (lift_late=−0.276). Public Dragon guides occasionally include it as a tempo piece, but placement data says don't transition into Nether Drake as a late-game carry. It is a temporary early hold, not a comp piece.

**6. Hardy Felhound — Resilient Demons data vs comp potential**
Hardy Felhound (T2 DEMON) is the flagship Resilient Demon. Its lift=−0.200 and lift_early=−0.297 place it among the worst-performing T2 minions. This suggests Resilient Demons (the new keyword hook) have not yet produced a strong early comp. The deficit may shrink with 37.2.2 buffs but the current data does not support playing Hardy Felhound as an early cornerstone.

---

## Sources

### Local data files
- `../../data/hsbg/processed/heroes.csv` — hero placement statistics, 159k data points, Firestone/Zerotoheroes, patch 37.2, 2026-12-13
- `../../data/hsbg/processed/minions.csv` — minion lift values, curve classifications, tribe data
- `../../data/hsbg/processed/hero_tribe.csv` — per-hero tribal impact on avg placement
- `../../data/hsbg/processed/spells.csv` — Tavern spell stats including Elemental Invocations
- `../../data/hsbg/processed/models.json` — quantitative models (M1–M6) and sanity checks

### Public sources
- [Blizzard Early Look: Patch 37.2 Battlegrounds Season 15](https://hearthstone.blizzard.com/en-us/news/24316976/an-early-look-at-patch-372-battlegrounds-season-15-2v2-tavern-brawl-and-more)
- [Blizzard Patch 37.2 Live Notes](https://news.blizzard.com/en-us/article/24315645/patch-37-2-is-now-live-battlegrounds-season-15-new-event-and-more)
- [hsbg.cards patch 37.2 notes](https://hsbg.cards/patch-notes/37.2) — detailed mechanic breakdown including Deity threshold changes
- [AccountShark: BG Season 15 Mechanics Guide](https://accountshark.net/blog/hearthstone-patch-37-2-battlegrounds-season-15-warped-empire-resilient-mission-2v2-tavern-brawl-free-event-cards) — Resilient, Mission, Invocation spell details
- [bg-lab.jp Comp Tier List](https://bg-lab.jp/en/tier-list) — A/B/C tier comps with ratings, core minions, strategies
- [bg-lab.jp Patch 37.2 Comps](https://bg-lab.jp/en/patches/37.2/decks) — comp descriptions per patch
- [bg-lab.jp Patch Notes 37.2.2](https://bg-lab.jp/en/patches) — 37.2.2 balance summary (67 buffs, 31 nerfs, 43 adjustments)
- [MaxCrit Season 15 Overview](https://maxcrit.com/news/hearthstone-37-2-battlegrounds-season-15) — Mission mechanic examples
- [Gamereactor: BG Season 15 Announcement](https://www.gamereactor.eu/hearthstone-patch-37-2-battlegrounds-season-15-warped-empire/) — season overview
- [zero1.gg: Season 15 Heroes](https://zero1.gg/news/hearthstone-battlegrounds-season-15-warped-empire-patch-37-2) — new hero details
- [HSReplay Tier7 for Battlegrounds](https://hsreplay.net/battlegrounds/tier7/) — JeefHS's data-driven Battlegrounds overlay; returned HTTP 403, no content retrieved
- [HSReplay Battlegrounds Comps Season 15](https://hsreplay.net/battlegrounds/comps/) — public comp rankings powered by Tier7; returned HTTP 403, no content retrieved
- [HSReplay Aberrations-Ooze Comp](https://hsreplay.net/battlegrounds/comps/109/aberrations-ooze) — specific comp page (search-result snippet only; not fetched directly)
- [coachityourself.com BG Comps Patch 37.2](https://coachityourself.com/bg/comps) — third-party aggregator of Tier7/HSReplay comp stats; avg placement and top4% figures for top comps
- [JeefHS December 5 2026 VOD (+3,276 MMR)](https://www.youtube.com/watch?v=PvQk9liVWfk) — Season 15 gameplay VOD; video content not accessible via automated fetch
- [HURANS SEASON 15 REVIEW by JeefHS](https://www.youtube.com/watch?v=z4WIPGRcC4g) — JeefHS reviews a Season 15 player's games; video content not accessible via automated fetch
