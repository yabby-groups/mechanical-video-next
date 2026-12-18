"""Geometry-projected annotations and two explicitly magnified displacement views."""
import json
import os
from pathlib import Path
import sys
from functools import lru_cache
from math import atan2, cos, hypot, sin

from PIL import Image, ImageDraw, ImageFont


LIGHT = "#e9f1f5"
QUIET = "#b4c6d0"
BLUE = "#8ce9ff"
AMBER = "#ffbf72"
MINT = "#92ead1"
INK = "#101d28"
RED = "#ffad9d"


@lru_cache(maxsize=24)
def font(size):
    path = os.environ.get("QR_LABEL_FONT", "/System/Library/Fonts/Hiragino Sans GB.ttc")
    return ImageFont.truetype(path, size)


class Overlay:
    """Use a 640×360 design coordinate system at draft and final resolutions."""
    def __init__(self, image):
        self.layer = Image.new("RGBA", image.size)
        self.draw = ImageDraw.Draw(self.layer)
        self.scale = image.width/640
        self.image = image

    def scale_point(self, point):
        return tuple(round(v*self.scale) for v in point)

    def xy(self, point):
        return point[0]*640, point[1]*360

    def line(self, points, color, width=1):
        self.draw.line([self.scale_point(p) for p in points], fill=color,
                       width=max(1, round(width*self.scale)), joint="curve")

    def text(self, point, text, color=LIGHT, size=15, anchor="la", stroke=True):
        self.draw.text(self.scale_point(point), text, font=font(round(size*self.scale)), fill=color,
                       anchor=anchor, stroke_width=round(self.scale) if stroke else 0, stroke_fill=INK)

    def rect(self, box, color=(12, 25, 36, 232), outline=None, radius=6):
        self.draw.rounded_rectangle((*self.scale_point(box[:2]), *self.scale_point(box[2:])),
                                    radius=round(radius*self.scale), fill=color, outline=outline,
                                    width=max(1, round(self.scale)))

    def dot(self, point, color, r=3):
        x, y = point
        self.draw.ellipse((*self.scale_point((x-r, y-r)), *self.scale_point((x+r, y+r))), fill=color)

    def arrow(self, a, b, color, width=2):
        self.line([a, b], color, width)
        angle = atan2(b[1]-a[1], b[0]-a[0])
        for side in (-1, 1):
            edge = angle+side*.45
            self.line([(b[0]-8*cos(edge), b[1]-8*sin(edge)), b], color, width)

    def leader(self, target, elbow, text, color=QUIET, anchor="la"):
        x, y = elbow
        self.line([target, elbow, (x+14 if anchor == "la" else x-14, y)], color)
        self.dot(target, color, 2.5)
        self.text((x+18 if anchor == "la" else x-18, y-9), text, color, 13, anchor)

    def result(self):
        return Image.alpha_composite(self.image.convert("RGBA"), self.layer).convert("RGB")


def corner(g, text, *, bottom=False):
    g.text((24, 278 if bottom else 23), text, QUIET, 13)


def near_cam(g, row, seat=False):
    pivot, cam = g.xy(row["pivot"]), g.xy(row["cam"])
    g.line([pivot, cam], AMBER, 2)
    g.dot(pivot, LIGHT, 3)
    g.dot(cam, AMBER, 2.5)
    if seat:
        x, y = g.xy(row["seat"])
        g.line([(x, y-7), (x, y+7)], BLUE, 2)
        g.dot((x, y), LIGHT, 2)


