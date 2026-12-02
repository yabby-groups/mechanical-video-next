"""Render one shared mechanical state through the music edit's cameras."""
import argparse
from bisect import bisect_right
import json
from math import cos, pi, sin, tau
from pathlib import Path
import runpy
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'blender'))
from cinematic import area, finish, presentation_surface, render_bevel
from episode_mechanics import require_range, surface_hit


def sample(points, time, *, linear=False):
    index = bisect_right(points, time, key=lambda point: point[0])
    if index == 0 or index == len(points):
        return points[0 if index == 0 else -1][1]
    t0, a = points[index-1]
    t1, b = points[index]
    weight = (time-t0)/(t1-t0)
    if not linear:
        weight = weight*weight*(3-2*weight)
    return a + (b-a)*weight


def strip_section(obj, name, radial_limit=-.27):
    """Keep the bonded back section at a fixed world-facing angle."""
    import bmesh

    mesh = obj.data.copy()
    result = obj.copy()
    result.name = name
    result.data = mesh
    bpy.context.collection.objects.link(result)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    plane = bmesh.ops.bisect_plane(bm, geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
                                   dist=.00001, plane_co=(0, radial_limit, 0),
                                   plane_no=(0, 1, 0), clear_inner=True)
    boundary = [edge for edge in plane['geom_cut'] if isinstance(edge, bmesh.types.BMEdge)
                and edge.is_valid and edge.is_boundary]
    if boundary:
        faces = bmesh.ops.holes_fill(bm, edges=boundary)['faces']
        for face in faces:
            face.material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    return result


