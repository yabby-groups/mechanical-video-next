"""Lighting, surface shading and framing for the revised pump film."""

import argparse
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audience_revision
import scene as original


def studio_look(scene):
    scene.view_settings.exposure = -.12
    for name, power, specular in (
        ("Warm overhead key", .72, .82),
        ("Cold softbox", .66, .53),
        ("Soft face fill", .88, .76),
        ("Narrow edge", .64, .78),
    ):
        lamp = scene.objects[name].data
        lamp.energy *= power
        lamp.specular_factor = specular

    settings = {
        "Steel drum cross section": ((.155, .205, .23), .42, .15),
        "Intake oil": ((.012, .18, .60), .66, .22),
        "Delivery oil": ((.68, .113, .009), .66, .22),
    }
    for material in bpy.data.materials:
        # Blender adds numeric suffixes to the second excavator's materials.
        name = material.name.split(".")[0]
        if name in settings:
            color, roughness, specular = settings[name]
            shader = material.node_tree.nodes.get("Principled BSDF")
            shader.inputs["Base Color"].default_value = (*color, 1)
            shader.inputs["Roughness"].default_value = roughness
            shader.inputs["Specular IOR Level"].default_value = specular

    for obj in scene.objects:
        if obj.type != "MESH" or not obj.data.name.startswith(
            ("A ", "B ", "Low flow ", "High flow ", "Formed bucket sides")
        ):
            continue
        # The sectional ring mesh has curved walls and flat machining faces.
        # Leave its cut ends and horizontal land faces flat.
        for face in list(obj.data.polygons)[2:]:
            if (face.index - 2) % 4 in (2, 3):
                face.use_smooth = True


def port_markers():
    styles = {
        "Intake oil": (.10, .65, 1.0),
        "Delivery oil": (1.0, .48, .13),
        "Oil in transition": (.49, .65, .73),
        "Selected piston witness": (.71, .88, .13),
    }
    markers = {}
    for name, color in styles.items():
        marker = original.surface(f"{name} · bore edge", color, .12, .38)
        shader = marker.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Emission Color"].default_value = (*color, 1)
        shader.inputs["Emission Strength"].default_value = .28
        markers[name] = marker
    return markers


def build(shot, count):
    if shot == 0:
        scene, pose = audience_revision.opening(count)
    elif shot == 3:
        scene, pose = audience_revision.port_transition(audience_revision.SHOE_FRAMES)
    elif shot == 5:
        scene, pose = audience_revision.neutral(count)
    else:
        scene, pose = original.build(shot, count)
    studio_look(scene)

    camera = scene.camera
    cylinder_ports = [obj for obj in scene.objects if " cylinder port " in obj.name]
    marker_materials = port_markers() if cylinder_ports else {}
    if shot == 6:
        up = camera.rotation_euler.to_matrix() @ Vector((0, 1, 0))
        camera.location -= .36 * up
        camera.data.ortho_scale = 7.25

    def quality_pose(time):
        pose(time)
        if shot == 2:
            camera.data.ortho_scale += 1.02
        elif shot == 3:
            tilt = original.ease(time / 1.85)
            camera.data.ortho_scale += 1.02 + .90 * tilt
            up = camera.rotation_euler.to_matrix() @ Vector((0, 1, 0))
            camera.location -= .17 * tilt * up
        for marker in cylinder_ports:
            source = marker.data.materials[0]
            marker.data.materials[0] = marker_materials[source.name]

    return scene, quality_pose


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timing", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--shot", type=int, required=True)
    parser.add_argument("--preview", action="store_true")
    parser.add_argument("--sample", type=float, nargs="+")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    count = json.loads(args.timing.read_text())[args.shot]
    scene, pose = build(args.shot, count)
    if checker := globals().get("check_mechanics"):
        evaluate = lambda graph: original.measure(args.shot, scene, graph)
        if checker(scene, pose, count, evaluate, model=evaluate, substeps=2):
            return

    scene.render.resolution_percentage = 50 if args.preview else 100
    directory = args.directory / f"shot-{args.shot}"
    directory.mkdir(parents=True, exist_ok=True)
    frames = range(0, count, 4 if args.preview else 1)
    if args.sample is not None:
        frames = [round(time * 30) for time in args.sample]
    for frame in frames:
        path = directory / f"{frame:05d}.jpg"
        if path.is_file():
            continue
        pose(frame / 30)
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
