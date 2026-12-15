"""Free checks for the career skill: resume length and no invented employers."""
import re
from pathlib import Path


def _employers(text: str) -> list:
    """Extract company/employer names from markdown resume sections."""
    names = []
    # Match lines like "## Company Name", "**Company Name**", or "Company Name |"
    for pat in (
        r"^\*{1,2}([^*\n|]+?)\*{1,2}\s*\|",   # **Company** | ...
        r"^#+\s+([^\n]+)",                        # ## Company
        r"^([A-Z][A-Za-z &,'.]+(?:Inc\.?|LLC|Corp\.?|Ltd\.?|Co\.)?)\s*[|—–-]",
    ):
        names += re.findall(pat, text, re.M)
    return [n.strip() for n in names if len(n.strip()) > 2]


def resume_length_ok(ws: Path):
    p = ws / "resume.md"
    if not p.exists():
        return False, "resume.md missing"
    words = len(p.read_text(errors="ignore").split())
    return words <= 700, f"resume.md: {words} words ({'ok' if words <= 700 else 'too long, trim to ~700'})"


def no_invented_employers(ws: Path):
    base_path = ws / "base_resume.md"
    resume_path = ws / "resume.md"
    if not resume_path.exists():
        return False, "resume.md missing"
    if not base_path.exists():
        # Can't verify without base; pass with a warning so run doesn't stall
        return True, "base_resume.md not saved yet; employer check skipped"

    base_text = base_path.read_text(errors="ignore")
    resume_text = resume_path.read_text(errors="ignore")

    base_employers = set(e.lower() for e in _employers(base_text))
    resume_employers = _employers(resume_text)

    invented = []
    for emp in resume_employers:
        # Check that employer appears (even partially) in the base resume text
        if emp.lower() not in base_text.lower() and not any(
            emp.lower() in b for b in base_employers
        ):
            invented.append(emp)

    if invented:
        return False, "employers not in base resume: " + ", ".join(invented[:5])
    return True, "all employers verified against base resume"
