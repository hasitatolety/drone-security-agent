# Video scripts (record with your own voiceover - QuickTime: File > New Screen Recording)
Do not show .env or your API key on screen.

## Video 1 - Pipeline (about 3 min)
1. (20s) "This is SkyGuard, a drone security analyst agent. A docked drone patrols a property; I process its telemetry and camera frames into logs, alerts and a searchable history." Show docs/architecture.png.
2. (40s) Terminal: `python3 server.py`. Say the AI mode line: frames are captioned by Gemini vision when photos are in my_images/.
3. (60s) Dashboard: click frame 3, read the caption, point to the detection chips and the HIGH loitering alert. Say why: same person for over 2 minutes, at night.
4. (40s) Click Replay; narrate alerts popping up. Show frame 13 (critical intrusion).
5. (20s) Show docs/alert_flow.png and explain the rule logic.

## Video 2 - Indexing, dashboard, live queries (about 3 min)
1. (40s) Show the frame index gallery and filters (truck gives 5 frames). Explain SQLite plus FTS5: every frame, detection and alert is stored with time, location and object.
2. (90s) Chat: ask `show all truck events`, `any suspicious activity at night?`, `what objects were seen?`, `how many alerts?`. Point out thumbnails and green highlights, and the "Gemini AI" tag.
3. (30s) Header: read the one-sentence AI summary (bonus feature).
4. (20s) Say what you would add: CLIP semantic search, LangChain tool-calling agent.

## Video 3 - Testing and scalability (about 2 min)
1. (60s) Terminal: `python3 -m unittest discover -s tests -t . -v`. Walk through midnight loitering, daytime severity, dwell reset, intrusion, and the AI tests with a stubbed API.
2. (30s) Scalability: 10,000 frames ingest in about 0.3 s; query about 3 ms.
3. (30s) Limitations and improvements, and how Claude helped (scaffold, tests, debugging) versus what you tuned yourself.
