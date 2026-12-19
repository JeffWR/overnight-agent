"""The company model on the computer's side: managers plan, hire workers, report back.

The tree (ProjectHub supabase-hq-company.sql):

    CEO (Jeff, on project-hubs.com/hq)
     └─ branch     Ironman, Academics, Career, Content, Finances, Workshop...
         └─ manager  Kona the coach, Vector the data analyst... (persona, voice, pay)
             └─ worker  one task the manager hired for; a worker can itself be a
                        manager-skill task (a sub-manager) up to MAX_DEPTH levels down

A night with nightly shifts on:
  1. `hq tick` sees the shift is due (after night_at, not yet run today) and queues one
     `manager` task per paid manager. Its share = HQ budget x the manager's pay_share.
  2. The manager task (skills/manager) reads its brief: persona, your recent votes and
     notes on its pitches (that's how it learns), memos, connected branches' pitches.
     It writes PLAN.json (workers to hire), MEMOS.json and PITCH.json.
  3. after_run() hires the workers: each becomes an HQ order under the manager (you
     see it on the board) and a queue entry right behind the manager, sharing the
     manager's budget. Memos are posted.
  4. Every finished task with a manager pitches its result as spoken beats
     (PITCH.json), shown at the morning meeting.

Branches only touch each other through connections and memos, so a branch can be
lifted out (its managers + the skills they use) and run on its own.
Standard library only.
"""
from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path

MAX_DEPTH = 2            # manager -> worker -> (sub-manager's) worker
MAX_WORKERS = 6
MIN_SHARE = 2.0          # window points; below this a manager sits the night out

SKILLS = Path(__file__).resolve().parent.parent / "skills"


def pitch_howto() -> str:
    """How any worker pitches its result (text lives in skills/manager/pitch.md)."""
    p = SKILLS / "manager" / "pitch.md"
    return p.read_text() if p.exists() else ""


# ------------------------------------------------------------------ shift planning
def managers(company: dict):
    """(branch, manager) pairs that are working and paid, highest-priority branch first."""
    for b in company.get("branches", []):
        if b.get("status") == "paused":
            continue
        for m in b.get("managers", []):
            if m.get("status") != "paused":
                yield b, m


def shift_due(company: dict, last_shift: str | None, now: dt.datetime | None = None) -> bool:
    now = now or dt.datetime.now()
    if not company.get("shift_auto") or company.get("paused"):
        return False
    h, m = [int(x) for x in str(company.get("night_at") or "23:30")[:5].split(":")]
    start = now.replace(hour=h, minute=m, second=0, microsecond=0)
    # The shift belongs to the night it starts: before 6 AM counts as the previous day.
    night = (now - dt.timedelta(days=1)).date() if now.hour < 6 else now.date()
    if now.hour >= 6 and now < start:
        return False
    return last_shift != night.isoformat()


def shift_night(now: dt.datetime | None = None) -> str:
    now = now or dt.datetime.now()
    return ((now - dt.timedelta(days=1)).date() if now.hour < 6 else now.date()).isoformat()


def plan_shift(company: dict, budget: float) -> list[dict]:
    """One queue task per paid manager, with its pay as the task's share."""
    tasks = []
    for b, m in managers(company):
        share = round(float(budget) * float(m.get("pay_share") or 0) / 100, 1)
        if share < MIN_SHARE:
            continue
        tasks.append({"task": manager_brief(m, b, company), "skill": "manager", "status": "pending",
                      "share": share, "manager": m["slug"], "branch": b["slug"], "depth": 0,
                      "title": f"{m['name']} ({m.get('title') or b['name']}): night shift"})
    return tasks


def _find(company: dict, slug: str):
    for b in company.get("branches", []):
        for m in b.get("managers", []):
            if m.get("slug") == slug:
                return b, m
    return None, None


