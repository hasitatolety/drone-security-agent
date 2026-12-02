"""Frame-by-frame index: SQLite tables + FTS5 full-text search over descriptions."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS frames(frame_id INTEGER PRIMARY KEY, ts TEXT, minute INTEGER,
  location TEXT, altitude REAL, battery INTEGER, description TEXT);
CREATE TABLE IF NOT EXISTS detections(id INTEGER PRIMARY KEY AUTOINCREMENT, frame_id INTEGER,
  ts TEXT, minute INTEGER, location TEXT, obj TEXT, label TEXT, activity TEXT);
CREATE TABLE IF NOT EXISTS alerts(id INTEGER PRIMARY KEY AUTOINCREMENT, frame_id INTEGER,
  ts TEXT, severity TEXT, rule TEXT, message TEXT);
CREATE VIRTUAL TABLE IF NOT EXISTS frames_fts USING fts5(description, content='frames', content_rowid='frame_id');
CREATE INDEX IF NOT EXISTS i_det_obj ON detections(obj, minute);
CREATE INDEX IF NOT EXISTS i_frame_min ON frames(minute);
"""

def minutes(ts):  # "HH:MM" -> int
    h, m = ts.split(":"); return int(h) * 60 + int(m)

class FrameIndex:
    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)

    def add_frame(self, f, detections):
        m = minutes(f.ts)
        self.db.execute("INSERT OR REPLACE INTO frames VALUES(?,?,?,?,?,?,?)",
            (f.frame_id, f.ts, m, f.location, f.altitude, f.battery, f.description))
        self.db.execute("INSERT INTO frames_fts(rowid, description) VALUES(?,?)", (f.frame_id, f.description))
        for d in detections:
            self.db.execute("INSERT INTO detections(frame_id,ts,minute,location,obj,label,activity) VALUES(?,?,?,?,?,?,?)",
                (f.frame_id, f.ts, m, f.location, d.obj, d.label, d.activity))
        self.db.commit()

    def add_alert(self, a):
        self.db.execute("INSERT INTO alerts(frame_id,ts,severity,rule,message) VALUES(?,?,?,?,?)",
            (a.frame_id, a.ts, a.severity, a.rule, a.message))
        self.db.commit()

    def query(self, obj=None, location=None, start=None, end=None, text=None):
        """Detections filtered by object/location/time-range (HH:MM) and/or FTS text."""
        sql, p = "SELECT d.* FROM detections d", []
        if text:
            sql += " JOIN frames_fts ON frames_fts.rowid=d.frame_id AND frames_fts MATCH ?"; p.append(text)
        sql += " WHERE 1=1"
        if obj: sql += " AND d.obj=?"; p.append(obj)
        if location: sql += " AND d.location=?"; p.append(location)
        if start: sql += " AND d.minute>=?"; p.append(minutes(start))
        if end: sql += " AND d.minute<=?"; p.append(minutes(end))
        return [dict(r) for r in self.db.execute(sql + " ORDER BY d.minute", p)]

    def search_frames(self, text):
        return [dict(r) for r in self.db.execute(
            "SELECT f.* FROM frames f JOIN frames_fts ON frames_fts.rowid=f.frame_id "
            "WHERE frames_fts MATCH ? ORDER BY f.minute", (text,))]

    def alerts(self):
        return [dict(r) for r in self.db.execute("SELECT * FROM alerts ORDER BY id")]
    def frames(self):
        return [dict(r) for r in self.db.execute("SELECT * FROM frames ORDER BY minute")]
