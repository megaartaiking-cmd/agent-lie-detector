# Measurements and thresholds

Every reading covers a 100 ms window. A blank value means the signal
could not be measured in that window — it is never a hidden zero.

| Reading | Method | Notes |
| --- | --- | --- |
| `level_dbfs` | RMS of mono samples, dB relative to full scale, floored at −100 | NaN/Inf samples are rejected, not read as silence |
| `pitch_hz` | Autocorrelation over 60–500 Hz; peak must reach 0.35 normalized correlation | Segment length never truncates the search; weak peaks are unmeasured |
| `face_change` | Mean absolute gray-level difference vs. previous frame (whole frame) | Upper/lower halves reported separately |
| `face_shift` | Darkness-weighted centroid movement, fraction of frame width | A head-position proxy, not face recognition |

## Markers

A window becomes a candidate when any of these fire; candidates are
scored by combined magnitude, kept at least 1 s apart, top five kept:

- volume rise ≥ 10 dB reaching ≥ −35 dBFS (falls score lower)
- face-region change ≥ 6 gray levels
- head shift ≥ 5% of frame width
- pitch ratio ≥ 1.25 or ≤ 0.8 versus the previous window

## Quiet intervals

Threshold is adaptive: 25 dB below the 90th-percentile level, floored
at −60 dBFS. Consecutive windows at/below threshold merge; intervals
shorter than 0.4 s are dropped.

## Confounders

Music and tones register as pitch. Shadows, auto-exposure, and camera
bumps move the face track. A second speaker invalidates pitch and
pause reading. Always replay the original seconds before concluding
anything — and check the *claim* against evidence, not the person
against the meter.
