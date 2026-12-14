"""Snapshot (plain JSON of the Notion databases) -> one self-contained HTML dashboard.

Design choices, briefly:
- Static file, data baked in. No server, no database calls from the browser, no JS
  libraries: it opens instantly on a phone, works offline, and can be hosted anywhere
  (a claude.ai artifact, GitHub Pages, or just double-click the file).
- All the arithmetic (weekly totals, plan vs actual) happens here in Python, once, at
  build time. The browser only draws. That keeps the page tiny and the logic testable.
- Charts are hand-written SVG: a stacked column chart is ~30 lines and needs no library.
"""
from __future__ import annotations

import html
import json
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone

try:
    from zoneinfo import ZoneInfo
except ImportError:  # pragma: no cover
    ZoneInfo = None

# Notion property names the builder reads (change here if you rename a column in Notion).
S_TITLE, S_DATE, S_SPORT, S_KM, S_MIN, S_RE, S_TYPE, S_LINK = (
    "Session", "Date", "Sport", "Distance (km)", "Duration (min)", "Relative Effort", "Workout Type", "Strava")
SPORTS = ["Swim", "Bike", "Run", "Other"]          # stack order = categorical slot order
OTHER = {"Brick", "Strength", "Dragon Boat", "Mobility"}

esc = html.escape


# ---------------------------------------------------------------- dates
def local_today(tz: str) -> date:
    if ZoneInfo is None:
        return date.today()
    return datetime.now(ZoneInfo(tz)).date()


def monday(d: date) -> date:
    return d - timedelta(days=d.weekday())


def iso_week(d: date) -> str:
    y, w, _ = d.isocalendar()
    return f"{y}-W{w:02d}"


def _d(s):
    return date.fromisoformat(s[:10]) if s else None


# ---------------------------------------------------------------- metrics
def sport_group(sport) -> str:
    return sport if sport in ("Swim", "Bike", "Run") else "Other"


def weekly_volume(sessions: list, today: date, weeks: int) -> list:
    """[{week, start, hours: {sport: h}, km: {sport: km}, re}] oldest first, ending this week."""
    first = monday(today) - timedelta(weeks=weeks - 1)
    buckets = {first + timedelta(weeks=i): {"hours": defaultdict(float), "km": defaultdict(float), "re": 0}
               for i in range(weeks)}
    for s in sessions:
        d = _d(s.get(S_DATE))
        if not d or d < first or d > today:
            continue
        b = buckets[monday(d)]
        g = sport_group(s.get(S_SPORT))
        b["hours"][g] += (s.get(S_MIN) or 0) / 60
        b["km"][g] += s.get(S_KM) or 0
        b["re"] += s.get(S_RE) or 0
    return [{"week": iso_week(m), "start": m.isoformat(),
             "hours": {k: round(b["hours"][k], 2) for k in SPORTS},
             "km": {k: round(b["km"][k], 1) for k in SPORTS}, "re": round(b["re"])}
            for m, b in sorted(buckets.items())]


def plan_vs_actual(week_row: dict, vol: dict) -> list:
    rows = []
    for sport in ("Swim", "Bike", "Run"):
        rows.append({"label": f"{sport} km", "plan": week_row.get(f"Planned {sport} km"),
                     "actual": vol["km"][sport]})
    rows.append({"label": "Hours", "plan": week_row.get("Planned Hours"),
                 "actual": round(sum(vol["hours"].values()), 1)})
    return rows


