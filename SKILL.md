---
name: agent-lie-detector
description: Mark face and voice changes in a short speaking clip — pauses, volume jumps, pitch moves, head shifts — with timestamps to replay. Change markers only; never lie detection or credibility judgments.
---

# Agent Lie Detector

Help the user review a 10–20 second clip of one person speaking by
pointing at the moments where their face or voice changed, so the user
can replay those seconds and judge the words against evidence.

## Honest framing (non-negotiable)

- This skill does **not** detect lies, deception, emotion, or
  credibility. Never present a marker as evidence that someone lied.
- Describe only what changed ("volume rose 12 dB at 3.1 s after a
  0.6 s pause"), then invite replay and fact-checking of the claim.
- If the user asks "is this person lying?", explain the limit plainly
  and offer the change report plus claim verification instead.

## Universal capability detection

Works in every agent. First detect: Python available? FFmpeg?
Can you hear/watch? Transcript only? Follow docs/capabilities.md
fallbacks; label estimated/unmeasured honestly, never invent
dB/Hz/timestamps. Playbooks: playbooks/interview.md,
playbooks/meeting.md, playbooks/video-edit.md.

## Workflow

1. Confirm the user has permission to review the recording. Keep
   personal reports private; source frames/audio stay out of reports.
2. Run `python3 scripts/check.py` once to verify the environment.
3. Analyze: `python3 scripts/analyze.py <clip.wav|video> --out <dir>`
   (video needs FFmpeg; WAV works with the standard library alone).
   Add `--frames <dir>` for 10 fps PGM frames when available.
4. Read `summary.json`. Report duration, coverage, quiet intervals,
   and each marker with its timestamp and reasons.
5. If you can hear the clip or have a timestamped transcript, quote
   the exact words around each marker and compare them with the
   question asked. Mark anything you could not measure as unmeasured.
6. Deliver `report.html`, `timeline.csv`, and `summary.json`.

## Reading the numbers

- Level is RMS dBFS per 100 ms; pitch is an autocorrelation estimate
  (blank = unmeasured, not zero). See `references/measurements.md`.
- Music can register as pitch; shadows and camera bumps move the face
  track. Name these confounders when a marker looks odd.
- Prefer the take before music/effects were added, one speaker facing
  the camera, for the cleanest readings.
