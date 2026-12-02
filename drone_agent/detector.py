"""Turns a frame description into structured detections (swap for a real VLM)."""
import re
from dataclasses import dataclass

COLORS = ["blue", "red", "white", "black", "silver", "green", "yellow"]
VEHICLES = {"truck": ["f150", "truck", "pickup"], "van": ["van"], "sedan": ["sedan"],
            "car": ["car"], "motorcycle": ["motorcycle", "bike"]}
MAKES = ["ford", "toyota", "honda", "tesla", "chevrolet"]
ACTIVITIES = ["loitering", "standing", "climbing", "entering", "leaving", "parked",
              "spotted", "walking", "running"]

@dataclass
class Detection:
    obj: str            # person | truck | van | ...
    color: str
    make: str
    model: str
    activity: str
    @property
    def key(self):      # identity used for cross-frame tracking
        if self.obj == "person": return "person"
        return " ".join(x for x in (self.color, self.make, self.model, self.obj) if x)
    @property
    def label(self):
        return self.key.title() if self.obj == "person" else " ".join(
            x for x in (self.color.title(), self.make, self.model, self.obj.title()) if x)

def detect(description: str):
    d = description.lower()
    out = []
    act = next((a for a in ACTIVITIES if a in d), "present")
    if re.search(r"\bperson\b|\bpeople\b|\bintruder\b", d):
        out.append(Detection("person", "", "", "", act))
    for obj, words in VEHICLES.items():
        if any(re.search(rf"\b{w}\b", d) for w in words):
            color = next((c for c in COLORS if c in d), "")
            make = next((m for m in MAKES if m in d), "")
            model = "F150" if "f150" in d else ""
            if model and not make: make = "ford"
            out.append(Detection(obj, color, make.title(), model, act))
            break
    return out
