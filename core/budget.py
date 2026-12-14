"""The usage meter: how much of the budget has this run spent?

Two units:
  window_pct  percentage points of Claude's 5-hour usage window (Pro/Max plans)
  usd         dollars, from Claude Code's own cost report (API-key billing)

For window_pct it trusts real readings first and falls back to a token estimate.
Probes, in the order listed in config [budget].probes:
  stream            rate_limit_event lines inside each Claude call's stream-json output
  oauth             the usage endpoint Claude Code's /usage screen reads (unofficial)
  statusline_cache  a file your interactive status line writes (tools/statusline.sh)
  tokens            estimate: weighted tokens / tokens-per-window
"""
from __future__ import annotations

import json
import os
import platform
import subprocess
import time
import urllib.request
from pathlib import Path

from .claude import CallResult, RateReading, _epoch

WINDOW = "five_hour"


# ---------------------------------------------------------------- probes
def probe_oauth() -> RateReading | None:
    """Read the 5-hour utilisation the way Claude Code's /usage screen does.

    Unofficial: the endpoint and token location are what community tools use and may
    change. Any failure returns None and the meter moves on to the next probe.
    """
    token = None
    try:
        if platform.system() == "Darwin":
            raw = subprocess.run(["security", "find-generic-password", "-s",
                                  "Claude Code-credentials", "-w"],
                                 capture_output=True, text=True, timeout=5).stdout
        else:
            raw = (Path.home() / ".claude" / ".credentials.json").read_text()
        token = json.loads(raw)["claudeAiOauth"]["accessToken"]
    except Exception:
        return None
    req = urllib.request.Request(
        "https://api.anthropic.com/api/oauth/usage",
        headers={"Authorization": f"Bearer {token}", "anthropic-beta": "oauth-2025-04-20"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            data = json.load(r)
        w = data.get(WINDOW) or {}
        if w.get("utilization") is None:
            return None
        return RateReading(WINDOW, float(w["utilization"]), _epoch(w.get("resets_at")),
                           "allowed", "oauth")
    except Exception:
        return None


def probe_statusline(path: str, max_age: float) -> RateReading | None:
    p = Path(os.path.expanduser(path))
    try:
        if time.time() - p.stat().st_mtime > max_age:
            return None
        w = (json.loads(p.read_text()).get(WINDOW) or {})
        if w.get("used_percentage") is None:
            return None
        return RateReading(WINDOW, float(w["used_percentage"]), _epoch(w.get("resets_at")),
                           "allowed", "statusline_cache", at=p.stat().st_mtime)
    except Exception:
        return None


# ---------------------------------------------------------------- meter
class Meter:
    def __init__(self, cfg: dict, unit: str, share: float, window_tokens: float,
                 ledger: Path | None = None):
        b = cfg["budget"]
        # ledger: state/windows.json, {window_key: base_pct}. With per_window, the first run
        # to see a window records where it started, so queued tasks share ONE cap per window.
        self.ledger = ledger
        self.claude_bin = cfg.get("agent", {}).get("claude_bin") if "oauth" in b["probes"] else None
        self.unit, self.share = unit, share
        self.probes = list(b["probes"])
        self.ceiling = b.get("ceiling", 95)
        # per_window: `share` is a cap for EACH 5-hour window (wait for the reset, then
        # continue) instead of one total for the whole run.
        self.per_window = bool(b.get("per_window", False)) and unit == "window_pct"
        self.statusline = (b["statusline_cache"], b.get("statusline_max_age_sec", 900))
        self.weights = b["fallback"]["weights"]
        self.window_tokens = window_tokens
        self.cost_usd = 0.0
        self.tokens = 0.0                 # weighted tokens this run
        self.tokens_at_last_reading = 0.0
        self.readings: list[RateReading] = []
        self.segments: list[dict] = []    # one per 5-hour window seen: {resets_at, base, last}
        self.source = "none"
        self.rejected = False

    # ---- input
    def weigh(self, usage: dict) -> float:
        w = self.weights
        return (usage.get("input_tokens", 0) * w["input"]
                + usage.get("output_tokens", 0) * w["output"]
                + usage.get("cache_creation_input_tokens", 0) * w["cache_creation"]
                + usage.get("cache_read_input_tokens", 0) * w["cache_read"])

    def observe(self, res: CallResult) -> float:
        """Account for one finished call. Returns its weighted tokens."""
        t = self.weigh(res.usage)
        self.tokens += t
        self.cost_usd += res.cost_usd
        if "stream" in self.probes:
            for r in res.readings:
                if r.window == WINDOW:
                    self.rejected = self.rejected or r.status == "rejected"
                    if r.pct is not None:
                        self._add(r, first_call_tokens=t)
        return t

    def refresh(self):
        """Poll the out-of-band probes (cheap, no Claude call)."""
        for name in self.probes:
            r = None
            if name == "oauth":
                r = probe_oauth()
                if r is None and not getattr(self, "_warmed", False) and self.claude_bin:
                    # Learned 2026-12-13: the stored login token expires after a few idle hours
                    # and only a real Claude call refreshes it. One tiny call (<1% of a window)
                    # makes the real usage % readable again.
                    self._warmed = True
                    try:
                        env = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}
                        subprocess.run([self.claude_bin, "-p", "Reply: ok", "--model", "haiku",
                                        "--max-turns", "1", "--no-session-persistence"],
                                       input="", capture_output=True, text=True, timeout=120, env=env)
                    except Exception:
                        pass
                    r = probe_oauth()
            elif name == "statusline_cache":
                r = probe_statusline(*self.statusline)
            if r:
                self._add(r)
                return r
        return None

    def _add(self, r: RateReading, first_call_tokens: float = 0.0):
        key = round((r.resets_at or 0) / 600)  # resets_at jitters a little; bucket by 10 min
        seg = self.segments[-1] if self.segments else None
        if seg is None:
            # First real number this run. If it came from inside a call, that call was
            # already partly spent before we could look, so back out its estimated cost.
            base = r.pct - (self._tok_pct(first_call_tokens) if r.source == "stream" else 0)
            base = self._ledger_base(key, max(0.0, base))
            self.segments.append({"key": key, "base": base, "last": r.pct})
        elif seg["key"] != key and r.pct < seg["last"]:
            # The window reset during the run: the new window started from zero.
            self.segments.append({"key": key, "base": self._ledger_base(key, 0.0), "last": r.pct})
            self.rejected = False
        else:
            seg["last"] = max(seg["last"], r.pct)
        self.readings.append(r)
        self.source = r.source
        self.tokens_at_last_reading = self.tokens

    def _ledger_base(self, key, base: float) -> float:
        if self.per_window:
            # Learned 2026-12-13: Jeff means "never push the window above share%", counting
            # everyone's use (his own, this chat, the agent). So the base is always 0.
            return 0.0
        if not self.ledger:
            return base
        try:
            book = json.loads(self.ledger.read_text()) if self.ledger.exists() else {}
        except ValueError:
            book = {}
        k = str(key)
        if k not in book:
            book[k] = base
            self.ledger.parent.mkdir(parents=True, exist_ok=True)
            self.ledger.write_text(json.dumps(book))
        return min(float(book[k]), base) if base else float(book[k])

    def _tok_pct(self, tokens: float) -> float:
        return tokens / self.window_tokens * 100.0 if self.window_tokens else 0.0

    # ---- output
    def spent(self) -> float:
        """Budget used so far by this run, in self.unit."""
        if self.unit == "usd":
            return self.cost_usd
        if not self.segments:
            self.source = "tokens"
            return self._tok_pct(self.tokens)
        real = sum(s["last"] - s["base"] for s in self.segments)
        # Calls since the last real reading are not in `real` yet: estimate them.
        return real + self._tok_pct(self.tokens - self.tokens_at_last_reading)

    def window_now(self) -> float | None:
        """Absolute 5-hour window %, if known."""
        return self.segments[-1]["last"] if self.segments else None

    def resets_at(self) -> float | None:
        for r in reversed(self.readings):
            if r.resets_at:
                return r.resets_at
        return None

    def window_full(self) -> bool:
        w = self.window_now()
        return self.rejected or (w is not None and w >= self.ceiling)

    def spent_this_window(self) -> float:
        """Points used in the current 5-hour window since this run first saw it."""
        if not self.segments:
            return self.spent()
        s = self.segments[-1]
        return s["last"] - s["base"] + self._tok_pct(self.tokens - self.tokens_at_last_reading)

    def remaining(self) -> float:
        if self.per_window:
            return self.share - self.spent_this_window()
        return self.share - self.spent()

    def snapshot(self) -> dict:
        return {"unit": self.unit, "share": self.share, "spent": round(self.spent(), 3),
                "window_now": self.window_now(), "source": self.source,
                "per_window": self.per_window, "windows_seen": len(self.segments),
                "tokens_weighted": round(self.tokens), "cost_usd": round(self.cost_usd, 4)}
