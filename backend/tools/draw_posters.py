"""Draws the artwork of the themed posters: app/data/posters/<theme>.png.

The pictures are ours, there is nothing downloaded in them. Run it again after a change:

    python tools/draw_posters.py

Every picture is as large as the header of the poster (1240 x 560) and transparent. The logo and
"OPEN LESSON" stand on the left, the trimester stands in the top right corner, so the drawing keeps
to the right part (x > 740) and to the space below y = 190.
"""

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw

W, H = 1240, 560
SCALE = 3  # drawn larger and then reduced: this is what makes the edges smooth
OUT = Path(__file__).resolve().parent.parent / "app" / "data" / "posters"

Point = tuple[float, float]


def curve(*p: Point, steps: int = 24) -> list[Point]:
    """Cubic Bezier curve through 4 control points."""
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = p
    out = []
    for i in range(steps + 1):
        t = i / steps
        a, b, c, d = (1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t**3
        out.append((a * x0 + b * x1 + c * x2 + d * x3, a * y0 + b * y1 + c * y2 + d * y3))
    return out


class Art:
    def __init__(self) -> None:
        self.img = Image.new("RGBA", (W * SCALE, H * SCALE), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img)

    def poly(self, points: list[Point], fill: str) -> None:
        self.d.polygon([(x * SCALE, y * SCALE) for x, y in points], fill=fill)

    def line(self, points: list[Point], fill: str, width: float) -> None:
        self.d.line([(x * SCALE, y * SCALE) for x, y in points], fill=fill, width=round(width * SCALE), joint="curve")
        for x, y in (points[0], points[-1]):  # round ends
            self.dot(x, y, width / 2, fill)

    def dot(self, x: float, y: float, r: float, fill: str) -> None:
        self.d.ellipse([(x - r) * SCALE, (y - r) * SCALE, (x + r) * SCALE, (y + r) * SCALE], fill=fill)

    def ring(self, x: float, y: float, r: float, color: str, width: float) -> None:
        self.d.ellipse([(x - r) * SCALE, (y - r) * SCALE, (x + r) * SCALE, (y + r) * SCALE], outline=color, width=round(width * SCALE))

    def save(self, name: str) -> None:
        OUT.mkdir(parents=True, exist_ok=True)
        self.img.resize((W, H), Image.LANCZOS).save(OUT / f"{name}.png", optimize=True)


def put(points: list[Point], x: float, y: float, size: float = 1, angle: float = 0) -> list[Point]:
    """Moves a shape drawn around (0, 0) to its place: size, then turn (degrees), then shift."""
    a = math.radians(angle)
    c, s = math.cos(a), math.sin(a)
    return [(x + size * (px * c - py * s), y + size * (px * s + py * c)) for px, py in points]


def mirror(points: list[Point]) -> list[Point]:
    return [(-x, y) for x, y in points]


# --- autumn ---------------------------------------------------------------------------------------

# right half of a maple leaf, 100 units high, from the tip down to the stem
MAPLE = [(0, -100), (11, -76), (24, -83), (18, -46), (37, -65), (42, -53), (64, -57), (56, -35), (68, -28), (36, -2), (39, 10), (5, 5)]


def maple(a: Art, x: float, y: float, size: float, angle: float, light: str, dark: str, vein: str) -> None:
    a.poly(put(MAPLE + [(0, 5)], x, y, size, angle), light)
    a.poly(put(mirror(MAPLE) + [(0, 5)], x, y, size, angle), dark)
    a.line(put([(0, -78), (0, 42)], x, y, size, angle), vein, 2.6 * size)
    for sx in (-1, 1):
        a.line(put([(0, -8), (sx * 46, -45)], x, y, size, angle), vein, 2 * size)
        a.line(put([(0, -40), (sx * 13, -62)], x, y, size, angle), vein, 1.6 * size)


def leaf(a: Art, x: float, y: float, size: float, angle: float, light: str, dark: str, vein: str | None, width: float = 34) -> None:
    half = curve((0, 0), (width, -22), (width * 0.9, -70), (0, -100))
    a.poly(put(half, x, y, size, angle), light)
    a.poly(put(mirror(half), x, y, size, angle), dark)
    if vein:
        a.line(put([(0, 20), (0, -84)], x, y, size, angle), vein, 2.4 * size)
        for i in range(4):
            top = -22 - i * 16
            for sx in (-1, 1):
                a.line(put([(0, top), (sx * width * (0.55 - i * 0.07), top - 14)], x, y, size, angle), vein, 1.4 * size)


def autumn() -> None:
    a = Art()
    fire, ember = "#E9833A", "#D56A24"
    gold, honey = "#F6BE5B", "#E8A33B"
    red, wine = "#C8472F", "#A93622"
    olive, moss = "#A8953F", "#8C7B2F"
    # the heap in the corner, from the back to the front
    for x, y, size, angle, light, dark in [
        (1218, 330, 1.25, 38, olive, moss), (1090, 385, 1.3, -14, red, wine), (985, 470, 1.15, -38, gold, honey),
        (1222, 455, 1.5, 24, fire, ember), (880, 545, 1.05, -52, red, wine), (1110, 520, 1.55, 6, gold, honey),
        (985, 575, 1.2, -22, fire, ember), (1205, 580, 1.35, 30, red, wine),
    ]:  # fmt: skip
        maple(a, x, y, size, angle, light, dark, "#7A3A16")
    for x, y, size, angle, light, dark in [
        (1010, 400, 0.95, -48, olive, moss), (1168, 350, 0.9, 12, gold, honey), (905, 500, 0.8, -70, gold, honey), (1070, 590, 1, -30, olive, moss),
    ]:  # fmt: skip
        leaf(a, x, y, size, angle, light, dark, "#7A5A1E")
    # rowan berries
    stem = [(1152, 470), (1130, 440), (1098, 425)]
    a.line(stem, "#5E3414", 4)
    for bx, by in [(1098, 425), (1076, 440), (1100, 452), (1120, 432), (1082, 462), (1122, 460)]:
        a.dot(bx, by, 14, "#9E2B20")
        a.dot(bx - 1.5, by - 1.5, 12, "#D9432F")
        a.dot(bx - 5, by - 5, 3.4, "#F5A08B")
    # leaves in the wind
    maple(a, 830, 300, 0.42, 48, fire, ember, "#7A3A16")
    maple(a, 1010, 245, 0.5, -25, gold, honey, "#7A3A16")
    maple(a, 790, 452, 0.34, -62, gold, honey, "#7A3A16")
    leaf(a, 905, 262, 0.46, 70, red, wine, "#6E2416")
    leaf(a, 1130, 238, 0.44, 128, olive, moss, "#5F541F")
    leaf(a, 760, 372, 0.36, 24, olive, moss, "#5F541F")
    leaf(a, 895, 385, 0.42, -58, fire, ember, "#7A3A16")
    a.save("autumn")


# --- winter ---------------------------------------------------------------------------------------


def snowflake(a: Art, x: float, y: float, r: float, color: str, width: float) -> None:
    for i in range(6):
        t = i * 60
        a.line(put([(0, 0), (0, -r)], x, y, 1, t), color, width)
        for at, arm in ((0.45, 0.3), (0.72, 0.22)):
            for side in (-1, 1):
                a.line(put([(0, -r * at), (side * r * arm * 0.87, -r * (at + arm * 0.5))], x, y, 1, t), color, width * 0.85)
    a.dot(x, y, width * 1.3, color)


def fir(a: Art, x: float, base: float, h: float, light: str, dark: str, snow: str | None = None, tiers: int = 4) -> None:
    """A fir tree: tiers with a light and a dark side, with snow on them if asked."""
    a.poly([(x - h * 0.035, base), (x + h * 0.035, base), (x + h * 0.035, base - h * 0.12), (x - h * 0.035, base - h * 0.12)], "#6B4A35")
    for i in range(tiers):
        low = base - h * 0.08 - i * h * 0.2
        top = low - h * (0.36 - i * 0.02)
        half = h * (0.3 - i * 0.055)
        sag = h * 0.035
        a.poly([(x, top), *curve((x, top), (x - half * 0.3, low - h * 0.12), (x - half * 0.7, low - h * 0.03), (x - half, low)),
                *curve((x - half, low), (x - half * 0.6, low + sag), (x - half * 0.3, low + sag), (x, low + sag * 0.6))], light)
        a.poly([(x, top), *curve((x, top), (x + half * 0.3, low - h * 0.12), (x + half * 0.7, low - h * 0.03), (x + half, low)),
                *curve((x + half, low), (x + half * 0.6, low + sag), (x + half * 0.3, low + sag), (x, low + sag * 0.6))], dark)
        if snow:
            cap = low - (low - top) * 0.52
            w = half * 0.42
            a.poly([(x, top), (x - w, cap), (x - w * 0.55, cap - h * 0.018), (x - w * 0.2, cap + h * 0.022), (x + w * 0.25, cap - h * 0.012),
                    (x + w * 0.6, cap + h * 0.016), (x + w, cap)], snow)


def hill(a: Art, start: Point, c1: Point, c2: Point, end: Point, fill: str) -> None:
    a.poly([*curve(start, c1, c2, end, steps=60), (end[0], H), (start[0], H)], fill)


def winter() -> None:
    a = Art()
    hill(a, (700, 560), (850, 420), (1010, 400), (1240, 440), "#6FA9CB")
    for x, base, h in [(905, 500, 120), (962, 478, 150), (1222, 470, 190)]:
        fir(a, x, base, h, "#2C6E92", "#22597A", "#E8F4FB")
    hill(a, (760, 560), (900, 470), (1080, 430), (1240, 490), "#B5D8EA")
    for x, base, h in [(1150, 500, 270), (1042, 512, 215)]:
        fir(a, x, base, h, "#347FA6", "#27688B", "#F5FBFF")
    fir(a, 1212, 530, 170, "#3E8EB6", "#2F7699", "#FFFFFF")
    hill(a, (690, 560), (930, 500), (1070, 490), (1240, 520), "#F2F9FD")
    snowflake(a, 842, 290, 48, "#8CC8E8", 5)
    snowflake(a, 978, 232, 30, "#C9E6F5", 3.6)
    snowflake(a, 772, 420, 24, "#C9E6F5", 3)
    snowflake(a, 1090, 212, 20, "#8CC8E8", 2.8)
    rnd = random.Random(7)
    for _ in range(46):
        x, y = rnd.uniform(745, 1232), rnd.uniform(195, 470)
        a.dot(x, y, rnd.choice((2, 2.6, 3.4, 4.4)), "#E8F4FB")
    a.save("winter")


# --- new year -------------------------------------------------------------------------------------


def star(x: float, y: float, r: float, inner: float = 0.42, rays: int = 5) -> list[Point]:
    return [(x + (r if i % 2 == 0 else r * inner) * math.sin(math.pi * i / rays), y - (r if i % 2 == 0 else r * inner) * math.cos(math.pi * i / rays))
            for i in range(2 * rays)]  # fmt: skip


def bauble(a: Art, x: float, y: float, r: float, color: str, shine: str) -> None:
    a.dot(x, y, r, color)
    a.dot(x - r * 0.35, y - r * 0.35, r * 0.28, shine)
    a.poly([(x - r * 0.25, y - r * 0.95), (x + r * 0.25, y - r * 0.95), (x + r * 0.25, y - r * 1.3), (x - r * 0.25, y - r * 1.3)], "#F3D48C")


def gift(a: Art, x: float, y: float, w: float, h: float, box: str, lid: str, ribbon: str) -> None:
    a.poly([(x, y), (x + w, y), (x + w, y - h), (x, y - h)], box)
    a.poly([(x - 5, y - h), (x + w + 5, y - h), (x + w + 5, y - h - 16), (x - 5, y - h - 16)], lid)
    mid = x + w / 2
    a.poly([(mid - 7, y), (mid + 7, y), (mid + 7, y - h - 16), (mid - 7, y - h - 16)], ribbon)
    for side in (-1, 1):
        a.line(curve((mid, y - h - 16), (mid + side * 12, y - h - 48), (mid + side * 42, y - h - 42), (mid, y - h - 16)), ribbon, 6)


def new_year() -> None:
    a = Art()
    hill(a, (720, 560), (880, 500), (1060, 490), (1240, 515), "#E9F3EC")
    # baubles on short loops and stars in the air
    for x, y, r, color, shine in [(812, 330, 24, "#C93C46", "#F3A3A0"), (880, 262, 17, "#E3B75A", "#FFF1CC"), (1196, 300, 20, "#C93C46", "#F3A3A0")]:
        a.line([(x, y - r * 1.3 - 20), (x, y - r)], "#E3B75A", 1.8)
        a.ring(x, y - r * 1.3 - 25, 6, "#E3B75A", 1.8)
        bauble(a, x, y, r, color, shine)
    x, base, h = 1035, 530, 335
    fir(a, x, base, h, "#2F8F66", "#237552")
    # garlands follow the lower edge of the tiers
    for left, right, y, dip in [(-58, 62, 408, 22), (-76, 80, 468, 24), (-38, 40, 344, 16)]:
        wire = curve((x + left, y - 14), (x + left * 0.4, y + dip), (x + right * 0.4, y + dip), (x + right, y - 14))
        a.line(wire, "#E3B75A", 3.2)
        for i, (px, py) in enumerate(wire[3:-2:5]):
            a.dot(px, py + 4, 5.4, ("#FFF1CC", "#F2B441", "#F08A7C")[i % 3])
    for bx, by, r, color, shine in [
        (-20, 385, 11, "#C93C46", "#F3A3A0"), (26, 440, 12, "#E3B75A", "#FFF1CC"), (-46, 446, 12, "#E3B75A", "#FFF1CC"),
        (64, 496, 13, "#C93C46", "#F3A3A0"), (-8, 498, 13, "#C93C46", "#F3A3A0"), (12, 318, 9, "#E3B75A", "#FFF1CC"), (-78, 498, 11, "#F0F6F1", "#FFFFFF"),
    ]:  # fmt: skip
        bauble(a, x + bx, by, r, color, shine)
    a.poly(star(x, 212, 32), "#F2C766")
    a.poly(star(x, 212, 17), "#FFF1CC")
    gift(a, 1138, 548, 78, 58, "#C93C46", "#B02F3A", "#F2C766")
    gift(a, 868, 550, 62, 44, "#E3B75A", "#CFA043", "#B02F3A")
    rnd = random.Random(12)
    for _ in range(30):
        px, py = rnd.uniform(745, 1232), rnd.uniform(200, 480)
        if abs(px - x) > 110:
            a.dot(px, py, rnd.choice((2, 2.8, 3.6)), "#F6EBD0")
    for px, py, r in [(770, 446, 10), (916, 372, 9), (1150, 232, 11), (1200, 404, 10), (842, 430, 7)]:
        a.poly(star(px, py, r, 0.28, 4), "#F2C766")
    a.save("new_year")


# --- spring ---------------------------------------------------------------------------------------


def blossom(a: Art, x: float, y: float, r: float, angle: float = 0) -> None:
    petal = [*curve((0, 0), (-0.62, -0.25), (-0.62, -0.95), (-0.12, -1)), (0, -0.88), *curve((0.12, -1), (0.62, -0.95), (0.62, -0.25), (0, 0))]
    core = [*curve((0, 0), (-0.2, -0.2), (-0.16, -0.5), (0, -0.62)), *curve((0, -0.62), (0.16, -0.5), (0.2, -0.2), (0, 0))]
    for i in range(5):
        a.poly(put(petal, x, y, r * 1.05, angle + i * 72), "#F0A3B8")
        a.poly(put(petal, x, y, r * 0.98, angle + i * 72), "#FBD3DE" if i % 2 else "#FDE1E9")
        a.poly(put(core, x, y, r, angle + i * 72), "#F3AFC2")
    for i in range(10):
        tip = put([(0, -0.42 if i % 2 else -0.34)], x, y, r, angle + 18 + i * 36)[0]
        a.line([(x, y), tip], "#D8708F", max(1.2, r * 0.03))
        a.dot(*tip, r * 0.055, "#F5C04A")
    a.dot(x, y, r * 0.13, "#F5C04A")


def bud(a: Art, x: float, y: float, size: float, angle: float) -> None:
    leaf(a, x, y, size, angle, "#F7B6C8", "#EE9DB4", None, 40)
    leaf(a, x, y + 1, size * 0.5, angle - 18, "#8CC07C", "#74AB66", None, 26)
    leaf(a, x, y + 1, size * 0.5, angle + 18, "#8CC07C", "#74AB66", None, 26)


def spring() -> None:
    a = Art()
    bark, shade = "#A9826A", "#8A6652"
    main = curve((1260, 330), (1130, 330), (1010, 470), (800, 452), steps=60)
    twigs = [
        curve((1130, 372), (1090, 330), (1050, 290), (1000, 268)),
        curve((1040, 418), (1010, 470), (960, 520), (900, 530)),
        curve((1180, 344), (1190, 420), (1150, 490), (1120, 530)),
        curve((930, 452), (890, 420), (860, 380), (842, 352)),
    ]
    for t in twigs:
        a.line(t, shade, 7)
    for i in range(len(main) - 1):  # the branch gets thinner to its end
        a.line(main[i : i + 2], bark, 20 - 14 * i / len(main))
    green, deep = "#9CCB84", "#7DB568"
    for x, y, size, angle in [
        (1085, 326, 0.62, 28), (1180, 335, 0.66, -8), (955, 455, 0.6, -150), (862, 382, 0.5, -70), (1145, 505, 0.6, 118),
        (1010, 470, 0.6, 122), (820, 452, 0.55, -120), (1222, 332, 0.6, 140), (940, 524, 0.55, 165), (1030, 280, 0.5, 30),
    ]:  # fmt: skip
        leaf(a, x, y, size, angle, green, deep, "#5F9450", 30)
    bud(a, 800, 452, 0.42, -78)
    bud(a, 842, 354, 0.4, -18)
    bud(a, 998, 268, 0.4, -58)
    bud(a, 1118, 530, 0.38, -160)
    for x, y, r, angle in [
        (1118, 398, 66, 10), (1212, 372, 50, 40), (1010, 440, 52, -14), (1062, 306, 42, 22), (905, 470, 44, 8),
        (1168, 478, 48, 30), (902, 528, 32, 50), (872, 400, 32, -8), (1040, 520, 34, 12),
    ]:  # fmt: skip
        blossom(a, x, y, r, angle)
    petal = [*curve((0, 0), (-0.55, -0.3), (-0.5, -1), (0, -1)), *curve((0, -1), (0.5, -1), (0.55, -0.3), (0, 0))]
    for x, y, r, angle in [(770, 320, 17, 60), (930, 236, 15, 130), (768, 520, 16, -40), (1180, 236, 15, 20), (912, 318, 13, -70), (1090, 218, 12, 95), (745, 420, 12, 10)]:
        a.poly(put(petal, x, y, r, angle), "#F7B6C8")
    a.save("spring")


# --- nauryz ---------------------------------------------------------------------------------------


def tulip(a: Art, x: float, base: float, h: float, lean: float, light: str, dark: str) -> None:
    top = base - h
    a.line(curve((x, base), (x, base - h * 0.4), (x + lean * 0.5, top + h * 0.3), (x + lean, top)), "#58B07A", h * 0.035)
    for side in (-1, 1):
        a.poly([*curve((x, base), (x + side * h * 0.2, base - h * 0.15), (x + side * h * 0.24, base - h * 0.4), (x + side * h * 0.17, base - h * 0.62)),
                *curve((x + side * h * 0.17, base - h * 0.62), (x + side * h * 0.12, base - h * 0.35), (x + side * h * 0.04, base - h * 0.2), (x, base))],
               "#58B07A" if side < 0 else "#459A67")  # fmt: skip
    cx, r = x + lean, h * 0.17
    for side, color in ((-1, light), (1, dark)):
        a.poly([*curve((cx, top + r), (cx + side * r * 1.35, top + r * 0.9), (cx + side * r * 1.1, top - r * 0.5), (cx + side * r * 0.85, top - r * 1.35)),
                *curve((cx + side * r * 0.85, top - r * 1.35), (cx + side * r * 0.4, top - r * 0.9), (cx, top - r * 0.5), (cx, top + r))], color)  # fmt: skip
    a.poly([*curve((cx, top + r), (cx - r * 0.9, top + r * 0.4), (cx - r * 0.5, top - r * 0.9), (cx, top - r * 1.5)),
            *curve((cx, top - r * 1.5), (cx + r * 0.5, top - r * 0.9), (cx + r * 0.9, top + r * 0.4), (cx, top + r))], "#F2705F")  # fmt: skip


def horns(a: Art, x: float, y: float, size: float, color: str, width: float) -> None:
    """«Қошқар мүйіз», the ram's horns: the main figure of the Kazakh ornament."""
    for side in (-1, 1):
        spiral = curve((0, 0), (side * 4, -26), (side * 12, -44), (side * 30, -44))
        spiral += curve((side * 30, -44), (side * 50, -44), (side * 52, -14), (side * 34, -14))
        spiral += curve((side * 34, -14), (side * 22, -14), (side * 22, -30), (side * 32, -30))
        a.line(put(spiral, x, y, size), color, width)
    a.line(put([(-14, 0), (14, 0)], x, y, size), color, width)


def nauryz() -> None:
    a = Art()
    gold, light_gold, cream = "#F5C04A", "#FBDD91", "#FFF6E3"
    cx, cy = 1010, 372
    # the sun is a shanyrak, the round top of a yurt
    for i in range(32):
        long = i % 2 == 0
        ray = [(-6, -152), (6, -152), (0, -186 if long else -170)]
        a.poly(put(ray, cx, cy, 1, i * 360 / 32), gold if long else light_gold)
    a.dot(cx, cy, 142, gold)
    a.ring(cx, cy, 128, "#00747F", 5)
    a.dot(cx, cy, 110, "#F9CF6B")
    hill(a, (700, 560), (860, 500), (1060, 480), (1240, 505), "#1E8C8A")
    # the yurt
    x, base = 1010, 535
    wall, roof = 118, 70
    a.poly([(x - wall, base), (x + wall, base), (x + wall, base - 92), (x - wall, base - 92)], cream)
    a.poly([(x + wall * 0.45, base), (x + wall, base), (x + wall, base - 92), (x + wall * 0.45, base - 92)], "#F1E2C4")
    left = curve((x - wall - 8, base - 90), (x - wall + 8, base - 90 - roof * 0.75), (x - 62, base - 90 - roof), (x - 30, base - 92 - roof))
    right = curve((x + 30, base - 92 - roof), (x + 62, base - 90 - roof), (x + wall - 8, base - 90 - roof * 0.75), (x + wall + 8, base - 90))
    a.poly(left + right, cream)
    a.poly([(x + 14, base - 92 - roof), *right, (x + wall * 0.45, base - 90)], "#F1E2C4")
    crown = curve((x - 32, base - 90 - roof), (x - 24, base - 116 - roof), (x + 24, base - 116 - roof), (x + 32, base - 90 - roof))
    a.poly(crown, "#C9503F")
    a.line([(x - 32, base - 91 - roof), (x + 32, base - 91 - roof)], "#A63D2F", 5)
    for dx in (-78, -42, 42, 78):  # ropes of the roof
        a.line([(x + dx * 0.42, base - 88 - roof), (x + dx * 1.12, base - 96)], "#D9A441", 2.6)
    a.poly([(x - wall - 8, base - 74), (x + wall + 8, base - 74), (x + wall + 8, base - 102), (x - wall - 8, base - 102)], "#C9503F")
    for i in range(-3, 4):  # the band with the ornament
        horns(a, x + i * 35, base - 78, 0.4, light_gold, 2.4)
    a.poly([(x - 30, base), (x + 30, base), (x + 30, base - 72), (x - 30, base - 72)], "#A63D2F")
    a.poly([(x - 24, base), (x - 2, base), (x - 2, base - 66), (x - 24, base - 66)], "#D9A441")
    a.poly([(x + 2, base), (x + 24, base), (x + 24, base - 66), (x + 2, base - 66)], "#D9A441")
    for dx in (-13, 13):
        a.poly([(x + dx, base - 50), (x + dx + 8, base - 34), (x + dx, base - 18), (x + dx - 8, base - 34)], "#A63D2F")
    hill(a, (690, 560), (860, 535), (1080, 525), (1240, 535), "#2BA08F")
    for tx, tb, h, lean, light, dark in [
        (1208, 560, 150, 8, "#E8503F", "#CC3E30"), (1166, 562, 112, -6, "#F5C04A", "#E0A62E"), (815, 562, 130, -8, "#E8503F", "#CC3E30"),
        (858, 562, 96, 6, "#F5C04A", "#E0A62E"), (772, 564, 92, -4, "#E8503F", "#CC3E30"), (1232, 564, 92, 2, "#F5C04A", "#E0A62E"),
    ]:  # fmt: skip
        tulip(a, tx, tb, h, lean, light, dark)
    horns(a, 1192, 300, 0.8, gold, 5)
    horns(a, 806, 330, 0.8, gold, 5)
    for px, py in [(1192, 322), (806, 352)]:
        a.poly([(px, py - 10), (px + 9, py), (px, py + 10), (px - 9, py)], gold)
    a.save("nauryz")


if __name__ == "__main__":
    for draw in (autumn, winter, new_year, spring, nauryz):
        draw()
        print(f"{draw.__name__}: {(OUT / f'{draw.__name__}.png').stat().st_size // 1024} KB")
