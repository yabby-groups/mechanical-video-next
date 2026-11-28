"""New camera and staging passes for the Paris u’Select audience revision."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mount_detail
import paired_dishes
import scene as pepper


def table_view():
    scene, pour = paired_dishes.build(0)
    mill = scene.objects["Mill at table"]

    def pose(time):
        pour(time)
        # Clear the right saucer after the last fragments have left the grinder.
        reveal = pepper.eased(time, 1.72, 2.43)
        mill.location.y = 1.38 * reveal
        mill.location.x += .25 * reveal

    return scene, pose


def mount_view():
    scene, separate = mount_detail.build(7)
    body = scene.objects["Wooden body"]
    dial = scene.objects["Bottom selector"]
    covers = (*dial.children_recursive, scene.objects["Molded carrier boundary"])

    def pose(time):
        if time < 6.15:
            separate(time)
            return
        separate(3.70)
        phase = pepper.eased(time, 6.15, 8.58)
        body.location.z = 1.06 - .80 * phase
        for cover in covers:
            cover.hide_render = True
        pepper.aim(scene.camera, (0, 0, 1.04 - .30 * phase),
                   (4.5 - 2.2 * phase, -8.5, 3.35), 3.90 - .43 * phase)

    return scene, pose


def entry_view():
    scene, grind = base_build(8)

    def pose(time):
        grind(time)
        progress = pepper.eased(time, .65, 3.8)
        # Follow the descending grain, then give the fragments room below it.
        pepper.aim(scene.camera, (.33 + .16 * progress, -.12, 1.36 - .58 * progress),
                   (.7, -9, 2.05), 2.20 - .49 * progress)

    return scene, pose


def gap_view():
    scene, compare = base_build(11)
    palette = pepper.finishes()
    slot_objects = tuple(obj for obj in scene.objects if obj.type == "MESH")
    previous = set(scene.objects)
    mill, *_ = pepper.mill(palette, section=True)
    group_names = ("Rotating burr", "Stationary burr", "Spindle")
    keep = {child for name in group_names for child in scene.objects[name].children_recursive}
    for obj in set(scene.objects) - previous - keep:
        if obj.type in {"MESH", "FONT"}:
            obj.hide_render = True
    # Show where the effective opening sits in the modeled burr profile.
    # The colored marks point toward the passage and carry no measurement.
    for direction in (-1, 1):
        tip = .589 + direction * .027
        tail = .589 + direction * .21
        keep.add(pepper.geo.surface(
            "Outlet clearance pointer",
            ((tip, -.90, .245), (tail, -.90, .274), (tail, -.90, .216)),
            ((0, 1, 2),), palette["guide"], mill,
        ))
    camera = scene.camera

    def pose(time):
        compare(time)
        section = time < 1.73
        for obj in slot_objects:
            obj.hide_render = section or (obj.name.startswith(("Clearance line", "Exit line")) and time < 5.2)
        for obj in keep:
            obj.hide_render = not section
        if section:
            phase = pepper.eased(time, 0, 1.73)
            pepper.aim(camera, (.22 + .18 * phase, 0, .43),
                       (0, -10, 0), 2.32 - .27 * phase)
        else:
            pepper.aim(camera, (0, 0, .91), (0, -8, 3.8), 6.34)

    return scene, pose


base_build = pepper.build
VIEWS = {25: table_view, 26: mount_view, 27: entry_view, 28: gap_view}


def build(shot):
    return VIEWS[shot]()


if __name__ == "__main__":
    pepper.build = build
    pepper.MOTION.update({25: (0, 2.43), 26: (0, 8.58), 27: pepper.MOTION[8], 28: (0, 5.67)})
    if "check_mechanics" in globals():
        pepper.check_mechanics = check_mechanics
    pepper.main()
