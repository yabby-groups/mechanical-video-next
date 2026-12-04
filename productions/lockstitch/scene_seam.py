"""Carry the completed fabric to its final sectional close-up."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scene
from mathutils import Vector

original = scene.build


def build(index):
    output, pose, measure = original(index)
    camera = output.camera
    swatch = output.objects['Two-layer workpiece']
    lining = output.objects['Lower cloth']
    top = output.objects['Top cloth to right of seam']
    for panel in (lining, top):
        # The short face is a section through the nearest sewn crossing.
        panel.dimensions.y -= .32
        panel.location.y += .16
    crossing = Vector((-.045, -1.97, .145))

    def follow(seconds):
        pose(seconds)
        scene.bpy.context.view_layer.update()
        close = scene.ramp(seconds, 1.8, 4.34)
        if close:
            detail = swatch.matrix_world @ crossing
            wide = Vector((-1.98-.34*scene.ramp(seconds,0,5.4),-3.25,.73))
            aim = wide.lerp(detail,close)
            scene.observe(camera,aim,(1.1,-7.1,2.0-1.08*close),5.85-4.36*close,56,screen=(.5,.58))

    return output, follow, measure


scene.build = build
if __name__ == '__main__':
    scene.main()
