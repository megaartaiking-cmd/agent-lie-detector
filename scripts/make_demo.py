"""Generate the synthetic example: quiet, a tone, a louder jump, quiet.

Writes examples/demo.wav plus PGM frames, then runs the analyzer so the
committed example report always matches the current code.
"""
import math
import struct
import sys
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze

ROOT = Path(__file__).resolve().parent.parent
RATE = 16000


def synth() -> list[float]:
    samples = []
    plan = [(0.5, 0.0, 0), (2.0, 0.15, 140), (0.5, 0.7, 190), (1.0, 0.0, 0)]
    for seconds, amplitude, hz in plan:
        for i in range(int(seconds * RATE)):
            t = len(samples) / RATE
            samples.append(amplitude * math.sin(2 * math.pi * hz * t) if hz else 0.0)
    return samples


def main() -> int:
    examples = ROOT / "examples"
    frames = examples / "frames"
    frames.mkdir(parents=True, exist_ok=True)
    samples = synth()
    with wave.open(str(examples / "demo.wav"), "wb") as handle:
        handle.setnchannels(1); handle.setsampwidth(2); handle.setframerate(RATE)
        handle.writeframes(b"".join(
            struct.pack("<h", int(max(-1, min(1, s)) * 32767)) for s in samples))
    width, height = 64, 48
    for index in range(40):  # 4 seconds at 10 fps
        pixels = bytearray([200]) * (width * height)
        # A dark "head" block; it jumps sideways at 2.5 s with the volume.
        x0 = 34 if index >= 25 else 22
        for y in range(10, 34):
            for x in range(x0, x0 + 14):
                pixels[y * width + x] = 60
        (frames / f"frame-{index:05d}.pgm").write_bytes(
            f"P5\n{width} {height}\n255\n".encode() + bytes(pixels))
    return analyze.main([str(examples / "demo.wav"), "--frames", str(frames),
                         "--out", str(examples / "report")])


if __name__ == "__main__":
    raise SystemExit(main())
