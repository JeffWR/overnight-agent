# overnight/integration: coach + brief + career skills merged

Branch: `overnight/integration`
Compare: https://github.com/JeffWR/overnight-agent/compare/claude/project-thread-tq7d63...overnight/integration

## Merged branches

| Branch | Commits | What it adds |
|---|---|---|
| `overnight/coach-skill` | 91d1964, d962225, e3bef63 | Strava pull, training-load calculator, Ironman coach skill |
| `overnight/brief-skill` | 60dfd2c, 013fd38 | Morning brief skill (ICS calendar + Strava + HQ context) |
| `overnight/career-skill` | 5482390 | Resume tailoring, cover note, interview questions |

## Conflicts resolved

**`agent.py` (~line 549):** both `coach-skill` and `brief-skill` added a new subcommand
parser after the `hq` block.  `coach-skill` added `strava`; `brief-skill` added `brief`.
Resolution: include both parsers in sequence (strava, then brief).

No other conflicts.  `core/hub.py`, `core/loop.py`, `core/strava.py`, and all skill folders
touched non-overlapping lines.

## What works

### `python3 agent.py strava <action>`
Pull Strava activities and compute training load:
```bash
python3 agent.py strava auth             # save OAuth tokens to ~/.config/overnight-agent/strava.json
python3 agent.py strava pull --days 60   # write data/strava/activities.jsonl
python3 agent.py strava load             # print weekly TSS / PMC; write data/strava/load.json
python3 agent.py strava load --lthr 155 --ftp 250
```

### `python3 agent.py run --skill coach "Research tapering for an Ironman"`
Ironman coach skill: reads `data/strava/load.json` (if present), runs build → check loop,
writes `MORNING.md` with training-load context.

### `python3 agent.py brief`
Morning brief: gathers ICS calendar, Strava, HQ orders, overnight run results, runs the
brief skill, writes `brief.md`, and optionally posts it to HQ.
```bash
python3 agent.py brief --dry-run              # print inputs only, skip Claude
python3 agent.py brief --no-post              # local brief only
python3 agent.py brief --date 2026-12-14      # specific date
python3 agent.py brief --schedule --at 06:30  # install daily launchd/cron job
```

### `python3 agent.py run --skill career "Tailor resume for <job posting URL>"`
Career skill: researches the company, writes `resume.md` (tailored, honest reorder/reword),
`cover.md` (3-para cover note), and `questions.md` (5 likely interview Qs with approach notes).
Free checks: resume ≤700 words, all employers verified against base_resume.md, cover ≥80 words.

Weekly job-search template: `docs/career-search.md`.

## Checks run

```
python3 -m unittest discover -s tests
```
**116 tests, all pass.**  Covers:
- Strava OAuth, pull, weekly-TSS, PMC (CTL/ATL/TSB), training-load JSON
- Brief: ICS parsing (one-time/all-day/RRULE DAILY/WEEKLY), Strava fixture, hub.post_brief,
  hub_context, full gather(), checks.py has_sections()
- Career: word count, employer verification, cover length, 5-question requirement

## Jeff must do

### SQL for the brief feature
Add `hq_agent_post_brief` to `JeffWR/ProjectHub` (`supabase-hq.sql`) and run once:

```sql
create table if not exists agent_briefs (
  id          bigint generated always as identity primary key,
  device_id   uuid not null references agent_devices(id),
  title       text not null,
  body        text,
  created_at  timestamptz not null default now()
);
alter table agent_briefs enable row level security;
drop policy if exists "owner reads briefs" on agent_briefs;
create policy "owner reads briefs" on agent_briefs
  for select using (
    device_id in (select id from agent_devices where user_id = auth.uid())
  );
create or replace function hq_agent_post_brief(
  p_token text, p_title text, p_body text default null
) returns void language plpgsql security definer as $$
declare v_device_id uuid;
begin
  select id into v_device_id from agent_devices where token = p_token limit 1;
  if v_device_id is null then raise exception 'invalid token'; end if;
  insert into agent_briefs (device_id, title, body) values (v_device_id, p_title, p_body);
end; $$;
```

### Config files needed at runtime (not committed)

| File | Purpose |
|---|---|
| `~/.config/overnight-agent/strava.json` | Strava OAuth tokens (created by `strava auth`) |
| `~/.config/overnight-agent/calendar.json` | `{"url": "https://…ics"}` for ICS feed |
| `~/.config/overnight-agent/hub.json` | HQ device token (created by `hq connect`) |

### Career skill: provide a base resume

Place your base resume at a path the skill can read (configure in the task prompt or
`skills/career/skill.toml`).  Example task:

```
agent.py run --skill career \
  "Tailor ~/Documents/resume.md for https://example.com/job/12345"
```

The `docs/career-search.md` template has a weekly "find 10 internships" workflow.
Update the year (currently shows 'summer 2025 or rolling' example text — stale).

## What's not finished

- Brief cost: runs the full build→check loop (1–2 passes, ~1–2% budget). A single fast
  call would be cheaper; not worth optimising until usage is clearer.
- Strava OAuth: `strava auth` opens a local callback server. The redirect URI must be
  registered in your Strava API app settings (`http://localhost:8000/callback`).
- ICS parser: handles `FREQ=DAILY` and `FREQ=WEEKLY` with `BYDAY`. Does not handle
  `MONTHLY`, `YEARLY`, complex `EXDATE`, or `VTIMEZONE` (all times treated as local).
- `docs/career-search.md` example text references 'summer 2025'; update to current year.
