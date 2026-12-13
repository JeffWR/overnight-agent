# Season 15 Warped Empire Battlegrounds Playbook
## Patch 37.2 + 37.2.2 (December 2026)

---

## Summary

Season 15 introduced three new keywords (Resilient, Mission, Elemental Invocation), replaced Trinkets with the returning Timewarped Tavern system (Turns 6 and 9, Chronum currency), and reworked the Deity/Aberration subsystem. Two new heroes shipped at launch (Eternus, Vanessa the Ringleader) alongside a third wave of Dark Gift aberration heroes. Per the Firestone placement data (159K+ games), **Aberration Ooze is the strongest comp** (avg place 2.93, 77.8% top-4), followed by Undead Overflow and Elemental Deathrattle. **C'Thun and Drest'agath lead the hero rankings** by avg_place_shrunk. The data flags a critical anomaly: win_pct and avg_place have only −0.107 correlation this season, meaning high win-rate heroes (Gallywix, Cenarius) may be trap picks for placement-focused players. Patch 37.2.2 (Dec 10) buffed Beasts, Mechs, and Elementals while nerfing Undead, Quilboar, Pirates, Aberrations, and Dragons across 134 adjustments.

---

## Assumptions

1. **Data source**: hero stats from `../../data/hsbg/processed/heroes.csv` and `minions.csv` built from Firestone API snapshots at `2026-12-13T00:29:29` (heroes.csv: mmr-100 159,631 games, mmr-25 41,503 games). These reflect the state after the 37.2.2 balance patch of Dec 10.
2. **avg_place_shrunk** is the shrinkage-adjusted placement metric (corrects for small sample heroes); used for all hero rankings. Lower is better.
3. **skill_gap** = avg_place (overall) − avg_place_top25 (at top-25% MMR). Positive means the hero rewards skill (top players do better); negative means the hero underperforms in expert hands (possibly due to pick-avoidance or lobbies being harder at high MMR).
4. Comp data, public tier lists, and mechanic descriptions are sourced from hsbg.cards, coachityourself.com, bg-lab.jp, hspulse.net, and Blizzard's own preview article (all linked in Sources).
5. Where placement data contradicts public guide claims, the data is treated as authoritative; discrepancies are flagged in the Disagreements section.
6. Sample sizes below ~700 games (e.g., Kerrigan 357, Professor Putricide 299, Millhouse 208) carry wide 95% CIs and should be treated as directional only.

---

## Mechanics

