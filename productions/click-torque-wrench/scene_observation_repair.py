"""Open the contact side of the section and expose the setting seat."""
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'blender'))
from observation_path import observation_path

source = runpy.run_path(str(HERE / 'scene.py'), init_globals={
    name: globals()[name] for name in ('check_mechanics',) if name in globals()
})
base_build = source['build']
axial, ease, block = (source[name] for name in ('axial', 'ease', 'block'))


def open_section(tube):
    import bmesh

    shell = next(obj for obj in tube.children if obj.name.startswith('Honed steel tube lower section'))
    shell.hide_render = True
    material = shell.data.materials[0]
    lower = axial('Sectioned shell below contacts',
                  ((.53,-4.64),(.61,-4.64),(.61,4.78),(.53,4.78)), material, tube)
    mesh = bmesh.new()
    mesh.from_mesh(lower.data)
    for normal in ((1,0,0), (0,1,0)):
        bmesh.ops.bisect_plane(mesh, geom=[*mesh.verts,*mesh.edges,*mesh.faces],
                              dist=.00001, plane_co=(0,0,0), plane_no=normal,
                              clear_inner=True, clear_outer=False)
    mesh.to_mesh(lower.data)
    mesh.free()
    block('Section window stop witness', (-.69,.572,.005), (.48,.084,.21), material, tube, edge=.006)


def build(shot):
    scene, original_pose, measure = base_build(shot)
    if shot == 2:
        open_section(scene.objects['Wrench body'])
        view = observation_path(scene.camera, (
            (0., (-3.1,0,0),(-.15,-.32,1), 8,47,(.50,.56)),
            (4.9, (-.72,.06,0),(.01,-.22,1),3.60,49,(.50,.57)),
            (9.4, (-.72,.06,0),(.01,-.22,1),3.60,49,(.50,.57)),
            (12.3, (-.79,.20,0),(.02,-.13,1),2.8,49,(.50,.59)),
        ))

        def seek(t):
            original_pose(t)
            view(t)

        return scene, seek, measure
    if shot == 4:
        handle = scene.objects['Indexed blue handle']
        skin = list(handle.children)
        sleeve = axial('Retained half of molded handle',
                       ((.65,2.90),(.82,3.20),(.90,5.30),(.86,5.77),
                        (.70,5.89),(.60,5.89),(.60,3.08)),
                       skin[0].data.materials[0], scene.objects['Wrench body'], half=0)
        view = observation_path(scene.camera, (
            (0., (4.1,0,0),(.21,-.55,1),6.5,49,(.50,.56)),
            (5.0, (3.7,0,0),(.13,-.55,1),6.1,49,(.50,.59)),
            (9.9, (3.7,0,0),(.13,-.55,1),6.1,49,(.50,.59)),
            (14.5, (.36,0,0),(.13,-.50,1),8.2,47,(.50,.57)),
        ))

        def seek(t):
            original_pose(t)
            opening = ease(t, 2.4, 4.95)
            handle.location.z = opening * 2.0
            for part in skin:
                part.hide_render = opening >= .995
            sleeve.hide_render = opening < .18
            view(t)

        return scene, seek, measure

    open_section(scene.objects['Wrench body'])
    open_section(scene.objects['Wrench body high'])
    view = observation_path(scene.camera, (
        (0., (.12,0,0),(.01,-.04,1),14.5,43,(.50,.59)),
        (5.2, (-.73,0,0),(.01,-.04,1),10.9,47,(.50,.59)),
        (12.5, (-.73,0,0),(.01,-.04,1),10.9,47,(.50,.59)),
    ))

    def seek(t):
        original_pose(t)
        view(t)

    return scene, seek, measure


if __name__ == '__main__':
    runner = source['main']
    runner.__globals__['build'] = build
    runner()
