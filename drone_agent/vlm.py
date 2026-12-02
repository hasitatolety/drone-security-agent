"""Real AI via Google Gemini free-tier REST API (stdlib only). Key: env GEMINI_API_KEY or .env file."""
import os, json, base64, mimetypes, urllib.request

def _key():
    k = os.environ.get("GEMINI_API_KEY")
    if not k and os.path.exists(".env"):
        for line in open(".env"):
            if line.startswith("GEMINI_API_KEY="): k = line.split("=", 1)[1].strip().strip("\"'")
    return k or ""

def available(): return bool(_key())

def _call(parts, json_mode=False):
    model = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
    body = {"contents": [{"parts": parts}]}
    if json_mode: body["generationConfig"] = {"responseMimeType": "application/json"}
    req = urllib.request.Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        json.dumps(body).encode(), {"Content-Type": "application/json", "x-goog-api-key": _key()})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)["candidates"][0]["content"]["parts"][0]["text"].strip()

CAPTION_PROMPT = ("You are the camera of a security drone. In ONE short sentence describe what is visible: "
    "people, vehicles (color, make/model if recognisable) and their action (standing, loitering, climbing, entering, "
    "leaving, parked, walking) plus the place (main gate, garage, fence, backyard). Example: 'Blue Ford F150 entering via main gate'. "
    "If nothing notable: 'Empty road, no activity'.")

def caption(path):
    mime = mimetypes.guess_type(path)[0] or "image/jpeg"
    data = base64.b64encode(open(path, "rb").read()).decode()
    return _call([{"text": CAPTION_PROMPT}, {"inline_data": {"mime_type": mime, "data": data}}]).strip(" \n\"'")

def answer(question, context):
    prompt = ("You are a drone security analyst. Answer ONLY from the data below, concisely (max 3 sentences). "
              'Return JSON: {"answer": "...", "frame_ids": [ints of frames that support your answer]}.\n\n'
              f"{context}\n\nQuestion: {question}")
    txt = _call([{"text": prompt}], json_mode=True)
    d = json.loads(txt.replace("```json", "").replace("```", ""))
    return str(d.get("answer", "")), [int(i) for i in d.get("frame_ids", []) if str(i).isdigit()]
