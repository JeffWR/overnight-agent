# Battlegrounds research, night 1 (Season 15 "Warped Empire", patch 37.2.2)

Date: 2026-12-13. Data: 159,631 games of hero stats and 165,566 games of card stats from Firestone's
public feed (patch period "last-patch", pulled 00:29 PST), plus the current card database from
HearthstoneJSON and your 4.4-hour recording. Every number below can be re-run with
`python3 tools/hsbg/fetch.py && python3 tools/hsbg/analyze.py`.

## 1. The short version

1. **Early board strength is the only power curve that clearly shows up in the placement data.**
   Across 107 heroes, board stats on turn 5 explain 15% of the spread in average placement. Board
   stats on turn 11 explain 3%, and their sign is the wrong way round. That is survivorship bias:
   only players who are still alive have a turn-11 board. So the data can't value late scaling yet.
   It needs a survival correction, which is the first job for the next run.
2. **Always buy on turn 1. Which minion you buy barely matters.** In the no-hero-power toy model,
   skipping the turn-1 buy costs about 6.7 health by turn 8 and halves your combat wins (2.1 vs 4.1
   of 8). In the real data, the best and worst turn-1 minions are only 0.26 placements apart.
3. **Win rate and average placement measure different things this patch.** Across heroes, top-4
   rate and average placement move together (r = −0.96), but win% and average placement barely do
   (r = −0.11). Gallywix, Cenarius, Xavius and Alexstrasza each win 20%+ of games yet average only
   3.8 to 4.25. If you play for MMR, rank heroes by top-4%. If you need 1sts, those heroes are the
   high-variance picks.
4. **Card-level stats can be misleading.** All 21 Undead minions score below their same-tier,
   same-turn alternatives, yet public comp sites list Undead Overflow as a top comp (avg 3.14).
   Your rule applies: the comp's actual results win. A single card's stats mix players who commit to
   the comp with players who dabble in it. So **the in-game advisor has to judge a card in the
   context of your board**, not by the card's average.
5. **Your session:** 10 games, average placement 3.2, 80% top 4, two 1sts, MMR 5,862 → 7,018
   (+1,156). You beat your hero's data average in 7 of 10 games. The only blow-up was E.T.C. (8th,
   −97), with 1 minion on turn 6.

## 2. Assumptions (read these before the numbers)

- **A0, the sample.** Firestone users are better than the population: their games average 4.02,
  not 4.5. Treat every placement as relative to other tracker users, not absolute.
- **A1, no hero powers.** In the toy model, a minion is worth the mean stats of its tier:
  T1 4.0, T2 5.6, T3 6.4, T4 8.8, T5 11.0, T6 13.1, T7 23.8 (Solos pool, 253 minions).
- **A2, survivorship control.** A card is compared with *all minions of the same tier played on the
  same turn* ("lift", in placements; positive is better). This removes "anyone alive on turn 13
  places well", but not the comp-dilution issue in finding 4.
- **A3, small samples.** Heroes are shrunk toward 4.5 with a 300-game prior. Any hero-tribe pair
  under a few hundred games is ignored. Example: Millhouse with Pirates shows −2.35, but Millhouse
  has been banned from Pirate lobbies since 37.2, so that number is an artifact.
- **A4, combat.** In the toy model, P(win) = logistic(3 · ln(my stats / their stats)), opponent
  stats vary ±30%, and damage = their tier + half their minions.

## 3. Models and results

### M1: tempo vs scaling across heroes
Placement is regressed on standardized log board stats. A negative coefficient means better.

| predictor | coef | R² alone |
|---|---|---|
| board stats, turn 5 | −0.064 | 0.15 |
| board stats, turn 11 | +0.039 (biased) | 0.03 |
| combat win rate, turns 4–7 | −0.072 | — |
| combat win rate, turns 10–13 | +0.005 | — |

Read: a hero whose early board is 1 SD stronger places about 0.07 better on average. The late-game
numbers are not usable until they are corrected for survival.

### M5: opening lines, no hero powers, equal health (turns 1–8)
| line | combat wins of 8 | health lost by T8 | tier on T8 | board stats T8 |
|---|---|---|---|---|
| buy T1, level T2 (standard) | 4.10 | 19.0 | 4 | 55 |
| **skip the T1 buy**, level T2 | 2.12 | 25.7 | 4 | 55 |
| buy, buy, level T3 | 4.42 | 18.7 | 4 | 47 |
| 3-on-3 (tier 3 on turn 3) | 4.63 | 17.3 | 3 | 45 |
| max tempo (no level before T5) | 4.95 | 17.1 | 3 | 40 |

Read: tempo lines save 2 health by turn 8, but they end that turn with 18–27% less board and a
tier lower. The model stops at turn 8, so it can't yet score the payoff of leveling. **It does not
show that leveling fast is better.** The overnight agent read it that way in its games report, and
I've corrected that here. The turn-13 version is queued.

### M3: minion categories (by *when* a card beats same-tier alternatives)
253 Solos minions: 33 early tempo, 12 late scalers, 14 all-game, 15 traps, 177 filler. Full table:
`data/hsbg/processed/minions.csv`.
- **All-game:** Champion of Sargeras, Cutthroat K'Thir, Faceless Operative, Captain Sanders,
  Deepwater Chieftain, Sprightly Scarab (lift +0.16 to +0.19).
- **Late scalers:** Voidtouched Geopriestess, Greymist Infiltrator, Brutal Bristlethorn, Sewer Lord,
  Crooked Banker, Shambling Shadowfiend.