def arc_graphic(g, row, shot, t):
    g.text((616, 23), "同类内藏凸轮 · 原理示意", QUIET, 13, "ra")
    if shot == "arc":
        points = [g.xy(item) for item in row["arc"]]
        if t > .82:
            g.line(points, AMBER, 2.5)
            g.dot(points[0], AMBER, 2)
            g.dot(points[-1], AMBER, 4)
        a, b = g.xy(row["travel_start"]), g.xy(row["travel_now"])
        g.line([a, b], BLUE, 3)
        g.dot(b, BLUE, 3)
        return
    a, b = g.xy(row["travel_start"]), g.xy(row["travel_now"])
    y = a[1]-21
    g.line([a, (a[0], y-8)], QUIET)
    g.line([b, (b[0], y-8)], BLUE)
    g.line([(a[0], y), (b[0], y)], BLUE, 2)
    # Both ticks derive from the camera-projected outer clamping face.
    x, base = 454, 283
    g.rect((430, 246, 608, 301), outline="#436575")
    g.text((445, 254), "壳体位移 · 放大", QUIET, 12)
    g.line([(x, base), (592, base)], "#3d6476")
    g.line([(x, base-7), (x, base+7)], QUIET)
    tip = x+max(0, b[0]-a[0])*5
    g.line([(x, base), (tip, base)], BLUE, 2)
    g.dot((tip, base), BLUE, 4)
    g.line([b, (430, 268)], (129, 192, 214, 140))


def shell_and_rod(g, row, shot, t):
    if shot == "through-axle":
        corner(g, "沿轮轴剖开")
        if 1.0 < t < 5.1:
            x, y = g.xy(row["axle"])
            if 105 < x < 550:
                g.leader((x, y), (x-23, y-57), "空心轮轴", QUIET, "ra")
        return
    if shot == "exploded":
        if t > .6:
            x, y = g.xy(row["rod"])
            g.leader((x, y), (x+32, 112), "贯穿钢杆", BLUE)
        return
    if shot == "sandwich":
        for key in ("left", "right"):
            x, y = g.xy(row[key][1])
            dx = 29 if key == "left" else -29
            g.leader((x, y), (x+dx, y-93), "叉端", BLUE, "la" if dx > 0 else "ra")
        return
    if shot == "take-up":
        corner(g, "夹面间隙 · 局部放大")
    for key in ("left", "right"):
        a, b = [g.xy(point) for point in row[key]]
        loaded = row["load"] > 1e-5
        if loaded or hypot(a[0]-b[0], a[1]-b[1]) < .12:
            g.line([(b[0], b[1]-8), (b[0], b[1]+8)], BLUE if loaded else LIGHT, 2)
        elif shot == "take-up":
            g.line([a, b], AMBER, 3)
            g.dot(a, AMBER, 2)
            g.dot(b, QUIET, 2)
    if shot == "take-up":
        for x, key in ((254, "left"), (390, "right")):
            a, b = [g.xy(point) for point in row[key]]
            local = (a[0]-b[0])*28
            y = 244
            g.line([(x-65, y), (x+65, y)], "#3c5b69")
            g.line([(x, y-9), (x, y+9)], LIGHT, 2)
            g.line([(x+local, y-9), (x+local, y+9)], AMBER if abs(local) > .5 else BLUE, 2)
            g.line([b, (x, y-14)], (123, 172, 196, 125))
        return
    left, right, y = 263, 389, 260
    g.rect((left-57, 218, right+57, 299), outline="#436575")
    g.text(((left+right)/2, 228), "钢杆形变 · 放大", QUIET, 13, "ma")
    for x in (left, right):
        g.line([(x, y-9), (x, y+9)], QUIET)
    delta = 22*row["load"]/row["peak_load"]
    g.line([(left-delta, y), (right+delta, y)], BLUE, 3)
    for x in (left-delta, right+delta):
        g.dot((x, y), BLUE, 3)
    g.text(((left+right)/2, 278), "贴合时的杆长为基准", QUIET, 10, "ma")
    for key, edge in (("rod_start", left-54), ("rod_end", right+54)):
        x, z = g.xy(row[key])
        g.line([(x, z), (edge, 237)], (125, 175, 197, 150))


