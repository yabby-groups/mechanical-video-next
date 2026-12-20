"""Original TT-02 reconstruction and matched-tooth bench experiments."""
import argparse
from dataclasses import dataclass
import json
from math import acos, cos, pi, radians, sin, tan, tau
from pathlib import Path
import runpy
from shutil import copyfile
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1]), str(HERE.parents[1] / "blender")]
from cinematic import area, finish, render_settings, studio_world

reference = runpy.run_path(str(HERE.parent / "tt02-differential" / "scene.py"))
block, cylinder, group, chassis, wheel, axle = (
    reference[name] for name in ("block", "cylinder", "group", "chassis", "wheel", "axle")
)
FPS = 30
SPUR = 70
MODULE = .085
PRESSURE_ANGLE = radians(20)
FONT = "/System/Library/Fonts/STHeiti Medium.ttc"


def ramp(time, start, end):
    return min(1.0, max(0.0, (time - start) / (end - start)))


def ease(time, start, end):
    value = ramp(time, start, end)
    return value * value * (3 - 2 * value)


def materials():
    surface_specs = (
        ("white", "abs", (.85, .9, .91), .4),
        ("black", "abs", (.039, .052, .063), .42),
        ("rubber", "hard_rubber", (.03, .04, .045), .58),
        ("steel", "steel", (.42, .50, .57), .25),
        ("wheel", "coated_metal", (.53, .60, .64), .33),
        ("blue", "nylon", (.12, .32, .37), .34),
        ("floor", "abs", (.020, .032, .048), .79),
        ("plate", "abs", (.040, .082, .104), .62),
        ("gold", "coated_metal", (.87, .53, .08), .31),
        ("orange", "abs", (.78, .22, .055), .4),
    )
    palette = {name: finish(name, family, color=color, roughness=roughness)
               for name, family, color, roughness in surface_specs}
    for name, color in {
        "ink": (.77, .89, .93), "muted": (.33, .54, .64), "active": (.22, .81, .73),
        "yellow": (1.0, .68, .14), "dim": (.081, .16, .2), "error": (1, .26, .13)
    }.items():
        material = bpy.data.materials.new(name)
        material.diffuse_color = (*color, 1)
        material.use_nodes = True
        nodes = material.node_tree.nodes
        emission = nodes.new("ShaderNodeEmission")
        emission.inputs["Color"].default_value = (*color, 1)
        material.node_tree.links.new(emission.outputs[0], nodes.get("Material Output").inputs["Surface"])
        palette[name] = material
    return palette


def text(name, body, position, size, material, font, align="CENTER"):
    data = bpy.data.curves.new(name, "FONT")
    data.body, data.align_x, data.size, data.font = body, align, size, font
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = position
    data.materials.append(material)
    return obj


def tooth_outline(count):
    pitch = MODULE * count / 2
    root, tip = pitch - 1.25 * MODULE, pitch + MODULE
    base = pitch * cos(PRESSURE_ANGLE)
    start = max(base, root)

    def half_angle(radius):
        angle = acos(min(1, base / radius))
        return pi / (2 * count) + tan(PRESSURE_ANGLE) - PRESSURE_ANGLE - (tan(angle) - angle)

    flank = [(start + (tip - start)*i/5, 0) for i in range(6)]
    flank = [(radius, half_angle(radius)) for radius, _ in flank]
    return ([(root, -pi/count), (root, -flank[0][1])]
            + [(radius, -angle) for radius, angle in flank]
            + [(tip, 0)]
            + list(reversed(flank))
            + [(root, flank[0][1])])


def gear(name, count, parent, material, marker, mark_index=0):
    outline = tooth_outline(count)
    profile = [(radius, angle + tooth*tau/count)
               for tooth in range(count) for radius, angle in outline]
    # A shallow machined edge break catches the light while retaining the pitch geometry.
    rings = [(.994, -.17), (1, -.14), (1, .14), (.994, .17)]
    vertices = [(radius * scale * cos(angle), radius * scale * sin(angle), height)
                for scale, height in rings for radius, angle in profile]
    length = len(profile)
    faces = [tuple(reversed(range(length)))]
    for level in range(len(rings) - 1):
        lower, upper = level * length, (level + 1) * length
        faces.extend((lower+j, lower+(j+1)%length, upper+(j+1)%length, upper+j)
                     for j in range(length))
    top = len(vertices)
    vertices.append((0, 0, .17))
    faces.extend((top, 3*length+j, 3*length+(j+1)%length) for j in range(length))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(material)
    if marker is not None:
        mesh.materials.append(marker)
        for j in range(mark_index*len(outline)+1, (mark_index+1)*len(outline)-1):
            for index in (1+j, 1+length+j, 1+2*length+j, 1+3*length+j):
                mesh.polygons[index].material_index = 1
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    return obj


