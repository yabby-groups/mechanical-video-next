"""Camera and immersion corrections for selected glass-drop shots."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from scene import GLASS_SAMPLES, aim, build as original_build, ease, render


def build(index, count):
    scene, pose = original_build(index, count)
    objects = scene.objects
    camera = scene.camera

    if index == 0:
        objects["鲁珀特之泪"].location = (1.48,.24,2.49)
    elif index == 4:
        for name in ("Vessel lip", "Vessel edge", "Vessel edge.001"):
            objects[name].hide_render = True
        for obj in objects:
            if obj.name.startswith("Quench tank pillar"):
                obj.hide_render = True

    def corrected(t):
        pose(t)
        p = t*30/count
        if index == 0:
            aim(camera,(1.6,-10,4.4),(.34,0,1.80),6.01-.30*ease(p,0,1))
        elif index == 3:
            motion = ease(p,.12,.79)
            tilt = -.92+.86*ease(p,.39,.85)
            for name in ("Shaped hot glass", "Glass after quench"):
                obj = objects[name]
                obj.rotation_euler.y = tilt
                obj.location = (.23,0,3.26-2.23*motion)
            chilled = motion>.81
            objects["Shaped hot glass"].hide_render = chilled
            objects["Glass after quench"].hide_render = not chilled
            for obj in objects:
                if obj.name.startswith("Water ripple"):
                    obj.location.x = -.55
            scene["hot_center"] = 3.26-2.23*motion
            aim(camera,(2.33,-9,5.30),(.23,0,2.13-.43*motion),6.24)
        elif index == 4:
            label = objects["表层先冷却"]
            label.location.x = -.4
            aim(camera,(.10,-11,2.48),(.40,0,1.68),5.64)

    return scene, corrected


if __name__ == "__main__":
    render(build, samples=GLASS_SAMPLES)
