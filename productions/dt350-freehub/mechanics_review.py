"""Independently inspect the two evaluated ratchet faces and carrier motion.

The dimensions below describe the authored explanatory model. The manufacturer
confirms the 36-tooth system, but does not give these model dimensions.
"""

from math import atan2, cos, hypot, sin, tau

from episode_mechanics import relative_matrix, require_range, surface_hit


def ratchet(scene, graph):
    shell = scene.objects['Hub shell reference']
    freehub = scene.objects['Freehub body reference']
    left = scene.objects['Hub-side ratchet']
    right = scene.objects['Freehub-side ratchet']
    pitch = tau / 36

    for obj in (left, right):
        mesh = obj.evaluated_get(graph).data
        rows_per_tooth = len(mesh.vertices) // (36 * 4)
        if rows_per_tooth < 2 or len(mesh.vertices) != 36 * rows_per_tooth * 4:
            raise ValueError('The ratchet mesh must contain 36 complete teeth')
        for tooth in range(36):
            low = mesh.vertices[tooth * rows_per_tooth * 4].co
            high = mesh.vertices[(tooth * rows_per_tooth + rows_per_tooth - 1) * 4].co
            require_range('Inner tooth radius', hypot(low.y, low.z), .629, .631)
            require_range('Tooth rise', high.x - low.x, .1149, .1151)
            a = atan2(low.z, low.y)
            b = atan2(high.z, high.y)
            require_range('Tooth angular pitch', (b - a) % tau, pitch - .0001, pitch + .0001)

    def sample(graph):
        left_relative = relative_matrix(left, shell, graph)
        right_relative = relative_matrix(right, freehub, graph)
        for name, transform in (('shell ratchet', left_relative), ('freehub ratchet', right_relative)):
            axis = transform.to_3x3()
            for row in range(3):
                for column in range(3):
                    expected = float(row == column)
                    require_range(name + ' carrier rotation', axis[row][column] - expected, -.0001, .0001)
            require_range(name + ' radial offset', hypot(transform.translation.y, transform.translation.z), 0, .0001)

        shell_matrix = shell.evaluated_get(graph).matrix_world
        free_matrix = freehub.evaluated_get(graph).matrix_world
        shell_angle = atan2(shell_matrix[2][1], shell_matrix[1][1])
        free_angle = atan2(free_matrix[2][1], free_matrix[1][1])
        phase = ((free_angle - shell_angle) / pitch) % 1
        axial_travel = right_relative.translation.x
        # Blender's single-precision matrices can wrap exact mesh alignment
        # to nearly one tooth. Preserve real near-crest samples by checking
        # the independently evaluated axial pose before resolving the wrap.
        if min(phase, 1-phase) < .0001 and abs(axial_travel) < .001:
            phase = 0.0

        # Rays intersect the actual evaluated surfaces at both radii. Sampling
        # on either side of the tooth discontinuity covers the engaged ramp
        # and the clearance behind the next tooth throughout the cycle.
        fractions = (phase / 2, (phase + 1) / 2) if phase > 1e-6 else (.25, .75)
        gaps = []
        for fraction in fractions:
            angle = shell_angle + fraction * pitch
            for radius in (.70, .96):
                y, z = radius * cos(angle), radius * sin(angle)
                left_hit = surface_hit(left, graph, (.5, y, z), (-1, 0, 0))
                right_hit = surface_hit(right, graph, (-.5, y, z), (1, 0, 0))
                gaps.append(right_hit.x - left_hit.x)
        # Polygonal ramps approximate curved angular surfaces. The permitted
        # residual is under 1% of the model's .115-unit tooth height.
        require_range(f'Ratchet face contact within mesh tolerance ({phase=}, {axial_travel=}, {gaps=})', min(gaps), -.001, .001)
        require_range('Maximum face clearance', max(gaps), -.001, .116)
        require_range('Freehub ratchet axial travel', axial_travel, -.0001, .1151)
        return {'gap': axial_travel, 'phase': phase}

    return sample


RELATIONS = {'ratchet': ratchet}
