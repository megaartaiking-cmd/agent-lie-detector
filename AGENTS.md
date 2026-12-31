# AGENTS.md — Agent Lie Detector

Universal instructions for any AI agent using this repo.

## What this is
Face/voice **change markers** for a short speaking clip: pauses,
volume jumps, pitch moves, head shifts, with timestamps to replay.

## Non-negotiable honest framing
- This does NOT detect lies, deception, emotion, or credibility.
- Never call a person a liar from meter readings.
- Describe only what changed; judgment comes from exact words +
  independent evidence.
- If asked "is he lying?", explain the limit, offer change report +
  claim verification.

## Capability detection (do this first)
1. Can you run Python 3.9+? -> `python3 scripts/check.py`, then
   `python3 scripts/analyze.py <clip> --out report`
2. Video file but no FFmpeg? -> ask for WAV/MP3-converted audio, or
   extract audio with any tool you have; analyze audio-only and say
   face track is unmeasured.
3. No Python at all? -> use `agent-lie-detector-one-file.md`
   workflow: watch/listen or read transcript, mark pauses and
   audible/visible changes manually with timestamps, label every
   number as estimated/unmeasured. Never invent dB/Hz values.
4. Transcript only? -> mark long pauses (if timestamps exist),
   hedges, topic shifts, unanswered questions; label as
   transcript-only review, no face/voice measurements.

## Workflow
Permission first -> analyze -> read summary.json -> quote exact
words around markers if transcript/audio available -> name
confounders (music, shadows, camera bump) -> deliver report.html,
timeline.csv, summary.json. Keep personal reports private; source
media never enters the report.

## Playbooks
- Interview review: playbooks/interview.md
- Meeting review: playbooks/meeting.md
- Video-edit review: playbooks/video-edit.md

## Tests
`python3 -m unittest discover -s tests -v`
