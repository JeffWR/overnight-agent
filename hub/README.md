# hub: the Command Center website

A one-page dashboard for the whole automation system: today's reminders, this week's
plan vs actual, 12 weeks of training volume, the coach's latest report, injuries, every
agent and its status, and race countdowns.

```bash
python3 agent.py hub --fetch --open     # pull Notion, rebuild hub/site/index.html, open it
python3 agent.py hub                    # rebuild from the last snapshot (no network)
```

## How it's built (and why)

```
Strava ──(Strava sync agent, nightly)──► Notion databases ◄── weekly coach, reminders, you
                                              │
                         hub/notion.py  (one API call per database)
                                              ▼
                               hub/data/snapshot.json  (plain JSON)
                                              │
                         hub/build.py   (all the math, in Python)
                                              ▼
                               hub/site/index.html  (one static file)
```

- **Notion is the single source of truth.** Agents write to Notion; Notion is where you
  edit and tick things off. The website only reads. Nothing is stored in two places, so
  nothing can drift out of sync. Strava data reaches the site through the Training Log,
  so the site never needs Strava credentials.
- **Snapshot, then build.** Fetching (slow, needs a token, can fail) is separate from
  building (fast, offline, deterministic). Tests build from a fake snapshot, and you can
  rebuild the page without touching the network.
- **Static HTML, no framework.** One ~20 KB file with the data baked in. It opens
  instantly on a phone, needs no server, and can live anywhere: a claude.ai artifact,
  GitHub Pages, or a file on your desktop. React + an API would add a build step, a host
  and a bill for what is a page you read twice a day.
- **Standard library only.** `urllib` talks to Notion; charts are hand-written SVG. It
  runs on the Python macOS ships (3.9), like the rest of this repo.
- **Where is Supabase?** Not needed yet. It becomes the shared store when an agent needs
  real queries over lots of data (e.g. per-second Strava streams for the analyst agent).
  Then `snapshot.py` gains a second source and the page stays the same.

## Refreshing the data

The page is as fresh as its last snapshot. To fetch from Notion directly:

1. notion.so/profile/integrations → **New integration** (internal) → copy the secret.
2. In Notion, open **Command Center** → `•••` → **Connections** → add the integration
   (sub-pages, including the Ironman hub, inherit it).
3. `export NOTION_TOKEN=ntn_...` (put it in `~/.zshrc`, never in the repo), then
   `python3 agent.py hub --fetch`.

Until then, Claude can rebuild it from the Notion connector and republish the artifact.

## Changing it

- Database ids, races, timezone, chart length: `[hub]` in `config.toml`.
- Notion column names the builder reads: constants at the top of `hub/build.py`.
- A new panel: add a field in `model()` (data) and a block in `TEMPLATE` (layout).
- Tests: `tests/test_hub.py`.
