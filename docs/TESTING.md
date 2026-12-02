# Testing documentation
Run: `python3 -m unittest discover -s tests -t . -v` (17 tests, no network needed)

| Test | What it proves |
|---|---|
| test_truck_logged | "Blue Ford F150 spotted at garage" is parsed as truck / blue / Ford / F150 and logged correctly |
| test_person_detected / test_no_detection_empty | people are detected; empty scenes produce no false detections |
| test_midnight_loitering_alert | person at the gate at 00:01-00:04 raises one HIGH loitering alert at 00:03 |
| test_daytime_loiter_lower_severity | the same behaviour in daytime is only MEDIUM |
| test_dwell_resets_after_gap | a person seen an hour apart is not treated as loitering |
| test_repeat_vehicle | second entry of the same vehicle gives "entered 2 times today" |
| test_intrusion_critical | person climbing at night raises CRITICAL |
| test_telemetry_alerts | low altitude and low battery raise drone-health alerts |
| test_no_alert_normal_day | an ordinary parked truck produces no alerts |
| test_query_by_object / by_time / fts | frame index queries by object, time range and text |
| test_agent_qa | follow-up questions, objects list and summary work |
| test_scalability_10k_frames | 10,000 frames are ingested and queried correctly |
| test_ask_ai_filters_invalid_ids | Gemini answers are parsed, and hallucinated frame ids are dropped (API stubbed) |
| test_load_scenario_real_photos_with_ai_caption | real photos are captioned by the VLM and become frames (API stubbed) |

## Dynamic input and emergency scenarios
- Edit `drone_agent/sim.py` or add photos plus `my_images/manifest.csv` to change times, locations and behaviours.
- Emergency: night climbing at the fence (frame 13) must give CRITICAL; drone at 2.5 m altitude with 18% battery gives LOW and MEDIUM warnings.

## Dashboard checklist (manual / headless browser)
1. Page loads with 13 frames, 13 timeline segments, 5 alerts.
2. Clicking a timeline segment, an alert or a gallery card shows that frame in the main viewer.
3. Filter buttons narrow the gallery (truck gives 5).
4. Replay steps through frames and shows alert pop-ups.
5. Chat answers with image thumbnails and highlights matching frames in the gallery.
6. With no or an invalid API key the chat falls back to rule-based answers and says so.
