"""Skills are plug-ins: a folder under skills/ with skill.toml + prompt files.

Adding a capability = adding a folder. No code in core/ names a specific skill.

skills/<name>/
  skill.toml      roles, models, checks, deliverable
  *.md            prompt templates with {{placeholders}}
  checks.py       optional: custom free code checks (def name(workspace: Path) -> (bool, str))
"""
from __future__ import annotations

import importlib.util
import re
from . import tomlcompat as tomllib
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


@dataclass
class Skill:
    name: str
    dir: Path
    spec: dict

    @property
    def roles(self) -> dict:
        return self.spec.get("roles", {})

    def role(self, name: str) -> dict:
        return self.roles.get(name, {})

    def prompt(self, role: str, **ctx) -> str:
        text = (self.dir / self.role(role)["prompt"]).read_text()
        if ctx.get("rules") and "{{rules}}" not in text:
            # Standing orders from the CEO (ProjectHub HQ) apply to every role of every skill.
            text += "\n\n## Standing orders from Jeff (follow these)\n{{rules}}\n"
        return re.sub(r"\{\{(\w+)\}\}", lambda m: str(ctx.get(m.group(1), "")), text)

    def run_checks(self, ws: Path) -> list[dict]:
        """Free, deterministic checks. Run before the (paid) reviewer sees the work."""
        out = []
        for c in self.spec.get("checks", []):
            ok, msg = _CHECKS[c["type"]](self, ws, c)
            out.append({"check": c.get("label", c["type"]), "ok": ok, "msg": msg})
        return out


def _read(ws: Path, c: dict) -> str | None:
    p = ws / c["path"]
    return p.read_text(errors="ignore") if p.exists() else None


def _file_exists(skill, ws, c):
    ok = (ws / c["path"]).exists()
    return ok, f"{c['path']} {'exists' if ok else 'missing'}"


def _min_words(skill, ws, c):
    t = _read(ws, c) or ""
    n = len(t.split())
    return n >= c["value"], f"{c['path']}: {n} words (min {c['value']})"


def _regex_count(skill, ws, c):
    t = _read(ws, c) or ""
    n = len(re.findall(c["pattern"], t))
    return n >= c["min"], f"{c.get('label', c['pattern'])}: {n} (min {c['min']})"


def _python(skill, ws, c):
    spec = importlib.util.spec_from_file_location(f"{skill.name}_checks", skill.dir / "checks.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return getattr(mod, c["func"])(ws)


_CHECKS = {"file_exists": _file_exists, "min_words": _min_words,
           "regex_count": _regex_count, "python": _python}


def load(name: str, skills_dir: Path | None = None) -> Skill:
    d = (skills_dir or ROOT / "skills") / name
    if not (d / "skill.toml").exists():
        raise SystemExit(f"No skill '{name}'. Available: {', '.join(available(skills_dir))}")
    return Skill(name, d, tomllib.loads((d / "skill.toml").read_text()))


def available(skills_dir: Path | None = None) -> list[str]:
    d = skills_dir or ROOT / "skills"
    return sorted(p.parent.name for p in d.glob("*/skill.toml"))