def point(name, position, radius, material, parent=None):
    obj = cylinder(name, radius, .021, position[2], material, parent, sides=12, edge=0)
    obj.location.x, obj.location.y = position[:2]
    obj.material_slots[0].link = "OBJECT"
    obj.material_slots[0].material = material
    return obj


def colored(obj, material):
    obj.material_slots[0].material = material


@dataclass
class Pair:
    count: int
    spur: object
    pinion: object
    x: float
    spur_marks: list
    pinion_marks: list

    @property
    def spacing(self):
        return MODULE * (SPUR + self.count) / 2

    def rotate(self, turns):
        self.pinion.rotation_euler.z = pi + tau*turns
        self.spur.rotation_euler.z = -pi/SPUR - tau*turns*self.count/SPUR

    def mark(self, spur_indices, pinion_indices, palette):
        for index, obj in enumerate(self.spur_marks):
            colored(obj, palette["active"] if index in spur_indices else palette["dim"])
        for index, obj in enumerate(self.pinion_marks):
            colored(obj, palette["error"] if index in pinion_indices else palette["dim"])


def make_pair(count, x, y, palette, defect=False, dots=True):
    spur = group(f"{count}T spur axis", (x, y, 0))
    pinion = group(f"{count}T motor axis", (x + MODULE*(SPUR+count)/2, y, 0))
    gears = Pair(count, spur, pinion, x, [], [])
    gear("70T molded spur gear", SPUR, spur, palette["blue"], palette["orange"] if defect else None)
    gear(f"{count}T metal pinion", count, pinion, palette["steel"], None if defect else palette["gold"])
    for parent, teeth, mark_list in [(spur, SPUR, gears.spur_marks), (pinion, count, gears.pinion_marks)]:
        radius = MODULE * teeth / 2
        cylinder("Recessed face", radius - .17, .033, .179, palette["plate"], parent, sides=96, edge=.014)
        cylinder("Bearing boss", radius * .31, .14, .25, palette["steel"], parent, sides=48, edge=.03)
        cylinder("Shaft end", radius * .17, .21, .35, palette["black"], parent, sides=32, edge=.018)
        if dots:
            for index in range(teeth):
                angle = index*tau/teeth
                mark_list.append(point("Tooth index", ((radius-.24)*cos(angle),
                    (radius-.24)*sin(angle), .234), .048, palette["dim"], parent))
    if not defect:
        point("Yellow tooth anchor", (MODULE*count/2-.30, 0, .221), .108, palette["yellow"], pinion)
    gears.rotate(0)
    return gears


def track_indices(teeth, step, revolutions):
    return {(index * step) % teeth for index in range(revolutions + 1)}


def coverage_progress(shot, teeth, time):
    if shot == 3:
        first, last, total = (3.6 if teeth == 22 else 5.4), 11.9, (35 if teeth == 22 else 70)
    else:
        first, last, total = (4.4 if teeth == 22 else 7), 11.6, (11 if teeth == 22 else 23)
    return int(ease(time, first, last) * (total - 1))


