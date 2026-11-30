"""Inspect scene geometry and state at each Blender evaluation point."""
from episode_mechanics import position, require_range


def selector(scene, graph):
    slide = scene.objects["Moving selector"]
    old = scene.objects["Filament tip 1"]
    new = scene.objects["Filament tip 3"]
    ball = scene.objects["SuperFINDA steel ball"]
    barrel = scene.objects["Idler barrel"]
    branch = scene.objects["Toothed feed wheel"]
    other = scene.objects["Toothed feed wheel.002"]
    mount = scene.objects["MMU3"]
    entry = scene.objects.get("Printhead inlet teaching section")
    extruder_tip = scene.objects.get("Printhead filament tip")
    left = scene.objects.get("Extruder tooth wheel")
    right = scene.objects.get("Extruder idler")

    def sample(graph):
        origin = position(mount, graph)
        x = position(slide, graph).x - origin.x
        y_old = position(old, graph).y - origin.y
        y_new = position(new, graph).y - origin.y
        probe = position(ball, graph).z - origin.z
        angle = barrel.evaluated_get(graph).rotation_euler.x
        require_range("Selector spans the demonstrated first and third entrances", x, -2.161, .001)
        require_range("All wheels share the same shaft rotation",
                      branch.evaluated_get(graph).rotation_euler.x
                      - other.evaluated_get(graph).rotation_euler.x, -.0001, .0001)
        if -2.15 < x < -.01:
            require_range("Old filament stays behind the moving selector", y_old, -.48, 0)
            require_range("New filament stays behind the moving selector", y_new, -.48, 0)
        if y_new < -.50:
            require_range("Selector aligned before new filament enters", x, -.001, .001)
            require_range("Third slot pressed when feeding", angle, -.001, .001)
        if y_old < -.50:
            require_range("First filament stays on its own selector position", x, -2.161, -2.159)
        if y_old < -1.039 or y_new < -1.039:
            require_range("Ball lifted when an aligned filament reaches sensing point", probe, .079, .081)
        observations = {"selector_x": x, "old_tip": y_old, "new_tip": y_new,
                        "ball_z": probe, "idler_angle": angle}
        if extruder_tip is not None:
            actual = position(extruder_tip, graph)
            first, second = position(left, graph), position(right, graph)
            tip_z = actual.z - position(entry, graph).z
            require_range("Printhead filament follows the centre of the gear nip",
                          actual.x - (first.x + second.x) / 2, -.001, .001)
            require_range("Feed wheels span the drawn filament",
                          (second.x - first.x) - .326, .043, .045)
            if tip_z < .0:
                require_range("The source filament reaches the guide before extrusion",
                              y_new, -2.33, -2.30)
            observations["extruder_tip_z"] = tip_z
        return observations

    return sample


def purge(scene, graph):
    head = scene.objects["Single print head"]
    print_bed = scene.objects["Build plate"]
    nozzle = scene.objects["Nozzle"]
    last = scene.objects["New extrusion.006"]

    def sample(graph):
        h = position(head, graph)
        b = position(print_bed, graph)
        require_range("Head follows only the X axis", h.y, -1.441, -1.439)
        require_range("Bed supplies Y travel", b.y, -1.181, -.859)
        require_range("Nozzle remains above the plate",
                      position(nozzle, graph).z - b.z, 1.209, 1.211)
        return {"head_x": h.x, "bed_y": b.y, "purged": float(not last.hide_render)}

    return sample


RELATIONS = {"selector": selector, "purge": purge}