### Resilient
A minion with **Resilient** takes half damage (rounded up) when attacked. It replaces Stealth in the Bonus Keyword pool, making it accessible as a random keyword from Bubble Gunner or Enhance-o Mechano. Resilient favors large-health minions in mid-game board stalls because even repeated attacks are dampened. **Tempo impact**: moderate defensive bonus in turns 5–9 when boards are trading; it does not scale health, so it loses value once opponents' attack values far exceed the minion's health. Hardy Felhound (T2 Demon) is the first Resilient minion in the pool — its lift is −0.20 (classified as filler/trap; the keyword alone doesn't make it worth buying).

### Mission
**Mission** minions have a one-time goal that grants a permanent reward on completion. Progress requires the minion to be in play; tripling a Mission minion resets the counter but preserves partial progress. Examples from minions.csv:

| Minion | Tier | Mission | Reward |
|---|---|---|---|
| Scarlet Survivor | 1 | Reach 6 Attack | Permanent Divine Shield |
| Patron Gatherer | 1 | Fill warband | +2/+1 to all minions |
| Ambitious Cannoneer | 2 | End turn at 6+ Attack | +1 max Gold |
| Obsessive Artisan | 2 | Buy 5 cards | Discover Tier 4 minion |
| Bot Launcher | 3 | 5 friendly minions lose Divine Shield | Two random Magnetic Mechs |

**Tempo impact**: Mission minions tend to pay off in mid-game (turns 4–8). Scarlet Survivor and Patron Gatherer show near-average placement in turn-1 buys (−0.016 and −0.053 vs. avg_t1_buy baseline), so they are mediocre openers. The Ambitious Cannoneer mission (extra max Gold) is a strong economic engine when completed.

### Elemental Invocation Spells
Four dedicated Tavern spells that give flat stats to any minion, plus a Bonus Keyword until next turn if the target is an Elemental:

| Spell | Tier | Cost | Stats | Elemental Bonus |
|---|---|---|---|---|
| Invocation of Earth | 2 | 1 | +3/+3 | Taunt until next turn |
| Invocation of Fire | 3 | 1 | +4/+4 | Reborn until next turn |
| Invocation of Air | 4 | 1 | +5/+5 | Windfury until next turn |
| Invocation of Water | 5 | 1 | +6/+6 | Divine Shield until next turn |

Average placements for these spells range from 2.849 (Water) to 2.919 (Earth), all well below the 3.1+ baseline for typical spells — they are among the strongest spells in the pool at their tier. `Command the Elements` (T5, 3g) collects all four at once, avg_place 2.707. **Tempo impact**: at 1 Gold per cast these are extreme value for Elemental builds and usable as generic stat injection on any minion; they convert Elemental boards from "scaling slowly" to "snowballing early."

### Timewarped Tavern (Turns 6 and 9)
On **Turn 6** (Minor Timewarp) and **Turn 9** (Major Timewarp), a separate Timewarped Tavern opens with 70+ Warped Empire-themed cards that cannot be found in Bob's normal pool. Players spend **Chronum** currency to buy from it. The Minor and Major pools differ in power level.

- **Morchie** hero power: "On Turn 5, visit the Minor Timewarp" (arrives one turn early). avg_place_shrunk 3.951, ranked #11.
- **Murozond, Unbounded**: "On Turn 8, visit the Major Timewarp." avg_place_shrunk 3.911, ranked #8.
- **Eternus** hero power: "Skip Turn 1 to visit Major Timewarp instead." avg_place_shrunk 4.131 — below median despite the high-value Timewarped start, likely because skipping Turn 1 and locking purchases until 45 Gold is spent creates early HP loss.

**Strategic implication**: the Timewarp visits shift the comp-finding phase to specific turn windows rather than continuous tavern rolls, rewarding players who have a plan before Turn 6 arrives.

### Deity / N'Zoth Aberrations
Deities (C'Thun, Y'Shaarj, N'Zoth) are Tier 7 aberrations that awaken when enough friendly Aberrations die each combat:
- **C'Thun and Y'Shaarj**: require **4** friendly Aberration deaths per combat.
- **N'Zoth**: now requires only **3** deaths (changed this season), making it easier to awaken mid-game.
- Deities now **summon where the most recent Aberration died**, changing positioning strategy (place your Aberration minion where you want the Deity to appear in the attack order).

This change benefits N'Zoth-aberration builds at all stages; combined with Ominous Ooze (T5, lift_early +0.876) and Sickly Ooze (T4, lift_early +0.812) as early tempo bodies, the Aberration comp can build an effective mid-game board while working toward the Deity awakening in the late game.

---

## Heroes

Top 15 heroes ranked by avg_place_shrunk (lower = better). Data: `heroes.csv`, Firestone mmr-100, patch 37.2.2.

### 1. C'Thun — 3.779 ★
**HP**: "At end of turn, give a friendly minion +1/+1. Repeat 0 times. (Improves each turn!)" | 10 armor | 1,562 games  
**Stats**: win 16.2%, top4 67.5%, skill_gap −0.14 | Best tribe: PIRATE (no measurable impact at −0.06)

The snowballing HP trades early power for compounding late-game stats. By turn 10+ the buff hits a minion 9+ times each turn. **Line**: stabilise with early Aberration tempo bodies (Sickly/Ominous Ooze), then point the cumulative buff at your scaling minion (Shambling Shadowfiend or a Pirate gold-generator). The negative skill_gap suggests high-MMR players do not get more out of C'Thun — his power is accessible but not deep.

### 2. Drest'agath — 3.789 ★ (new S15)
**HP**: "Incubate — Discard a card to get a random Aberration." | 10 armor | 1,532 games  
**Stats**: win 18.3%, top4 66.1%, skill_gap +0.15 | Best tribe: PIRATE (−0.08)

The only top-15 hero with a positive skill_gap, meaning expert players measurably out-perform the population average. The HP converts economy into Aberration density; skilled players maximize this by discarding low-value spells or duplicate cards. **Line**: heavy-discard opener → stack Aberrations → awaken Deity or pivot to Ominous/Sickly Ooze chain. Best tribe label (PIRATE) may reflect that Pirates provide cheap discard fodder.

### 3. Cariel Roame — 3.826
**HP**: "Give 1 random friendly minion +1/+1. Passive: After each combat, choose an improvement." | 10 armor | 1,606 games  
**Stats**: win 15.1%, top4 65.0%, skill_gap **−0.32** | Best tribe: QUILBOAR (−0.06)

The highest top-4% in the top-10 (65.0%) and third best avg_place, but the **worst skill_gap in the top 15** (−0.32). Expert players do 0.32 placement spots worse than the population. This strongly implies her stats are inflated by casual-player selection: she is easy to pilot (passive improvements add up with zero decision cost) but sub-optimal in skilled lobbies. **Line**: Quilboar Blood Gem build — the HP's permanent buff fires every turn and compounds nicely onto a Quilboar board where minions already self-buff.

### 4. Nightmare Lord Xavius — 3.883 (new S15)
**HP**: "Every 4 turns, Discover a minion with a Dark Gift." | 6 armor | 3,492 games  
**Stats**: win **20.3%**, top4 61.5%, skill_gap −0.09 | Best tribe: UNDEAD (−0.05)

Highest win percentage of the top 15 (20.3%), but only #4 in avg_place — a preview of the win-rate anomaly discussed in Disagreements. Dark Gift minions are enhanced versions of pool minions that only Xavius can find. **Line**: pivot into whichever tribe the best Dark Gift minion represents (often Undead or Aberration), use the Discover cadence to anchor a mid-game composition before the Timewarp visits fill gaps.

### 5. Patchwerk — 3.892
**HP**: "All Patched Up — Start with 30 extra Health." | 0 armor | 1,981 games  
**Stats**: win 13.1%, top4 63.8%, skill_gap −0.14 | Best tribe: UNDEAD (−0.09)

No active hero power — the 30 extra HP is the entire value proposition. It converts the early game into a free exploration period (can afford to lose rounds 1–5) and transitions into a full Undead build. **Line**: use the health buffer to skip one or two early tavern upgrades, rush Tier 4 for Catacomb Crasher/Scaretaker, and play Undead Overflow. The 63.8% top-4 rate without any scaling HP reflects how much the BG meta punishes early health loss.

### 6. Tras'tath, Soul Parasite — 3.904 (new S15)
**HP**: "At the start of the game, Discover a Tier 5 minion with a Dark Gift. It unlocks on Turn 7." | 15 armor | 3,298 games  
**Stats**: win 18.6%, top4 62.6%, skill_gap −0.15 | Best tribe: PIRATE (−0.09)

The guaranteed Dark Gift Tier 5 at Turn 7 is essentially a free mid-game pivot piece. 15 armor compensates for the locked card. **Line**: decide before Turn 7 what tribe the unlocked card enables; build toward that tribe in turns 1–6 knowing you have a free power spike on Turn 7. Pirates are the most common synergy (Crooked Banker late scaler + Blade Collector).

### 7. A.F. Kay — 3.908
**HP**: "Skip your first two turns, then Discover a minion from Tier 3 and Tier 4." | 13 armor | 3,058 games  
**Stats**: win 15.5%, top4 62.8%, skill_gap −0.02 | Best tribe: MURLOC (−0.05)

Two free Tier 3 and Tier 4 minions at the start of turn 3 creates an immediate mid-game board with zero early investment. The 13 armor mitigates the first two rounds of damage. **Line**: take the Tier 4 minion that best anchors a late-scaling comp (Greymist Infiltrator for Murloc, Crooked Banker for Pirate) and play around it. Best tribe is Murloc, consistent with Greymist Infiltrator being the strongest late-scaler in the tribe (lift_late +0.165).

### 8. Murozond, Unbounded — 3.911
**HP**: "On Turn 8, visit the Major Timewarp." | 12 armor | 2,887 games  
**Stats**: win 19.5%, top4 61.2%, skill_gap −0.11 | Best tribe: PIRATE (−0.10)

The free Major Timewarp access on Turn 8 provides a large selection of Season 15 Warped Empire minions. This is the same event Eternus gets on Turn 1 but Murozond gets it free without locking. **Line**: play a standard Pirate board turns 1–7, then use the Timewarp to find the specific scaling piece missing from the comp (Scaled Sovereign for Dragons, or high-tier Aberration).

### 9. Dancin' Deryl — 3.930
**HP**: "When you play a minion, give it a +1/+1 hat that passes to a friendly minion when sold." | 18 armor | 1,547 games  
**Stats**: win 13.5%, top4 64.5%, skill_gap −0.08 | Best tribe: PIRATE (−0.09)

The hat mechanic transfers stacked stats to any minion on sell, enabling enormous stat concentrations. 18 armor is among the highest in the pool — suggesting Blizzard rates this hero as strong enough to need a large handicap. **Line**: sell and rebuy cheap minions repeatedly to stack the hat onto one scaling Pirate (Crooked Banker or Blade Collector). The 64.5% top-4 rate is the second-highest in the top 10, confirming this is a consistently top-4 hero rather than a 1st-place lottery.

### 10. Vanessa the Ringleader — 3.944 (new S15)
**HP**: "Strategic Edge — Discover a Tier 1 minion. (Improved by each minion you've bought this turn!)" | 15 armor | 7,097 games  
**Stats**: win 14.6%, top4 60.8%, skill_gap −0.01 | Best tribe: PIRATE (−0.07)

Largest sample in the top 10 (7,097 games), giving high confidence in the 3.944 avg. The HP scales its own Discover pool with how many minions you've bought, rewarding heavy-buy turns. **Line**: exploit high-buy turns (Kael'thas Coin, Morchie Timewarp turn) to get T1 minions for free or near-free that fit your comp. Pirates pair well because buyback loops are natural to the tribe.

### 11. Morchie — 3.951
**HP**: "Warped Conflux — On Turn 5, visit the Minor Timewarp." | 7 armor | 3,208 games  
**Stats**: win 19.5%, top4 60.7%, skill_gap −0.07 | Best tribe: DRAGON (−0.07)

Arrives at the Minor Timewarp one turn early (turn 5 vs. all players' turn 6). This window gives an extra turn to find a Warped Empire Dragon piece. Best tribe is Dragon, consistent with the Fire-forged Evoker (lift_early +0.45) and Dragonstorm spell (avg_place 2.931) being Dragon pillars. **Line**: Dragon Dragonstorm — secure Fire-forged Evoker for early tempo, upgrade to Scaled Sovereign at Tier 4–5, stack Dragonstorm end-of-turn buffs.

### 12. Thorim, Stormlord — 3.963
**HP**: "Passive — At start of game, Discover Tier 7 minion to get after spending 60 Gold." | 15 armor | 3,027 games  
**Stats**: win 18.6%, top4 60.3%, skill_gap 0.00 | Best tribe: DEMON (−0.06)

The guaranteed Tier 7 at 60 Gold (around turns 10–12 at standard spend) means you know your win condition before the game starts. Best tribe Demon with Champion of Sargeras (Tier 7 Demon, lift all_game +0.193) being the most common destination. **Line**: identify the Tier 7 reward, build a Demon board with Tichondrius (lift_early +1.414) for early tempo, then reach 60 Gold with health to spare.

### 13. The Curator — 3.964
**HP**: "Menagerist — Start with a 2/2 Amalgam with Venomous and all minion types." | 16 armor | 977 games  
**Stats**: win 15.3%, top4 63.7%, skill_gap −0.01 | Best tribe: MURLOC (−0.07)

The Amalgam counts as every tribe, enabling Murloc synergy cards like Deepwater Chieftain and Shoalfin Mystic immediately. 63.7% top-4 rate is excellent. **Line**: Murloc midrange — use the Amalgam as an Amalgam body that benefits from Murloc buffs, pivot toward Greymist Infiltrator for late scaling, and use Shoalfin Mystic (sell-for-spells) for spell generation.

### 14. King Mukla — 3.975
**HP**: "Bananarama — At start of each turn, get 2 Tavern Dish Bananas (+2/+2 each). Give everyone else 1." | 16 armor | 619 games  
**Stats**: win 15.5%, top4 65.6%, skill_gap −0.09 | Best tribe: ELEMENTAL (−0.20)

The highest top-4% in the entire top 15 (65.6%) with a small sample. The banana economy generates 2 free +2/+2 spells per turn, turning any build into a spell-rich environment. **Best tribe is ELEMENTAL (−0.20 impact)**, which is counter-intuitive — guides often push Quilboar for Blood Gem synergy, but the data says Elementals outperform. Invocation spells from Bob's pool plus free Bananas create a powerful spell-stacking combination for Elementals. **Line**: Elemental board with Thunder Knight (lift_late +0.111) and Dune Dweller, use Bananas plus Elemental Invocations for rapid early-mid scaling.

### 15. Infinite Toki — 3.982
**HP**: "Temporal Tavern — Refresh the Tavern. Include two minions from a Tier higher than yours." | 15 armor | 1,680 games  
**Stats**: win 17.0%, top4 61.2%, skill_gap −0.15 | Best tribe: ELEMENTAL (−0.07)

The free refresh includes two minions from the next tier up, allowing early access to powerful mid-tier minions without leveling. Best tribe Elemental pairs with the ability to find Tier 3–4 Elemental pieces while still on Tier 2. **Line**: stay at a low tavern tier longer than normal, use the extra-tier refreshes to find Tier 4 Elementals (Thunder Knight, Desert Duelist for lift_early +0.478) early, then level to match them.

---

## Comps

The following comps are drawn from public tier lists (coachityourself.com, hspulse.net, bg-lab.jp) cross-referenced against minions.csv lift data. `lift_early` / `lift_late` from minions.csv confirm the tempo classification where data is available.

### 1. Aberration Ooze (S-tier)
**Avg place**: 2.93 | **Top-4**: 77.8% | **Games**: 45,601 | **Source**: coachityourself.com, hspulse.net

| Core Minion | Tier | Role | lift_early | lift_late |
|---|---|---|---|---|
| Sickly Ooze | 4 | Early tempo body | **+0.812** | — |
| Ominous Ooze | 5 | Payoff body | **+0.876** | — |
| Faceless Operative | 4 | All-game value | — | **+0.182** (all_game) |
| Shambling Shadowfiend | 5 | Late scaler | — | **+0.140** |
| Titus Rivendare | 6 | Deathrattle amplifier | — | — |

**Engine**: Oozes gain +3/+3 whenever an adjacent Aberration dies; with two Oozes flanking a sacrificial body they stack fast. Shambling Shadowfiend perma-buffs all minions each time an Aberration dies. N'Zoth (Deity) awakens after 3 Aberration deaths, adding a Tier-7 swing in late combats.  
**Classification**: **Early-tempo into mid/late snowball.** Ooze lift_early values (+0.812, +0.876) are among the highest in the entire pool — this comp wins early rounds and continues to scale. Minions.csv classifications: early_tempo (Ominous/Sickly), late_scaler (Shadowfiend).

### 2. Undead Overflow (S-tier)
**Avg place**: 3.14 | **Top-4**: 71.7% | **Games**: 48,222 | **Source**: coachityourself.com, hspulse.net

| Core Minion | Tier | Role |
|---|---|---|
| Catacomb Crasher | 5 | Deathrattle value engine |
| Scaretaker | 4 | Buff-on-death trigger |
| Titus Rivendare | 6 | Double deathrattles |

**Engine**: Deathrattle chain summons overflow tokens, which die and re-trigger Scaretaker's permanent attack buff to the whole board. Forsaken Weaver (T6 Undead, lift_early +0.612) provides early stabilization.  
**Classification**: **Late-scaling.** Needs Tier 5–6 pieces to function; early game is weak. Goldrinn's Blessing spell (T4, avg_place 3.007) can supplement if Beasts are mixed in.

### 3. Elemental Deathrattle (A-tier)
**Avg place**: 3.15 | **Top-4**: 77.2% | **Games**: ~8K | **Source**: coachityourself.com

| Core Minion | Tier | Role |
|---|---|---|
| Land Upheaver | 5 | Deathrattle buff-all |
| Gentle Djinni | 5 | Chain deathrattle trigger |
| Titus Rivendare | 6 | Doubler |

**Engine**: Land Upheaver's deathrattle buffs all friendly Elementals; Djinni chains triggers. Elemental Invocation spells (avg_place 2.849–2.919) pump individual Elementals with on-curve stats each turn.  
**Classification**: **Late-scaling.** Small sample (8K games) warrants caution; may be refined further as Season 15 matures.

### 4. Dragon Dragonstorm (A-tier)
**Source**: bg-lab.jp (Fire-forged Evoker, Scaled Sovereign comps), hsreplay.net

| Core Minion | Tier | Role | lift_early |
|---|---|---|---|
| Fire-forged Evoker | 6 | Early tempo | **+0.450** |
| Scaled Sovereign | 4 | Scaling pivot | — |
| Nether Drake | 5 | Early tempo | **+0.518** |

**Engine**: Dragonstorm spell (T6, 3g, avg_place 2.931) gives all Dragons "+2/+2 at end of turn" permanently once you buy it. Fire-forged Evoker (lift_early +0.450) and Nether Drake (lift_early +0.518) hold the board until Dragonstorm is found.  
**Classification**: **Late-scaling with early-tempo support.** End-of-turn Dragonstorm buff compounds geometrically; a 6-Dragon board with Dragonstorm doubles in stats every few turns.

### 5. Quilboar Bonus Keyword (B-tier)
**Source**: hspulse.net, bg-lab.jp

| Core Minion | Tier | Role | lift_early | lift_late |
|---|---|---|---|---|
| Sanguine Refiner | 5 | Early scaler | **+0.516** | — |
| Voidtouched Geopriestess | 5 | Late payoff | — | **+0.180** |
| Brutal Bristlethorn | 4 | Late scaler | — | **+0.157** |

**Engine**: Blood Gems stack keywords via Earthsong Shaman; Sanguine Refiner buffs a Quilboar for each keyword; Voidtouched Geopriestess scales all Quilboar permanently late game.  
**Classification**: **Mid-to-late scaler.** Sanguine's lift_early (+0.516) means the comp has early presence; Voidtouched and Brutal Bristlethorn carry late. 37.2.2 nerfed Quilboar — impact on this comp is TBD.

### 6. Demon Tichondrius (B-tier)
**Source**: models.json early_tempo list, bg-lab.jp Demon comps

| Core Minion | Tier | Role | lift_early |
|---|---|---|---|
| Tichondrius | 6 | Payoff | **+1.414** |
| Wrath Weaver | 1 | Self-damage ramp | — |

**Engine**: Wrath Weaver's self-damage feeds Tichondrius (which gains stats from friendly Demon damage/deaths). Champion of Sargeras (T7 Demon, lift_all_game +0.193) is the win condition if running Thorim.  
**Classification**: **Early-tempo.** Tichondrius has the second-highest lift_early (+1.414) in the entire minions.csv. The comp can dominate early rounds decisively; it must hold that lead as other comps scale past it in the late game. 37.2.2 nerfed Demons.

### 7. Pirate Bounty (B-tier)
**Source**: hspulse.net (rank 5), bg-lab.jp

| Core Minion | Tier | Role | lift_late |
|---|---|---|---|
| Crooked Banker | 4 | Late scaler | **+0.146** |
| Blade Collector | 4 | Late scaler | **+0.118** |
| Sky Admiral Rogers | 6 | Payoff | — |

**Engine**: Bounty spells (Healthy/Hostile/Wealthy Bounty at T3) generate Gold and buffs; Crooked Banker scales Gold-generation into permanent minion stats late. Blade Collector buffs on Pirate buys.  
**Classification**: **Late-scaling.** Crooked Banker and Blade Collector both show near-zero lift_early and meaningful lift_late (+0.146, +0.118). 37.2.2 nerfed Pirates.

---

## Disagreements

### 1. Win-rate ≠ Average Placement (Anomaly Flagged by Data)
The sanity check in models.json shows correlation of only **−0.107** between win_pct and avg_place (expected < −0.7). Four heroes win more than 20% of games while averaging mediocre placements:

| Hero | Win% | Avg Place |
|---|---|---|
| Nightmare Lord Xavius | 20.3% | 3.83 |
| Alexstrasza | 20.5% | 4.05 |
| Trade Prince Gallywix | 21.6% | 4.20 |
| Forest Lord Cenarius | 20.8% | 4.25 |

**Verdict**: Win% is a **misleading metric for ranking heroes** this season. These heroes likely spike into 1st place occasionally but bleed out elsewhere. Any guide or tier list sorting primarily by win rate will mislabel Gallywix and Cenarius as top-tier when placement data says they are below average. **Use avg_place and top4% instead.**

### 2. Late Board Stats Don't Predict Better Placement
M1 model in models.json shows the late-board stats coefficient is **+0.039** (should be negative if late scaling improves placement). The sanity check explicitly flags this as FAIL. This likely means: (a) the sample in this patch is still early and late-game boards haven't fully diverged, or (b) there's survivorship bias (heroes that reach late game were already doing well). **Consequence**: don't assume a pure late-scaling comp is automatically better than an early-tempo comp just because late stats are higher.

### 3. King Mukla's Best Tribe Is Elemental, Not Quilboar
Most beginner-to-intermediate guides pair Mukla with Quilboar for Blood Gem synergy (extra stats per banana). The hero_tribe.csv data shows **ELEMENTAL yields −0.20 average placement improvement** (the strongest per-tribe impact for Mukla), vs Quilboar at approximately −0.05. The Invocation spell pool synergizes with Mukla's free Banana +2/+2 spells to turbocharge Elemental boards every turn. **Verdict**: data favors Elemental over Quilboar for Mukla; the Quilboar guide advice is not supported by placement data.

### 4. Cariel Roame Is Inflated by Casual Play
Cariel ranks #3 in avg_place_shrunk (3.826) with the **worst skill_gap in the top 15 (−0.32)**. Expert players do 0.32 placement spots worse with her than the population average. This discrepancy is consistent with casual players finding her passive improvement system easy to execute, while skilled players avoid her when better heroes are available. Public tier lists that rate Cariel A-tier or higher may be overrating her for experienced players.

### 5. Millhouse Manastorm + Pirate Outlier
M6_best_hero_tribe_pairs lists Millhouse + PIRATE at −2.35 placement impact, the most extreme value in the dataset. However, Millhouse has only **208 games** (0.066 pick_rate) — the smallest sample of any hero with enough data. This is almost certainly selection bias (only skilled players who plan the specific interaction pick Millhouse), not genuine hero-tribe strength. **Do not use this pairing as evidence that Pirates are universally strong with Millhouse.**

---

## Sources

- `../../data/hsbg/processed/heroes.csv` — hero placement stats, Firestone API, 2026-12-13
- `../../data/hsbg/processed/minions.csv` — minion lift/curve data, Firestone API, 2026-12-13
- `../../data/hsbg/processed/spells.csv` — spell avg_place data, Firestone API, 2026-12-13
- `../../data/hsbg/processed/models.json` — sanity checks, M1-M6 models, 2026-12-13
- [Hearthstone Patch 37.2 Early Look — Blizzard News](https://news.blizzard.com/en-us/article/24316976/an-early-look-at-patch-37-2-battlegrounds-season-15-2v2-tavern-brawl-and-more)
- [Season 15 Patch Notes — hsbg.cards](https://hsbg.cards/patch-notes/37.2)
- [Best BG Comps Season 15 — coachityourself.com](https://coachityourself.com/bg/comps)
- [HS Pulse BG Comps December 2026](https://hspulse.net/bg/comps)
- [Battlegrounds Lab S15 Comps — bg-lab.jp](https://bg-lab.jp/en/patches/37.2/decks)
- [Patch 37.2.2 Balance Notes — bg-lab.jp](https://bg-lab.jp/en/patches)
- [Season 15 Hero Tier List — Amalgadon.com](https://www.amalgadon.com/hero-tier-list-season-15)
- [Gamereactor: S15 Warped Empire overview](https://www.gamereactor.eu/hearthstone-patch-37-2-battlegrounds-season-15-warped-empire/)
- [IDC Games: S15 mechanics overview](https://idcgames.com/en/hearthstone/news/hearthstone-battlegrounds-season-15-warped-empire-brings-back-the-timewarped-tavern,-new-heroes-and-three-powerful-keywords-2026-11-24-07-40-14279)
