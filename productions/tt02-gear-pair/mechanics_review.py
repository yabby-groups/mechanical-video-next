"""Read evaluated axle poses and visible registration marks from the gear bench."""
from math import tau


def axle_observer(scene, count):
    driver = scene.objects[f"{count}T motor axis"]
    driven = scene.objects[f"{count}T spur axis"]
    driver_zero = driver.rotation_euler.z
    driven_zero = driven.rotation_euler.z

    def sample(graph):
        motor = driver.evaluated_get(graph)
        spur = driven.evaluated_get(graph)
        motor_turns = (motor.rotation_euler.z - driver_zero) / tau
        driven_teeth = -(spur.rotation_euler.z - driven_zero) * 70 / tau
        gap = (motor.matrix_world.translation - spur.matrix_world.translation).length
        return motor_turns, driven_teeth, gap

    return sample


def mesh_rotation(scene, graph):
    readers = {count: axle_observer(scene, count) for count in (22, 23)
               if scene.objects.get(f"{count}T motor axis")}

    def sample(graph):
        values = {}
        for count, read in readers.items():
            turns, teeth, gap = read(graph)
            values.update({f"turns_{count}": turns, f"teeth_{count}": teeth,
                           f"spacing_{count}": gap, f"mesh_error_{count}": teeth - turns*count})
        return values

    return sample


def visible_marks(scene, parent, material):
    axis = scene.objects[parent]
    dots = [obj for obj in axis.children if obj.name.startswith("Tooth index")]
    if not dots:
        raise ValueError(f"Expected a visible index for each tooth on {parent}")

    def sample(graph):
        return sum(not obj.evaluated_get(graph).hide_render
                   and obj.evaluated_get(graph).material_slots[0].material.name == material
                   for obj in dots)

    return sample


def spur_coverage(scene, graph):
    marks = [visible_marks(scene, f"{count}T spur axis", "active") for count in (22, 23)]
    return lambda graph: {f"count_{teeth}": read(graph) for teeth, read in zip((22, 23), marks)}


def error_coverage(scene, graph):
    marks = [visible_marks(scene, f"{count}T motor axis", "error") for count in (22, 23)]
    return lambda graph: {f"count_{teeth}": read(graph) for teeth, read in zip((22, 23), marks)}


def mounts(scene, graph):
    old = axle_observer(scene, 22)
    new = axle_observer(scene, 23)
    pinion = scene.objects["23T metal pinion"]
    spur = scene.objects["22T spur axis"]
    fixed_origin = spur.matrix_world.translation.copy()

    def sample(graph):
        return {"original_spacing": old(graph)[2], "replacement_spacing": new(graph)[2],
                "replacement_visible": int(not pinion.evaluated_get(graph).hide_render),
                "spur_displacement": (spur.evaluated_get(graph).matrix_world.translation - fixed_origin).length}

    return sample


RELATIONS = {"mesh_rotation": mesh_rotation, "spur_coverage": spur_coverage,
             "error_coverage": error_coverage, "mounts": mounts}
