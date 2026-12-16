"""Notion API client (stdlib only). Bearer auth + database pagination + page creation.

Config: ~/.config/overnight-agent/notion.json (chmod 600)
{
  "token": "secret_..."
}
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

CONF = Path(os.environ.get("OVERNIGHT_NOTION_CONF",
                           "~/.config/overnight-agent/notion.json")).expanduser()
API_BASE = "https://api.notion.com/v1"
API_VERSION = "2022-06-28"
_MIN_INTERVAL = 0.4   # 2.5 req/s, well under Notion's 3/s average rate limit


class NotionError(RuntimeError):
    pass


def load_conf(path: Path | None = None) -> dict | None:
    p = path or CONF
    try:
        c = json.loads(p.read_text())
    except (OSError, ValueError):
        return None
    return c if c.get("token") else None


def save_conf(token: str, path: Path | None = None):
    p = path or CONF
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"token": token}, indent=2))
    p.chmod(0o600)


def text_blocks(text: str) -> list[dict]:
    """Split text into Notion paragraph blocks (2000-char limit per rich_text entry)."""
    blocks = []
    for para in text.split("\n\n"):
        para = para.strip()
        if not para:
            continue
        # Each rich_text content entry has a 2000-char limit
        chunks = [para[i:i + 2000] for i in range(0, len(para), 2000)]
        blocks.append({
            "object": "block",
            "type": "paragraph",
            "paragraph": {
                "rich_text": [
                    {"type": "text", "text": {"content": chunk}}
                    for chunk in chunks
                ]
            },
        })
    return blocks or [{"object": "block", "type": "paragraph",
                       "paragraph": {"rich_text": []}}]


class NotionClient:
    def __init__(self, conf: dict, timeout: float = 30):
        self.token = conf["token"]
        self.timeout = timeout
        self._last_call: float = 0.0
        self._base = conf.get("_base", API_BASE)   # override in tests

    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.token}",
            "Notion-Version": API_VERSION,
            "Content-Type": "application/json",
        }

    def _throttle(self):
        gap = _MIN_INTERVAL - (time.time() - self._last_call)
        if gap > 0:
            time.sleep(gap)
        self._last_call = time.time()

    def _request(self, method: str, path: str, body: dict | None = None) -> dict:
        self._throttle()
        url = self._base + path
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(url, data=data, method=method, headers=self._headers())
        for attempt in range(3):
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    return json.loads(r.read().decode())
            except urllib.error.HTTPError as e:
                if e.code == 429:
                    retry_after = float(e.headers.get("Retry-After") or 1)
                    time.sleep(retry_after)
                    self._last_call = time.time()
                    continue
                raise NotionError(
                    f"{method} {path}: HTTP {e.code} "
                    f"{e.read().decode(errors='ignore')[:300]}") from e
            except (urllib.error.URLError, OSError) as e:
                raise NotionError(f"{method} {path}: {e}") from e
        raise NotionError(f"{method} {path}: still rate-limited after 3 retries")

    def query_database(self, database_id: str, db_filter: dict | None = None) -> list[dict]:
        """Return all pages from a database (auto-paginates via start_cursor)."""
        pages: list[dict] = []
        body: dict = {"page_size": 100}
        if db_filter:
            body["filter"] = db_filter
        while True:
            resp = self._request("POST", f"/databases/{database_id}/query", body)
            pages.extend(resp.get("results", []))
            if not resp.get("has_more"):
                break
            body["start_cursor"] = resp["next_cursor"]
        return pages

    def create_page(self, parent_id: str, title: str,
                    children: list[dict] | None = None) -> dict:
        """Create a child page under parent_id with a title."""
        body: dict = {
            "parent": {"page_id": parent_id},
            "properties": {
                "title": {
                    "title": [{"type": "text", "text": {"content": title[:2000]}}]
                }
            },
        }
        if children:
            # Notion accepts at most 100 children on creation; caller must send the rest via
            # append_block_children after receiving the new page id.
            body["children"] = children[:100]
        return self._request("POST", "/pages", body)

    def append_block_children(self, block_id: str, children: list[dict]) -> dict:
        """Append children blocks to an existing block/page (100 at a time)."""
        last: dict = {}
        for i in range(0, len(children), 100):
            last = self._request(
                "PATCH",
                f"/blocks/{block_id}/children",
                {"children": children[i:i + 100]},
            )
        return last
