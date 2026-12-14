# Battlegrounds Session Profile — 2026-12-12

## Summary

Ten games played 16:10–20:35. Hero identity and placements from Power.log (ground truth). Two heroes were misnamed in the earlier video-only report: game 2 is **Silas Darkmoon** (not Elise), game 8 is **Kil'rek** (confirmed by hero_card TB_BaconShop_HERO_37_Buddy_G). Placements from Power.log; Firestone sidebar video may show ±1 error.

| # | Hero | Placement | Luck (wins) | MMR Δ |
|---|------|-----------|-------------|-------|
| 1 | Forest Lord Cenarius | 3rd | +1.44 | +214 |
| 2 | Silas Darkmoon | **1st** | −1.05 | **+300** |
| 3 | Pyramad | 3rd | −0.42 | +87 |
| 4 | Zephrys the Great | 2nd | 0 (data gap) | +200 |
| 5 | Mutanus the Devourer | 4th | +0.25 | +2 |
| 6 | Malygos | 3rd | −0.53 | +60 |
| 7 | Morchie | 2nd | 0 (data gap) | +141 |
| 8 | Kil'rek | **8th** | 0 (data gap) | −97 |
| 9 | Vanessa the Ringleader | **1st** | **−1.47** | +158 |
| 10 | Morchie | 2nd | +0.82 | unknown (last game) |

MMR deltas: G2, G3, G5 confirmed by `timeline10.json` `rating_delta`. G1, G4, G6 inferred from next-game `mmr_start` (differences of 214, 200, 60 respectively). G7 (+141) and G8 (−97) from Firestone sidebar visible in frame `f_11730.jpg`; G7+G8 net = 6769−6725 = +44 matches. G9 inferred: G10 starts at 6927, G9 at 6769 → +158. Total confirmed chain: 5862 + 214+300+87+200+2+60+141−97+158 = **6,927** = G10 start ✓.

**Average placement: 2.9** (all-lobby baseline ≈ 4.0–4.5). Top-4 rate: 90%. Net combat luck across games with reliable data: **−1.49 expected wins** below prediction.

---

## Assumptions

1. **Hero identity / placement**: Power.log is authoritative; it tracks `me_id` and final leaderboard state. The ±1 leaderboard-tag offset mentioned in the task spec can affect non-elimination placements; for games 2 and 9 (1st) and game 8 (8th) no ambiguity exists.
2. **Health**: `health_end` from Power.log is HP+armor tracked jointly. Where `health_end` is missing ("—"), the parser did not find a health-change TAG for that round.
3. **Sim win%**: OCR of Firestone battle-simulator overlay sampled every 10 s. Computed as `win + 0.5 × tie`. Rounds where the overlay wasn't visible or showed 0/100 extremes in early rounds may reflect deterministic boards or OCR gaps; these are marked "—" in the table.
4. **Luck**: `result_from_health − expected_win` per turn. Positive = won more than deserved; negative = lost more. Session-level `luck_total` from timeline is reliable only when most turns have both odds and health data; games 4, 7, 8 have OCR gaps.
5. **Loss attribution**: rounds with sim_win% < 40% that ended in a loss → **decision issue** (weak board). Rounds with sim_win% > 60% that ended in a loss → **luck issue**.
6. **Card impact**: assessed using M3 (card lift data from models.json) where available; otherwise inferred from sim-odds transition.
7. **G6 R6 parser note**: Power.log attributes 10 damage to R6, but timeline T6 shows a TIE result (+0.47 luck). The damage was from the R5 loss whose health-change TAG landed in the R6 time window. G6 R6 was a tie; the 10 HP drop happened in R5.

---

## Games

Column headers: **Rnd** = round, **T** = tavern tier, **HP** = health end (Power.log), **Dmg** = damage taken, **B+Sp** = minion buys + spell buys, **Sl** = sells, **Rr** = rerolls, **H↑** = hero power uses, **SimW%** = sim win% (W+0.5T), **Res** = result (W/T/L), **Luck** = actual−expected.

---

### Game 1 — Forest Lord Cenarius · 3rd Place · +214 MMR

**Start**: 16:10 | **Rounds**: 13 | **Starting HP**: 45 | **Tribe**: Elemental

Cenarius used spell synergy (Invocations of Air/Water/Fire/Earth) with active hero power (R1–R6, R11–R13). Reached tier 6 by R8 but rebuilt the board multiple times (R9: 9 sells/8 rerolls; R11: 10 sells/10 rerolls).

| Rnd | T | HP | Dmg | B+Sp | Sl | Rr | H↑ | SimW% | Res | Luck |
|-----|---|----|-----|------|----|----|-----|-------|-----|------|
| 1 | 1 | 45 | 0 | 0+0 | 0 | 0 | 1 | 0% | T | +0.5 |
| 2 | 1 | — | — | 0+1 | 0 | 0 | 1 | 50% | W | +0.5 |
| 3 | 2 | — | — | 0+1 | 0 | 0 | 1 | 100% | W | 0 |
| 4 | 3 | 37 | 8 | 0+1 | 0 | 0 | 0 | 0% | L | 0 |
| 5 | 3 | 34 | 3 | 4+1 | 0 | 0 | 0 | **100%** | **L** | **−1.0** |
| 6 | 4 | — | — | 1+1 | 0 | 1 | 1 | 18% | T | +0.3 |
| 7 | 5 | — | — | 2+2 | 5 | 1 | 0 | 38% | T | +0.1 |
| 8 | 6 | 19 | 15 | 2+0 | 2 | 2 | 0 | 0% | L | 0 |
| 9 | 6 | — | — | 2+4 | 9 | 8 | 0 | 39% | W | +0.1 |
| 10 | 6 | 24* | 0 | 3+2 | 4 | 7 | 0 | 100% | W | 0 |
| 11 | 6 | 9 | 15 | 2+3 | 10 | 10 | 1 | 24% | L | −0.2 |
| 12 | 6 | — | — | 5+4 | 13 | 6 | 1 | 96% | W | — |
| 13 | 6 | −2 | 11 | 5+2 | 13 | 11 | 1 | — | L (died) | — |

