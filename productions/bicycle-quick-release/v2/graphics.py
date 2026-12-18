"""Geometry-projected annotations and two explicitly magnified displacement views."""
import json
import os
from pathlib import Path
import sys
from functools import lru_cache
from math import atan2, cos, hypot, pi, sin

from PIL import Image, ImageDraw, ImageFont

import motion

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


def title(g, heading, detail=None):
    g.rect((24, 24, 29, 48), BLUE, radius=2)
    g.text((39, 22), heading, LIGHT, 20)
    if detail:
        g.text((40, 51), detail, QUIET, 12)


def overcenter(g, row, shot, t):
    clamp = row["clamp"]
    at_peak = motion.load(pi, motion.GAP)
    at_stop = motion.load(motion.STOP, motion.GAP)
    difference = (clamp-at_stop)/(at_peak-at_stop)
    x, y = 376, 104
    reverse = shot in ("first-reverse", "return-over")
    title(g, "过中心快拆" if shot == "first-reverse" else "凸轮的最高点",
          "从闭合位置往回掰" if reverse else "同一根钢杆 · 两个位置")
    g.rect((x, y, 612, y+151), outline="#476075")
    g.text((x+14, y+11), "钢杆形变 · 局部放大", LIGHT, 15)
    left, baseline, peak = x+24, x+126, x+201
    g.line([(left, y+71), (x+218, y+71)], "#395565")
    for tick in (baseline, peak):
        g.line([(tick, y+46), (tick, y+90)], "#719097")
    g.text((baseline, y+101), "闭合", QUIET, 13, "ma")
    g.text((peak, y+101), "最高点", QUIET, 13, "ma")
    tip = baseline+(peak-baseline)*max(-1.19, min(1., difference))
    if difference < -1E-6:
        g.arrow((baseline, y+71), (tip, y+71), BLUE)
    elif difference > .001:
        g.arrow((baseline, y+71), (tip, y+71), BLUE, 3)
    g.dot((tip, y+71), BLUE, 5)
    if reverse:
        status = "反掰前" if difference < .02 else ("钢杆先伸长" if difference < .94 else "夹得更紧了")
    elif shot == "peak":
        status = "钢杆还在伸长" if difference < .94 else "夹紧量最大"
    else:
        status = "越过最高点，略微回缩" if t > .8 else "夹紧量最大"
    g.text((x+14, y+124), status, BLUE, 13)
    pivot, cam = g.xy(row["pivot"]), g.xy(row["cam"])
    g.line([pivot, cam], AMBER, 2)
    g.dot(pivot, LIGHT)
    g.dot(cam, AMBER, 2.5)
    g.leader(g.xy(row["tip"]), (161, 280), "手柄", AMBER, "ra")
    if shot == "stop" and t > 1.05:
        g.text((40, 83), "手柄抵住止挡，钢杆仍有拉力", BLUE, 14)


