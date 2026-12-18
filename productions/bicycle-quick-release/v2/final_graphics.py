"""Inspection crops and model-driven extension detail for the finished XT edit."""

import json
from pathlib import Path
import sys

from PIL import Image
from graphics import AMBER, BLUE, INK, LIGHT, MINT, QUIET, Overlay, corner


# All views use the fixed 640×360 design frame, then scale with the output.
MAIN_CROP = (53, 48, 291, 217)
MAIN_VIEW = (21, 49, 375, 301)
FACE_CROP = (474, 166, 584, 213)
FACE_VIEW = (397, 206, 617, 300)


def crop_view(image, canvas, crop, view):
    source_scale = image.width/640
    region = image.crop(tuple(round(p*source_scale) for p in crop))
    scale = canvas.width/640
    size = (round((view[2]-view[0])*scale), round((view[3]-view[1])*scale))
    canvas.paste(region.resize(size, Image.Resampling.LANCZOS),
                 (round(view[0]*scale), round(view[1]*scale)))


def place(point, crop, view):
    x, y = point[0]*640, point[1]*360
    return (view[0]+(x-crop[0])*(view[2]-view[0])/(crop[2]-crop[0]),
            view[1]+(y-crop[1])*(view[3]-view[1])/(crop[3]-crop[1]))


def extension_detail(g, row):
    g.rect((397, 49, 617, 173), color=(15, 30, 42, 255), outline="#2f4c5b", radius=3)
    g.text((410, 58), "钢杆伸长 · 放大示意", LIGHT, 14)
    zero, maximum, y = 546, 592, 89
    extension = row["extension"]
    peak = row["peak_load"]
    tip = zero+(maximum-zero)*min(1., extension/peak)
    g.line([(415, y), (tip, y)], BLUE, 7)
    g.line([(zero, y-7), (zero, y+8)], LIGHT, 1)
    g.line([(tip, y-7), (tip, y+8)], BLUE, 2)
    g.text((zero, 103), "原长", QUIET, 10, "ma")
    # The tiny closed-to-peak movement is expanded again around the same rod tip.
    # Clip the tip once it passes out of the detail window on the release stroke.
    top, bottom = 139, 154
    left, right = 503, 598
    closed, summit = 553, 585
    g.text((410, 138), "峰顶细节", QUIET, 12)
    g.line([(left, top), (right, top)], "#385668")
    g.line([(left, bottom), (right, bottom)], "#385668")
    g.line([(closed, top-5), (closed, bottom+5)], QUIET)
    g.line([(summit, top-5), (summit, bottom+5)], AMBER)
    hover = closed+(summit-closed)*(extension-row["stop_load"])/(peak-row["stop_load"])
    if hover >= left:
        g.line([(left, 147), (min(summit, hover), 147)], BLUE, 7)
        g.line([(min(summit, hover), top), (min(summit, hover), bottom)], BLUE, 2)
    g.text((closed, 160), "闭合", QUIET, 9, "ma")
    g.text((summit, 160), "峰顶", AMBER, 9, "ma")


def inspection(image, shot, t, row, *, size=None):
    canvas = Image.new("RGB", size or image.size, "#0c1924")
    crop_view(image, canvas, MAIN_CROP, MAIN_VIEW)
    crop_view(image, canvas, FACE_CROP, FACE_VIEW)
    g = Overlay(canvas)

    opening = shot in {"return-over", "uphill", "release"}
    loaded = row["extension"] > .00005
    at_peak = row["extension"] >= row["peak_load"]-.000001
    at_stop = abs(row["theta"]-row["stop_theta"]) < .0002
    feedback = ("夹面分离 · 已卸力" if not loaded and row["gaps"][1] > .0001 else
                "钢杆回到原长" if not loaded else
                "反向过峰 · 正在卸力" if shot == "release" and not at_peak else
                "回到同一峰顶" if shot in {"return-over", "uphill", "release"} and at_peak else
                "达到峰顶" if at_peak else
                "回落一点 · 仍夹紧" if at_stop else
                "过峰 · 略回落" if shot == "stop" else
                "反掰 · 又拉长一点" if opening else "凸轮压向峰顶")
    g.text((21, 18), feedback, LIGHT, 17)

    pivot, cam, contact = (place(row[key], MAIN_CROP, MAIN_VIEW)
                           for key in ("pivot", "cam", "contact"))
    g.line([pivot, cam, contact], (*bytes.fromhex("ffbf72"), 180), 1)
    g.dot(pivot, LIGHT, 2)
    g.dot(cam, AMBER, 2)
    x, y = contact
    g.line([(x, y-7), (x, y+7)], AMBER, 2)
    if at_stop:
        sx, sy = place(row["stop"], MAIN_CROP, MAIN_VIEW)
        g.dot((sx, sy), MINT, 3)
        if shot == "bias" and t >= .55:
            # The seat pushes back on the journal below its axis at the closed stop.
            g.line([(x, y), (x-26, y)], AMBER, 1)
            g.line([(x-21, y-3), (x-26, y), (x-21, y+3)], AMBER, 1)
            g.line([(sx, sy), (sx-14, sy+15), (sx-34, sy+15)], MINT, 1)
            g.text((sx-37, sy+15), "止挡", MINT, 11, "rm")
    for key, crop, view in (("left", MAIN_CROP, MAIN_VIEW), ("right", FACE_CROP, FACE_VIEW)):
        fixed, moving = [place(p, crop, view) for p in reversed(row[key])]
        color = MINT if loaded else AMBER
        if abs(fixed[0]-moving[0]) <= .6:
            g.line([(fixed[0], fixed[1]-6), (fixed[0], fixed[1]+6)], color, 2)
        else:
            fx, fy = fixed
            mx, my = moving
            g.line([(fx, fy-7), (fx, fy+7)], QUIET, 1)
            g.line([(mx, my-7), (mx, my+7)], color, 1)
            g.line([fixed, moving], color, 2)
    far = "螺帽侧夹面 · 贴合" if row["gaps"][1] < .0001 else "螺帽侧夹面 · 已分离"
    g.text((397, 185), far, MINT if loaded else AMBER, 14)
    extension_detail(g, row)
    return g.result()


def decorate(image, shot, t, row):
    if "extension" in row:
        return inspection(image, shot, t, row)
    g = Overlay(image)
    if shot == "eccentric":
        corner(g, "同类内藏凸轮")
        if t > 2.0:
            a, b = (g.xy(row[key]) for key in ("pivot", "cam"))
            g.line([a, b], AMBER, 1)
            g.dot(a, LIGHT, 2)
            g.dot(b, AMBER, 2)
    return g.result()


def main():
    shot, manifest, output = sys.argv[1:]
    for name, (source, t, row) in json.loads(Path(manifest).read_text()).items():
        with Image.open(source) as image:
            decorate(image, shot, t, row).save(Path(output)/name, quality=94, subsampling=0)


if __name__ == "__main__":
    main()
