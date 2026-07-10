import json
import tempfile
import unittest
from pathlib import Path

from autoclicker import ClickPoint, compute_delay, load_config, run_clicker


class FakeMouse:
    def __init__(self):
        self.actions = []

    def click(self, x=None, y=None, clicks=1, button="left"):
        self.actions.append(("click", x, y, clicks, button))

    def moveTo(self, x, y, duration=0.0):
        self.actions.append(("move", x, y, duration))


class AutoClickerTests(unittest.TestCase):
    def test_load_config_with_points(self):
        data = {
            "dry_run": True,
            "interval_seconds": 0.5,
            "cycles": 2,
            "points": [{"x": 10, "y": 20, "button": "right", "clicks": 3}],
        }
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "config.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            config = load_config(path)

        self.assertTrue(config.dry_run)
        self.assertEqual(config.interval_seconds, 0.5)
        self.assertEqual(config.cycles, 2)
        self.assertEqual(config.points, (ClickPoint(x=10, y=20, button="right", clicks=3),))

    def test_compute_delay_without_jitter(self):
        self.assertEqual(compute_delay(1.25, 0), 1.25)

    def test_run_clicker_counts_all_point_clicks(self):
        mouse = FakeMouse()
        config = load_config("autoclicker.example.json")
        fast_config = config.__class__(
            interval_seconds=0,
            random_jitter_seconds=0,
            startup_delay_seconds=0,
            duration_seconds=None,
            cycles=2,
            dry_run=True,
            move_duration_seconds=0.1,
            points=config.points,
        )

        self.assertEqual(run_clicker(fast_config, mouse=mouse), 4)
        self.assertEqual(len([action for action in mouse.actions if action[0] == "click"]), 4)
        self.assertEqual(len([action for action in mouse.actions if action[0] == "move"]), 4)


if __name__ == "__main__":
    unittest.main()
