"""Original film staging of the evidence-backed piercing stand and its product."""
import argparse
import json
from math import cos, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Quaternion, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from scene import (
    FEED_ANGLE, build as exploratory_stand, circular_point, lathe,
    mesh_object, rail, radius, OUTER_PROFILE, observation_window,
)
from cinematic import render_settings, surface

SHOTS = ('samples', 'through', 'feed', 'section', 'forming', 'outlet')
FONT = '/System/Library/Fonts/Hiragino Sans GB.ttc'


def emission(name, rgb):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    nodes.clear()
    output = nodes.new('ShaderNodeOutputMaterial')
    light = nodes.new('ShaderNodeEmission')
    light.inputs['Color'].default_value = (*rgb, 1)
    material.node_tree.links.new(light.outputs[0], output.inputs[0])
    return material


def text(scene, name, words, xy, size, material, font):
    data = bpy.data.curves.new(name, 'FONT')
    data.body = words
    data.font = font
    data.align_x = 'CENTER'
    data.align_y = 'CENTER'
    data.size = size
    data.materials.append(material)
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.parent = scene.camera
    obj.location = (*xy, -2)
    if name in ('Stationary datum','Skew feed','Cutaway status','Guide status'):
        half = (len(words)*.49+.45)*size
        plate = mesh_object(name+' label backing',
                            [(-half,-.60*size,-.016),(half,-.60*size,-.016),
                             (half,.60*size,-.016),(-half,.60*size,-.016)],
                            [(0,1,2,3)],[bpy.data.materials['Annotation backing']])
        plate.parent = obj
    return obj


def arrow(scene, name, a, b, width, material):
    a, b = Vector(a), Vector(b)
    forward = (b - a).normalized()
    across = Vector((-forward.y, forward.x)) * width
    shoulder = b - forward * (4 * width)
    xy = (a - across, shoulder - across, shoulder - 2.2 * across, b,
          shoulder + 2.2 * across, shoulder + across, a + across)
    obj = mesh_object(name, [(*point, -2) for point in xy], [tuple(range(7))], [material])
    obj.parent = scene.camera
    return obj


