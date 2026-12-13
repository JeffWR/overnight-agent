#!/usr/bin/env python3
"""A stand-in for `claude -p --output-format stream-json`, for offline tests.

Behaviour is driven by env vars so tests can simulate any situation:
  FAKE_STATE   json file holding the simulated 5-hour window {pct, resets_at}
  FAKE_STEP    % of the window each call uses (default 2)
  FAKE_WORDS   words the build step adds to the deliverable per pass (default 300)
  FAKE_SLEEP   seconds each call takes (default 0)
  FAKE_STREAM  "1" to emit rate_limit_event lines with utilization (default 1)
"""
import json
import os
import re
import sys
import time
from pathlib import Path

args = sys.argv[1:]
model = args[args.index("--model") + 1] if "--model" in args else "sonnet"
prompt = sys.stdin.read()
state_p = Path(os.environ["FAKE_STATE"])
state = json.loads(state_p.read_text()) if state_p.exists() else {"pct": 10.0, "resets_at": time.time() + 3 * 3600}
step = float(os.environ.get("FAKE_STEP", 2))
words = int(os.environ.get("FAKE_WORDS", 300))
role = re.search(r"You are the (\w+) step", prompt).group(1).lower()
cwd = Path.cwd()
deliverable = "report.md" if "report.md" in prompt else "output.md"
text = ""

if role == "build":
    p = cwd / deliverable
    body = p.read_text() if p.exists() else "## Summary\nfindings\n\n## Body\n"
    body = body.replace("\n## Sources\n", "\n")
    body += " ".join(["word"] * words) + "\n"
    body += "\n## Sources\n" + "\n".join(f"- https://example.com/{i}" for i in range(6)) + "\n"
    p.write_text(body)
    with (cwd / "NOTES.md").open("a") as f:
        f.write("- finding " + "x" * 200 + "\n")
    text = "Added a section."
elif role == "check":
    p = cwd / deliverable
    n = len(p.read_text().split()) if p.exists() else 0
    score = min(10, round(n / 120, 1))
    text = "Looks okay.\n" + json.dumps({"score": score, "done": score >= 8,
                                          "issues": ["needs more depth"] if score < 8 else [],
                                          "next_step": "add depth"})
elif role == "compress":
    (cwd / "NOTES.md").write_text("# Notes\n- compressed\n")
    text = "compressed"
elif role == "final":
    (cwd / "MORNING.md").write_text("# Morning\nDone.\n")
    text = "Summary written.\nLESSON: Search primary sources first.\nLESSON: Cite every number."

time.sleep(float(os.environ.get("FAKE_SLEEP", 0)))
state["pct"] += step
state_p.write_text(json.dumps(state))
out = [{"type": "system", "subtype": "init", "model": model}]
if os.environ.get("FAKE_STREAM", "1") == "1":
    out.append({"type": "rate_limit_event", "rate_limit_info": {
        "status": "allowed", "resetsAt": int(state["resets_at"] * 1000),
        "utilization": state["pct"] / 100, "rateLimitType": "five_hour"}})
out.append({"type": "result", "subtype": "success", "is_error": False, "result": text,
            "num_turns": 1, "total_cost_usd": 0.01,
            "usage": {"input_tokens": 300, "output_tokens": 400,
                      "cache_creation_input_tokens": 0, "cache_read_input_tokens": 1000}})
print("\n".join(json.dumps(o) for o in out))
