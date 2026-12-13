#!/usr/bin/env bash
# Optional usage probe. Claude Code passes JSON to your status line on stdin, including
# rate_limits.five_hour.used_percentage (Pro/Max only, after the first response).
# This script caches that block so the agent can read your real % before a run starts.
#
# Install: in ~/.claude/settings.json
#   "statusLine": { "type": "command", "command": "/path/to/overnight-agent/tools/statusline.sh" }
input=$(cat)
cache="${HOME}/.cache/overnight-agent/rate_limits.json"
mkdir -p "$(dirname "$cache")"
rl=$(printf '%s' "$input" | python3 -c 'import sys,json; d=json.load(sys.stdin); r=d.get("rate_limits"); print(json.dumps(r) if r else "")' 2>/dev/null)
[ -n "$rl" ] && printf '%s' "$rl" > "$cache"
pct=$(printf '%s' "$input" | python3 -c 'import sys,json; d=json.load(sys.stdin); v=(d.get("rate_limits") or {}).get("five_hour",{}).get("used_percentage"); print("" if v is None else f"{v:.0f}%")' 2>/dev/null)
model=$(printf '%s' "$input" | python3 -c 'import sys,json; print(json.load(sys.stdin).get("model",{}).get("display_name",""))' 2>/dev/null)
echo "${model}${pct:+ · 5h ${pct}}"