- **Early tempo:** Ominous Ooze and Sickly Ooze are clean results. Goldrinn and Tichondrius top the
  raw list, but a tier-6 card played by turn 5 means a high-roll, so ignore those two.
- **Traps (below same-tier alternatives at every stage):** Tortollan Blue Shell, Saronite Colossus,
  Wintergrasp Ghoul, Graveyard Skulker, Disguised Graverobber, Crypt Crawler. Most of them are Undead,
  which is the finding-4 caveat again.
- **Robustness check:** card lift in all lobbies vs top-25% lobbies correlates at r = 0.93, so the
  card signal holds across skill levels.

### M4: best turn-1 buys (real data, average placement of 3.98 for any turn-1 buy)
Aberrant Tentacle +0.12, Emerald Proto-Whelp +0.11, Zoatroid +0.09, Cord Puller +0.08 … Wrath
Weaver −0.11, Risen Rider −0.14. These spreads are tiny next to the value of buying at all.

### Heroes (shrunk average placement, all lobbies)
C'Thun 3.64, Drest'agath 3.65, Cariel 3.70, King Mukla 3.72, Patchwerk 3.80, The Curator 3.80.
Caveat: 37.2.2 cut C'Thun's and Drest'agath's armor from 12 to 10, and I can't confirm the feed's
"last-patch" window starts after that patch. Full list with each hero's best tribe:
`data/hsbg/processed/heroes.csv`.

### Hero-dependent tribes (M6)
How much a tribe's value swings by hero (SD of placement impact): Elemental 0.36 is by far the most
hero-dependent, then Pirate 0.23 (inflated by the Millhouse artifact) and Mech 0.16. Demon,
Dragon, Undead, Murloc and Quilboar are about 0.07 (hero-neutral). So Elementals need the right
hero, and the rest can be judged on their own.

## 4. Your games (the agent read 533 frames of your recording)
| # | Hero | Place | MMR | vs hero avg |
|---|---|---|---|---|
| 1 | Forest Lord Cenarius | 3 | +214 | +1.25 |
| 2 | Elise Starseeker | 1 | +300 | +3.25 |
| 3 | Pyramad | 4 | +87 | −0.05 |
| 4 | Zephrys | 2 | +200 | +2.22 |
| 5 | Mutanus | 5 | +2 | −1.03 |
| 6 | Malygos | 4 | +60 | −0.03 |
| 7 | Morchie | 2 | +141 | +1.90 |
| 8 | E.T.C. | 8 | −97 | −3.89 |
| 9 | Vanessa the Ringleader | 1 | +158 | +2.92 |
| 10 | Morchie | 2 | +91 | +1.90 |

Lessons I'd keep:
- **Your 8th cost more than a 1st earned at this MMR** (−97 vs +158). Protecting the floor (turn-6
  board, health) pays more than chasing ceilings.
- Two of your five top-2 finishes (Elise 1st, Zephrys 2nd) came on heroes the data rates weak
  (average 4.2+). The data says you are out-executing hero choice, so better hero picks are cheap extra MMR. One caveat: I can't see
  which heroes you were offered.
- Lessons in the agent's report that I'd drop: "level aggressively" (the M5 misread above) and
  "never play Dragons" (tribe-average lift has the same dilution problem as Undead).
- One recording frame shows a "Trinket Shop", but trinkets were rotated out in Season 15. Check
  game 6's frames before trusting that detail.

## 5. What the agent was missing, and what I changed
| gap | fix |
|---|---|
| Needed Python 3.11; your Mac has 3.9 | stdlib TOML fallback (`core/tomlcompat.py`) |
| Headless Claude wasn't signed in | you ran `claude auth login` |
| The usage % it expected inside calls isn't there (Pro sends no `utilization`) | reads the real % from the usage endpoint after every call |
| Token fallback assumed 44k tokens per window; one real pass was 230–340k tokens for 5–10 points | tuner now calibrates from real readings (about 3.4–4.6M weighted tokens per window) |
| "50%" was one total for the run | **per-window cap**: each 5-hour window gets 50%, then it waits for the reset; queued tasks share the cap |
| No Battlegrounds data or skill | `tools/hsbg/` (fetch, analyze, frame grabber without ffmpeg) + `skills/hsbg` |
| **Still missing:** the run died at 01:10 while waiting for the 2 AM reset, because it was started from my session, which ended overnight | next time, start it with `python3 agent.py schedule` (launchd), so it doesn't depend on any chat session |
| **Still missing:** the reviewer passed a report that misread a table (score 8/10) | the check prompt should recompute the numbers a report quotes |
| **Still missing:** Firestone trinket/anomaly stats return 403, comp stats are from 2025 | use the public comp sites, or Firestone's in-app data via your tracker |

Budget used: in the first window the agent took usage from 20% to 43% and stopped, because the
next pass (about 7.5 points) would have crossed the 50% cap. It worked as designed.

## 6. Next run (queued)
1. Finish the Season 15 playbook. Its first pass scored 7/10: it still needs Jeef's own guides and
   Tier7 comp pages.
2. Quant review: survival-corrected M1, a turn-13 M5 calibrated to real warband curves, and a
   better card control that conditions on comp.
3. For the advisor: the data needs to be **card value given your board and hero**. That means
   per-game logs (your Firestone/HDT replays or game logs) rather than public averages. That's the
   main input phase 2 needs.

Files: `data/hsbg/processed/*.csv`, `models.json`; agent reports in this folder
(`agent-your-games.md`, `agent-season15-playbook-draft.md`); raw data in
`data/hsbg/raw/2026-12-13/` (gzipped).
