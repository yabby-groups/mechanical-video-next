"""Revised staging for the four views where the CD meets a surface."""

from math import cos, hypot, sin
from pathlib import Path
import sys

from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scene as original


def seat_disc(disc, surface_z):
    rotation = disc.rotation_euler.to_matrix()
    disc.location.z = (surface_z + original.RADIUS * hypot(rotation[2][0], rotation[2][1])
                       + .024 * rotation[2][2] + .006)


def build(index, count):
    scene, pose = initial_build(index, count)
    name = original.IDS[index]
    objects = scene.objects

    def refined_pose(t):
        pose(t)
        if name == "window":
            seat_disc(objects["Pressed music CD"], .09)
            mirror = objects["Mirror"]
            vertical = mirror.rotation_euler.to_matrix()[2]
            mirror.location.z = (.096 + .955 * (abs(vertical[0]) + abs(vertical[1]))
                                 + .0365 * vertical[2])
        elif name == "spectrum":
            disc = objects["Reference CD"]
            seat_disc(disc, -.04)
            target = disc.rotation_euler.to_matrix() @ Vector((-.24, -.18, .011))
            original.update_line(objects["Incident white light"],
                                 [(-2.26, -1.04, .35), disc.location + target])
        else:
            disc = objects["Disc gleam in the room"]
            if name == "coda":
                # Extend the preceding view into the wordless musical close.
                elapsed = 422 / 30 + t
                disc.rotation_euler.x = .37 + .14 * sin(elapsed * .43)
                disc.rotation_euler.y = -.41 + .11 * cos(elapsed * .51)
                material = objects["Disc gleam in the room data surface"].active_material
                phase = next(node for node in material.node_tree.nodes
                             if node.label == "Lobe rotation with tilt")
                phase.outputs[0].default_value = .37 + .40 * sin(elapsed * .58)
                progress = original.smooth(t / (count / 30))
                original.aim(scene.camera, (1.37 - .18 * progress, -5.0, 3.14),
                             (-.07, .11, .92), 5.35 - .10 * progress)
            seat_disc(disc, -.04)
            objects["Loudspeaker"].location.z = -.04
    return scene, refined_pose


initial_build = original.build

if __name__ == "__main__":
    original.build = build
    original.check_mechanics = globals().get("check_mechanics")
    original.render()
