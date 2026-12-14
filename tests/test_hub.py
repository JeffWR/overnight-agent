"""Offline tests for the web dashboard (hub/). No network: Notion responses are faked."""
import io
import json
import sys
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core import tomlcompat as tomllib  # noqa: E402
from hub import build, notion  # noqa: E402

HUB = tomllib.loads((ROOT / "config.toml").read_text())["hub"]


def page(**props):
    return {"url": "https://notion.so/x", "properties": props}


def snap():
    s = lambda d, sp, km, mn: {"Session": f"{sp} {d}", "Date": d, "Sport": sp,  # noqa: E731
                               "Distance (km)": km, "Duration (min)": mn, "Relative Effort": 10}
    return {"generated": "2026-12-14T07:00:00+00:00", "sources": {
        "sessions": [s("2026-12-14", "Run", 8.0, 45.0), s("2026-12-15", "Bike", 20.0, 60.0),
                     s("2026-12-15", "Dragon Boat", 5.0, 30.0), s("2026-12-08", "Swim", 1.5, 30.0),
                     s("2026-01-01", "Run", 5.0, 30.0)],
        "weeks": [{"Week": "2026-W51", "Planned Run km": 25.8, "Planned Bike km": 35, "Planned Swim km": 0,
                   "Planned Hours": 5.75, "Focus": "Base <run>"},
                  {"Week": "2026-W50", "Week Start": "2026-12-07", "Report": "Good week"}],
        "reminders": [{"Task": "Old thing", "Due": "2026-12-10", "Done": False, "Area": "Study"},
                      {"Task": "Done thing", "Due": "2026-12-14", "Done": True},
                      {"Task": "Soon", "Due": "2026-12-18", "Done": False, "Priority": "High"},
                      {"Task": "Far", "Due": "2027-01-30", "Done": False}],
        "agents": [{"Agent": "Strava sync", "Status": "Live"}, {"Agent": "Study agent", "Status": "Planned"}],
        "issues": [{"Issue": "Foot", "Status": "Active"}, {"Issue": "Old", "Status": "Resolved"}],
        "posts": [{"Status": "Idea"}, {"Status": "Idea"}, {"Status": "Posted"}]}}


class FlattenTests(unittest.TestCase):
    def test_property_types(self):
        row = notion.flatten(page(
            Session={"type": "title", "title": [{"plain_text": "Long "}, {"plain_text": "run"}]},
            Sport={"type": "select", "select": {"name": "Run"}},
            Status={"type": "status", "status": None},
            Tags={"type": "multi_select", "multi_select": [{"name": "a"}, {"name": "b"}]},
            Date={"type": "date", "date": {"start": "2026-12-14", "end": None}},
            Km={"type": "number", "number": 8.1},
            Done={"type": "checkbox", "checkbox": True},
            Hours={"type": "formula", "formula": {"type": "number", "number": 1.5}},
            Sum={"type": "rollup", "rollup": {"type": "number", "number": 3}},
            Rel={"type": "relation", "relation": [{"id": "abc"}]}))
        self.assertEqual(row["Session"], "Long run")
        self.assertEqual((row["Sport"], row["Status"], row["Tags"]), ("Run", None, ["a", "b"]))
        self.assertEqual((row["Date"], row["Km"], row["Done"]), ("2026-12-14", 8.1, True))
        self.assertEqual((row["Hours"], row["Sum"], row["Rel"]), (1.5, 3, ["abc"]))
        self.assertEqual(row["_url"], "https://notion.so/x")

    def test_query_follows_cursor(self):
        pages = [{"results": [page(N={"type": "number", "number": 1})], "has_more": True, "next_cursor": "c2"},
                 {"results": [page(N={"type": "number", "number": 2})], "has_more": False}]
        sent = []

        class Resp(io.BytesIO):
            def __enter__(self): return self
            def __exit__(self, *a): return False

        def opener(req, timeout):
            sent.append(json.loads(req.data))
            self.assertIn("/data_sources/ds1/query", req.full_url)
            self.assertEqual(req.get_header("Notion-version"), notion.VERSION)
            return Resp(json.dumps(pages[len(sent) - 1]).encode())

        rows = notion.query("ds1", "secret", opener)
        self.assertEqual([r["N"] for r in rows], [1, 2])
        self.assertEqual(sent[1]["start_cursor"], "c2")


class BuildTests(unittest.TestCase):
    def test_weekly_volume(self):
        vol = build.weekly_volume(snap()["sources"]["sessions"], date(2026, 12, 15), 2)
        self.assertEqual([v["week"] for v in vol], ["2026-W50", "2026-W51"])
        self.assertEqual(vol[0]["hours"]["Swim"], 0.5)
        self.assertEqual(vol[1]["km"], {"Swim": 0, "Bike": 20.0, "Run": 8.0, "Other": 5.0})
        self.assertEqual(vol[1]["hours"]["Other"], 0.5)   # dragon boat folds into Other

    def test_model(self):
        m = build.model(snap(), date(2026, 12, 15), HUB)
        self.assertEqual(m["this_week"], "2026-W51")
        self.assertEqual([r["Task"] for r in m["due_now"]], ["Old thing"])
        self.assertEqual([r["Task"] for r in m["upcoming"]], ["Soon"])
        run = next(r for r in m["pva"] if r["label"] == "Run km")
        self.assertEqual((run["plan"], run["actual"]), (25.8, 8.0))
        self.assertEqual([i["Issue"] for i in m["issues"]], ["Foot"])
        self.assertEqual(m["posts"], {"Idea": 2, "Posted": 1})
        self.assertEqual(m["races"][0]["name"], "Surf City Half Marathon")
        self.assertEqual(m["report"]["Week"], "2026-W50")

    def test_fmt(self):
        self.assertEqual(build.fmt(20.1, 0), "20")
        self.assertEqual(build.fmt(8.0), "8")
        self.assertEqual(build.fmt(None), "–")

    def test_render_is_self_contained_and_escaped(self):
        out = build.build(snap(), HUB, date(2026, 12, 15))
        self.assertTrue(out.startswith("<!DOCTYPE html>"))
        self.assertIn("Base &lt;run&gt;", out)
        self.assertNotIn("<script src", out)
        self.assertNotIn("<link", out)
        for section in ("Today", "plan vs actual", "Training hours by week", "Agents", "Races"):
            self.assertIn(section, out)

    def test_empty_snapshot(self):
        out = build.build({"sources": {}}, {}, date(2026, 12, 15))
        self.assertIn("No plan row for this week yet", out)


if __name__ == "__main__":
    unittest.main()