def build(timeline):
    source = runpy.run_path(str(ROOT/'productions/dt350-freehub/scene.py'))
    scene, _ = source['build'](0)
    obj = scene.objects
    cam = scene.camera
    wheel = obj['Hub shell reference']
    freehub = obj['Freehub body reference']
    left, right = (obj[name] for name in ('Hub-side ratchet', 'Freehub-side ratchet'))
    left_spring, right_spring = (obj[name] for name in (
        'Hub-side conical spring', 'Freehub-side conical spring'))
    hub = obj['350 shell and two spoke flanges']
    original = obj['Splined cassette freehub']
    # The teaching model's original body has a constant axle bore. Open the
    # carrier mouth around the moving ring and seat the wide spring end.
    # The render uses a schematic bore, with no claim about service dimensions.
    bore = [(1.147,.185),(1.177,.218),(1.177,.38),(1.15,.49),(1.15,2.82),
            (.98,3.02),(.59,3.02),(.59,.714),(.986,.714),(.986,.40),
            (1.140,.40),(1.140,.185)]
    body = source['profile']('Freehub with spring and ring pocket', bore,
                             original.data.materials[0], freehub)
    bpy.data.objects.remove(original, do_unlink=True)
    tire = [part for part in wheel.children if part.name.startswith(('Rear ', 'Spoke'))]
    sprockets = [part for part in freehub.children if part.name.startswith('Cassette sprocket')]
    guides = [part for part in freehub.children if part.name.startswith('Freehub body spline')]
    markers = [part for part in obj if 'witness' in part.name.lower()]
    for marker in markers:
        marker.hide_render = True

    hub_finish = finish('Charcoal anodized aluminum', 'anodized_aluminium',
                        color=(.070,.112,.149), roughness=.26, illustrative=True)
    silver = finish('Axially brushed alloy', 'aluminium',
                    color=(.54,.61,.68), roughness=.27, illustrative=True)
    cut = finish('Section face', 'steel', color=(.35,.41,.47),
                 roughness=.31, illustrative=True)
    left_finish = finish('Blue ring identification', 'steel',
                         color=(.065,.31,.53), roughness=.24, illustrative=True)
    right_finish = finish('Amber ring identification', 'steel',
                          color=(.59,.22,.047), roughness=.27, illustrative=True)
    for part, material in [(hub,hub_finish), (body,silver), (left,left_finish), (right,right_finish)]:
        presentation_surface(part, material)
    for part in sprockets + guides:
        presentation_surface(part, silver)
        render_bevel(part, .012)
    for parent, material in [(left,left_finish), (right,right_finish)]:
        for part in parent.children:
            if part.type == 'MESH':
                presentation_surface(part, material)
    for part in (hub, body):
        part.data.materials.append(cut)
    hub_cut, body_cut = (strip_section(part, part.name + ' sectional') for part in (hub,body))
    hub_cut.parent = body_cut.parent = None
    for part in (hub, hub_cut):
        render_bevel(part, .012)
    for part in (body, body_cut):
        render_bevel(part, .005)
    floor = obj['Backdrop']
    floor.hide_render = True
    scene.world.node_tree.nodes['Background'].inputs[0].default_value = (.063,.099,.145,1)
    scene.world.node_tree.nodes['Background'].inputs[1].default_value = .36
    for part in list(obj):
        if part.type == 'LIGHT':
            bpy.data.objects.remove(part, do_unlink=True)
    area(scene, 'Key softbox', (-5,-4,7), (0,0,0), 1650, (7.2,3.1), (.81,.91,1))
    area(scene, 'Cool outline', (1,4,3), (0,0,0), 1660, (8,2.4), (.47,.69,1))
    area(scene, 'Cassette softbox', (8,-1,5), (6,0,0), 1280, (5.5,2.7), (1,.76,.55))
    area(scene, 'Low fill', (-2,-5,-3), (0,0,0), 490, (5,3), (.58,.76,1))
    accent = area(scene, 'Beat edge', (3,-.6,3.8), (.1,0,0), 600, (3.4,.55), (1,.59,.30))
    scene.view_settings.look = 'AgX - Medium High Contrast'
    world = scene.world.node_tree
    background = world.nodes['Background']
    background.name = 'Lighting world'
    camera_background = world.nodes.new('ShaderNodeBackground')
    camera_background.inputs[0].default_value = (.026,.044,.068,1)
    camera_background.inputs[1].default_value = .5
    path = world.nodes.new('ShaderNodeLightPath')
    mix = world.nodes.new('ShaderNodeMixShader')
    world.links.new(path.outputs['Is Camera Ray'], mix.inputs[0])
    world.links.new(background.outputs[0], mix.inputs[1])
    world.links.new(camera_background.outputs[0], mix.inputs[2])
    world.links.new(mix.outputs[0], world.nodes['World Output'].inputs['Surface'])

    tracks = timeline['tracks']
    fps = timeline['fps']
    shots = timeline['shots']

    def pose(time):
        frame = time*fps
        shot = shots[bisect_right(shots, frame+1e-7, key=lambda shot: shot['frame'])-1]
        values = {name: sample(points, time, linear=name == 'wheel_angle')
                  for name, points in tracks.items()}
        angle = values['wheel_angle']*tau
        phase = values['phase']
        retreat = .115*(phase % 1)
        wheel.rotation_euler.x = left.rotation_euler.x = angle
        freehub.rotation_euler.x = right.rotation_euler.x = angle + (tau/36)*phase
        freehub.location.x = body_cut.location.x = values['body']
        left.location.x = values['left_ring']
        right.location.x = values['body'] + values['right_ring'] + retreat
        left_spring.location.x = values['left_spring'] - values['left_ring']
        right_spring.location.x = values['right_spring'] - values['right_ring']
        # Contract toward the wide outer spring seat as the ratchet retreats.
        length = 1-retreat/.34
        right_spring.scale.x = length
        right_spring.location.x += .68*(1-length)-retreat

        view = shot['view']
        section = view in ('section','macro','open')
        hub.hide_render = body.hide_render = section
        hub_cut.hide_render = not section
        body_cut.hide_render = not section or view == 'open'
        for part in guides:
            y = (part.location.y*cos(freehub.rotation_euler.x)
                 - part.location.z*sin(freehub.rotation_euler.x))
            part.hide_render = section and (y < -.4 or view == 'open')
        for part in sprockets:
            # Local cog vertices contain their assembled x stations.
            part.location.x = values['cassette'] - values['body']
            part.hide_render = section
        for part in tire:
            part.hide_render = view != 'wheel'
        camera_start = shot.get('camera_frame', shot['frame'])
        camera_end = shot.get('camera_end_frame', shot['end_frame'])
        progress = (frame-camera_start)/(camera_end-camera_start)
        progress = min(1, max(0, progress))
        camera_motion = progress*progress*(3-2*progress)
        if shot is shots[0]:
            camera_motion = 1-(1-progress)**2.6
        center = Vector(shot['target']).lerp(Vector(shot['end_target']), camera_motion)
        direction = Vector(shot['direction']).lerp(Vector(shot['end_direction']), camera_motion)
        width = shot['width'] + (shot['end_width']-shot['width'])*camera_motion
        cam.data.type = 'PERSP'
        cam.data.lens = 58 if view == 'wheel' else 72
        distance = width*cam.data.lens/36
        cam.location = center + direction.normalized()*distance
        cam.rotation_euler = (center-cam.location).to_track_quat('-Z','Y').to_euler()
        cam.data.clip_start = .02
        accent.data.energy = values['rim']
        return values

    return scene, pose, left_spring, right_spring


