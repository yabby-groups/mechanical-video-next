"""Compose the 16:9 cover from a clean opening render."""

from pathlib import Path
import argparse

from PIL import Image, ImageDraw, ImageFont


FONT = "/System/Library/Fonts/Hiragino Sans GB.ttc"


def make_cover(source, output):
    with Image.open(source) as frame:
        if frame.size != (1920, 1080):
            raise ValueError("Use the native 1080p frame before the title and subtitles")
        photo = frame.convert("RGB")
    canvas = Image.new("RGB", (1920, 1080), "#0b1821")
    # Shift the original framing so the title clears the lever and the axle.
    canvas.paste(photo, (234, 0))
    shade = Image.new("RGBA", canvas.size)
    gradient = ImageDraw.Draw(shade)
    for x in range(1920):
        alpha = round(255*max(0., min(1., (1020-x)/660))**2)
        gradient.line((x, 0, x, 1080), fill=(11, 24, 33, alpha))
    canvas = Image.alpha_composite(canvas.convert("RGBA"), shade).convert("RGB")
    draw = ImageDraw.Draw(canvas)
    small = ImageFont.truetype(FONT, 35, index=1)
    title = ImageFont.truetype(FONT, 119, index=1)
    draw.rounded_rectangle((105, 330, 171, 339), 4, fill="#f1b36a")
    draw.text((103, 369), "自行车前轮快拆", font=small, fill="#becbd4", anchor="lt")
    draw.text((96, 458), "掰一下，", font=title, fill="#f4f3ee", anchor="lt")
    draw.text((98, 611), "就夹紧了？", font=title, fill="#f1b36a", anchor="lt")
    canvas.save(output, quality=95, subsampling=0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    make_cover(args.source, args.output)
