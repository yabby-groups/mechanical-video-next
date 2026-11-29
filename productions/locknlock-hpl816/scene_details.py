"""Revised underside and debris views for the HPL816 episode."""

import importlib.util
from pathlib import Path

from mathutils import Vector


spec = importlib.util.spec_from_file_location("hpl816", Path(__file__).with_name("scene.py"))
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
original_view = base.view
ease = base.studio.ease


def view(shot, total):
    scene, pose, parts = original_view(shot, total)
    lid, _, gasket, _ = parts
    if shot == 2:
        def underside(t):
            pose(t)
            u = t / total
            lift = ease(u, .02, .57)
            turn = ease(u, .23, .80)
            lid.location.z = base.FREE + 3.28 * lift
            lid.rotation_euler.x = -1.96 * turn
            center = Vector((.06, -.05, 1.35)).lerp(Vector((.02, -.10, 3.62)), lift)
            angle = Vector((-.64, -1, .59)).lerp(Vector((-.25, -1, .32)), turn)
            base.studio.camera(scene.camera, center, angle, 11.4 + 4.6 * lift)

        return scene, underside, parts

    crumb = scene.objects["Debris"]
    crumb.scale = (1.16, .92, 1.25)
    route = scene.objects["Possible route"]
    marker = scene.objects["Path marker"]
    for point in route.data.splines[0].points:
        point.co.x += .075
    route.data.bevel_depth *= 1.22
    gasket_and_groove = (gasket, *(scene.objects[name] for name in (
        "Inside groove wall", "Outside groove wall", "Groove roof",
    )))
    for vertex in crumb.data.vertices:
        x, y, z = vertex.co
        vertex.co.x = x * (1 + 2.5 * y) + .22 * z
        vertex.co.y = y * (1 - 2 * z)
    for face in crumb.data.polygons:
        face.use_smooth = False

    def debris_contact(t):
        pose(t)
        u = t / total
        insertion = ease(u, .11, .67) if shot == 11 else 1
        extraction = ease(u, .25, .57) if shot == 15 else 0
        crumb.location = (.15, -2.98 + .54 * insertion - 1.53 * extraction,
                          base.BOX_TOP + .0975 - .74 * ease(extraction, .38, 1))
        marker.location.x += .075
        raised = ease(insertion, .40, 1) * (1 - ease(extraction, .10, .41))
        for obj in gasket_and_groove:
            weight = raised if obj != gasket else raised * .385 / (base.CLOSED - base.BOX_TOP)
            obj.data.shape_keys.key_blocks["Raised by debris"].value = weight
        crumb.hide_render = extraction >= .99
        base.studio.camera(scene.camera, (.37, -2.46, 1.31), (-.68, -.88, .18), 2.42)

    return scene, debris_contact, parts


if __name__ == "__main__":
    base.view = view
    if "check_mechanics" in globals():
        base.check_mechanics = check_mechanics
    base.main()
