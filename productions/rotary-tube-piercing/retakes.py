"""Targeted changes from review of the first complete voiced cut."""
from math import hypot, tau
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import film_scene as base
from scene import SIDES, circular_point, radius, OUTER_PROFILE

assemble = base.build


def feed_view(scene, pose, count):
    scene.objects['Guide shoe +1'].hide_render = True
    scene.objects['Piercing plug held at a fixed axial location'].hide_render = False
    scene.objects['Downstream plug support bar'].hide_render = False
    stock = scene.objects['Moving billet with an observation cut']
    marker = scene.objects['Witness mark 3']
    marker.data.materials[0] = base.emission('Light stock witness', (1.,.94,.67))
    for i in (1,2):
        scene.objects[f'Witness mark {i}'].hide_render = True
    base.frame_camera(scene.camera,(2.1,-7.2,15),(-1.02,0,0),9.4)

    def place(seconds):
        pose(seconds)
        # Close the interpretation cut for this exterior view. Keep every
        # axial section and stock dimension from the original stage.
        for i,vertex in enumerate(stock.data.vertices):
            x,y,z = vertex.co
            angle = tau*(i%(SIDES+1))/SIDES
            vertex.co = circular_point(x,hypot(y,z),angle)
        stock.data.update()
        for i in (1,2):
            scene.objects[f'Witness mark {i}'].hide_render = True
        progress = .10+.39*seconds*30/(count-1)
        centre = -2.45+7.9*progress-1.93
        theta = 2.03-tau*13.2*(progress-.10)
        marker.hide_render = False
        for vertex,(dx,da) in zip(marker.data.vertices,
                                   [(-.24,-.20),(.24,-.20),(.24,.20),(-.24,.20)]):
            x = centre+dx
            vertex.co = circular_point(x,radius(OUTER_PROFILE,x)+.019,theta+da)
        marker.data.update()
    return place


def section_view(scene, pose, count):
    face = scene.objects['Billet transverse view']
    crack = scene.objects['Qualitative central opening']
    pull = [scene.objects[f'Central tension {side}'] for side in ('left','right')]
    dark_blue = base.emission('Contrast ink on the hot section', (.008,.077,.128))
    for arrow in pull:
        arrow.data.materials[0] = dark_blue
    for name in ('Top compression','Bottom compression'):
        scene.objects[name].data.materials[0] = base.emission(name+' contrast', (.08,.70,.81))

    def place(seconds):
        pose(seconds)
        value = seconds*30/(count-1)
        settle = base.pace(value,0,.14)
        base.frame_camera(scene.camera,(8,-2.35*(1-settle),1.7*(1-settle)),(0,0,0),6.25)
        flatten = base.pace(value,.10,.27)
        face.scale.z = 1-.19*flatten
        face.scale.y = 1+.10*flatten
        pull_visible = value >= .28
        for obj in (*pull,scene.objects['Tension label']):
            obj.hide_render = not pull_visible
        crack.hide_render = value < .70
        crack.scale.y = .68*base.pace(value,.70,.98)
    return place


def forming_view(scene, pose, count):
    import bpy
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector

    lower = scene.objects['Guide shoe -1']
    upper = scene.objects['Guide shoe +1']
    guide_label = scene.objects['Guide status']
    leader = base.arrow(scene,'Guide shoe pointer',(.25,1.18),(-.1,-.7),.018,
                        base.emission('Guide pointer color',(.20,.87,.91)))

    def place(seconds):
        pose(seconds)
        value = seconds*30/(count-1)
        show_guide = .33 <= value < .58
        # Restore the upper guide during its callout. The other frames
        # section that guide away to keep the plug and flow path visible.
        step = base.pace(value,.27,.36)*(1-base.pace(value,.54,.68))
        base.frame_camera(scene.camera,(3.1+1.3*step,-7.2-.9*step,14-2.5*step),
                          (1.45-.23*step,0,.04),7.65+.27*step)
        lower.data.materials[0] = dark_material
        upper.hide_render = not show_guide
        upper.data.materials[0] = base_material if show_guide else dark_material
        leader.hide_render = not show_guide
        if show_guide:
            bpy.context.view_layer.update()
            projected = world_to_camera_view(scene,scene.camera,Vector((.8,-.23,.98)))
            width = scene.camera.data.ortho_scale
            target = Vector(((projected.x-.5)*width,(projected.y-.5)*width*9/16))
            start = Vector((.25,1.20))
            heading=(target-start).normalized()
            side=Vector((-heading.y,heading.x))*.023
            shoulder=target-heading*.12
            points=(start-side,shoulder-side,shoulder-2*side,target,
                    shoulder+2*side,shoulder+side,start+side)
            for vertex, point in zip(leader.data.vertices,points):
                vertex.co=(*point,-2)
            leader.data.update()
        for obj,visible in ((guide_label,show_guide),(scene.objects['Cutaway status'],not show_guide)):
            obj.hide_render = not visible
            for child in obj.children:
                child.hide_render = not visible

    dark_material = bpy.data.materials['Machined bearing blocks']
    base_material = base.emission('Guide emphasis', (.023,.36,.39))
    return place


def outlet_view(scene, pose, count):
    shell = scene.objects['Hollow bloom']
    wall = base.emission('Back wall visible through the bore',(.085,.18,.24))
    base.mesh_object('Studio backdrop behind open tube',
                     [(-7,-8,-4),(-7,8,-4),(-7,8,7),(-7,-8,7)],
                     [(0,1,2,3)],[wall])

    def place(seconds):
        pose(seconds)
        value = seconds*30/(count-1)
        p = base.pace(value,.47,.92)
        if value >= .57:
            scene.objects['Next processes'].hide_render = True
        base.frame_camera(scene.camera,(5.5+4.3*p,-8.6+8.35*p,4.6-4.42*p),
                          (.54+.07*p,0,.12-.12*p),7.6-4.2*p)
    return place


def build(key, count, preview):
    scene,pose = assemble(key,count,preview)
    repair = {'feed':feed_view,'section':section_view,
              'forming':forming_view,'outlet':outlet_view}[key]
    return scene,repair(scene,pose,count)


if __name__ == '__main__':
    base.build=build
    if 'check_mechanics' in globals():
        base.check_mechanics=check_mechanics
    base.main()
