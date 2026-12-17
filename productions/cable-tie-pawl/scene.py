"""Single cutaway shot of the cable tie's ramp, return and locking contact."""

import argparse
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blender"))
from cinematic import area, render_settings, studio_world, surface


PITCH = 1.05
TOOTH_HEIGHT = 0.34
BACKLASH = 0.19
CLEARANCE = 0.025
STRAP_TOP = 0.0
PAWL_ROOT = -2.22


def extrude(name, outline, front, back, material):
    size = len(outline)
    vertices = [(x, y, z) for y in (front, back) for x, z in outline]
    faces = [tuple(range(size)), tuple(reversed(range(size, size * 2)))]
    faces.extend((i, size + i, size + (i + 1) % size, (i + 1) % size) for i in range(size))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    mesh.materials.append(material)
    return obj


def rectangle(name, left, right, bottom, top, front, back, material):
    return extrude(name, [(left, bottom), (right, bottom), (right, top), (left, top)],
                   front, back, material)


def ramp_edges(first, last):
    """Pitch vertices ordered from left to right along the inward face."""
    edges = [(first * PITCH, STRAP_TOP + TOOTH_HEIGHT)]
    for tooth in range(first + 1, last + 1):
        x = tooth * PITCH
        edges.extend(((x, STRAP_TOP), (x, STRAP_TOP + TOOTH_HEIGHT)))
    return edges[:-1]


def position(frame):
    """Two slow forward clicks followed by take-up of the lock clearance."""
    for start, end, left, right in (
        (20, 65, 0, PITCH),
        (85, 130, PITCH, 2 * PITCH),
        (151, 169, 2 * PITCH, 2 * PITCH - BACKLASH),
    ):
        if frame <= end:
            progress = max(0, (frame - start) / (end - start))
            progress = progress * progress * (3 - 2 * progress)
            return left + (right - left) * progress
    return 2 * PITCH - BACKLASH


def lift_at(offset):
    phase = (offset + BACKLASH) % PITCH
    if phase > PITCH - 1e-9:
        phase = 0
    return max(0, TOOTH_HEIGHT * phase / PITCH - CLEARANCE)


def build():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    scene = bpy.context.scene
    studio_world(scene, (0.028, 0.049, 0.082), 0.5)
    shell = surface("Cutaway housing · warm nylon", (0.52, 0.55, 0.62), 0, 0.34)
    strap_material = surface("Moving toothed strap · blue", (0.033, 0.29, 0.44), 0, 0.31)
    pawl_material = surface("Flexing pawl · amber", (0.84, 0.31, 0.043), 0, 0.32)
    mark_material = surface("Tracking mark · light blue", (0.22, 0.68, 0.78), 0, 0.38)

    rectangle("Head roof", -2.07, 2.03, 1.51, 1.92, -0.65, 1.02, shell)
    rectangle("Head floor", -2.08, 2.03, -0.92, -0.53, -0.65, 1.02, shell)
    rectangle("Far side of the guide", -2.07, 2.03, -0.53, 1.51, 0.76, 1.02, shell)
    rectangle("Anchored end of the strap (cropped)", -4.75, -2.07, 1.51, 1.92, -0.56, 0.62, shell)

    pitch_edges = ramp_edges(-9, 7)
    strap = extrude("Strap and teeth", [(pitch_edges[0][0], -0.50), (pitch_edges[-1][0], -0.50)]
                    + list(reversed(pitch_edges)), -0.57, 0.66, strap_material)
    mark = rectangle("Mark on the tooth that stops the pullback", -0.99, -0.88,
                     -0.29, 0.19, -0.58, -0.57, mark_material)
    mark.parent = strap

    lower = [(x - BACKLASH, z + CLEARANCE) for x, z in ramp_edges(-1, 1)]
    pawl = extrude("Integral flexure and its two locking faces",
                   [(PAWL_ROOT, 1.53), *lower, (lower[-1][0], 0.46), (1.16, 0.69),
                    (0.78, 0.86), (-1.40, 1.26), (PAWL_ROOT, 1.83)],
                   -0.57, 0.64, pawl_material)
    neutral = [vertex.co.copy() for vertex in pawl.data.vertices]

    bpy.ops.object.camera_add(location=(0.25, -18, 4.3))
    camera = bpy.context.object
    look = Vector((0.0, 0.0, 0.67))
    camera.rotation_euler = (look - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 9.9
    scene.camera = camera
    area(scene, "Broad key", (-3.5, -5.2, 7.0), look, 630, (5.3, 4.2))
    area(scene, "Fill through cutaway", (3.8, -8, 1.0), look, 270, (4.8, 3.7))
    area(scene, "Rim over the exit", (3, 3, 5.5), look, 450, (4.0, 3.2), (0.69, 0.83, 1))

    def pose(frame):
        offset = position(frame)
        strap.location.x = offset
        lift = lift_at(offset)
        for vertex, rest in zip(pawl.data.vertices, neutral, strict=True):
            bend = min(1, max(0, (rest.x - PAWL_ROOT) / 0.95))
            vertex.co.z = rest.z + lift * bend * bend
        pawl.data.update()

    return scene, pose


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--timing", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--shot", type=int, required=True)
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    count = json.loads(args.timing.read_text())[args.shot]
    scene, pose = build()
    width, height, samples = (768, 432, 4) if args.preview else (1920, 1080, 24)
    render_settings(scene, "CYCLES", width, height, samples)
    scene.cycles.device = "CPU"
    folder = args.directory / f"shot-{args.shot}"
    folder.mkdir(parents=True, exist_ok=True)
    rendered = {}
    for frame in range(0, count, 3 if args.preview else 1):
        target = folder / f"{frame:05d}.jpg"
        offset = position(frame)
        if not target.exists():
            if offset in rendered:
                target.hardlink_to(rendered[offset])
            else:
                pose(frame)
                scene.render.filepath = str(target)
                bpy.ops.render.render(write_still=True)
        rendered[offset] = target


if __name__ == "__main__":
    main()
