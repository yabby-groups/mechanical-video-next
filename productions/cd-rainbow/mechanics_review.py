"""Measure the authored playback model and optical teaching views."""
from episode_mechanics import position, require_range


def disc_transport(scene, _graph):
    disc = scene.objects["Pressed 120 mm music disc"]
    tray = scene.objects["Straight sliding tray"]
    clamp = scene.objects["Magnetic clamp"]
    hub = scene.objects["Centering spindle"]
    sled = scene.objects["Optical pickup sled"]
    lens = scene.objects["Objective lens"]

    def measure(graph):
        disc_center = position(disc, graph)
        hub_center = position(hub, graph)
        lens_center = position(lens, graph)
        require_range("Tray and disc share their horizontal axis", (position(tray, graph)-disc_center).xy.length, 0, .001)
        require_range("Lens below the disc", disc_center.z-lens_center.z, .14, .17)
        return {
            "tray_offset": disc_center.y-hub_center.y,
            "clamp_offset": position(clamp, graph).z-disc_center.z,
            "pickup_radius": position(sled, graph).x-disc_center.x,
            "angle": disc.rotation_euler.z,
        }

    return measure


def optical_readout(scene, _graph):
    timing = scene["shot_name"] == "timing"
    spot = scene.objects["Spot on the chosen track"] if timing else scene.objects["Objective lens"]
    meter = None if timing else scene.objects["Relative reflected light"]

    def measure(graph):
        x = position(spot, graph).x
        if timing:
            return {"scan": x, "spot_height": position(spot, graph).z}
        return {"scan": x, "light": meter.evaluated_get(graph).scale.x,
                "split": float(not scene.objects["Return from land"].hide_render
                               and not scene.objects["Return from pit"].hide_render)}

    return measure


def linear_readout(scene, _graph):
    marker = scene.objects["Pickup position"]
    disc = scene.objects["Spindle-centered disc"]

    def measure(graph):
        radius = (position(marker, graph)-position(disc, graph)).xy.length
        angular = scene["angular_speed"]
        return {"radius": radius, "angular": angular,
                "linear": require_range("Surface speed at the pickup", radius*angular, 1.60, 1.62)}

    return measure


def loudspeaker(scene, _graph):
    diaphragm = scene.objects["Moving speaker diaphragm"]
    center = scene.objects["Loudspeaker"]

    def measure(graph):
        v = position(diaphragm, graph).y-position(center, graph).y+.64
        return {"displacement": v, "playing": scene["coda_sound"]}

    return measure


RELATIONS = {
    "disc_transport": disc_transport,
    "optical_readout": optical_readout,
    "linear_readout": linear_readout,
    "loudspeaker": loudspeaker,
}