def overcenter(g, row, shot, t):
    g.text((616, 23), "同类内藏凸轮 · 原理示意", QUIET, 13, "ra")
    if shot == "first-reverse" and t < .73:
        return
    near_cam(g, row)
    if shot != "first-reverse":
        sx, sy = g.xy(row["stop"])
        if shot in ("stop", "bias") and t > 1.0:
            g.dot((sx, sy), MINT, 4)
    x, y = 427, 192
    g.rect((x, y, 617, y+103), outline="#436575")
    g.text((x+14, y+10), "钢杆形变 · 局部放大", LIGHT, 13)
    baseline, peak = x+84, x+153
    g.line([(x+18, y+53), (x+172, y+53)], "#466b7d")
    for tick in (baseline, peak):
        g.line([(tick, y+42), (tick, y+64)], QUIET)
    g.text((baseline, y+74), "闭合", QUIET, 12, "ma")
    g.text((peak, y+74), "最高点", QUIET, 12, "ma")
    lift = (row["load"]-row["stop_load"])/(row["peak_load"]-row["stop_load"])
    tip = baseline+(peak-baseline)*max(-.85, min(1., lift))
    g.dot((tip, y+53), BLUE, 4)
    if shot == "first-reverse":
        return
    if shot == "bias":
        sx, sy = g.xy(row["seat"])
        px, py = g.xy(row["pivot"])
        g.arrow((px+46, py+3), (px+8, py+3), BLUE)
        g.dot((sx, sy), LIGHT, 2)
        g.leader(g.xy(row["stop"]), (397, 84), "闭合止挡", MINT)


def comparison(g, readings, t):
    corner(g, "只改螺帽起点 · 同等可用手力示意")
    g.text((616, 23), "同类内藏凸轮", QUIET, 13, "ra")
    for x in (214, 426):
        g.line([(x, 57), (x, 296)], "#324f5f")
    columns = (107, 320, 533)
    labels = ("间隙过大", "间隙适中", "间隙过小")
    colors = (AMBER, MINT, RED)
    for i, (x, row, label, color) in enumerate(zip(columns, readings, labels, colors, strict=True)):
        emphasis = 0 if 3.0 < t < 6.62 else 2 if 6.62 <= t < 11.0 else 1 if t >= 11.0 else None
        g.text((x, 63), label, color if emphasis in (None, i) else QUIET, 16, "ma")
        a, b = [g.xy(point) for point in row["right"]]
        y, base = 225, x-8
        separation = max(0., (a[0]-b[0])*55)
        g.line([b, (base, y-15)], (129, 192, 214, 120))
        g.line([(x-35, y), (x+78, y)], "#466b7d")
        g.line([(base, y-10), (base, y+10)], LIGHT, 2)
        g.line([(base+separation, y-10), (base+separation, y+10)],
               AMBER if separation > .5 else BLUE, 2)
        g.text((x, y+17), "夹面间隙放大", QUIET, 11, "ma")
        g.dot(g.xy(row["tip"]), AMBER, 3)
        if (i == 2 and t >= 6.9) or t >= 8.6:
            descriptions = ("手柄到底，仍有缝", "手柄到底，两端夹紧", "提早吃力，未到止挡")
            g.text((x, 276), descriptions[i], color if emphasis in (None, i) else LIGHT, 13, "ma")


def decorate(image, shot, t, rows):
    g = Overlay(image)
    row = rows[0]
    if shot == "wheel" and t < 2.2:
        corner(g, "SHIMANO DEORE XT")
        g.text((25, 42), "HB-M8000", QUIET, 10)
    elif shot in ("first-reverse", "peak", "stop", "return-over", "uphill", "bias"):
        overcenter(g, row, shot, t)
    elif shot in ("through-axle", "exploded", "sandwich", "take-up", "stored-load"):
        shell_and_rod(g, row, shot, t)
    elif shot == "eccentric":
        corner(g, "同类内藏凸轮 · 原理示意")
        near_cam(g, row, seat=True)
    elif shot in ("arc", "short-travel"):
        arc_graphic(g, row, shot, t)
    elif shot == "thread" and t > .55:
        a, b = [g.xy(point) for point in row["tail"]]
        g.line([a, b], BLUE, 2)
        g.dot(b, BLUE, 3)
    elif shot == "compare":
        comparison(g, rows, t)
    return g.result()


def main():
    shot, manifest, output = sys.argv[1:]
    graphics = json.loads(Path(manifest).read_text())
    for name, (source, t, rows) in graphics.items():
        with Image.open(source) as image:
            decorate(image, shot, t, rows).save(Path(output)/name, quality=94, subsampling=0)


if __name__ == "__main__":
    main()
