"""Render the LCD episode's revised picture at the original cut and pose timings."""

import argparse
import json
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scene as original


def shader(material):
    return bpy.data.materials[material].node_tree.nodes["Principled BSDF"]


def luminous_color(material, color, strength):
    inputs = shader(material).inputs
    # Fine diagram marks have a stable color across the studio's light sources.
    inputs["Base Color"].default_value = (.008, .008, .008, 1)
    inputs["Specular IOR Level"].default_value = 0
    inputs["Emission Color"].default_value = (*color, 1)
    inputs["Emission Strength"].default_value = strength


def refine_water():
    bed = bpy.data.objects["River bed"]
    bed.scale.y = 3
    river = shader("Water colour over the riverbed")
    river.inputs["Base Color"].default_value = (.029, .110, .103, 1)
    river.inputs["Metallic"].default_value = .02
    river.inputs["Roughness"].default_value = .76
    river.inputs["Specular IOR Level"].default_value = .22
    tree = bpy.data.materials["Water colour over the riverbed"].node_tree
    position = tree.nodes.new("ShaderNodeTexCoord")
    noise = tree.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 6
    noise.inputs["Detail"].default_value = 3
    bump = tree.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = .28
    bump.inputs["Distance"].default_value = .035
    tree.links.new(position.outputs["Object"], noise.inputs["Vector"])
    tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    tree.links.new(bump.outputs["Normal"], river.inputs["Normal"])
    for obj in bpy.context.scene.objects:
        if obj.type == "MESH" and any(
            mat.name in {"Slate stones", "Ochre river stones"} for mat in obj.data.materials
        ):
            for polygon in obj.data.polygons:
                polygon.use_smooth = True
            smooth_contour = obj.modifiers.new("Pebble contour", "SUBSURF")
            smooth_contour.levels = smooth_contour.render_levels = 1
    edge = bpy.data.objects["Teal edge"].data
    edge.energy = 720
    edge.color = (.62, .82, 1)
    glare = shader("Variable reflected glare").inputs
    glare["Roughness"].default_value = .52
    glare["Specular IOR Level"].default_value = .18


def refine_picture(kind):
    aluminum = shader("Brushed aluminum").inputs
    aluminum["Roughness"].default_value = .43
    acetate = shader("Deep russet acetate").inputs
    acetate["Roughness"].default_value = .37

    luminous_color("Source field", (.035, .48, 1), 1.26)
    luminous_color("Field locus", (.027, .27, 1), .80)
    luminous_color("Transmission axis", (1, .32, .035), 1.24)
    luminous_color("Gold guide", (1, .31, .04), .35)
    luminous_color("Construction marks", (.28, .36, .43), .29)

    if kind == "field":
        guide = original.glow("Neutral propagation axis", (.56, .62, .65), .65)
        for name in ("Propagation", "Propagation tip", "Propagation label"):
            bpy.data.objects[name].data.materials[0] = guide
        luminous_color(guide.name, (.56, .62, .65), .74)
    if kind == "layers":
        glass = original.surface("Blue-grey LC panel", (.05, .25, .32), .22, .38)
        bpy.data.objects["Liquid-crystal panel"].data.materials[0] = glass
        backing = original.glow("Diffuse backlight", (.83, .84, .72), .55)
        bpy.data.objects["Backlight"].data.materials[0] = backing
    if kind == "projection":
        for name in ("Transmitted E field", "Transmitted E field tip"):
            bpy.data.objects[name].data.bevel_depth = .031
    if kind == "water":
        refine_water()

    for obj in bpy.context.scene.objects:
        if obj.type == "CURVE" and obj.data.bevel_depth:
            obj.data.bevel_resolution = 4


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timing", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--samples", type=Path, help="Optional JSON mapping shots to frame lists")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    counts = json.loads(args.timing.read_text())
    samples = json.loads(args.samples.read_text()) if args.samples else None
    for index, (kind, count) in enumerate(zip(original.SHOTS, counts, strict=True)):
        if samples is not None and str(index) not in samples:
            continue
        scene, pose = original.build(kind, (count - 1) / 30)
        refine_picture(kind)
        scene.eevee.taa_render_samples = 12
        scene.render.image_settings.file_format = "PNG"
        scene.render.image_settings.color_mode = "RGB"
        scene.render.image_settings.compression = 25
        folder = args.directory / f"shot-{index}"
        folder.mkdir(parents=True, exist_ok=True)
        frames = range(count) if samples is None else samples[str(index)]
        cached = {}
        print(f"{kind}: rendering {len(frames)} frames", flush=True)
        for frame in frames:
            out = folder / f"{frame:05d}.png"
            source = original.pose_frame(index, count, frame)
            if not out.exists():
                if source in cached:
                    out.hardlink_to(cached[source])
                else:
                    pose(source / 30)
                    temporary = folder / "rendering.png"
                    scene.render.filepath = str(temporary)
                    bpy.ops.render.render(write_still=True)
                    temporary.replace(out)
            cached[source] = out


if __name__ == "__main__":
    main()
