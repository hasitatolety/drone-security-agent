"""Build REPORT.pdf from docs/REPORT.md.  pip install reportlab ; python3 docs/build_report.py"""
import re, os
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle, KeepTogether
from PIL import Image as PI

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ss = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=ss["Title"], fontSize=22, textColor=colors.HexColor("#1f3a8a"), spaceAfter=4)
H2 = ParagraphStyle("H2", parent=ss["Heading2"], textColor=colors.HexColor("#1f3a8a"), spaceBefore=12)
B = ParagraphStyle("B", parent=ss["BodyText"], fontSize=10, leading=14)
LI = ParagraphStyle("LI", parent=B, leftIndent=14, bulletIndent=4)
CAP = ParagraphStyle("CAP", parent=B, fontSize=8, textColor=colors.grey, alignment=1)
fmt = lambda t: re.sub(r"`(.+?)`", r"<font face='Courier'>\1</font>", re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t.replace("&", "&amp;").replace("<", "&lt;")))
story, rows = [], []
def flush():
    global rows
    if rows:
        t = Table([[Paragraph(fmt(c.strip()), B) for c in r] for r in rows], hAlign="LEFT", repeatRows=1)
        t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), .4, colors.grey), ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8eefc")), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
        story.extend([t, Spacer(1, 8)]); rows = []
for line in open(os.path.join(root, "docs", "REPORT.md"), encoding="utf-8").read().splitlines():
    if line.startswith("|"):
        cells = line.strip("|").split("|")
        if not set(line) <= set("|- "): rows.append(cells)
        continue
    flush()
    m = re.match(r"!\[(.*?)\]\((.*?)\)", line)
    if line.startswith("# "): story.append(Paragraph(fmt(line[2:]), H1))
    elif line.startswith("## "): story.append(Paragraph(fmt(line[3:]), H2))
    elif line.startswith("- "): story.append(Paragraph(fmt(line[2:]), LI, bulletText="\u2022"))
    elif m:
        p = os.path.join(root, m.group(2)); w, h = PI.open(p).size; W = 16.5 * cm
        story.append(KeepTogether([Image(p, W, W * h / w), Paragraph(m.group(1), CAP), Spacer(1, 6)]))
    elif line.strip(): story.append(Paragraph(fmt(line), B))
    else: story.append(Spacer(1, 4))
flush()
SimpleDocTemplate(os.path.join(root, "REPORT.pdf"), pagesize=A4, leftMargin=2*cm, rightMargin=2*cm, topMargin=1.8*cm, bottomMargin=1.8*cm, title="SkyGuard Report").build(story)
print("Wrote REPORT.pdf")
