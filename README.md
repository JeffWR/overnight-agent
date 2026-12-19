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
python3 agent.py start --share 50                  # start NOW, detached (survives the chat)
python3 agent.py schedule --at 23:30 --share 50    # or every night via launchd (cron line on Linux)
python3 agent.py status                            # is it running? last passes
python3 agent.py stop
```

The Mac must be awake when a scheduled run starts (System Settings → Battery → Schedule,
or `pmset`). Once running, the job holds its own `caffeinate -i` until it ends.

## Rule: overnight runs are never children of a chat

**Night 1 (2026-12-13):** the run was launched from a Claude chat / Remote Control session.
When that session ended around 1 AM the run died with it, even though `caffeinate` kept the
Mac awake. A process started by a chat belongs to the chat's process tree and is killed
with it.

So long runs are always started by the OS:

| how | parent | use for |
|---|---|---|
| `agent.py start` (macOS) | launchd, one-shot job `com.overnight-agent.now` | start a night's run right now, from anywhere, including a chat |
| `agent.py start --nohup` (Linux/fallback) | new session via `setsid` | same, without launchd |
| `agent.py schedule` | launchd `com.overnight-agent.nightly` / cron | every night at a set time |
| `agent.py run` / `queue run` | whatever shell ran it | **only** short supervised tests |

`run` and `queue run` refuse to start inside a Claude Code session (they see `CLAUDECODE`
in the environment) unless you add `--foreground`. A pid lock in `state/agent.pid` keeps a
scheduled run and a manual `start` from overlapping. `start` and `schedule` mark their child
with `OVERNIGHT_DETACHED=1`. The check is tested: `tests/test_agent.py::DetachTests`, plus a
manual test that killed the launching shell's whole process group and confirmed the run
carried on.

## Command it from the website (ProjectHub HQ)

[project-hubs.com/hq](https://project-hubs.com/hq) is the CEO desk: write orders, standing
rules, focus and insights, set the token budget, pause every agent, and read finishing
reports. This computer is a worker that checks in with it.

1. On the HQ page press **Connect a computer**. It shows one line, once; run it here:
   `python3 agent.py hq connect --url ... --key ... --token phd_...`
   (saved to `~/.config/overnight-agent/hub.json`, readable only by you).
2. `python3 agent.py hq install` checks the HQ every 10 minutes under launchd. Each check
   takes a few seconds and exits. When orders are due and nothing is running, it claims
   them and starts a detached `queue run` with the HQ's budget share.
3. `python3 agent.py hq status` shows what the link sees; `hq tick` checks in once now.

What flows where:

- Orders become queue entries (`hub_id` set). Their status (picked up, working, done,
  partly done, failed) and the finishing report (MORNING.md + the deliverable) go back to
  the HQ. Orders cancelled on the website before they start are skipped.
- Active rules, focus and insights are added to every prompt of every role as
  "Standing orders from Jeff" (`core/skills.py`). Rules can target one agent.
- The HQ's ceiling can only lower `budget.ceiling`, never raise it. The pause switch makes
  the computer claim nothing.
- The computer holds only a device token. It can call two database functions
  (`hq_agent_pull`, `hq_agent_report`) and nothing else; disconnect it on the HQ page to
  revoke it.

## The company: branches, managers, workers

With ProjectHub's `supabase-hq-company.sql` applied, HQ runs as a tree: **you (CEO) >
branches** (Ironman, Academics, Career, Content, Finances, Workshop) **> managers** you talk
to (Kona the coach, Vector the data analyst, Echo for ideas...) **> workers** they hire.

```bash
python3 agent.py hq company            # the tree and what each manager is paid tonight
python3 agent.py hq shift --dry-run    # what a night shift would queue
```

- **Nightly shift.** With "Nightly shifts" on (project-hubs.com/hq/company), the first
  `hq tick` after `night_at` queues one `manager` task per paid manager. Its budget is the HQ
  share x the manager's pay. Once a night.
- **Managers plan, workers do.** `skills/manager` reads the manager's brief (persona, your
  votes and notes on its pitches, memos, connected branches) and writes `PLAN.json` (workers
  to hire) and `MEMOS.json`. `core/company.py` hires each worker as an HQ order under the
  manager, so you see it on the board, and runs it right after the manager on the rest of its
  budget. A worker may be a sub-manager, two levels deep at most.
- **Pitches.** Every finished task under a manager posts `PITCH.json` (2-5 spoken beats, one
  picture each) to the HQ, presented in that manager's voice at the morning meeting.
- **Pay** is set on the site from your votes (keep, standout, plateau); the computer just
  reads it. Orders you give a manager on HQ are tagged with it and pitched back by it.
- **Lift-out.** Branches only touch each other through connections and memos, so a branch
  (its managers + the skills they use) can be packaged and run alone.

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
agent.py            CLI: run, queue, start, status, stop, usage, tune, schedule, skills
core/detach.py      detached launch (launchd / setsid), chat-session guard, pid lock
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
