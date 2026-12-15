"""Offline tests for core/strava.py using a fake HTTP server."""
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
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core import strava  # noqa: E402


class FakeStrava:
    """Minimal Strava-compatible HTTP server for token refresh and activities."""

    def __init__(self, activities: list | None = None):
        self.activities = activities or []
        self.refresh_calls = []
        self.activity_calls = []
        self.access_token = "fake_access_token"
        self.expires_at = int(time.time()) + 21600
        fake = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_POST(self):
                length = int(self.headers.get("Content-Length", 0))
                body = parse_qs(self.rfile.read(length).decode())
                if "wrong_secret" in body.get("client_secret", [""]):
                    self.send_response(400)
                    self.send_header("Content-Type", "application/json")
                    self.end_headers()
                    self.wfile.write(b'{"message":"Bad client credentials"}')
                    return
                fake.refresh_calls.append(body)
                resp = json.dumps({
                    "access_token": fake.access_token,
                    "refresh_token": "new_refresh_token",
                    "expires_at": fake.expires_at,
                    "token_type": "Bearer",
                }).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(resp)

            def do_GET(self):
                auth = self.headers.get("Authorization", "")
                if auth != f"Bearer {fake.access_token}":
                    self.send_response(401)
                    self.end_headers()
                    self.wfile.write(b'{"message":"Authorization Error"}')
                    return
                parsed = urlparse(self.path)
                params = parse_qs(parsed.query)
                page = int((params.get("page") or ["1"])[0])
                per_page = int((params.get("per_page") or ["200"])[0])
                fake.activity_calls.append(params)
                # Return a page or empty to signal end
                start = (page - 1) * per_page
                batch = fake.activities[start:start + per_page]
                resp = json.dumps(batch).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("X-RateLimit-Limit", "100,1000")
                self.send_header("X-RateLimit-Usage", "5,50")
                self.end_headers()
                self.wfile.write(resp)

        self.server = HTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.server.server_port}"

    def close(self):
        self.server.shutdown()


class StravaClientTests(unittest.TestCase):
    def setUp(self):
        self.fake = FakeStrava(activities=list(range(5)))  # 5 dummy activities

    def tearDown(self):
        self.fake.close()

    def _patched_client(self, **extra):
        conf = {"client_id": "123", "client_secret": "sec", "refresh_token": "rt", **extra}
        c = strava.StravaClient(conf, timeout=5)
        # Patch module-level constants to point at the fake server
        self._orig_token = strava.TOKEN_URL
        self._orig_api = strava.API_BASE
        strava.TOKEN_URL = self.fake.url + "/oauth/token"
        strava.API_BASE = self.fake.url + "/api/v3"
        return c

    def _restore_urls(self):
        strava.TOKEN_URL = self._orig_token
        strava.API_BASE = self._orig_api

    def test_token_refresh_on_first_call(self):
        c = self._patched_client()
        try:
            c._ensure_token()
            self.assertEqual(len(self.fake.refresh_calls), 1)
            self.assertEqual(c._token, "fake_access_token")
            self.assertEqual(c.conf["access_token"], "fake_access_token")
        finally:
            self._restore_urls()

    def test_token_not_refreshed_when_still_valid(self):
        future = int(time.time()) + 7200
        c = self._patched_client(access_token="old_token", expires_at=future)
        try:
            c._ensure_token()
            self.assertEqual(len(self.fake.refresh_calls), 0)
            self.assertEqual(c._token, "old_token")
        finally:
            self._restore_urls()

    def test_refresh_saves_new_refresh_token(self):
        c = self._patched_client()
        try:
            c._ensure_token()
            self.assertEqual(c.conf["refresh_token"], "new_refresh_token")
        finally:
            self._restore_urls()

    def test_bad_credentials_raise_strava_error(self):
        c = self._patched_client(client_secret="wrong_secret")
        try:
            with self.assertRaises(strava.StravaError):
                c._ensure_token()
        finally:
            self._restore_urls()

    def test_activities_returned(self):
        c = self._patched_client()
        try:
            result = c.activities(after=0, page=1)
            self.assertEqual(result, list(range(5)))
        finally:
            self._restore_urls()

    def test_pull_activities_paginates(self):
        """With 250 activities and per_page=200, two pages should be fetched."""
        self.fake.activities = list(range(250))
        c = self._patched_client()
        try:
            result = c.pull_activities(days=60)
            self.assertEqual(len(result), 250)
            self.assertEqual(len(self.fake.activity_calls), 2)
        finally:
            self._restore_urls()

    def test_pull_activities_stops_when_empty(self):
        self.fake.activities = list(range(10))
        c = self._patched_client()
        try:
            result = c.pull_activities(days=60)
            self.assertEqual(len(result), 10)
            self.assertEqual(len(self.fake.activity_calls), 1)
        finally:
            self._restore_urls()

    def test_auth_public_method_refreshes_token(self):
        c = self._patched_client()
        try:
            c.auth()
            self.assertEqual(len(self.fake.refresh_calls), 1)
            self.assertEqual(c._token, "fake_access_token")
        finally:
            self._restore_urls()

    def test_auth_idempotent_when_valid(self):
        future = int(time.time()) + 7200
        c = self._patched_client(access_token="old_token", expires_at=future)
        try:
            c.auth()
            self.assertEqual(len(self.fake.refresh_calls), 0)
            self.assertEqual(c._token, "old_token")
        finally:
            self._restore_urls()


class StravaConfTests(unittest.TestCase):
    def test_load_conf_missing_file(self):
        self.assertIsNone(strava.load_conf(Path("/nonexistent/path.json")))

    def test_load_conf_incomplete(self):
        with tempfile.NamedTemporaryFile(suffix=".json", mode="w", delete=False) as f:
            json.dump({"client_id": "123"}, f)
            fname = f.name
        try:
            self.assertIsNone(strava.load_conf(Path(fname)))
        finally:
            os.unlink(fname)

    def test_save_conf_is_private(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "sub" / "strava.json"
            conf = {"client_id": "1", "client_secret": "s", "refresh_token": "r"}
            strava.save_conf(conf, p)
            self.assertEqual(oct(p.stat().st_mode & 0o777), "0o600")
            loaded = strava.load_conf(p)
            self.assertEqual(loaded["client_id"], "1")

    def test_load_conf_with_all_keys(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "strava.json"
            conf = {"client_id": "1", "client_secret": "s", "refresh_token": "r",
                    "access_token": "tok", "expires_at": 999}
            strava.save_conf(conf, p)
            loaded = strava.load_conf(p)
            self.assertIsNotNone(loaded)
            self.assertEqual(loaded["access_token"], "tok")


if __name__ == "__main__":
    unittest.main()
