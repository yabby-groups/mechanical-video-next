"""Original belt take-up demonstration. The accessory drive is stationary."""
import argparse
import json
from math import cos, pi, sin, tau
from pathlib import Path
import runpy
import sys

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'blender'))
from cinematic import area, finish, studio_world
from observation_path import observation_path

geo = runpy.run_path(str(HERE.parent / 'quarter-turn-faucet' / 'scene.py'))
block, cylinder, ease, group, ring, surface = (
    geo[name] for name in ('block', 'cylinder', 'ease', 'group', 'ring', 'surface'))


def build():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
    scene.render.image_settings.file_format = 'JPEG'
    scene.render.fps = 30
    studio_world(scene, (.26,.25,.21), .60)
    area(scene,'Large workshop reflection',(-4,-4,7),(0,0,0),1450,(8,5),(1,.89,.72))
    area(scene,'Edge reflection',(4,3,6),(0,0,0),1550,(6,4),(.76,.88,1))
    steel = finish('Machined pulley edges','steel',color=(.39,.43,.46),roughness=.28)
    cast = finish('Cast arm','aluminium',color=(.42,.43,.41),roughness=.48)
    rubber = finish('Belt back','hard_rubber',color=(.031,.027,.021))
    bench = finish('Warm work surface','coated_metal',color=(.24,.20,.156),roughness=.69)
    root = group('Bench datum')
    block('Display surface',(0,0,-.72),(120,120,.4),bench)
    pivot = cylinder('Fixed tensioner pivot', .78,.61,-.08,cast,root)
    pivot.location = (.18, 2.30, 0)
    cylinder('Axle cap',.27,.32,.30,steel,pivot,sides=6)
    arm = group('Tensioner arm',tuple(pivot.location),root)
    block('Raised rib of cast arm',(.82,0,.36),(1.78,.64,.43),cast,arm,edge=.18)
    roller = group('Free-running smooth roller',(1.65,0,.68),arm)
    cylinder('Smooth belt back support',.63,.49,.02,steel,roller,edge=.049)
    cylinder('Recessed hub cap',.36,.09,.27,cast,roller,edge=.03)
    cylinder('Flange fastener',.18,.10,.323,steel,roller,sides=6,edge=.025)
    for x in (-3.25,3.48):
        driven = group('Fixed accessory hub',(x,-.71,0),root)
        cylinder('Belt grooved pulley',1.02,.41,.65,cast,driven,edge=.04)
        for z in (.53,.61,.69,.77):
            ring('Shoulder groove',((.98,z-.025),(1.04,z-.012),(1.04,z+.012),(.98,z+.025)),
                 steel,driven,sides=60)
        cylinder('Cover plate',.43,.16,.90,steel,driven,sides=12,edge=.045)
    # Belt is a stationary local run. In this view the lower arc of the smooth
    # roller meets its back at the contact marker, with fixed ends outside frame.
    count = 48
    belt = surface('Short belt run', [(0,0,0)]*(4*(count+1)),
        [(4*i+j,4*i+(j+1)%4,4*(i+1)+(j+1)%4,4*(i+1)+j)
         for i in range(count) for j in range(4)], rubber,root)
    camera = bpy.data.objects.new('Observation camera',bpy.data.cameras.new('Bench optics'))
    scene.collection.objects.link(camera)
    scene.camera = camera
    view = observation_path(camera, (
        (0., (0,.65,.45),(.02,-.18,1),12.4,46,(.50,.55)),
        (4.7,(.29,1.57,.58),(.05,-.25,1),8.0,48,(.50,.55)),
        (7.0,(.29,1.57,.58),(.05,-.25,1),8.0,48,(.50,.55)),
        (11.6,lambda: roller.matrix_world.translation,(.07,-.25,1),6.8,47,(.54,.57)),
    ))

    def pose(t):
        loosen = ease(t,1.55,4.65)*(1-ease(t,6.7,9.15))
        angle = -1.63 + .89 * loosen
        arm.rotation_euler.z = angle
        x = .18 + 1.65*cos(angle)
        top = min(.31, 2.30 + 1.65*sin(angle) - .63)
        for i in range(count+1):
            u = i/count
            px = -3.25 + 6.73*u
            spread = (px+3.25)/(x+3.25) if px <= x else (3.48-px)/(3.48-x)
            local = .31 + (top-.31)*spread**2
            for j, (dy,z) in enumerate(((0,.46),(-.11,.46),(-.11,.83),(0,.83))):
                belt.data.vertices[4*i+j].co = (px,local+dy,z)
        belt.data.update()
        bpy.context.view_layer.update()
        view(t)

    def measure(graph):
        matrix = roller.evaluated_get(graph).matrix_world
        return {'arm_angle': arm.evaluated_get(graph).rotation_euler.z, 'roller_y': matrix.translation.y}

    return scene, pose, measure


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--timing', type=Path, required=True)
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--shot', type=int, required=True)
    parser.add_argument('--preview', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    count = json.loads(args.timing.read_text())[args.shot]
    scene, pose, measure = build()
    pose(0)
    if 'check_mechanics' in globals() and check_mechanics(scene, pose, count, measure, model=lambda _:None):
        return
    scene.render.resolution_percentage = 38 if args.preview else 100
    folder = args.directory / f'shot-{args.shot}'
    folder.mkdir(exist_ok=True)
    for i in range(0,count,5 if args.preview else 1):
        frame = folder / f'{i:05}.jpg'
        if not frame.exists():
            pose(i/30)
            scene.render.filepath = str(frame)
            bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
