"""Offline tests for the morning brief: ICS parsing, Strava inputs, hub post_brief.

No network calls, no Claude calls. The ICS fixture and activities fixture live in
tests/fixtures/brief/.
"""
import datetime
import json
import threading
import sys
import tempfile
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "brief"
sys.path.insert(0, str(ROOT))

from tools.brief_inputs import (  # noqa: E402
    parse_ics, load_recent_activities, summarise_activity, gather,
    hub_context, recent_run_summaries,
)
from core import hub as hub_mod  # noqa: E402


TODAY = datetime.date(2026, 12, 14)   # Monday


# ------------------------------------------------------------------ ICS parsing

class TestICSParsing(unittest.TestCase):
    def setUp(self):
        self.ics = (FIXTURES / "sample.ics").read_text()

    def test_one_time_events_today(self):
        events = parse_ics(self.ics, TODAY)
        summaries = {e["summary"] for e in events}
        self.assertIn("Morning standup", summaries)
        self.assertIn("1:1 with product", summaries)

    def test_allday_event_spanning_today(self):
        events = parse_ics(self.ics, TODAY)
        summaries = {e["summary"] for e in events}
        self.assertIn("All-day conf", summaries)

    def test_weekly_rrule_hits_weekday(self):
        # "Daily swim training" repeats MO-FR; 2026-12-14 is Monday → should appear
        events = parse_ics(self.ics, TODAY)
        summaries = {e["summary"] for e in events}
        self.assertIn("Daily swim training", summaries)

    def test_weekly_rrule_on_monday_hits_monday(self):
        # "Weekly Monday meeting" repeats every MO; 2026-12-14 is Monday → should appear
        events = parse_ics(self.ics, TODAY)
        summaries = {e["summary"] for e in events}
        self.assertIn("Weekly Monday meeting", summaries)

    def test_tomorrow_event_not_included(self):
        events = parse_ics(self.ics, TODAY)
        summaries = {e["summary"] for e in events}
        self.assertNotIn("Tomorrow's review", summaries)

    def test_start_times_captured(self):
        events = parse_ics(self.ics, TODAY)
        standup = next(e for e in events if e["summary"] == "Morning standup")
        self.assertEqual(standup["start_time"], "09:00")
        self.assertEqual(standup["end_time"], "10:00")

    def test_location_captured(self):
        events = parse_ics(self.ics, TODAY)
        standup = next(e for e in events if e["summary"] == "Morning standup")
        self.assertEqual(standup["location"], "Zoom")

    def test_sorted_by_start_time(self):
        events = parse_ics(self.ics, TODAY)
        timed = [e for e in events if e["start_time"]]
        for a, b in zip(timed, timed[1:]):
            self.assertLessEqual(a["start_time"], b["start_time"])

    def test_no_events_on_weekend(self):
        saturday = datetime.date(2026, 12, 12)
        events = parse_ics(self.ics, saturday)
        # Saturday: no one-time, all-day conf spans 13-14 only, no swim/run on Sat
        summaries = {e["summary"] for e in events}
        self.assertNotIn("Morning standup", summaries)
        self.assertNotIn("Daily swim training", summaries)

    def test_daily_rrule_even_interval(self):
        # "Every other day run" starts 2026-12-01; 2026-12-14 is 13 days later (odd) → no
        # 2026-12-15 is 14 days later (even) → yes
        events_today = parse_ics(self.ics, TODAY)  # 13 days after Dec 1 → not a hit
        events_tomorrow = parse_ics(self.ics, datetime.date(2026, 12, 15))
        today_summaries = {e["summary"] for e in events_today}
        tomorrow_summaries = {e["summary"] for e in events_tomorrow}
        self.assertNotIn("Every other day run", today_summaries)
        self.assertIn("Every other day run", tomorrow_summaries)

    def test_empty_ics(self):
        events = parse_ics("BEGIN:VCALENDAR\nEND:VCALENDAR\n", TODAY)
        self.assertEqual(events, [])


# ------------------------------------------------------------------ ICS line unfolding

class TestICSUnfold(unittest.TestCase):
    def test_unfolded_summary(self):
        folded = (
            "BEGIN:VCALENDAR\nBEGIN:VEVENT\n"
            "DTSTART:20261214T090000\nDTEND:20261214T100000\n"
            "SUMMARY:Long meeting\r\n  name that wraps\n"
            "END:VEVENT\nEND:VCALENDAR"
        )
        events = parse_ics(folded, TODAY)
        self.assertEqual(len(events), 1)
        self.assertIn("Long meeting", events[0]["summary"])


# ------------------------------------------------------------------ Strava activities