*R10 HP=24: Armor Stash spell played this round, tracking health+armor jointly (+5 armor).

**3 most impactful cards:**
1. **Effusive Dancer** (R7): anchored the air-elemental core; combined with Invocation of Air to cascade stat buffs, lifting sim odds from near-zero to 38% entering R7.
2. **Timewarped Nomi** (R9): triggered chains of Invocation plays, the main engine enabling the R10 win at 100% sim odds.
3. **Desert Duelist** (R9–R10): M3 early-tempo lift +0.478; bought in R9 as a stat anchor for the elemental board.

**Key decisions:**
- R7 pivot: sold 5 minions to build an elemental spell engine. This cost tempo but set up the late comp.
- R9: 8 rerolls + 9 sells in one round is expensive. The board entering R11 was still at 24% sim, suggesting the combo was not yet stable.
- Tier-6 by R8 is on the slow side; M5 "max_tempo" projects 4.95 wins vs 4.1 for standard.

**Loss attribution:**
- R5 (100% sim → loss): **luck** (−1.0)
- R8 (0% sim): **decision** (board weak entering tier 6)
- R11 (24% sim): **decision** (board fragile after rebuilds)

---

### Game 2 — Silas Darkmoon · 1st Place · +300 MMR

**Start**: 16:37 | **Rounds**: 15 | **Starting HP**: 46 (30+16 armor) | **Tribe**: Murloc/Naga

Best result of the session. Silas's hero power provides resource generation through prizes and special spells. The player built a Murloc engine with Shoalfin Mystic × multiple copies, Deepwater Clan, and Staff of Enrichment.

> **Frame f_02190 (G2 T7 shop, 16:48):** Silas Darkmoon board at 100% sim win, tier 4, 7 gold, HP=16 armor+30 health=46 total. The '+7' overlay confirms a combat win in progress. Shop at bottom shows Young Mukla and two other minions. MMR display: 5,862→6,076 (G1 just ended).

| Rnd | T | HP | Dmg | B+Sp | Sl | Rr | H↑ | SimW% | Res | Luck |
|-----|---|----|-----|------|----|----|-----|-------|-----|------|
| 1 | 1 | — | — | 1+0 | 0 | 0 | 0 | 50% | T | 0 |
| 2 | 2 | — | — | 0+0 | 0 | 0 | 0 | 50% | T | 0 |
| 3 | 2 | — | — | 1+1 | 0 | 1 | 0 | 100% | W | 0 |
| 4 | 3 | — | — | 0+1 | 0 | 0 | 0 | 32% | T | +0.2 |
| 5 | 3 | — | — | 2+1 | 0 | 1 | 0 | 100% | W | 0 |
| 6 | 4 | — | — | 1+2 | 3 | 1 | 0 | 100% | W | 0 |
| 7 | 4 | — | — | 2+2 | 3 | 4 | 0 | 100% | W | 0 |
| 8 | 4 | — | — | 6+0 | 12 | 1 | 0 | **100%** | **L** | **−1.0** |
| 9 | 5 | 56 | 0 | 5+0 | 20 | 2 | 0 | 74% | W | +0.3 |
| 10 | 6 | — | — | 1+1 | 8 | 3 | 0 | 72% | W | +0.3 |
| 11 | 6 | — | — | 3+2 | 12 | 3 | 0 | **99%** | **L** | **−0.99** |
| 12 | 6 | 47 | 9 | 5+2 | 16 | 5 | 0 | 79% | W | +0.2 |
| 13 | 6 | 23 | 24 | 6+2 | 15 | 6 | 0 | 0% | L | 0 |
| 14 | 6 | — | — | 4+1 | 4 | 3 | 0 | 100% | W | 0 |
| 15 | 6 | 20 | 3 | 7+2 | 14 | 6 | 0 | — | W (1st) | — |

**3 most impactful cards:**
1. **Shoalfin Mystic** (×3 in R13, plus earlier): Core scaling Murloc; drove the late-game board value that enabled back-to-back wins in R14–R15.
2. **Staff of Enrichment** (R12–R15, ×4+ per round): Stat multiplier that made the Murloc board functionally unkillable after R12.
3. **Deepwater Clan** (R12–R13 as spell, R13 as multiple plays): Buffed all Murlocs immediately; M6 shows Murloc tribe is the most consistent tribe-type (low SD of impact).

**Key decisions:**
- R6–R8: 100% sim win through three rounds despite heavy selling (12 sells in R8). Board was clearly dominant. The R8 loss (100% → actual loss, −1.0) was a shock.
- R13: 24 HP lost in one round (sim 0% → decision issue, board was outclassed by the remaining opponent).
- Two catastrophic luck losses (R8 −1.0 and R11 −0.99) with combined 199% sim win turned into actual losses. Won 1st anyway.

**Loss attribution:**
- R8 (100% → loss): **pure luck** (−1.0)
- R11 (99% → loss): **pure luck** (−0.99)
- R13 (0% → loss): **decision** (board outscaled)

---

### Game 3 — Pyramad · 3rd Place · +87 MMR

**Start**: 17:07 | **Rounds**: 13 | **Starting HP**: 47 (Pyramad base HP) | **Tribe**: Undead

Pyramad's hero power grants +1 health to the bottom-most minion each turn. The player attempted an Undead deathrattle build (Handless Forsaken + Prosthetic Hand synergy) starting R10.

