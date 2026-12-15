"""Blender-native photography and look development for source-bound assemblies."""

import bpy
from mathutils import Vector


def render_settings(scene, engine, width, height, samples):
    scene.render.engine = engine
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'JPEG'
    scene.render.image_settings.quality = 94
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.exposure = 0
    scene.view_settings.look = 'AgX - Medium High Contrast'
    if engine == 'CYCLES':
        scene.cycles.samples = samples
        scene.cycles.use_denoising = True
    elif engine == 'BLENDER_EEVEE':
        scene.eevee.taa_render_samples = samples
    scene.render.film_transparent = False


def studio_world(scene, color, strength):
    world = bpy.data.worlds.new('Cinematic ambient')
    world.use_nodes = True
    background = world.node_tree.nodes.get('Background')
    background.inputs['Color'].default_value = (*color, 1)
    background.inputs['Strength'].default_value = strength
    scene.world = world


def surface(name, color, metallic, roughness, *, grain=None, grain_colors=None,
            bump=0, anisotropy=0):
    material = bpy.data.materials.new(name)
    material.diffuse_color = (*color, 1)
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = (*color, 1)
    shader.inputs['Metallic'].default_value = metallic
    shader.inputs['Roughness'].default_value = roughness
    anisotropic = shader.inputs.get('Anisotropic IOR Level') or shader.inputs.get('Anisotropic')
    if anisotropic is not None:
        anisotropic.default_value = anisotropy
    if grain is None:
        return material
    coord = nodes.new('ShaderNodeTexCoord')
    scale = nodes.new('ShaderNodeVectorMath')
    scale.operation = 'MULTIPLY'
    scale.inputs[1].default_value = grain
    links.new(coord.outputs['Object'], scale.inputs[0])
    noise = nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 1
    noise.inputs['Detail'].default_value = 2
    links.new(scale.outputs['Vector'], noise.inputs['Vector'])
    if grain_colors:
        ramp = nodes.new('ShaderNodeValToRGB')
        for stop, value in zip(ramp.color_ramp.elements, grain_colors):
            stop.color = (*value, 1)
        links.new(noise.outputs['Fac'], ramp.inputs[0])
        links.new(ramp.outputs['Color'], shader.inputs['Base Color'])
    variation = nodes.new('ShaderNodeMapRange')
    variation.inputs['To Min'].default_value = max(.03, roughness - .10)
    variation.inputs['To Max'].default_value = min(1, roughness + .12)
    links.new(noise.outputs['Fac'], variation.inputs['Value'])
    links.new(variation.outputs['Result'], shader.inputs['Roughness'])
    if bump:
        relief = nodes.new('ShaderNodeBump')
        relief.inputs['Strength'].default_value = .24
        relief.inputs['Distance'].default_value = bump
        links.new(noise.outputs['Fac'], relief.inputs['Height'])
        links.new(relief.outputs[0], shader.inputs['Normal'])
    return material


def assign(obj, material):
    obj.data.materials.clear()
    obj.data.materials.append(material)


def area(scene, name, position, target, power, size, color=(1, 1, 1)):
    lamp = bpy.data.lights.new(name, 'AREA')
    lamp.shape = 'RECTANGLE'
    lamp.size, lamp.size_y = size
    lamp.energy, lamp.color = power, color
    obj = bpy.data.objects.new(name, lamp)
    scene.collection.objects.link(obj)
    obj.location = position
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat('-Z', 'Y').to_euler()
    return obj


def camera(scene, name, poses, *, lens=50, ortho=None, aperture=None):
    """Fixed-lens dolly, or orthographic inspection, with a keyed tracking target."""
    data = bpy.data.cameras.new(name)
    camera = bpy.data.objects.new(name, data)
    target = bpy.data.objects.new(name + ' focus', None)
    for obj in (camera, target):
        scene.collection.objects.link(obj)
    data.lens = lens
    if ortho is not None:
        data.type, data.ortho_scale = 'ORTHO', ortho
    track = camera.constraints.new('TRACK_TO')
    track.target, track.track_axis, track.up_axis = target, 'TRACK_NEGATIVE_Z', 'UP_Y'
    if aperture is not None:
        data.dof.use_dof = True
        data.dof.focus_object = target
        data.dof.aperture_fstop = aperture
    for frame, position, focus in poses:
        camera.location, target.location = position, focus
        camera.keyframe_insert('location', frame=frame)
        target.keyframe_insert('location', frame=frame)
    scene.timeline_markers.new(name, frame=poses[0][0]).camera = camera
    return camera


