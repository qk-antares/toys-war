import bpy
import bmesh
import math
import os
import sys
import json
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
TEST_ONLY = '--test' in argv

W1X, H1X = 157, 190
OUT_DIR = '/working_dir/c_f447ba6573ca3da6/artifacts/file_generation/ttl=63d/intermediate/blender_beam_v7'
os.makedirs(OUT_DIR, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 44 if not TEST_ONLY else 28
scene.cycles.use_denoising = False
scene.cycles.max_bounces = 6
scene.cycles.diffuse_bounces = 3
scene.cycles.glossy_bounces = 4
scene.cycles.transparent_max_bounces = 4
scene.render.film_transparent = True
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'

scene.render.resolution_x = W1X * 2
scene.render.resolution_y = H1X * 2
scene.render.resolution_percentage = 100

scene.view_settings.view_transform = 'Filmic'
scene.view_settings.look = 'Medium High Contrast'
scene.view_settings.exposure = 0.02

# ==========================================
# PROCEDURAL STUDIO ENVIRONMENT FOR SATIN BRUSHED STAINLESS STEEL
# ==========================================
world = bpy.data.worlds.new('StainlessStudioWorld')
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()

w_out = wn.new('ShaderNodeOutputWorld')
w_bg  = wn.new('ShaderNodeBackground')
w_tc  = wn.new('ShaderNodeTexCoord')
w_sep = wn.new('ShaderNodeSeparateXYZ')

w_ramp = wn.new('ShaderNodeValToRGB')
cr = w_ramp.color_ramp
cr.interpolation = 'EASE'
e0 = cr.elements[0]; e0.position = 0.00; e0.color = (0.10, 0.12, 0.16, 1.0)
e1 = cr.elements[1]; e1.position = 0.40; e1.color = (0.18, 0.21, 0.27, 1.0)
e2 = cr.elements.new(0.52); e2.color = (0.78, 0.84, 0.92, 1.0)
e3 = cr.elements.new(0.64); e3.color = (0.30, 0.35, 0.42, 1.0)
e4 = cr.elements.new(0.80); e4.color = (1.05, 1.08, 1.12, 1.0)
e5 = cr.elements.new(0.95); e5.color = (0.58, 0.65, 0.74, 1.0)

w_map = wn.new('ShaderNodeMapRange')
w_map.inputs['From Min'].default_value = -1.0
w_map.inputs['From Max'].default_value = 1.0
w_map.inputs['To Min'].default_value = 0.0
w_map.inputs['To Max'].default_value = 1.0

wl.new(w_tc.outputs['Generated'], w_sep.inputs['Vector'])
wl.new(w_sep.outputs['Z'], w_map.inputs['Value'])
wl.new(w_map.outputs['Result'], w_ramp.inputs['Fac'])
wl.new(w_ramp.outputs['Color'], w_bg.inputs['Color'])
w_bg.inputs['Strength'].default_value = 0.56
wl.new(w_bg.outputs['Background'], w_out.inputs['Surface'])

# ==========================================
# MATERIALS (CLEAN SATIN STAINLESS STEEL + DEEP GLOSSY RED + VIVID CYAN)
# ==========================================
def make_steel_mat(name, color, metallic=0.86, roughness=0.25, aniso=0.35, clearcoat=0.08, brush_scale=(30.0, 4.0, 4.0), bump_str=0.005):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    bsdf = nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (*color, 1.0)
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['Roughness'].default_value = roughness
    bsdf.inputs['Specular'].default_value = 0.60
    bsdf.inputs['Anisotropic'].default_value = aniso
    bsdf.inputs['Clearcoat'].default_value = clearcoat
    bsdf.inputs['Clearcoat Roughness'].default_value = 0.18

    if bump_str > 0:
        tc = nodes.new('ShaderNodeTexCoord')
        mp = nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = brush_scale
        noise = nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = 18.0
        noise.inputs['Detail'].default_value = 4.0
        noise.inputs['Roughness'].default_value = 0.50

        r_map = nodes.new('ShaderNodeMapRange')
        r_map.inputs['From Min'].default_value = 0.30
        r_map.inputs['From Max'].default_value = 0.70
        r_map.inputs['To Min'].default_value = max(0.14, roughness - 0.035)
        r_map.inputs['To Max'].default_value = min(0.45, roughness + 0.04)

        bump = nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = bump_str
        bump.inputs['Distance'].default_value = 0.002

        links.new(tc.outputs['Object'], mp.inputs['Vector'])
        links.new(mp.outputs['Vector'], noise.inputs['Vector'])
        links.new(noise.outputs['Fac'], r_map.inputs['Value'])
        links.new(r_map.outputs['Result'], bsdf.inputs['Roughness'])
        links.new(noise.outputs['Fac'], bump.inputs['Height'])
        links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat

def make_mat(name, color, metallic=0.0, roughness=0.3, specular=0.5, clearcoat=0.0, emission=None, emission_strength=0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (*color, 1.0)
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['Roughness'].default_value = roughness
    bsdf.inputs['Specular'].default_value = specular
    bsdf.inputs['Clearcoat'].default_value = clearcoat
    if emission is not None and emission_strength > 0:
        bsdf.inputs['Emission'].default_value = (*emission, 1.0)
        bsdf.inputs['Emission Strength'].default_value = emission_strength
    return mat

def make_radial_stripes_mat(name, n_stripes=44):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree; nodes = nt.nodes; links = nt.links
    bsdf = nodes.get('Principled BSDF')
    bsdf.inputs['Roughness'].default_value = 0.22
    bsdf.inputs['Clearcoat'].default_value = 0.50
    bsdf.inputs['Metallic'].default_value = 0.06

    tc = nodes.new('ShaderNodeTexCoord')
    sep = nodes.new('ShaderNodeSeparateXYZ')
    atan2 = nodes.new('ShaderNodeMath'); atan2.operation = 'ARCTAN2'
    add_pi = nodes.new('ShaderNodeMath'); add_pi.operation = 'ADD'; add_pi.inputs[1].default_value = math.pi
    mul = nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = n_stripes / (2.0 * math.pi)
    flr = nodes.new('ShaderNodeMath'); flr.operation = 'FLOOR'
    mod = nodes.new('ShaderNodeMath'); mod.operation = 'MODULO'; mod.inputs[1].default_value = 2.0
    mix = nodes.new('ShaderNodeMixRGB')
    mix.inputs[1].default_value = (0.68, 0.018, 0.018, 1.0)
    mix.inputs[2].default_value = (0.84, 0.87, 0.90, 1.0)

    links.new(tc.outputs['Object'], sep.inputs['Vector'])
    links.new(sep.outputs['Y'], atan2.inputs[0])
    links.new(sep.outputs['X'], atan2.inputs[1])
    links.new(atan2.outputs['Value'], add_pi.inputs[0])
    links.new(add_pi.outputs['Value'], mul.inputs[0])
    links.new(mul.outputs['Value'], flr.inputs[0])
    links.new(flr.outputs['Value'], mod.inputs[0])
    links.new(mod.outputs['Value'], mix.inputs['Fac'])
    links.new(mix.outputs['Color'], bsdf.inputs['Base Color'])
    return mat

M = {
    'steel_bright': make_steel_mat('SteelBright', (0.64, 0.68, 0.74), metallic=0.86, roughness=0.23, aniso=0.35, clearcoat=0.10, bump_str=0.004),
    'steel_main':   make_steel_mat('SteelMain',   (0.49, 0.53, 0.59), metallic=0.85, roughness=0.26, aniso=0.40, clearcoat=0.06, bump_str=0.006),
    'steel_deck':   make_steel_mat('SteelDeck',   (0.45, 0.49, 0.54), metallic=0.84, roughness=0.27, aniso=0.50, clearcoat=0.05, brush_scale=(14.0, 14.0, 4.0), bump_str=0.005),
    'steel_dark':   make_steel_mat('SteelDark',   (0.21, 0.24, 0.28), metallic=0.82, roughness=0.30, aniso=0.35, clearcoat=0.04, bump_str=0.005),
    'chrome':       make_steel_mat('Chrome',      (0.78, 0.82, 0.87), metallic=0.92, roughness=0.14, aniso=0.20, clearcoat=0.15, bump_str=0.0),
    'seam_dark':    make_mat('SeamDark',          (0.025, 0.03, 0.04), metallic=0.30, roughness=0.60),
    'bore':         make_mat('Bore',              (0.012, 0.018, 0.025), metallic=0.15, roughness=0.78),
    'red_gloss':    make_mat('RedGloss',          (0.66, 0.015, 0.015), metallic=0.12, roughness=0.16, clearcoat=0.85),
    'red_accent':   make_mat('RedAccent',         (0.72, 0.018, 0.018), metallic=0.14, roughness=0.15, clearcoat=0.88),
    'cyan_ring':    make_mat('CyanRing',          (0.04, 0.85, 0.96), metallic=0.0, roughness=0.14, emission=(0.04, 0.86, 0.96), emission_strength=1.85),
    'cyan_core':    make_mat('CyanCore',          (0.06, 0.90, 0.98), metallic=0.0, roughness=0.12, emission=(0.06, 0.90, 0.98), emission_strength=2.25),
    'stripe':       make_radial_stripes_mat('BeamStripe', n_stripes=44),
}

# ==========================================
# GEOMETRY HELPERS
# ==========================================
def set_smooth(obj):
    if obj.type == 'MESH':
        for p in obj.data.polygons:
            p.use_smooth = True
        obj.data.use_auto_smooth = True
        obj.data.auto_smooth_angle = math.radians(32.0)

def add_cyl(name, r, h, loc, rot=(0,0,0), mat=None, segs=40, parent=None, bevel=0.0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=segs, radius=r, depth=h, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    if mat: obj.data.materials.append(mat)
    if bevel > 0:
        b = obj.modifiers.new('Bevel', 'BEVEL'); b.width = bevel; b.segments = 3
    set_smooth(obj)
    if parent: obj.parent = parent
    return obj

def add_cone(name, r1, r2, h, loc, rot=(0,0,0), mat=None, segs=40, parent=None, bevel=0.0):
    bpy.ops.mesh.primitive_cone_add(vertices=segs, radius1=r1, radius2=r2, depth=h, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    if mat: obj.data.materials.append(mat)
    if bevel > 0:
        b = obj.modifiers.new('Bevel', 'BEVEL'); b.width = bevel; b.segments = 3
    set_smooth(obj)
    if parent: obj.parent = parent
    return obj

def add_box(name, size_xyz, loc, rot=(0,0,0), mat=None, parent=None, bevel=0.0, bevel_seg=2):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size_xyz
    bpy.ops.object.transform_apply(scale=True)
    if mat: obj.data.materials.append(mat)
    if bevel > 0:
        b = obj.modifiers.new('Bevel', 'BEVEL'); b.width = bevel; b.segments = bevel_seg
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

def add_torus(name, r_maj, r_min, loc, rot=(0,0,0), mat=None, parent=None, maj_seg=40, min_seg=14):
    bpy.ops.mesh.primitive_torus_add(major_segments=maj_seg, minor_segments=min_seg, major_radius=r_maj, minor_radius=r_min, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    if mat: obj.data.materials.append(mat)
    set_smooth(obj)
    if parent: obj.parent = parent
    return obj

def add_extruded_poly(name, pts_2d, depth, loc, rot=(0,0,0), mat=None, parent=None, bevel=0.012):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    v_front = [bm.verts.new((x, -depth*0.5, z)) for (x, z) in pts_2d]
    v_back  = [bm.verts.new((x,  depth*0.5, z)) for (x, z) in pts_2d]
    bm.faces.new(v_front)
    bm.faces.new(list(reversed(v_back)))
    n = len(pts_2d)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([v_front[i], v_front[j], v_back[j], v_back[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = rot
    if mat: obj.data.materials.append(mat)
    if bevel > 0:
        b = obj.modifiers.new('Bevel', 'BEVEL'); b.width = bevel; b.segments = 2
    set_smooth(obj)
    if parent: obj.parent = parent
    return obj

# ==========================================
# STATIONARY BASE
# ==========================================
base_root = bpy.data.objects.new('BaseRoot', None)
scene.collection.objects.link(base_root)

# 1. Fine Red & White vertical striped drum rim (44 stripes matching beam.webp)
add_cyl('StripeRim', 0.560, 0.165, (0, 0, 0.0825), mat=M['stripe'], segs=64, parent=base_root)

# 2. Stepped satin stainless steel circular deck
add_cyl('DeckOuterRim', 0.570, 0.052, (0, 0, 0.188), mat=M['steel_main'], segs=64, parent=base_root, bevel=0.014)
add_cyl('DeckGroove',   0.465, 0.012, (0, 0, 0.214), mat=M['steel_dark'], segs=64, parent=base_root)
add_cyl('DeckInner',    0.448, 0.018, (0, 0, 0.217), mat=M['steel_deck'], segs=64, parent=base_root, bevel=0.008)

# 3. Prominent central dark machined steel bell pedestal (clearly visible beneath turret)
add_cyl('PedestalRing',  0.275, 0.045, (0, 0, 0.244), mat=M['seam_dark'], segs=48, parent=base_root, bevel=0.008)
add_cone('PedestalBell', 0.248, 0.182, 0.165, (0, 0, 0.347), mat=M['steel_dark'], segs=48, parent=base_root, bevel=0.015)
add_cyl('PedestalNeck',  0.132, 0.145, (0, 0, 0.475), mat=M['seam_dark'], segs=36, parent=base_root)

# ==========================================
# ROTATING TURRET + YOKE ASSEMBLY
# ==========================================
piv = bpy.data.objects.new('TurretPivot', None)
piv.location = (0, 0, 0.22)
scene.collection.objects.link(piv)

# 1. TALLER TAPERED STAINLESS-STEEL SIDE YOKE ARMS + INDUSTRIAL TRUNNION HUBS
yoke_profile = [
    (-0.145, 0.00),
    ( 0.125, 0.00),
    ( 0.095, 0.505),
    ( 0.045, 0.560),
    (-0.065, 0.560),
    (-0.115, 0.505),
]
for side_name, side_sign in [('L', -1.0), ('R', 1.0)]:
    sy = side_sign * 0.460
    add_extruded_poly(f'YokeArm_{side_name}', yoke_profile, 0.088, (-0.03, sy, 0.0), mat=M['steel_main'], parent=piv, bevel=0.012)
    add_box(f'YokeFoot_{side_name}', (0.29, 0.105, 0.042), (-0.03, sy, 0.021), mat=M['steel_dark'], parent=piv, bevel=0.008)
    for bz in (0.11, 0.24):
        add_cyl(f'YokeBolt_{side_name}_{bz}', 0.015, 0.016, (-0.03, sy + side_sign*0.048, bz), rot=(math.pi/2, 0, 0), mat=M['chrome'], segs=12, parent=piv)

    # Outer industrial trunnion pivot hub (hollow axle + notched 4-lug flange collar)
    hx, hy, hz = -0.045, sy + side_sign * 0.052, 0.440
    add_cyl(f'HubBase_{side_name}', 0.090, 0.036, (hx, hy, hz), rot=(math.pi/2, 0, 0), mat=M['steel_dark'], segs=28, parent=piv, bevel=0.008)
    for lug_k in range(4):
        la = math.radians(45 + lug_k * 90)
        add_box(f'HubLug_{side_name}_{lug_k}', (0.042, 0.034, 0.042),
                (hx + 0.070*math.cos(la), hy + side_sign*0.012, hz + 0.070*math.sin(la)),
                rot=(0, la, 0), mat=M['steel_bright'], parent=piv, bevel=0.006)
    add_cyl(f'HubAxle_{side_name}', 0.050, 0.058, (hx, hy + side_sign*0.028, hz), rot=(math.pi/2, 0, 0), mat=M['steel_bright'], segs=24, parent=piv, bevel=0.010)
    add_cyl(f'HubBore_{side_name}', 0.025, 0.020, (hx, hy + side_sign*0.052, hz), rot=(math.pi/2, 0, 0), mat=M['bore'], segs=16, parent=piv)

    # Inner dark axle shaft bridging yoke arm into turret head
    add_cyl(f'InnerAxle_{side_name}', 0.068, 0.14, (-0.045, side_sign*0.38, 0.440), rot=(math.pi/2, 0, 0), mat=M['steel_dark'], segs=24, parent=piv)

    # Signature chunky GLOSSY RED rear-upper hinge cylinder/housing behind yoke top
    add_cyl(f'RedHingeCyl_{side_name}', 0.086, 0.132, (-0.10, side_sign*0.402, 0.515), rot=(math.pi/2, 0, 0), mat=M['red_gloss'], segs=28, parent=piv, bevel=0.016)
    add_box(f'RedHingeBack_{side_name}', (0.135, 0.118, 0.120), (-0.155, side_sign*0.402, 0.525), mat=M['red_gloss'], parent=piv, bevel=0.018)

# ==========================================
# 2. SYMMETRICAL UPPER/LOWER TURRET CHASSIS WITH HORIZONTAL RECESSED GROOVE
# ==========================================
# Horizontal split equator: z_g_bot = 0.434, z_g_top = 0.470 (0.036 crisp dark horizontal groove!)
# Upper armor half: z = 0.470 .. 0.655 (thickness = 0.185)
# Lower armor half: z = 0.292 .. 0.434 (thickness = 0.142, chunky & symmetrical with upper split!)
z_g_bot = 0.434
z_g_top = 0.470

# Strictly internal recessed dark chassis core:
# - Inset in Y (±0.320 vs outer armor faces ±0.390) so the horizontal groove has deep 3D shadow on the sides!
# - Stops at x = +0.13 (well behind front armor faces +0.26..+0.29) so barrel-side gaps are genuine recessed grooves!
# - Stays between z = 0.335 and 0.610 so nothing protrudes below the lower armor!
# Slanted rear undercut helper: at z=0.292 -> x=-0.215; at z=0.655 -> x=-0.385 (clean '/' side profile when tail is right)
def rear_x(z, inset=0.0):
    return -0.284 - 0.260 * (z - 0.292) + inset

core_profile = [
    (rear_x(0.335, inset=0.040), 0.335),
    ( 0.130, 0.335),
    ( 0.130, 0.610),
    (rear_x(0.610, inset=0.040), 0.610),
]
add_extruded_poly('CoreDarkFrame', core_profile, 0.64, (0.0, 0.0, 0.0), mat=M['seam_dark'], parent=piv, bevel=0.010)

# Compact circular hub where the central pedestal neck joins the clean turret underside
add_cyl('TurretUnderHub', 0.165, 0.055, (-0.02, 0.0, 0.302), mat=M['steel_dark'], segs=36, parent=piv, bevel=0.008)

# 3. OUTER LEFT & RIGHT CHAMFERED STAINLESS STEEL ARMOR RAILS (UPPER + LOWER SYMMETRICAL PAIR)
upper_outer_profile = [
    (rear_x(z_g_top), z_g_top),
    ( 0.255, z_g_top),
    ( 0.295, 0.515),
    ( 0.255, 0.590),
    ( 0.14,  0.655),
    (rear_x(0.655), 0.655),
]
lower_outer_profile = [
    (rear_x(0.292), 0.292),
    ( 0.165, 0.292),
    ( 0.255, 0.355),
    ( 0.265, z_g_bot),
    (rear_x(z_g_bot), z_g_bot),
]

for side_name, side_sign in [('L', -1.0), ('R', 1.0)]:
    sy = side_sign * 0.324
    # Upper outer rail (width 0.136 -> y in [0.256, 0.392], crisp vertical seam with InnerPlate!)
    add_extruded_poly(f'OuterRail_{side_name}', upper_outer_profile, 0.136, (0.0, sy, 0.0), mat=M['steel_bright'], parent=piv, bevel=0.012)
    # Symmetrical chunky lower outer rail directly below the horizontal groove
    add_extruded_poly(f'LowerOuterRail_{side_name}', lower_outer_profile, 0.134, (0.0, sy, 0.0), mat=M['steel_main'], parent=piv, bevel=0.012)

    # Raised rear step pad + TWIN CHROME BUTTON BOLTS on rear-top corner
    add_box(f'RearPad_{side_name}', (0.125, 0.116, 0.034), (-0.305, sy, 0.668), mat=M['steel_main'], parent=piv, bevel=0.008)
    for b_off in (-0.026, 0.026):
        add_cyl(f'RearBolt_{side_name}_{b_off}', 0.021, 0.020, (-0.305, sy + b_off, 0.690), mat=M['chrome'], segs=18, parent=piv, bevel=0.005)

    # Dark oblong cooling vent slot on top of outer rail
    add_box(f'TopVentRecess_{side_name}', (0.135, 0.052, 0.032), (-0.125, sy, 0.654), mat=M['seam_dark'], parent=piv, bevel=0.008)
    add_box(f'TopVentRim_{side_name}',    (0.148, 0.066, 0.012), (-0.125, sy, 0.662), mat=M['steel_dark'], parent=piv, bevel=0.004)

# 4. INNER SPLIT STAINLESS STEEL ARMOR PLATES (UPPER + LOWER SYMMETRICAL JAWS)
upper_inner_profile = [
    (rear_x(z_g_top, inset=0.015), z_g_top),
    ( 0.25, z_g_top),
    ( 0.275, 0.535),
    ( 0.16,  0.648),
    (rear_x(0.648, inset=0.015), 0.648),
]
lower_inner_jaw_profile = [
    (rear_x(0.306, inset=0.018), 0.306),
    ( 0.228, 0.306),
    ( 0.268, 0.356),
    ( 0.268, z_g_bot),
    (rear_x(z_g_bot, inset=0.018), z_g_bot),
]

for side_name, side_sign in [('L', -1.0), ('R', 1.0)]:
    # Upper inner plate (y in [0.095, 0.237] -> crisp 0.019 dark vertical groove against OuterRail!)
    sy_up = side_sign * 0.166
    add_extruded_poly(f'InnerPlate_{side_name}', upper_inner_profile, 0.142, (0.0, sy_up, 0.0), mat=M['steel_bright'], parent=piv, bevel=0.011)

    # Front-slope GLOSSY RED ACCENT FIN / CLIP on upper inner cheek
    add_box(f'FrontRedClip_{side_name}', (0.135, 0.040, 0.044), (0.158, side_sign*0.172, 0.628),
            rot=(0.0, math.radians(34.0), 0.0), mat=M['red_accent'], parent=piv, bevel=0.008)

    # Symmetrical chunky lower inner jaw flanking the emitter collar
    # y in [0.160, 0.238] -> crisp vertical seam with LowerOuterRail (starts at 0.257) and recessed groove beside EmitterMount!
    sy_lo = side_sign * 0.199
    add_extruded_poly(f'LowerInnerJaw_{side_name}', lower_inner_jaw_profile, 0.078, (0.0, sy_lo, 0.0), mat=M['steel_bright'], parent=piv, bevel=0.010)

# 5. CENTER SPINE CHANNEL & 3-BAR METALLIC HEATSINK LADDER GRILLE
spine_profile = [
    (rear_x(0.475, inset=0.020), 0.475),
    ( 0.220, 0.475),
    ( 0.220, 0.637),
    (rear_x(0.637, inset=0.020), 0.637),
]
add_extruded_poly('CenterSpineBase', spine_profile, 0.158, (0.0, 0.0, 0.0), mat=M['steel_main'], parent=piv, bevel=0.010)
add_box('CenterFrontBridge', (0.20, 0.172, 0.135), (0.145, 0.0, 0.580), mat=M['steel_bright'], parent=piv, bevel=0.012)
add_box('CenterRibBed',      (0.18, 0.115, 0.028), (0.00,  0.0, 0.652), mat=M['steel_dark'], parent=piv, bevel=0.005)

# 3 crisp transverse bright stainless-steel ribs in the center top slot
for k in range(3):
    rx = -0.055 + k * 0.055
    add_box(f'CenterRib_{k}', (0.032, 0.108, 0.040), (rx, 0.0, 0.668), mat=M['chrome'], parent=piv, bevel=0.006)

# Rear spine mechanical coupling + red rear center rib
add_cyl('RearSpineCyl', 0.050, 0.12, (-0.28, 0.0, 0.635), rot=(math.pi/2, 0, 0), mat=M['steel_main'], segs=20, parent=piv, bevel=0.008)
add_box('RearRedSpine', (0.15, 0.050, 0.072), (-0.27, 0.0, 0.688), mat=M['red_gloss'], parent=piv, bevel=0.010)

# 6. SIGNATURE TWIN STEPPED GLOSSY RED TOP CLAMP / CAPACITOR BLOCKS
for side_name, side_sign in [('L', -1.0), ('R', 1.0)]:
    sy = side_sign * 0.168
    add_box(f'RedRearBlock_{side_name}', (0.215, 0.105, 0.148), (-0.245, sy, 0.718), mat=M['red_gloss'], parent=piv, bevel=0.015)
    add_box(f'RedFrontCap_{side_name}',  (0.175, 0.140, 0.090), (-0.062, sy, 0.688), mat=M['red_gloss'], parent=piv, bevel=0.013)
    add_box(f'RedClasp_{side_name}',     (0.030, 0.088, 0.030), (-0.145, sy, 0.738), mat=M['steel_dark'], parent=piv, bevel=0.005)

# Split Slanted Rear Backplates (preserving both the '/' undercut slope and the continuous horizontal groove!)
back_upper_profile = [
    (rear_x(z_g_top + 0.004, inset=-0.004), z_g_top + 0.004),
    (rear_x(z_g_top + 0.004, inset= 0.052), z_g_top + 0.004),
    (rear_x(0.642,           inset= 0.052), 0.642),
    (rear_x(0.642,           inset=-0.004), 0.642),
]
back_lower_profile = [
    (rear_x(0.304,           inset=-0.004), 0.304),
    (rear_x(0.304,           inset= 0.052), 0.304),
    (rear_x(z_g_bot - 0.004, inset= 0.052), z_g_bot - 0.004),
    (rear_x(z_g_bot - 0.004, inset=-0.004), z_g_bot - 0.004),
]
add_extruded_poly('BackPlateUpper', back_upper_profile, 0.62, (0.0, 0.0, 0.0), mat=M['steel_main'], parent=piv, bevel=0.010)
add_extruded_poly('BackPlateLower', back_lower_profile, 0.60, (0.0, 0.0, 0.0), mat=M['steel_main'], parent=piv, bevel=0.010)

# Clean large dark charcoal-gray panel on the lower rear face (matching the top dark-gray recess blocks, minimal & understated)
lower_dark_panel_profile = [
    (rear_x(0.314,           inset=-0.012), 0.314),
    (rear_x(0.314,           inset= 0.028), 0.314),
    (rear_x(z_g_bot - 0.012, inset= 0.028), z_g_bot - 0.012),
    (rear_x(z_g_bot - 0.012, inset=-0.012), z_g_bot - 0.012),
]
add_extruded_poly('RearLowerDarkRim', lower_dark_panel_profile, 0.46, (0.0, 0.0, 0.0), mat=M['steel_dark'], parent=piv, bevel=0.008)
lower_dark_inner_profile = [
    (rear_x(0.324,           inset=-0.015), 0.324),
    (rear_x(0.324,           inset= 0.022), 0.324),
    (rear_x(z_g_bot - 0.022, inset= 0.022), z_g_bot - 0.022),
    (rear_x(z_g_bot - 0.022, inset=-0.015), z_g_bot - 0.022),
]
add_extruded_poly('RearLowerDarkBlock', lower_dark_inner_profile, 0.41, (0.0, 0.0, 0.0), mat=M['seam_dark'], parent=piv, bevel=0.006)

# 7. FRONT FLUTED STAINLESS-STEEL EMITTER COLLAR + LENS SHROUD + VIVID ELECTRIC CYAN CORE
ez = 0.470
add_cyl('EmitterMount',  0.158, 0.09, (0.20, 0, ez), rot=(0, math.pi/2, 0), mat=M['seam_dark'], segs=36, parent=piv)

# Main fluted collar core + 14 crisp machined stainless-steel longitudinal flutes
add_cyl('EmitterCollarCore', 0.180, 0.155, (0.305, 0, ez), rot=(0, math.pi/2, 0), mat=M['steel_dark'], segs=36, parent=piv, bevel=0.008)
n_flutes = 14
for k in range(n_flutes):
    fa = 2.0 * math.pi * k / n_flutes
    add_box(f'EmitterFlute_{k}', (0.148, 0.036, 0.046),
            (0.305, 0.192 * math.cos(fa), ez + 0.192 * math.sin(fa)),
            rot=(fa, 0, 0), mat=M['steel_bright'], parent=piv, bevel=0.005)

# Smooth brushed-steel stepped front lens barrel shroud
add_cyl('EmitterRingStep', 0.192, 0.026, (0.385, 0, ez), rot=(0, math.pi/2, 0), mat=M['steel_main'], segs=44, parent=piv, bevel=0.006)
add_cyl('EmitterNose',     0.175, 0.150, (0.462, 0, ez), rot=(0, math.pi/2, 0), mat=M['steel_bright'], segs=48, parent=piv, bevel=0.020)

# Deep dark recessed optical cavity
add_cyl('EmitterCavity',   0.142, 0.065, (0.515, 0, ez), rot=(0, math.pi/2, 0), mat=M['bore'], segs=40, parent=piv)
add_torus('EmitterBezel',  0.148, 0.015, (0.536, 0, ez), rot=(0, math.pi/2, 0), mat=M['steel_dark'], parent=piv, maj_seg=44, min_seg=12)

# Vivid electric-cyan outer ring + glowing central orb
cyan_ring = add_torus('CyanRing', 0.118, 0.017, (0.538, 0, ez), rot=(0, math.pi/2, 0), mat=M['cyan_ring'], parent=piv, maj_seg=44, min_seg=14)
cyan_core = add_sphere('CyanCore', 0.058, (0.538, 0, ez), scale=(0.45, 1.0, 1.0), mat=M['cyan_core'], segs=28, rings=18, parent=piv)
cyan_ring.visible_diffuse = False
cyan_core.visible_diffuse = False

muzzle = bpy.data.objects.new('MuzzleTip', None)
muzzle.location = (0.555, 0, ez)
muzzle.parent = piv
scene.collection.objects.link(muzzle)

# ==========================================
# STUDIO THREE-POINT LIGHTING (CLEAN SATIN METALLIC HIGHLIGHTS)
# ==========================================
def add_light(name, energy, loc, rot_deg, size=2.4, color=(1,1,1)):
    ld = bpy.data.lights.new(name=name, type='AREA')
    ld.energy = energy; ld.color = color; ld.size = size
    lo = bpy.data.objects.new(name=name, object_data=ld)
    scene.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)

add_light('KeyLight',   230, (-2.6, -2.8, 4.2), (46, 0, -40), size=2.2, color=(1.0, 0.99, 0.98))
add_light('FillLight',   80, (3.4, -1.8, 2.0),  (64, 0, 58),  size=3.2, color=(0.86, 0.92, 1.0))
add_light('RimLight',   145, (0.6, 3.2, 3.6),   (-40, 0, 172),size=2.0, color=(0.98, 1.0, 1.0))
add_light('SpecStrip',   75, (-1.0, -3.5, 1.5), (74, 0, -15), size=1.6, color=(0.92, 0.96, 1.0))

# ==========================================
# ORTHOGRAPHIC ISOMETRIC CAMERA (1.93:1)
# ==========================================
cam_data = bpy.data.cameras.new('IsoCam')
cam_data.type = 'ORTHO'
cam_data.ortho_scale = 1.48
cam_obj = bpy.data.objects.new('IsoCam', cam_data)
scene.collection.objects.link(cam_obj)
scene.camera = cam_obj

elev = math.asin(1.0 / 1.93)
dist = 8.0
target = Vector((0.0, 0.0, 0.55))
cam_obj.location = target + Vector((0.0, -dist * math.cos(elev), dist * math.sin(elev)))
cam_obj.rotation_euler = (target - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()

def project_1x(pt):
    co = world_to_camera_view(scene, cam_obj, pt)
    return [round(co.x * W1X, 1), round((1.0 - co.y) * H1X, 1)]

frames = [0, 8, 16, 24] if TEST_ONLY else list(range(32))
muzzles = []

for idx in frames:
    yaw_deg = -45.0 - idx * 11.25
    piv.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))
    bpy.context.view_layer.update()
    muzzles.append(project_1x(muzzle.matrix_world.translation))
    scene.render.filepath = os.path.join(OUT_DIR, f'frame_{idx:02d}.png')
    bpy.ops.render.render(write_still=True)

if not TEST_ONLY:
    with open(os.path.join(OUT_DIR, 'muzzles.json'), 'w') as f:
        json.dump(muzzles, f, indent=2)
print(f"[beam_v7] Rendered {len(frames)} frames.")
