"""Run: python3 server.py -> http://localhost:8000   (stdlib only)"""
import json, mimetypes, threading, os
LOCK = threading.Lock()
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
from drone_agent.sim import load_scenario
from drone_agent.agent import DroneAnalyst
from drone_agent.detector import detect
from drone_agent import vlm

frames = load_scenario()
agent = DroneAnalyst(); agent.run(frames)
AI = vlm.available()
al = {}
for a in agent.index.alerts(): al.setdefault(a["frame_id"], []).append(a)
STATE = {"ai": AI, "summary": agent.summary(), "frames": [
    {"id": f.frame_id, "ts": f.ts, "location": f.location, "alt": f.altitude, "bat": f.battery, "desc": f.description,
     "img": bool(f.image), "dets": [{"obj": d.obj, "label": d.label, "act": d.activity} for d in detect(f.description)],
     "alerts": [{"sev": a["severity"], "msg": a["message"], "rule": a["rule"]} for a in al.get(f.frame_id, [])]} for f in sorted(frames, key=lambda f: f.ts)]}
IMG = {f.frame_id: f.image for f in frames if f.image}

def ask(q):
    with LOCK:
        return _ask(q)

def _ask(q):
    if AI:
        try:
            ans, ids = agent.ask_ai(q); return {"answer": ans, "ids": ids, "mode": "gemini"}
        except Exception as e:
            print("AI error, using rules:", e); err = str(e)[:120]
    else: err = ""
    r = agent.ask(q)
    return {"answer": r, "ids": agent.last_ids, "mode": "rules", "note": err}

class H(BaseHTTPRequestHandler):
    def send(self, body, ctype):
        self.send_response(200); self.send_header("Content-Type", ctype); self.send_header("Cache-Control", "no-store")
        self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/api/state": self.send(json.dumps(STATE).encode(), "application/json")
        elif u.path == "/ask": self.send(json.dumps(ask(parse_qs(u.query).get("q", [""])[0])).encode(), "application/json")
        elif u.path.startswith("/img/") and u.path[5:].isdigit() and int(u.path[5:]) in IMG:
            p = IMG[int(u.path[5:])]; self.send(open(p, "rb").read(), mimetypes.guess_type(p)[0] or "image/jpeg")
        elif u.path == "/": self.send(open("static/index.html", "rb").read(), "text/html; charset=utf-8")
        else: self.send_error(404)
    def log_message(self, *a): pass

print(f"AI mode: {'Gemini' if AI else 'offline rules (set GEMINI_API_KEY for real AI)'}")
PORT = int(os.environ.get("PORT", 8000))
print(f"Open http://localhost:{PORT}  (Ctrl+C to stop)")
ThreadingHTTPServer(("0.0.0.0", PORT), H).serve_forever()
