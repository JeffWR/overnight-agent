"""Offline tests for core/notion.py and `agent.py notion` using a fake HTTP server."""
from __future__ import annotations

import json
import os
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core import notion  # noqa: E402


def _make_page(i: int) -> dict:
    return {"object": "page", "id": f"page-{i:04d}", "properties": {"Name": {"title": []}}}


class FakeNotion:
    """Minimal Notion-compatible HTTP server for database queries and page creation."""

    def __init__(self, pages_by_db: dict | None = None):
        # pages_by_db: {db_id: [page, ...]}
        self.pages_by_db = pages_by_db or {}
        self.created_pages: list[dict] = []
        self.appended: list[dict] = []
        self.requests: list[dict] = []
        self.rate_limit_once = False    # if True, return 429 on the next request then clear
        fake = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _read_body(self):
                length = int(self.headers.get("Content-Length", 0))
                return json.loads(self.rfile.read(length)) if length else {}

            def _send_json(self, code, data):
                body = json.dumps(data).encode()
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def _auth_ok(self):
                return self.headers.get("Authorization") == "Bearer test_token"

            def do_POST(self):
                if not self._auth_ok():
                    self._send_json(401, {"message": "Unauthorized"})
                    return
                if fake.rate_limit_once:
                    fake.rate_limit_once = False
                    self.send_response(429)
                    self.send_header("Retry-After", "0")
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                body = self._read_body()
                fake.requests.append({"method": "POST", "path": self.path, "body": body})
                # /databases/<id>/query
                if "/databases/" in self.path and self.path.endswith("/query"):
                    db_id = self.path.split("/databases/")[1].split("/")[0]
                    all_pages = fake.pages_by_db.get(db_id, [])
                    cursor = body.get("start_cursor")
                    page_size = body.get("page_size", 100)
                    start = 0
                    if cursor:
                        # cursor encodes the index as "cursor-<n>"
                        start = int(cursor.split("-")[1])
                    batch = all_pages[start:start + page_size]
                    end = start + len(batch)
                    has_more = end < len(all_pages)
                    resp = {
                        "object": "list",
                        "results": batch,
                        "has_more": has_more,
                        "next_cursor": f"cursor-{end}" if has_more else None,
                    }
                    self._send_json(200, resp)
                # /pages
                elif self.path.endswith("/pages"):
                    page = dict(body)
                    page["id"] = f"new-page-{len(fake.created_pages):04d}"
                    page["object"] = "page"
                    fake.created_pages.append(page)
                    self._send_json(200, page)
                else:
                    self._send_json(404, {"message": "not found"})

            def do_PATCH(self):
                if not self._auth_ok():
                    self._send_json(401, {"message": "Unauthorized"})
                    return
                body = self._read_body()
                fake.requests.append({"method": "PATCH", "path": self.path, "body": body})
                # /blocks/<id>/children
                if "/blocks/" in self.path and self.path.endswith("/children"):
                    fake.appended.extend(body.get("children", []))
                    self._send_json(200, {"object": "list", "results": body.get("children", [])})
                else:
                    self._send_json(404, {"message": "not found"})

        self.server = HTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.server.server_port}"

    def client(self) -> notion.NotionClient:
        c = notion.NotionClient({"token": "test_token", "_base": self.url})
        c._MIN_INTERVAL = 0   # skip throttling in tests
        return c

    def stop(self):
        self.server.shutdown()


