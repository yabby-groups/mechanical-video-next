"""Render the revised film's picture using the original camera and pose functions."""
import argparse
import json
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scene import build

# Match the baked hold frames in the 67-second reference edit.
MOTION_RANGES = ((.31, .81), (.16, .98), (.35, .89), (.30, .86),
                 (.14, .79), (.05, .95), (0, 0))


def material(name, color, roughness, *, specular=.5):
    shader = bpy.data.materials[name].node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = (*color, 1)
    shader.inputs['Roughness'].default_value = roughness
    shader.inputs['Specular IOR Level'].default_value = specular


def build_quality(index, count):
    scene, pose = build(index, count)
    scene.eevee.taa_render_samples = 8
    scene.eevee.shadow_ray_count = 3
    scene.view_settings.exposure = -.12
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.compression = 12

    bpy.data.lights['Softbox'].energy = 1200
    bpy.data.lights['Softbox'].shadow_filter_radius = 2
    bpy.data.lights['Cross light'].energy = 1000
    bpy.data.lights['Cross light'].use_shadow = False
    bpy.data.lights['Front fill'].energy = 220
    bpy.data.lights['Front fill'].use_shadow = False
    material('Blue enamel bench', (.022, .056, .091), .88, specular=.28)
    material('Honey dyed fibre', (.70, .23, .045), .59)
    material('Pale dyed fibre', (.70, .53, .23), .57)
    material('Schematic warm clay fingers', (.54, .245, .17), .63, specular=.31)
    material('Schematic nail', (.76, .44, .34), .57, specular=.31)
    material('Braided steel', (.47, .55, .62), .37)
    material('Cable insulation', (.018, .037, .060), .65, specular=.26)
    return scene, pose


def render_shot(index, count, frames, directory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene, pose = build_quality(index, count)
    directory.mkdir(parents=True, exist_ok=True)
    low, high = MOTION_RANGES[index]
    first = int(low * (count - 1))
    last = min(count - 1, 1 + int(high * (count - 1)))
    for frame in frames:
        source = min(last, max(first, frame))
        target = directory / f'{frame:05d}.png'
        cached = directory / f'pose-{source:05d}.png'
        if target.exists():
            continue
        if not cached.exists():
            pose(source / 30)
            temporary = cached.with_suffix('.tmp.png')
            scene.render.filepath = str(temporary)
            bpy.ops.render.render(write_still=True)
            temporary.replace(cached)
        target.hardlink_to(cached)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--timing', type=Path, required=True)
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--sample', action='append', type=int, nargs=2,
                        metavar=('SHOT', 'FRAME'))
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    counts = json.loads(args.timing.read_text())
    for index, count in enumerate(counts):
        frames = range(count) if not args.sample else [
            frame for shot, frame in args.sample if shot == index
        ]
        if frames:
            render_shot(index, count, frames, args.directory / f'shot-{index}')


if __name__ == '__main__':
    main()
