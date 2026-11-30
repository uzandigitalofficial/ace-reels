"""Draws the SAMPLE logo and three SAMPLE illustrations for the fictional business 'Crumb & Kettle Bakery'.
Original drawings made in code (Pillow). Nothing here is a real client, real photo or real product."""
import math, pathlib
from PIL import Image, ImageDraw, ImageFont

D = pathlib.Path(__file__).resolve().parent / "assets"
D.mkdir(exist_ok=True)


def font(sz):
    for f in ("arialbd.ttf", "arial.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(f, sz)
        except Exception:
            pass
    return ImageFont.load_default()


def grad(w, h, a, b):
    im = Image.new("RGB", (w, h), a)
    px = im.load()
    for y in range(h):
        t = y / (h - 1)
        c = tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))
        for x in range(w):
            px[x, y] = c
    return im


def tag(im):
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((30, im.height - 100, 420, im.height - 36), 18, fill=(255, 255, 255))
    d.text((52, im.height - 90), "SAMPLE ILLUSTRATION", font=font(30), fill=(40, 40, 40))


def loaf(d, cx, cy, w, h, col, score):
    d.ellipse((cx - w // 2, cy - h // 2, cx + w // 2, cy + h // 2), fill=col)
    for k in (-1, 0, 1):
        x = cx + k * w // 5
        d.line((x - 30, cy - h // 4, x + 30, cy + h // 6), fill=score, width=10)


# 1 sourdough
im = grad(1080, 1080, (233, 205, 160), (196, 150, 100)); d = ImageDraw.Draw(im)
d.rectangle((0, 760, 1080, 1080), fill=(120, 80, 50))
loaf(d, 540, 640, 760, 420, (176, 112, 52), (233, 196, 140)); loaf(d, 300, 560, 280, 170, (160, 98, 44), (226, 186, 130)); tag(im); im.save(D / "sourdough.jpg", quality=88)
# 2 pastries
im = grad(1080, 1080, (250, 224, 214), (226, 160, 150)); d = ImageDraw.Draw(im)
for i, (x, y) in enumerate([(300, 520), (700, 480), (500, 760)]):
    d.pieslice((x - 190, y - 190, x + 190, y + 190), 200, 340, fill=(214, 150, 70))
    d.ellipse((x - 190, y - 70, x + 190, y + 120), fill=(228, 170, 90))
    for a in range(-2, 3):
        d.arc((x - 150 + a * 40, y - 60, x + 150 - a * 40, y + 110), 20, 160, fill=(190, 120, 50), width=8)
tag(im); im.save(D / "pastries.jpg", quality=88)
# 3 kettle and coffee
im = grad(1080, 1080, (210, 220, 225), (140, 160, 170)); d = ImageDraw.Draw(im)
d.rectangle((0, 780, 1080, 1080), fill=(96, 72, 56))
d.ellipse((300, 380, 700, 800), fill=(60, 78, 92)); d.rectangle((460, 300, 540, 400), fill=(60, 78, 92))
d.arc((660, 450, 860, 700), 270, 90, fill=(60, 78, 92), width=26); d.polygon([(300, 560), (170, 470), (200, 440), (330, 520)], fill=(60, 78, 92))
d.ellipse((740, 690, 960, 810), fill=(245, 245, 240)); d.ellipse((770, 700, 930, 760), fill=(90, 56, 36))
tag(im); im.save(D / "kettle.jpg", quality=88)
# logo (transparent PNG)
lg = Image.new("RGBA", (400, 400), (0, 0, 0, 0)); d = ImageDraw.Draw(lg)
d.ellipse((10, 10, 390, 390), fill=(110, 58, 38)); d.ellipse((34, 34, 366, 366), outline=(246, 232, 205), width=8)
d.text((200, 170), "C&K", font=font(120), fill=(246, 232, 205), anchor="mm"); d.text((200, 280), "SAMPLE", font=font(46), fill=(246, 232, 205), anchor="mm")
lg.save(D / "logo.png")
print("assets written", sorted(p.name for p in D.iterdir()))
