"""Make both release covers from the subtitle-free opening camera frame."""

from argparse import ArgumentParser
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

FONT = "/System/Library/Fonts/Hiragino Sans GB.ttc"


def typography(size):
    return ImageFont.truetype(FONT, size, index=1)


def cover(frame, size, portrait):
    width, height = size
    image_height = 741 if portrait else 815
    origin = height - image_height
    photo = ImageOps.fit(frame, (width, image_height), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", size, "#122936")
    canvas.paste(photo, (0, origin))
    draw = ImageDraw.Draw(canvas)
    # Let the interior's real texture emerge behind the title.
    for y in range(origin, origin + 170):
        fraction = (y - origin) / 170
        alpha = round(255 * (1 - fraction) ** 2)
        overlay = Image.new("RGB", (width, 1), "#122936")
        line = Image.blend(canvas.crop((0, y, width, y + 1)), overlay, alpha / 255)
        canvas.paste(line, (0, y))
    x = 75 if portrait else 79
    tag_y = 127 if portrait else 62
    title_y = 247 if portrait else 123
    title_size = 121 if portrait else 87
    line_gap = 151 if portrait else 104
    draw.text((x, tag_y), "洗碗机", font=typography(46 if portrait else 33),
              fill="#c5dce5", anchor="lt")
    draw.text((x - 6, title_y), "喷臂没接电", font=typography(title_size),
              fill="#f7f7f2", anchor="lt")
    draw.text((x - 6, title_y + line_gap), "怎么还会转？", font=typography(title_size),
              fill="#ffc47d", anchor="lt")
    return canvas


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("frame", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    with Image.open(args.frame) as image:
        frame = image.convert("RGB")
    for size, filename, portrait in [
        ((1440, 1080), "抖音封面-4x3.jpg", False),
        ((1080, 1440), "小红书封面-3x4.jpg", True),
    ]:
        cover(frame, size, portrait).save(args.output / filename, quality=95, subsampling=0)
