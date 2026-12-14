"""ProjectHub HQ link: take orders from the website, post reports back.

The website (project-hubs.com/hq) is where Jeff, the CEO, writes orders, rules, focus
and the token budget. This module is the computer's side of that link:

  hq connect    saves the site's URL, public key and this computer's device token
  hq tick       every 10 min (launchd/cron): check in, and if nothing is running and
                orders are due, claim them, queue them and start a detached run
  queue run     reports each hub order's progress and finishing report back

The computer holds only a device token (made on the HQ page). It can call two
database functions, hq_agent_pull and hq_agent_report, and nothing else.
Standard library only (urllib), so it runs on the Python macOS ships.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from pathlib import Path

CONF = Path(os.environ.get("OVERNIGHT_HUB_CONF", "~/.config/overnight-agent/hub.json")).expanduser()
BODY_MAX = 200_000           # characters of a report sent to the site


class HubError(RuntimeError):
    pass


def load_conf(path: Path | None = None) -> dict | None:
    path = path or CONF
    try:
        c = json.loads(path.read_text())
    except (OSError, ValueError):
        return None
    return c if all(c.get(k) for k in ("url", "key", "token")) else None


def save_conf(url: str, key: str, token: str, path: Path | None = None):
    path = path or CONF
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"url": url.rstrip("/"), "key": key, "token": token}, indent=2))
    path.chmod(0o600)


class Hub:
    def __init__(self, conf: dict, timeout: float = 20):
        self.url, self.key, self.token, self.timeout = conf["url"], conf["key"], conf["token"], timeout

    def _rpc(self, fn: str, args: dict):
        headers = {"apikey": self.key, "Content-Type": "application/json"}
        if self.key.startswith("eyJ"):            # legacy JWT anon key also goes in Authorization
            headers["Authorization"] = f"Bearer {self.key}"
        req = urllib.request.Request(f"{self.url}/rest/v1/rpc/{fn}", method="POST",
                                     data=json.dumps(args).encode(), headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                raw = r.read().decode()
        except urllib.error.HTTPError as e:
            raise HubError(f"{fn}: HTTP {e.code} {e.read().decode(errors='ignore')[:300]}") from e
        except (urllib.error.URLError, OSError) as e:
            raise HubError(f"{fn}: {e}") from e
        return json.loads(raw) if raw.strip() else None

    def pull(self, status: dict | None = None, claim: bool = True) -> dict:
        return self._rpc("hq_agent_pull", {"p_token": self.token, "p_status": status or {},
                                           "p_claim": claim})

    def report(self, order_id: str, status: str, summary: str | None = None,
               body: str | None = None, spent: float | None = None, stop: str | None = None):
        if body is not None and len(body) > BODY_MAX:
            body = body[:BODY_MAX] + "\n\n[cut: full report is on the computer]"
        self._rpc("hq_agent_report", {"p_token": self.token, "p_order_id": order_id,
                                      "p_status": status, "p_summary": summary, "p_body": body,
                                      "p_spent": spent, "p_stop": stop})

    def post_brief(self, title: str, body: str):
        """Post a free-standing report (no order) to HQ — used by the morning brief."""
        if len(body) > BODY_MAX:
            body = body[:BODY_MAX] + "\n\n[cut: full brief is on the computer]"
        self._rpc("hq_agent_post_brief", {"p_token": self.token,
                                          "p_title": title, "p_body": body})


# ------------------------------------------------------------------ pure helpers
def rules_text(rules: list[dict], agent_id: str | None = None) -> str:
    """Standing rules, focus and insights that apply to one order, as prompt text."""
    mine = [r for r in rules if not r.get("agent_id") or r.get("agent_id") == agent_id]
    if not mine:
        return ""
    heads = {"focus": "Current focus", "rule": "Rules (always follow)", "insight": "Insights"}
    out = []
    for kind in ("focus", "rule", "insight"):
        items = [r["text"] for r in mine if r.get("kind") == kind]
        if items:
            out.append(f"{heads[kind]}:\n" + "\n".join(f"- {t}" for t in items))
    return "\n\n".join(out)


def order_task(o: dict) -> str:
    text = o["title"].strip()
    if (o.get("instructions") or "").strip():
        text += "\n\n" + o["instructions"].strip()
    return text


def to_queue(orders: list[dict]) -> list[dict]:
    return [{"task": order_task(o), "skill": o.get("skill") or "research", "status": "pending",
             "hub_id": o["id"], "agent_id": o.get("agent_id"), "share": o.get("share"),
             "title": o["title"]} for o in orders]


def report_body(ws: Path, deliverable: str) -> tuple[str, str]:
    """(one-line summary, full body) from a finished run's workspace."""
    morning = (ws / "MORNING.md").read_text(errors="ignore") if (ws / "MORNING.md").exists() else ""
    main = (ws / deliverable).read_text(errors="ignore") if deliverable and (ws / deliverable).exists() else ""
    lines = [ln.strip() for ln in morning.splitlines() if ln.strip() and not ln.startswith("#")]
    summary = (lines[0] if lines else "")[:280]
    body = morning
    if main:
        body = (body + "\n\n---\n\n" if body else "") + main
    return summary, body or "(the run left no report files)"
