import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from signals import (Window, adaptive_quiet_threshold, estimate_pitch,
                     frame_change, level_dbfs, quiet_intervals)

RATE = 16000


def tone(hz, seconds=0.1, amplitude=0.5):
    return [amplitude * math.sin(2 * math.pi * hz * i / RATE)
            for i in range(int(seconds * RATE))]


class PitchTests(unittest.TestCase):
    def test_known_tone(self):
        self.assertAlmostEqual(estimate_pitch(tone(160), RATE), 160, delta=5)

    def test_long_segment_not_truncated(self):
        self.assertAlmostEqual(estimate_pitch(tone(120, 1.0), RATE), 120, delta=5)

    def test_silence_and_noise_unmeasured(self):
        self.assertIsNone(estimate_pitch([0.0] * 1600, RATE))
        self.assertIsNone(estimate_pitch([], RATE))

    def test_nan_rejected(self):
        with self.assertRaises(ValueError):
            estimate_pitch([float("nan")] * 1600, RATE)


class LevelTests(unittest.TestCase):
    def test_full_scale_and_silence(self):
        self.assertAlmostEqual(level_dbfs([1.0, -1.0] * 100), 0.0, delta=0.1)
        self.assertEqual(level_dbfs([0.0] * 100), -100.0)
        self.assertIsNone(level_dbfs([]))

    def test_nan_not_fabricated_silence(self):
        with self.assertRaises(ValueError):
            level_dbfs([float("nan")])


class QuietTests(unittest.TestCase):
    def windows(self, levels):
        return [Window(t=i * 0.1, level_dbfs=v, pitch_hz=None)
                for i, v in enumerate(levels)]

    def test_interval_merging_and_minimum(self):
        windows = self.windows([-80] * 5 + [-20] * 5 + [-80] * 2)
        intervals = quiet_intervals(windows, -50)
        self.assertEqual(len(intervals), 1)
        self.assertEqual(intervals[0]["duration"], 0.5)

    def test_threshold_ignores_missing(self):
        windows = self.windows([None, -20, -22])
        self.assertIsNotNone(adaptive_quiet_threshold(windows))
        self.assertIsNone(adaptive_quiet_threshold(self.windows([None])))


class FrameTests(unittest.TestCase):
    def test_identical_frames_zero_change(self):
        frame = bytes([128]) * (64 * 48)
        self.assertEqual(frame_change(frame, frame, 64, 48)["face_change"], 0)

    def test_shift_detected(self):
        def frame(x0):
            pixels = bytearray([220]) * (64 * 48)
            for y in range(10, 34):
                for x in range(x0, x0 + 14):
                    pixels[y * 64 + x] = 40
            return bytes(pixels)
        result = frame_change(frame(10), frame(30), 64, 48)
        self.assertGreater(result["face_change"], 0)
        self.assertGreater(result["face_shift"], 0.05)

    def test_invalid_geometry_unavailable_not_crash(self):
        for width, height in [(0, 48), (-1, 48), (True, 48), (64.5, 48)]:
            result = frame_change(b"", b"", width, height)
            self.assertIsNone(result["face_change"])


if __name__ == "__main__":
    unittest.main()
