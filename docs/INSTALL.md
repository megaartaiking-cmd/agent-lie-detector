# Universal install — every AI agent

Agent Lie Detector is plain files: SKILL.md + AGENTS.md + Python
stdlib scripts. No API key, no paid tool, no dependencies for audio.

| Agent | Install |
| --- | --- |
| Claude Code | Copy folder to `.claude/skills/agent-lie-detector/` or install plugin via `.claude-plugin/plugin.json` |
| Claude Desktop / claude.ai | Settings -> Skills -> upload ZIP of this folder |
| Codex | Copy to `.agents/skills/agent-lie-detector/` (agents/openai.yaml included) |
| ChatGPT Work | Skills -> Add/Import ZIP; if no import, attach `agent-lie-detector-one-file.md` |
| Cursor | Copy to `.cursor/skills/agent-lie-detector/` or paste AGENTS.md rules |
| Hermes / OpenClaw | Copy to the agent skills directory; AGENTS.md is read natively |
| Gemini / Copilot / any other | Attach SKILL.md or the one-file version to the chat |
| No agent (terminal) | `python3 scripts/analyze.py clip.wav --out report` |

## Fallbacks
See docs/capabilities.md — no Python, no FFmpeg, transcript-only,
and audio-only routes all produce an honest, labeled report.

Honest framing in every install: change markers only, not lie detection, never call anyone a liar.
