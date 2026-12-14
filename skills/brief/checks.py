"""Programmatic checks for the brief skill."""
from pathlib import Path


def has_sections(ws: Path) -> tuple[bool, str]:
    """brief.md must contain all four required sections."""
    brief = ws / "brief.md"
    if not brief.exists():
        return False, "brief.md not found"
    text = brief.read_text().lower()
    required = ["schedule", "training", "priorit", "overnight"]
    missing = [r for r in required if r not in text]
    if missing:
        return False, f"missing sections: {missing}"
    return True, "all four sections present"
