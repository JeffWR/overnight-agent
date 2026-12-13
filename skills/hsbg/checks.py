"""Free checks for the hsbg skill."""
from pathlib import Path


def has_sections(ws: Path):
    p = ws / "report.md"
    if not p.exists():
        return False, "report.md missing"
    t = p.read_text(errors="ignore").lower()
    missing = [h for h in ("summary", "assumptions", "sources") if f"# {h}" not in t and f"## {h}" not in t]
    return not missing, "missing sections: " + ", ".join(missing) if missing else "sections ok"
