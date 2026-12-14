"""Strava API client (stdlib only). OAuth refresh + activity pagination.

Config: ~/.config/overnight-agent/strava.json (chmod 600)
{
  "client_id":     "12345",
  "client_secret": "abc...",
  "refresh_token": "def..."
}
Optionally extended after first auth:
  "access_token":  "xyz...",
  "expires_at":    1750000000
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

CONF = Path(os.environ.get("OVERNIGHT_STRAVA_CONF",
                           "~/.config/overnight-agent/strava.json")).expanduser()
TOKEN_URL = "https://www.strava.com/oauth/token"
API_BASE  = "https://www.strava.com/api/v3"


class StravaError(RuntimeError):
    pass


def load_conf(path: Path | None = None) -> dict | None:
    p = path or CONF
    try:
        c = json.loads(p.read_text())
    except (OSError, ValueError):
        return None
    return c if all(c.get(k) for k in ("client_id", "client_secret", "refresh_token")) else None


def save_conf(conf: dict, path: Path | None = None):
    p = path or CONF
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(conf, indent=2))
    p.chmod(0o600)


class StravaClient:
    def __init__(self, conf: dict, timeout: float = 30):
        self.conf = dict(conf)
        self.timeout = timeout
        self._token: str | None = conf.get("access_token")
        self._expires_at: float = float(conf.get("expires_at") or 0)

    def _ensure_token(self):
        if self._token and time.time() < self._expires_at - 60:
            return
        data = urllib.parse.urlencode({
            "client_id":     self.conf["client_id"],
            "client_secret": self.conf["client_secret"],
            "grant_type":    "refresh_token",
            "refresh_token": self.conf["refresh_token"],
        }).encode()
        req = urllib.request.Request(
            TOKEN_URL, data=data, method="POST",
            headers={"Content-Type": "application/x-www-form-urlencoded"})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                resp = json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            raise StravaError(
                f"token refresh failed: HTTP {e.code} "
                f"{e.read().decode(errors='ignore')[:200]}") from e
        except (urllib.error.URLError, OSError) as e:
            raise StravaError(f"token refresh: {e}") from e

        self._token = resp["access_token"]
        self._expires_at = float(resp["expires_at"])
        self.conf.update(access_token=self._token, expires_at=self._expires_at,
                         refresh_token=resp.get("refresh_token", self.conf["refresh_token"]))

    def _get(self, path: str, params: dict | None = None) -> object:
        self._ensure_token()
        url = API_BASE + path
        if params:
            url += "?" + urllib.parse.urlencode(params)
        req = urllib.request.Request(url, headers={"Authorization": f"Bearer {self._token}"})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                # Warn if approaching 15-min rate limit (100 req/15 min)
                limit = r.headers.get("X-RateLimit-Limit") or ""
                usage = r.headers.get("X-RateLimit-Usage") or ""
                if limit and usage:
                    short_lim = int(limit.split(",")[0].strip())
                    short_use = int(usage.split(",")[0].strip())
                    if short_use >= short_lim * 9 // 10:
                        print(f"[strava] rate-limit near: {short_use}/{short_lim} this 15-min window",
                              flush=True)
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            if e.code == 429:
                raise StravaError("rate-limited (429): wait ~15 min before retrying") from e
            raise StravaError(
                f"GET {path}: HTTP {e.code} "
                f"{e.read().decode(errors='ignore')[:200]}") from e
        except (urllib.error.URLError, OSError) as e:
            raise StravaError(f"GET {path}: {e}") from e

    def activities(self, after: int | None = None, before: int | None = None,
                   page: int = 1, per_page: int = 200) -> list:
        """Return one page of summary activities. per_page max is 200."""
        params: dict = {"per_page": min(per_page, 200), "page": page}
        if after is not None:
            params["after"] = int(after)
        if before is not None:
            params["before"] = int(before)
        return self._get("/athlete/activities", params)

    def auth(self):
        """Refresh and cache the OAuth token. Raises StravaError on failure."""
        self._ensure_token()

    def pull_activities(self, days: int = 60) -> list:
        """Return all activities for the last *days* days (auto-paginates)."""
        after = int(time.time()) - days * 86400
        result, page = [], 1
        while True:
            batch = self.activities(after=after, page=page)
            if not batch:
                break
            result.extend(batch)
            if len(batch) < 200:
                break
            page += 1
        return result
