"""Programmatic checks for the review skill."""
from pathlib import Path


def has_sections(ws: Path) -> tuple[bool, str]:
    """review.md must contain all four required sections."""
    review = ws / "review.md"
    if not review.exists():
        return False, "review.md not found"
    text = review.read_text().lower()
    required = ["what got done", "breakdown", "wasted", "change"]
    missing = [r for r in required if r not in text]
    if missing:
        return False, f"missing sections: {missing}"
    return True, "all required sections present"
