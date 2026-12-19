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

    # Pitch desk (ProjectHub supabase-hq-pitches.sql): one pitch per branch; the CEO
    # answers Keep / Park / Drop on the HQ page and agents read the verdicts back.
    def pitch(self, repo: str, branch: str, title: str, pitch: str = "",
              pr_number: int | None = None, pr_url: str | None = None,
              evidence_url: str | None = None, agent: str = "overnight-agent",
              manager: str | None = None, beats: list | None = None,
              spent: float | None = None) -> str:
        if len(pitch) > BODY_MAX:
            pitch = pitch[:BODY_MAX]
        args = {"p_token": self.token, "p_repo": repo, "p_branch": branch, "p_title": title,
                "p_pitch": pitch, "p_pr_number": pr_number, "p_pr_url": pr_url,
                "p_evidence_url": evidence_url, "p_agent": agent}
        if manager or beats is not None or spent is not None:   # company model (supabase-hq-company.sql)
            args.update(p_manager=manager, p_beats=beats, p_spent=spent)
        return self._rpc("hq_agent_pitch", args)

    # Company model (ProjectHub supabase-hq-company.sql): the branch/manager tree, memos
    # between managers, and workers a manager hires (child orders shown on the board).
    def company(self, mark: bool = False) -> dict:
        return self._rpc("hq_agent_company", {"p_token": self.token, "p_mark": mark}) or {}

    def memo(self, from_slug: str, to_slug: str, body: str) -> str:
        return self._rpc("hq_agent_memo", {"p_token": self.token, "p_from": from_slug,
                                           "p_to": to_slug, "p_body": body})

    def delegate(self, manager: str, title: str, instructions: str = "", skill: str = "research",
                 share: float | None = None, parent: str | None = None) -> str:
        return self._rpc("hq_agent_delegate", {"p_token": self.token, "p_manager": manager,
                                               "p_title": title, "p_instructions": instructions,
                                               "p_skill": skill, "p_share": share, "p_parent": parent})

    def decisions(self, mark: bool = False) -> list[dict]:
        """Keep/drop verdicts not acted on yet (park stays with the CEO). mark=True marks them acted."""
        return self._rpc("hq_agent_decisions", {"p_token": self.token, "p_mark": mark}) or []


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


def to_queue(orders: list[dict], managers: dict | None = None) -> list[dict]:
    """managers: {agent_id: (branch_slug, manager_slug)} from the company tree, so an order
    given to a manager is pitched back in that manager's voice."""
    out = []
    for o in orders:
        t = {"task": order_task(o), "skill": o.get("skill") or "research", "status": "pending",
             "hub_id": o["id"], "agent_id": o.get("agent_id"), "share": o.get("share"),
             "title": o["title"]}
        if managers and o.get("agent_id") in managers:
            t["branch"], t["manager"] = managers[o["agent_id"]]
            t["depth"] = 0
        out.append(t)
    return out


def manager_ids(company: dict | None) -> dict:
    return {m["id"]: (b["slug"], m["slug"]) for b in (company or {}).get("branches", [])
            for m in b.get("managers", []) if m.get("id")}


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


def decisions_text(ds: list[dict]) -> str:
    """One line per verdict, for the morning log or an agent prompt."""
    lines = []
    for d in ds:
        pr = f" PR #{d['pr_number']}" if d.get("pr_number") else ""
        note = f" (note: {d['note']})" if d.get("note") else ""
        lines.append(f"- {d['decision'].upper()}: {d['repo']} {d['branch']}{pr}: {d['title']}{note}")
    return "\n".join(lines)


def pitch_from_run(task: str, ws: Path) -> dict | None:
    """A code run's pitch for the HQ pitch desk, or None (no branch, or the run SKIPped).
    REPO/BRANCH come from the task text; the title from BRANCH.md's heading; the pitch
    from MORNING.md (the agent's own keep-or-delete note)."""
    import re
    repo = re.search(r"^\s*REPO:\s*(\S+)", task, re.M | re.I)
    branch = re.search(r"BRANCH:\s*(\S+)", task, re.I)
    if not (repo and branch):
        return None
    read = lambda n: (ws / n).read_text(errors="ignore") if (ws / n).exists() else ""
    brief, morning = read("BRANCH.md"), read("MORNING.md")
    if not brief or brief.lstrip().upper().startswith("SKIP") or morning.lstrip().upper().startswith("SKIP"):
        return None
    head = next((ln[2:].strip() for ln in brief.splitlines() if ln.startswith("# ")), branch.group(1))
    lines = [ln.strip() for ln in morning.splitlines() if ln.strip() and not ln.startswith("#")]
    return {"repo": repo.group(1), "branch": branch.group(1), "title": head[:200],
            "pitch": "\n".join(lines[:8])}