| Rnd | T | HP | Dmg | B+Sp | Sl | Rr | H↑ | SimW% | Res | Luck |
|-----|---|----|-----|------|----|----|-----|-------|-----|------|
| 1 | 1 | — | — | 0+1 | 0 | 0 | 0 | 100% | W | 0 |
| 2 | 2 | — | — | 0+0 | 0 | 0 | 0 | 100% | W | 0 |
| 3 | 2 | — | — | 1+0 | 0 | 0 | 0 | 100% | W | 0 |
| 4 | 3 | — | — | 0+0 | 1 | 0 | 0 | 47% | T | −0.5 |
| 5 | 3 | 47 | 0 | 0+1 | 0 | 1 | 0 | 96% | W | 0 |
| 6 | 3 | — | — | 1+2 | 3 | 4 | 0 | 99% | W | 0 |
| 7 | 4 | 37 | 10 | 2+0 | 2 | 2 | 0 | **0%** | **L** | **0** |
| 8 | 5 | 27 | 10 | 0+1 | 1 | 1 | 0 | 2% | L | 0 |
| 9 | 6 | — | — | 2+1 | 5 | 2 | 0 | 99% | W | 0 |
| 10 | 6 | 16 | 11 | 4+1 | 1 | 7 | 0 | 15% | L | 0 |
| 11 | 6 | 5 | 11 | 4+4 | 2 | 9 | 0 | 2% | L | 0 |
| 12 | 6 | — | — | 6+4 | 4 | 11 | 0 | 100% | W | 0 |
| 13 | 6 | −12 | 17 | 1+5 | 0 | 16 | 0 | — | L (died) | — |

**Correction from previous draft:** R7 sim was 0% (W0/T0/L100), not 100%. R7 was a **decision** loss (board weak at tier 4), not a lucky loss. Only R4 had a small luck component (47% sim tie vs expected 0.5 → −0.5).

**3 most impactful cards:**
1. **Handless Forsaken + Prosthetic Hand** (R10 onwards): Core synergy — Handless Forsaken gains +3/+3 when a hand card is played. Responsible for lifting sim odds from near-zero in R10–R11 to 100% in R12.
2. **Scaretaker** (R10): Undead synergy — buffs the board whenever a friendly deathrattle fires.
3. **Unholy Ritual** (R10–R12 as repeat spell): Generated free Undead units, enabling multiple deathrattle procs.

**Key decisions:**
- R7: board entered tier 4 at 0% sim win — transition from early comp to undead engine was delayed. The 10 HP loss from a 0% board was avoidable with earlier commitment to the undead tribe.
- R13: 16 rerolls in the final round indicates desperation rolling; gold better spent earlier.
- Tier-5 at R8, tier-6 at R9 is 1 round behind standard. The board was 2% at R8, so the upgrade was correct.

**Loss attribution:**
- R7 (0% sim): **decision** (board weak at tier 4 transition)
- R8 (2% sim), R10 (15% sim), R11 (2% sim): **decision** (undead engine incomplete through these rounds)

---

### Game 4 — Zephrys the Great · 2nd Place · +200 MMR

**Start**: 17:34 | **Rounds**: 14 | **Starting HP**: 45 | **Tribe**: Aberration/mixed

Zephrys's hero power offers three "perfect" spell choices tailored to the game state. Severe early chip damage (R2: −4, R4: −10, R5: −7, R6: −5, R8: −15) reduced health to 4 HP by R8. OCR gaps mean luck_total=0 is a data artifact.

| Rnd | T | HP | Dmg | B+Sp | Sl | Rr | H↑ | SimW% | Res | Luck |
|-----|---|----|-----|------|----|----|-----|-------|-----|------|
| 1 | 1 | 45 | 0 | 1+0 | 0 | 0 | 0 | 0% | T | — |
| 2 | 2 | 41 | 4 | 0+0 | 0 | 0 | 0 | 0% | L | — |
| 3 | 2 | — | — | 1+0 | 0 | 0 | 0 | 100% | W | — |
| 4 | 3 | 31 | 10 | 0+0 | 1 | 0 | 0 | 0% | L | — |
| 5 | 3 | 24 | 7 | 2+0 | 2 | 1 | 0 | 0% | L | — |
| 6 | 3 | 19 | 5 | 1+0 | 5 | 0 | 0 | 0% | L | — |
| 7 | 3 | — | — | 1+1 | 3 | 0 | 0 | 60% | T | — |
| 8 | 4 | 4 | 15 | 0+1 | 6 | 1 | 0 | 0% | L | — |
| 9 | 4 | — | — | 1+0 | 0 | 1 | 0 | 100% | W | — |
| 10 | 4 | — | — | 2+0 | 1 | 2 | 0 | 100% | W | — |
| 11 | 4 | — | — | 1+1 | 3 | 3 | 0 | 100% | W | — |
| 12 | 4 | — | — | 2+1 | 1 | 1 | 0 | 100% | W | — |
| 13 | 4 | — | — | 1+1 | 2 | 0 | 0 | 100% | W | — |
| 14 | 4 | −18 | 22 | 2+1 | 5 | 1 | 0 | — | L (died, 2nd) | — |

**3 most impactful cards:**
1. **Cutthroat K'Thir** (R14): M3 all-game lift +0.189 — the best Aberration finisher; added late when the board finally cohered.
2. **Faceless Operative** (R14): M3 all-game lift +0.182 — copies the highest-attack enemy minion.
3. **Zoatroid** (R1, then R13): Foundation Aberration; generates a 1/1 Tentacle on sell, used to cycle into the final Aberration package.

**Key decisions:**
- Stayed at tier 3 through R8 while bleeding 41 HP total. M5 shows "max_tempo" predicts ~17 HP lost by R8 at this bracket; 41 HP lost is an extreme outlier suggesting the tier-3 board was weaker than average.
- Survived to 2nd from 4 HP across 6 more rounds — exceptional run-out.

**Loss attribution:** R2–R8 losses all at 0% sim win → **decision** (board never matched opponents in early-mid game).

---

### Game 5 — Mutanus the Devourer · 4th Place · +2 MMR

**Start**: 18:04 | **Rounds**: 13 | **Starting HP**: 46 | **Tribe**: Mech/mixed

Mutanus's hero power lets him eat a friendly minion to gain its stats. The player pursued a Mech base but the board stayed weak throughout the mid-game. Never reached tier 6.

