"""Verify the deposited bridge contacts and current nozzle position."""
from episode_mechanics import position, require_range


def motion(scene, _graph):
    strand = scene.objects["Bridge strand 0"]
    head = scene.objects["Moving tool"]
    points = strand.data.splines[0].points
    first, last = points[0], points[-1]

    def sample(graph):
        progress = scene["progress"]
        tip = position(head, graph)
        require_range("First anchor overlaps left shoulder", first.co.x, -1.46, -1.32)
        require_range("Nozzle guides the current end", abs(tip.x-last.co.x), 0, .001)
        require_range("Strand remains under the nozzle", abs(tip.y-last.co.y), 0, .001)
        if progress >= .999:
            require_range("Second anchor overlaps right shoulder", last.co.x, 1.32, 1.46)
        return {"progress":progress}

    return sample


RELATIONS = {"motion": motion}


def geometry(scene, _graph):

    def objects(prefix):
        return sorted((obj for obj in scene.objects if obj.name.startswith(prefix)), key=lambda obj: obj.name)

    def sample(_):
        index = scene["shot_index"]
        if index in (0, 3):
            lanes = objects("Bridge strand")
            require_range("Seven synchronized bridge lanes",len(lanes),7,7)
            for i, lane in enumerate(lanes):
                points = lane.data.splines[0].points
                require_range("Each lane starts on its left support",points[0].co.x,-1.44,-1.42)
                require_range("A lane cannot grow beyond the opposite support",points[-1].co.x,-1.44,1.44)
                require_range("Each lane retains its Y registration",points[-1].co.y,
                              -.612+i*.195,-.608+i*.195)
        elif index == 1:
            require_range("Nozzle traverses above the left shoulder",scene.objects["Moving tool"].location.x,-1.66,-1.64)
        elif index == 4:
            lines = objects("Schematic sag")
            depths = [min(k.co.z for k in line.data.splines[0].points) for line in lines]
            require_range("Short span shows shallower sag than long span",max(depths)-min(depths),.52,.54)
        elif index == 5:
            require_range("The cooling diagram stays parented to the tool",
                          sum(obj.parent.name=="Moving tool" for obj in objects("Airflow diagram")),6,6)
        elif index == 6:
            lines = objects("Orientation changes the span")
            lengths = [abs((p[1].co-p[0].co).xyz.length)
                       for p in (line.data.splines[0].points for line in lines)]
            require_range("Changing only the orientation shortens the span",max(lengths)-min(lengths),1.27,1.29)
        elif index == 7:
            steps = objects("Overhang layer with partial overlap")
            for left,right in zip(steps,steps[1:]):
                require_range("Each overhang has material below it",
                              1.61-abs(right.location.x-left.location.x),1.49,1.52)
        elif index == 8:
            layers = objects("Contour around upright opening")
            require_range("Each contour has four sides around the opening",len(layers),84,84)
        elif index == 9 and scene["progress"]>.80:
            require_range("Support moved from beneath the first roof layer",
                          scene.objects["Removable lattice"].location.y,-2.11,-2.09)
        return {"progress":scene["progress"]}

    return sample


RELATIONS["geometry"] = geometry
