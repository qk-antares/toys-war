import bpy
import bmesh
import math
import os
import sys
import json
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
TOWER = argv[argv.index('--tower') + 1] if '--tower' in argv else 'cannon'
TEST_ONLY = '--test' in argv

TOWER_SPECS = {
    'cannon':  {'w': 156, 'h': 216, 'ortho': 1.72, 'tz': 0.66},
    'beam':    {'w': 157, 'h': 190, 'ortho': 1.62, 'tz': 0.56},
    'antiAir': {'w': 181, 'h': 208, 'ortho': 1.84, 'tz': 0.54},
    'mortar':  {'w': 151, 'h': 172, 'ortho': 1.60, 'tz': 0.58},
    'scatter': {'w': 162, 'h': 176, 'ortho': 1.82, 'tz': 0.68},
}

spec = TOWER_SPECS[TOWER]
OUT_DIR = f'/working_dir/c_f447ba6573ca3da6/artifacts/file_generation/ttl=63d/intermediate/blender_{TOWER}'
os.makedirs(OUT_DIR, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 36 if not TEST_ONLY else 28
scene.cycles.use_denoising = False
scene.cycles.max_bounces = 6
scene.cycles.diffuse_bounces = 3
scene.cycles.glossy_bounces = 3
scene.cycles.transmission_bounces = 4
scene.cycles.transparent_max_bounces = 4
scene.render.film_transparent = True
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'

scene.render.resolution_x = spec['w'] * 2
scene.render.resolution_y = spec['h'] * 2
scene.render.resolution_percentage = 100

scene.view_settings.view_transform = 'Filmic'
scene.view_settings.look = 'Medium High Contrast'
scene.view_settings.exposure = 0.08

def make_mat(name, color, metallic=0.0, roughness=0.3, specular=0.5, clearcoat=0.0, emission=None, emission_strength=0.0, transmission=0.0, alpha=1.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (*color, 1.0)
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['Roughness'].default_value = roughness
    bsdf.inputs['Specular'].default_value = specular
    bsdf.inputs['Clearcoat'].default_value = clearcoat
    bsdf.inputs['Transmission'].default_value = transmission
    bsdf.inputs['Alpha'].default_value = alpha
    if emission is not None and emission_strength > 0:
        bsdf.inputs['Emission'].default_value = (*emission, 1.0)
        bsdf.inputs['Emission Strength'].default_value = emission_strength
    return mat

def set_smooth(obj):
    if obj.type == 'MESH':
        for p in obj.data.polygons:
            p.use_smooth = True

def add_cyl(name, r, h, loc, rot=(0,0,0), mat=None, segs=36, parent=None, bevel=0.0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=segs, radius=r, depth=h, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    if mat: obj.data.materials.append(mat)
    if bevel > 0:
        b = obj.modifiers.new('Bevel', 'BEVEL'); b.width = bevel; b.segments = 3
    set_smooth(obj)
    if parent: obj.parent = parent
    return obj

def add_cone(name, r1, r2, h, loc, rot=(0,0,0), mat=None, segs=36, parent=None, bevel=0.0):
    bpy.ops.mesh.primitive_cone_add(vertices=segs, radius1=r1, radius2=r2, depth=h, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    if mat: obj.data.materials.append(mat)
    if bevel > 0:
        b = obj.modifiers.new('Bevel', 'BEVEL'); b.width = bevel; b.segments = 3
    set_smooth(obj)
    if parent: obj.parent = parent
    return obj

def add_box(name, size_xyz, loc, rot=(0,0,0), mat=None, parent=None, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size_xyz
    bpy.ops.object.transform_apply(scale=True)
    if mat: obj.data.materials.append(mat)
    if bevel > 0:
        b = obj.modifiers.new('Bevel', 'BEVEL'); b.width = bevel; b.segments = 3
    set_smooth(obj)
    if parent: obj.parent = parent
    return obj

def add_sphere(name, r, loc, scale=(1,1,1), mat=None, segs=32, rings=20, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=rings, radius=r, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    if mat: obj.data.materials.append(mat)
    set_smooth(obj)
    if parent: obj.parent = parent
    return obj

def add_torus(name, r_maj, r_min, loc, rot=(0,0,0), mat=None, parent=None, maj_seg=36, min_seg=14):
    bpy.ops.mesh.primitive_torus_add(major_segments=maj_seg, minor_segments=min_seg, major_radius=r_maj, minor_radius=r_min, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    if mat: obj.data.materials.append(mat)
    set_smooth(obj)
    if parent: obj.parent = parent
    return obj

def make_gear(name, r_outer, r_inner, thickness, teeth=8, mat=None, loc=(0,0,0), rot=(0,0,0), parent=None, hole_ratio=0.35):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    steps = teeth * 4
    r_hole = r_inner * hole_ratio
    hf = thickness / 2.0
    of, ob, inf, inb = [], [], [], []
    for i in range(steps):
        ang = 2.0 * math.pi * i / steps
        rad = r_outer if (i % 4) in (1, 2) else r_inner
        x, y = rad * math.cos(ang), rad * math.sin(ang)
        xh, yh = r_hole * math.cos(ang), r_hole * math.sin(ang)
        of.append(bm.verts.new((x, y, hf))); ob.append(bm.verts.new((x, y, -hf)))
        inf.append(bm.verts.new((xh, yh, hf))); inb.append(bm.verts.new((xh, yh, -hf)))
    for i in range(steps):
        j = (i + 1) % steps
        bm.faces.new((of[i], of[j], inf[j], inf[i]))
        bm.faces.new((inb[i], inb[j], ob[j], ob[i]))
        bm.faces.new((ob[i], ob[j], of[j], of[i]))
        bm.faces.new((inf[i], inf[j], inb[j], inb[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh); bm.free()
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    obj.location = loc; obj.rotation_euler = rot
    if mat: obj.data.materials.append(mat)
    b = obj.modifiers.new('Bevel', 'BEVEL'); b.width = 0.01; b.segments = 2
    set_smooth(obj)
    if parent: obj.parent = parent
    return obj

# Warm, punchy 2009 Toy Attack material palette
M = {
    'silver':     make_mat('Silver',     (0.45, 0.49, 0.55), metallic=0.70, roughness=0.25, clearcoat=0.20),
    'silver_lt':  make_mat('SilverLt',   (0.64, 0.69, 0.75), metallic=0.60, roughness=0.20, clearcoat=0.35),
    'gunmetal':   make_mat('Gunmetal',   (0.16, 0.18, 0.22), metallic=0.62, roughness=0.30, clearcoat=0.18),
    'dark':       make_mat('Dark',       (0.06, 0.07, 0.09), metallic=0.30, roughness=0.42),
    'bore':       make_mat('Bore',       (0.015, 0.02, 0.025), metallic=0.1, roughness=0.85),
    'white':      make_mat('White',      (0.76, 0.79, 0.82), metallic=0.05, roughness=0.22, clearcoat=0.45),
    'red':        make_mat('Red',        (0.78, 0.03, 0.03), metallic=0.10, roughness=0.16, clearcoat=0.70),
    'red_coil':   make_mat('RedCoil',    (0.65, 0.025, 0.025), metallic=0.35, roughness=0.25, clearcoat=0.30),
    'yellow':     make_mat('Yellow',     (0.96, 0.56, 0.01), metallic=0.15, roughness=0.20, clearcoat=0.55),
    'orange':     make_mat('Orange',     (0.94, 0.40, 0.01), metallic=0.15, roughness=0.22, clearcoat=0.50),
    'blue_lens':  make_mat('BlueLens',   (0.06, 0.34, 0.74), metallic=0.12, roughness=0.10, clearcoat=0.85),
    'blue_ball':  make_mat('BlueBall',   (0.06, 0.32, 0.88), metallic=0.05, roughness=0.10, clearcoat=0.85),
    'cyan_glow':  make_mat('CyanGlow',   (0.08, 0.90, 0.96), metallic=0.0,  roughness=0.10, emission=(0.08, 0.90, 0.96), emission_strength=2.8),
    'yellow_glow':make_mat('YellowGlow', (0.98, 0.82, 0.04), metallic=0.0,  roughness=0.15, emission=(0.98, 0.80, 0.04), emission_strength=2.2),
    'red_glow':   make_mat('RedGlow',    (0.96, 0.12, 0.03), metallic=0.0,  roughness=0.15, emission=(0.96, 0.14, 0.03), emission_strength=2.6),
    'glass':      make_mat('Glass',      (0.92, 0.96, 1.00), metallic=0.0,  roughness=0.04, transmission=0.88, alpha=0.24),
}

def make_radial_stripes_mat(name, n_stripes=28):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree; nodes = nt.nodes; links = nt.links
    bsdf = nodes.get('Principled BSDF')
    bsdf.inputs['Roughness'].default_value = 0.22
    bsdf.inputs['Clearcoat'].default_value = 0.45
    tc = nodes.new('ShaderNodeTexCoord')
    sep = nodes.new('ShaderNodeSeparateXYZ')
    links.new(tc.outputs['Object'], sep.inputs['Vector'])
    atan2 = nodes.new('ShaderNodeMath'); atan2.operation = 'ARCTAN2'
    links.new(sep.outputs['Y'], atan2.inputs[0]); links.new(sep.outputs['X'], atan2.inputs[1])
    mul = nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = n_stripes / (2.0 * math.pi)
    links.new(atan2.outputs['Value'], mul.inputs[0])
    frac = nodes.new('ShaderNodeMath'); frac.operation = 'FRACT'
    links.new(mul.outputs['Value'], frac.inputs[0])
    ramp = nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.interpolation = 'CONSTANT'
    ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[0].color = (0.76, 0.025, 0.025, 1.0)
    ramp.color_ramp.elements[1].position = 0.5; ramp.color_ramp.elements[1].color = (0.84, 0.87, 0.90, 1.0)
    links.new(frac.outputs['Value'], ramp.inputs['Fac'])
    links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    return mat

def make_4face_diagonal_hazard_mat(name, freq=3.6):
    """Perfect 45-degree diagonal red/white stripes on ALL 4 vertical faces of a box!"""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree; nodes = nt.nodes; links = nt.links
    bsdf = nodes.get('Principled BSDF')
    bsdf.inputs['Roughness'].default_value = 0.20
    bsdf.inputs['Clearcoat'].default_value = 0.50

    tc = nodes.new('ShaderNodeTexCoord')
    sep = nodes.new('ShaderNodeSeparateXYZ')
    links.new(tc.outputs['Object'], sep.inputs['Vector'])

    # Using Object-space (X - Y) + Z gives diagonal stripes on both X and Y faces!
    # Wait: on X=const face, Y varies -> -Y + Z is 45 deg diagonal!
    # On Y=const face, X varies -> +X + Z is 45 deg diagonal!
    # Both faces have crisp 45 deg diagonal stripes!
    sub_xy = nodes.new('ShaderNodeMath'); sub_xy.operation = 'SUBTRACT'
    links.new(sep.outputs['X'], sub_xy.inputs[0]); links.new(sep.outputs['Y'], sub_xy.inputs[1])
    # Wait: X - Y is constant along X=Y; better: use (|X| - |Y|)? No, on X=+c, Y in [-c,c] -> sub_xy = c - Y (varies linearly!).
    # On Y=+c, X in [-c,c] -> sub_xy = X - c (varies linearly!).
    # On X=-c, Y in [-c,c] -> sub_xy = -c - Y (varies linearly!).
    # On Y=-c, X in [-c,c] -> sub_xy = X + c (varies linearly!).
    # So (X - Y) + 1.1*Z is ALWAYS 45-degree diagonal on ALL FOUR vertical faces!!
    mul_z = nodes.new('ShaderNodeMath'); mul_z.operation = 'MULTIPLY'; mul_z.inputs[1].default_value = 1.15
    links.new(sep.outputs['Z'], mul_z.inputs[0])
    add_z = nodes.new('ShaderNodeMath'); add_z.operation = 'ADD'
    links.new(sub_xy.outputs['Value'], add_z.inputs[0]); links.new(mul_z.outputs['Value'], add_z.inputs[1])

    mul = nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = freq
    links.new(add_z.outputs['Value'], mul.inputs[0])
    frac = nodes.new('ShaderNodeMath'); frac.operation = 'FRACT'
    links.new(mul.outputs['Value'], frac.inputs[0])

    ramp = nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.interpolation = 'CONSTANT'
    ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[0].color = (0.76, 0.025, 0.025, 1.0)
    ramp.color_ramp.elements[1].position = 0.5; ramp.color_ramp.elements[1].color = (0.85, 0.88, 0.91, 1.0)
    links.new(frac.outputs['Value'], ramp.inputs['Fac'])
    links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    return mat

base_root = bpy.data.objects.new('BaseRoot', None)
scene.collection.objects.link(base_root)

def build_cannon():
    add_cyl('BasePlate', 0.56, 0.08, (0, 0, 0.04), mat=M['silver'], segs=48, parent=base_root, bevel=0.018)
    add_cyl('Tank', 0.30, 0.48, (0, 0, 0.32), mat=M['white'], segs=40, parent=base_root)
    for idx_c, (zz, col) in enumerate([(0.34, (0.75,0.05,0.05)), (0.30, (0.08,0.62,0.12)), (0.26, (0.08,0.28,0.82))]):
        mc = make_mat(f'RGB_{idx_c}', col, roughness=0.25)
        add_torus(f'TankStripe_{idx_c}', 0.302, 0.010, (0, 0, zz), mat=mc, parent=base_root)

    for i, ang_d in enumerate([-90, 0, 90, 180]):
        a = math.radians(ang_d)
        fx, fy = 0.45 * math.cos(a), 0.45 * math.sin(a)
        add_box(f'FootPad_{i}', (0.19, 0.19, 0.05), (fx, fy, 0.09), rot=(0, 0, a), mat=M['gunmetal'], parent=base_root, bevel=0.01)
        for bx in (-0.065, 0.065):
            for by in (-0.065, 0.065):
                rx = fx + bx*math.cos(a) - by*math.sin(a)
                ry = fy + bx*math.sin(a) + by*math.cos(a)
                add_sphere(f'Bolt_{i}_{bx}_{by}', 0.018, (rx, ry, 0.12), mat=M['white'], segs=10, rings=8, parent=base_root)
        p0 = Vector((0.44*math.cos(a), 0.44*math.sin(a), 0.12))
        p1 = Vector((0.36*math.cos(a), 0.36*math.sin(a), 0.54))
        vec = p1 - p0
        rot_q = vec.to_track_quat('Z', 'Y').to_euler()
        add_cyl(f'StrutBot_{i}', 0.072, 0.09, p0 + vec*0.08, rot=rot_q, mat=M['gunmetal'], segs=20, parent=base_root)
        add_cyl(f'StrutTop_{i}', 0.072, 0.09, p1 - vec*0.08, rot=rot_q, mat=M['gunmetal'], segs=20, parent=base_root)
        add_cyl(f'CoilCore_{i}', 0.042, vec.length*0.82, (p0+p1)/2, rot=rot_q, mat=M['dark'], segs=16, parent=base_root)
        for k in range(9):
            t = 0.18 + 0.64 * (k / 8.0)
            add_torus(f'Coil_{i}_{k}', 0.058, 0.018, p0 + vec*t, rot=rot_q, mat=M['red_coil'], parent=base_root, maj_seg=20, min_seg=10)

    add_cyl('YellowRingBot', 0.46, 0.045, (0, 0, 0.54), mat=M['yellow'], segs=48, parent=base_root, bevel=0.01)
    add_cyl('YellowRingTop', 0.46, 0.045, (0, 0, 0.64), mat=M['yellow'], segs=48, parent=base_root, bevel=0.01)
    add_cyl('YellowCore', 0.39, 0.08, (0, 0, 0.59), mat=M['dark'], segs=36, parent=base_root)
    for k in range(12):
        a = 2.0 * math.pi * k / 12.0
        add_box(f'YellowLug_{k}', (0.06, 0.07, 0.08), (0.43*math.cos(a), 0.43*math.sin(a), 0.59), rot=(0, 0, a), mat=M['yellow'], parent=base_root)

    piv = bpy.data.objects.new('TurretPivot', None)
    piv.location = (0, 0, 0.65)
    scene.collection.objects.link(piv)

    dome = add_sphere('CannonDome', 0.42, (0, 0, 0.03), scale=(1.04, 1.04, 0.84), mat=M['silver_lt'], segs=48, rings=28, parent=piv)
    bm = bmesh.new(); bm.from_mesh(dome.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.02], context='VERTS')
    bm.to_mesh(dome.data); bm.free()

    for k in range(16):
        a = 2.0 * math.pi * k / 16.0
        add_sphere(f'DomeRivet_{k}', 0.018, (0.39*math.cos(a), 0.39*math.sin(a), 0.17), mat=M['silver'], segs=10, rings=8, parent=piv)

    add_cyl('TopHatch', 0.22, 0.06, (-0.02, 0, 0.34), mat=M['gunmetal'], segs=32, parent=piv, bevel=0.014)
    add_box('Hinge1', (0.07, 0.05, 0.05), (-0.21, 0.07, 0.37), mat=M['gunmetal'], parent=piv, bevel=0.008)
    add_box('Hinge2', (0.07, 0.05, 0.05), (-0.21, -0.07, 0.37), mat=M['gunmetal'], parent=piv, bevel=0.008)
    add_box('Latch',  (0.06, 0.06, 0.04), (0.19, 0.0, 0.37), mat=M['gunmetal'], parent=piv, bevel=0.008)

    add_box('Mantlet', (0.22, 0.36, 0.26), (0.32, 0, 0.14), mat=M['gunmetal'], parent=piv, bevel=0.018)
    add_cyl('LampHousing', 0.098, 0.11, (0.32, 0, 0.31), rot=(0, math.pi/2, 0), mat=M['silver'], segs=24, parent=piv, bevel=0.015)
    add_sphere('LampLens', 0.085, (0.37, 0, 0.31), scale=(0.55, 1.0, 1.0), mat=M['yellow_glow'], segs=20, rings=14, parent=piv)

    add_cyl('BarrelRear', 0.120, 0.18, (0.43, 0, 0.14), rot=(0, math.pi/2, 0), mat=M['silver_lt'], segs=32, parent=piv, bevel=0.014)
    add_cyl('BarrelFront', 0.130, 0.16, (0.57, 0, 0.14), rot=(0, math.pi/2, 0), mat=M['silver_lt'], segs=32, parent=piv, bevel=0.018)
    add_cyl('BarrelBore', 0.076, 0.06, (0.64, 0, 0.14), rot=(0, math.pi/2, 0), mat=M['bore'], segs=24, parent=piv)

    # 3 glossy red ball knobs stacked cleanly on left side bracket + 1 on rear-right
    add_box('SideRackL', (0.14, 0.12, 0.24), (-0.04, -0.38, 0.17), rot=(0.28, 0, 0), mat=M['gunmetal'], parent=piv, bevel=0.015)
    for k, (kx, ky, kz) in enumerate([(-0.04, -0.43, 0.07), (-0.04, -0.40, 0.18), (-0.04, -0.35, 0.29)]):
        add_sphere(f'RedKnobL_{k}', 0.056, (kx, ky, kz), mat=M['red'], segs=20, rings=14, parent=piv)
    add_sphere('RedKnobR', 0.056, (-0.18, 0.36, 0.29), mat=M['red'], segs=20, rings=14, parent=piv)

    muzzle = bpy.data.objects.new('MuzzleTip', None)
    muzzle.location = (0.66, 0, 0.14)
    muzzle.parent = piv
    scene.collection.objects.link(muzzle)
    return piv, muzzle

def build_beam():
    mat_stripe = make_radial_stripes_mat('BeamStripe', n_stripes=32)
    add_cyl('StripeRim', 0.56, 0.17, (0, 0, 0.085), mat=mat_stripe, segs=64, parent=base_root)
    add_cyl('TopDeck', 0.56, 0.06, (0, 0, 0.19), mat=M['silver'], segs=48, parent=base_root, bevel=0.018)
    add_cyl('InnerRing', 0.44, 0.03, (0, 0, 0.225), mat=M['gunmetal'], segs=48, parent=base_root)
    add_cyl('Pedestal', 0.24, 0.18, (0, 0, 0.32), mat=M['gunmetal'], segs=36, parent=base_root, bevel=0.02)

    piv = bpy.data.objects.new('TurretPivot', None)
    piv.location = (0, 0, 0.22)
    scene.collection.objects.link(piv)

    # Wide chunky yoke arms
    for side_i, sy in enumerate([-0.46, 0.46]):
        add_box(f'Arm_{side_i}', (0.20, 0.10, 0.54), (-0.02, sy, 0.28), mat=M['silver'], parent=piv, bevel=0.02)
        add_cyl(f'Hub_{side_i}', 0.092, 0.08, (-0.02, sy + (0.065 if sy>0 else -0.065), 0.45), rot=(math.pi/2, 0, 0), mat=M['gunmetal'], segs=24, parent=piv, bevel=0.014)
        add_box(f'RedJoint_{side_i}', (0.22, 0.16, 0.18), (-0.05, sy*0.85, 0.49), mat=M['red'], parent=piv, bevel=0.024)

    # Chunkier, wider futuristic emitter head matching beam.webp!
    add_box('ChassisMain', (0.58, 0.68, 0.30), (-0.04, 0, 0.45), mat=M['silver'], parent=piv, bevel=0.032)
    for side_i, sy in enumerate([-0.29, 0.29]):
        add_box(f'SideRail_{side_i}', (0.64, 0.15, 0.28), (-0.06, sy, 0.49), mat=M['silver_lt'], parent=piv, bevel=0.022)
        add_box(f'RailVent_{side_i}', (0.15, 0.06, 0.04), (-0.12, sy, 0.63), mat=M['dark'], parent=piv)
        add_box(f'RedTop_{side_i}', (0.38, 0.13, 0.13), (-0.12, sy*0.48, 0.64), mat=M['red'], parent=piv, bevel=0.020)
        add_box(f'RedFin_{side_i}', (0.13, 0.045, 0.075), (0.15, sy*0.62, 0.60), mat=M['red'], parent=piv, bevel=0.008)

    for k in range(4):
        add_box(f'SpineRib_{k}', (0.04, 0.12, 0.055), (-0.14 + k*0.06, 0, 0.63), mat=M['silver_lt'], parent=piv, bevel=0.008)

    # Fluted front emitter collar + crisp dark recess + vivid glowing cyan ring & core!
    add_cyl('EmitterBase', 0.21, 0.18, (0.29, 0, 0.43), rot=(0, math.pi/2, 0), mat=M['silver'], segs=32, parent=piv, bevel=0.016)
    for k in range(12):
        a = 2.0 * math.pi * k / 12.0
        add_box(f'Flute_{k}', (0.16, 0.036, 0.036), (0.29, 0.21*math.cos(a), 0.43 + 0.21*math.sin(a)), rot=(a, 0, 0), mat=M['silver_lt'], parent=piv, bevel=0.006)
    add_cyl('EmitterNose', 0.195, 0.14, (0.43, 0, 0.43), rot=(0, math.pi/2, 0), mat=M['silver_lt'], segs=36, parent=piv, bevel=0.024)
    add_cyl('EmitterCavity', 0.155, 0.06, (0.48, 0, 0.43), rot=(0, math.pi/2, 0), mat=M['bore'], segs=32, parent=piv)
    add_torus('CyanRing', 0.128, 0.017, (0.50, 0, 0.43), rot=(0, math.pi/2, 0), mat=M['cyan_glow'], parent=piv)
    add_sphere('CyanCore', 0.062, (0.50, 0, 0.43), scale=(0.45, 1.0, 1.0), mat=M['cyan_glow'], segs=24, rings=16, parent=piv)

    muzzle = bpy.data.objects.new('MuzzleTip', None)
    muzzle.location = (0.52, 0, 0.43)
    muzzle.parent = piv
    scene.collection.objects.link(muzzle)
    return piv, muzzle

def build_antiAir():
    add_cyl('LowerGold', 0.46, 0.14, (0, 0, 0.14), mat=M['orange'], segs=48, parent=base_root, bevel=0.022)
    add_cyl('DarkCollar', 0.43, 0.14, (0, 0, 0.27), mat=M['gunmetal'], segs=48, parent=base_root)

    for i, ang_d in enumerate([-90, 0, 90, 180]):
        a = math.radians(ang_d)
        add_box(f'OutArm_{i}', (0.28, 0.12, 0.11), (0.48*math.cos(a), 0.48*math.sin(a), 0.19), rot=(0, 0, a), mat=M['gunmetal'], parent=base_root, bevel=0.015)
        fx, fy = 0.62*math.cos(a), 0.62*math.sin(a)
        add_cone(f'OutFoot_{i}', 0.135, 0.105, 0.24, (fx, fy, 0.12), mat=M['gunmetal'], segs=28, parent=base_root, bevel=0.015)
        add_cyl(f'OutCap_{i}', 0.125, 0.08, (fx, fy, 0.26), mat=M['red'], segs=28, parent=base_root, bevel=0.022)

    add_cyl('MidSilver', 0.47, 0.14, (0, 0, 0.39), mat=M['silver_lt'], segs=48, parent=base_root, bevel=0.02)
    for k in range(4):
        a = math.radians(45 + k * 90)
        add_box(f'YellowSeg_{k}', (0.25, 0.25, 0.15), (0.37*math.cos(a), 0.37*math.sin(a), 0.41), rot=(0, 0, a), mat=M['yellow'], parent=base_root, bevel=0.025)

    # Clean red spoked handwheel on front-left
    wh_ang = math.radians(-135)
    wx, wy = 0.48*math.cos(wh_ang), 0.48*math.sin(wh_ang)
    wheel_piv = bpy.data.objects.new('WheelPivot', None)
    wheel_piv.location = (wx, wy, 0.35)
    wheel_piv.rotation_euler = (math.pi/2, 0.0, wh_ang - math.pi/2)
    wheel_piv.parent = base_root
    scene.collection.objects.link(wheel_piv)
    add_torus('WheelRim', 0.115, 0.022, (0, 0, 0), mat=M['red'], parent=wheel_piv, maj_seg=28)
    add_cyl('WheelHub', 0.036, 0.05, (0, 0, 0), mat=M['gunmetal'], segs=16, parent=wheel_piv)
    for k in range(3):
        sa = math.pi * k / 3.0
        add_box(f'Spoke_{k}', (0.21, 0.024, 0.020), (0, 0, 0), rot=(0, 0, sa), mat=M['red'], parent=wheel_piv)

    piv = bpy.data.objects.new('TurretPivot', None)
    piv.location = (0, 0, 0.46)
    scene.collection.objects.link(piv)

    add_cyl('TurretBase', 0.34, 0.14, (0, 0, 0.07), mat=M['silver_lt'], segs=40, parent=piv, bevel=0.02)
    add_sphere('TurretDome', 0.31, (-0.06, 0, 0.12), scale=(1.0, 0.96, 0.78), mat=M['yellow'], segs=36, rings=20, parent=piv)

    # Prominent Silver-white V-notched armored shield CLEARLY in front of yellow dome!
    add_box('ShieldL',   (0.08, 0.12, 0.30), (0.19, -0.10, 0.28), rot=(0, -0.20, 0), mat=M['silver_lt'], parent=piv, bevel=0.015)
    add_box('ShieldR',   (0.08, 0.12, 0.30), (0.19,  0.10, 0.28), rot=(0, -0.20, 0), mat=M['silver_lt'], parent=piv, bevel=0.015)
    add_box('ShieldMid', (0.08, 0.18, 0.20), (0.20,  0.00, 0.22), rot=(0, -0.20, 0), mat=M['silver_lt'], parent=piv, bevel=0.015)
    # Bold crimson double chevrons (>>) cleanly on front face of shield!
    for cz in (0.19, 0.26):
        add_box(f'ChevL_{cz}', (0.03, 0.10, 0.028), (0.25, -0.04, cz), rot=(0.58, -0.20, 0), mat=M['red'], parent=piv)
        add_box(f'ChevR_{cz}', (0.03, 0.10, 0.028), (0.25,  0.04, cz), rot=(-0.58, -0.20, 0), mat=M['red'], parent=piv)

    # Twin upward-angled anti-air barrels (pitched up 24 deg!)
    pitch = math.radians(-24.0)
    dx, dz = math.cos(math.radians(24)), math.sin(math.radians(24))
    b_rot = (0, math.pi/2 + pitch, 0)
    for side_i, (sy, blen) in enumerate([(-0.20, 0.44), (0.20, 0.64)]):
        add_cyl(f'Knuckle_{side_i}', 0.078, 0.09, (0.08, sy, 0.19), rot=(math.pi/2, 0, 0), mat=M['gunmetal'], segs=20, parent=piv, bevel=0.01)
        cx, cz = 0.10 + dx*(blen*0.5), 0.19 + dz*(blen*0.5)
        add_cyl(f'AABarrel_{side_i}', 0.070, blen, (cx, sy, cz), rot=b_rot, mat=M['gunmetal'], segs=28, parent=piv, bevel=0.01)
        rx, rz = 0.10 + dx*(blen*0.46), 0.19 + dz*(blen*0.46)
        add_cyl(f'RedBand_{side_i}', 0.088, 0.15, (rx, sy, rz), rot=b_rot, mat=M['red'], segs=28, parent=piv, bevel=0.016)
        mx, mz = 0.10 + dx*(blen*0.95), 0.19 + dz*(blen*0.95)
        add_cyl(f'AAMuzzle_{side_i}', 0.084, 0.08, (mx, sy, mz), rot=b_rot, mat=M['gunmetal'], segs=28, parent=piv, bevel=0.014)
        bx, bz = 0.10 + dx*(blen*1.00), 0.19 + dz*(blen*1.00)
        add_cyl(f'AABore_{side_i}', 0.050, 0.04, (bx, sy, bz), rot=b_rot, mat=M['bore'], segs=20, parent=piv)

    # Clear glass ammo hopper with Blue/White/Red glossy balls & red lid
    hop_rot = (0.0, math.radians(-22.0), 0.0)
    hx, hy, hz = -0.15, -0.02, 0.45
    add_cyl('HopBase', 0.108, 0.08, (-0.09, hy, 0.31), rot=hop_rot, mat=M['gunmetal'], segs=24, parent=piv)
    add_cyl('HopGlass', 0.115, 0.31, (hx, hy, hz), rot=hop_rot, mat=M['glass'], segs=28, parent=piv)
    add_cyl('HopLid', 0.132, 0.075, (-0.21, hy, 0.60), rot=hop_rot, mat=M['red'], segs=28, parent=piv, bevel=0.02)
    for b_idx, (t_off, bmat) in enumerate([(-0.088, M['red']), (0.0, M['white']), (0.088, M['blue_ball'])]):
        bx = hx - math.sin(math.radians(22.0)) * t_off
        bz = hz + math.cos(math.radians(22.0)) * t_off
        add_sphere(f'HopBall_{b_idx}', 0.072, (bx, hy, bz), mat=bmat, segs=20, rings=14, parent=piv)

    muzzle = bpy.data.objects.new('MuzzleTip', None)
    muzzle.location = (0.10 + dx*0.66, 0.20, 0.19 + dz*0.66)
    muzzle.parent = piv
    scene.collection.objects.link(muzzle)
    return piv, muzzle

def build_mortar():
    add_cyl('BaseDisk', 0.50, 0.14, (0, 0, 0.07), mat=M['gunmetal'], segs=48, parent=base_root, bevel=0.02)
    for k in range(8):
        a = 2.0 * math.pi * k / 8.0 + math.pi/8.0
        lx, ly = 0.50*math.cos(a), 0.50*math.sin(a)
        add_box(f'Lug_{k}', (0.20, 0.18, 0.14), (lx, ly, 0.07), rot=(0, 0, a), mat=M['gunmetal'], parent=base_root, bevel=0.025)
        add_cyl(f'LugCollar_{k}', 0.072, 0.04, (0.53*math.cos(a), 0.53*math.sin(a), 0.15), mat=M['silver_lt'], segs=20, parent=base_root, bevel=0.008)
        add_sphere(f'LugCap_{k}', 0.056, (0.53*math.cos(a), 0.53*math.sin(a), 0.175), scale=(1.0, 1.0, 0.55), mat=M['yellow'], segs=18, rings=10, parent=base_root)

    mat_mstripe = make_radial_stripes_mat('MortarStripe', n_stripes=20)
    add_cyl('HazardRing', 0.45, 0.08, (0, 0, 0.17), mat=mat_mstripe, segs=48, parent=base_root)
    add_torus('YellowTrack', 0.41, 0.048, (0, 0, 0.22), mat=M['yellow'], parent=base_root, maj_seg=48)
    add_cyl('InnerPit', 0.37, 0.08, (0, 0, 0.21), mat=M['gunmetal'], segs=36, parent=base_root)
    add_sphere('BallJoint', 0.17, (0, 0, 0.24), mat=M['gunmetal'], segs=28, rings=18, parent=base_root)
    add_torus('BallRing', 0.18, 0.024, (0, 0, 0.24), mat=M['yellow'], parent=base_root, maj_seg=32)

    piv = bpy.data.objects.new('TurretPivot', None)
    piv.location = (0, 0, 0.24)
    scene.collection.objects.link(piv)

    for side_i, sy in enumerate([-0.35, 0.35]):
        add_cyl(f'TrunFoot_{side_i}', 0.095, 0.10, (0.0, sy, 0.09), rot=(math.pi/2, 0, 0), mat=M['silver'], segs=24, parent=piv, bevel=0.015)
        add_box(f'TrunArm_{side_i}', (0.15, 0.08, 0.34), (0.0, sy, 0.25), mat=M['gunmetal'], parent=piv, bevel=0.015)
        add_cyl(f'TrunHubY_{side_i}', 0.145, 0.095, (0.0, sy*0.98, 0.38), rot=(math.pi/2, 0, 0), mat=M['yellow'], segs=28, parent=piv, bevel=0.022)
        add_cyl(f'TrunHubG_{side_i}', 0.100, 0.115, (0.0, sy*1.03, 0.38), rot=(math.pi/2, 0, 0), mat=M['gunmetal'], segs=24, parent=piv, bevel=0.012)
        add_cyl(f'TrunPin_{side_i}', 0.052, 0.16, (0.0, sy*1.12, 0.38), rot=(math.pi/2, 0, 0), mat=M['yellow'], segs=20, parent=piv, bevel=0.01)

    # Massive upright-tilted mortar barrel (14 deg forward tilt matching mortar.webp!)
    tilt = math.radians(14.0)
    b_piv = bpy.data.objects.new('BarrelTilt', None)
    b_piv.location = (0, 0, 0.38)
    b_piv.rotation_euler = (0.0, tilt, 0.0)
    b_piv.parent = piv
    scene.collection.objects.link(b_piv)

    add_cone('MortarBody', 0.33, 0.25, 0.50, (0, 0, 0.10), mat=M['gunmetal'], segs=40, parent=b_piv, bevel=0.016)
    add_cyl('MortarBaseCap', 0.30, 0.11, (0, 0, -0.17), mat=M['gunmetal'], segs=36, parent=b_piv, bevel=0.022)
    add_cyl('MortarYellowBand', 0.262, 0.105, (0, 0, 0.36), mat=M['yellow'], segs=40, parent=b_piv, bevel=0.014)
    for k in range(8):
        a = 2.0 * math.pi * k / 8.0
        add_box(f'MSlot_{k}', (0.032, 0.10, 0.042), (0.254*math.cos(a), 0.254*math.sin(a), 0.36), rot=(0, 0, a), mat=M['dark'], parent=b_piv, bevel=0.01)
    add_cyl('MortarMuzzle', 0.252, 0.12, (0, 0, 0.46), mat=M['silver_lt'], segs=40, parent=b_piv, bevel=0.028)
    add_cyl('MortarBore', 0.165, 0.11, (0, 0, 0.49), mat=M['bore'], segs=32, parent=b_piv)

    add_box('CtrlBox', (0.13, 0.15, 0.20), (0.31, 0, -0.04), mat=M['gunmetal'], parent=b_piv, bevel=0.018)
    add_sphere('LedRed', 0.028, (0.375, 0, -0.005), mat=M['red_glow'], segs=14, rings=10, parent=b_piv)
    add_sphere('LedYel', 0.028, (0.375, 0, -0.075), mat=M['yellow_glow'], segs=14, rings=10, parent=b_piv)

    muzzle = bpy.data.objects.new('MuzzleTip', None)
    muzzle.location = (0, 0, 0.54)
    muzzle.parent = b_piv
    scene.collection.objects.link(muzzle)
    return piv, muzzle

def build_scatter():
    mat_haz = make_4face_diagonal_hazard_mat('ScatterHazard', freq=3.5)
    add_box('HazardBox', (0.68, 0.68, 0.34), (0, 0, 0.30), rot=(0, 0, math.pi/4), mat=mat_haz, parent=base_root, bevel=0.012)
    add_box('OrangeDeck', (0.68, 0.68, 0.045), (0, 0, 0.48), rot=(0, 0, math.pi/4), mat=M['orange'], parent=base_root, bevel=0.012)

    for i, ang_d in enumerate([-90, 0, 90, 180]):
        a = math.radians(ang_d)
        lx, ly = 0.50*math.cos(a), 0.50*math.sin(a)
        add_cyl(f'FootPad_{i}', 0.13, 0.07, (lx, ly, 0.035), mat=M['gunmetal'], segs=24, parent=base_root, bevel=0.015)
        add_cyl(f'LegPost_{i}', 0.076, 0.46, (lx, ly, 0.28), mat=M['gunmetal'], segs=24, parent=base_root)
        add_cyl(f'LegCollar_{i}', 0.090, 0.052, (lx, ly, 0.51), mat=M['silver_lt'], segs=24, parent=base_root, bevel=0.012)
        add_cyl(f'LegPin_{i}', 0.038, 0.12, (lx, ly, 0.58), mat=M['silver_lt'], segs=18, parent=base_root, bevel=0.012)

    add_cyl('Platter', 0.37, 0.11, (0, 0, 0.55), mat=M['silver_lt'], segs=44, parent=base_root, bevel=0.022)

    piv = bpy.data.objects.new('TurretPivot', None)
    piv.location = (0, 0, 0.60)
    scene.collection.objects.link(piv)

    for side_i, sy in enumerate([-0.24, 0.24]):
        add_cyl(f'LowPin_{side_i}', 0.068, 0.08, (-0.12, sy, 0.04), rot=(math.pi/2, 0, 0), mat=M['silver'], segs=20, parent=piv, bevel=0.01)
        add_box(f'ArmLow_{side_i}', (0.12, 0.075, 0.34), (-0.19, sy, 0.20), rot=(0, -0.35, 0), mat=M['gunmetal'], parent=piv, bevel=0.015)
        add_cyl(f'ElbowPin_{side_i}', 0.072, 0.095, (-0.25, sy, 0.35), rot=(math.pi/2, 0, 0), mat=M['silver'], segs=20, parent=piv, bevel=0.01)
        add_box(f'ArmUp_{side_i}', (0.26, 0.075, 0.11), (-0.12, sy, 0.39), rot=(0, 0.15, 0), mat=M['gunmetal'], parent=piv, bevel=0.015)

    # Larger, chunkier brushed-silver twin-pod launcher head matching scatter.webp!
    head = bpy.data.objects.new('LauncherHead', None)
    head.location = (0.05, 0, 0.46)
    head.rotation_euler = (0.0, math.radians(10.0), 0.0)
    head.parent = piv
    scene.collection.objects.link(head)

    add_box('PodBody', (0.58, 0.52, 0.31), (0, 0, 0), mat=M['silver_lt'], parent=head, bevel=0.036)
    add_box('TopRail', (0.40, 0.13, 0.08), (-0.02, 0, 0.18), mat=M['silver_lt'], parent=head, bevel=0.016)
    add_box('FrontFace', (0.09, 0.44, 0.24), (0.29, 0, -0.01), mat=M['gunmetal'], parent=head, bevel=0.016)

    for side_i, sy in enumerate([-0.125, 0.125]):
        add_cyl(f'TwinRim_{side_i}', 0.102, 0.14, (0.34, sy, -0.01), rot=(0, math.pi/2, 0), mat=M['gunmetal'], segs=28, parent=head, bevel=0.016)
        add_cyl(f'TwinLens_{side_i}', 0.076, 0.04, (0.40, sy, -0.01), rot=(0, math.pi/2, 0), mat=M['blue_lens'], segs=24, parent=head)

    make_gear('RearGear', r_outer=0.26, r_inner=0.195, thickness=0.14, teeth=8,
              mat=M['orange'], loc=(-0.34, 0, 0.0), rot=(0, math.pi/2, 0), parent=head, hole_ratio=0.32)

    muzzle = bpy.data.objects.new('MuzzleTip', None)
    muzzle.location = (0.42, 0, -0.01)
    muzzle.parent = head
    scene.collection.objects.link(muzzle)
    return piv, muzzle

BUILDERS = {
    'cannon': build_cannon,
    'beam': build_beam,
    'antiAir': build_antiAir,
    'mortar': build_mortar,
    'scatter': build_scatter,
}

turret_pivot, muzzle_empty = BUILDERS[TOWER]()

world = bpy.data.worlds.new('ToyWorld')
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get('Background')
bg.inputs['Color'].default_value = (0.58, 0.64, 0.74, 1.0)
bg.inputs['Strength'].default_value = 0.30

def add_light(name, energy, loc, rot_deg, size=2.5, color=(1,1,1)):
    ld = bpy.data.lights.new(name=name, type='AREA')
    ld.energy = energy; ld.color = color; ld.size = size
    lo = bpy.data.objects.new(name=name, object_data=ld)
    scene.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)

add_light('KeyLight',  215, (-2.8, -3.0, 4.0), (48, 0, -40), size=2.6, color=(1.0, 0.99, 0.96))
add_light('FillLight',  70, (3.4, -1.8, 1.8),  (68, 0, 58),  size=3.5, color=(0.86, 0.92, 1.0))
add_light('RimLight',  115, (0.8, 3.4, 3.8),   (-42, 0, 170),size=2.2, color=(1.0, 1.0, 1.0))

cam_data = bpy.data.cameras.new('IsoCam')
cam_data.type = 'ORTHO'
cam_data.ortho_scale = spec['ortho']
cam_obj = bpy.data.objects.new('IsoCam', cam_data)
scene.collection.objects.link(cam_obj)
scene.camera = cam_obj

elev = math.asin(1.0 / 1.93)
dist = 8.0
target = Vector((0.0, 0.0, spec['tz']))
cam_obj.location = target + Vector((0.0, -dist * math.cos(elev), dist * math.sin(elev)))
cam_obj.rotation_euler = (target - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()

def project_1x(pt):
    co = world_to_camera_view(scene, cam_obj, pt)
    return [round(co.x * spec['w'], 1), round((1.0 - co.y) * spec['h'], 1)]

frames = [0] if TEST_ONLY else list(range(32))
muzzles = []

for idx in frames:
    yaw_deg = -45.0 - idx * 11.25
    turret_pivot.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))
    bpy.context.view_layer.update()
    muzzles.append(project_1x(muzzle_empty.matrix_world.translation))
    scene.render.filepath = os.path.join(OUT_DIR, f'frame_{idx:02d}.png')
    bpy.ops.render.render(write_still=True)

if not TEST_ONLY:
    with open(os.path.join(OUT_DIR, 'muzzles.json'), 'w') as f:
        json.dump(muzzles, f, indent=2)
print(f"[{TOWER}] Rendered {len(frames)} frames.")