class TestStravaActivities(unittest.TestCase):
    def setUp(self):
        self.fixture = FIXTURES / "activities.jsonl"

    def test_loads_recent_activities(self):
        acts = load_recent_activities(self.fixture, days=7, today=TODAY)
        # Dec 14 and Dec 13 are within 7 days; Dec 7 is 7 days (cutoff = Dec 7, so included)
        names = {a["name"] for a in acts}
        self.assertIn("Easy Tuesday run", names)
        self.assertIn("Pool session", names)

    def test_old_activity_excluded(self):
        acts = load_recent_activities(self.fixture, days=7, today=TODAY)
        names = {a["name"] for a in acts}
        self.assertNotIn("Old run", names)

    def test_sorted_newest_first(self):
        acts = load_recent_activities(self.fixture, days=14, today=TODAY)
        dates = [a["start_date"] for a in acts]
        self.assertEqual(dates, sorted(dates, reverse=True))

    def test_summarise_run(self):
        run = {
            "type": "Run", "name": "Test run",
            "start_date": "2026-12-14T07:30:00Z",
            "distance": 8200, "moving_time": 2520,
            "average_heartrate": 138, "suffer_score": 45,
        }
        s = summarise_activity(run)
        self.assertAlmostEqual(s["distance_km"], 8.2)
        self.assertAlmostEqual(s["moving_time_min"], 42.0)
        self.assertEqual(s["avg_hr"], 138)
        self.assertEqual(s["type"], "Run")

    def test_missing_file_returns_empty(self):
        acts = load_recent_activities(Path("/no/such/file.jsonl"), today=TODAY)
        self.assertEqual(acts, [])

    def test_malformed_line_skipped(self):
        import tempfile
        with tempfile.NamedTemporaryFile(mode="w", suffix=".jsonl", delete=False) as f:
            f.write('{"type":"Run","start_date":"2026-12-14T07:00:00Z","distance":5000}\n')
            f.write('not json at all\n')
            f.write('{"type":"Swim","start_date":"2026-12-13T06:00:00Z","distance":2000}\n')
            fname = f.name
        acts = load_recent_activities(Path(fname), days=7, today=TODAY)
        self.assertEqual(len(acts), 2)


# ------------------------------------------------------------------ Hub post_brief

class FakeHQBrief:
    """Minimal fake HQ server that handles hq_agent_pull and hq_agent_post_brief."""

    def __init__(self):
        self.briefs = []
        fake = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                if body.get("p_token") != "tok":
                    self.send_response(401); self.end_headers(); self.wfile.write(b"bad")
                    return
                fn = self.path.rsplit("/", 1)[-1]
                if fn == "hq_agent_pull":
                    out = {"device": "Test", "paused": False, "share": 30,
                           "ceiling": 80, "orders": [], "rules": []}
                    data = json.dumps(out).encode()
                elif fn == "hq_agent_post_brief":
                    fake.briefs.append(body)
                    data = b""
                else:
                    self.send_response(404); self.end_headers(); return
                self.send_response(200); self.end_headers(); self.wfile.write(data)

        self.server = HTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.server.server_port}"

    def stop(self):
        self.server.shutdown()


class TestHubPostBrief(unittest.TestCase):
    def setUp(self):
        self.hq = FakeHQBrief()
        self.link = hub_mod.Hub({"url": self.hq.url, "key": "anon", "token": "tok"})

    def tearDown(self):
        self.hq.stop()

    def test_post_brief_sends_title_and_body(self):
        self.link.post_brief("Daily brief 2026-12-14", "# Morning Brief\n\nContent here.")
        self.assertEqual(len(self.hq.briefs), 1)
        b = self.hq.briefs[0]
        self.assertEqual(b["p_title"], "Daily brief 2026-12-14")
        self.assertIn("Content here", b["p_body"])

    def test_post_brief_truncates_long_body(self):
        long_body = "x" * 300_000
        self.link.post_brief("test", long_body)
        b = self.hq.briefs[0]
        self.assertLessEqual(len(b["p_body"]), hub_mod.BODY_MAX + 100)
        self.assertIn("[cut:", b["p_body"])

    def test_hub_context_returns_rules(self):
        ctx = hub_context(self.link)
        self.assertIn("rules", ctx)
        self.assertIn("open_orders", ctx)

    def test_hub_context_none_link_returns_empty(self):
        ctx = hub_context(None)
        self.assertEqual(ctx, {})


# ------------------------------------------------------------------ gather integration

class TestGather(unittest.TestCase):
    def test_gather_no_calendar_no_strava(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            result = gather(root=root, hub_link=None, today=TODAY,
                            cal_conf_path=Path(td) / "nocalendar.json")
        self.assertEqual(result["date"], "2026-12-14")
        self.assertEqual(result["calendar"]["events"], [])
        self.assertIn("no calendar.json config", result["calendar"]["error"])
        self.assertEqual(result["training"]["recent_activities"], [])
        self.assertEqual(result["overnight_runs"], [])

    def test_gather_with_strava_fixture(self):
        import tempfile, shutil
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            strava_dir = root / "data" / "strava"
            strava_dir.mkdir(parents=True)
            shutil.copy(FIXTURES / "activities.jsonl", strava_dir / "activities.jsonl")
            result = gather(root=root, hub_link=None, today=TODAY,
                            cal_conf_path=Path(td) / "nocalendar.json")
        acts = result["training"]["recent_activities"]
        self.assertGreater(len(acts), 0)
        # Should have the Dec 14 run
        names = {a["name"] for a in acts}
        self.assertIn("Easy Tuesday run", names)


# ------------------------------------------------------------------ checks.py

class TestChecks(unittest.TestCase):
    def test_has_sections_passes(self):
        from skills.brief.checks import has_sections
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            (ws / "brief.md").write_text(
                "# Morning Brief\n\n## Schedule\nStandup at 9\n\n"
                "## Training\n10km run\n\n"
                "## Top 3 Priorities\n1. Ship it\n2. Test it\n3. Review it\n\n"
                "## Overnight Agents\n- Code skill built feature\n"
            )
            ok, msg = has_sections(ws)
        self.assertTrue(ok)

    def test_has_sections_fails_missing(self):
        from skills.brief.checks import has_sections
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            (ws / "brief.md").write_text("# Morning Brief\n\n## Schedule\nOnly schedule\n")
            ok, msg = has_sections(ws)
        self.assertFalse(ok)
        self.assertIn("missing", msg.lower())

    def test_has_sections_missing_file(self):
        from skills.brief.checks import has_sections
        with tempfile.TemporaryDirectory() as td:
            ok, msg = has_sections(Path(td))
        self.assertFalse(ok)


if __name__ == "__main__":
    unittest.main()