def model(snap: dict, today: date, cfg_hub: dict) -> dict:
    src = snap["sources"]
    sessions = src.get("sessions", [])
    vol = weekly_volume(sessions, today, int(cfg_hub.get("weeks_back", 12)))
    this_week = iso_week(today)
    weeks = {w.get("Week"): w for w in src.get("weeks", [])}
    week_row = weeks.get(this_week, {})
    reviewed = sorted((w for w in src.get("weeks", []) if w.get("Report")),
                      key=lambda w: w.get("Week Start") or "", reverse=True)
    open_rem = [r for r in src.get("reminders", []) if not r.get("Done")]
    soon = today + timedelta(days=7)
    due_now = sorted((r for r in open_rem if _d(r.get("Due")) and _d(r.get("Due")) <= today),
                     key=lambda r: (r.get("Priority") != "High", r.get("Due")))
    upcoming = sorted((r for r in open_rem if _d(r.get("Due")) and today < _d(r.get("Due")) <= soon),
                      key=lambda r: r.get("Due"))
    races = sorted(({**r, "days": (_d(r["date"]) - today).days} for r in cfg_hub.get("races", [])
                    if _d(r["date"]) >= today), key=lambda r: r["days"])
    recent = sorted((s for s in sessions if s.get(S_DATE)), key=lambda s: s[S_DATE], reverse=True)[:8]
    posts = defaultdict(int)
    for p in src.get("posts", []):
        posts[p.get("Status") or "No status"] += 1
    agents = defaultdict(list)
    for a in src.get("agents", []):
        agents[a.get("Status") or "Planned"].append(a)
    return {
        "today": today, "this_week": this_week, "week_row": week_row,
        "pva": plan_vs_actual(week_row, vol[-1]) if week_row else [],
        "volume": vol, "report": reviewed[0] if reviewed else None,
        "due_now": due_now, "upcoming": upcoming, "races": races, "recent": recent,
        "issues": [i for i in src.get("issues", []) if i.get("Status") in ("Active", "Monitoring")],
        "posts": dict(posts), "agents": agents, "generated": snap.get("generated"),
    }


# ---------------------------------------------------------------- render
def fmt(n, digits=1):
    if n is None:
        return "–"
    if not isinstance(n, float):
        return str(n)
    out = f"{n:.{digits}f}"
    return out.rstrip("0").rstrip(".") if "." in out else out


def nl(text) -> str:
    return "<br>".join(esc(line) for line in (text or "").splitlines())


def chart(vol: list) -> str:
    """Stacked columns of weekly hours by sport. SVG + data attributes for the tooltip."""
    W, H, pad_l, pad_b, pad_t = 640, 220, 34, 26, 10
    top = max(1.0, max(sum(v["hours"].values()) for v in vol))
    step = 2 if top <= 10 else 4
    top = step * -(-top // step)
    n = len(vol)
    slot = (W - pad_l) / n
    bw = min(34, slot * 0.62)
    y = lambda h: pad_t + (H - pad_t - pad_b) * (1 - h / top)  # noqa: E731
    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Weekly training hours by sport, '
           f'last {n} weeks" class="chart">']
    g = 0
    while g <= top:
        out.append(f'<line x1="{pad_l}" x2="{W}" y1="{y(g):.1f}" y2="{y(g):.1f}" class="grid"/>'
                   f'<text x="{pad_l - 6}" y="{y(g) + 4:.1f}" class="axis" text-anchor="end">{g:g}h</text>')
        g += step
    for i, v in enumerate(vol):
        x = pad_l + i * slot + (slot - bw) / 2
        base = 0.0
        segs = [(sp, v["hours"][sp]) for sp in SPORTS if v["hours"][sp] > 0]
        for j, (sp, h) in enumerate(segs):
            y0, y1 = y(base), y(base + h)
            hgt = max(0.0, y0 - y1 - (2 if j < len(segs) - 1 else 0))  # 2px gap between segments
            r = 4 if j == len(segs) - 1 else 0
            tip = f"{v['week']} · {sp}: {h:.1f} h, {v['km'][sp]:g} km"
            out.append(f'<path class="s-{sp.lower()}" data-tip="{esc(tip)}" '
                       f'd="{_bar(x, y1, bw, hgt, r)}"><title>{esc(tip)}</title></path>')
            base += h
        total = sum(v["hours"].values())
        label = v["week"][-3:]
        out.append(f'<text x="{x + bw / 2:.1f}" y="{H - 8}" class="axis" text-anchor="middle">{label}</text>')
        if total and i == n - 1:
            out.append(f'<text x="{x + bw / 2:.1f}" y="{y(total) - 5:.1f}" class="val" '
                       f'text-anchor="middle">{total:.1f}h</text>')
    out.append("</svg>")
    return "".join(out)


def _bar(x, y, w, h, r):
    """Column path with rounded top corners only (the data end), flat on the baseline."""
    r = min(r, h, w / 2)
    if r <= 0:
        return f"M{x:.1f},{y:.1f}h{w:.1f}v{h:.1f}h{-w:.1f}z"
    return (f"M{x:.1f},{y + h:.1f}v{-(h - r):.1f}q0,{-r:.1f} {r:.1f},{-r:.1f}h{w - 2 * r:.1f}"
            f"q{r:.1f},0 {r:.1f},{r:.1f}v{h - r:.1f}z")


