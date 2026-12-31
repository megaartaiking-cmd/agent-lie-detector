# Security

Agent Lie Detector runs locally. The analyzer reads the media file you
give it, writes measurements (CSV/JSON/HTML) to the output folder you
choose, and deletes any temporary files FFmpeg extraction created.
It makes no network requests and embeds no credentials, analytics, or
tracking.

## Handling recordings

- Only analyze recordings you have permission to review.
- Reports contain measurements and timestamps, never source frames or
  audio — but timestamps plus quotes can still identify a person.
  Treat personal reports as private documents.
- This tool performs no face recognition, identity matching, emotion
  inference, or credibility scoring, and must not be presented as
  doing so.

## Reporting a problem

Open a GitHub issue on this repository for bugs. For anything that
could expose a recording or report, contact the maintainer privately
through GitHub before posting details publicly.
