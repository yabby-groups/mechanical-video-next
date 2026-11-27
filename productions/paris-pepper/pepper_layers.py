"""Render the two original porcelain layers for the ingredient comparison."""

from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from scene import aim, finishes, geo, particles, plate


def main():
    destination = Path(sys.argv[sys.argv.index("--") + 1])
    destination.mkdir(parents=True, exist_ok=True)
    for kind, count, seed in (("husk", 27, 26), ("pink", 25, 87)):
        scene, camera = geo.setup(18)
        palette = finishes()
        plate(palette, 0, 0, .90)
        particles(palette, 0, .01, .121, .56, count, (.067, .105), kind, seed)
        aim(camera, (0, 0, .15), (.3, -3.7, 8.6), 2.13)
        scene.render.resolution_x = 650
        scene.render.resolution_y = 610
        scene.render.film_transparent = True
        scene.render.image_settings.file_format = "PNG"
        scene.render.image_settings.color_mode = "RGBA"
        scene.render.filepath = str(destination / f"{kind}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