def evaluate(timeline, scene, pose, right_spring):
    review = runpy.run_path(str(ROOT/'productions/dt350-freehub/mechanics_review.py'))['ratchet']
    graph = bpy.context.evaluated_depsgraph_get()
    contact = review(scene, graph)
    body = scene.objects['Freehub with spring and ring pocket']
    pose(0)
    bpy.context.view_layer.update()
    carrier_bore = {}
    for station, expected in ((.30, 1.14), (.58, .986), (.78, .59)):
        chord = surface_hit(body, graph, (station, 0, 0), (0, 1, 0))
        carrier_bore[str(station)] = require_range(
            'Carrier radial opening', chord.y, expected-.008, expected+.008)
    audited, gaps = 0, []
    previous = None
    for subframe in range(2*timeline['frames']):
        time = subframe / (2*timeline['fps'])
        state = pose(time)
        bpy.context.view_layer.update()
        if previous:
            require_range('Wheel continues in its original direction',
                          state['wheel_angle']-previous['wheel_angle'], -.08, .000001)
        previous = state
        aligned = all(abs(state[key]) < 1e-7 for key in
                      ('body', 'left_ring', 'right_ring', 'left_spring', 'right_spring'))
        if aligned:
            try:
                measured = contact(graph)
            except ValueError as problem:
                raise ValueError(f'{time=:.6f}, {state=}: {problem}') from problem
            gaps.append(measured['gap'])
            evaluated = right_spring.evaluated_get(graph)
            seat = evaluated.matrix_world @ Vector((.68,0,0))
            require_range('Fixed outer spring seat', seat.x, .67999, .68001)
            audited += 1
        if state['body'] > .01 and state['cassette'] < state['body'] + 3.14:
            raise ValueError('The cassette crosses the extraction path')
    return dict(status='PASS', half_frame_samples=2*timeline['frames'],
                assembled_ratchet_contact_samples=audited, measured_axial_range=[min(gaps),max(gaps)],
                measured_carrier_bore_radii=carrier_bore,
                checks=['DT350 36-tooth geometry and angular pitch', 'Carrier coupling and coaxiality',
                        'Ray intersections on the two active contact radii',
                        'Fixed outer seat while the traveling spring compresses',
                        'Evaluated carrier bore clears the guide tabs and the wide spring end',
                        'Wheel direction and cassette extraction envelope'],
                coverage_gaps=['Teaching geometry and simplified spring seat; no calibrated dimensions',
                               'No general mesh collision certification on exploded paths',
                               'Full-motion audience perception UNKNOWN'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--tier', choices=('preview','final','samples','validate'), required=True)
    parser.add_argument('--width', type=int, required=True)
    parser.add_argument('--samples', type=int, required=True)
    parser.add_argument('--frames', type=int, nargs='+')
    parser.add_argument('--range', type=int, nargs=2, metavar=('START', 'END'))
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    timeline = json.loads((args.directory/'visual-timeline.json').read_text())
    scene, pose, _, right_spring = build(timeline)
    if args.tier in ('preview', 'validate'):
        results = evaluate(timeline, scene, pose, right_spring)
        (args.directory/'mechanical-evaluated.json').write_text(json.dumps(results, indent=2)+'\n')
    if args.tier == 'validate':
        return
    scene.render.resolution_x = args.width
    scene.render.resolution_y = args.width*9//16
    scene.render.resolution_percentage = 100
    scene.render.fps = timeline['fps']
    scene.eevee.taa_render_samples = args.samples
    scene.eevee.shadow_ray_count = 2
    scene.render.image_settings.quality = 95 if args.tier == 'final' else 89
    directory = args.directory/args.tier
    directory.mkdir(exist_ok=True)
    selected = args.frames or (range(*args.range) if args.range else range(timeline['frames']))
    if any(not 0 <= frame < timeline['frames'] for frame in selected):
        raise ValueError('Selected frames fall outside the timeline')
    for frame in selected:
        path = directory/f'{frame:05}.jpg'
        if path.is_file():
            continue
        scene.frame_set(frame+1)
        pose(frame/timeline['fps'])
        scene.render.filepath = str(directory/'in-progress.jpg')
        bpy.ops.render.render(write_still=True)
        (directory/'in-progress.jpg').replace(path)


if __name__ == '__main__':
    main()
