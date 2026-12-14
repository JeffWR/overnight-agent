"""The agent loop: build -> check -> report -> compress, until done or out of budget.

Each Claude call starts with a fresh context. Memory lives in files in the run's
workspace, which Claude reads and writes:
  TASK.md      the goal (never changes)
  NOTES.md     working memory: findings, sources, next steps (compressed when large)
  PROGRESS.md  one line per pass, written by code (the cheap "report" step)
  review.json  the reviewer's last verdict
  <deliverable> the actual output, e.g. report.md
"""
from __future__ import annotations

import json
import re
import time
from datetime import datetime
from pathlib import Path

from . import skills as skills_mod
from .budget import Meter
from .claude import run_claude, usage_row
from .tuner import Tuner

ROOT = Path(__file__).resolve().parent.parent


class RunLog:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path

    def write(self, **rec):
        rec["at"] = datetime.now().isoformat(timespec="seconds")
        with self.path.open("a") as f:
            f.write(json.dumps(rec) + "\n")
        print(f"[{rec['at']}] {rec['kind']}: " + ", ".join(
            f"{k}={v}" for k, v in rec.items() if k not in ("at", "kind", "issues", "calls")), flush=True)


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:40] or "task"


def parse_review(text: str) -> dict:
    """The reviewer ends its answer with a JSON object. Take the last valid one."""
    dec = json.JSONDecoder()
    for i in reversed([m.start() for m in re.finditer(r"\{", text)]):
        try:
            d, _ = dec.raw_decode(text[i:])
        except json.JSONDecodeError:
            continue
        if isinstance(d, dict) and "score" in d:
            try:
                return {"score": float(d["score"]), "done": bool(d.get("done", False)),
                        "issues": [str(x) for x in d.get("issues", [])][:8],
                        "next_step": str(d.get("next_step", ""))}
            except (TypeError, ValueError):
                break
    return {"score": 0.0, "done": False, "issues": ["reviewer output was not valid JSON"],
            "next_step": "", "parse_error": True}


def _scope(skill, task: str):
    """Which lessons apply to this task (skill.toml lessons_scope, e.g. the REPO line)."""
    pat = skill.spec.get("lessons_scope")
    if not pat:
        return None
    m = re.search(pat, task, re.M)
    return m.group(1) if m else "-"


def call_role(skill, role, meter, cfg, ws, tuner=None, model=None, **ctx):
    spec = skill.role(role)
    ctx.update(skill.hook("context", ws, default={}) or {})   # skill-computed prompt parts
    model = model or (tuner.pick_model(skill, role) if tuner else spec.get("models", ["sonnet"])[0])
    res = run_claude(skill.prompt(role, **ctx), cwd=str(ws), model=model, cfg=cfg,
                     max_turns=spec.get("max_turns", 10),
                     allowed_tools=spec.get("allowed_tools"),
                     disallowed_tools=spec.get("disallowed_tools"),
                     max_usd=spec.get("max_usd") if cfg["budget"]["unit"] == "usd" else None)
    before, blind = meter.spent(), not meter.segments
    tokens = meter.observe(res)
    meter.refresh()          # real reading right after the call, so its cost is measured, not guessed
    if blind and meter.segments and meter.per_window:
        # Learned 2026-12-14: with no reading before this call, the first reading is the whole
        # window (everyone's use), not this call's cost. Charge the call its token estimate.
        return res, meter._tok_pct(tokens), tokens
    return res, max(0.0, meter.spent() - before), tokens


