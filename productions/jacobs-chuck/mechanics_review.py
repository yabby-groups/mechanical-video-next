"""Check the evaluated jaw contact, guide slope and split-nut thread phase."""
from math import atan2, cos, pi, sin, tau

from mathutils import Vector

from episode_mechanics import relative_matrix, require_range, surface_hit

# Illustrative geometry calibrated for the film; the 6A-33 measurements are not asserted.
GUIDE_SLOPE = .465
NOMINAL_LEAD = .44
INITIAL_TIP_RADIUS = .761


def chuck(scene, graph):
    spindle = scene.objects['Fixed spindle axis']
    sleeve = scene.objects['Sleeve and bevel ring']
    nut = scene.objects['Split nut angular datum']
    jaw_objects = [scene.objects[f'Jaw {i}'] for i in (1, 2, 3)]
    teeth = [scene.objects[f'Jaw {i} steel and threads'] for i in (1, 2, 3)]
    inner_thread = scene.objects['Split nut helical flanks']
    section = scene.objects['Fixed sectional window']
    shanks = [scene.objects['Larger drill'], scene.objects['Smaller drill']]
    key = scene.objects.get('Key shaft')

    # Check the modeled seating surfaces and derive the tooth phase from mesh vertices.
    phases = []
    for jaw in teeth:
        roots = sorted(v.co.z for v in jaw.data.vertices
                       if abs(v.co.y) < .001 and -.87 < v.co.z < -.26
                       and abs(v.co.x + GUIDE_SLOPE*v.co.z - 1.526) < .0015)
        if not roots:
            raise ValueError('Jaw mesh contains no sampled thread-root face')
        phases.append(roots[-1])
    for left, right in zip(phases, phases[1:] + phases[:1]):
        shifted = (right - left) % NOMINAL_LEAD
        require_range('Adjacent jaw tooth roots advance by one third of the helix', shifted, .119, .174)

    unit_axes = [Vector((cos(a), sin(a), 0)) for a in (0, -tau/3, tau/3)]
    for obj, unit in zip(jaw_objects, unit_axes):
        transform = relative_matrix(obj, spindle, graph)
        require_range('Jaw separated by 120 degrees', (transform.to_3x3().col[0] - unit).length, 0., .0001)

    def sample(depsgraph):
        phase_angle = nut.evaluated_get(depsgraph).rotation_euler.z
        sleeve_angle = sleeve.evaluated_get(depsgraph).rotation_euler.z
        require_range('Sleeve and captive nut have common rotation', phase_angle-sleeve_angle, -.0001, .0001)
        if key:
            ratio_error = key.evaluated_get(depsgraph).rotation_euler.z - 3*phase_angle
            require_range('Key and sleeve have matching tooth rates', ratio_error, -.0002, .0002)
        advance = phase_angle * NOMINAL_LEAD / tau
        section_pose = relative_matrix(section, spindle, depsgraph).translation.z
        separation = -section_pose*.57/2.35
        spindle_world = spindle.evaluated_get(depsgraph).matrix_world
        contacts = []
        for solid, carrier, axis in zip(teeth, jaw_objects, unit_axes):
            point = relative_matrix(carrier, spindle, depsgraph).translation
            require_range('Axial travel matches helix lead', point.z-advance, -.0001, .0001)
            require_range('Travel follows inclined guide', point.dot(axis)+GUIDE_SLOPE*point.z-separation,
                          -.0001, .0001)
            # Inspect the actual guide-aligned gripping face, future cylinder contact normal.
            ray_origin = spindle_world @ Vector((0, 0, 1.52+point.z))
            ray_axis = spindle_world.to_3x3() @ axis
            contact = spindle_world.inverted() @ surface_hit(solid, depsgraph, ray_origin, ray_axis)
            contacts.append(contact.dot(axis))
        require_range('Equal cylindrical grip radii', max(contacts)-min(contacts), 0., .0002)
        require_range('Gripping surface distance along guide',
                      contacts[0]-INITIAL_TIP_RADIUS+GUIDE_SLOPE*advance-separation, -.006, .006)

        # The open drawing state moves the sectional nut backwards for inspection.
        # While assembled, ray sample the metal at the same height on both parts.
        flank_gap = 0.
        if abs(section_pose) < .0002:
            forward = spindle_world.to_3x3() @ unit_axes[0]
            for z in (-.36, -.15, .04, .26, .42):
                origin = spindle_world @ Vector((3., 0., z))
                jaw_hit = spindle_world.inverted() @ surface_hit(teeth[0], depsgraph, origin, -forward)
                origin_inside_nut = spindle_world @ Vector((.89,0.,z))
                nut_hit = spindle_world.inverted() @ surface_hit(
                    inner_thread, depsgraph, origin_inside_nut, forward)
                gap = nut_hit.x-jaw_hit.x
                require_range('Generated nut and jaw tooth working-surface gap', gap, -.022, .026)
                flank_gap = max(flank_gap, abs(gap))
        open_gap = .3
        for shank in shanks:
            if shank.hide_render:
                continue
            shank_pose = relative_matrix(shank, spindle, depsgraph)
            require_range('Drill shank is coaxial', shank_pose.translation.xy.length, 0., .0001)
            if shank_pose.translation.z < .29:
                shank_mesh = next(obj for obj in shank.children if obj.name.startswith('Parallel drill shank'))
                shank_radius = max(v.co.xy.length for v in shank_mesh.data.vertices)
                open_gap = contacts[0]-shank_radius
                require_range('Jaw closes to the cylinder without passing through', open_gap, -.006, .433)
        return {'advance': advance, 'tip_radius': contacts[0], 'shank_gap': open_gap,
                'thread_gap': flank_gap, 'separation': separation}

    return sample


RELATIONS = {'chuck': chuck}
