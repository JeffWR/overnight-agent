"""Skills are plug-ins: a folder under skills/ with skill.toml + prompt files.

Adding a capability = adding a folder. No code in core/ names a specific skill.

skills/<name>/
  skill.toml      roles, models, checks, deliverable
  *.md            prompt templates with {{placeholders}}
  checks.py       optional: custom free code checks (def name(workspace: Path) -> (bool, str)),
                  and optional hooks that let a skill do work in code instead of paying Claude:
                    prepare(ws, task) -> str     before pass 1 (clone, install, map the repo)
                    context(ws) -> dict          extra {{placeholders}} for every prompt
                    final_in_code(ws, stop, review) -> bool
                                                 write the final report itself; True = no Claude call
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

    def module(self):
        """The skill's checks.py as a module (loaded once), or None."""
        if not hasattr(self, "_mod"):
            self._mod = None
            f = self.dir / "checks.py"
            if f.exists():
                spec = importlib.util.spec_from_file_location(f"{self.name}_checks", f)
                self._mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(self._mod)
        return self._mod

    def hook(self, name: str, *args, default=None):
        """Call an optional hook from checks.py. A missing or failing hook returns `default`,
        so a broken hook only costs the savings, never the run."""
        fn = getattr(self.module(), name, None)
        if fn is None:
            return default
        try:
            return fn(*args)
        except Exception as e:      # noqa: BLE001 - hooks are best-effort by design
            print(f"hook {self.name}.{name} failed: {e}", flush=True)
            return default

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
    return getattr(skill.module(), c["func"])(ws)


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