def apply_shot_lighting(scene, objects, frames, options):
    """Apply lamps to a normal Blueprint shot in assembly-relative coordinates."""
    from mathutils import Vector

    dimensions = scene.render
    engine = options.get('engine', 'BLENDER_EEVEE')
    if engine not in {'BLENDER_EEVEE', 'CYCLES'}:
        raise ValueError('Cinematic shots support EEVEE or Cycles')
    samples = options.get('render_samples', 16)
    if type(samples) is not int or not 1 <= samples <= 512:
        raise ValueError('Cinematic render_samples must be an integer from 1 to 512')
    render_settings(scene, engine, dimensions.resolution_x, dimensions.resolution_y, samples)
    dimensions.image_settings.file_format = 'PNG'
    studio_world(scene, options.get('world_color', (.20, .25, .31)), options.get('world_strength', .38))
    points = []
    for frame in frames:
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        points.extend(obj.matrix_world @ Vector(vertex) for obj in objects for vertex in obj.bound_box)
    low = Vector(tuple(min(p[axis] for p in points) for axis in range(3)))
    high = Vector(tuple(max(p[axis] for p in points) for axis in range(3)))
    center, scale = (low + high) / 2, max(high - low) / 4
    stage = options.get('product_stage')
    if stage:
        from product_stage import product_stage
        if 'lights' in options:
            raise ValueError('A product stage already defines its lighting rig')
        product_stage(scene, stage, center, scale,
                      floor=low.z - .02 * scale if options.get('stage_floor') else None)
        lights = None
    else:
        default = {
            'key': {'position': [-4, -6, 6], 'power': 2350, 'size': [6, 4], 'color': [1, .88, .76]},
            'fill': {'position': [0, -6, -.8], 'power': 620, 'size': [5, 4], 'color': [.73, .85, 1]},
            'rim': {'position': [5, 1.3, 4], 'power': 1700, 'size': [2.5, 5], 'color': [.58, .77, 1]},
        }
        lights = options.get('lights', default)
        if not isinstance(lights, dict) or not lights:
            raise ValueError('Cinematic lamps must be a named mapping')
        for name, spec in lights.items():
            power = spec['power'] * scale ** 2 * options.get(name + '_strength', 1)
            position = center + Vector(spec['position']) * scale
            target = center + Vector(spec.get('target', [0, 0, 0])) * scale
            area(scene, name, position, target, power, [size * scale for size in spec['size']], spec['color'])
    if options.get('preserve_materials') is not True:
        for obj in objects:
            spec = options.get('material_overrides', {}).get(obj.name)
            if spec:
                assign(obj, surface(obj.name, tuple(spec['color']), spec.get('metallic', 0),
                                    spec.get('roughness', .35), grain=spec.get('grain'),
                                    bump=spec.get('bump', 0), anisotropy=spec.get('anisotropy', 0)))
    return {'profile': 'cinematic-native-v1', 'engine': engine, 'render_samples': samples,
            'assembly_scale': scale, 'lights': lights, 'product_stage': stage, 'lighting_options': options}