def manager_brief(m: dict, b: dict, company: dict, order: str | None = None) -> str:
    """The manager's whole context for one shift, as task text."""
    others = {x["slug"]: x for x in company.get("branches", [])}
    gives = [f"- gives {others.get(c.get('to'), {}).get('name', c.get('to'))}: {c.get('gives')}"
             for c in b.get("connections", [])]
    takes = [f"- gets from {x['name']}: {c.get('gives')}" for x in company.get("branches", [])
             for c in x.get("connections", []) if c.get("to") == b["slug"]]
    peers = [f"{p['name']} ({p.get('title')}, slug {p['slug']})" for p in b.get("managers", [])
             if p["slug"] != m["slug"]]
    votes = [f"- {v['decision'].upper()}{' ★ standout' if v.get('standout') else ''}: {v['title']}"
             + (f" (Jeff: {v['note']})" if v.get("note") else "") for v in m.get("verdicts", [])]
    memos = [f"- from {x['from']}: {x['body']}" for x in m.get("memos", [])]
    partner = [f"- [{p.get('branch')}/{p.get('manager')}] {p['title']} ({p.get('decision')}): "
               f"{(p.get('pitch') or '')[:200]}" for p in b.get("partner_pitches", [])]
    lines = [
        f"MANAGER: {m['slug']}",
        f"You are {m['name']}, {m.get('title')} in Jeff's {b['name']} branch.",
        f"Persona: {m.get('persona') or '(none set)'}",
        f"Branch: {b.get('description') or b['name']}",
        "",
        "Jeff is the CEO. He reads nothing long; he hears your pitch at a morning meeting and",
        "votes Keep, Park or Drop. Your pay (budget) rises with keeps and standouts and drops",
        "when progress stalls. Never ask Jeff to type data in: pull it from the tools he already",
        "uses (Strava, calendar, GitHub, files) or say what connection is missing.",
    ]
    if order:
        lines += ["", "Jeff's order for you tonight:", order]
    lines += ["", "Jeff's recent votes on your pitches (learn from these):", *(votes or ["- none yet"])]
    if peers:
        lines += ["", "Other managers in your branch: " + "; ".join(peers)]
    if gives or takes:
        lines += ["", "Connection points with other branches:", *gives, *takes]
    if memos:
        lines += ["", "Memos for you:", *memos]
    if partner:
        lines += ["", "Recent pitches from connected branches:", *partner]
    lines += ["", f"You may hire up to {min(int(m.get('max_workers') or 3), MAX_WORKERS)} workers tonight."]
    return "\n".join(lines)


# ------------------------------------------------------------------ after a run
def _json(ws: Path, name: str):
    p = ws / name
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(errors="ignore"))
    except ValueError:
        return None


def read_plan(ws: Path, max_workers: int) -> list[dict]:
    """PLAN.json -> workers [{title, skill, instructions, share_pct}] (clean, capped)."""
    plan = _json(ws, "PLAN.json")
    items = plan.get("workers", []) if isinstance(plan, dict) else plan if isinstance(plan, list) else []
    out = []
    for w in items[:max(0, min(max_workers, MAX_WORKERS))]:
        if not isinstance(w, dict) or not str(w.get("title", "")).strip():
            continue
        skill = w.get("skill") if w.get("skill") in ("research", "produce", "code", "manager") else "research"
        try:
            pct = max(0.0, min(100.0, float(w.get("share_pct", 0))))
        except (TypeError, ValueError):
            pct = 0.0
        out.append({"title": str(w["title"])[:200], "skill": skill,
                    "instructions": str(w.get("instructions", ""))[:4000], "share_pct": pct})
    if out and not sum(w["share_pct"] for w in out):
        for w in out:
            w["share_pct"] = 100.0 / len(out)
    total = sum(w["share_pct"] for w in out)
    if total > 100:
        for w in out:
            w["share_pct"] = w["share_pct"] * 100 / total
    return out


def read_memos(ws: Path) -> list[dict]:
    memos = _json(ws, "MEMOS.json")
    if not isinstance(memos, list):
        return []
    return [{"to": str(x["to"])[:60], "body": str(x["body"])[:4000]} for x in memos
            if isinstance(x, dict) and x.get("to") and str(x.get("body", "")).strip()][:6]