| Rnd | T | HP | Dmg | B+Sp | Sl | Rr | H↑ | SimW% | Res | Luck |
|-----|---|----|-----|------|----|----|-----|-------|-----|------|
| 1 | 1 | — | — | 0+1 | 0 | 0 | 0 | 100% | W | 0 |
| 2 | 2 | — | — | 0+0 | 0 | 0 | 0 | 50% | T | — |
| 3 | 2 | 46 | 0 | 1+1 | 1 | 0 | 1 | 3% | W | — |
| 4 | 3 | — | — | 0+0 | 0 | 0 | 1 | 75% | W | +0.3 |
| 5 | 4 | 39 | 7 | 0+0 | 0 | 0 | 0 | 0% | L | 0 |
| 6 | 4 | — | — | 1+1 | 2 | 1 | 1 | 91% | W | — |
| 7 | 4 | 30 | 9 | 1+0 | 0 | 1 | 0 | 13% | L | 0 |
| 8 | 4 | — | — | 2+2 | 1 | 1 | 1 | 100% | W | 0 |
| 9 | 5 | 15 | 15 | 1+0 | 5 | 0 | 0 | 1% | L | 0 |
| 10 | 5 | 3 | 12 | 1+0 | 2 | 1 | 0 | 0% | L | 0 |
| 11 | 5 | — | — | 1+1 | 0 | 1 | 1 | 92% | W | — |
| 12 | 5 | — | — | 1+0 | 2 | 2 | 0 | 81% | W | — |
| 13 | 5 | −12 | 15 | 1+0 | 3 | 6 | 0 | — | L (died) | — |

**3 most impactful cards:**
1. **Dauntless Adventurer** (R8–R9): Quest bounty enabler; appeared alongside Pointy Arrows and Weapons Forge, temporarily lifting sim to 100% in R8.
2. **Annoy-o-Module** (R10): Divine shield + Mech synergy. Too late to matter — board was at 3 HP.
3. **Timewarped Ball of Minions** (R9): Generated triple-reward procs; the only source of board acceleration in a game where buying 1 minion per round was the norm.

**Key decisions:**
- Leveled to tier 4 at R5 (then to tier 5 at R9) but never reached tier 6. In a 13-round game, tier 6 was reachable with a faster level path.
- R9: board at 1% sim win and 15 HP → more aggressive rolling (the player only rolled 0 times) may have found better pieces.

**Loss attribution:** R5, R7, R9, R10 at 0–13% sim win → **decision** (board consistently underpowered at tier 4–5 without reaching tier 6).

---

### Game 6 — Malygos · 3rd Place · +60 MMR

**Start**: 18:30 | **Rounds**: 12 | **Starting HP**: 45 (30+15 armor) | **Tribe**: Dragon/Beast/mixed

Malygos's hero power reduces spell costs. Used Echoing Roar (×6+ plays), Young Mukla (Banana synergy), and Wandering Willbreaker. A brutal unlucky loss in R5 (100% sim win → actual loss, −1.0) burned all 15 armor and started the death spiral.

| Rnd | T | HP | Dmg | B+Sp | Sl | Rr | H↑ | SimW% | Res | Luck |
|-----|---|----|-----|------|----|----|-----|-------|-----|------|
| 1 | 1 | 45 | 0 | 1+0 | 0 | 0 | 0 | — | W | — |
| 2 | 2 | — | — | 0+1 | 1 | 0 | 0 | 100% | W | — |
| 3 | 2 | — | — | 1+1 | 0 | 0 | 0 | 100% | W | — |
| 4 | 3 | — | — | 0+1 | 0 | 0 | 0 | 100% | W | — |
| 5 | 3 | 35* | 10* | 2+1 | 0 | 2 | 0 | **100%** | **L** | **−1.0** |
| 6 | 4 | 35 | 0 | 1+1 | 0 | 0 | 0 | 3% | **T** | +0.47 |
| 7 | 4 | 25 | 10 | 3+0 | 1 | 1 | 0 | 5% | L | 0 |
| 8 | 5 | 10 | 15 | 2+1 | 5 | 1 | 0 | 7% | L | 0 |
| 9 | 5 | 5 | 5 | 4+1 | 3 | 3 | 0 | 0% | L | 0 |
| 10 | 5 | — | — | 2+2 | 2 | 5 | 0 | 100% | W | — |
| 11 | 5 | — | — | 6+1 | 12 | 7 | 0 | 40% | W | — |
| 12 | 6 | −7 | 12 | 3+1 | 8 | 3 | 0 | — | L (died, 3rd) | — |

*R5 HP=35, Dmg=10: Power.log recorded the health change in the R5→R6 boundary (see Assumption 7). After R5 loss: HP = 45−10 = 35. R6 was a TIE (timeline confirms result=0.5, luck=+0.47); Power.log attribute of dmg=10 to R6 is a parser timing artifact.

**Correction from previous draft:** R6 was a **tie** (not a loss). The 10 HP damage belongs to R5. R6 at 3% sim actually produced a slight positive luck (+0.47) by tying.

**3 most impactful cards:**
1. **Titus Rivendare** (R9): Doubles all deathrattle triggers — bought alongside Wandering Willbreaker to build a beast buff engine. Lifted odds from near-zero (R9 0%) to winning in R10–R11.
2. **Echoing Roar** (R8–R10, 3× in one round): Core Malygos-discounted spell; each cast buffed the entire board.
3. **Wandering Willbreaker** (R9): Beast synergy combined with Titus Rivendare to create a rapidly scaling board from R10 onward.

**Key decisions:**
- R5 unlucky loss burned all 15 armor (45→35 total HP), starting a cascade through R7–R9 (2–7% sim win).
- Pivot in R8: 5 sells + rebuild attempt. Board reached 0% at R9 before recovering in R10.

