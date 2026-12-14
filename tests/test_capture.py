"""Offline tests for tools/hsbg/capture.py with a tiny synthetic Power.log."""
import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "hsbg"))
import capture  # noqa: E402

P = "D {t}.0000000 GameState.DebugPrintPower() - "


def game(t0, place, me="Tourist#1", over=True):
    return "\n".join([
        P.format(t=t0) + "CREATE_GAME",
        P.format(t=t0) + f"PlayerID=8, PlayerName={me}",
        P.format(t=t0) + "TAG_CHANGE Entity=GameEntity tag=TURN value=1 ",
        P.format(t=t0) + f"TAG_CHANGE Entity={me} tag=PLAYER_TECH_LEVEL value=2 ",
        P.format(t=t0) + f"TAG_CHANGE Entity={me} tag=PLAYER_LEADERBOARD_PLACE value={place} ",
    ] + ([P.format(t=t0) + f"TAG_CHANGE Entity={me} tag=PLAYSTATE value=LOST "] if over else [])) + "\n"


class CaptureTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.logs = self.tmp / "Logs"
        self.cfg = dict(capture.DEFAULTS, logs_dir=str(self.logs),
                        archive_dir=str(self.tmp / "arch"), idle_sec=300)

    def write_log(self, folder, text, age=600):
        p = self.logs / folder / "Power.log"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
        t = time.time() - age
        os.utime(p, (t, t))
        return p

    def games(self, day):
        f = self.tmp / "arch" / f"games-{day[:4]}.jsonl"
        return [g for g in map(json.loads, f.read_text().splitlines()) if g["date"] == day]

    def test_captures_finished_games_once(self):
        self.write_log("Hearthstone_2026_12_14_16_00_00", game("16:10:34.447", 3) + game("16:40:00.000", 1))
        out = capture.run(self.cfg)
        self.assertIn("2 finished games, 2 new", out[0])
        self.assertEqual([g["placement"] for g in self.games("2026-12-14")], [3, 1])
        self.assertEqual(capture.run(self.cfg), [])            # unchanged log: skipped
        self.assertTrue((self.tmp / "arch" / "raw-2026-12.log.gz").exists())

    def test_live_log_saves_only_finished_games(self):
        p = self.write_log("Hearthstone_2026_12_14_16_00_00",
                           game("16:10:34.447", 3) + game("16:40:00.000", 5, over=False), age=10)
        self.assertIn("1 finished games, 1 new", capture.run(self.cfg)[0])
        self.assertFalse((self.tmp / "arch" / "raw-2026-12.log.gz").exists())  # no copy while playing
        p.write_text(p.read_text() + P.format(t="17:00:00.000") +
                     "TAG_CHANGE Entity=Tourist#1 tag=PLAYSTATE value=WON \n")
        self.assertIn("2 finished games, 1 new", capture.run(self.cfg)[0])  # re-read while live

    def test_no_end_marker_not_saved(self):
        # Each real game logs CREATE_GAME twice, so a new CREATE_GAME is not proof the last
        # game ended; only PLAYSTATE WON/LOST/CONCEDED or GameEntity STATE COMPLETE are.
        self.write_log("Hearthstone_2026_12_14_16_00_00",
                       game("16:10:34.447", 3, over=False) + game("16:40:00.000", 5, over=False))
        self.assertIn("0 finished games, 0 new", capture.run(self.cfg)[0])

    def test_after_midnight_goes_to_next_day(self):
        self.write_log("Hearthstone_2026_12_14_23_30_00", game("23:45:00.000", 2) + game("00:20:00.000", 4))
        capture.run(self.cfg)
        self.assertEqual(len(self.games("2026-12-14")), 1)
        self.assertEqual(self.games("2026-12-15")[0]["placement"], 4)

    def test_grown_log_adds_only_new_games(self):
        p = self.write_log("Hearthstone_2026_12_14_16_00_00", game("16:10:34.447", 3))
        capture.run(self.cfg)
        p.write_text(p.read_text() + game("17:00:00.000", 5))
        t = time.time() - 600
        os.utime(p, (t, t))
        self.assertIn("2 finished games, 1 new", capture.run(self.cfg)[0])
        self.assertEqual(len(self.games("2026-12-14")), 2)

    def test_sync_into_repo(self):
        self.write_log("Hearthstone_2026_12_14_16_00_00", game("16:10:34.447", 3))
        capture.run(self.cfg)
        repo = self.tmp / "repo"
        (repo / "data" / "hsbg" / "games").mkdir(parents=True)
        out = capture.sync(self.cfg, repo)
        self.assertIn("1 new, 1 total", out[0])
        self.assertTrue((repo / "data" / "hsbg" / "games" / "games-2026.jsonl").exists())
        self.assertIn("0 new, 1 total", capture.sync(self.cfg, repo)[0])

    def test_watch_runs_while_open_then_final_pass(self):
        p = self.write_log("Hearthstone_2026_12_14_16_00_00", game("16:10:34.447", 3), age=10)
        states = iter([True, True, False])
        capture.watch(self.cfg, running=lambda: next(states), sleep=lambda s: None)
        self.assertEqual(len(self.games("2026-12-14")), 1)
        # the final pass after quitting archives the log even though it was just written
        self.assertTrue((self.tmp / "arch" / "raw-2026-12.log.gz").exists())

    def test_watch_exits_when_hearthstone_closed(self):
        capture.watch(self.cfg, running=lambda: False, sleep=lambda s: self.fail("slept"))

    def test_condensed_files_and_raw_appends_only_new_part(self):
        import gzip
        p = self.write_log("Hearthstone_2026_12_14_16_00_00", game("16:10:34.447", 3) + "noise line\n")
        self.write_log("Hearthstone_2026_12_15_16_00_00", game("16:10:34.447", 1))
        capture.run(self.cfg)
        arch = self.tmp / "arch"
        self.assertEqual(sorted(f.name for f in arch.iterdir() if f.is_file()),
                         ["capture.log", "games-2026.jsonl", "raw-2026-12.log.gz", "state.json"])
        p.write_text(p.read_text() + game("17:00:00.000", 5))
        t = time.time() - 600
        os.utime(p, (t, t))
        capture.run(self.cfg)
        raw = gzip.open(arch / "raw-2026-12.log.gz", "rt").read()
        self.assertEqual(raw.count("CREATE_GAME"), 3)      # no part of a log stored twice
        self.assertNotIn("noise", raw)                     # only parser lines kept
        self.assertEqual(len((arch / "games-2026.jsonl").read_text().splitlines()), 3)

    def test_migrates_old_layout_and_prunes_old_months(self):
        import gzip
        arch = self.tmp / "arch"
        (arch / "games").mkdir(parents=True)
        (arch / "raw").mkdir()
        (arch / "games" / "2026-12-12.json").write_text(json.dumps([{"start": "16:10:34.447", "placement": 3}]))
        with gzip.open(arch / "raw" / "Hearthstone_2026_12_12_16_09_55.Power.log.gz", "wt") as f:
            f.write(game("16:10:34.447", 3))
        with gzip.open(arch / "raw-2020-01.log.gz", "wt") as f:
            f.write("old")
        capture.run(self.cfg)
        self.assertEqual(self.games("2026-12-12")[0]["placement"], 3)
        self.assertFalse((arch / "games").exists() or (arch / "raw").exists())
        self.assertIn("CREATE_GAME", gzip.open(arch / "raw-2026-12.log.gz", "rt").read())
        self.assertFalse((arch / "raw-2020-01.log.gz").exists())

    def test_plist_uses_archive_not_desktop(self):
        body = capture.install(dict(self.cfg, archive_dir="~/hsbg-archive"), dry_run=True)
        self.assertIn("hsbg-archive/bin/capture.py", body)
        self.assertNotIn("Desktop", body)
        self.assertIn("<key>WatchPaths</key>", body)
        self.assertNotIn("StartInterval", body)
        self.assertIn("<string>watch</string>", body)


if __name__ == "__main__":
    unittest.main()
