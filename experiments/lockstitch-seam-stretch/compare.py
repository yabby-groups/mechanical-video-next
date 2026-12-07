"""Render the seam-path geometry experiment with the project's Pillow and FFmpeg."""

import argparse
import math
import subprocess
from functools import cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


WIDTH, HEIGHT, FPS = 960, 540, 30
DURATION = 17
INTERVALS = 6
PITCH, RISE = 36, 42
MAX_OFFSET = 15
SEGMENT_LENGTH = math.hypot(PITCH, RISE)
INK, LIGHT = "#10212b", "#f7eee0"
STRAIGHT, ZIGZAG, PULL = "#ffbf70", "#79e6d5", "#fc956e"


def stitch_points(center, y, offset, *, zigzag):
    """The zigzag changes its angle while each path segment keeps its length."""
    pitch = PITCH + offset if zigzag else PITCH
    height = math.sqrt(SEGMENT_LENGTH**2 - pitch**2) if zigzag else 0
    left = center - INTERVALS * pitch / 2
    return [(left + index * pitch, y + (-1) ** index * height / 2)
            for index in range(INTERVALS + 1)]


@cache
def font(path, size):
    return ImageFont.truetype(str(path), size)


def arrow(draw, x, y, direction):
    tip = x + 18 * direction
    draw.line((x, y, tip, y), fill=PULL, width=4)
    draw.polygon([(tip, y), (tip - 9 * direction, y - 6),
                  (tip - 9 * direction, y + 6)], fill=PULL)


def panel(draw, cx, offset, font_path, *, zigzag):
    y = 278
    color = ZIGZAG if zigzag else STRAIGHT
    draw.rounded_rectangle((cx - 201, 143, cx + 201, 395), radius=19, fill="#1c3541")
    draw.text((cx, 177), "曲折线迹" if zigzag else "直线线迹", font=font(font_path, 31),
              fill=LIGHT, anchor="mm")
    draw.rounded_rectangle((cx - 173, 211, cx + 173, 332), radius=9, fill="#365461")
    for row in range(222, 329, 14):
        draw.line((cx - 161, row, cx + 161, row), fill="#42636d", width=1)
    draw.line((cx - 168, y, cx + 168, y), fill="#759195", width=1)

    points = stitch_points(cx, y, offset, zigzag=zigzag)
    draw.line(points, fill=color, width=8, joint="curve")
    for px, py in points:
        draw.ellipse((px - 4, py - 4, px + 4, py + 4), fill=color)

    # The arrows mark the same requested end positions in both diagrams.
    # The straight inextensible path cannot reach them, so only its targets move.
    requested = INTERVALS * (PITCH + offset) / 2
    if offset >= 1:
        for direction in (-1, 1):
            marker = cx + direction * requested
            for top in range(243, 317, 15):
                draw.line((marker, top, marker, top + 7), fill=PULL, width=3)
            arrow(draw, marker, 237, direction)
    for px, py in (points[0], points[-1]):
        draw.ellipse((px - 7, py - 7, px + 7, py + 7), fill=color, outline=INK, width=2)
    status = ("折角打开" if zigzag else "线端够不到目标") if offset >= 1 else "起始跨度相同"
    draw.text((cx, 365), status, font=font(font_path, 29), fill=color, anchor="mm")


def frame(second, font_path):
    progress = min(1.0, max(0.0, (second - 3.0) / 5.0))
    offset = MAX_OFFSET * progress * progress * (3 - 2 * progress)
    image = Image.new("RGB", (WIDTH, HEIGHT), INK)
    draw = ImageDraw.Draw(image)
    draw.text((480, 42), "沿缝线拉，哪种针迹还有余量？", font=font(font_path, 39),
              fill=LIGHT, anchor="mm")
    draw.text((480, 101), "几何示意  ·  只看布面缝线路径", font=font(font_path, 28),
              fill="#bfced1", anchor="mm")
    panel(draw, 245, offset, font_path, zigzag=False)
    panel(draw, 715, offset, font_path, zigzag=True)

    if second < 3:
        caption = "两条缝线从同样的跨度开始"
    elif second < 8:
        caption = "橙色标记给出同样的目标跨度"
    elif second < 13:
        caption = "折角张开，线长没变，跨度变大"
    else:
        caption = "实际缝合表现还要用布头试缝"
    draw.text((480, 454), caption, font=font(font_path, 35), fill=LIGHT, anchor="mm")
    return image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--font", required=True, type=Path, help="Path to a Simplified Chinese font")
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    command = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-n",
        "-f", "rawvideo", "-pixel_format", "rgb24", "-video_size", f"{WIDTH}x{HEIGHT}",
        "-framerate", str(FPS), "-i", "pipe:0", "-an", "-c:v", "libx264",
        "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(args.output),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as process:
        for number in range(FPS * DURATION):
            process.stdin.write(frame(number / FPS, args.font).tobytes())
        process.stdin.close()
        if process.wait():
            raise subprocess.CalledProcessError(process.returncode, command)


if __name__ == "__main__":
    main()
