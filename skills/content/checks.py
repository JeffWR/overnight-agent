"""Custom checks for the content skill.

Each function takes the workspace Path and returns (ok, message).
Reference them in skill.toml with type = "python".
"""
import re
from pathlib import Path


def hook_present(ws: Path):
    p = ws / "script.md"
    if not p.exists():
        return False, "script.md missing"
    text = p.read_text(errors="ignore")
    # Accept ## Hook heading or **Hook:** / **Hook** metadata line
    has_hook = bool(re.search(r'(?im)^#{1,3}\s*hook', text)) or \
               bool(re.search(r'(?i)\*\*hook', text))
    return has_hook, "hook section found" if has_hook else "no hook section in script.md"


def duration_fits_channel(ws: Path):
    p = ws / "script.md"
    if not p.exists():
        return False, "script.md missing"
    text = p.read_text(errors="ignore")

    ch_m = re.search(r'\*\*Channel:\*\*\s*(.+)', text, re.IGNORECASE)
    dur_m = re.search(r'\*\*Duration:\*\*\s*(.+)', text, re.IGNORECASE)

    if not ch_m:
        return True, "no **Channel:** line; duration check skipped"
    if not dur_m:
        return False, "no **Duration:** line in script.md"

    ch = ch_m.group(1).strip().lower()
    dur = dur_m.group(1).strip().lower()

    # YouTube Shorts must be detected before the generic "short" / "youtube" checks
    is_youtube_shorts = "youtube" in ch and "short" in ch
    is_short = not is_youtube_shorts and any(x in ch for x in ("tiktok", "reels", "instagram", "short"))
    is_youtube = "youtube" in ch and not is_youtube_shorts

    if is_youtube_shorts:
        sec_m = re.search(r'(\d+)\s*s', dur)
        if not sec_m:
            return False, f"duration '{dur}' has no seconds value for YouTube Shorts"
        secs = int(sec_m.group(1))
        ok = 15 <= secs <= 60
        return ok, f"{secs}s {'fits' if ok else 'outside'} YouTube Shorts range (15-60s)"

    if is_short:
        sec_m = re.search(r'(\d+)\s*s', dur)
        if not sec_m:
            return False, f"duration '{dur}' has no seconds value for TikTok/Reels"
        secs = int(sec_m.group(1))
        ok = 20 <= secs <= 45
        return ok, f"{secs}s {'fits' if ok else 'outside'} TikTok/Reels range (20-45s)"

    if is_youtube:
        min_m = re.search(r'(\d+)(?:[–\-](\d+))?\s*min', dur)
        if not min_m:
            return False, f"duration '{dur}' has no minutes value for YouTube"
        lo = int(min_m.group(1))
        hi = int(min_m.group(2)) if min_m.group(2) else lo
        ok = lo <= 10 and hi >= 6
        return ok, f"{lo}-{hi} min {'fits' if ok else 'outside'} YouTube range (6-10 min)"

    return True, f"channel '{ch}' is not TikTok/Reels/Instagram/YouTube; duration check skipped"
