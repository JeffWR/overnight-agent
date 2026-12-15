# skills/brief: morning brief

Branch: `overnight/brief-skill`
Compare: https://github.com/JeffWR/overnight-agent/compare/claude/project-thread-tq7d63...overnight/brief-skill

## What works

- **`python3 agent.py brief`** — gathers inputs (calendar, Strava, HQ, overnight runs), runs the
  brief skill (Claude writes `brief.md`), prints it, and posts it to HQ as "Daily brief YYYY-MM-DD".
- **`python3 agent.py brief --dry-run`** — prints the gathered JSON without calling Claude.
- **`python3 agent.py brief --schedule --at 06:30`** — installs a launchd job (macOS) or cron line
  (Linux) to run the brief every morning at 06:30.
- **`python3 agent.py brief --no-post`** — write the brief locally only, don't post to HQ.
- **`python3 agent.py brief --date 2026-12-14`** — brief for a specific date.

## How to try it

```bash
# 1. Add a calendar config (skip if you have no ICS feed):
mkdir -p ~/.config/overnight-agent
echo '{"url": "https://calendar.google.com/calendar/ical/...your.ics"}' \
  > ~/.config/overnight-agent/calendar.json
chmod 600 ~/.config/overnight-agent/calendar.json

# 2. Run a dry-run to check inputs:
python3 agent.py brief --dry-run

# 3. Run the real brief (requires Claude Code and HQ connected):
python3 agent.py brief --no-post   # local only first time
python3 agent.py brief             # + posts to HQ

# 4. Schedule it at 6:30 AM:
python3 agent.py brief --schedule --at 06:30
```

## Jeff must do (before the brief can post)

### SQL: add `hq_agent_post_brief` to the ProjectHub HQ database

The brief posts as a free-standing report (no order). Add this function to
`supabase-hq.sql` in `JeffWR/ProjectHub` and run it in the Supabase SQL editor:

```sql
-- Table to hold free-standing agent reports (briefs, digests, etc.)
-- Run once; re-running is safe.
create table if not exists agent_briefs (
  id          bigint generated always as identity primary key,
  device_id   uuid not null references agent_devices(id),
  title       text not null,
  body        text,
  created_at  timestamptz not null default now()
);

-- RLS: only the owning user can read their own briefs.
alter table agent_briefs enable row level security;

drop policy if exists "owner reads briefs" on agent_briefs;
create policy "owner reads briefs" on agent_briefs
  for select using (
    device_id in (select id from agent_devices where user_id = auth.uid())
  );

-- RPC called by the agent.  Verifies the device token, inserts the row.
create or replace function hq_agent_post_brief(
  p_token text,
  p_title text,
  p_body  text default null
) returns void
language plpgsql security definer as $$
declare
  v_device_id uuid;
begin
  select id into v_device_id
  from agent_devices
  where token = p_token
  limit 1;

  if v_device_id is null then
    raise exception 'invalid token';
  end if;

  insert into agent_briefs (device_id, title, body)
  values (v_device_id, p_title, p_body);
end;
$$;
```

> **Note on duplicate policy guard:** `drop policy if exists` before `create policy` makes
> re-running this SQL idempotent — same pattern as the rest of `supabase-hq.sql`.

### calendar.json config

Create `~/.config/overnight-agent/calendar.json` (chmod 600):
```json
{"url": "https://calendar.google.com/calendar/ical/YOUR_CALENDAR_ID/basic.ics"}
```
Any public or authenticated ICS URL works. macOS Calendar also exports ICS URLs.

### Strava data

If `data/strava/activities.jsonl` exists (written by `python3 agent.py strava pull` from the
`overnight/coach-skill` branch), the brief will include recent training automatically.

## Checks run

```
python3 -m unittest discover -s tests
```
56 tests, all pass. 27 new tests cover:
- ICS parsing: one-time events, all-day events spanning today, RRULE DAILY/WEEKLY with BYDAY
- Edge cases: unfolded lines, empty ICS, events that do not fall on today
- Strava: fixture loading, old-activity cutoff, summarise_activity(), missing file, malformed lines
- Hub.post_brief() RPC call and body truncation
- hub_context() with fake HQ server
- Full gather() with and without data
- checks.py has_sections() pass and fail paths

## What's unfinished

- The brief skill runs through the full Claude loop (build → check → compress → final), which costs
  budget. For a ~400-word brief this is 1–2 passes; it could be a single fast call if Jeff wants
  to optimise cost later.
- If Jeff's HQ does not yet have the `hq_agent_post_brief` function, posting will fail with a
  hub.HubError; the brief is still written locally and the error is printed without crashing.
- The ICS parser handles FREQ=DAILY and FREQ=WEEKLY with BYDAY. It does not handle MONTHLY,
  YEARLY, complex EXDATE exclusions, or VTIMEZONE blocks (all DTSTART values are treated as
  local time). Sufficient for a typical Google/Apple calendar.
- `overnight_runs` reads from `runs/*/log.jsonl` (the agent's runs directory per config). If Jeff
  keeps runs elsewhere, update `cfg["agent"]["runs_dir"]`.
