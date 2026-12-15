"""Open Graph preview image (1200x630) for the backing-out page: og/index.png.

    ../san-mateo-speeds/pipeline/.venv/bin/python site/og/make_og.py   # after build_site.py (needs Pillow)

Same look as the other tools' previews (maxmautner.com's dark tokens, Newsreader title, IBM Plex Sans
labels), with the page's street across the bottom: your bumper at the lane, cars going by, and in red the ones
you can't see that are too close to stop. Geometry is the page's (site/app.js): 8 ft parking lane,
12 ft travel lanes, 11 ft curb cut, eyes 9 ft behind the bumper.
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent.parent))
import build_site as B  # noqa: E402

OUT = Path(B.OUT) / "og"
W, H, PAD = 1200, 630, 72
BG = "#211e1b"
TEXT, TEXT2, TEXT3, ACCENT = "#f1efe9", "#aaa39a", "#8a847b", "#c79045"
ASPHALT, LANE, CURB, PARKED, ONCOMING = "#3a3d41", "#f3c623", "#e5484d", "#7d8792", "#f3f2ee"

PARK_W, LANE_W, CUT = 8, 12, 11
EDGE, PATH, YN, MID = PARK_W - 0.5, PARK_W + 1.5, PARK_W + LANE_W / 2, PARK_W + LANE_W
CORNER = CUT / 2 + 2
FPS = 5280 / 3600
SPEED = 25
STOP = 1.47 * SPEED * 1.5 + 1.075 * SPEED ** 2 / 15
EYE = PATH - 9
SEE = CORNER * (YN - EYE) / (EDGE - EYE)


def font(name, size, weight):
    f = ImageFont.truetype(str(HERE / "fonts" / name), size)
    f.set_variation_by_axes([weight, min(72, size) if "Newsreader" in name else 100])
    return f


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    # text, top left
    d.text((PAD, PAD - 10), "BACKING OUT OF YOUR DRIVEWAY", font=font("IBMPlexSans.ttf", 22, 600), fill=TEXT3)
    for i, line in enumerate(["Every car that goes by makes", "leaving your driveway riskier"]):
        d.text((PAD, 152 + i * 64), line, font=font("Newsreader.ttf", 60, 600), fill=TEXT, anchor="ls")
    d.text((W - PAD, PAD + 12), f"maxmautner.com{B.BASE.rstrip('/')}", font=font("IBMPlexSans.ttf", 22, 400),
           fill=TEXT3, anchor="rs")

    # the street, across the bottom: x along the curb (ft), y out from the curb (ft)
    top, bottom = 280, H - 10
    x0, x1, y0, y1 = -30, 150, -8, MID + LANE_W
    s = W / (x1 - x0)
    oy = top + ((bottom - top) - (y1 - y0) * s) / 2
    P = lambda x, y: (round((x - x0) * s), round(oy + (y - y0) * s))

    def rect(x, y, dx, dy, fill, r=0):
        (ax, ay), (bx, by) = P(x, y), P(x + dx, y + dy)
        d.rounded_rectangle([min(ax, bx), min(ay, by), max(ax, bx), max(ay, by)], radius=r, fill=fill)

    rect(x0, y0, x1 - x0, -y0, "#9a9d97")                     # sidewalk and yards
    rect(-CUT / 2, y0, CUT, -y0, "#bdb9af")                    # your driveway
    rect(x0, 0, x1 - x0, y1, ASPHALT)
    d.line([P(x0, 0), P(-CUT / 2, 0)], fill="#d6d2c8", width=3)
    d.line([P(CUT / 2, 0), P(x1, 0)], fill="#d6d2c8", width=3)
    for dy in (-0.35, 0.35):
        d.line([P(x0, MID + dy), P(x1, MID + dy)], fill=LANE, width=2)
    k = 0
    while CORNER + 19 * k < x1:
        rect(CORNER + 19 * k, 0.7, 16, PARK_W - 1.4, PARKED, 5); k += 1
    k = 0
    while CORNER + 19 * k < -x0:
        rect(-CORNER - 19 * k - 16, 0.7, 16, PARK_W - 1.4, PARKED, 5); k += 1

    # blind spot: lane you can't see, inside the stopping distance
    over = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(over)
    (ax, ay), (bx, by) = P(SEE, YN - 5.4), P(STOP, YN + 5.4)
    od.rectangle([ax, ay, bx, by], fill=(229, 72, 77, 90))
    img.paste(Image.alpha_composite(img.convert("RGBA"), over).convert("RGB"))
    d = ImageDraw.Draw(img)
    rect(0, YN - 0.9, SEE, 1.8, LANE)                          # the stretch you can see
    ex, ey = P(0, EYE)
    tx, ty = P(SEE, YN)
    for i in range(12):                                        # dashed sight line past the parked car's corner
        u0, u1 = i / 12, (i + 0.55) / 12
        d.line([(ex + (tx - ex) * u0, ey + (ty - ey) * u0), (ex + (tx - ex) * u1, ey + (ty - ey) * u1)], fill=LANE, width=3)
    for x in (24, 66):                                         # cars you can't see, too close to stop
        rect(x, YN - 3.3, 15.5, 6.6, CURB, 5)
    rect(112, YN - 3.3, 15.5, 6.6, ONCOMING, 5)
    for x in (-22, 38, 92):
        rect(x, MID + LANE_W / 2 - 3.3, 15.5, 6.6, ONCOMING, 5)
    rect(-3.2, PATH - 15.5, 6.4, 15.5, LANE, 5)               # your car, rear bumper in the lane
    d.ellipse([ex - 6, ey - 6, ex + 6, ey + 6], fill="#17181a")

    d.rectangle([0, H - 10, W, H], fill=ACCENT)
    img.quantize(colors=96, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(OUT / "index.png", optimize=True)
    print(f"wrote {OUT / 'index.png'}", file=sys.stderr)


if __name__ == "__main__":
    main()
