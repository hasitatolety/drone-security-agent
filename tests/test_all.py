import unittest
from drone_agent.sim import default_scenario, Frame
from drone_agent.detector import detect
from drone_agent.agent import DroneAnalyst

def run(frames):
    a = DroneAnalyst(); a.run(frames); return a

class T(unittest.TestCase):
    def setUp(self): self.a = run(default_scenario())
    def msgs(self): return [x["message"] for x in self.a.index.alerts()]

    def test_truck_logged(self):
        d = detect("Blue Ford F150 spotted at garage")[0]
        self.assertEqual((d.obj, d.color, d.make, d.model), ("truck", "blue", "Ford", "F150"))
        self.assertIn("Blue Ford F150 Truck spotted at garage, 12:00.", self.a.logs)
    def test_person_detected(self): self.assertEqual(detect("Person standing")[0].obj, "person")
    def test_no_detection_empty(self): self.assertEqual(detect("Empty road, no activity"), [])
    def test_midnight_loitering_alert(self):
        al = [x for x in self.a.index.alerts() if x["rule"] == "loitering"]
        self.assertEqual(len(al), 1); self.assertEqual(al[0]["severity"], "HIGH")
        self.assertEqual(al[0]["ts"], "00:03")
    def test_daytime_loiter_lower_severity(self):
        a = run([Frame(1, "12:00", "gate", 12, 90, "Person standing"), Frame(2, "12:03", "gate", 12, 90, "Person standing")])
        self.assertEqual(a.index.alerts()[0]["severity"], "MEDIUM")
    def test_repeat_vehicle(self): self.assertTrue(any("entered 2 times" in m for m in self.msgs()))
    def test_intrusion_critical(self): self.assertIn("CRITICAL", [x["severity"] for x in self.a.index.alerts()])
    def test_telemetry_alerts(self):
        r = [x["rule"] for x in self.a.index.alerts()]
        self.assertIn("low_altitude", r); self.assertIn("low_battery", r)
    def test_no_alert_normal_day(self):
        a = run([Frame(1, "12:00", "garage", 10, 90, "Blue Ford F150 parked at garage")]); self.assertEqual(a.index.alerts(), [])
    def test_dwell_resets_after_gap(self):
        a = run([Frame(1, "12:00", "gate", 12, 90, "Person walking"), Frame(2, "13:00", "gate", 12, 90, "Person walking")])
        self.assertEqual(a.index.alerts(), [])
    def test_query_by_object(self): self.assertEqual(len(self.a.index.query(obj="truck")), 5)
    def test_query_by_time(self): self.assertEqual({r["ts"] for r in self.a.index.query(obj="person", start="00:00", end="00:02")}, {"00:01", "00:02"})
    def test_fts(self): self.assertEqual(len(self.a.index.search_frames("garage")), 3)
    def test_agent_qa(self):
        self.assertIn("garage", self.a.ask("show all truck events"))
        self.assertIn("Person", self.a.ask("what objects were seen?"))
        self.assertIn("alerts", self.a.ask("summary"))
    def test_scalability_10k_frames(self):
        fr = [Frame(i + 1, f"{(i // 60) % 24:02d}:{i % 60:02d}", "gate", 12, 90, "Blue Ford F150 parked at garage") for i in range(10000)]
        self.assertEqual(len(run(fr).index.query(obj="truck")), 10000)


class AITests(unittest.TestCase):
    def test_ask_ai_filters_invalid_ids(self):
        from drone_agent import vlm
        a = run(default_scenario()); old = vlm._call
        vlm._call = lambda parts, json_mode=False: '{"answer": "Truck seen 5 times", "frame_ids": [6, 7, 999]}'
        try: ans, ids = a.ask_ai("trucks?")
        finally: vlm._call = old
        self.assertEqual((ans, ids), ("Truck seen 5 times", [6, 7]))
    def test_load_scenario_real_photos_with_ai_caption(self):
        import os, tempfile
        from drone_agent import vlm
        from drone_agent.sim import load_scenario
        d = tempfile.mkdtemp(); open(os.path.join(d, "a.jpg"), "wb").write(b"x")
        old = (vlm.caption, vlm.available); vlm.caption = lambda p: "Person loitering at main gate"; vlm.available = lambda: True
        cwd = os.getcwd(); os.chdir(tempfile.mkdtemp()); os.makedirs("p"); open("p/a.jpg", "wb").write(b"x")
        try: fr = load_scenario("p")
        finally: vlm.caption, vlm.available = old; os.chdir(cwd)
        self.assertEqual(fr[0].description, "Person loitering at main gate"); self.assertTrue(fr[0].image.endswith("a.jpg"))

if __name__ == "__main__": unittest.main()
