"""Signal measurements for Agent Lie Detector.

Pure-standard-library measurements: sound level, pitch estimate, quiet
intervals, and grayscale frame change. Every function returns ``None``
(or raises ``ValueError`` for malformed input) instead of inventing a
reading it could not measure.
"""
from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass
class Window:
    """One measured slice of a recording."""

    t: float                 # start time, seconds
    level_dbfs: float | None  # RMS level, dB relative to full scale
    pitch_hz: float | None    # estimated fundamental, or None
    face_change: float | None = None   # mean abs. gray change, whole frame
    upper_change: float | None = None
    lower_change: float | None = None
    face_shift: float | None = None    # centroid shift, fraction of width


def _finite_samples(samples) -> list[float]:
    out = []
    for value in samples:
        number = float(value)
        if not math.isfinite(number):
            raise ValueError("audio samples must be finite numbers")
        out.append(number)
    return out


def level_dbfs(samples) -> float | None:
    """RMS level in dBFS for samples in [-1, 1]. None for empty input."""
    values = _finite_samples(samples)
    if not values:
        return None
    mean_square = sum(v * v for v in values) / len(values)
    if mean_square <= 0.0:
        return -100.0
    return max(-100.0, 10.0 * math.log10(mean_square))


def estimate_pitch(samples, sample_rate: int,
                   min_hz: float = 60.0, max_hz: float = 500.0) -> float | None:
    """Autocorrelation pitch estimate, or None when no period is clear.

    Works on any segment length: the search range is derived from the
    segment, never truncated to a fixed transform size.
    """
    values = _finite_samples(samples)
    if sample_rate <= 0 or len(values) < sample_rate // max_hz * 2:
        return None
    mean = sum(values) / len(values)
    values = [v - mean for v in values]
    energy = sum(v * v for v in values)
    if energy <= 1e-12:
        return None
    min_lag = max(1, int(sample_rate / max_hz))
    max_lag = min(len(values) - 1, int(sample_rate / min_hz))
    if max_lag <= min_lag:
        return None
    best_lag, best_score = None, 0.0
    for lag in range(min_lag, max_lag + 1):
        score = sum(values[i] * values[i + lag]
                    for i in range(len(values) - lag)) / energy
        if score > best_score:
            best_lag, best_score = lag, score
    # A weak peak is noise, not a voice. Report it as unmeasured.
    if best_lag is None or best_score < 0.35:
        return None
    return sample_rate / best_lag


def quiet_intervals(windows: list[Window], threshold_dbfs: float,
                    min_seconds: float = 0.4,
                    step_seconds: float = 0.1) -> list[dict]:
    """Merge consecutive windows at/below threshold into intervals."""
    intervals, start = [], None
    for index, window in enumerate(windows):
        quiet = (window.level_dbfs is not None
                 and window.level_dbfs <= threshold_dbfs)
        if quiet and start is None:
            start = index
        if start is not None and (not quiet or index == len(windows) - 1):
            end = index if not quiet else index + 1
            duration = (end - start) * step_seconds
            if duration >= min_seconds - 1e-9:
                intervals.append({
                    "start": round(start * step_seconds, 3),
                    "end": round(end * step_seconds, 3),
                    "duration": round(duration, 3),
                })
            start = None
    return intervals


def adaptive_quiet_threshold(windows: list[Window]) -> float | None:
    """Threshold 25 dB below the 90th-percentile level, floored at -60."""
    levels = sorted(w.level_dbfs for w in windows
                    if w.level_dbfs is not None and math.isfinite(w.level_dbfs))
    if not levels:
        return None
    p90 = levels[min(len(levels) - 1, int(0.9 * len(levels)))]
    return max(-60.0, p90 - 25.0)


def frame_change(previous: bytes, current: bytes, width: int, height: int):
    """Mean absolute gray change (whole/upper/lower) + centroid shift.

    Frames are raw 8-bit grayscale, row-major. Returns a dict of Nones
    for invalid geometry instead of crashing or truncating silently.
    """
    empty = {"face_change": None, "upper_change": None,
             "lower_change": None, "face_shift": None}
    if (not isinstance(width, int) or not isinstance(height, int)
            or isinstance(width, bool) or isinstance(height, bool)
            or width <= 0 or height <= 0
            or len(previous) != width * height
            or len(current) != width * height):
        return empty
    half = height // 2
    total = upper = lower = 0
    prev_cx = curr_cx = prev_mass = curr_mass = 0.0
    for y in range(height):
        row = y * width
        for x in range(width):
            a, b = previous[row + x], current[row + x]
            diff = abs(a - b)
            total += diff
            if y < half:
                upper += diff
            else:
                lower += diff
            # Darkness-weighted centroid: a crude head-position proxy.
            prev_cx += x * (255 - a); prev_mass += 255 - a
            curr_cx += x * (255 - b); curr_mass += 255 - b
    pixels = width * height
    shift = None
    if prev_mass > 0 and curr_mass > 0:
        shift = abs(curr_cx / curr_mass - prev_cx / prev_mass) / width
    return {
        "face_change": total / pixels,
        "upper_change": upper / max(1, half * width),
        "lower_change": lower / max(1, (height - half) * width),
        "face_shift": shift,
    }
