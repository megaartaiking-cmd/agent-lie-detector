# Agent Lie Detector

**Face and voice change markers for AI agents — and for you.**

Give it a short clip of one person speaking. Every 100 milliseconds it
measures sound level, voice pitch, pauses, and (when frames are
available) how much the face region moved and whether the head shifted.
It then marks up to five moments where several things changed at once,
so you know exactly where to replay.

> **Honest framing:** this tool does **not** detect lies. No face or
> voice measurement can. It marks *changes* — a pause, a volume jump, a
> head shift — and leaves the judgment to you, the exact words, and
> independent evidence. Anyone selling you a "lie detector" that claims
> more is selling you a story.

## Quick start

No dependencies for audio analysis — Python 3.9+ standard library only.
Video input additionally uses FFmpeg if it is on your PATH.

```sh
python3 scripts/check.py                     # readiness check
python3 scripts/make_demo.py                 # synthetic example report
python3 scripts/analyze.py clip.wav --out report
python3 scripts/analyze.py interview.mp4 --out report   # needs FFmpeg
python3 scripts/analyze.py clip.wav --frames frames/ --out report
```

`--frames` takes a folder of binary PGM (P5) grayscale frames at
10 fps — the same format FFmpeg extraction produces internally.

## What you get

| File | Use it to |
| --- | --- |
| `report.html` | Offline report: level chart, moments to replay, quiet intervals |
| `timeline.csv` | Every 100 ms reading: level, pitch, face change, head shift |
| `summary.json` | Duration, peak, coverage, quiet intervals, markers |

Blank pitch/face values mean *unmeasured*, never zero. The analyzer
refuses to fabricate silence or a pitch it could not find.

## How markers are picked

A moment is marked when signals coincide: a volume rise of at least
10 dB reaching −35 dBFS or louder, a face-region change of at least
6 gray levels, a head shift of at least 5% of frame width, or a pitch
move of 25%+. Markers are at least one second apart; quiet stretches
of 0.4 s or more are listed separately. Full method:
[references/measurements.md](references/measurements.md).

## Universal — every AI agent

Works with Claude, Codex, ChatGPT, Cursor, Hermes, OpenClaw, Gemini,
Copilot, or no agent at all. Install routes: [docs/INSTALL.md](docs/INSTALL.md).
No Python / no FFmpeg / transcript-only fallbacks:
[docs/capabilities.md](docs/capabilities.md). One-file version for any
chat: [agent-lie-detector-one-file.md](agent-lie-detector-one-file.md).
Agent instructions: [AGENTS.md](AGENTS.md) + [SKILL.md](SKILL.md).
Playbooks: [interview](playbooks/interview.md),
[meeting](playbooks/meeting.md), [video-edit](playbooks/video-edit.md).

## Limits

- One speaker, facing the camera, works best. Music registers as
  pitch; shadows and camera bumps move the face track.
- Head shift is a darkness-centroid proxy, not face recognition.
  No identity, emotion, or credibility inference is performed.
- Review recordings only with permission; keep personal reports
  private. Source media never enters the report.

## Tests

```sh
python3 -m unittest discover -s tests -v
```

## License

MIT — see [LICENSE](LICENSE). Built by
[megaartaiking-cmd](https://github.com/megaartaiking-cmd).
