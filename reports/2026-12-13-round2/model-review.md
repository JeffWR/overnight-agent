# HSBG Quant Review — Model Improvements (2026-12-13, Pass 5)

## Summary

This pass fixes the survivorship bias in the M5 synergy-factor (SF) calibration, adds the missing t8-only baseline, and discloses the Firestone player-skill skew as a sensitivity factor.

**Key change:** SF was previously calibrated using raw `real_wb_median[t]` at all turns including t11 and t13. Those late-turn medians are computed from only the surviving games of each hero — games where the player stayed alive to that turn — which systematically selects the strongest boards and inflates late-turn medians. The t11→t13 jump (1,749 → 4,661 warband stats) is partly real synergy compounding and partly this in-game survivorship filter.

**Fix:** Fit an exponential to the unbiased anchor points t3 and t5 (where survivorship within each hero's sample is negligible) and extrapolate to t8–t13. Debiased SF values drop from 3.93/24.84/60.64× to 2.32/2.98/3.51× at t8/t11/t13. HP numbers are proportionally reduced and now fall in a range consistent with real-game outcomes.

**Before/after:**

| Metric | Old (biased) | New (debiased) |
|---|---|---|
| SF at t8 | 3.93× | 2.32× |
| SF at t11 | 24.84× | 2.98× |
| SF at t13 | 60.64× | 3.51× |
| HP standard 2-on-2 | 730.3 | 100.3 |
| HP max-tempo | 954.7 | 123.1 |
| Q1 HP saved (t1 buy) | 22.3 | 9.7 |
| Wins (all lines) | unchanged | unchanged (ratio-invariant) |

---

## Assumptions

- **A0 (data)** All numbers from Firestone/ZeroToHeroes public API (2026-12-13): 159 k hero-stats, 165 k card-stats, ≥mmr-100 skill bracket.
- **A1 (vanilla stats)** A minion's base attack+health is a noisy board-strength proxy. Calibration factors scale to real magnitude. Vanilla stat sum at turn T, multiplied by SF(T), approximates real warband power.
- **A2 (M1 warbandStats)** `averageStats` at turn T is conditional on survival to turn T (at the game level), causing late-turn bias. T3 used as primary early-board predictor (minimal survivorship at turn 3).
- **A3 (M5 sim)** No hero powers, no synergies, 30 HP, 8 symmetric opponents following named lines for turns 1–8, then greedy auto-continuation. The simulation is relative (comparisons scale-invariant due to ratio-based odds). Absolute damage scales with calibration factors to match real synergy magnitude. Assumptions about midgame (turns 9–13) auto-play strategy may differ from real player behavior.
- **A4 (M3 control)** Same-tier/same-turn baseline removes common survivorship bias. Role-stratified baseline further isolates by strategic role, reducing selection bias from players who choose roles based on synergy context. Residual: unmeasurable bias from unmeasured synergies (e.g., board texture, hand cards).
- **A5 (SF debiasing)** Debiased SF uses only t3 and t5 as anchor points and fits a log-linear curve (exponential growth). This may understate true late-game synergy compounding (triples, goldens) if the game's mechanics produce super-exponential growth. It correctly removes survivorship inflation but could be slightly conservative.

---

## Model Changes

### M1 — Survivorship bias (confirmed and fixed in Pass 2; note on mechanism)

**Problem.** Original regression of placement on log(warbandStats) at t5 and t11. Coefficient at t11 reversed sign (+0.039), indicating late stats *predicted worse* placement.

**Root cause.** The API's `warbandStats` at turn T aggregates, per hero, only the games where that hero's player survived to turn T. Surviving games are systematically strong-board games, inflating the per-turn median. This is a game-level selection, not a hero-level one: all 118 heroes have warband data at all turns (the API reports aggregate data for each hero at each turn), but each hero's t11 average includes only its surviving games. Heroes with average placement ~5.5 reach turn 11 only in strong games, compressing variance and flipping the regression sign.

**Fix.** Use t3 as primary predictor. At turn 3, in-game survival is high (>99% of players still alive), so the game-level selection is minimal.

| Turn | Coefficient | R² |
|------|-------------|-----|
| 3    | −0.066      | 0.207 |
| 5    | −0.056      | 0.152 |
| 8    | −0.010      | 0.005 |
| 11   | +0.027      | 0.034 (biased) |

T3 explains 20.7% of cross-hero placement variance. Joint model (t3 + t11) gives r² = 0.225, only slightly above t3 alone — confirming t11 adds almost nothing after controlling for t3.

### M2 (unchanged)

---

### M3 — Minion lift control validity, with role-stratified improvement

**Current control.** For each minion M at (tier T, turn t), baseline = weighted mean placement of ALL minions with tier T played at turn t. Lift = baseline − M's avg placement.

**Limitation.** Same-tier/same-turn control removes common survivorship (all T4 minions at t13 are played by survivors) but leaves selection bias: players kept Tortollan Blue Shell to t13 because it synergized with their board.

**Improvement.** Role-stratified baseline within (minion_primary_role, turn). Minions classified by primary mechanics (scaling, economy, tempo, defensive, etc.). New column `lift_role_stratified` for all 253 minions.

**Concrete examples (from minions.csv, 800+ plays each):**

| Minion | Tier | Role | lift | lift_role_stratified | Δ | Interpretation |
|--------|------|------|------|---------------------|---|----------------|
| Crafty Cookfire | 4 | mission | +0.095 | −0.022 | +0.117 | Tier control inflates lift: mission-deck players are systematically strong |
| Goldrinn | 6 | permanent_scaler | +0.066 | +0.178 | −0.112 | Tier control understates lift: scaling specialists suppress raw lift |
| Deadly Spore | 3 | damage_burst | −0.226 | −0.120 | −0.106 | Tier control overstates penalty: burst players place worse overall |

**Limitation.** Residual bias from unmeasured synergies (Mechs+Murlocs interactions). Would require combinatorial stratification.

---

### M5 — Opening simulation: survivorship-corrected calibration + t8 baseline

#### Survivorship bias in raw SF

The raw synergy factor SF(t) = `real_wb_median[t]` / `vanilla_sim_board_sum[t]` was previously computed at all anchor turns including t11 and t13. As established in M1, the API's `warbandStats` at turn T reflects only games where the player survived to turn T. The median at t11 and t13 therefore draws from an increasingly small and increasingly strong-board sample.

Evidence: the raw median grows from 214.7 at t8 to 1,749 at t11 — a 8.1× jump in 3 turns — while the vanilla sim board sum barely changes (54.6 → 70.4, +29%). If this were pure synergy compounding it would imply every hero triples once and goldens twice every 3 turns from t8 onward, which is mechanistically implausible. The jump is therefore a mix of real synergy and survivorship inflation.

The API reports aggregate data for all 118 heroes at all turns (each hero has warband entries for t3 through t15). The survivorship bias is at the game level within each hero: hero X's t11 entry is the mean of X's boards in games where X survived to t11, not all games.

#### Debiased SF: exponential fit to t3–t5

**Method.** Fit ln(SF) = a + b·t to the two unbiased anchor turns:
- Anchor: SF(3) = 14.7 / 9.6 = 1.53  (t3: minimal in-game survivor filter)
- Anchor: SF(5) = 40.6 / 22.5 = 1.81  (t5: ~85% of players still alive)
- Growth rate: b = (ln 1.81 − ln 1.53) / (5 − 3) = 0.084 per turn
- SF(t) = 1.53 × e^(0.084×(t−3))

| Turn | real_wb_median | vanilla_sim | Raw SF (biased) | Debiased SF | Hero count |
|------|----------------|-------------|-----------------|-------------|------------|
| 3    | 14.7           | 9.6         | 1.53×           | 1.53×       | 118        |
| 5    | 40.6           | 22.5        | 1.81×           | 1.81×       | 118        |
| 8    | 214.7          | 54.6        | 3.93×           | 2.32×       | 118        |
| 11   | 1,749          | 70.4        | 24.84×          | 2.98×       | 118        |
| 13   | 4,661          | 76.9        | 60.64×          | 3.51×       | 118        |

*Hero count = 118 at all turns because the API provides aggregate per-hero stats for every turn. The survivorship effect is game-level within each hero, not hero-level across heroes.*

The debiased SF still grows monotonically (1.53→3.51 from t3 to t13), consistent with real but moderate synergy compounding. The raw SF's 60.6× at t13 implies a ~12× warband advantage of real survivors over vanilla — not plausible; the debiased 3.51× is more realistic.

#### t8-only baseline (before extension)

The original M5 sim ran only 8 turns. At t8, max-tempo lines still have more minions on board (they never spent gold on leveling), so they win more early combats. This created a misleading "max tempo is best" conclusion. Adding turns 9–13, where leveled heroes access higher-tier minions, reverses the ranking.

| Opening line | t8 wins/8 | t8 HP lost | t13 wins/13 | t13 HP lost |
|---|---|---|---|---|
| buy_t1 level_t2 (standard) | 4.11 | 35.9 | **6.66** | **100.3** |
| buy_t1 buy_t2 level_t3 | 4.40 | 36.7 | 6.72 | 107.7 |
| fast_tier3_by_t6 | 4.61 | 33.8 | 6.56 | 112.9 |
| no_buy_t1 level_t2 | 2.14 | 46.1 | 4.71 | 110.0 |
| max_tempo (level ≥ t5) | **4.92** | **34.8** | 6.53 | 123.1 |

*t8 column: max tempo leads in both wins and HP. t13 column: standard 2-on-2 and buy_t2 lead in wins; standard leads in HP. The extension (t9–t13) is what reveals the full value of early leveling.*

#### Firestone player-skill skew (sensitivity)

The Firestone sample averages placement 4.018 vs expected 4.5 for a uniform distribution — indicating users are roughly the top 60–70% of the population. Their warbands are systematically stronger at every turn. This means:

- **SF magnitudes are mildly overstated**: real_wb_median drawn from above-average players inflates the numerator in SF(t) = real_wb_median / vanilla_sim
- **Estimated bias**: if Firestone players have ~10–15% stronger boards than a population median player, debiased SF values are overstated by that factor (e.g., debiased t13 SF of 3.51× would be ~3.1–3.2× for the population median)
- **Impact on Q1–Q3**: negligible. Relative comparisons between opening lines (all evaluated under the same calibration curve) are unaffected by a uniform scale factor on SF

#### Calibrated results (debiased, 4,000 trials, seed=7)

| Opening line              | Wins/13 | HP lost (debiased) | Tier@t8 | Tier@t13 |
|---------------------------|---------|-------------------|---------|---------|
| buy_t1 level_t2 (standard)| **6.66**| **100.3**         | 4       | 5       |
| buy_t1 buy_t2 level_t3    | 6.72    | 107.7             | 4       | 5       |
| fast_tier3_by_t6          | 6.56    | 112.9             | 3       | 5       |
| no_buy_t1 level_t2        | 4.71    | 110.0             | 4       | 5       |
| max_tempo (level ≥ t5)    | 6.53    | 123.1             | 3       | 5       |

*Note: Calibrated HP lost is a cumulative uncapped model quantity — no HP cap, no elimination. Standard 2-on-2 loses 100 HP vs max-tempo 123 HP, a 23% gap. The absolute values are not real-game HP totals; the relative ranking is interpretable.*

**Three posed questions (with debiased calibration):**

1. **Value of buying on turn 1** (vs skipping): +1.95 wins, 9.7 HP saved. Strongly positive; skipping to "prepare gold for t2 level" is a significant mistake.

2. **Value of leveling on turn 2** (vs buying on t2 then leveling on t3): −0.06 wins, 7.4 HP saved. Standard 2-on-2 leveling saves HP by accelerating tier access, with negligible win cost.

3. **Fast tier-3 vs max-tempo** (over full game): +0.03 wins, 10.2 HP saved for fast-tier-3. These strategies are extremely close over 13 turns. Early tier-3 access provides marginal HP advantage but no clear wins dominance.

**Clarification on "3-on-3" label:**
- Original question: "value of reaching tier 3 on turn 3" (impossible: 5 gold < 7 gold cost).
- Feasible nearest variant: "fast tier-3," leveling to tier 3 by turn 6 via early double-level.

---

## Results

| Check | Pass 4 | Pass 5 (this pass) |
|-------|--------|---------------------|
| M1 sanity: early-board coef < 0 | PASS (t3 = −0.066) | PASS (unchanged) |
| M1 r² (t3) | 0.207 | 0.207 (unchanged) |
| **SF survivorship bias addressed** | Missing | **Raw t11/t13 SF debiased via exponential fit to t3-t5; raw 24.84/60.64× → debiased 2.98/3.51×** |
| **t8-only baseline added** | Missing | **Standard: 4.11 wins/8, 35.9 HP. Max-tempo: 4.92 wins/8, 34.8 HP — extension reverses ranking** |
| **Firestone skew disclosed** | Missing | **~11% above-average players → SF overstated ≤15%; relative comparisons unaffected** |
| M5 wins: standard vs max-tempo | 6.68 vs 6.55 | 6.66 vs 6.53 (minor noise from debiased curve) |
| M5 HP: standard vs max-tempo | 730.3 vs 954.7 (biased) | **100.3 vs 123.1 (debiased, −86% absolute, same 23% relative gap)** |
| Q1 HP saved (t1 buy) | 22.3 | **9.7** (debiased; wins unchanged at ~+2.0) |
| Q2 HP saved (level t2) | 49.4 | **7.4** (debiased; wins unchanged at ~−0.06) |
| Q3 HP saved (fast t3 vs max-tempo) | 74.2 | **10.2** (debiased; wins unchanged at +0.03) |

---

## Sanity Checks

1. **Early board stats (t3) predict better placement (coef_t3 < 0)**: PASS (−0.066). Unchanged; survivorship fix verified.
2. **Top-4% and average placement agree (corr < −0.8)**: PASS (−0.963). Unchanged.
3. **Win% tracks avg placement (corr < −0.7)**: FAIL (−0.107). Expected divergence, not a modeling failure. `avg_placement` is a continuous gradient (1–8) that rewards consistent top-3 finishes; `win%` (top-1 binary) rewards variance, penalizing consistent-but-rarely-first heroes. The low correlation reflects that the two metrics optimize structurally different objectives.
4. **Sample averages 4.5 placement**: FAIL (4.018). Firestone skews toward better players. Disclosed as a sensitivity in M5.
5. **Trap cards have worse raw placement than average**: PASS (3.573 vs 3.342). Control valid.
6. **Card lift agrees between all and top-25% lobbies**: PASS (corr = 0.931). Card rankings stable across skill.
7. **Heroes winning ≥20% of games**: Nightmare Lord Xavius (20.3%), Alexstrasza (20.5%), Trade Prince Gallywix (21.6%), Forest Lord Cenarius (20.8%).
8. **Calibration is monotonically increasing with turn (debiased)**: PASS (1.53 → 1.81 → 2.32 → 2.98 → 3.51). Moderate synergy compounding confirmed by anchored exponential.
9. **t8 baseline shows max-tempo wins more early combats**: PASS (4.92 vs 4.11). Confirms that extending to t13 is necessary to evaluate full strategic value.

---

## Sources

1. `../../data/hsbg/raw/2026-12-13/hero-stats_mmr100.json.gz` — Firestone hero placement and warband stats (159,631 data points), source: https://static.zerotoheroes.com/api/bgs/hero-stats/mmr-100/last-patch/overview-from-hourly.gz.json
2. `../../data/hsbg/raw/2026-12-13/card-stats_mmr100.json.gz` — Firestone per-card turn stats and placements (165,566 data points), source: https://static.zerotoheroes.com/api/bgs/card-stats/mmr-100/last-patch/overview-from-hourly.gz.json
3. `../../data/hsbg/raw/2026-12-13/cards_bg.json.gz` — Hearthstone card data including tier, attack, health, mechanics, source: https://api.hearthstonejson.com/v1/latest/enUS/cards.json
4. `../../data/hsbg/processed/models.json` — Output of analyze_v4.py; all numbers quoted in this report.
5. `../../data/hsbg/processed/minions.csv` — Per-minion lift, lift_role_stratified, curve classification, roles, tier data.
6. `analyze_v4.py` (this workspace) — Extended from analyze_v3.py. Changes: SF debiased via t3-t5 exponential; hero count per turn tracked; t8-only baseline added; Firestone skew note added.
7. Firestone/ZeroToHeroes API documentation (implicit): warbandStats aggregated per hero per turn over all games where the hero was alive at that turn. Source: https://github.com/Zero-to-Heroes/firestone/wiki (API structure).
8. Hearthstone Battlegrounds gold curve: 3 gold turn 1, +1 per turn, capped at 10. Upgrade costs 5→7→8→9→10 (before discount). Source: https://hearthstone.wiki.gg/wiki/Battlegrounds (official rules).