class TestNotionClient(unittest.TestCase):

    def setUp(self):
        self.fake = FakeNotion(pages_by_db={
            "db-alpha": [_make_page(i) for i in range(5)],
            "db-big":   [_make_page(i) for i in range(250)],
        })
        self.client = self.fake.client()
        # Disable inter-request throttle so tests run fast
        self.client._MIN_INTERVAL = 0
        notion._MIN_INTERVAL = 0

    def tearDown(self):
        self.fake.stop()
        notion._MIN_INTERVAL = 0.4   # restore

    def test_query_database_small(self):
        pages = self.client.query_database("db-alpha")
        self.assertEqual(len(pages), 5)
        self.assertEqual(pages[0]["id"], "page-0000")

    def test_query_database_paginates(self):
        """250 pages → 3 requests (100 + 100 + 50)."""
        pages = self.client.query_database("db-big")
        self.assertEqual(len(pages), 250)
        post_reqs = [r for r in self.fake.requests if r["method"] == "POST"]
        self.assertEqual(len(post_reqs), 3)
        # Second request must carry start_cursor
        self.assertEqual(post_reqs[1]["body"]["start_cursor"], "cursor-100")

    def test_query_database_empty(self):
        pages = self.client.query_database("db-missing")
        self.assertEqual(pages, [])

    def test_query_database_with_filter(self):
        self.client.query_database("db-alpha", filter={"property": "Status", "select": {"equals": "Done"}})
        last_body = self.fake.requests[-1]["body"]
        self.assertIn("filter", last_body)

    def test_create_page(self):
        page = self.client.create_page("parent-id", "My Report")
        self.assertEqual(page["object"], "page")
        self.assertIn("id", page)
        self.assertEqual(len(self.fake.created_pages), 1)
        props = self.fake.created_pages[0]["properties"]
        self.assertEqual(props["title"]["title"][0]["text"]["content"], "My Report")

    def test_create_page_with_children(self):
        blocks = notion._text_blocks("Hello world")
        page = self.client.create_page("parent-id", "Title", children=blocks)
        self.assertIn("children", self.fake.created_pages[0])

    def test_append_block_children(self):
        blocks = [{"type": "paragraph", "paragraph": {"rich_text": []}} for _ in range(5)]
        self.client.append_block_children("page-abc", blocks)
        self.assertEqual(len(self.fake.appended), 5)

    def test_append_block_children_batches(self):
        """append_block_children sends 100 at a time."""
        blocks = [{"type": "paragraph", "paragraph": {"rich_text": []}} for _ in range(150)]
        self.client.append_block_children("page-abc", blocks)
        patch_reqs = [r for r in self.fake.requests if r["method"] == "PATCH"]
        self.assertEqual(len(patch_reqs), 2)
        self.assertEqual(len(self.fake.appended), 150)

    def test_rate_limit_retry(self):
        """A single 429 should be retried transparently."""
        self.fake.rate_limit_once = True
        pages = self.client.query_database("db-alpha")
        self.assertEqual(len(pages), 5)

    def test_bad_token_raises(self):
        bad_client = notion.NotionClient({"token": "wrong", "_base": self.fake.url})
        notion._MIN_INTERVAL = 0
        with self.assertRaises(notion.NotionError):
            bad_client.query_database("db-alpha")

    def test_text_blocks_empty(self):
        blocks = notion._text_blocks("")
        self.assertEqual(len(blocks), 1)
        self.assertEqual(blocks[0]["type"], "paragraph")

    def test_text_blocks_splits_paragraphs(self):
        text = "First paragraph\n\nSecond paragraph\n\nThird"
        blocks = notion._text_blocks(text)
        self.assertEqual(len(blocks), 3)
        self.assertEqual(blocks[0]["paragraph"]["rich_text"][0]["text"]["content"], "First paragraph")

    def test_text_blocks_long_paragraph(self):
        """Paragraphs over 2000 chars must be split into multiple rich_text entries."""
        text = "x" * 5000
        blocks = notion._text_blocks(text)
        self.assertEqual(len(blocks), 1)
        self.assertEqual(len(blocks[0]["paragraph"]["rich_text"]), 3)  # 2000+2000+1000

    def test_load_conf_missing(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertIsNone(notion.load_conf(Path(d) / "absent.json"))

    def test_load_conf_valid(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "notion.json"
            p.write_text(json.dumps({"token": "secret_abc"}))
            conf = notion.load_conf(p)
            self.assertEqual(conf["token"], "secret_abc")

    def test_save_conf(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "sub" / "notion.json"
            notion.save_conf("secret_xyz", p)
            self.assertEqual(json.loads(p.read_text())["token"], "secret_xyz")
            self.assertEqual(oct(p.stat().st_mode)[-3:], "600")


class TestNotionAgentCLI(unittest.TestCase):
    """Integration tests for `agent.py notion pull` and `notion push-report`."""

    def setUp(self):
        notion._MIN_INTERVAL = 0
        self.fake = FakeNotion(pages_by_db={
            "db-tasks": [_make_page(i) for i in range(3)],
            "db-agents": [_make_page(i) for i in range(2)],
        })
        # Build a minimal config that points at the fake server
        self.tmp = tempfile.mkdtemp()
        conf_path = Path(self.tmp) / "notion.json"
        conf_path.write_text(json.dumps({"token": "test_token"}))
        # Patch notion.CONF and NotionClient base so agent.py picks up the fake server
        self._orig_conf = notion.CONF
        self._orig_min = notion._MIN_INTERVAL
        notion.CONF = conf_path

    def tearDown(self):
        self.fake.stop()
        notion.CONF = self._orig_conf
        notion._MIN_INTERVAL = self._orig_min
        import shutil
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _run_agent(self, argv):
        """Run agent.py main() with the given argv in an isolated temp ROOT."""
        from agent import main as agent_main
        import importlib
        import agent as agent_mod

        # Monkey-patch _notion_client to use the fake server base URL
        orig_fn = agent_mod._notion_client

        def _patched_client(cfg):
            conf = notion.load_conf()
            if not conf:
                raise SystemExit("Notion not configured.")
            c = notion.NotionClient(conf)
            c._base = self.fake.url
            return c

        agent_mod._notion_client = _patched_client
        try:
            agent_main(argv)
        finally:
            agent_mod._notion_client = orig_fn

    def test_notion_pull_writes_jsonl(self):
        cfg_toml = Path(self.tmp) / "config.toml"
        cfg_toml.write_text(
            f"[agent]\nclaude_bin=\"claude\"\nworkspace_dir=\"workspace\"\n"
            f"runs_dir=\"runs\"\nstate_dir=\"state\"\ncall_timeout_sec=1800\n"
            f"max_hours=8\nmax_passes=30\nstall_passes=3\nauth=\"subscription\"\n"
            f"[budget]\nunit=\"window_pct\"\nshare=50\nreserve=5\nceiling=95\n"
            f"per_window=true\nwait_for_reset=true\n"
            f"probes=[\"tokens\"]\nstatusline_cache=\"/tmp/x.json\"\nstatusline_max_age_sec=900\n"
            f"[budget.fallback]\nplan=\"pro\"\nwindow_tokens={{pro=3500000}}\n"
            f"weights={{input=1.0,output=1.0,cache_creation=1.0,cache_read=0.1}}\n"
            f"[tuning]\nepsilon=0.15\nmin_samples=3\nmax_lessons=12\n"
            f"[notion]\nreport_parent=\"parent-page-id\"\n"
            f"[notion.databases]\ntasks=\"db-tasks\"\nagents=\"db-agents\"\n"
        )
        data_dir = Path(self.tmp) / "data" / "notion"
        data_dir.mkdir(parents=True)

        import agent as agent_mod
        orig_root = agent_mod.ROOT
        agent_mod.ROOT = Path(self.tmp)
        try:
            self._run_agent(["--config", str(cfg_toml), "notion", "pull"])
        finally:
            agent_mod.ROOT = orig_root

        tasks_file = data_dir / "tasks.jsonl"
        agents_file = data_dir / "agents.jsonl"
        self.assertTrue(tasks_file.exists(), "tasks.jsonl should be written")
        self.assertTrue(agents_file.exists(), "agents.jsonl should be written")
        tasks = [json.loads(l) for l in tasks_file.read_text().splitlines()]
        self.assertEqual(len(tasks), 3)
        agents = [json.loads(l) for l in agents_file.read_text().splitlines()]
        self.assertEqual(len(agents), 2)

    def test_notion_push_report(self):
        cfg_toml = Path(self.tmp) / "config.toml"
        cfg_toml.write_text(
            f"[agent]\nclaude_bin=\"claude\"\nworkspace_dir=\"workspace\"\n"
            f"runs_dir=\"runs\"\nstate_dir=\"state\"\ncall_timeout_sec=1800\n"
            f"max_hours=8\nmax_passes=30\nstall_passes=3\nauth=\"subscription\"\n"
            f"[budget]\nunit=\"window_pct\"\nshare=50\nreserve=5\nceiling=95\n"
            f"per_window=true\nwait_for_reset=true\n"
            f"probes=[\"tokens\"]\nstatusline_cache=\"/tmp/x.json\"\nstatusline_max_age_sec=900\n"
            f"[budget.fallback]\nplan=\"pro\"\nwindow_tokens={{pro=3500000}}\n"
            f"weights={{input=1.0,output=1.0,cache_creation=1.0,cache_read=0.1}}\n"
            f"[tuning]\nepsilon=0.15\nmin_samples=3\nmax_lessons=12\n"
            f"[notion]\nreport_parent=\"parent-page-id\"\n"
            f"[notion.databases]\n"
        )
        report = Path(self.tmp) / "my_report.md"
        report.write_text("# My Report\n\nThis is the report body.\n\nSecond paragraph.")

        import agent as agent_mod
        orig_root = agent_mod.ROOT
        agent_mod.ROOT = Path(self.tmp)
        try:
            self._run_agent(["--config", str(cfg_toml), "notion", "push-report", str(report)])
        finally:
            agent_mod.ROOT = orig_root

        self.assertEqual(len(self.fake.created_pages), 1)
        page = self.fake.created_pages[0]
        title_text = page["properties"]["title"]["title"][0]["text"]["content"]
        self.assertEqual(title_text, "my_report")
        self.assertIn("children", page)

    def test_notion_pull_skips_placeholder(self):
        """Databases with placeholder IDs are skipped without error."""
        cfg_toml = Path(self.tmp) / "config.toml"
        cfg_toml.write_text(
            f"[agent]\nclaude_bin=\"claude\"\nworkspace_dir=\"workspace\"\n"
            f"runs_dir=\"runs\"\nstate_dir=\"state\"\ncall_timeout_sec=1800\n"
            f"max_hours=8\nmax_passes=30\nstall_passes=3\nauth=\"subscription\"\n"
            f"[budget]\nunit=\"window_pct\"\nshare=50\nreserve=5\nceiling=95\n"
            f"per_window=true\nwait_for_reset=true\n"
            f"probes=[\"tokens\"]\nstatusline_cache=\"/tmp/x.json\"\nstatusline_max_age_sec=900\n"
            f"[budget.fallback]\nplan=\"pro\"\nwindow_tokens={{pro=3500000}}\n"
            f"weights={{input=1.0,output=1.0,cache_creation=1.0,cache_read=0.1}}\n"
            f"[tuning]\nepsilon=0.15\nmin_samples=3\nmax_lessons=12\n"
            f"[notion]\nreport_parent=\"parent-page-id\"\n"
            f"[notion.databases]\ntraining_log=\"REPLACE_WITH_DB_ID\"\n"
        )
        data_dir = Path(self.tmp) / "data" / "notion"
        data_dir.mkdir(parents=True)

        import agent as agent_mod
        orig_root = agent_mod.ROOT
        agent_mod.ROOT = Path(self.tmp)
        try:
            self._run_agent(["--config", str(cfg_toml), "notion", "pull"])
        finally:
            agent_mod.ROOT = orig_root

        # No JSONL file should be written for a placeholder
        self.assertFalse((data_dir / "training_log.jsonl").exists())


if __name__ == "__main__":
    unittest.main()
