"""Agent Lie Detector analyzer.

Reads a WAV file (and optionally a video via FFmpeg, or a folder of
PGM frames), measures face/voice changes every 100 ms, and writes a
timeline CSV, a summary JSON, and an offline HTML report.

It marks moments worth replaying. It does not detect lies.
"""
from __future__ import annotations

import argparse
import csv
import html
import json
import math
import shutil
import struct
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from signals import (Window, adaptive_quiet_threshold, estimate_pitch,
                     frame_change, level_dbfs, quiet_intervals)

STEP = 0.1  # seconds per measurement window


def read_wav(path: Path):
    """Return (mono float samples in [-1,1], sample_rate)."""
    with wave.open(str(path), "rb") as handle:
        channels, width = handle.getnchannels(), handle.getsampwidth()
        rate, frames = handle.getframerate(), handle.readframes(handle.getnframes())
    if width == 1:
        raw = [(b - 128) / 128.0 for b in frames]
    elif width == 2:
        count = len(frames) // 2  # tolerate a truncated final byte
        raw = [v / 32768.0 for v in struct.unpack(f"<{count}h", frames[:count * 2])]
    elif width == 4:
        count = len(frames) // 4
        raw = [v / 2147483648.0
               for v in struct.unpack(f"<{count}i", frames[:count * 4])]
    else:
        raise ValueError(f"unsupported WAV sample width: {width} bytes")
    if channels > 1:
        raw = [sum(raw[i:i + channels]) / channels
               for i in range(0, len(raw) - channels + 1, channels)]
    return raw, rate


def read_pgm(path: Path):
    """Read a binary (P5) PGM. Returns (pixels bytes, width, height)."""
    data = path.read_bytes()
    tokens, index = [], 0
    while len(tokens) < 4:
        while index < len(data) and chr(data[index]).isspace():
            index += 1
        if data[index:index + 1] == b"#":
            index = data.index(b"\n", index)
            continue
        end = index
        while end < len(data) and not chr(data[end]).isspace():
            end += 1
        tokens.append(data[index:end]); index = end
    if tokens[0] != b"P5":
        raise ValueError(f"{path.name}: only binary P5 PGM frames are supported")
    width, height, maxval = int(tokens[1]), int(tokens[2]), int(tokens[3])
    pixels = data[index + 1:index + 1 + width * height]
    if maxval != 255 or len(pixels) != width * height:
        raise ValueError(f"{path.name}: expected 8-bit PGM with full raster")
    return pixels, width, height