def shaft(g, row, shot, t):
    if shot == "exploded":
        title(g, "手柄、钢杆、螺帽在同一条轴线上")
        g.leader(g.xy(row["pivot"]), (109, 264), "手柄", AMBER, "ra")
        g.leader(g.xy(row["rod"]), (282, 210), "贯穿钢杆", BLUE)
        g.leader(g.xy(row["nut"]), (515, 99), "螺帽", LIGHT)
        return
    if shot == "through-axle":
        title(g, "细钢杆穿过空心轮轴")
        if t < 1.8:
            g.leader(g.xy(row["pivot"]), (140, 219), "手柄支点", AMBER, "ra")
        elif t > 3.7:
            g.leader(g.xy(row["nut"]), (513, 93), "调节螺帽", BLUE)
        rod = g.xy(row["rod"])
        g.line([(28, rod[1]), (611, rod[1])], (122, 225, 250, 110), 1)
        g.text((320, 264), "贯穿钢杆", BLUE, 15, "ma")
        return
    if shot == "sandwich":
        title(g, "前叉脚夹在哪儿？")
        for label, key, own_x in (("近侧叉端", "left", 134), ("远侧叉端", "right", 518)):
            g.leader(g.xy(row[key][1]), (own_x, 108), label, MINT, "la" if own_x < 300 else "ra")
        g.leader(g.xy(row["axle"]), (362, 227), "空心花鼓轴", BLUE)
        return
    if shot == "take-up":
        title(g, "先收去间隙，再拉紧钢杆")
    else:
        title(g, "手松开，钢杆仍在拉")
    for index, key in enumerate(("left", "right")):
        a, b = [g.xy(p) for p in row[key]]
        if hypot(a[0]-b[0], a[1]-b[1]) > 1.4:
            g.line([(a[0], a[1]-22), a, b, (b[0], b[1]-22)], AMBER, 2)
            g.text(((a[0]+b[0])/2, a[1]+12), "间隙", AMBER, 12, "ma")
        elif row["clamp"] > 0:
            g.line([(b[0], b[1]-20), (b[0], b[1]+9)], BLUE, 2.5)
            offset = 36 if index else -36
            g.arrow((b[0]+offset, b[1]+34), (b[0]+offset/4, b[1]+34), BLUE)
    if shot == "stored-load":
        g.rect((179, 222, 460, 298), outline="#476075")
        g.text((320, 232), "贴合时  /  夹紧后", LIGHT, 14, "ma")
        left, right, y = 243, 396, 274
        for x in (left, right):
            g.line([(x, y-12), (x, y+13)], QUIET)
        g.line([(left-19, y), (right+19, y)], BLUE, 3)
        g.dot((left-19, y), BLUE)
        g.dot((right+19, y), BLUE)
        g.text((320, 281), "形变放大", BLUE, 11, "ma")


def eccentric(g, row, shot, t):
    pivot, cam = g.xy(row["pivot"]), g.xy(row["cam"])
    g.dot(pivot, LIGHT)
    g.dot(cam, AMBER)
    g.line([pivot, cam], AMBER, 2)
    if shot == "eccentric":
        title(g, "转轴偏在一边")
        g.leader(pivot, (181, 222), "转轴", LIGHT, "ra")
        g.leader(cam, (369, 115), "凸轮圆心", AMBER)
        if t > 1.45:
            g.leader(g.xy(row["face_b"]), (383, 197), "凸轮推着壳体走", BLUE)
        return

    if shot == "short-travel":
        title(g, "手走得远，壳体只走一点")
        a, b = g.xy(row["face_a"]), g.xy(row["face_b"])
        y = a[1]-26
        g.line([a, (a[0], y-17)], QUIET)
        g.line([b, (b[0], y-17)], BLUE)
        g.arrow((a[0], y), (b[0], y), BLUE)
        g.leader(((a[0]+b[0])/2, y-10), (412, 104), "这一小段是壳体行程", BLUE)
        g.text((42, 274), "小位移 · 大推力", AMBER, 17)
        return
    title(g, "同一段转角，两种行程")
    a, b = g.xy(row["face_a"]), g.xy(row["face_b"])
    arc = [g.xy(p) for p in row["arc"]]
    if t > .96:
        g.line(arc, AMBER, 3)
        g.dot(arc[0], AMBER)
        g.dot(arc[-1], AMBER)
        g.text((max(73, arc[-1][0]-20), min(283, arc[-1][1]+36)), "手柄末端", AMBER, 14, "ma")
    g.line([a, b], BLUE, 3)
    g.dot(a, BLUE, 2)
    g.dot(b, BLUE, 3)
    if t >= .94:
        x, y = 430, 52
        g.rect((x, y, 616, y+91), outline="#476075")
        g.text((x+13, y+11), "壳体 · 位移放大", LIGHT, 14)
        g.line([(b[0], b[1]), (x, y+65)], "#7599a9")
        baseline = x+25
        tip = baseline+max(0., b[0]-a[0])*4.1
        g.line([(baseline, y+45), (baseline, y+75)], QUIET)
        if tip > baseline+5:
            g.arrow((baseline, y+60), (tip, y+60), BLUE)
        g.dot((tip, y+60), BLUE)


