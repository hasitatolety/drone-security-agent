# Drone Security Analyst Agent (prototype)

Processes simulated drone telemetry + frame descriptions, logs objects, raises rule-based alerts,
indexes every frame in SQLite (FTS5), and answers follow-up questions.

## Documents
- `REPORT.pdf` (source `docs/REPORT.md`, rebuild: `pip install reportlab pillow && python3 docs/build_report.py`)
- `docs/architecture.png`, `docs/alert_flow.png` - design artifacts; `docs/TESTING.md` - testing documentation; `docs/VIDEO_SCRIPT.md` - demo scripts

## Quick start (dashboard + real AI)
```
python3 server.py          # open http://localhost:8000
```
**Real AI (free):** get a free key at https://aistudio.google.com/apikey, then `cp .env.example .env` and paste it in `.env`
(or `export GEMINI_API_KEY=...`). With a key: real photos are captioned by Gemini vision and questions are answered by Gemini.
Without a key everything still runs offline with rules. If you get a model error, set `GEMINI_MODEL` in `.env` to a model listed in AI Studio.
**Real photos:** put .jpg/.png files in `my_images/` (ordered by filename). Optional `my_images/manifest.csv`
(`file,time,location,altitude,battery,description`) sets telemetry; default is 1 frame/minute at the main gate. Captions are cached in `captions.json`.
`python3 make_images.py` regenerates the built-in demo frames (needs `pip install pillow`).

## Setup / Run (CLI)
Python 3.9+ (SQLite with FTS5, standard in CPython). **No third-party dependencies.**
```
python main.py                          # demo: logs, alerts, summary, Q&A
python -m unittest discover -s tests -t . -v   # QA suite
```

## Feature spec
**Value:** automated, always-on monitoring of a property: the owner gets immediate alerts for suspicious
activity and a searchable history ("show all truck events") instead of watching hours of footage.
**Requirements:** (1) log every detected object with time/location; (2) raise real-time alerts from
configurable rules (loitering, night intrusion, repeat vehicles, drone health); (3) frame-level index queryable by time/object/location/text.

## Architecture
```mermaid
flowchart LR
  S[Telemetry + Video frames<br/>sim.py] --> D[Detector / VLM adapter<br/>detector.py]
  D --> I[(SQLite frame index<br/>frames, detections, alerts, FTS5)]
  D --> A[Alert engine<br/>stateful rules, alerts.py]
  A --> I
  A --> N[Real-time alert output]
  I --> Q[Analyst agent: Q&A + summary<br/>agent.py]
```
Design decisions
- **Text frames as VLM output:** `detector.detect()` is the single seam; swap in BLIP/LLaVA/Claude-vision captions without touching downstream code.
- **SQLite + FTS5:** zero-setup, indexed by (object, minute); FTS5 gives free-text search over descriptions. Tested at 10k frames; swap for Postgres/vector DB (CLIP embeddings) at scale.
- **Stateful alert engine:** dwell tracking per (object, location) with gap-reset gives *context across frames* (loitering = dwell >= 2 min, severity escalates at night); entry counters give "entered twice today".
- **Agent:** offline rule-based router over the index; an optional `llm` callable can rephrase answers.

## AI tools used
Claude generated the initial scaffold of the detector, alert rules, index schema and tests; I reviewed and adjusted thresholds,
the dwell/gap logic and test expectations. (Edit this section with your own real workflow, screenshots and prompts.)

## Testing
`tests/test_all.py` (15 cases): truck logged correctly, person detected, empty frame, midnight loitering alert (HIGH @00:03),
daytime loiter -> MEDIUM, dwell reset after gap, repeat vehicle, night climbing -> CRITICAL, telemetry alerts,
no false alerts on normal day, time/object/FTS queries, Q&A, 10k-frame scalability.

## Limitations / next steps
Real video via OpenCV + keyframe sampling + a VLM; CLIP embeddings for semantic search; LangChain agent with tool-calling over the index;
real object tracking IDs; video summarization with an LLM; push notifications.