def run(task: str, skill_name: str, cfg: dict, share: float | None = None,
        unit: str | None = None, max_hours: float | None = None, root: Path = ROOT,
        rules: str = "") -> dict:
    a, b = cfg["agent"], cfg["budget"]
    unit = unit or b["unit"]
    share = float(share if share is not None else b["share"])
    deadline = time.time() + 3600 * float(max_hours or a["max_hours"])

    skill = skills_mod.load(skill_name, root / "skills")
    tuner = Tuner(cfg, root)
    for c in tuner.update():                       # learn from every previous run first
        print("tuner:", c)
    reserve = tuner.get(skill.name, "reserve", b["reserve"])
    pass_cost = tuner.get(skill.name, "pass_cost", 0.0)
    compress_every = tuner.get(skill.name, "compress_every", skill.role("compress").get("every", 3))
    notes_limit = skill.role("compress").get("notes_max_chars", 6000)

    run_id = datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + _slug(task)
    ws = root / a["workspace_dir"] / run_id
    ws.mkdir(parents=True)
    (ws / "TASK.md").write_text(f"# Task\n\n{task}\n")
    (ws / "NOTES.md").write_text("# Notes\n\n")
    (ws / "PROGRESS.md").write_text("# Progress\n\n")
    log = RunLog(root / a["runs_dir"] / run_id / "log.jsonl")

    meter = Meter(cfg, unit, share, tuner.window_tokens(),
                  ledger=root / a["state_dir"] / "windows.json")
    meter.refresh()                                 # baseline reading before any spend
    log.write(kind="start", run_id=run_id, skill=skill.name, task=task, unit=unit, share=share,
              reserve=reserve, pass_cost_est=pass_cost, window_at_start=meter.window_now(),
              probe=meter.source)

    review = {"score": 0.0, "done": False, "issues": [], "next_step": "Start."}
    best, stall, errors, stop = 0.0, 0, 0, "max_passes"
    comp_cost = tuner.get(skill.name, "compress_cost", 0.0)
    ctx = dict(task=task, pass_no=0, deliverable=skill.spec.get("deliverable", ""), notes="",
               progress="", review="", lessons=tuner.lessons(skill.name, _scope(skill, task)),
               checks="[]",
               rules=rules)
    # PREPARE: work a skill can do in code (clone, install, map the repo) costs no tokens
    if hasattr(skill.module(), "prepare"):
        t0 = time.time()
        note = skill.hook("prepare", ws, task, default="prepare failed: the build step does setup")
        log.write(kind="prepare", note=str(note)[:300], sec=round(time.time() - t0))
    passes = 0
    for n in range(1, a["max_passes"] + 1):
        meter.refresh()
        if time.time() > deadline:
            stop = "deadline"; break
        upcoming = pass_cost + (comp_cost if n % compress_every == 0 else 0)
        if meter.remaining() - reserve < upcoming:
            reset = meter.resets_at()
            # Learned 2026-12-14: a 1.5-hour task limit made every task stop instead of waiting
            # for the reset, so 7 of 8 features never started. Wait if the reset is within 5.5 h.
            if meter.per_window and b.get("wait_for_reset") and reset and reset - time.time() < 5.5 * 3600:
                # This window's share is used up; the next window brings a fresh share.
                log.write(kind="wait", reason="window_share_used",
                          spent_this_window=round(meter.spent_this_window(), 2),
                          until=datetime.fromtimestamp(reset).isoformat(timespec="minutes"))
                slept = max(0, reset - time.time()) + 120
                time.sleep(slept)
                deadline += slept          # waiting for a reset doesn't use up the task's hours
                meter.refresh()
                continue
            stop = "budget"; break
        if unit == "window_pct" and meter.window_full():
            reset = meter.resets_at()
            if b.get("wait_for_reset") and reset and reset - time.time() < 5.5 * 3600:
                log.write(kind="wait", until=datetime.fromtimestamp(reset).isoformat(timespec="minutes"))
                slept = max(0, reset - time.time()) + 60
                time.sleep(slept)
                deadline += slept
                meter.rejected = False
                continue
            stop = "window_full"; break

        real_before = meter.window_now()
        checks = skill.run_checks(ws)
        ctx.update(pass_no=n, notes=(ws / "NOTES.md").read_text(),
                   progress=(ws / "PROGRESS.md").read_text(),
                   review=json.dumps(review, indent=1), checks=json.dumps(checks))

        # BUILD: do the next step of the work
        build, c_build, tok_build = call_role(skill, "build", meter, cfg, ws, tuner, **ctx)
        # CHECK: free code checks, then a paid reviewer with a fresh pair of eyes
        checks = skill.run_checks(ws)
        ctx.update(checks=json.dumps(checks), notes=(ws / "NOTES.md").read_text())
        checks_ok = all(c["ok"] for c in checks)
        if not checks_ok and skill.role("check").get("skip_if_checks_fail"):
            # Free checks already say it isn't done: don't pay a reviewer to say so too.
            chk, c_check, tok_check = None, 0.0, 0.0
            failing = [f"{c['check']}: {c['msg']}" for c in checks if not c["ok"]]
            review = {"score": review["score"], "done": False, "issues": failing,
                      "next_step": "Fix the failing automatic checks: " + "; ".join(failing)}
        else:
            chk, c_check, tok_check = call_role(skill, "check", meter, cfg, ws, **ctx)
            review = parse_review(chk.text)
        if build.error == "max_turns":
            review["issues"] = ["last build hit its turn limit: commit and push smaller slices, "
                                "and keep command output short"] + review["issues"]
        (ws / "review.json").write_text(json.dumps(review, indent=1))

        # REPORT: code, not Claude. One line per pass.
        gain = review["score"] - best
        notes_chars = len((ws / "NOTES.md").read_text())
        with (ws / "PROGRESS.md").open("a") as f:
            f.write(f"- pass {n}: score {review['score']:.1f} ({gain:+.1f}), checks "
                    f"{'ok' if checks_ok else 'failing'}, next: {review['next_step']}\n")

        # COMPRESS: keep working memory small so every fresh call stays cheap
        comp, c_comp, tok_comp = None, 0.0, 0.0
        if n % compress_every == 0 or notes_chars > notes_limit:
            comp, c_comp, tok_comp = call_role(skill, "compress", meter, cfg, ws, **ctx)
            comp_cost = c_comp

        calls = {"build": usage_row(build)}
        if chk is not None:
            calls["check"] = usage_row(chk)
        if comp is not None:
            calls["compress"] = usage_row(comp)
        cost = c_build + c_check + c_comp
        real_after = meter.window_now()
        log.write(kind="pass", skill=skill.name, n=n, model=build.model, score=review["score"],
                  gain=round(gain, 2), done=review["done"], checks_ok=checks_ok,
                  cost=round(cost, 3), spent=round(meter.spent(), 3), tokens=round(tok_build + tok_check + tok_comp),
                  work_cost=round(c_build + c_check, 3), compress_cost=round(c_comp, 3) or None,
                  real_delta=(round(real_after - real_before, 3)
                              if real_before is not None and real_after is not None
                              and meter.source in ("stream", "oauth", "statusline_cache")
                              and real_after >= real_before else None),
                  notes_chars=notes_chars, notes_limit=notes_limit, probe=meter.source,
                  build_ok=build.ok, error=build.error or (chk.error if chk else None) or None, issues=review["issues"],
                  calls=calls)
        passes += 1
        work = c_build + c_check            # smoothed estimate of the next pass (compress apart)
        pass_cost = 0.5 * pass_cost + 0.5 * work if pass_cost else work

        errors = 0 if build.ok else errors + 1
        if errors >= 2:
            stop = "errors"; break
        if review["done"] and checks_ok and review["score"] >= skill.spec.get("done_score", 8):
            stop = "done"; break
        if review["score"] > best:
            best, stall = review["score"], 0
        else:
            stall += 1
            if stall >= a["stall_passes"]:
                stop = "stalled"; break

    # FINAL: always leave a readable summary and lessons for next time (skipped when no pass
    # ran: there is nothing to summarise, and the call would only spend budget). A skill can
    # write it in code (final_in_code hook) when the run finished cleanly.
    if passes:
        ctx.update(stop_reason=stop, review=json.dumps(review, indent=1),
                   notes=(ws / "NOTES.md").read_text(), progress=(ws / "PROGRESS.md").read_text())
        if skill.hook("final_in_code", ws, stop, review, default=False):
            # Clean finish: the skill wrote the report from its own files, no Claude call.
            log.write(kind="final", skill=skill.name, stop=stop, cost=0.0, lessons=0, in_code=True)
        else:
            fin, c_fin, _ = call_role(skill, "final", meter, cfg, ws, **ctx)
            # Only the final step's LESSON lines are kept: reviewer issues are about one
            # feature and were noise in every other build prompt.
            lessons = re.findall(r"^LESSON:\s*(.+)$", fin.text, re.M)
            tuner.add_lessons(skill.name, lessons, _scope(skill, task))
            log.write(kind="final", skill=skill.name, stop=stop, cost=round(c_fin, 3),
                      lessons=len(lessons), calls={"final": usage_row(fin)})

    summary = {"run_id": run_id, "workspace": str(ws), "stop": stop, "score": review["score"],
               "passes": passes,
               **meter.snapshot()}
    (root / a["runs_dir"] / run_id / "summary.json").write_text(json.dumps(summary, indent=2))
    for c in tuner.update():
        print("tuner:", c)
    return summary
