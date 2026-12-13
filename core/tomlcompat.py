"""TOML loading that works on the Python macOS ships (3.9).

Uses the standard library's tomllib on 3.11+. On older Pythons it falls back to `tomli`
if installed, else to a small built-in parser that covers what this repo's config and
skill files use: [tables], [[arrays of tables]], dotted table names, strings, numbers,
booleans, arrays (multi-line too), inline tables and comments.
"""
from __future__ import annotations

import json
import re

try:  # Python 3.11+
    import tomllib as _lib  # type: ignore
except ModuleNotFoundError:  # pragma: no cover - depends on interpreter
    try:
        import tomli as _lib  # type: ignore
    except ModuleNotFoundError:
        _lib = None


def loads(text: str) -> dict:
    if _lib is not None:
        return _lib.loads(text)
    return _mini_loads(text)


# ---------------------------------------------------------------- mini parser
def _strip_comment(line: str) -> str:
    out, q = [], None
    for ch in line:
        if q:
            out.append(ch)
            if ch == q:
                q = None
        elif ch in "\"'":
            q = ch
            out.append(ch)
        elif ch == "#":
            break
        else:
            out.append(ch)
    return "".join(out).strip()


def _balanced(s: str) -> bool:
    depth, q = 0, None
    for ch in s:
        if q:
            if ch == q:
                q = None
        elif ch in "\"'":
            q = ch
        elif ch in "[{":
            depth += 1
        elif ch in "]}":
            depth -= 1
    return depth <= 0


def _split_top(s: str, sep: str = ",") -> list:
    parts, cur, depth, q = [], [], 0, None
    for ch in s:
        if q:
            cur.append(ch)
            if ch == q:
                q = None
            continue
        if ch in "\"'":
            q = ch
        elif ch in "[{":
            depth += 1
        elif ch in "]}":
            depth -= 1
        elif ch == sep and depth == 0:
            parts.append("".join(cur).strip())
            cur = []
            continue
        cur.append(ch)
    if "".join(cur).strip():
        parts.append("".join(cur).strip())
    return parts


def _value(s: str):
    s = s.strip()
    if s.startswith('"'):
        return json.loads(s)
    if s.startswith("'"):
        return s[1:-1]
    if s in ("true", "false"):
        return s == "true"
    if s.startswith("["):
        return [_value(p) for p in _split_top(s[1:-1])]
    if s.startswith("{"):
        out = {}
        for p in _split_top(s[1:-1]):
            k, v = p.split("=", 1)
            out[_key(k)] = _value(v)
        return out
    num = s.replace("_", "")
    if re.fullmatch(r"[+-]?\d+", num):
        return int(num)
    return float(num)


def _key(k: str) -> str:
    k = k.strip()
    return k[1:-1] if k[:1] in "\"'" else k


def _mini_loads(text: str) -> dict:
    root: dict = {}
    cur = root
    buf = ""
    for raw in text.splitlines():
        line = _strip_comment(raw)
        if buf:
            buf += " " + line
            if not _balanced(buf):
                continue
            line, buf = buf, ""
        if not line:
            continue
        if line.startswith("[["):
            path = [_key(p) for p in line[2:-2].split(".")]
            d = root
            for p in path[:-1]:
                d = d.setdefault(p, {})
            cur = {}
            d.setdefault(path[-1], []).append(cur)
            continue
        if line.startswith("["):
            d = root
            for p in (_key(p) for p in line[1:-1].split(".")):
                d = d.setdefault(p, {})
            cur = d
            continue
        if "=" in line and not _balanced(line):
            buf = line
            continue
        k, v = line.split("=", 1)
        cur[_key(k)] = _value(v)
    return root
