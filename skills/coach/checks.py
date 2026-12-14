"""Free checks for the coach skill (run before the paid reviewer)."""
from __future__ import annotations
from pathlib import Path


def has_sections(ws: Path) -> tuple:
    """plan.md must have Overview, Weekly sessions, and Rationale headings."""
    p = ws / "plan.md"
    if not p.exists():
        return False, "plan.md missing"
    text = p.read_text(errors="ignore").lower()
    missing = [h for h in ("overview", "weekly sessions", "rationale") if h not in text]
    if missing:
        return False, f"plan.md missing sections: {', '.join(missing)}"
    return True, "plan.md has overview + weekly sessions + rationale"


def has_all_days(ws: Path) -> tuple:
    """plan.md must mention every day of the week."""
    p = ws / "plan.md"
    if not p.exists():
        return False, "plan.md missing"
    text = p.read_text(errors="ignore").lower()
    days = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
    missing = [d for d in days if d not in text]
    if missing:
        return False, f"plan.md missing days: {', '.join(missing)}"
    return True, "all 7 days present"