def comparison(g, readings, t):
    title(g, "同一只手柄，只改螺帽起点", "示意对照 · 相同可用手力")
    for x in (214, 426):
        g.line([(x, 75), (x, 298)], "#314b5d")
    captions = ("间隙大", "间隙适中", "间隙太小")
    states = ("手柄到底 · 夹面仍有缝", "手柄到底 · 两端夹紧", "提早吃力 · 未到止挡")
    for x, row, label, state, color in zip((107, 320, 533), readings, captions, states,
                                            (AMBER, MINT, RED), strict=True):
        focus = 0 if 3.05 < t < 6.47 else 2 if 6.47 <= t < 11.0 else 1 if t >= 11.0 else None
        if focus is not None and x == (107, 320, 533)[focus]:
            g.rect((x-97, 75, x+97, 291), (21, 40, 53, 55), color)
        g.text((x, 84), label, color, 15, "ma")
        for key in ("left", "right"):
            a, b = [g.xy(p) for p in row[key]]
            if abs(a[0]-b[0]) > .45:
                g.line([(a[0], a[1]-11), a, b, (b[0], b[1]-11)], AMBER, 2)
            elif row["clamp"] > 0:
                g.line([(b[0], b[1]-9), (b[0], b[1]+6)], BLUE, 2)
        # The far clip's measured contact gap is repeated in a magnified strip.
        a, b = [g.xy(p) for p in row["right"]]
        separation = max(0., (a[0]-b[0])*9)
        y = 130
        g.line([(x-28, y), (x+42, y)], "#4b6579")
        g.line([(x-8, y-9), (x-8, y+9)], MINT, 3)
        g.line([(x-8+separation, y-9), (x-8+separation, y+9)],
               AMBER if separation >= 1 else BLUE, 2)
        g.text((x, 145), "夹面间隙放大", QUIET, 10, "ma")
        if t > 2.53:
            g.rect((x-98, 256, x+98, 284), outline="#385362")
            g.text((x, 262), state, color, 13, "ma")
        # A common line makes the very different stop angles readable at a glance.
        pivot = g.xy(row["pivot"])
        foot = (pivot[0]+17, pivot[1]+40)
        g.line([pivot, foot], "#70909c")
        g.dot(g.xy(row["tip"]), AMBER, 2)


def decorate(image, shot, t, rows):
    g = Overlay(image)
    row = rows[0]
    if shot in ("first-reverse", "peak", "stop", "return-over"):
        overcenter(g, row, shot, t)
    elif shot in ("through-axle", "exploded", "sandwich", "take-up", "stored-load"):
        shaft(g, row, shot, t)
    elif shot in ("eccentric", "arc", "short-travel"):
        eccentric(g, row, shot, t)
    elif shot == "thread":
        title(g, "螺帽设定夹面的起点")
        g.leader(g.xy(row["nut"]), (471, 111), "沿螺纹旋进", BLUE)
    elif shot == "compare":
        comparison(g, rows, t)
    elif shot == "bias":
        title(g, "过中心之后，拉力把手柄带向止挡")
        px, py = g.xy(row["pivot"])
        g.arrow((px-1, py-18), (px-70, py-18), BLUE)
        g.text((px-72, py-41), "钢杆对凸轮的拉力", BLUE, 13, "ma")
        tx, ty = g.xy(row["tip"])
        g.arrow((tx+23, ty-24), (tx-22, ty-24), AMBER, 3)
        g.text((472, 248), "倾向继续关上", AMBER, 14, "ma")
    elif shot == "uphill":
        title(g, "反掰第一下，要先推回坡顶")
        g.rect((381, 88, 611, 230), outline="#476075")
        g.text((395, 100), "凸轮推进量 · 示意", LIGHT, 14)
        points = [(403+7*i, 162+.126*(i-16)**2) for i in range(27)]
        g.line(points, QUIET, 2)
        g.dot(points[16], BLUE, 5)
        g.arrow(points[24], points[19], AMBER)
        g.text((514, 128), "最高点", BLUE, 12, "ma")
        g.text((568, 197), "闭合", QUIET, 12, "ma")
    elif shot == "release":
        if t >= 1.45:
            g.text((49, 54), "过顶之后，才真正卸力", BLUE, 17)
    return g.result()


def main():
    shot, manifest, output = sys.argv[1:]
    graphics = json.loads(Path(manifest).read_text())
    for name, (source, t, rows) in graphics.items():
        with Image.open(source) as image:
            decorate(image, shot, t, rows).save(Path(output)/name, quality=94, subsampling=0)


if __name__ == "__main__":
    main()
