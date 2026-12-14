# Instructions for Claude working in overnight-agent

## Launching runs (hard rule, learned on night 1, 2026-12-13)

Never start an overnight or long run as a child of a chat, Remote Control session or
terminal tab. On night 1 the run was launched from a Remote Control session; when the
session ended around 1 AM the agent died with it, even though `caffeinate` kept the Mac awake.

- To start a run now: `python3 agent.py start --share <N>` (or `start --task "..."`).
  On macOS this hands the run to launchd; on Linux use `start --nohup` (setsid).
- macOS privacy (TCC): launchd jobs cannot read ~/Desktop, ~/Documents or ~/Downloads; they
  hang on an invisible permission prompt. While the repo lives on the Desktop, `start` uses a
  setsid process instead (automatic), and `schedule` (launchd) will not work until the repo
  moves (e.g. to ~/overnight-agent) or python3 gets Full Disk Access.
- For a nightly run: `python3 agent.py schedule --at HH:MM --share <N>` (launchd; repo must be off
  the Desktop). For tonight only, from anywhere: `python3 agent.py start --at 23:30 --share <N>`
  (detached now, waits, then runs; holds caffeinate only once it starts).
- Don't pass a short `--hours` to dodge a busy window: waits for a reset no longer count against it,
  and the queue keeps going after the reset (learned 2026-12-14, 7 of 8 tasks never ran).
- Check and end runs with `python3 agent.py status` and `python3 agent.py stop`.
  Never `kill` by hand without checking `status` first.
- `agent.py run` / `queue run` from a chat are for short supervised tests only, with
  `--foreground`. Don't remove or bypass the guard in `core/detach.py`.
- After launching, confirm with `status` that the run shows as `detached` before ending
  the session, and tell the person how to check on it in the morning.

## Working on the code

- Python standard library only; must run on the Python macOS ships (3.9, see core/tomlcompat.py).
- Behaviour lives in config.toml and skills/<name>/, not hard-coded in core/.
- Run `python3 -m unittest discover -s tests` before pushing; tests use tests/fake_claude.py,
  never real Claude calls.

## ProjectHub HQ link

- The website project-hubs.com/hq (repo JeffWR/ProjectHub, schema in supabase-hq.sql) is
  where Jeff gives orders, rules and budget. `core/hub.py` + `agent.py hub ...` is this side.
- `hq tick` must stay short and exit; it starts real work only through `detach.start`.
- Never put a Supabase service key on the computer; the device token + the two hq_agent_*
  functions are the whole interface. Tests use the fake server in tests/test_hub.py.