def volume_table(vol: list) -> str:
    head = "".join(f"<th>{s}</th>" for s in SPORTS)
    rows = "".join(
        f"<tr><td>{v['week']}</td>" + "".join(f"<td>{v['hours'][s]:.1f}</td>" for s in SPORTS)
        + f"<td>{sum(v['hours'].values()):.1f}</td><td>{v['re']}</td></tr>" for v in vol)
    return f"<table><tr><th>Week</th>{head}<th>Total h</th><th>Rel. effort</th></tr>{rows}</table>"


def reminder_li(r: dict, today: date) -> str:
    d = _d(r.get("Due"))
    when = "today" if d == today else ("overdue " + d.strftime("%b %-d") if d < today else d.strftime("%a %b %-d"))
    cls = "overdue" if d < today else ""
    pri = ' <span class="tag high">High</span>' if r.get("Priority") == "High" else ""
    return (f'<li class="{cls}"><span class="area a-{esc((r.get("Area") or "life").lower())}">'
            f'{esc(r.get("Area") or "")}</span> {esc(r.get("Task") or "")}{pri}'
            f'<span class="muted"> · {when}</span></li>')


def meter(row: dict) -> str:
    plan, act = row["plan"], row["actual"]
    pct = 0 if not plan else min(100, 100 * act / plan)
    status = "–" if not plan else f"{100 * act / plan:.0f}%"
    return (f'<div class="meter"><div class="mlabel">{esc(row["label"])}</div>'
            f'<div class="track"><div class="fill" style="width:{pct:.0f}%"></div></div>'
            f'<div class="mval">{fmt(act)} / {fmt(plan)} <span class="muted">{status}</span></div></div>')


def render(m: dict, cfg_hub: dict) -> str:
    today = m["today"]
    wk = m["week_row"]
    nxt = m["races"][0] if m["races"] else None
    this_vol = m["volume"][-1]
    tiles = [
        (f"{nxt['days']}", f"days to {esc(nxt['name'])}") if nxt else ("–", "no race booked"),
        (f"{sum(this_vol['hours'].values()):.1f} h", f"this week · plan {fmt(wk.get('Planned Hours'))} h"),
        (f"{this_vol['km']['Run']:g} km", f"run this week · plan {fmt(wk.get('Planned Run km'))} km"),
        (str(len(m["issues"])), "open injuries / issues"),
    ]
    tiles_html = "".join(f'<div class="tile"><div class="big">{a}</div><div class="muted">{b}</div></div>'
                         for a, b in tiles)
    due = "".join(reminder_li(r, today) for r in m["due_now"]) or '<li class="muted">Nothing due. Nice.</li>'
    up = "".join(reminder_li(r, today) for r in m["upcoming"]) or '<li class="muted">Nothing in the next 7 days.</li>'
    pva = "".join(meter(r) for r in m["pva"]) or '<p class="muted">No plan row for this week yet.</p>'
    legend = "".join(f'<span class="key"><i class="sw s-{s.lower()}"></i>{s}</span>' for s in SPORTS)
    recent = "".join(
        f"<tr><td>{esc(_d(s[S_DATE]).strftime('%a %b %-d'))}</td><td>{esc(s.get(S_SPORT) or '')}</td>"
        f"<td>{_link(s.get(S_LINK), s.get(S_TITLE))}</td><td class='n'>{fmt(s.get(S_KM))}</td>"
        f"<td class='n'>{fmt(s.get(S_MIN), 0)}</td><td class='n'>{fmt(s.get(S_RE))}</td></tr>" for s in m["recent"])
    rep = m["report"]
    report = (f'<h3>{esc(rep["Week"])} report</h3><p>{nl(rep["Report"])}</p>' if rep
              else '<p class="muted">No weekly report yet.</p>')
    issues = "".join(
        f'<li><span class="tag {"high" if i.get("Status") == "Active" else ""}">{esc(i.get("Status"))}</span> '
        f'<b>{esc(i.get("Issue") or "")}</b><div class="muted small">{esc(i.get("Plan Changes") or "")}</div></li>'
        for i in m["issues"]) or '<li class="muted">None. Keep it that way.</li>'
    order = ["Live", "Building", "Planned", "Paused"]
    agents = "".join(
        f'<div class="agcol"><h4>{st} <span class="muted">{len(m["agents"].get(st, []))}</span></h4>'
        + "".join(f'<div class="agent"><b>{esc(a.get("Agent") or "")}</b>'
                  f'<div class="muted small">{esc(a.get("Schedule") or a.get("Runs on") or "")}</div>'
                  f'<div class="small">{esc(a.get("Does") or "")}</div></div>' for a in m["agents"].get(st, []))
        + "</div>" for st in order)
    posts = " · ".join(f"{k}: {v}" for k, v in sorted(m["posts"].items())) or "no posts yet"
    races = "".join(f'<li><b>{esc(r["name"])}</b> <span class="muted">{_d(r["date"]).strftime("%b %-d, %Y")}'
                    f' · {r["days"]} days{" · goal " + esc(r["goal"]) if r.get("goal") else ""}</span></li>'
                    for r in m["races"])
    gen = m["generated"] or ""
    if gen and ZoneInfo is not None:
        gen = datetime.fromisoformat(gen).astimezone(ZoneInfo(cfg_hub.get("timezone", "UTC")))
        gen = gen.strftime("%b %-d, %-I:%M %p")
    notion = cfg_hub.get("notion_url", "#")
    return TEMPLATE.format(
        today=today.strftime("%A, %B %-d"), week=m["this_week"], phase=esc(wk.get("Phase") or ""),
        tiles=tiles_html, due=due, up=up, focus=esc(wk.get("Focus") or ""), key=nl(wk.get("Key Sessions")),
        pva=pva, chart=chart(m["volume"]), legend=legend, vtable=volume_table(m["volume"]),
        recent=recent, report=report, issues=issues, agents=agents, posts=esc(posts), races=races,
        gen=esc(gen), notion=esc(notion), css=CSS, js=JS)