def extract_with_ffmpeg(media: Path, work: Path):
    """Extract mono WAV + 10 fps grayscale frames from a video file."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise ValueError("video input needs FFmpeg on PATH; "
                         "or supply a WAV file / PGM frames folder")
    wav_path = work / "audio.wav"
    subprocess.run([ffmpeg, "-v", "error", "-y", "-i", str(media),
                    "-vn", "-ac", "1", "-ar", "16000", str(wav_path)],
                   check=True)
    frames_dir = work / "frames"; frames_dir.mkdir()
    subprocess.run([ffmpeg, "-v", "error", "-y", "-i", str(media),
                    "-vf", "fps=10,scale=160:-2,format=gray",
                    str(frames_dir / "frame-%05d.pgm")], check=True)
    return wav_path, frames_dir


def measure(samples, rate, frames) -> list[Window]:
    """frames: list of (pixels, width, height) at 10 fps, may be empty."""
    per_window = max(1, int(rate * STEP))
    windows = []
    previous = None
    for index in range(0, max(1, len(samples)), per_window):
        chunk = samples[index:index + per_window]
        if not chunk:
            break
        window = Window(t=round(index / rate, 3),
                        level_dbfs=level_dbfs(chunk),
                        pitch_hz=estimate_pitch(chunk, rate))
        frame_index = len(windows)
        if frame_index < len(frames):
            pixels, width, height = frames[frame_index]
            if previous is not None:
                change = frame_change(previous, pixels, width, height)
                window.face_change = change["face_change"]
                window.upper_change = change["upper_change"]
                window.lower_change = change["lower_change"]
                window.face_shift = change["face_shift"]
            previous = pixels
        windows.append(window)
    return windows


def pick_markers(windows: list[Window], limit: int = 5) -> list[dict]:
    """Rank moments where several signals change at once."""
    scored = []
    for i in range(1, len(windows)):
        now, before = windows[i], windows[i - 1]
        reasons, score = [], 0.0
        if None not in (now.level_dbfs, before.level_dbfs):
            jump = now.level_dbfs - before.level_dbfs
            if jump >= 10 and now.level_dbfs >= -35:
                reasons.append(f"volume rose {jump:.1f} dB")
                score += min(jump, 25)  # silence→sound must not swamp rank
            elif jump <= -10 and before.level_dbfs >= -35:
                reasons.append(f"volume fell {abs(jump):.1f} dB")
                score += min(abs(jump), 25) * 0.6
        if now.face_change is not None and now.face_change >= 6:
            reasons.append(f"face region changed {now.face_change:.1f} gray levels")
            score += now.face_change
        if now.face_shift is not None and now.face_shift >= 0.05:
            reasons.append(f"head position shifted {now.face_shift:.0%} of frame width")
            score += now.face_shift * 100
        if now.pitch_hz and before.pitch_hz:
            ratio = now.pitch_hz / before.pitch_hz
            if ratio >= 1.25 or ratio <= 0.8:
                reasons.append(f"pitch moved {before.pitch_hz:.0f}→{now.pitch_hz:.0f} Hz")
                score += 5
        if reasons:
            scored.append({"t": now.t, "score": round(score, 2),
                           "reasons": reasons})
    scored.sort(key=lambda m: -m["score"])
    chosen = []
    for marker in scored:
        if all(abs(marker["t"] - c["t"]) >= 1.0 for c in chosen):
            chosen.append(marker)
        if len(chosen) >= limit:
            break
    return sorted(chosen, key=lambda m: m["t"])


def summarize(windows: list[Window]) -> dict:
    if not windows:
        raise ValueError("no measurement windows: input is empty")
    threshold = adaptive_quiet_threshold(windows)
    levels = [w.level_dbfs for w in windows if w.level_dbfs is not None]
    return {
        "duration_seconds": round(windows[-1].t + STEP, 3),
        "windows": len(windows),
        "step_seconds": STEP,
        "peak_dbfs": round(max(levels), 2) if levels else None,
        "pitch_coverage": round(
            sum(1 for w in windows if w.pitch_hz) / len(windows), 3),
        "face_coverage": round(
            sum(1 for w in windows if w.face_change is not None)
            / len(windows), 3),
        "quiet_threshold_dbfs": (round(threshold, 2)
                                 if threshold is not None else None),
        "quiet_intervals": (quiet_intervals(windows, threshold, step_seconds=STEP)
                            if threshold is not None else []),
        "markers": pick_markers(windows),
        "note": "Change markers only. This tool does not detect lies; "
                "replay each moment and check claims against evidence.",
    }


def write_outputs(windows, summary, out: Path, title: str) -> None:
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "timeline.csv", "w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["t", "level_dbfs", "pitch_hz", "face_change",
                         "upper_change", "lower_change", "face_shift"])
        for w in windows:
            writer.writerow([w.t] + [
                "" if v is None else round(v, 3) for v in (
                    w.level_dbfs, w.pitch_hz, w.face_change,
                    w.upper_change, w.lower_change, w.face_shift)])
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    rows = "".join(
        f"<tr><td>{m['t']:.1f}s</td><td>{html.escape('; '.join(m['reasons']))}</td></tr>"
        for m in summary["markers"]) or "<tr><td colspan=2>No strong changes marked.</td></tr>"
    quiet = "".join(
        f"<li>{q['start']:.1f}–{q['end']:.1f}s ({q['duration']:.1f}s)</li>"
        for q in summary["quiet_intervals"]) or "<li>None</li>"
    bars = "".join(
        f'<div class="bar" style="height:{max(2, min(100, (w.level_dbfs or -100) + 100))}%">'
        f"<span>{w.t:.1f}s {'' if w.level_dbfs is None else f'{w.level_dbfs:.0f} dB'}</span></div>"
        for w in windows)
    (out / "report.html").write_text(f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>{html.escape(title)} — change report</title>
<style>body{{font-family:system-ui,sans-serif;margin:2rem;max-width:60rem}}
.bars{{display:flex;align-items:flex-end;gap:1px;height:10rem;background:#111;padding:.5rem}}
.bar{{flex:1;background:#2dd4bf;position:relative;min-width:2px}}
.bar span{{display:none;position:absolute;bottom:100%;background:#000;color:#fff;
padding:.1rem .3rem;font-size:.7rem;white-space:nowrap}}
.bar:hover span{{display:block}}table{{border-collapse:collapse}}
td,th{{border:1px solid #ccc;padding:.4rem .8rem;text-align:left}}</style></head>
<body><h1>{html.escape(title)}</h1>
<p><strong>Change markers, not lie detection.</strong> Replay each marked
moment in the original recording and check the words against evidence.</p>
<p>Duration {summary['duration_seconds']}s · peak {summary['peak_dbfs']} dBFS ·
pitch coverage {summary['pitch_coverage']:.0%} ·
face coverage {summary['face_coverage']:.0%}</p>
<h2>Sound level per 100 ms</h2><div class="bars">{bars}</div>
<h2>Moments to replay</h2><table><tr><th>Time</th><th>What changed</th></tr>{rows}</table>
<h2>Quiet intervals</h2><ul>{quiet}</ul>
</body></html>\n""")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="WAV file, or video file (needs FFmpeg)")
    parser.add_argument("--frames", help="folder of P5 PGM frames at 10 fps")
    parser.add_argument("--out", default="agent-lie-detector-report")
    args = parser.parse_args(argv)
    source = Path(args.input)
    if not source.is_file():
        parser.error(f"input not found: {source}")
    try:
        with tempfile.TemporaryDirectory() as tmp:
            frames_dir = Path(args.frames) if args.frames else None
            if source.suffix.lower() == ".wav":
                wav_path = source
            else:
                wav_path, extracted = extract_with_ffmpeg(source, Path(tmp))
                frames_dir = frames_dir or extracted
            samples, rate = read_wav(wav_path)
            frames = []
            if frames_dir:
                frames = [read_pgm(p) for p in sorted(frames_dir.glob("*.pgm"))]
            windows = measure(samples, rate, frames)
            summary = summarize(windows)
            write_outputs(windows, summary, Path(args.out), source.name)
    except (ValueError, wave.Error, subprocess.CalledProcessError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    print(f"{len(windows)} windows, {len(summary['markers'])} markers → {args.out}/"
          " (report.html, timeline.csv, summary.json)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
