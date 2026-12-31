"""Readiness check: measure a known 160 Hz tone and a blank frame."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from signals import estimate_pitch, frame_change, level_dbfs


def main() -> int:
    rate = 16000
    tone = [0.5 * math.sin(2 * math.pi * 160 * i / rate)
            for i in range(rate // 10)]
    pitch, level = estimate_pitch(tone, rate), level_dbfs(tone)
    blank = bytes([128]) * (64 * 48)
    change = frame_change(blank, blank, 64, 48)
    ok = (pitch is not None and abs(pitch - 160) < 5
          and level is not None and -12 < level < -6
          and change["face_change"] == 0)
    print(f"pitch={pitch} Hz level={level:.1f} dBFS "
          f"blank-frame change={change['face_change']}")
    print("ready" if ok else "NOT READY")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
