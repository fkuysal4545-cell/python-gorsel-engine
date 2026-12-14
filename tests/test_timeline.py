import math
import unittest
from types import SimpleNamespace

from core.timeline import Easing, Keyframe, Timeline


class TimelineTests(unittest.TestCase):
    def setUp(self):
        self.target = SimpleNamespace(value=0.0)

    def test_easing_endpoints(self):
        for name in ("cubic_in", "cubic_out", "cubic_in_out",
                     "elastic_in", "elastic_out", "elastic_in_out",
                     "expo_in", "expo_out", "expo_in_out"):
            easing = Easing.get(name)
            self.assertAlmostEqual(easing(0.0), 0.0, places=7, msg=name)
            self.assertAlmostEqual(easing(1.0), 1.0, places=7, msg=name)

    def test_cubic_midpoint(self):
        self.assertAlmostEqual(Easing.cubic_in_out(0.5), 0.5)

    def test_numeric_interpolation(self):
        timeline = Timeline()
        timeline.add_track(self.target, "value", [
            (0.0, 0.0, "linear"),
            (2.0, 10.0, "linear")
        ])
        timeline.seek(1.0)
        self.assertAlmostEqual(self.target.value, 5.0)

    def test_sequence_interpolation(self):
        timeline = Timeline()
        timeline.add_track(self.target, "value", [
            (0.0, (0.0, 2.0), "linear"),
            (1.0, (4.0, 6.0), "linear")
        ])
        timeline.seek(0.5)
        self.assertEqual(self.target.value, (2.0, 4.0))

    def test_time_scale_and_pause(self):
        timeline = Timeline(time_scale=0.5)
        timeline.update(0.04)
        self.assertAlmostEqual(timeline.time, 0.02)
        timeline.pause()
        timeline.update(0.04)
        self.assertAlmostEqual(timeline.time, 0.02)
        timeline.resume()
        timeline.set_time_scale(0.0)
        timeline.update(0.04)
        self.assertAlmostEqual(timeline.time, 0.02)

    def test_delta_is_bounded(self):
        timeline = Timeline(max_delta=0.05)
        timeline.update(4.0)
        self.assertAlmostEqual(timeline.time, 0.05)

    def test_completion_callback_once(self):
        calls = []
        timeline = Timeline()
        timeline.add_track(self.target, "value", [
            (0.0, 0.0, "linear"),
            (0.1, 1.0, "linear")
        ], on_complete=lambda: calls.append("done"))
        timeline.update(0.05)
        timeline.update(0.05)
        timeline.update(0.05)
        self.assertEqual(calls, ["done"])

    def test_seek_and_reset(self):
        timeline = Timeline()
        timeline.add_track(self.target, "value", [
            (0.0, 2.0, "linear"),
            (1.0, 8.0, "linear")
        ])
        timeline.seek(0.5)
        self.assertAlmostEqual(self.target.value, 5.0)
        timeline.reset()
        self.assertEqual(timeline.time, 0.0)
        self.assertEqual(self.target.value, 2.0)

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            Timeline(time_scale=-1.0)
        with self.assertRaises(ValueError):
            Timeline().update(float("nan"))
        with self.assertRaises(ValueError):
            Easing.get("missing_curve")

    def test_keyframe_validation(self):
        with self.assertRaises(ValueError):
            Timeline().add_track(self.target, "value", [
                (0.0, 0.0), (0.0, 1.0)
            ])
        with self.assertRaises(ValueError):
            Timeline().add_track(self.target, "value", [(-1.0, 0.0)])


if __name__ == "__main__":
    unittest.main()