# Principled defaults for known or explicitly illustrative material families.
# Values are (linear RGB, metallic, roughness, IOR, transmission, coat).
FINISHES = {
    'steel': ((.45, .48, .51), 1, .31, 1.5, 0, 0),
    'polished_steel': ((.60, .64, .67), 1, .15, 1.5, 0, 0),
    'brushed_stainless': ((.50, .54, .58), 1, .29, 1.5, 0, 0),
    'chrome': ((.55, .57, .60), 1, .11, 1.5, 0, 0),
    'cast_iron': ((.14, .15, .16), 1, .53, 1.5, 0, 0),
    'aluminium': ((.61, .65, .69), 1, .32, 1.5, 0, 0),
    'anodized_aluminium': ((.19, .21, .23), 1, .37, 1.5, 0, .18),
    'brass': ((.65, .41, .16), 1, .30, 1.5, 0, 0),
    'copper': ((.76, .30, .16), 1, .28, 1.5, 0, 0),
    'zinc': ((.44, .48, .52), 1, .42, 1.5, 0, 0),
    'coated_metal': ((.19, .21, .23), 0, .36, 1.5, 0, .26),
    'abs': ((.08, .09, .10), 0, .36, 1.54, 0, 0),
    'pp': ((.32, .35, .37), 0, .43, 1.49, 0, 0),
    'pom': ((.11, .12, .13), 0, .32, 1.48, 0, 0),
    'nylon': ((.57, .53, .43), 0, .45, 1.53, 0, 0),
    'clear_plastic': ((.97, .98, 1), 0, .14, 1.49, 1, 0),
    'hard_rubber': ((.047, .045, .042), 0, .48, 1.52, 0, 0),
    'flexible_rubber': ((.028, .026, .024), 0, .61, 1.47, 0, 0),
    'silicone': ((.53, .53, .51), 0, .51, 1.41, 0, 0),
    'ceramic': ((.78, .76, .70), 0, .28, 1.50, 0, .36),
    'glass': ((.98, .99, 1), 0, .06, 1.52, 1, 0),
    'wood': ((.46, .27, .13), 0, .46, 1.47, 0, 0),
    'paper': ((.77, .75, .67), 0, .77, 1.46, 0, 0),
    'lacquer': ((.30, .048, .037), 0, .25, 1.50, 0, .40),
}

QUALITY_SAMPLES = {'draft': 6, 'standard': 32, 'premium': 64, 'hero': 128}


def episode_quality(scene, quality):
    """Keep the authored engine and apply its production settings."""
    engine = scene.render.engine
    samples = QUALITY_SAMPLES.get(quality)
    if engine == 'BLENDER_WORKBENCH' and quality in {'draft', 'technical'}:
        samples = None
    elif samples is not None and engine in {'BLENDER_EEVEE', 'CYCLES'}:
        if engine == 'BLENDER_EEVEE':
            scene.eevee.taa_render_samples = samples
        else:
            scene.cycles.samples = samples
            scene.cycles.use_denoising = True
        scene.view_settings.view_transform = 'AgX'
    else:
        raise ValueError(f'{engine} cannot render the {quality} tier. Use EEVEE or Cycles for lit production, '
                         'or explicitly choose the technical tier for Workbench.')
    scene.render.image_settings.quality = 97 if quality != 'draft' else 91
    return {'engine': engine, 'quality': quality, 'samples': samples,
            'image_quality': scene.render.image_settings.quality,
            'view_transform': scene.view_settings.view_transform}


def finish(name, family, *, color=None, roughness=None, grain_mm=None,
           bump_mm=0, mm_per_unit=1000, anisotropy=0, illustrative=False):
    """Create an explicitly chosen finish. Grain spacing is along local X/Y/Z."""
    base, metallic, default_roughness, ior, transmission, coat = FINISHES[family]
    if mm_per_unit <= 0 or bump_mm < 0 or (grain_mm is not None and (
            len(grain_mm) != 3 or any(value <= 0 for value in grain_mm))):
        raise ValueError('Material grain and bump must use valid physical dimensions')
    mat = surface(name, base if color is None else color, metallic,
                  default_roughness if roughness is None else roughness,
                  grain=None if grain_mm is None else tuple(mm_per_unit / value for value in grain_mm),
                  bump=bump_mm / mm_per_unit, anisotropy=anisotropy)
    shader = mat.node_tree.nodes['Principled BSDF']
    for name, value in {'IOR': ior, 'Transmission Weight': transmission, 'Coat Weight': coat}.items():
        shader.inputs[name].default_value = value
    if transmission:
        mat.use_raytrace_refraction = True
    mat['material_family'] = family
    mat['illustrative'] = illustrative
    return mat


def presentation_surface(obj, material, *, slot=0):
    """Override a local slot and return a function that restores its original binding."""
    binding = obj.material_slots[slot]
    original_link, original_material = binding.link, binding.material
    binding.link = 'OBJECT'
    binding.material = material

    def restore():
        binding.material = original_material
        binding.link = original_link

    return restore


def render_bevel(obj, width, *, segments=3):
    """Catch light on a visible edge while leaving evaluated mechanical geometry alone."""
    if obj.type != 'MESH' or width <= 0 or segments < 1:
        raise ValueError('Render bevel needs a mesh, positive width and segments')
    modifier = obj.modifiers.new('Presentation edge radius', 'BEVEL')
    modifier.show_viewport = False
    modifier.width, modifier.segments = width, segments
    modifier.limit_method = 'ANGLE'
    return modifier
