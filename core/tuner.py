"""The tuner: turns past run logs into better settings for the next run.

It never edits skill files or config.toml. It writes state/tuning.json (numbers) and
state/lessons/<skill>.md (text the build prompt reads). Delete state/ to reset learning.

What it learns, all from runs/*/log.jsonl:
  model per role     score gained per budget point, per model (epsilon-greedy bandit)
  pass cost estimate median budget cost of a full pass, used to stop before overspending
  reserve            what final reports actually cost, so the last report always fits
  compress_every     how fast NOTES.md grows, so compression runs only as often as needed
  window_tokens      tokens per 5-hour window, calibrated from real % readings
  lessons            final-report lessons, deduplicated and capped. A skill can scope them
                     (skill.toml lessons_scope = a regex on the task, e.g. the REPO line) so a
                     ProjectHub build never reads lessons learned on another repo.
"""
from __future__ import annotations

import json
import random
import statistics
from pathlib import Path


class Tuner:
    def __init__(self, cfg: dict, root: Path):
        self.cfg = cfg
        self.state_dir = root / cfg["agent"]["state_dir"]
        self.runs_dir = root / cfg["agent"]["runs_dir"]
        self.path = self.state_dir / "tuning.json"
        self.state = json.loads(self.path.read_text()) if self.path.exists() else {"skills": {}}

    # ------------------------------------------------------------ reading
    def skill_state(self, skill: str) -> dict:
        return self.state["skills"].setdefault(skill, {})

    def window_tokens(self) -> float:
        fb = self.cfg["budget"]["fallback"]
        return self.state.get("window_tokens") or fb["window_tokens"][fb["plan"]]

    def pick_model(self, skill, role: str) -> str:
        models = skill.role(role).get("models") or ["sonnet"]
        if len(models) == 1:
            return models[0]
        stats = self.skill_state(skill.name).get("models", {}).get(role, {})
        t = self.cfg["tuning"]
        untried = [m for m in models if stats.get(m, {}).get("n", 0) < t["min_samples"]]
        if random.random() < t["epsilon"]:          # explore: prefer models we know little about
            return random.choice(untried or models)
        scored = [(stats[m]["value"], m) for m in models
                  if stats.get(m, {}).get("n", 0) >= t["min_samples"]]
        return max(scored)[1] if scored else models[0]

    def get(self, skill: str, key: str, default):
        return self.skill_state(skill).get(key, default)

    def lessons(self, skill: str, scope: str | None = None) -> str:
        p = self.state_dir / "lessons" / f"{skill}.md"
        if not p.exists():
            return "(none yet)"
        lines = p.read_text().splitlines()
        if scope is not None:
            tag = f"- [{scope}] "
            lines = ["- " + l[len(tag):] for l in lines if l.startswith(tag)]
        return "\n".join(lines) + "\n" if lines else "(none yet)"

    # ------------------------------------------------------------ writing
    def add_lessons(self, skill: str, new: list[str], scope: str | None = None):
        p = self.state_dir / "lessons" / f"{skill}.md"
        p.parent.mkdir(parents=True, exist_ok=True)
        have = [l[2:].strip() for l in (p.read_text().splitlines() if p.exists() else [])
                if l.startswith("- ")]
        tag = f"[{scope}] " if scope is not None else ""
        seen = {_norm(l) for l in have}
        for l in new:
            l = tag + l.strip() if l else ""
            if l and _norm(l) not in seen:
                have.append(l)
                seen.add(_norm(l))
        cap = self.cfg["tuning"]["max_lessons"]      # per scope, oldest dropped first
        keep, count = [], {}
        for l in reversed(have):
            key = l[:l.index("] ") + 1] if l.startswith("[") and "] " in l else ""
            count[key] = count.get(key, 0) + 1
            if count[key] <= cap:
                keep.append(l)
        p.write_text("".join(f"- {l}\n" for l in reversed(keep)))

    def update(self) -> list[str]:
        """Recompute everything from all logs. Returns human-readable changes."""
        passes, finals, calib = {}, {}, []
        for log in sorted(self.runs_dir.glob("*/log.jsonl")):
            for line in log.read_text().splitlines():
                rec = json.loads(line)
                if rec["kind"] == "pass":
                    rec = _sane(rec, self.window_tokens())
                    passes.setdefault(rec["skill"], []).append(rec)
                    if rec.get("real_delta") and rec.get("tokens"):
                        calib.append((rec["tokens"], rec["real_delta"]))
                elif rec["kind"] == "final" and rec["cost"] <= 25 and not rec.get("in_code"):
                    # Learned 2026-12-14: a final logged at 97 points was the whole window
                    # (first reading of a run), not its cost. A summary call never costs 25.
                    finals.setdefault(rec["skill"], []).append(rec["cost"])

        changes = []
        for skill, recs in passes.items():
            st, old = self.skill_state(skill), json.dumps(self.skill_state(skill), sort_keys=True)
            # model bandit for the build role: value = score gain per budget point
            models = {}
            for r in recs:
                m = models.setdefault(r["model"], {"n": 0, "gain": 0.0, "cost": 0.0})
                m["n"] += 1
                m["gain"] += r.get("gain", 0)
                m["cost"] += max(r.get("cost", 0), 0.01)
            for m in models.values():
                m["value"] = round(m["gain"] / m["cost"], 4)
            st.setdefault("models", {})["build"] = models
            recent = [r.get("work_cost", r["cost"]) for r in recs[-10:] if r.get("cost")]
            if recent:
                st["pass_cost"] = round(statistics.median(recent), 3)
            comps = [r["compress_cost"] for r in recs[-10:] if r.get("compress_cost")]
            if comps:
                st["compress_cost"] = round(statistics.median(comps), 3)
            if finals.get(skill):
                st["reserve"] = round(max(2.0, 1.5 * max(finals[skill][-5:])), 2)
            growth = [r.get("notes_chars", 0) for r in recs[-10:]]
            limit = recs[-1].get("notes_limit", 6000)
            if growth:
                every = st.get("compress_every", 3)
                if statistics.mean(growth) > 1.2 * limit:
                    every = max(1, every - 1)
                elif statistics.mean(growth) < 0.5 * limit:
                    every = min(6, every + 1)
                st["compress_every"] = every
            if json.dumps(st, sort_keys=True) != old:
                changes.append(f"{skill}: pass_cost={st.get('pass_cost')} reserve={st.get('reserve')} "
                               f"compress_every={st.get('compress_every')} build models="
                               + ", ".join(f"{k}(n={v['n']}, value={v['value']})" for k, v in models.items()))
        if len(calib) >= 3:
            tok, pct = sum(c[0] for c in calib), sum(c[1] for c in calib)
            if pct > 0:
                wt = round(tok / pct * 100)
                if wt != self.state.get("window_tokens"):
                    changes.append(f"calibrated window_tokens: {self.state.get('window_tokens')} -> {wt}")
                self.state["window_tokens"] = wt
        self.save()
        return changes

    def save(self):
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.state, indent=2))


def _sane(rec: dict, window_tokens: float) -> dict:
    """Replace a pass cost that can't be true (way above its own token count) with the token
    estimate. Learned 2026-12-14: a first reading of an already-busy window logged 94 points
    for a pass that used 367k tokens (~18 points)."""
    if not (rec.get("tokens") and window_tokens):
        return rec
    est = rec["tokens"] / window_tokens * 100
    if rec.get("cost", 0) > 2 * est + 5:
        rec = dict(rec, cost=round(est, 3), work_cost=round(est, 3))
    return rec


def _norm(s: str) -> str:
    return " ".join(s.lower().split())[:120]
