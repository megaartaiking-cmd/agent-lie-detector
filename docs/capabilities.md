# Capability detection & fallbacks

| Situation | Route | Label in report |
| --- | --- | --- |
| Python + FFmpeg | Full video analysis | measured |
| Python, no FFmpeg | WAV audio analysis; frames folder if supplied | face unmeasured |
| No Python, can hear/watch | One-file manual review with timestamps | estimated, no invented numbers |
| Transcript only | Pause/hedge/topic-shift review | transcript-only |
| Nothing but a claim | Claim verification against sources | no signal review |

Rules: blank/unmeasured is never zero; never fabricate dB, Hz, or
timestamps; always name confounders (music, shadows, camera bump);
honest framing in every route — change markers, not lie detection.
