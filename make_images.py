"""Generates camera-style frames into images/<frame_id>.jpg  (needs: pip install pillow)"""
import os, random
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from drone_agent.sim import default_scenario
from drone_agent.detector import detect
from drone_agent.index import minutes

W, H = 640, 360
COL = {"blue": (40, 90, 200), "red": (200, 45, 45), "white": (230, 230, 230), "black": (30, 30, 30), "silver": (170, 175, 185), "": (190, 150, 40)}
def font(n):
    for p in ("/System/Library/Fonts/Menlo.ttc", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"):
        try: return ImageFont.truetype(p, n)
        except Exception: pass
    return ImageFont.load_default()

def grad(d, top, bot, y0, y1):
    for y in range(y0, y1):
        t = (y - y0) / max(1, y1 - y0 - 1)
        d.line([(0, y), (W, y)], fill=tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3)))

def vehicle(d, x, y, kind, color, night):
    c = COL.get(color, COL[""]); dark = tuple(int(v * .7) for v in c)
    h = 62 if kind in ("truck", "van") else 48
    d.ellipse([x - 5, y + 2, x + 215, y + 22], fill=(0, 0, 0, 90))                  # shadow
    d.rounded_rectangle([x, y - h, x + 210, y], 12, fill=c)                          # body
    if kind == "truck": d.rounded_rectangle([x + 105, y - h - 38, x + 205, y - h + 6], 12, fill=c); d.polygon([(x + 118, y - h - 30), (x + 150, y - h - 30), (x + 150, y - h), (x + 112, y - h)], fill=(150, 190, 220)); d.rectangle([x + 4, y - h + 6, x + 100, y - 12], fill=dark)
    elif kind == "van": d.polygon([(x + 150, y - h), (x + 200, y - h), (x + 210, y - 25), (x + 150, y - 25)], fill=(150, 190, 220))
    else: d.polygon([(x + 50, y - h), (x + 150, y - h), (x + 175, y - h + 24), (x + 30, y - h + 24)], fill=(150, 190, 220))
    for wx in (x + 40, x + 168):
        d.ellipse([wx - 24, y - 22, wx + 24, y + 26], fill=(15, 15, 15)); d.ellipse([wx - 11, y - 9, wx + 11, y + 13], fill=(150, 150, 155))
    d.rectangle([x + 200, y - 30, x + 210, y - 20], fill=(255, 240, 180))
    if night:
        g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
        gd.polygon([(x + 210, y - 28), (x + 420, y - 80), (x + 420, y + 20)], fill=(255, 240, 180, 70)); d.bitmap((0, 0), g.convert("L").point(lambda v: 0)) if False else None
        return g
    return None

def person(d, x, y, climbing):
    d.ellipse([x - 22, y + 100, x + 22, y + 110], fill=(0, 0, 0, 90))
    d.ellipse([x - 12, y - 6, x + 12, y + 20], fill=(225, 185, 150)); d.pieslice([x - 14, y - 10, x + 14, y + 18], 180, 360, fill=(25, 25, 30))
    d.rounded_rectangle([x - 16, y + 20, x + 16, y + 70], 8, fill=(35, 40, 60))
    d.rectangle([x - 13, y + 68, x - 2, y + 106], fill=(20, 20, 25)); d.rectangle([x + 2, y + 68, x + 13, y + 106], fill=(20, 20, 25))
    if climbing: d.line([(x - 14, y + 28), (x - 34, y - 20)], fill=(35, 40, 60), width=8); d.line([(x + 14, y + 28), (x + 34, y - 10)], fill=(35, 40, 60), width=8)
    else: d.line([(x - 16, y + 28), (x - 20, y + 62)], fill=(35, 40, 60), width=7); d.line([(x + 16, y + 28), (x + 20, y + 62)], fill=(35, 40, 60), width=7)

def render(f):
    random.seed(f.frame_id); m = minutes(f.ts); night = m >= 1320 or m < 300
    img = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(img, "RGBA")
    grad(d, *( [(8, 12, 35), (40, 55, 100)] if night else [(95, 170, 235), (205, 230, 250)] ), 0, 190)
    grad(d, *( [(20, 35, 25), (12, 22, 16)] if night else [(95, 160, 90), (70, 130, 70)] ), 190, H)
    d.rectangle([0, 250, W, 310], fill=(60, 60, 64)); [d.rectangle([x, 278, x + 40, 282], fill=(220, 220, 200)) for x in range(10, W, 90)]
    if night: [d.ellipse([x, y, x + 2, y + 2], fill=(255, 255, 255)) for x, y in [(random.randint(0, W), random.randint(0, 120)) for _ in range(40)]]; d.ellipse([540, 30, 570, 60], fill=(240, 240, 200))
    else: d.ellipse([540, 25, 585, 70], fill=(255, 225, 90))
    L = f.location
    if "gate" in L: d.rectangle([60, 120, 76, 262], fill=(110, 110, 115)); d.rectangle([564, 120, 580, 262], fill=(110, 110, 115)); d.rectangle([60, 120, 580, 132], fill=(90, 90, 95)); [d.rectangle([x, 140, x + 4, 255], fill=(80, 80, 85)) for x in range(80, 560, 28)]
    if L == "garage": d.rectangle([380, 110, 620, 255], fill=(140, 125, 108)); d.rectangle([410, 160, 590, 255], fill=(45, 45, 50)); d.polygon([(370, 112), (500, 70), (630, 112)], fill=(90, 70, 60))
    if L in ("fence", "perimeter"): [d.rectangle([x, 150, x + 5, 262], fill=(120, 120, 125)) for x in range(0, W, 26)]; d.rectangle([0, 175, W, 181], fill=(130, 130, 135)); d.rectangle([0, 225, W, 230], fill=(130, 130, 135))
    if L == "backyard": d.rectangle([40, 130, 230, 255], fill=(165, 85, 60)); d.polygon([(25, 132), (135, 70), (245, 132)], fill=(105, 50, 35)); d.rectangle([110, 190, 160, 255], fill=(70, 40, 30))
    glows, x = [], 150
    for det in detect(f.description):
        if det.obj == "person": person(d, x + 60, 170 if det.activity == "climbing" else 165, det.activity == "climbing")
        else:
            g = vehicle(d, x - 20, 285, det.obj, det.color, night)
            if g: glows.append(g)
        x += 280
    for g in glows: img = Image.alpha_composite(img, g)
    if night: img = Image.alpha_composite(img, Image.new("RGBA", (W, H), (5, 10, 40, 95)))
    img = img.convert("RGB").filter(ImageFilter.GaussianBlur(0.8))
    noise = Image.effect_noise((W, H), 18).convert("RGB"); img = Image.blend(img, noise, 0.07)
    vg = Image.radial_gradient("L").resize((W, H)); img = Image.composite(Image.new("RGB", (W, H), (0, 0, 0)), img, vg.point(lambda v: int(v * .55)))
    return img

if __name__ == "__main__":
    os.makedirs("images", exist_ok=True)
    for f in default_scenario(): render(f).save(f"images/{f.frame_id}.jpg", quality=88)
    print("Saved images/1.jpg ... images/13.jpg")
