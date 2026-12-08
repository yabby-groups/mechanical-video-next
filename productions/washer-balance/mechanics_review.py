"""Verify a stopped drum and the door hinge movement in the access shot."""
from episode_mechanics import position, require_range


def motion(scene, _graph):
    rotor = scene.objects["Inner drum 0"]
    door = scene.objects["Door hinge"]
    original = door.location.copy()

    def sample(graph):
        evaluated = door.evaluated_get(graph)
        require_range("Door must follow its fixed hinge", (evaluated.location-original).length, 0, .0001)
        require_range("The inner basket is stopped during access", abs(rotor.rotation_euler.y), 0, .0001)
        require_range("Door rotates outward about its hinge", evaluated.rotation_euler.z, -1.181,.001)
        if scene["progress"] >= .7:
            require_range("Door reaches open position", evaluated.rotation_euler.z,-1.181,-1.179)
        return {"progress":scene["progress"]}
    return sample


RELATIONS = {"motion":motion}


def suspension(scene, _graph):
    rotor = scene.objects["Inner drum 0"]
    tub = scene.objects["Suspended tub 0"]
    springs = sorted((obj for obj in scene.objects if obj.name.startswith("Tension spring")), key=lambda obj: obj.name)
    housings = sorted((obj for obj in scene.objects if obj.name.startswith("Damper housing")), key=lambda obj: obj.name)
    rods = sorted((obj for obj in scene.objects if obj.name.startswith("Damper rod")), key=lambda obj: obj.name)

    def sample(graph):
        spin = rotor.evaluated_get(graph).rotation_euler.y
        offset = tub.evaluated_get(graph).location
        from math import sin, cos
        force_direction = (-sin(spin), 0, -cos(spin))
        projection = sum(a*b for a,b in zip(offset,force_direction))
        require_range("Offset follows the eccentric direction", projection, .014, .126)
        for side, spring, housing, rod in zip((-1,1),springs,housings,rods):
            end = spring.data.splines[0].points[-1].co
            require_range("Spring follows tub mount", abs(end.x-(side*.97+offset.x)),0,.081)
            expected = position(tub,graph,(side*.79,.06,-.89))
            require_range("Rod stays attached to outer tub",
                          (position(rod,graph,(0,0,.5))-expected).length,0,.0001)
            foot = (side*1.38,.06,2.02-1.63)
            require_range("Damper housing remains fixed to the foot",
                          (position(housing,graph,(0,0,-.5))-type(expected)(foot)).length,0,.0001)
        return {"progress":scene["progress"]}

    return sample


def comparison(scene, _graph):
    left = scene.objects["Inner drum -1.75"]
    right = scene.objects["Inner drum 1.75"]
    bars = sorted((obj for obj in scene.objects if obj.name.startswith("Measured force graphic")), key=lambda obj: obj.name)

    def sample(graph):
        turn_left = left.evaluated_get(graph).rotation_euler.y
        turn_right = right.evaluated_get(graph).rotation_euler.y
        lengths = [bar.evaluated_get(graph).scale.x for bar in bars]
        if turn_left > 3:
            if scene["shot_index"] == 3:
                require_range("Comparison speed doubles", turn_right/turn_left, 1.999, 2.001)
                require_range("Force graphic reaches the square law", lengths[1]/lengths[0], 3.999, 4.001)
            else:
                require_range("Distributed test uses the same speed", turn_right/turn_left, .999, 1.001)
                require_range("Distributed test shows reduced resultant force", lengths[1]/lengths[0],.079,.089)
        return {"progress":scene["progress"]}

    return sample


RELATIONS.update(suspension=suspension, comparison=comparison)


def load_cycle(scene, _graph):
    rotor = scene.objects["Inner drum 0"]
    main = scene.objects["Wet towel mass"]
    splits = sorted((obj for obj in scene.objects if obj.name.startswith("Redistributed equal cloth witness")), key=lambda obj: obj.name)

    def sample(graph):
        if main.parent != rotor or any(piece.parent != rotor for piece in splits):
            raise ValueError("The cloth witnesses must be registered to the drum axis")
        spin = rotor.evaluated_get(graph).rotation_euler.y
        require_range("Drum rotates continuously in one sense",spin,0,400)
        if scene["shot_index"]==7 or (scene["shot_index"]==5 and scene["progress"]>.73):
            if not main.hide_render or len(splits)!=4 or any(piece.hide_render for piece in splits):
                raise ValueError("The redistribution scene must show four separated cloth witnesses")
        elif main.hide_render or any(not piece.hide_render for piece in splits):
            raise ValueError("The single eccentric load must remain visible in this part")
        return {"progress":scene["progress"]}

    return sample


RELATIONS["load_cycle"] = load_cycle
