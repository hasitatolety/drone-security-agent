"""Stateful, rule-based alert engine. Rules are small, independent and configurable."""
from dataclasses import dataclass
from .index import minutes

@dataclass
class Alert:
    frame_id: int; ts: str; severity: str; rule: str; message: str

@dataclass
class Config:
    night_start: int = 22 * 60
    night_end: int = 5 * 60
    loiter_minutes: int = 2        # dwell time that counts as loitering
    track_gap: int = 3             # minutes of absence that resets a dwell track
    min_altitude: float = 3.0
    low_battery: int = 20
    restricted: tuple = ("fence", "backyard")

class AlertEngine:
    def __init__(self, cfg=None):
        self.cfg = cfg or Config()
        self.tracks = {}      # (key, location) -> [first, last, alerted]
        self.entries = {}     # vehicle key -> entry count
        self.fired = set()

    def is_night(self, m):
        return m >= self.cfg.night_start or m < self.cfg.night_end

    def process(self, f, dets):
        m, out = minutes(f.ts), []
        night = self.is_night(m)
        def emit(sev, rule, msg, once=None):
            if once and once in self.fired: return
            if once: self.fired.add(once)
            out.append(Alert(f.frame_id, f.ts, sev, rule, msg))
        if f.altitude < self.cfg.min_altitude:
            emit("LOW", "low_altitude", f"Drone altitude {f.altitude}m below safe minimum, {f.ts}.", ("alt", f.ts))
        if f.battery < self.cfg.low_battery:
            emit("MEDIUM", "low_battery", f"Drone battery {f.battery}%, return to dock, {f.ts}.", "batt")
        for d in dets:
            k = (d.key, f.location)
            t = self.tracks.get(k)
            if t and m - t[1] <= self.cfg.track_gap: t[1] = m
            else: t = self.tracks[k] = [m, m, False]
            dwell = t[1] - t[0]
            if d.obj == "person":
                if (dwell >= self.cfg.loiter_minutes or d.activity == "loitering") and not t[2]:
                    t[2] = True
                    emit("HIGH" if night else "MEDIUM", "loitering",
                         f"Person loitering at {f.location}, {f.ts}.")
                elif night and d.activity == "climbing":
                    emit("CRITICAL", "intrusion", f"Person climbing at {f.location}, {f.ts}.")
                elif night and f.location in self.cfg.restricted:
                    emit("HIGH", "restricted_area", f"Person in restricted area ({f.location}) at night, {f.ts}.")
            elif d.activity == "entering":
                self.entries[d.key] = self.entries.get(d.key, 0) + 1
                n = self.entries[d.key]
                if n >= 2:
                    emit("INFO", "repeat_vehicle", f"{d.label} entered {n} times today, {f.ts}.")
                if night:
                    emit("HIGH", "night_vehicle", f"{d.label} entering at night, {f.ts}.")
        return out
