"""Offline tests for skills/raceday/checks.py.

These tests create synthetic raceday.md content in a temp directory and
verify the free-check functions return the expected (ok, message) pairs.
No network or Claude calls needed.
"""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# Load the checks module directly (same approach as core/skills.py _python check).
import importlib.util as _ilu

_spec = _ilu.spec_from_file_location(
    "raceday_checks", ROOT / "skills" / "raceday" / "checks.py"
)
_mod = _ilu.module_from_spec(_spec)
_spec.loader.exec_module(_mod)

every_leg_has_target = _mod.every_leg_has_target
carbs_in_range = _mod.carbs_in_range

_GOOD_PLAN = """\
## Athlete Profile
FTP 230 W, LTHR 162 bpm, CSS 1:45/100m, weight 70 kg

## Swim
Target pace: 1:55/100m (CSS + 10 s). HR ceiling: 130 bpm.
Wetsuit exit at the mount line.

## T1
Target time: 2 min.
1. Wetsuit strip. 2. Helmet on. 3. Shoes on. HR/pace check at mount.

## Bike
Target NP 174 W (IF 0.76 × FTP 230 W). HR ceiling: 147 bpm.
First 20 km easy at IF 0.74; final 10 km at IF 0.78.

## T2
Target time: 90 s.
1. Rack bike. 2. Rack helmet. 3. Race shoes. 4. Run belt.

## Run
Target pace 5:00/km (first 7 km), 5:10/km (mid), allow HR to 146 bpm final 5 km.

## Nutrition & Hydration
| Hour | Segment | Carbs (g/h) | Sodium (mg/h) | Fluid (mL/h) | Products |
|------|---------|------------|--------------|-------------|---------|
| 0    | Pre     | 60 g/h     | 300 mg/h     | 500 mL/h    | gel+water |
| 1    | Bike    | 90 g/h     | 600 mg/h     | 700 mL/h    | 2×gel+bottle |
| 2    | Bike    | 90 g/h     | 600 mg/h     | 700 mL/h    | 2×gel+bottle |
| 3    | Bike    | 75 g/h     | 500 mg/h     | 600 mL/h    | gel+chews |
| 4    | Run     | 60 g/h     | 500 mg/h     | 500 mL/h    | gel+cola |
| 5    | Run     | 60 g/h     | 500 mg/h     | 500 mL/h    | gel+water |

## Taper Week
Day 7: 60% volume ... Day 1: activation only.

## What-If Plans
### Heat
Increase fluid to 900 mL/h. Add extra salt tab.
### Cramps
Slow pace 10%. Take sodium 1000 mg immediately.
### Flat tyre
Stay calm. Change inner tube. Resume at IF 0.74.
### GI distress
Drop to clear fluids 500 mL/h. Skip next gel. Resume solids only if settled.

## Sources
1. Burke et al. (2011) IJSN — carbohydrate oxidation rates.
2. ACSM Position Stand (2007) — hydration guidelines.
3. Sawka et al. (2007) MSSE — fluid replacement.
4. Coggan power zones — intensity factor framework.
"""


class TestEveryLegHasTarget(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def _write(self, content):
        (self.tmp / "raceday.md").write_text(content)

    def test_good_plan_passes(self):
        self._write(_GOOD_PLAN)
        ok, msg = every_leg_has_target(self.tmp)
        self.assertTrue(ok, msg)

    def test_missing_file(self):
        ok, msg = every_leg_has_target(self.tmp)
        self.assertFalse(ok)
        self.assertIn("missing", msg)

    def test_missing_swim_section(self):
        text = _GOOD_PLAN.replace("## Swim\n", "## Water\n")
        self._write(text)
        ok, msg = every_leg_has_target(self.tmp)
        self.assertFalse(ok)
        self.assertIn("swim", msg)

    def test_swim_section_no_target(self):
        # Remove pacing keywords from Swim body
        lines = _GOOD_PLAN.splitlines()
        out = []
        in_swim = False
        for line in lines:
            if line.strip() == "## Swim":
                in_swim = True
                out.append(line)
            elif line.startswith("## ") and in_swim:
                in_swim = False
                out.append(line)
            elif in_swim:
                # Strip all target keywords
                out.append("")
            else:
                out.append(line)
        self._write("\n".join(out))
        ok, msg = every_leg_has_target(self.tmp)
        self.assertFalse(ok)
        self.assertIn("swim", msg)

    def test_missing_t1_section(self):
        text = _GOOD_PLAN.replace("## T1\n", "## Transition1\n")
        self._write(text)
        ok, msg = every_leg_has_target(self.tmp)
        self.assertFalse(ok)
        self.assertIn("t1", msg)


class TestCarbsInRange(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def _write(self, content):
        (self.tmp / "raceday.md").write_text(content)

    def test_good_plan_passes(self):
        self._write(_GOOD_PLAN)
        ok, msg = carbs_in_range(self.tmp)
        self.assertTrue(ok, msg)

    def test_missing_file(self):
        ok, msg = carbs_in_range(self.tmp)
        self.assertFalse(ok)
        self.assertIn("missing", msg)

    def test_no_carb_targets(self):
        self._write("## Nutrition\n| Sodium 500 mg/h |\n")
        ok, msg = carbs_in_range(self.tmp)
        self.assertFalse(ok)
        self.assertIn("no carb targets", msg)

    def test_too_low(self):
        self._write("Bike: 40 g/h carbs, 600 mg/h sodium.")
        ok, msg = carbs_in_range(self.tmp)
        self.assertFalse(ok)
        self.assertIn("40", msg)

    def test_too_high(self):
        self._write("Hour 2: 130 g/h carbs.")
        ok, msg = carbs_in_range(self.tmp)
        self.assertFalse(ok)
        self.assertIn("130", msg)

    def test_sodium_mg_h_not_flagged(self):
        # 800 mg/h is fine for sodium; must not be flagged as carbs out of range
        self._write("Bike: 90 g/h carbs, 800 mg/h sodium.")
        ok, msg = carbs_in_range(self.tmp)
        self.assertTrue(ok, msg)

    def test_range_notation_in_range(self):
        self._write("Target 60-90 g/h on the bike.")
        ok, msg = carbs_in_range(self.tmp)
        self.assertTrue(ok, msg)

    def test_range_notation_too_high(self):
        self._write("Target 60-125 g/h.")
        ok, msg = carbs_in_range(self.tmp)
        self.assertFalse(ok)

    def test_boundary_values(self):
        self._write("Minimum 60 g/h; maximum 120 g/h.")
        ok, msg = carbs_in_range(self.tmp)
        self.assertTrue(ok, msg)


if __name__ == "__main__":
    unittest.main()
