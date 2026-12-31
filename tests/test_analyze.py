import json
import math
import struct
import sys
import tempfile
import unittest
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import analyze
from signals import Window

RATE = 16000


def write_wav(path, samples, channels=1):
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(channels); handle.setsampwidth(2)
        handle.setframerate(RATE)
        handle.writeframes(b"".join(
            struct.pack("<h", int(max(-1, min(1, s)) * 32767))
            for s in samples))


class AnalyzeTests(unittest.TestCase):
    def test_end_to_end_markers_and_outputs(self):
        samples = ([0.0] * (RATE // 2)
                   + [0.1 * math.sin(2 * math.pi * 140 * i / RATE)
                      for i in range(RATE)]
                   + [0.8 * math.sin(2 * math.pi * 190 * i / RATE)
                      for i in range(RATE // 2)])
        with tempfile.TemporaryDirectory() as tmp:
            wav = Path(tmp) / "clip.wav"; write_wav(wav, samples)
            out = Path(tmp) / "report"
            self.assertEqual(analyze.main([str(wav), "--out", str(out)]), 0)
            summary = json.loads((out / "summary.json").read_text())
            self.assertTrue(summary["markers"])
            self.assertTrue(summary["quiet_intervals"])
            self.assertIn("does not detect lies", summary["note"])
            self.assertTrue((out / "timeline.csv").is_file())
            self.assertIn("Change markers", (out / "report.html").read_text())

    def test_missing_input_is_clean_error(self):
        with self.assertRaises(SystemExit):
            analyze.main(["/no/such/file.wav"])

    def test_empty_summary_raises(self):
        with self.assertRaises(ValueError):
            analyze.summarize([])

    def test_marker_spacing(self):
        windows = [Window(t=i * 0.1, level_dbfs=-60 if i % 2 else -10,
                          pitch_hz=None) for i in range(30)]
        markers = analyze.pick_markers(windows)
        times = [m["t"] for m in markers]
        self.assertTrue(all(b - a >= 1.0 for a, b in zip(times, times[1:])))

    def test_pgm_roundtrip_and_bad_magic(self):
        with tempfile.TemporaryDirectory() as tmp:
            good = Path(tmp) / "f.pgm"
            good.write_bytes(b"P5\n# comment\n4 3\n255\n" + bytes(range(12)))
            pixels, width, height = analyze.read_pgm(good)
            self.assertEqual((width, height, len(pixels)), (4, 3, 12))
            bad = Path(tmp) / "b.pgm"; bad.write_bytes(b"P2\n1 1\n255\n0")
            with self.assertRaises(ValueError):
                analyze.read_pgm(bad)


if __name__ == "__main__":
    unittest.main()
