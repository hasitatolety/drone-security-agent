# SkyGuard - Drone Security Analyst Agent
## Project report - AI Engineer assignment

## 1. Problem and approach
A docked drone patrols a fixed property every day. The goal is an agent that turns its telemetry and camera frames into (a) a log of what was seen, (b) immediate security alerts, and (c) a searchable frame-by-frame history. I built the pipeline end to end: frames are captioned by a vision-language model, parsed into structured detections, indexed in a database, checked by a stateful rule engine, and exposed through a live dashboard with a natural-language question box.

## 2. Feature spec
**Value to the property owner:** automated, always-on monitoring. The owner is told immediately when something suspicious happens (for example a person loitering at the gate at midnight) and can later ask questions such as "show all truck events" instead of watching hours of footage.

**Key requirements**
- R1 - Log every detected person or vehicle with time, location and activity.
- R2 - Raise real-time alerts from configurable rules (loitering, night intrusion, repeat vehicles, drone health).
- R3 - Index every frame so it can be queried by time, object, location or free text.
- R4 (bonus) - Summarise the patrol in one sentence and answer follow-up questions.

## 3. Architecture
![System architecture](docs/architecture.png)

Data flow: simulated telemetry and camera frames enter the VLM adapter. A caption such as "Blue Ford F150 entering via main gate" goes to the detector, which extracts object type, colour, make and action. Detections are stored in the SQLite index and, in parallel, evaluated by the alert engine. The dashboard reads the state through `/api/state`; the analyst agent answers questions by querying the same index.

## 4. Assumptions
- Telemetry (time, location, altitude, battery) is simulated; one frame per minute unless a manifest says otherwise.
- Night is 22:00-05:00. Loitering means 2 or more minutes at one location, or an explicit "loitering" caption.
- Only people and vehicles matter for security; other objects are ignored.
- The demo day is a hand-written 13-frame scenario with generated images. Real photos placed in `my_images/` are captioned by Gemini.
- The free Gemini tier is sufficient for a prototype; a model name may need updating via `GEMINI_MODEL`.

## 5. Tool choices and justification
- **Gemini vision API (free tier) instead of a local BLIP/CLIP model:** BLIP produces short generic captions and needs a multi-GB download and a GPU for speed; CLIP embeds images but does not describe them. A hosted instruction-following VLM can be told exactly what to describe (vehicle colour and make, action, place), which makes the captions directly usable by the rules. Trade-off: network dependency and rate limits, so the system falls back to typed descriptions and keyword Q&A when no key is available.
- **SQLite with FTS5:** zero setup, indexed by object and time, plus full-text search over frame descriptions. Sufficient for a single property; a vector database (CLIP embeddings) would be the next step for semantic image search.
- **Deterministic rule engine for alerts:** alerts must be explainable and predictable. The AI is used for perception and for answering questions, not for deciding whether to raise an alarm.
- **Python standard library only for the server:** keeps setup to one command and avoids dependency problems.

## 6. Alert logic
![Alert decision flow](docs/alert_flow.png)

The engine keeps a track per (object, location). If the same object is seen again within 3 minutes the dwell time grows; a new track starts after a longer gap. This is how the agent uses context across frames: a single frame of a person is normal, but the same person for two minutes at midnight is a HIGH loitering alert. Vehicle entry counts give messages such as "Blue Ford F150 Truck entered 2 times today".

## 7. Results
Example log and alert output from the demo day:
- LOG: Blue Ford F150 Truck spotted at garage, 12:00.
- ALERT [HIGH]: Person loitering at main gate, 00:03.
- ALERT [INFO]: Blue Ford F150 Truck entered 2 times today, 16:45.
- ALERT [CRITICAL]: Person climbing at fence, 23:30.
- Summary: 13 frames analysed (00:01-23:30); objects: Blue Ford F150 Truck, Person, Red Sedan, Van; 5 alerts, 2 high/critical.

![Dashboard with a loitering alert](docs/dashboard_alert.png)

![Critical intrusion frame](docs/dashboard_critical.png)

Indexed frames are queryable by time, object, location or text. The chat answers with the matching frames:

![Chat query with matching frames](docs/chat_query.png)

Videos: see section 12.

## 8. Testing
17 automated tests (`python3 -m unittest discover -s tests -t . -v`) cover detection, every alert rule, severity at night versus day, dwell reset, queries, the Q&A agent, the 10,000-frame scalability case, and the AI layer (Gemini replaced by a stub so tests run offline). The dashboard was also exercised in a headless Chromium browser: all frames render, timeline, filters, replay, alert clicks and chat all work. Details are in `docs/TESTING.md`.

## 9. Scalability
Ingesting 10,000 frames (detection, indexing and alert evaluation) takes about 0.3 seconds. An object-and-time query over those frames takes about 3 ms, and a full-text search about 17 ms. The alert engine is O(1) per detection thanks to dictionary-based tracks, so cost grows linearly with frame count.

## 10. Bonus features
- One-sentence patrol summary (header of the dashboard and `agent.summary()`).
- Follow-up questions in natural language, answered by Gemini over the index with matching frames shown; keyword-based fallback offline.

## 11. How AI tools were used
Claude (chat) generated the first version of the project: detector, alert rules, index schema, tests and the dashboard. I ran and reviewed the output, and AI-assisted debugging fixed real issues I hit while testing: a reserved JavaScript name (`top`) that stopped the dashboard from loading, and a SQLite thread-safety error in the web server. I tuned the thresholds (2-minute loitering, 22:00-05:00 night) and the caption prompt so the vision model's output matches what the detector expects. Gemini itself is the runtime AI: it captions photos and answers questions.

## 12. Limitations and what I would do next
- Real video: sample keyframes with OpenCV and caption them in batches.
- Semantic image search with CLIP embeddings in a vector database.
- Real object tracking IDs so the same person or truck is matched across frames.
- A LangChain or tool-calling agent that queries the index with structured filters instead of stuffing all frames into the prompt.
- Push notifications (SMS, email) and live telemetry from the dock.
- Validate caption accuracy on a labelled set of property images.

## 13. Videos
| Video | Content | Link |
|---|---|---|
| 1 | Pipeline: frames, captions, logs, alerts | ADD LINK |
| 2 | Indexing, dashboard and live queries | ADD LINK |
| 3 | Testing and scalability | ADD LINK |
