"""Run one headless Claude Code call and parse what it reports.

This is the only file that knows how to talk to Claude. Swap it out (for the raw
API, another CLI, a mock) and nothing else changes.
"""
from __future__ import annotations

import json
import os
import subprocess
import time
from dataclasses import dataclass, field


@dataclass
class RateReading:
    """One real measurement of a usage window, normalised to 0-100."""
    window: str            # "five_hour", "seven_day", ...
    pct: float | None      # 0-100, or None if the event carried no number
    resets_at: float | None  # unix seconds
    status: str            # "allowed", "allowed_warning", "rejected", ...
    source: str            # which probe produced it
    at: float = field(default_factory=time.time)


@dataclass
class CallResult:
    ok: bool
    text: str
    model: str
    cost_usd: float = 0.0
    usage: dict = field(default_factory=dict)
    turns: int = 0
    seconds: float = 0.0
    readings: list[RateReading] = field(default_factory=list)
    error: str = ""


def _epoch(v):
    if v is None:
        return None
    if isinstance(v, str):
        try:
            from datetime import datetime
            return datetime.fromisoformat(v.replace("Z", "+00:00")).timestamp()
        except ValueError:
            return None
    v = float(v)
    return v / 1000 if v > 1e11 else v  # milliseconds -> seconds


def parse_stream(lines, model: str) -> CallResult:
    """Parse `claude -p --output-format stream-json` output line by line."""
    res = CallResult(ok=False, text="", model=model)
    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        kind = ev.get("type")
        if kind == "rate_limit_event":
            info = ev.get("rate_limit_info") or {}
            util = info.get("utilization")
            res.readings.append(RateReading(
                window=info.get("rateLimitType") or "five_hour",
                pct=None if util is None else float(util) * 100.0,  # stream reports 0-1
                resets_at=_epoch(info.get("resetsAt")),
                status=info.get("status", ""),
                source="stream",
            ))
        elif kind == "result":
            res.ok = not ev.get("is_error", False) and ev.get("subtype", "success") == "success"
            res.text = ev.get("result") or ""
            res.cost_usd = float(ev.get("total_cost_usd") or 0)
            res.usage = ev.get("usage") or {}
            res.turns = int(ev.get("num_turns") or 0)
            if not res.ok:
                res.error = ev.get("terminal_reason") or ev.get("subtype") or "error"
    return res


def run_claude(prompt: str, *, cwd: str, model: str, cfg: dict, max_turns: int = 10,
               allowed_tools=None, disallowed_tools=None, system_append: str | None = None,
               max_usd: float | None = None) -> CallResult:
    """Run Claude Code headless, permissions skipped, inside `cwd` (the sandbox)."""
    agent = cfg["agent"]
    cmd = [agent["claude_bin"], "-p",
           "--output-format", "stream-json", "--verbose",
           "--model", model,
           "--max-turns", str(max_turns),
           "--dangerously-skip-permissions",
           "--no-session-persistence"]          # fresh context every call
    if allowed_tools:
        cmd += ["--allowedTools", *allowed_tools]
    if disallowed_tools:
        cmd += ["--disallowedTools", *disallowed_tools]
    if system_append:
        cmd += ["--append-system-prompt", system_append]
    if max_usd:
        cmd += ["--max-budget-usd", str(max_usd)]

    env = dict(os.environ)
    if agent.get("auth", "subscription") == "subscription":
        env.pop("ANTHROPIC_API_KEY", None)  # otherwise Claude Code bills the API, not your plan

    t0 = time.time()
    try:
        proc = subprocess.run(cmd, input=prompt, cwd=cwd, env=env, capture_output=True,
                              text=True, timeout=agent.get("call_timeout_sec", 1800))
    except subprocess.TimeoutExpired:
        return CallResult(ok=False, text="", model=model, seconds=time.time() - t0, error="timeout")
    except FileNotFoundError:
        return CallResult(ok=False, text="", model=model, error=f"claude not found: {cmd[0]}")
    res = parse_stream(proc.stdout.splitlines(), model)
    res.seconds = time.time() - t0
    if not res.ok and not res.error:
        res.error = (proc.stderr or "no result event")[-500:]
    return res
