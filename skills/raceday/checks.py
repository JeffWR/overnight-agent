"""Free checks for the raceday skill."""
import re
from pathlib import Path

_LEGS = ("swim", "t1", "bike", "t2", "run")

# Pacing/performance targets for swim, bike, run
_TARGET_PATTERN = re.compile(
    r'(?:pace|power|np|hr|bpm|w/kg|watt|min/km|/100m|intensity factor|if\s+0\.\d)',
    re.IGNORECASE,
)

# Transitions (T1/T2) are allowed to have a time target instead of pace/power
_TIME_TARGET_PATTERN = re.compile(r'\btarget\s+time\b|\d+\s*(?:min|s\b|sec)', re.IGNORECASE)


def every_leg_has_target(ws: Path):
    p = ws / "raceday.md"
    if not p.exists():
        return False, "raceday.md missing"
    text = p.read_text(errors="ignore")
    # Split into sections by ## heading
    sections = {}
    current = None
    for line in text.splitlines():
        m = re.match(r'^#{1,3}\s+(.*)', line)
        if m:
            current = m.group(1).lower()
            sections[current] = []
        elif current is not None:
            sections[current].append(line)
    missing = []
    for leg in _LEGS:
        # Find the section whose heading contains the leg name
        body = next(
            ("\n".join(lines) for heading, lines in sections.items() if leg in heading),
            None,
        )
        if body is None:
            missing.append(f"{leg} section missing")
        else:
            is_transition = leg in ("t1", "t2")
            pattern = _TIME_TARGET_PATTERN if is_transition else _TARGET_PATTERN
            if not pattern.search(body):
                label = "time target" if is_transition else "pacing target"
                missing.append(f"{leg} has no {label}")
    if missing:
        return False, "; ".join(missing)
    return True, "all legs have pacing targets"


def carbs_in_range(ws: Path):
    p = ws / "raceday.md"
    if not p.exists():
        return False, "raceday.md missing"
    text = p.read_text(errors="ignore")
    # Match "NNN g/h" or "NNN-NNN g/h" but NOT "mg/h" (sodium).
    # We skip a match where the character immediately before the digit is 'm'.
    out_of_range = []
    seen = []
    for m in re.finditer(r'(\d+)\s*(?:[-–]\s*(\d+)\s*)?g/h', text, re.IGNORECASE):
        start = m.start()
        # Reject if preceded by 'm' (i.e. this is "mg/h")
        if start > 0 and text[start - 1].lower() == 'm':
            continue
        lo = int(m.group(1))
        hi = int(m.group(2)) if m.group(2) else lo
        seen.append((lo, hi))
        if lo < 60 or hi > 120:
            out_of_range.append(f"{m.group(0).strip()}")
    if not seen:
        return False, "no carb targets (g/h) found in raceday.md"
    if out_of_range:
        return False, "carb targets outside 60-120 g/h: " + ", ".join(out_of_range)
    return True, f"all {len(seen)} carb targets within 60-120 g/h"
