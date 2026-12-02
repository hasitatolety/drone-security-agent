"""Analyst agent: ingest pipeline + natural-language Q&A + summary.
Q&A is rule-based (offline). `llm` (callable str->str) can optionally rewrite answers."""
from .detector import detect, VEHICLES
from .index import FrameIndex
from .alerts import AlertEngine

OBJ_WORDS = {"person": ["person", "people", "intruder"], **{k: [k] + v for k, v in VEHICLES.items()}}

class DroneAnalyst:
    def __init__(self, index=None, engine=None, llm=None):
        self.index = index or FrameIndex()
        self.engine = engine or AlertEngine()
        self.llm = llm
        self.logs = []
        self.last_ids = []

    def ingest(self, f):
        dets = detect(f.description)
        self.index.add_frame(f, dets)
        for d in dets:
            self.logs.append(f"{d.label} {d.activity} at {f.location}, {f.ts}.")
        alerts = self.engine.process(f, dets)
        for a in alerts: self.index.add_alert(a)
        return dets, alerts

    def run(self, frames):
        for f in frames: self.ingest(f)

    def ask(self, q):
        ql = q.lower()
        self.last_ids = []
        if "summar" in ql: return self._wrap(self.summary())
        if "alert" in ql:
            al = self.index.alerts()
            self.last_ids = sorted({x['frame_id'] for x in al})
            return self._wrap("\n".join(f"[{a['severity']}] {a['message']}" for a in al) or "No alerts.")
        if "what objects" in ql or "which objects" in ql:
            return self._wrap("Objects seen: " + ", ".join(sorted({r["label"] for r in self.index.query()})) + ".")
        obj = next((o for o, ws in OBJ_WORDS.items() if any(w in ql for w in ws)), None)
        loc = next((l for l in {f["location"] for f in self.index.frames()} if l in ql), None)
        start, end = ("00:00", "05:00") if ("night" in ql or "midnight" in ql) else (None, None)
        rows = self.index.query(obj=obj, location=loc, start=start, end=end)
        if "how many" in ql: return self._wrap(f"{len(rows)} matching detections.")
        self.last_ids = sorted({r['frame_id'] for r in rows})
        if not rows: return self._wrap("No matching events.")
        return self._wrap("\n".join(f"{r['label']} {r['activity']} at {r['location']}, {r['ts']}" for r in rows))

    def ask_ai(self, q):
        """Free-form Q&A with a real LLM (Gemini). Returns (answer, frame_ids)."""
        from . import vlm
        fr, al = self.index.frames(), self.index.alerts()
        ctx = "FRAMES:\n" + "\n".join(f"Frame {f['frame_id']} | {f['ts']} | {f['location']} | alt {f['altitude']}m | battery {f['battery']}% | {f['description']}" for f in fr)
        ctx += "\nALERTS:\n" + "\n".join(f"[{a['severity']}] frame {a['frame_id']}: {a['message']}" for a in al)
        ans, ids = vlm.answer(q, ctx)
        valid = {f["frame_id"] for f in fr}
        return ans, [i for i in ids if i in valid]

    def summary(self):
        fr, al = self.index.frames(), self.index.alerts()
        if not fr: return "No frames."
        objs = sorted({r["label"] for r in self.index.query()})
        crit = [a for a in al if a["severity"] in ("CRITICAL", "HIGH")]
        extra = f" (first: {crit[0]['message']})" if crit else ""
        return (f"{len(fr)} frames analysed ({fr[0]['ts']}-{fr[-1]['ts']}); objects: {', '.join(objs)}; "
                f"{len(al)} alerts, {len(crit)} high/critical{extra}")

    def _wrap(self, text):
        return self.llm(text) if self.llm else text
