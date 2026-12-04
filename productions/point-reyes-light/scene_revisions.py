"""Local visual revisions from the encoded phone-size workprint."""
from math import ceil
from pathlib import Path
import runpy

import bpy

HERE=Path(__file__).resolve().parent
base=runpy.run_path(str(HERE/'scene.py'))
group,block,camera,bead,line,lighthouse,lens_panel=(
    base[key] for key in ('group','block','camera','bead','line','lighthouse','lens_panel'))


def build(index,spec):
    scene, pose=base['build'](index,spec)
    camera_obj=scene.camera
    if spec['id']=='coast':
        source=scene.objects['Observer aboard the ship']
        source.scale=(1.10,1.10,1.10)

        def revised(t):
            pose(t)
            camera(camera_obj,(.04,.17,1.88),(4,-8,6.4),12.50)
        return scene,revised

    m={key:bpy.data.materials[key] for key in ('white','iron','deep sea','shore',
                                                'flame','glass','brass','beam')}
    if spec['id']=='steps':
        source=scene.objects['Convex profile sliced into rings']
        solid=group('Intact parent lens',source.location.copy())
        solid.rotation_euler=source.rotation_euler.copy()
        plain=lens_panel(m,solid)
        original_parts=[obj for obj in source.children if obj.name.startswith('Annular')]
        gate=spec['speech'][1]
        for x in (-2.48,2.38):
            block('Equal-diameter comparison foot',(x,0,-.19),(2.67,.76,.16),m['iron'],edge=.012)

        def revised(t):
            pose(t)
            plain.hide_render=t>=gate
            for ring in original_parts:
                ring.hide_render=t<gate
            if t>=gate+4.30:
                camera(camera_obj,(0,0,1.28),(4.7,-3.1,2.0),8.55)
        return scene,revised

    origin=13.5
    base_tower=lighthouse(m)
    base_tower.location=(origin-1.04,.5,.33)
    base_tower.scale=(.73,.73,.73)
    block('Final landfall under the tower',(origin-.85,.72,.11),(3.05,2.2,.45),m['shore'],edge=.18)
    block('Ocean beyond the delivery',(origin,1.2,-.26),(18,15,.24),m['deep sea'],edge=.04)
    edge=bpy.data.lights.new('Arrival key','AREA')
    edge.energy=210
    edge.shape='DISK'
    edge.size=5.
    lamp=bpy.data.objects.new('Arrival key',edge)
    scene.collection.objects.link(lamp)
    lamp.location=(14.8,-3.5,8.)
    cue=spec['speech'][1]+5.5
    flare=bead('Oil lamp ignition at landfall',(origin-1.04,.47,2.23),.114,m['flame'])
    beam=line('First light at the cape',[(origin-1.04,.45,2.17),(origin+3.,-.15,.56)],m['beam'],.028)

    def revised(t):
        pose(t)
        flare.hide_render=beam.hide_render=t<cue+.8
        if t>=cue:
            camera(camera_obj,(origin-.45,0,1.22),(3.3,-7.8,5.5),6.45)
    return scene,revised


def identical_source(frame,spec):
    cues=spec['speech']
    if spec['id']=='coast':
        return frame%150
    if spec['id']=='steps':
        if frame<ceil((cues[1]-.57)*30):
            return 0
        return min(frame,ceil((cues[1]+4.35)*30))
    if spec['id']=='voyage' and frame>=ceil((cues[1]+5.45)*30):
        return min(frame,ceil((cues[1]+6.34)*30))
    return base['identical_source'](frame,spec)


if __name__=='__main__':
    main=base['main']
    main.__globals__.update(build=build,identical_source=identical_source)
    if 'check_mechanics' in globals():
        main.__globals__['check_mechanics']=check_mechanics
    main()