def read_pitch(ws: Path) -> tuple[str, list[dict]]:
    """(title, beats) from MORNING.md's first line and PITCH.json."""
    beats = _json(ws, "PITCH.json")
    if isinstance(beats, dict):
        beats = beats.get("beats")
    beats = [b for b in beats if isinstance(b, dict) and str(b.get("say", "")).strip()][:8] \
        if isinstance(beats, list) else []
    morning = (ws / "MORNING.md").read_text(errors="ignore") if (ws / "MORNING.md").exists() else ""
    lines = [re.sub(r"^[#>*\-\s]+", "", ln).strip() for ln in morning.splitlines()]
    lines = [ln for ln in lines if ln]
    return (lines[0][:200] if lines else ""), beats


def worker_tasks(parent: dict, plan: list[dict], cap: float, company: dict) -> list[dict]:
    """Queue entries for the workers a manager hired; they share the manager's budget."""
    depth = int(parent.get("depth", 0)) + 1
    b, m = _find(company, parent["manager"])
    out = []
    for w in plan:
        skill = w["skill"]
        if skill == "manager" and depth >= MAX_DEPTH:
            skill = "research"            # no deeper hiring past MAX_DEPTH
        text = w["title"] + ("\n\n" + w["instructions"] if w["instructions"] else "")
        if skill == "manager" and m:
            text = manager_brief(m, b, company, order=text)
        else:
            who = f"{m['name']} ({m.get('title')})" if m else parent["manager"]
            text += f"\n\nYou are a worker hired by {who}. Do this one job well.\n\n{pitch_howto()}"
        out.append({"task": text, "skill": skill, "status": "pending",
                    "share": round(cap * w["share_pct"] / 100, 1), "manager": parent["manager"],
                    "branch": parent.get("branch"), "depth": depth, "title": w["title"],
                    "parent_hub_id": parent.get("hub_id")})
    return out


def after_run(t: dict, ws: Path, link, company: dict | None, q: list, idx: int, spent: float,
              log=print) -> list[dict]:
    """Act on a finished task that belongs to a manager: hire workers, post memos, pitch.
    Inserts worker tasks into q right after idx. Returns the workers added."""
    if not t.get("manager"):
        return []
    added = []
    if t["skill"] == "manager" and company:
        b, m = _find(company, t["manager"])
        cap = max(0.0, float(t.get("share") or 0) - float(spent or 0))
        plan = read_plan(ws, int((m or {}).get("max_workers") or 3))
        added = worker_tasks(t, plan, cap, company) if cap >= MIN_SHARE else []
        for w in added:
            if link:
                try:
                    w["hub_id"] = link.delegate(t["manager"], w["title"], w["task"][:4000], w["skill"],
                                                w["share"], t.get("hub_id"))
                except Exception as e:     # the site being down must not lose the work
                    log(f"hub: could not register worker: {e}")
        q[idx + 1:idx + 1] = added
        for memo in read_memos(ws):
            if link:
                try:
                    link.memo(t["manager"], memo["to"], memo["body"])
                except Exception as e:
                    log(f"hub: memo not sent: {e}")
    title, beats = read_pitch(ws)
    if link and beats:
        key = f"{t['manager']}/{_slug(title or t.get('title', 'work'))}"
        try:
            link.pitch("", key, title or t.get("title", "Work from last night"),
                       pitch="\n".join(b["say"] for b in beats), manager=t["manager"],
                       beats=beats, spent=round(float(spent or 0), 2))
        except Exception as e:
            log(f"hub: pitch not sent: {e}")
    return added


def _slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:60] or "work"


def tree_text(company: dict, budget: float | None = None) -> str:
    budget = budget if budget is not None else company.get("share", 50)
    out = [f"CEO · nightly budget {budget}% · shifts {'on' if company.get('shift_auto') else 'off'}"
           f" at {str(company.get('night_at', '23:30'))[:5]}"]
    for b in company.get("branches", []):
        out.append(f"├─ {b['name']} ({b.get('pay_share') or 0}%){' [paused]' if b.get('status') == 'paused' else ''}")
        for m in b.get("managers", []):
            pts = round(float(budget) * float(m.get("pay_share") or 0) / 100, 1)
            out.append(f"│   ├─ {m['name']}, {m.get('title')}: {m.get('pay_share') or 0}% ≈ {pts} pts"
                       f"{', ' + str(m.get('pending')) + ' pitch waiting' if m.get('pending') else ''}")
    return "\n".join(out)