def _link(url, text):
    t = esc(text or "")
    return f'<a href="{esc(url)}">{t}</a>' if url else t


def build(snap: dict, cfg_hub: dict, today: date = None) -> str:
    today = today or local_today(cfg_hub.get("timezone", "UTC"))
    return render(model(snap, today, cfg_hub), cfg_hub)


# ---------------------------------------------------------------- page
CSS = """
:root{color-scheme:light;--bg:#f6f6f4;--card:#fff;--ink:#191919;--ink2:#666;--line:#e4e4e0;--accent:#257de0;
--swim:#257de0;--bike:#f47230;--run:#00b894;--other:#f2a600;--bad:#dc3c3d}
@media (prefers-color-scheme:dark){:root:where(:not([data-theme=light])){color-scheme:dark;--bg:#111;--card:#191919;--ink:#efefef;--ink2:#9c9c9c;
--line:#2c2c2c;--accent:#338ced;--swim:#338ced;--bike:#e76624;--run:#00a888;--other:#d28e05}}
:root[data-theme=dark]{color-scheme:dark;--bg:#111;--card:#191919;--ink:#efefef;--ink2:#9c9c9c;
--line:#2c2c2c;--accent:#338ced;--swim:#338ced;--bike:#e76624;--run:#00a888;--other:#d28e05}
*{box-sizing:border-box}body{margin:0;font:15px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;
background:var(--bg);color:var(--ink)}main{max-width:1080px;margin:0 auto;padding:20px 16px 40px}
header{display:flex;justify-content:space-between;align-items:baseline;flex-wrap:wrap;gap:8px}
h1{font-size:24px;margin:0}h2{font-size:16px;margin:0 0 10px}h3{font-size:14px;margin:0 0 6px}
h4{font-size:13px;margin:0 0 8px;text-transform:uppercase;letter-spacing:.04em}
a{color:var(--accent);text-decoration:none}a:hover{text-decoration:underline}
.muted{color:var(--ink2)}.small{font-size:13px}.grid2{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px;margin-top:14px}
.tiles{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-top:14px}
.tile{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px}
.big{font-size:28px;font-weight:650;letter-spacing:-.02em}
ul{list-style:none;margin:0;padding:0}li{padding:6px 0;border-bottom:1px solid var(--line)}li:last-child{border:0}
li.overdue .muted{color:var(--bad)}.tag{font-size:11px;border:1px solid var(--line);border-radius:6px;padding:1px 6px}
.tag.high{border-color:var(--bad);color:var(--bad)}.area{font-size:11px;color:var(--ink2);border-radius:6px;
padding:1px 6px;background:var(--bg)}
.meter{display:grid;grid-template-columns:70px 1fr 120px;gap:10px;align-items:center;margin:6px 0}
.track{height:8px;background:var(--bg);border-radius:4px;overflow:hidden}.fill{height:100%;background:var(--accent);
border-radius:4px}.mval{font-variant-numeric:tabular-nums;font-size:13px;text-align:right}
.chart{width:100%;height:auto}.grid{stroke:var(--line)}.axis{fill:var(--ink2);font-size:11px}
.val{fill:var(--ink);font-size:11px;font-weight:600}
.s-swim{fill:var(--swim);background:var(--swim)}.s-bike{fill:var(--bike);background:var(--bike)}
.s-run{fill:var(--run);background:var(--run)}.s-other{fill:var(--other);background:var(--other)}
svg path[data-tip]:hover{opacity:.8}.key{margin-right:14px;font-size:13px}
.sw{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:5px;vertical-align:-1px}
table{width:100%;border-collapse:collapse;font-size:13px}th,td{text-align:left;padding:5px 6px;
border-bottom:1px solid var(--line)}th{color:var(--ink2);font-weight:500}td.n,th.n{text-align:right;
font-variant-numeric:tabular-nums}details{margin-top:8px}summary{cursor:pointer;color:var(--ink2);font-size:13px}
.agents{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}.agent{padding:8px 0;border-bottom:1px solid var(--line)}
.areas{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}
#tip{position:fixed;pointer-events:none;background:var(--ink);color:var(--bg);font-size:12px;padding:4px 8px;
border-radius:6px;display:none;white-space:nowrap}
@media (max-width:760px){.tiles{grid-template-columns:1fr 1fr}.grid2,.areas{grid-template-columns:1fr}
.agents{grid-template-columns:1fr 1fr}.meter{grid-template-columns:72px 1fr 104px}}
"""