def ring(name, sections, skin, cut):
    """Closed annular surface with individually shaded end faces."""
    steps = 80
    points = [circular_point(x, r, j*tau/steps) for x,r in sections for j in range(steps)]
    faces = []
    for i in range(len(sections)):
        next_row = (i + 1) % len(sections)
        for j in range(steps):
            k = (j + 1) % steps
            faces.append((i*steps+j, i*steps+k, next_row*steps+k, next_row*steps+j))
    tube = mesh_object(name, points, faces, [skin, cut])
    for poly in tube.data.polygons:
        poly.material_index = int(poly.index // steps in (1, 3))
        poly.use_smooth = poly.material_index == 0
    return tube


def frame_camera(camera, position, aim, width):
    camera.location = Vector(position)
    camera.rotation_euler = (Vector(aim) - camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.ortho_scale = width


def pace(value, start, end):
    x = min(1., max(0., (value-start)/(end-start)))
    return x*x*(3-2*x)


def build(key, count, preview, labels=True):
    scene, original_pose = exploratory_stand()
    camera = scene.camera
    camera.animation_data_clear()
    camera.constraints.clear()
    camera.data.clip_start = .1
    camera.data.clip_end = 110
    skin = bpy.data.materials['Hot mill scale']
    cut = bpy.data.materials['Cut face of the heated billet']
    steel = bpy.data.materials['Blue-grey roll steel']
    dark = surface('Machined bearing blocks', (.064,.095,.109), .68,.39)
    ice = emission('Cool white annotations', (.78,.90,1))
    warm = emission('Amber annotations', (1,.54,.22))
    teal = emission('Cyan annotations', (.27,.80,.90))
    font = bpy.data.fonts.load(FONT) if labels else None
    emission('Annotation backing', (.008,.018,.029))
    guide_accent = surface('Visible guide contact side', (.12,.35,.39), .60,.34)

    # Conical rolls with shaft extensions and cropped bearing housings.
    for sign in (-1,1):
        roll = scene.objects[f'Skew roll {sign:+}']
        for which, direction in (('upstream', -1), ('downstream', 1)):
            x0, x1 = sorted((1.72*direction, 2.60*direction))
            shaft = lathe(f'{which} roll spindle {sign:+}', [(x0,.29),(x1,.29)], steel)
            shaft.parent = roll
            axis = Vector((cos(FEED_ANGLE),0,sign*sin(FEED_ANGLE)))
            bearing = rail(f'{which} bearing {sign:+}', roll.location + 2.68*direction*axis,
                           (.57,1.12,1.15), dark)
            bearing.rotation_euler.y = -sign*FEED_ANGLE

    # Static guide shoes in the third tool direction. Contacting faces are
    # shallow concave races, with a cut-away upper shoe in the forming view.
    guides = []
    for sign in (-1,1):
        points = [(x,y,sign*((radius(OUTER_PROFILE,x)**2-y*y)**.5 + setback))
                  for x in (-.7,-.25,.35,1.1,1.6) for setback in (0.,.35)
                  for y in (-.39,-.20,0,.20,.39)]
        faces = [(0,4,9,5),(40,45,49,44)]
        for i in range(4):
            m = 10*i
            for j in range(4):
                faces += [(m+j,m+j+1,m+j+11,m+j+10),
                          (m+j+5,m+j+15,m+j+16,m+j+6)]
            faces += [(m,m+10,m+15,m+5),(m+4,m+9,m+19,m+14)]
        if sign > 0:
            faces = [tuple(reversed(face)) for face in faces]
        guides.append(mesh_object(f'Guide shoe {sign:+}',points,faces,[dark]))
    guides[1].hide_render = key != 'feed'
    scene.objects['Downstream plug support bar'].hide_render = key == 'feed'
    scene.objects['Piercing plug held at a fixed axial location'].hide_render = key == 'feed'

    dim_text = []
    if key in ('samples','outlet','section'):
        keep = {'Mill bed'}
        for obj in scene.objects:
            if obj.type == 'MESH' and obj.name not in keep:
                obj.hide_render = True
    if key == 'samples':
        stock = lathe('Solid stock', [(-1.63,.72),(1.63,.72)], skin)
        stock.data.materials.append(cut)
        stock.data.polygons[-1].material_index = 1
        shell = ring('Hollow bloom', [(-1.72,.75),(1.72,.75),(1.72,.44),(-1.72,.44)],skin,cut)
        stock.location = (-2.05,-1.23,0)
        shell.location = (2.05,1.23,0)
        frame_camera(camera,(6.3,-9.6,6.1),(0,0,.14),10.4)
        if font:
            text(scene,'Material before','入口 · 实心钢坯',(-2.55,1.78),.40,ice,font)
            text(scene,'Material after','出口 · 空心管坯',(2.38,1.78),.40,warm,font)
    elif key == 'outlet':
        shell = ring('Hollow bloom', [(-2.4,.75),(2.4,.75),(2.4,.44),(-2.4,.44)],skin,cut)
        frame_camera(camera,(5.5,-8.6,4.6),(.54,0,.12),7.6)
        if font:
            dim_text.append(text(scene,'Stock status','穿孔后的管坯',(0,1.39),.36,ice,font))
            dim_text.append(text(scene,'Next processes','接下来 · 轧长、定径',(0,1.39),.36,ice,font))
    elif key == 'section':
        disk = lathe('Billet transverse view', [(-.08,1.18),(.08,1.18)], cut)
        damage_material = emission('Ductile damage cue', (.12,.018,.009))
        crack = mesh_object('Qualitative central opening',
                             [(.086,-.36,-.027),(.086,-.12,-.060),(.086,.32,-.023),
                              (.086,.34,.02),(.086,.06,.054),(.086,-.21,.043)],
                             [(0,1,2,3,4,5)],[damage_material])
        frame_camera(camera,(8,0,0),(0,0,0),6.35)
        if font:
            text(scene,'Face identification','钢坯横截面',(0,1.46),.33,ice,font)
            arrow(scene,'Top compression',(0,1.16),(0,.79),.038,teal)
            arrow(scene,'Bottom compression',(0,-1.24),(0,-.86),.038,teal)
            text(scene,'Compression label','外部挤压',(1.83,.68),.29,teal,font)
            dim_text += [
                arrow(scene,'Central tension left',(-.32,0),(-1.09,0),.038,warm),
                arrow(scene,'Central tension right',(.32,0),(1.09,0),.038,warm),
                text(scene,'Tension label','轴心受拉',(-1.97,.04),.29,warm,font),
            ]
    else:
        if key == 'through':
            frame_camera(camera,(6.9,-9.4,12),(.11,0,-.04),10.1)
            if font:
                text(scene,'Stationary datum','顶头留在原位',(.20,2.01),.43,warm,font)
        if key == 'feed':
            frame_camera(camera,(4.8,-4.5,14.6),(-.86,0,-.08),9.60)
            if font:
                text(scene,'Skew feed','斜辊让钢坯边转边走',(0,1.94),.41,ice,font)
        if key == 'forming':
            frame_camera(camera,(3.1,-7.2,14),(1.45,0,.04),7.65)
            if font:
                text(scene,'Cutaway status','顶头撑出内壁',(.25,1.43),.35,warm,font)
                dim_text.append(text(scene,'Guide status','导向块约束外形',(.25,1.43),.35,ice,font))

    def pose(seconds):
        value = seconds*30/max(1,count-1)
        if key == 'samples':
            p = pace(value,.06,.85)
            stock.rotation_euler.x = -.72*p
            shell.rotation_euler.x = -.72*p
            shell.location.x = 2.05 + .28*p
        elif key == 'outlet':
            p = pace(value,0,.88)
            shell.location.x = -.65 + 1.12*p
            shell.rotation_euler.x = -.65*p
            for i,obj in enumerate(dim_text):
                obj.hide_render = (value < .43) != (i == 0)
        elif key == 'section':
            flatten = pace(value,.14,.38)
            disk.scale.z = 1-.19*flatten
            disk.scale.y = 1+.10*flatten
            crack.scale.y = pace(value,.60,.95)
            crack.hide_render = value < .60
            for obj in dim_text:
                obj.hide_render = value < .39
        else:
            ranges = {'through':(.36,.94), 'feed':(.10,.49), 'forming':(.24,.96)}
            a,b = ranges[key]
            progress = a + (b-a)*value
            original_pose(progress)
            # Both working surfaces deliver +X tangential feed at their opposing bites.
            for sign in (-1,1):
                roll = scene.objects[f'Skew roll {sign:+}']
                axis = Vector((cos(FEED_ANGLE),0,sign*sin(FEED_ANGLE)))
                skew = Vector((1,0,0)).rotation_difference(axis)
                roll.rotation_quaternion = skew @ Quaternion((1,0,0),tau*(9.5*progress+.1))
            for i in range(3):
                mark = scene.objects[f'Witness mark {i+1}']
                centre = -2.45 + 7.9*progress - .50 - i*.84
                phase = (.65 + i*.74 - tau*13.2*progress) % tau
                theta = 1.5708 + phase
                start,end = observation_window(centre)
                mark.hide_render = not start + .07 < theta < end - .07
                for vertex,(dx,da) in zip(mark.data.vertices,
                                           [(-.2,-.045),(.2,-.045),(.2,.045),(-.2,.045)]):
                    x = centre + dx
                    vertex.co = circular_point(x,radius(OUTER_PROFILE,x)+.012,theta+da)
                mark.data.update()
            if key == 'forming' and dim_text:
                for obj,visible in ((dim_text[0],value >= .63),
                                    (scene.objects['Cutaway status'],value < .63)):
                    obj.hide_render = not visible
                    for child in obj.children:
                        child.hide_render = not visible
                guides[0].data.materials[0] = guide_accent if value >= .63 else dark
    return scene, pose


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--timing', type=Path, required=True)
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--shot', type=int, required=True)
    parser.add_argument('--preview', action='store_true')
    parser.add_argument('--sample-frame', type=int)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    count = json.loads(args.timing.read_text())[args.shot]
    scene, pose = build(SHOTS[args.shot],count,args.preview)
    width,height,samples = (768,432,6) if args.preview else (1920,1080,12)
    render_settings(scene,'BLENDER_EEVEE',width,height,samples)
    scene.render.image_settings.quality = 96
    scene.view_settings.exposure = -.25
    scene.render.use_persistent_data = True
    def measure(graph):
        camera = scene.camera.evaluated_get(graph)
        return dict(camera_x=camera.location.x,camera_y=camera.location.y,camera_z=camera.location.z)

    if 'check_mechanics' in globals() and check_mechanics(scene,pose,count,measure,
                                                          model=lambda graph:None):
        return
    folder = args.directory / f'shot-{args.shot}'
    folder.mkdir(parents=True,exist_ok=True)
    frames = [args.sample_frame] if args.sample_frame is not None else range(0,count,3 if args.preview else 1)
    for frame in frames:
        path = folder / f'{frame:05d}.jpg'
        if not path.exists():
            pose(frame/30)
            scene.render.filepath = str(path)
            bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
