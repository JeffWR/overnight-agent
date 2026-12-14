"""Minimal Notion REST client (standard library only) and snapshot writer.

Why a hand-rolled client instead of the official SDK: we need exactly one endpoint
(query a data source, with paging), the SDK is a dependency the Mac's Python 3.9 would
have to install, and 60 lines of urllib is easier to read than the SDK's docs.

  POST https://api.notion.com/v1/data_sources/{id}/query   (Notion-Version 2025-09-03)

Each row comes back as {"properties": {name: {"type": t, t: value}}}. `flatten` turns
that into plain JSON ({"Sport": "Run", "Distance (km)": 8.07, ...}) so the page builder
never has to know Notion's wire format, and the snapshot stays small.
"""
from __future__ import annotations

import json
import os
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

API = "https://api.notion.com/v1"
VERSION = "2025-09-03"


def _text(parts) -> str:
    return "".join(p.get("plain_text", "") for p in parts or [])


def value(prop: dict):
    """One Notion property object -> a plain JSON value."""
    t = prop.get("type")
    v = prop.get(t)
    if t in ("title", "rich_text"):
        return _text(v)
    if t in ("select", "status"):
        return v["name"] if v else None
    if t == "multi_select":
        return [o["name"] for o in v or []]
    if t == "date":
        return v["start"] if v else None
    if t == "relation":
        return [r["id"] for r in v or []]
    if t == "formula":
        return v.get(v.get("type")) if v else None
    if t == "rollup":
        if not v:
            return None
        rt = v.get("type")
        return v.get(rt) if rt in ("number", "date") else None
    if t == "people":
        return [p.get("name") for p in v or []]
    # number, checkbox, url, email, phone_number, created_time, last_edited_time
    return v


def flatten(page: dict) -> dict:
    row = {name: value(p) for name, p in page.get("properties", {}).items()}
    row["_url"] = page.get("url")
    return row


def query(source_id: str, token: str, opener=urllib.request.urlopen) -> list:
    """All rows of one data source, following next_cursor."""
    rows, cursor = [], None
    while True:
        body = {"page_size": 100}
        if cursor:
            body["start_cursor"] = cursor
        req = urllib.request.Request(
            f"{API}/data_sources/{source_id}/query", data=json.dumps(body).encode(), method="POST",
            headers={"Authorization": f"Bearer {token}", "Notion-Version": VERSION,
                     "Content-Type": "application/json"})
        with opener(req, timeout=30) as r:
            data = json.loads(r.read())
        rows += [flatten(p) for p in data.get("results", [])]
        if not data.get("has_more"):
            return rows
        cursor = data.get("next_cursor")


def fetch_snapshot(cfg: dict, opener=urllib.request.urlopen) -> dict:
    hub = cfg["hub"]
    token = os.environ.get(hub.get("token_env", "NOTION_TOKEN"))
    if not token:
        raise SystemExit(
            f"Set {hub.get('token_env', 'NOTION_TOKEN')} to a Notion integration secret "
            "(see hub/README.md, 'Refreshing the data').")
    return {
        "generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "sources": {name: query(sid, token, opener) for name, sid in hub["sources"].items()},
    }


def save(snapshot: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(snapshot, ensure_ascii=False, separators=(",", ":")))
