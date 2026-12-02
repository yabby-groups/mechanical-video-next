"""Keep the tape edge visible through all turns in the near-front views."""

from pathlib import Path
import runpy

from mathutils import Vector

runtime = runpy.run_path(Path(__file__).with_name("scene.py"), init_globals={
    key: globals()[key] for key in ("check_mechanics",) if key in globals()
})
set_strip = runtime["set_strip"]


def set_visible_edge(mesh, points, *, edge=False):
    if not edge:
        return set_strip(mesh, points)
    for i, point in enumerate(points):
        a = Vector(points[max(0, i - 1)])
        b = Vector(points[min(i + 1, len(points) - 1)])
        tangent = (b - a).normalized()
        normal = Vector((-tangent.y, tangent.x))
        centre = Vector(point)
        inside = centre - normal * .024
        outside = centre + normal * .024
        mesh.data.vertices[2 * i].co = (*inside, .435)
        mesh.data.vertices[2 * i + 1].co = (*outside, .435)
    mesh.data.update()


if __name__ == "__main__":
    main = runtime["main"]
    main.__globals__["set_strip"] = set_visible_edge
    main()