**Loss attribution:**
- R5 (100% sim): **luck** (−1.0)
- R7 (5% sim), R8 (7% sim), R9 (0% sim): **decision** (build didn't materialize after the unlucky blow)

---

### Game 7 — Morchie · 2nd Place · +141 MMR

**Start**: 18:54 | **Rounds**: 13 | **Starting HP**: 35 | **Tribe**: Quilboar

Morchie's hero power generates extra Timewarped minions and coins. The player built a Quilboar Blood Gem engine (Prickly Piper, Sanguine Champion, Redtusk Thornraiser, Blade Collector) with Titus Rivendare added in R12. Survived to 2nd from 2 HP.

> **Frame f_10440 (G7 T8 shop, 19:04):** Quilboar board partially assembled mid-shop — 7 minions including Prickly Piper (6/6), Sanguine Champion (11/3), and Blade Collector (9/3) visible. "Give +4/+0." text shows active Blood Gem play. Mid-shop sim odds: Win 16.5%, Tie 42.2%, Loss 41.3% (improved from 0% at start of shop). MMR start: 5,862, current: 6,725. Morchie hero power used (H↑=1 per turn throughout).

| Rnd | T | HP | Dmg | B+Sp | Sl | Rr | H↑ | SimW% | Res | Luck |
|-----|---|----|-----|------|----|----|-----|-------|-----|------|
| 1 | 1 | 35 | 0 | 0+1 | 0 | 0 | 0 | — | W | — |
| 2 | 2 | — | — | 0+0 | 0 | 0 | 0 | 100% | W | — |
| 3 | 2 | — | — | 1+1 | 0 | 0 | 0 | 84% | W | — |
| 4 | 3 | 30 | 5 | 0+1 | 1 | 0 | 0 | 37% | L | — |
| 5 | 4 | 22 | 8 | 0+0 | 0 | 0 | 0 | 0% | L | — |
| 6 | 4 | — | — | 2+1 | 3 | 1 | 1 | 100% | W | — |
| 7 | 4 | 12 | 10 | 1+2 | 1 | 1 | 1 | — | L | — |
| 8 | 4 | 2 | 10 | 1+0 | 2 | 3 | 1 | 0% | L | 0 |
| 9 | 5 | — | — | 1+0 | 3 | 1 | 1 | 15% | W (survived) | +0.1 |
| 10 | 5 | — | — | 2+1 | 3 | 4 | 1 | 100% | W | 0 |
| 11 | 5 | — | — | 0+3 | 0 | 4 | 1 | 100% | W (lethal) | 0 |
| 12 | 6 | — | — | 1+0 | 1 | 1 | 1 | 100% | W (lethal) | 0 |
| 13 | 6 | −33 | 35 | 1+1 | 0 | 3 | 1 | — | L/2nd (mutual kill) | — |

*OCR data gaps mean luck_total shown as 0 — unreliable. Hero power used every round (H↑=1 throughout).

**3 most impactful cards:**
1. **Sanguine Champion** (R9, R11): Each Blood Gem played on a friendly minion buffs Sanguine Champion's attack. With the Blood Gem engine, scaled into a dominant attacker.
2. **Titus Rivendare** (R12): Doubled all deathrattle/Blood Gem triggers; enabled lethal-strength board (100% sim) from 2 HP.
3. **Blade Collector** (R9): Gains +1/+1 for each friendly Quilboar that dies. Key scaling receiver for the Blood Gem spam.

**Key decisions:**
- R5: leveled to tier 4 without buying — a "tempo level" to access synergy pieces. Correct for Quilboar.
- R8–R9: at 2 HP, won R9 at 15% sim (+0.1 luck). The Blood Gem engine reached critical mass in R10 (100% sim) — excellent execution under pressure.
- R11: played 3 spells in one turn (buy_spells=3) alongside Morchie hero power — the peak of the Blood Gem engine.
- R13: mutual kill (opponent also eliminated) = 2nd place. 35 damage against a 2-HP hero means the board was competitive but opponents reached lethal simultaneously.

**Loss attribution:**
- R4–R8: decision-side losses (Quilboar Blood Gem engines are inherently slow to assemble).
- Survival to 2nd from 2 HP across 5 more rounds was exceptional execution.

---

### Game 8 — Kil'rek · 8th Place · −97 MMR

**Start**: 19:23 | **Rounds**: 9 | **Starting HP**: 43 | **Tribe**: Demon

Kil'rek's hero power (TB_BaconShop_HERO_37_Buddy_G) summons copies of Kil'rek as a minion requiring Demon board synergy. The session's only last-place finish, driven by a catastrophic R4 decision error.

> **Frame f_11730 (G8 T4 previous combat, 19:26):** 100% loss from previous combat (turn 4). Avg DMG: 0 (player) vs 4 (opponent lethal threat). The shop area shows an empty board after the disaster. Firestone sidebar confirms game history: Morchie 2nd +141, Malygos +60, Mutanus +2, Zephrys 2nd +200, Pyramad +87, Silas 1st +300, Cenarius 3rd +214. MMR start: 5,862 (OCR error — actual start ~6,866 after G7), current: 6,866.

| Rnd | T | HP | Dmg | B+Sp | Sl | Rr | H↑ | SimW% | Res | Luck |
|-----|---|----|-----|------|----|----|-----|-------|-----|------|
| 1 | 1 | — | — | 1+0 | 0 | 0 | 0 | 50% | T | — |
| 2 | 2 | 43 | 0 | 0+0 | 0 | 0 | 0 | 0% | W | — |
| 3 | 3 | 39 | 4 | 0+0 | 1 | 0 | 0 | 0% | L | — |
| 4 | 3 | 11 | **28** | 1+0 | 0 | 0 | 1 | 0% | **L** | 0 |
| 5 | 3 | 11 | 0 | 1+1 | 1 | 0 | 1 | 100% | W | 0 |
| 6 | 3 | 4 | 7 | 1+0 | 0 | 0 | 2 | 54% | L | — |
| 7 | 4 | 2 | 2 | 2+0 | 7 | 1 | 2 | 94% | W | — |
| 8 | 4 | −5 | 7 | 2+1 | 8 | 3 | 2 | 0% | L | 0 |
| 9 | 4 | −20 | 15 | 2+3 | 6 | 8 | 1 | — | L (8th) | — |

**3 most impactful cards:**
1. **Imp-erial** (R5–R7): Core Demon synergy — buffs a random friendly Demon whenever a Demon is summoned. With Kil'rek summoning itself via hero power, should provide ongoing buffs.
2. **Akali, Rock Rhino** (R5): A Quilboar card played in a Demon build — a misfit pick that likely diluted board synergy.
3. **Methodical Madness** (R9): Possibly Kil'rek's signature spell; appeared in R9 when the game was already over.

**Key decisions:**
- R3: sold Risen Rider without buying a replacement. Entered R4 with an effectively empty board.
- **R4: catastrophic decision** — hero_power=1 (summoned Kil'rek minion) with only Iron Groundskeeper on board, against established lobby opponents. Result: 28 damage in a single round (39→11 HP). At tier 3, round 4, this is effectively game-ending.
- R6: 54% sim win, lost (slightly unlucky) with only 4 HP remaining.
- R7–R8: 7 and 8 sells in respective rounds to frantically rebuild, too late to matter.

**Loss attribution:**
- R3–R4: **decision** (empty board entering R4; hero power with no Demon engine)
- R6 (54% → loss): mixed luck/decision
- R8 (0% sim): **decision**

---

### Game 9 — Vanessa the Ringleader · 1st Place · +158 MMR

**Start**: 19:39 | **Rounds**: 14 | **Starting HP**: 41 (30+11 armor from Vanessa's kit) | **Tribe**: Quilboar/Aberration hybrid

Vanessa's hero power provides Blood Gems and minion copies. Used Underrot Infestor (×3 buys), Ambitious Cannoneer, Might of Stormwind, and Tumultuous Growth. **Won 1st despite luck_total = −1.47 (worst in the session).**

| Rnd | T | HP | Dmg | B+Sp | Sl | Rr | H↑ | SimW% | Res | Luck |
|-----|---|----|-----|------|----|----|-----|-------|-----|------|
| 1 | 1 | — | — | 1+0 | 2 | 0 | 1 | 100% | W | 0 |
| 2 | 2 | — | — | 0+0 | 0 | 0 | 0 | 100% | W | 0 |
| 3 | 2 | — | — | 1+0 | 0 | 0 | 1 | 83% | **L** | **−0.83** |
| 4 | 2 | 41 | 0 | 1+1 | 0 | 0 | 1 | 13% | T | +0.4 |
| 5 | 2 | — | — | 2+0 | 1 | 0 | 1 | **100%** | **L** | **−1.0** |
| 6 | 4 | — | — | 0+2 | 6 | 0 | 0 | 100% | W | 0 |
| 7 | 4 | 31 | 10 | 3+2 | 7 | 2 | 1 | 0% | L | 0 |
| 8 | 4 | — | — | 1+2 | 5 | 2 | 1 | 100% | W | — |
| 9 | 4 | 16 | 15 | 2+2 | 6 | 2 | 0 | **0%** | **L** | **0** |
| 10 | 4 | — | — | 1+0 | 0 | 0 | 1 | 100% | W | 0 |
| 11 | 4 | — | — | 1+1 | 1 | 0 | 0 | 100% | W | — |
| 12 | 4 | — | — | 1+1 | 2 | 0 | 1 | 100% | W | — |
| 13 | 4 | — | — | 1+2 | 4 | 2 | 1 | 100% | W | — |
| 14 | 4 | — | — | 2+0 | 3 | 4 | 0 | — | W (1st) | — |

**Critical correction from previous draft:** R9 sim was **0%** (W0/T0/L100), not 95%. R9 was a **decision** loss (board weak), not luck. The session's actual luck damage was in R3 (−0.83) and R5 (−1.0), both at tier 2 where damage per round is capped to low values by small minion sizes.

**R6 double-upgrade:** At tier 2, the player sold 6 minions (all of their board) and upgraded twice (T2→T3→T4) in one round, arriving at tier 4 with 0 minion buys and 2 spells. This aggressive tempo play explains why health was preserved even during the R3/R5 luck damage (small tier-2 minions dealt low damage).

**3 most impactful cards:**
1. **Underrot Infestor** (R9–R11, ×3 buys): M3 all-game lift +0.135. Each copy made adjacent Aberrations more threatening; with Vanessa's hero power generating Blood Gems, they scaled rapidly.
2. **Might of Stormwind** (R13 play): +2/+2 to all friendly minions permanently — the buff that created the dominant late board visible in R13–R14.
3. **Tumultuous Growth** (R13 play): Additional stat scaling after Might of Stormwind, pushing the board past opponents' reach.

**Key decisions:**
- R6 double-upgrade to tier 4 in one round is exceptional tempo management.
- Stayed at tier 4 all game (never upgraded past tier 4). An unusual choice that worked because Vanessa's hero power generates board value from within tier 4.
- Survived two decision-driven losses (R7 at 0%, R9 at 0%) while only at 16 HP, then executed R10–R14 perfectly.

**Loss attribution:**
- R3 (83% → loss): **luck** (−0.83)
- R5 (100% → loss): **luck** (−1.0)
- R7 (0% sim), R9 (0% sim): **decision** (board still building at tier 4)
- **Won 1st despite losing −1.83 luck wins in just two early rounds.**

---

### Game 10 — Morchie · 2nd Place · unknown MMR (last game)

**Start**: 20:09 | **Rounds**: 14 | **Starting HP**: 35 | **Tribe**: Demon (Imp)

Second Morchie game. The player built a Demon engine using Shadowdancer, Imp-lusionist, Pain Promoter, Malchezaar Prince of Dance, and spammed Methodical Madness + Staff of Enrichment for stat scaling. Added Titus Rivendare × 2 in R11. Luck_total = +0.82 overall despite bad luck in R7 (99% → loss) and R8 (65% → loss).

| Rnd | T | HP | Dmg | B+Sp | Sl | Rr | H↑ | SimW% | Res | Luck |
|-----|---|----|-----|------|----|----|-----|-------|-----|------|
| 1 | 1 | 35 | 0 | 1+1 | 0 | 0 | 0 | 0% | T | — |
| 2 | 2 | — | — | 0+1 | 0 | 0 | 0 | 50% | W | +0.5 |
| 3 | 2 | — | — | 1+1 | 0 | 1 | 0 | 77% | W | +0.2 |
| 4 | 3 | — | — | 0+1 | 0 | 0 | 0 | 41% | T | +0.1 |
| 5 | 4 | 29 | 6 | 0+0 | 0 | 0 | 0 | 0% | L | 0 |
| 6 | 4 | — | — | 2+1 | 0 | 1 | 0 | 87% | W | — |
| 7 | 4 | 25 | 4 | 2+1 | 1 | 8 | 0 | **99%** | **L** | **−0.99** |
| 8 | 4 | 10 | 15 | 4+2 | 1 | 9 | 0 | 65% | L | −0.65 |
| 9 | 4 | 20* | 0 | 4+1 | 4 | 10 | 0 | 95% | W | — |
| 10 | 5 | — | — | 2+0 | 4 | 2 | 0 | 100% | W | — |
| 11 | 5 | — | — | 2+2 | 1 | 8 | 0 | 20% | W | — |
| 12 | 5 | — | — | 1+0 | 0 | 10 | 0 | 4% | W | — |
| 13 | 5 | — | — | 1+2 | 0 | 6 | 0 | 28% | W | — |
| 14 | 5 | −11 | 31 | 0+1 | 0 | 11 | 0 | — | L/2nd (mutual kill) | — |

*R9 HP=20: health INCREASED from 10 to 20. Likely armor added during shop phase (Careful Investment or similar spell). R9 combat: 95% sim win, 0 damage (confirmed win).

**Updated analysis vs previous draft:** R7 sim was 99% → loss (−0.99 luck, **bad luck**, not decision). R8 sim was 65% → loss (−0.65 luck, **bad luck**). These two unlucky mid-game losses (19 HP total) are what dropped health to 10 HP. The late-game wins at low sim odds (R11: 20%, R12: 4%, R13: 28%) represent strong positive luck contributing to the +0.82 total.

**3 most impactful cards:**
1. **Methodical Madness** (R12–R14: spammed 9 times in R14 alone): Core Morchie spell — primary scaling source alongside Staff of Enrichment.
2. **Titus Rivendare × 2** (R11): Two copies doubled all deathrattle/on-play effects, turning the Imp spam into an overwhelming board by R12–R13.
3. **Staff of Enrichment** (R8–R13, ×4 per round): Stat booster combined with Methodical Madness — the board scaled past opponents in R9–R13.

**Key decisions:**
- R7: 8 rerolls with 99% sim win — excessive searching when the board was already dominant. The loss was pure luck regardless.
- R8: 9 rerolls with 65% sim win — continuing to search while already strong. Again, the loss was luck.
- R12–R13: winning at 4% and 28% sim win, respectively — the board was likely weaker than the sim suggested OR the sim was reflecting opponent matchups correctly and the player got favorable pairings.
- Stayed at tier 5 through R14 (never reached tier 6). Like G9, tier-5 power was sufficient for 2nd.

**Loss attribution:**
- R7 (99% → loss): **luck** (−0.99)
- R8 (65% → loss): **luck** (−0.65)
- R5 (0% sim): **decision**
- R14: mutual kill — board competitive (placed 2nd).

---

## Session Summary

### Placement and MMR

| Metric | Value |
|--------|-------|
| Average placement | 2.9 |
| Top-4 rate | 90% (9/10) |
| 1st-place finishes | 2 (G2 Silas +300, G9 Vanessa +158) |
| 8th-place finishes | 1 (G8 Kil'rek −97) |
| Confirmed MMR delta G1–G9 | +1,065 (5,862 → 6,927) |
| G10 MMR delta | not recorded (last game) |

### Decision vs Luck damage

| Category | Rounds | Mechanism | Notes |
|----------|--------|-----------|-------|
| **Luck losses** (sim > 60%, lost) | G1 R5 (100%), G2 R8 (100%), G2 R11 (99%), G6 R5 (100%), G9 R3 (83%), G9 R5 (100%), G10 R7 (99%), G10 R8 (65%) | Random combat outcomes; board was favored but opponent won | ~80–100 HP across session |
| **Decision losses** (sim < 40%, lost) | G1 R4/R8/R11; G3 R7/R8/R10/R11; G4 all early rounds; G5 R5/R7/R9/R10; G6 R7/R8/R9; G7 R4/R5/R8; G8 R4/R8; G9 R7/R9; G10 R5 | Board was weaker than opponents; leveling lag, pivot cost, or absent synergy pieces | Majority of non-early damage |

Net combat luck across games with valid data: **−1.49 expected wins** (player ran below average luck overall and still achieved 90% top-4 rate).

### Recurring decision patterns

1. **Rebuilding too late**: Games 1, 3, and 6 each featured a phase (R7–R11) where the board sat at 1–24% sim win while the player searched for synergy. Rebuilding costs tempo and HP; the M5 simulation shows boards deviating from "max_tempo" lose ~6–9 HP more than necessary by round 8.

2. **G3 R7 misclassified in prior draft**: The original video-only report (and the previous pass) labeled G3 R7 as a 100%/luck loss. Power.log and timeline both confirm sim=0% at R7 → it was a **decision** loss. The undead board was simply not built in time.

3. **G9 R9 misclassified in prior draft**: The original report labeled G9 R9 as a 95%/luck loss (the worst in the session). Timeline confirms sim=0% at R9 → it was a **decision** loss. Vanessa's actual luck damage was in R3 (83%) and R5 (100%), both early rounds at tier 2 where damage is naturally limited.

4. **Tier-6 timing**: Games 5 never reached tier 6, contributing to 4th place. Games 9 and 10 stayed at tier 4–5 by design (hero power generates value within lower tiers). When the comp does not need tier-6 legendary-tier cards, staying lower is correct.

5. **Game 8 root cause**: The catastrophic −28 HP in R4 (Kil'rek) came from activating hero power on an effectively empty board (sold Risen Rider in R3 without a replacement). Kil'rek requires Demon synergy to be built first.

6. **Strength**: Two 1st-place finishes in a session, one (G9 Vanessa) achieved by winning from 16 HP after two decision losses and despite accumulating −1.83 luck damage in just two rounds. Decision quality is high — the player stabilizes and executes even from behind.

---

## Counterfactual Model Design

**Goal**: For each decision point in a round (buy, sell, level, freeze, roll), estimate the probability distribution over final placements under the chosen action vs. the best available alternative.

### Data already available

| Source | Signal |
|--------|--------|
| `games/2026-12-12.json` | Full decision log per round (buys, sells, upgrades, rerolls, hero power uses) |
| `timeline10.json` | Sim win% before and after each round; cumulative luck; per-turn result |
| `models.json` M3 | Per-card placement lift (early, late, all-game) |
| `models.json` M5 | Health and wins expected under 5 different level-up strategies |
| `models.json` M1 | Coefficient: each 1 SD of early board stats improves avg placement by −0.064 |

### Model outline (3 steps)

**Step 1 — Board-value estimator**
Inputs at start of a round: `{tier, health, round_num, buys_so_far, tribal_composition, sim_win%_entering}`.  
Output: scalar board value `V` (units of expected final placement).  
Training signal: use `turn_baseline_placement[round]` from models.json as the population expectation; regress residuals (player's eventual placement minus baseline) on round-level features. With 10 games × ~13 rounds = 130 data points (this session) + historical runs, an ordinary least squares model is feasible; a gradient-boosted tree would handle non-linearity once the history grows to ~500 games.

**Step 2 — Decision counterfactual estimator**
For each observed decision, generate the counterfactual board by:
- **Buy decision**: apply M3 card-lift as a Δ to the placement distribution. Example: Tortollan Blue Shell (M3 lift = −0.455) → counterfactual "did not buy" = ΔV = +0.455.
- **Level timing**: use M5 curves as the alternative. If the player leveled to tier 3 at R3, the M5 "max_tempo" scenario (never level before R5) would have projected Δ = (17.1 − health_lost_by_R8) HP saved and +0.85 extra combat wins.
- **Rerolls**: each reroll costs 1 gold = opportunity cost ≈ 0.5 board-stat-points (from mean_stats_by_tier / gold curves). Excess rerolls (>5 in a round while below 20 HP) are a flag for counterfactual analysis. G10 R7: 8 rerolls at 99% sim win — high opportunity cost with no board improvement needed.

**Step 3 — Luck-adjusted outcome model**
`placement = baseline + decision_effect + luck_effect + ε`  
`luck_effect` = (actual_combat_wins − expected_combat_wins) × (scaling factor from round number).  
Example: "In G9, decisions contributed approximately −0.5 placement (better than avg), luck contributed +0.3 placement (unlucky). Net: 1st from an expected 2.3."

### Training the agent to improve

A self-improving agent would:
1. After each game, store `(round_state, decision, board_after, final_placement)` tuples.
2. Use REINFORCE-style policy gradient: reward = -(placement), penalized by health-below-20 entering a round.
3. The key exploration signal is the sim-win% itself — buying a card that raises sim win% by >10 percentage points (measurable from before/after frames in `frames/`) is likely a good decision regardless of final placement.
4. **Data needed beyond what's already collected**: sim win% *before* each buy within a round (requires 10-second OCR during shop phase, not just during combat), and the board states of all 8 opponents at key rounds (not currently captured, but Firestone's public API exposes some lobby data).

### Limitations of current data

The timeline records sim odds at combat start, not at the moment a card was bought. The counterfactual for "what if I had bought card X in R7 instead of R8" cannot be fully evaluated from this dataset alone — the board-value change from the buy itself is not observed. Extending the OCR pipeline to capture the overlay during the shop phase (frames every 10 s during the buy phase) would close this gap.

---

## Sources

1. `../../data/hsbg/games/2026-12-12.json` — Power.log parse: hero, placement, per-round tier, health, damage taken, buys, sells, spells, rerolls, hero-power uses, upgrades. Parsed by `../../tools/hsbg/powerlog.py`.
2. `../../data/hsbg/recordings/timeline10.json` — Firestone overlay OCR sampled every 10 s: battle-simulator win/tie/loss% per turn, result inferred from health, luck = actual − expected, MMR start and rating_delta per game.
3. `../../data/hsbg/processed/models.json` — Quantitative models (M1–M6) built from HearthstoneJSON card data and Firestone public stats (zerotoheroes.com); fetched 2026-12-13T00:29:29.
4. `../../data/hsbg/recordings/frames/f_02190.jpg` — G2 T7 shop: Silas Darkmoon board at 100% sim win (tier 4, HP=46), confirming Murloc comp and armor tracking.
5. `../../data/hsbg/recordings/frames/f_10440.jpg` — G7 T8 shop: Quilboar Blood Gem engine partially assembled (Prickly Piper, Sanguine Champion, Blade Collector), mid-shop sim 16.5% Win / 42.2% Tie after buying.
6. `../../data/hsbg/recordings/frames/f_11730.jpg` — G8 T4: 100% previous combat loss, near-empty board, Firestone sidebar showing G7 Morchie +141 (source for G7 MMR delta), confirming catastrophic R4 decision error.
7. Firestone / Zero-to-Heroes hero stats API: `https://static.zerotoheroes.com/api/bgs/hero-stats/mmr-100/last-patch/overview-from-hourly.gz.json` (159,631 data points as of 2026-12-12) — provides per-hero average placement and top-4% rates used to anchor M5.
8. Firestone / Zero-to-Heroes card stats API: `https://static.zerotoheroes.com/api/bgs/card-stats/mmr-100/last-patch/overview-from-hourly.gz.json` (165,566 data points) — card placement lift values in M3.
9. `../../data/hsbg/processed/models.md` — narrative summary of models and sanity checks (references M5 leveling simulation and M6 hero-tribe dependency).
10. hearthstone.wiki.gg — card text reference for Underrot Infestor, Handless Forsaken, Titus Rivendare, Sanguine Champion, Desert Duelist, Kil'rek, Silas Darkmoon, and other heroes/cards cited in the analysis.
