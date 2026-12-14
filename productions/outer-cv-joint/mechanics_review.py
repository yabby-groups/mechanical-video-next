"""Evaluate the motion claims shown by the CV and cardan teaching models.

These checks cover axis and ball-center kinematics. They do not establish
realistic race geometry, contact stresses, lubrication, or manufactured fit.
"""
import math
from mathutils import Vector
from episode_mechanics import require_range


def cv(scene, graph):
    input_spin = scene.objects["Input rotation"]
    output_spin = scene.objects["Output rotation"]
    output_axis = scene.objects["Output axis"]
    plane = scene.objects["Ball bisector plane"]
    balls = [scene.objects["Ball %d" % i] for i in range(1, 7)]
    inner = scene.objects["Inner race spherical envelope"]
    cup = scene.objects["Sectioned outer cup"]
    inner_radius = max(v.co.length for v in inner.data.vertices)
    ball_radius = max(v.co.length for v in balls[0].data.vertices)
    cup_radius = min(v.co.length for v in cup.data.vertices)
    require_range("Spherical inner envelope", inner_radius, .5599, .5601)
    require_range("Spherical outer envelope", cup_radius, .9399, .9401)
    require_range("Ball envelope radius", ball_radius, .1899, .1901)

    def sample(graph):
        input_angle = input_spin.evaluated_get(graph).rotation_euler.x
        output_angle = output_spin.evaluated_get(graph).rotation_euler.x
        bend = output_axis.evaluated_get(graph).rotation_euler.z
        half = plane.evaluated_get(graph).rotation_euler.z
        require_range("Equal shaft phase", abs(input_angle-output_angle), 0, 1e-5)
        require_range("Bisector orientation", abs(2*half-bend), 0, 1e-5)
        inverse = plane.evaluated_get(graph).matrix_world.inverted()
        for ball in balls:
            position = inverse @ ball.evaluated_get(graph).matrix_world.translation
            require_range("Ball center in bisector plane", abs(position.x), 0, 1e-5)
            require_range("Ball center orbit", math.hypot(position.y,position.z), .7499, .7501)
            require_range("Ideal inner tangent", abs(position.length-inner_radius-ball_radius), 0, 1e-4)
            require_range("Ideal outer tangent", abs(cup_radius-position.length-ball_radius), 0, 1e-4)
        return {"bend": bend, "input": input_angle, "output": output_angle}

    return sample


def cross(scene, graph):
    inp = scene.objects["Cardan input spin"]
    out = scene.objects["Cardan output spin"]
    cross_obj = scene.objects["Cross trunnions"]
    axis = scene.objects["Cardan output axis"]

    def sample(graph):
        a = inp.evaluated_get(graph).rotation_euler.x
        b = out.evaluated_get(graph).rotation_euler.x
        beta = axis.evaluated_get(graph).rotation_euler.z
        u = cross_obj.evaluated_get(graph).matrix_world.to_3x3() @ Vector((0,1,0))
        v = cross_obj.evaluated_get(graph).matrix_world.to_3x3() @ Vector((0,0,1))
        output_direction = Vector((math.cos(beta),math.sin(beta),0))
        require_range("Input trunnion perpendicular to input axis", abs(u.x), 0, 1e-5)
        require_range("Output trunnion perpendicular to output axis", abs(v.dot(output_direction)), 0, 1e-5)
        require_range("Cross trunnions perpendicular", abs(u.dot(v)), 0, 1e-5)
        expected = math.atan2(math.sin(a), math.cos(beta)*math.cos(a))
        phase_error = math.atan2(math.sin(b-expected), math.cos(b-expected))
        require_range("Cardan phase relation", abs(phase_error), 0, 1e-5)
        return {"input": a, "output": b, "bend": beta}

    return sample


def compare(scene, graph):
    cv_input = scene.objects["Input rotation"]
    cv_output_axis = scene.objects["Output axis"]
    cardan_input = scene.objects["Cardan input spin"]
    cardan_output_axis = scene.objects["Cardan output axis"]

    def sample(graph):
        cv_phase = cv_input.evaluated_get(graph).rotation_euler.x
        cardan_phase = cardan_input.evaluated_get(graph).rotation_euler.x
        cv_bend = cv_output_axis.evaluated_get(graph).rotation_euler.z
        cardan_bend = cardan_output_axis.evaluated_get(graph).rotation_euler.z
        require_range("Matched input phases", abs(cv_phase-cardan_phase), 0, 1e-5)
        require_range("Matched shaft bends", abs(cv_bend-cardan_bend), 0, 1e-5)
        return {"cv_input": cv_phase, "cardan_input": cardan_phase,
                "cv_bend": cv_bend, "cardan_bend": cardan_bend}

    return sample


RELATIONS = {"cv": cv, "cross": cross, "compare": compare}
