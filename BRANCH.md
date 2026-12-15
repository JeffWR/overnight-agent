# Notion bridge

Branch: `overnight/notion-bridge`
Compare: https://github.com/JeffWR/overnight-agent/compare/claude/project-thread-tq7d63...overnight/notion-bridge

## What works

- **`core/notion.py`** — stdlib Notion API client (no third-party packages)
  - `NotionClient.query_database(db_id)` — queries a Notion database and auto-paginates using `start_cursor` until `has_more` is false
  - `NotionClient.create_page(parent_id, title, children)` — creates a child page under a parent
  - `NotionClient.append_block_children(block_id, children)` — appends blocks 100 at a time (Notion's per-request limit)
  - `_text_blocks(text)` — splits markdown text into Notion paragraph blocks, respecting the 2000-char per rich_text entry limit
  - Rate-limit aware: `_MIN_INTERVAL = 0.4s` between requests (2.5 req/s, well under Notion's 3/s average); 429 responses are retried up to 3 times using the `Retry-After` header

- **`agent.py notion pull`** — reads all configured databases and writes `data/notion/<name>.jsonl` (one JSON page object per line). Skips entries whose ID is still the placeholder string.

- **`agent.py notion push-report <file>`** — creates a Notion page under the configured `report_parent`, using the filename stem as the title. Splits long reports into multiple `append_block_children` calls.

## How to try it

1. Create a Notion integration at notion.so/my-integrations and copy the secret token.
2. Configure the token:
   ```
   mkdir -p ~/.config/overnight-agent
   echo '{"token":"secret_..."}' > ~/.config/overnight-agent/notion.json
   chmod 600 ~/.config/overnight-agent/notion.json
   ```
3. Share the databases and the report parent page with the integration in Notion (three-dot menu → Connections).
4. Edit `config.toml [notion]` — replace the placeholder IDs with real Notion IDs:
   ```toml
   [notion]
   report_parent = "32-char-hex-page-id"  # e.g. the Command Center page
   [notion.databases]
   reminders_tasks = "32-char-hex-db-id"
   agents          = "32-char-hex-db-id"
   training_log    = "32-char-hex-db-id"
   ```
   IDs appear in the Notion URL: `notion.so/<workspace>/<id>?v=...` (strip dashes).
5. Pull databases: `python3 agent.py notion pull`
   — writes `data/notion/reminders_tasks.jsonl`, `data/notion/agents.jsonl`, `data/notion/training_log.jsonl`
6. Push a report: `python3 agent.py notion push-report reports/my-report.md`
   — creates a new page under `report_parent`

## Checks run

```
python3 -m unittest discover -s tests
```
48 tests, all pass. 19 new tests in `tests/test_notion.py` cover:
- pagination (small and 250-page dataset requiring 3 requests)
- database query with filter
- page creation with and without children
- append_block_children batching (100 per request)
- 429 rate-limit retry
- bad-token error
- `_text_blocks` empty input, multi-paragraph split, >2000-char chunk split
- `load_conf` / `save_conf` (chmod 600)
- CLI `notion pull` writing JSONL
- CLI `notion push-report` creating a page
- CLI `notion pull` skipping placeholder IDs

## What Jeff must do before using

1. Create a Notion internal integration (notion.so/my-integrations) and save the token to `~/.config/overnight-agent/notion.json` (chmod 600).
2. Share each database and the report-parent page with the integration inside Notion.
3. Replace the three `REPLACE_WITH_DB_ID` values and the `report_parent` placeholder in `config.toml [notion]` with real Notion IDs.

## What is not finished

- No markdown-to-Notion-blocks conversion: `push-report` sends paragraphs only (no headings, bullets, code blocks). Good enough for plain text; a future pass could add heading/bullet detection.
- No incremental pull (delta sync): `notion pull` overwrites the whole JSONL each time.
- No `notion auth` subcommand for interactive token setup (token must be written manually for now).