JS = """
const tip=document.getElementById('tip');
document.querySelectorAll('[data-tip]').forEach(el=>{
 el.addEventListener('mousemove',e=>{tip.textContent=el.dataset.tip;tip.style.display='block';
  tip.style.left=(e.clientX+12)+'px';tip.style.top=(e.clientY-28)+'px'});
 el.addEventListener('mouseleave',()=>tip.style.display='none');});
"""

TEMPLATE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Command Center</title><meta name="claude:search" content="A personal training and automation dashboard. It shows today's reminders, the week's triathlon training plan against what was done, weekly training hours by sport, recent workouts, injuries, the status of each automation agent and race countdowns. Similar to a fitness command center or a personal ops dashboard.">\n<style>{css}</style></head><body><main>
<header><h1>Command Center</h1><div class="muted">{today} · {week} {phase} · <a href="{notion}">Open in Notion</a></div></header>
<section class="tiles">{tiles}</section>
<div class="grid2">
 <section class="card"><h2>Today</h2><ul>{due}</ul><h3 style="margin-top:14px">Next 7 days</h3><ul>{up}</ul></section>
 <section class="card"><h2>This week: plan vs actual</h2>{pva}<p class="small"><b>Focus:</b> {focus}</p>
  <details><summary>Key sessions</summary><p class="small">{key}</p></details></section>
</div>
<section class="card"><h2>Training hours by week</h2><div>{legend}</div>{chart}
 <details><summary>Show as table</summary>{vtable}</details></section>
<div class="grid2">
 <section class="card"><h2>Recent sessions</h2><table><tr><th>Day</th><th>Sport</th><th>Session</th>
  <th class="n">km</th><th class="n">min</th><th class="n">RE</th></tr>{recent}</table></section>
 <section class="card"><h2>Coach</h2>{report}<h3 style="margin-top:14px">Injuries &amp; issues</h3><ul>{issues}</ul></section>
</div>
<section class="card"><h2>Agents</h2><div class="agents">{agents}</div></section>
<section class="card"><h2>Areas</h2><div class="areas">
 <div><h3>Content</h3><p class="small muted">Content Pipeline: {posts}</p></div>
 <div><h3>Study</h3><p class="small muted">Placeholder. Deadlines go in Reminders with Area = Study.</p></div>
 <div><h3>Marketing &amp; projects</h3><p class="small muted">Placeholder. Growth analytics agent planned.</p></div>
</div><h3 style="margin-top:14px">Races</h3><ul>{races}</ul></section>
<p class="muted small">Built from a Notion snapshot taken {gen}. Data flows Strava → Notion → this page.</p>
</main><div id="tip"></div><script>{js}</script></body></html>
"""


if __name__ == "__main__":  # pragma: no cover - use `python3 agent.py hub`
    import sys
    print(build(json.load(open(sys.argv[1])), {}), end="")