def aim(camera, location, focus, ortho):
    camera.location = location
    camera.rotation_euler = (Vector(focus) - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.ortho_scale = ortho


def bare_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    scene = bpy.context.scene
    palette = materials()
    studio_world(scene, (.18, .23, .3), .46)
    area(scene, "Wide softbox", (-3, -5, 13), (0, 0, 0), 1700, (13, 10), (.83, .93, 1))
    area(scene, "Warm contour", (5, 6, 9), (0, 0, 0), 1150, (8, 10), (1, .86, .72))
    area(scene, "Header fill", (0, 0, 12), (0, 0, 0), 460, (8, 8))
    block("Slate workbench", (0, 0, -.95), (100, 100, .24), palette["floor"], edge=0)
    camera = bpy.data.objects.new("Macro camera", bpy.data.cameras.new("Macro camera"))
    scene.collection.objects.link(camera)
    camera.data.type = "ORTHO"
    scene.camera = camera
    font = bpy.data.fonts.load(FONT)
    return scene, palette, camera, font


def car_view(palette, camera, font):
    root = group("TT-02 chassis")
    chassis(root, palette)
    for y in (-7.6, 7.6):
        bridge = group("Front or rear axle", (0, y, 0), root)
        axle("Axle", .18, 11, palette["steel"], bridge)
        for side in (-1, 1):
            wheel(bridge, side*5.48, palette, side)
    scale = 1.54 / (MODULE * (SPUR + 22) / 2)
    for name, count, x, material in [("Bridged spur", SPUR, 0, "blue"), ("Motor pinion", 22, 1.54, "gold")]:
        display = group(name, (x, 6.53, .21), root)
        display.rotation_euler.x = pi/2
        display.scale = (scale,) * 3
        gear(name, count, display, palette[material], None)

    caption = text("Product", "田宫 TT-02", (0, 0, 0), .69, palette["ink"], font)
    caption.parent = camera
    caption.location = (-7.4, 3.25, -11)
    caption.data.align_x = "LEFT"
    caption.data.materials.append(palette["muted"])

    def pose(time):
        amount = ease(time, 0, 2.98)
        screen_scale = (22 - 8 * amount) / 22
        aim(camera, (8-5*amount, -7+8*amount, 20), (.1, 1.8+2.4*amount, 0), 22 * screen_scale)
        caption.location.x = -7.4 * screen_scale
        caption.location.y = 3.25 * screen_scale
        caption.scale = (screen_scale,) * 3

    return pose


def bench(palette, camera, font, shot):
    single = shot == 2
    gear_y = .36
    pairs = ([make_pair(22, -2.02, gear_y, palette)] if single else
             [make_pair(22, -5.75, gear_y, palette, defect=shot == 4),
              make_pair(23, 3.36, gear_y, palette, defect=shot == 4)])
    aim(camera, (0, -.18, 22), (0, -.18, 0), 15.8 if single else 19.8)
    art = {
        1: "让同一颗黄齿转回原位",
        2: "每回来一次，大轮前进 22 齿",
        3: "同一颗小齿，走遍哪些大齿？",
        4: "换个方向看：大轮有一颗齿偏高",
    }
    text("Experiment title", art[shot], (0, 3.67, 1.3), .53, palette["ink"], font)
    counters = []
    for pair in pairs:
        axis = pair.x + 1.08
        if shot in (1, 2):
            text("Spur zero index", "0", (2.28, .01, .24), .32, palette["ink"], font).parent = pair.spur
            datum = block("Spur zero tick", (2.52, 0, .236), (.16, .044, .018), palette["ink"], edge=0)
            datum.parent = pair.spur
        text("Fixed gear count", f"70 齿 × {pair.count} 齿", (pair.x+3.80, 1.86, .6),
             .42, palette["ink"], font)
        counters.append(text("Measured count", "", (axis, -3.40, .6),
                             .47, palette["active"], font))
        if shot in (3, 4):
            text("Record legend", "逐圈累计 · 亮点表示已遇到的齿", (axis, -2.99, .6),
                 .24, palette["muted"], font)
        mesh_x = pair.x + MODULE * SPUR / 2
        point("Upper contact sight", (mesh_x, gear_y+.42, .27), .052, palette["yellow"])
        point("Lower contact sight", (mesh_x, gear_y-.42, .27), .052, palette["yellow"])
    if not single:
        block("Comparison partition", (-.07, -.12, -.71), (.025, 6.35, .03), palette["muted"], edge=0)

    def pose(time):
        for pair, counter in zip(pairs, counters):
            if shot == 1:
                turns = ease(time, .52, 2.84)
                phase = int(turns + 1e-5)
                pair.mark(track_indices(SPUR, pair.count, phase), set(), palette)
                if 0 < turns < 1:
                    counter.data.body = f"黄齿回转中 · {round(turns*100)}%"
                else:
                    counter.data.body = f"黄齿遇到 {phase * pair.count:02d} 号"
            elif shot == 2:
                turns = sum(ease(time, start, start + 1.78) for start in (3.1, 6.2, 8.4))
                phase = int(turns + 1e-5)
                pair.mark(track_indices(SPUR, pair.count, phase), set(), palette)
                visited = "　→　".join(str((i*pair.count)%SPUR) for i in range(phase+1))
                counter.data.body = visited
            elif shot == 3:
                phase = coverage_progress(shot, pair.count, time)
                turns = ease(time, .2, 2.7)
                pair.mark(track_indices(SPUR, pair.count, phase), set(), palette)
                counter.data.body = f"大轮已遇到 {phase+1} / 70 齿"
            else:
                phase = coverage_progress(shot, pair.count, time)
                spur_turns = ease(time, .45, 2.6)
                turns = spur_turns * SPUR / pair.count
                pair.mark(set(), track_indices(pair.count, SPUR, phase), palette)
                counter.data.body = f"偏高处遇到 {phase+1} / {pair.count} 个小齿"
            pair.rotate(turns)

    return pose, pairs


def mounting(palette, camera, font):
    original = make_pair(22, -2.9, .12, palette, dots=False)
    pair = make_pair(23, -2.9, .12, palette, dots=False)
    for obj in pair.spur.children:
        obj.hide_render = True
    plate = group("Motor plate diagram", (4.08, -.23, -.41))
    block("Flat base of mount", (0, -.60, 0), (2.8, 1.6, .26), palette["plate"], plate, edge=.06)
    cylinder("Rounded crown of mount", 1.40, .26, 0, palette["plate"], plate, sides=80)
    point("Motor pilot opening", (0, 0, .16), .46, palette["dim"], plate)
    for index in range(2, 10):
        angle = tau * (index + 2) / 10
        point("Motor mount screw position", (.92*cos(angle), .92*sin(angle), .17),
              .108, palette["dim"], plate)
    mount_labels = []
    for x, label in [(-.29, "G"), (.29, "H")]:
        mark = point("Named mount screw position", (x, .88, .18), .116, palette["muted"], plate)
        letter = text("Mount hole", label, (4.08+x, .89, .48), .28, palette["muted"], font)
        mount_labels.append((mark, letter))
    text("Mount diagram", "电机座孔位", (4.08, 1.53, .64), .29, palette["ink"], font)
    pin_axis = point("Movable axis datum", (0, .12, .62), .11, palette["yellow"])
    spur_axis = point("Fixed axis datum", (-2.9, .12, .62), .11, palette["active"])
    text("Fixed axis label", "大轮轴固定", (-2.9, 2.02, .68), .43, palette["ink"], font)
    text("Moving axis label", "电机轴外移", (1.10, 2.11, .68), .40, palette["ink"], font)
    caption = text("Mount readout", "", (4.08, -2.38, .84), .37, palette["yellow"], font)
    text("Mount note", "理论轴距增加半个模数", (4.08, -3.12, .84), .30, palette["ink"], font)
    offset = add_center_guide(palette, -2.9, .12)

    def pose(time):
        shift = ease(time, 6.1, 8.35)
        replacement = time >= 3.9
        for obj in original.pinion.children:
            obj.hide_render = replacement
        for obj in pair.pinion.children:
            obj.hide_render = not replacement
        pair.pinion.location.x = pair.x + pair.spacing - MODULE/2 + shift*MODULE/2
        pin_axis.location.x = pair.pinion.location.x
        offset.location.x = pair.pinion.location.x
        if not replacement:
            caption.data.body = "G 孔 · 原装 22 齿"
        elif shift < 1:
            caption.data.body = "23 齿 · 让出轴距"
        else:
            caption.data.body = "H 孔 · 换装 23 齿"
        for index, (mark, letter) in enumerate(mount_labels):
            selected = (not replacement and index == 0) or (shift == 1 and index == 1)
            colored(mark, palette["yellow"] if selected else palette["dim"])
            letter.data.materials[0] = palette["yellow"] if selected else palette["muted"]
        pair.rotate(.63*ease(time, 9.15, 11.6))
        original.spur.rotation_euler.z = pair.spur.rotation_euler.z
        aim(camera, (0, -1.9, 20), (0, -.15, 0), 16.5)

    return pose, [pair]


def add_center_guide(palette, x, y):
    for step in range(1, 15):
        point("Pitch centre line", (x+step*.245, y, .60), .024, palette["ink"])
    return point("Centre line motor end", (x+3.6, y, .60), .037, palette["yellow"])


def wheel_result(palette, camera, font):
    pairs = [make_pair(22, -5.75, .32, palette, dots=False),
             make_pair(23, 3.36, .32, palette, dots=False)]
    aim(camera, (0, -.32, 20), (0, -.32, 0), 19.8)
    condition = text("Comparison condition", "", (0, 3.71, .61), .45, palette["ink"], font)
    values, meters = [], []
    for pair in pairs:
        x = pair.x+1.12
        ratio = "8.27" if pair.count == 22 else "7.91"
        text("Overall ratio", f"{pair.count} 齿　/　总减速比 {ratio} : 1",
             (x, 2.62, .64), .34, palette["muted"], font)
        values.append(text("Wheel effect", "", (x, -3.03, .55), .39, palette["active"], font))
        meters.append(block("Relative result bar", (x, -3.41, -.08), (3.6, .105, .07), palette["blue"], edge=.02))

    def pose(time):
        torque = time >= 8.65
        recap = time >= 12.25
        if recap:
            condition.data.body = "查齿比表 · 540 电机和 70 齿大轮"
        else:
            condition.data.body = "同一电机轴扭矩 · 忽略损耗" if torque else "同一电机转速 · 相同轮径"
        for pair, value, meter in zip(pairs, values, meters):
            pair.rotate(3*ease(time, 0, 8.4))
            meter.hide_render = recap
            if recap:
                value.data.body = "22 齿 · 对准 G 孔" if pair.count == 22 else "23 齿 · 对准 H 孔"
            elif torque:
                value.data.body = "轮端扭矩 100%" if pair.count == 22 else "轮端扭矩 95.7%"
                meter.scale.x = 1 if pair.count == 22 else .957
            else:
                value.data.body = "理论轮速 100%" if pair.count == 22 else "理论轮速 104.5%"
                meter.scale.x = 1 if pair.count == 22 else 1.045

    return pose, pairs


def build(shot):
    scene, palette, camera, font = bare_scene()
    if shot == 0:
        return scene, car_view(palette, camera, font), []
    if shot == 5:
        pose, pairs = mounting(palette, camera, font)
    elif shot == 6:
        pose, pairs = wheel_result(palette, camera, font)
    else:
        pose, pairs = bench(palette, camera, font, shot)
    return scene, pose, pairs


def held_time(shot, time):
    """Reuse one rendered image while the camera, gears and labels are still."""
    holds = {
        1: ((0, .52), (2.84, float("inf"))),
        2: ((0, 3.1), (4.88, 6.2), (7.98, 8.4), (10.18, float("inf"))),
        3: ((0, .2), (2.7, 3.6), (11.9, float("inf"))),
        4: ((0, .45), (2.6, 4.4), (11.6, float("inf"))),
        5: ((0, 3.9), (3.9, 6.1), (8.35, 9.15), (11.6, float("inf"))),
        6: ((8.4, 8.65), (8.65, 12.25), (12.25, float("inf"))),
    }
    return next((start for start, stop in holds.get(shot, ()) if start <= time < stop), time)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--timing", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--shot", type=int, required=True)
    parser.add_argument("--preview", action="store_true")
    parser.add_argument("--sample-frame", type=int)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    count = json.loads(args.timing.read_text())[args.shot]
    scene, pose, pairs = build(args.shot)
    scene.render.fps = FPS
    width, height, samples = (768, 432, 8) if args.preview else (1920, 1080, 12)
    render_settings(scene, "BLENDER_EEVEE", width, height, samples)

    def measure(graph):
        channels = {}
        for pair in pairs:
            motor = pair.pinion.evaluated_get(graph)
            spur = pair.spur.evaluated_get(graph)
            channels[f"motor_{pair.count}"] = motor.rotation_euler.z
            channels[f"spur_{pair.count}"] = spur.rotation_euler.z
            channels[f"spacing_{pair.count}"] = (motor.location - spur.location).length
        return channels or {"camera_distance": scene.camera.evaluated_get(graph).location.length}

    if "check_mechanics" in globals() and check_mechanics(
        scene, pose, count, measure, model=lambda graph: None
    ):
        return
    folder = args.directory / f"shot-{args.shot}"
    folder.mkdir(parents=True, exist_ok=True)
    frames = [args.sample_frame] if args.sample_frame is not None else range(0, count, 3 if args.preview else 1)
    rendered = {}
    for frame in frames:
        path = folder / f"{frame:05d}.jpg"
        time = held_time(args.shot, frame / FPS)
        key = time
        if (args.shot == 3 and time >= 2.7) or (args.shot == 4 and time >= 2.6):
            key = tuple(coverage_progress(args.shot, teeth, time) for teeth in (22, 23))
        if not path.exists():
            if key in rendered:
                copyfile(rendered[key], path)
            else:
                pose(time)
                scene.render.filepath = str(path)
                bpy.ops.render.render(write_still=True)
        rendered[key] = path


if __name__ == "__main__":
    main()
