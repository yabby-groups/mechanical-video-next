"""Measure published pin and tooth motion independently inside Blender."""
from episode_mechanics import require_range
from mathutils import Vector


def release(scene, _graph):
    rotor = scene.objects["Cylinder spindle"]
    pins = sorted((obj for obj in scene.objects if obj.name.startswith("Melody pin")),
                  key=lambda obj: obj.name)
    teeth = [scene.objects[f"Tooth {i} flex visualization"] for i in range(5)]
    for pin in pins:
        if pin.parent != rotor:
            raise ValueError("Score pins must rotate with the drum")

    def sample(graph):
        # The evaluated pin points in -Y at release and has been moving towards +Y.
        progress = {"rotation": -rotor.evaluated_get(graph).rotation_euler.x}
        for i, pin in enumerate(pins):
            transform = pin.evaluated_get(graph).matrix_world
            radius = (transform.to_translation() - rotor.matrix_world.to_translation()).yz.normalized()
            if radius.length < .9999:
                raise ValueError("Pin lost its radial position on the drum")
            angle = progress["rotation"]
            release_angle = .43
            # The local mounting angle is measured from the actual pin geometry.
            local_radial = pin.location.yz
            from math import atan2
            initial_angle = atan2(-local_radial.x, local_radial.y)
            if initial_angle < 0:
                initial_angle += 6.283185307179586
            progress[f"pin_{i}"] = float(angle + 1e-6 >= initial_angle - release_angle)
        for i, tooth in enumerate(teeth):
            flex = tooth.evaluated_get(graph).rotation_euler.x
            require_range("Tooth flex stays within diagram range", flex, -.0511, .0721)
            progress[f"tooth_{i}"] = flex
        return progress
    return sample


def drive(scene, _graph):
    rotor = scene.objects["Cylinder spindle"]
    fan = scene.objects["Air governor"]

    def sample(graph):
        drum_speed_integral = -rotor.evaluated_get(graph).rotation_euler.x
        fan_speed_integral = fan.evaluated_get(graph).rotation_euler.z
        require_range("Governor spin is multiplied", abs(fan_speed_integral - 13 * drum_speed_integral),
                      0, .00005)
        return {"fan_rotation": fan_speed_integral}
    return sample


RELATIONS = dict(release=release, drive=drive)
