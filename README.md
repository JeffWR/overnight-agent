# overnight-agent

A small, budgeted agent that drives **Claude Code headless** overnight. You give it a task
and a share of your 5-hour usage window ("use 50%"); it loops **build → check → report →
compress** until the work passes review or the share is spent, then leaves you a
`MORNING.md`. Every run is logged, and a tuner learns from the logs so the next run picks
better models, estimates cost better and avoids past mistakes.

Architecture lecture: [docs/architecture.html](docs/architecture.html) (open in a browser).

Python 3.11+ (macOS ships 3.9: `brew install python`), standard library only. Needs the `claude` CLI, signed in to your Pro plan.

## Quick start

```bash
git clone https://github.com/JeffWR/overnight-agent && cd overnight-agent
python3 agent.py usage                       # what usage reading can it see right now?
python3 agent.py run "Compare 3 Ironman 70.3 taper protocols, with evidence" --share 20
cat workspace/*/MORNING.md
```

Overnight:

```bash
python3 agent.py queue add "Research: best open-source Strava analytics tools"
python3 agent.py queue add "Draft a 12-week base-building plan, 8h/week" --skill produce
python3 agent.py schedule --at 23:30 --share 50   # macOS launchd (prints a cron line on Linux)
```

The Mac must be awake at that time (System Settings → Battery → Schedule, or `pmset`).

## How it works (one paragraph each)

**Loop** (`core/loop.py`). Each pass: free code checks → **build** call (does the next step,
writes the deliverable and `NOTES.md`) → free checks again → **check** call (a read-only
reviewer returns `{score, done, issues, next_step}`) → **report** (code appends one line to
`PROGRESS.md`) → **compress** (a cheap model shrinks `NOTES.md` when it grows). Every call
starts with a fresh context; memory is the files. Stops on: done, budget, stalled score,
repeated errors, deadline, or pass limit. A **final** call always writes `MORNING.md` and
1-3 `LESSON:` lines.

**Claude** (`core/claude.py`). `claude -p --output-format stream-json --verbose
--dangerously-skip-permissions --no-session-persistence`, run with the run's workspace
folder as its working directory. Strips `ANTHROPIC_API_KEY` so calls use your plan.

**Budget** (`core/budget.py`). See below.

**Skills** (`skills/<name>/`). A folder = a capability: `skill.toml` (roles, models, turn
limits, tool limits, free checks) + prompt templates + optional `checks.py`. Add a skill by
copying a folder. `core/` never names a skill.

**Tuner** (`core/tuner.py`). Before and after each run it re-reads every `runs/*/log.jsonl`
and writes `state/tuning.json` + `state/lessons/<skill>.md`: which build model gives most
score per budget point (epsilon-greedy), median pass cost, compress cost, final-report
reserve, how often to compress, and tokens-per-window calibrated from real readings.
Delete `state/` to forget everything. `python3 agent.py tune` shows what it learned.

## How usage is measured (and what is verified)

`--share 50` means 50 percentage points of the 5-hour window, counted from where the
window was when the run started. Window resets during the run are handled (the new window
counts from 0). Probes, first that works wins (`[budget].probes`):

| probe | what | status |
|---|---|---|
| `stream` | `rate_limit_event` lines in each call's stream-json, `utilization` 0-1 | Documented by SDK wrappers. Some reports say `utilization` is only filled near limits. **Not verified on a Pro account.** |
| `oauth` | `GET api.anthropic.com/api/oauth/usage` with your Claude Code login token (Keychain `Claude Code-credentials` on macOS) — the number `/usage` shows | **Unofficial**, used by community status-line tools. May change. Read-only. Remove from `probes` to disable. |
| `statusline_cache` | `tools/statusline.sh` caches `rate_limits.five_hour.used_percentage` from Claude Code's status line JSON (officially documented, Pro/Max only) | Fresh only while you use Claude Code interactively. Good for the starting baseline. |
| `tokens` | weighted tokens ÷ tokens-per-window | Fallback. Starts at a third-party Pro estimate (44k), which is conservative; the tuner replaces it with a calibrated number once real readings exist. |

Run `python3 agent.py usage` on your Mac to see which probe works for you. If it prints a
percentage, the budget is real; if not, the first run will tell you in `runs/*/log.jsonl`
(`probe=stream` vs `probe=tokens`).

## Safety

Permissions are skipped, so Claude can run any command without asking. Limits in place:
each run's working directory is its own `workspace/<run>/` folder; skills deny `rm -rf`,
`sudo` and `git push`; the reviewer is read-only; budget, pass and time limits all stop the
run. This is not a sandbox: a skipped-permission call *can* reach outside the folder. Keep
secrets out of this machine's reachable paths, or run it in a container/VM for anything
beyond research.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

Uses `tests/fake_claude.py`, which simulates calls and the 5-hour window offline.

## Layout

```
agent.py            CLI: run, queue, usage, tune, schedule, skills
config.toml         all defaults (nothing is hard-coded in core/)
core/loop.py        the loop
core/claude.py      the only place that talks to Claude
core/budget.py      usage meter and probes
core/skills.py      plug-in loader + free checks
core/tuner.py       learning from logs
skills/research/    web research → report.md
skills/produce/     plans, drafts, scripts → output.md
tools/statusline.sh optional usage probe for your interactive sessions
schedule/           launchd template
```
