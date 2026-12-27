import copy
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from curve_style import draw_curves


class CurveTests(unittest.TestCase):
    def setUp(self):
        self.contract = {"sample": "valid", "unit": "percent"}
        self.series = [{"id": "a", "x": [1, 2, 3], "y": [-1, None, 2],
                        "selected_x": 3, "contract": self.contract}]
        self.fig, self.ax = plt.subplots()

    def tearDown(self):
        plt.close(self.fig)

    def draw(self, **kwargs):
        return draw_curves(self.ax, self.series, highlights=["a"], contract=self.contract, **kwargs)

    def test_gaps_negative_metrics_and_selected_checkpoint_are_preserved(self):
        artists = self.draw(x_scale=2)
        line = artists["curves"]["a"]
        self.assertEqual(list(line.get_xdata()), [0.5, 1, 1.5])
        self.assertTrue(math.isnan(line.get_ydata()[1]))
        self.assertEqual(line.get_ydata()[0], -1)
        self.assertEqual(artists["markers"]["a"].get_offsets().tolist(), [[1.5, 2]])

    def test_mismatched_baseline_fails_before_drawing(self):
        with self.assertRaises(ValueError):
            self.draw(baselines=[{"label": "wrong", "value": 1, "contract": {"sample": "test"}}])
        self.assertEqual(len(self.ax.lines), 0)

    def test_bad_records_are_rejected(self):
        original = copy.deepcopy(self.series)
        for field, value in [("selected_x", 2), ("selected_x", 4), ("x", [1, 1, 3]),
                             ("y", [1]), ("y", [True, 2, 3]), ("y", [1, float("inf"), 3]), ("id", "")]:
            with self.subTest(field=field, value=value):
                self.series = copy.deepcopy(original)
                self.series[0][field] = value
                with self.assertRaises(ValueError):
                    self.draw()
                self.assertEqual(len(self.ax.lines), 0)

    def test_default_highlights_have_distinct_colors(self):
        second = copy.deepcopy(self.series[0])
        second["id"] = "b"
        artists = draw_curves(self.ax, self.series + [second], highlights=["a", "b"], contract=self.contract)
        self.assertNotEqual(artists["curves"]["a"].get_color(), artists["curves"]["b"].get_color())

    def test_unknown_highlight_rejected(self):
        with self.assertRaises(ValueError):
            draw_curves(self.ax, self.series, highlights=["missing"], contract=self.contract)

    def test_cli_outputs_and_invalid_input(self):
        with tempfile.TemporaryDirectory() as folder:
            prefix = Path(folder) / "demo"
            command = [sys.executable, "-B", str(ROOT / "scripts/plot_example.py")]
            result = subprocess.run(command + ["--output", str(prefix)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)["series"], 8)
            self.assertTrue(prefix.with_suffix(".png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))
            self.assertIn("<svg", prefix.with_suffix(".svg").read_text())
            invalid = Path(folder) / "invalid.json"
            invalid.write_text('{"series": [NaN]}')
            rejected = subprocess.run(command + ["--input", str(invalid), "--output", str(Path(folder) / "bad")], capture_output=True, text=True)
            self.assertNotEqual(rejected.returncode, 0)
            self.assertNotIn("Traceback", rejected.stderr)
            self.assertFalse((Path(folder) / "bad.png").exists())


if __name__ == "__main__":
    unittest.main()
