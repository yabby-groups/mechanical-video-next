"""Evaluate the illustrated tape transport against the rendered scene state."""

from episode_mechanics import require_range


def transport(scene, _graph):
    capstan = scene.objects["Forward capstan and flywheel"]
    roller = scene.objects["Forward rubber pinch roller"]
    motor = scene.objects["Capstan motor"]
    tape = scene.objects["Moving magnetic tape"]
    head = scene.objects["Playback head"]
    supply = scene.objects["Supply reel"]
    takeup = scene.objects["Take-up reel"]
    supply_pack = scene.objects["Supply reel wound tape"]
    takeup_pack = scene.objects["Take-up reel wound tape"]

    def sample(graph):
        shaft, pinch, drive, strip, reading, feed, collect, left, right = (
            obj.evaluated_get(graph)
            for obj in (capstan, roller, motor, tape, head, supply, takeup, supply_pack, takeup_pack)
        )
        tape_y = strip.data.vertices[10].co.y
        gap = tape_y - (pinch.location.y + .40)
        require_range("Tape lies on the capstan working tangent", shaft.location.y-.19-tape_y, -.001, .001)
        require_range("The pinch roller approaches from below", gap, -.001, .481)
        require_range("The reading head sits upstream of the forward capstan", shaft.location.x-reading.location.x, 1.619, 1.621)
        require_range("Motor to flywheel speed ratio follows belt surface velocity",
                      drive.rotation_euler.z*.24-shaft.rotation_euler.z*.81, -.001, .001)
        require_range("Tape pack area is conserved", left.scale.x**2+right.scale.x**2, 1.200, 1.201)
        if gap < .001:
            require_range("Shaft and roller follow the same tape travel",
                          shaft.rotation_euler.z*.19+pinch.rotation_euler.z*.40, -.001, .001)
        return {"roller_gap": gap, "capstan_angle": shaft.rotation_euler.z,
                "right_radius": right.scale.x, "takeup_angle": collect.rotation_euler.z,
                "supply_angle": feed.rotation_euler.z}

    return sample


def comparison(scene, _graph):
    reels = [scene.objects["Reel with fixed illustrative radius" + s] for s in ("", ".001")]
    strips = [scene.objects["Length of tape advanced" + s] for s in ("", ".001")]

    def sample(graph):
        small, large = [obj.evaluated_get(graph).rotation_euler.z for obj in reels]
        short, long = [obj.evaluated_get(graph).scale.x for obj in strips]
        require_range("Both comparison reels turn through the same angle", large-small, -.001, .001)
        require_range("Small reel tape length follows radius times angle", short-max(.015,.55*small), -.001, .001)
        require_range("Large reel tape length follows radius times angle", long-max(.015,1.02*large), -.001, .001)
        return {"angle": large, "small_length": short, "large_length": long}

    return sample


RELATIONS = {"transport": transport, "comparison": comparison}


def repaired_transport(scene, _graph):
    witness = scene.objects["Tape witness mark 0"]
    shaft = scene.objects["Forward capstan and flywheel"]
    roller = scene.objects["Forward rubber pinch roller"]
    tape = scene.objects["Tape in contact with both guides"]
    supply = scene.objects["Supply reel"]
    takeup = scene.objects["Take-up reel"]
    supply_pack = scene.objects["Supply reel wound tape"]
    takeup_pack = scene.objects["Take-up reel wound tape"]
    guides = [scene.objects["Shell lower guide" + suffix] for suffix in ("", ".001")]
    spindle = scene.objects.get("Continuous steel capstan spindle")
    previous = None
    travel = 0.

    def sample(graph):
        nonlocal previous, travel
        vertices = tape.evaluated_get(graph).data.vertices
        points = [vertices[index].co.xy for index in range(0, len(vertices), 2)]
        # The drive view hides the full path and retains the actual head-to-nip span.
        path = (scene.objects["Tape at the head in the drive view"].evaluated_get(graph)
                if spindle else None)
        if not spindle:
            for guide, arc, reel, pack, end in (
                (guides[0], points[1:18], supply, supply_pack, points[0]),
                (guides[1], points[-18:-1], takeup, takeup_pack, points[-1]),
            ):
                centre = guide.evaluated_get(graph).location.xy
                for point in arc:
                    require_range("Tape wraps the guide face", (point-centre).length, .0999, .1001)
                reel_centre = reel.evaluated_get(graph).location.xy
                radius = pack.evaluated_get(graph).scale.x
                require_range("Tape meets the outside of the wound pack", (end-reel_centre).length-radius, -.0001, .0001)
                contact = min(arc, key=lambda point: (point-end).length_squared)
                span = (contact-end).normalized()
                require_range("Straight tape leaves its pack tangentially", span.dot(end-reel_centre), -.0001, .0001)
                require_range("Straight tape meets the guide tangentially", span.dot(contact-centre), -.0001, .0001)
        else:
            flywheel = scene.objects["Forward flywheel"].evaluated_get(graph)
            working = scene.objects["Steel working surface"].evaluated_get(graph)
            bridge = spindle.evaluated_get(graph)
            for neighbour in (flywheel, working):
                require_range("Flywheel, spindle and working section share one axis",
                              (bridge.location.xy-neighbour.location.xy).length, 0, .00001)
                bridge_z = [bridge.location.z + v.co.z for v in bridge.data.vertices]
                neighbour_z = [neighbour.location.z + v.co.z for v in neighbour.data.vertices]
                overlap = min(max(bridge_z), max(neighbour_z)) - max(min(bridge_z), min(neighbour_z))
                require_range("Spindle occupies the mating section", overlap, .03, .12)
        capstan = shaft.evaluated_get(graph)
        pinch = roller.evaluated_get(graph)
        nip_point = path.data.vertices[4].co if path else points[19]
        require_range("Tape runs at the capstan tangent", capstan.location.y-.19-nip_point.y, -.0001, .0001)
        gap = nip_point.y-(pinch.location.y+.40)
        require_range("Roller stays outside the tape surface", gap, -.0001, .481)
        mark_x = witness.evaluated_get(graph).location.x
        shaft_angle = capstan.rotation_euler.z
        pinch_angle = pinch.rotation_euler.z
        delta = 0.
        if previous:
            old_mark, old_shaft, old_pinch, old_gap = previous
            delta = mark_x - old_mark
            if delta < -1.5:
                delta += 3.
            travel += delta
            require_range("Tape never reverses during forward transport", delta, -.00001, .15)
            if gap < .0001 and old_gap < .0001:
                require_range("Engaged capstan surface agrees with tape travel",
                              .19*(shaft_angle-old_shaft)-delta, -.00015, .00015)
                require_range("Engaged pressure roller follows the tape",
                              -.40*(pinch_angle-old_pinch)-delta, -.00015, .00015)
        previous = mark_x, shaft_angle, pinch_angle, gap
        return {"roller_gap": gap, "tape_travel": travel, "travel_per_sample": delta,
                "right_radius": takeup_pack.evaluated_get(graph).scale.x}

    return sample


RELATIONS["repaired_transport"] = repaired_transport
