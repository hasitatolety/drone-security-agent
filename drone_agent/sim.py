"""Simulated telemetry + 'VLM' frame descriptions (text stands in for video frames)."""
from dataclasses import dataclass

@dataclass
class Frame:
    frame_id: int
    ts: str          # "HH:MM"
    location: str
    altitude: float
    battery: int
    description: str
    image: str = ""

import os, csv, json

def _mk(rows):
    fr = [Frame(i + 1, *r) for i, r in enumerate(rows)]
    for f in fr:
        p = f"images/{f.frame_id}.jpg"
        f.image = p if os.path.exists(p) else ""
    return fr

def default_scenario():
    return _mk([
        ("00:01", "main gate", 12.0, 90, "Person standing near main gate, hood up"),
        ("00:02", "main gate", 12.0, 89, "Person standing near main gate, looking at camera"),
        ("00:03", "main gate", 12.0, 89, "Person loitering at main gate"),
        ("00:04", "main gate", 12.0, 88, "Person loitering at main gate"),
        ("00:05", "perimeter", 15.0, 87, "Empty road, no activity"),
        ("09:10", "main gate", 12.0, 80, "Blue Ford F150 entering via main gate"),
        ("09:12", "garage", 10.0, 79, "Blue Ford F150 parked at garage"),
        ("12:00", "garage", 10.0, 70, "Blue Ford F150 spotted at garage"),
        ("14:30", "main gate", 12.0, 60, "Blue Ford F150 leaving via main gate"),
        ("16:45", "main gate", 12.0, 52, "Blue Ford F150 entering via main gate"),
        ("17:00", "backyard", 8.0, 50, "Red sedan parked at backyard"),
        ("17:05", "garage", 2.5, 18, "Delivery van parked at garage"),
        ("23:30", "fence", 11.0, 40, "Person climbing fence at fence line"),
    ])


def load_scenario(folder="my_images"):
    """Real photos in my_images/ -> frames captioned by Gemini (if key set). Else the built-in demo."""
    exts = (".jpg", ".jpeg", ".png")
    files = sorted(f for f in os.listdir(folder) if f.lower().endswith(exts)) if os.path.isdir(folder) else []
    if not files: return default_scenario()
    from . import vlm
    meta = {}
    mp = os.path.join(folder, "manifest.csv")      # optional: file,time,location,altitude,battery,description
    if os.path.exists(mp):
        meta = {r["file"]: r for r in csv.DictReader(open(mp))}
    cache = json.load(open("captions.json")) if os.path.exists("captions.json") else {}
    frames = []
    for i, fn in enumerate(files):
        p, m = os.path.join(folder, fn), meta.get(fn, {})
        desc = m.get("description") or cache.get(fn)
        if not desc and vlm.available():
            try: desc = cache[fn] = vlm.caption(p); print("captioned", fn, "->", desc)
            except Exception as e: print("caption failed:", fn, e)
        h, mm = divmod(1 + i, 60)
        frames.append(Frame(i + 1, m.get("time") or f"{h:02d}:{mm:02d}", m.get("location") or "main gate",
                            float(m.get("altitude") or 12), int(m.get("battery") or max(15, 95 - 3 * i)),
                            desc or "Unknown scene", p))
    json.dump(cache, open("captions.json", "w"), indent=1)
    return frames
