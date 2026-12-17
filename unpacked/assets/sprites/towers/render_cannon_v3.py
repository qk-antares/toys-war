import bpy
import bmesh
import math
import os
import sys
import json
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
TEST_ONLY = '--test' in argv

W1X, H1X = 156, 216
OUT_DIR = '/working_dir/c_f447ba6573ca3da6/artifacts/file_generation/ttl=63d/intermediate/blender_cannon_v3'
os.makedirs(OUT_DIR, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 40 if not TEST_ONLY else 32
scene.cycles.use_denoising = False
scene.cycles.max_bounces = 6
scene.cycles.diffuse_bounces = 3
scene.cycles.glossy_bounces = 3
scene.cycles.transparent_max_bounces = 4
scene.render.film_transparent = True
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'

scene.render.resolution_x = W1X * 2
scene.render.resolution_y = H1X * 2
scene.render.resolution_percentage = 100

scene.view_settings.view_transform = 'Filmic'
scene.view_settings.look = 'Medium High Contrast'
scene.view_settings.exposure = 0.08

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

def add_arc_slit(name, radius, z_pos, ang_start_deg, ang_end_deg, tube_r, mat, parent):
    """Short horizontal curved vent grille slot on cylinder surface."""
    curve_data = bpy.data.curves.new(name, type='CURVE')
    curve_data.dimensions = '3D'
    curve_data.bevel_depth = tube_r
    curve_data.bevel_resolution = 4
    curve_data.use_fill_caps = True
    spline = curve_data.splines.new('POLY')
    n_pts = 14
    spline.points.add(n_pts - 1)
    for k in range(n_pts):
        t = k / (n_pts - 1)
        a = math.radians(ang_start_deg + t * (ang_end_deg - ang_start_deg))
        spline.points[k].co = (radius * math.cos(a), radius * math.sin(a), z_pos, 1.0)
    obj = bpy.data.objects.new(name, curve_data)
    scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    obj.parent = parent
    return obj

# Materials matching original cannon.webp
M = {
    'base_plate': make_mat('BasePlate',  (0.32, 0.35, 0.39), metallic=0.58, roughness=0.32),
    'silver':     make_mat('Silver',     (0.46, 0.50, 0.56), metallic=0.70, roughness=0.25, clearcoat=0.20),
    'silver_lt':  make_mat('SilverLt',   (0.58, 0.63, 0.69), metallic=0.65, roughness=0.22, clearcoat=0.30),
    'gunmetal':   make_mat('Gunmetal',   (0.19, 0.21, 0.25), metallic=0.55, roughness=0.32, clearcoat=0.15),
    'dark':       make_mat('Dark',       (0.05, 0.06, 0.07), metallic=0.25, roughness=0.45),
    'vent_black': make_mat('VentBlack',  (0.02, 0.025, 0.03), metallic=0.10, roughness=0.65),
    'bore':       make_mat('Bore',       (0.015, 0.02, 0.025), metallic=0.1, roughness=0.85),
    'white':      make_mat('White',      (0.76, 0.79, 0.82), metallic=0.05, roughness=0.24, clearcoat=0.35),
    'bolt_white': make_mat('BoltWhite',  (0.84, 0.87, 0.90), metallic=0.15, roughness=0.20, clearcoat=0.45),
    'red_warhead':make_mat('RedWarhead', (0.74, 0.03, 0.03), metallic=0.14, roughness=0.15, clearcoat=0.80),
    'red_coil':   make_mat('RedCoil',    (0.60, 0.025, 0.025), metallic=0.32, roughness=0.25, clearcoat=0.30),
    'shell_body': make_mat('ShellBody',  (0.28, 0.31, 0.36), metallic=0.62, roughness=0.26, clearcoat=0.15),
    'shell_fin':  make_mat('ShellFin',   (0.44, 0.48, 0.54), metallic=0.68, roughness=0.22, clearcoat=0.25),
    'yellow':     make_mat('Yellow',     (0.96, 0.60, 0.01), metallic=0.18, roughness=0.20, clearcoat=0.55),
    'yellow_glow':make_mat('YellowGlow', (1.00, 0.86, 0.04), metallic=0.0,  roughness=0.14, emission=(1.00, 0.84, 0.04), emission_strength=1.8),
}

# ==========================================
# STATIONARY BASE
# ==========================================
base_root = bpy.data.objects.new('BaseRoot', None)
scene.collection.objects.link(base_root)

# 1. Wide circular metallic base plate with crisp bevel
add_cyl('BasePlate', 0.56, 0.085, (0, 0, 0.0425), mat=M['base_plate'], segs=56, parent=base_root, bevel=0.020)

# 2. Central glossy off-white cylindrical core tank (z = 0.08..0.71)
add_cyl('CoreTank', 0.305, 0.63, (0, 0, 0.395), mat=M['white'], segs=48, parent=base_root)

# 3. THREE SHORT horizontal BLACK ventilation louver grilles on front-left of white tank
for idx_s, zz in enumerate([0.465, 0.420, 0.375]):
    # Subtle metallic louver lip right above each black slot for realistic grille depth
    add_arc_slit(f'VentLip_{idx_s}', 0.305, zz + 0.008, -142, -106, 0.004, M['silver'], base_root)
    # Crisp dark/black vent slot
    add_arc_slit(f'VentSlit_{idx_s}', 0.307, zz, -142, -106, 0.010, M['vent_black'], base_root)

# 4. Four angled crimson coil-spring legs with bolted foot pads & SINGLE matching gray cylindrical top collar
for i, ang_d in enumerate([-90, 0, 90, 180]):
    a = math.radians(ang_d)
    fx, fy = 0.45 * math.cos(a), 0.45 * math.sin(a)
    add_box(f'FootPad_{i}', (0.19, 0.19, 0.05), (fx, fy, 0.095), rot=(0, 0, a), mat=M['gunmetal'], parent=base_root, bevel=0.012)
    for bx in (-0.068, 0.068):
        for by in (-0.068, 0.068):
            rx = fx + bx*math.cos(a) - by*math.sin(a)
            ry = fy + bx*math.sin(a) + by*math.cos(a)
            add_sphere(f'Bolt_{i}_{bx}_{by}', 0.017, (rx, ry, 0.125), scale=(1,1,0.6), mat=M['bolt_white'], segs=12, rings=8, parent=base_root)

    p0 = Vector((0.44 * math.cos(a), 0.44 * math.sin(a), 0.12))
    p1 = Vector((0.35 * math.cos(a), 0.35 * math.sin(a), 0.69))
    vec = p1 - p0
    rot_q = vec.to_track_quat('Z', 'Y').to_euler()

    # Lower metallic cylindrical socket collar
    add_cyl(f'StrutBot_{i}', 0.075, 0.115, p0 + vec*0.09, rot=rot_q, mat=M['gunmetal'], segs=24, parent=base_root, bevel=0.012)
    # Upper metallic cylindrical collar (SINGLE clean gray cylinder matching the bottom socket, NO extra flange ring)
    add_cyl(f'StrutTop_{i}', 0.075, 0.125, p1 - vec*0.10, rot=rot_q, mat=M['gunmetal'], segs=24, parent=base_root, bevel=0.012)

    # Subtle twin vertical dark-gray hanging lugs flanking the upper collar under yellow ring
    perp = Vector((-math.sin(a), math.cos(a), 0.0))
    for side_s in (-1.0, 1.0):
        ear_pos = (p1 - vec*0.11) + perp * (side_s * 0.082)
        add_cyl(f'FixEar_{i}_{side_s}', 0.024, 0.088, ear_pos, rot=(0, 0, a), mat=M['gunmetal'], segs=16, parent=base_root, bevel=0.007)

    # Inner dark shaft + 11 crisp crimson spring coils cleanly between StrutBot and StrutTop
    add_cyl(f'CoilCore_{i}', 0.042, vec.length*0.76, (p0+p1)/2, rot=rot_q, mat=M['dark'], segs=16, parent=base_root)
    for k in range(11):
        t = 0.21 + 0.57 * (k / 10.0)
        add_torus(f'Coil_{i}_{k}', 0.060, 0.018, p0 + vec*t, rot=rot_q, mat=M['red_coil'], parent=base_root, maj_seg=22, min_seg=10)

# 5. Chunky Golden-Yellow Slotted Turntable Ring (z = 0.67..0.82)
add_cyl('YellowRingBot', 0.455, 0.046, (0, 0, 0.693), mat=M['yellow'], segs=56, parent=base_root, bevel=0.011)
add_cyl('YellowRingTop', 0.455, 0.046, (0, 0, 0.800), mat=M['yellow'], segs=56, parent=base_root, bevel=0.011)
add_cyl('YellowCore',    0.380, 0.090, (0, 0, 0.746), mat=M['dark'],   segs=40, parent=base_root)
for k in range(12):
    a = 2.0 * math.pi * k / 12.0
    add_box(f'YellowLug_{k}', (0.068, 0.075, 0.088), (0.422*math.cos(a), 0.422*math.sin(a), 0.746), rot=(0, 0, a), mat=M['yellow'], parent=base_root)

# ==========================================
# ROTATING UPPER TURRET
# ==========================================
piv = bpy.data.objects.new('TurretPivot', None)
piv.location = (0, 0, 0.815)
scene.collection.objects.link(piv)

# Armored silver dome (crisp slightly flattened hemisphere matching cannon.webp)
add_cyl('DomeSkirt', 0.400, 0.115, (0, 0, 0.058), mat=M['silver_lt'], segs=48, parent=piv)
dome = add_sphere('CannonDome', 0.400, (0, 0, 0.105), scale=(1.0, 1.0, 0.75), mat=M['silver_lt'], segs=56, rings=32, parent=piv)
bm = bmesh.new(); bm.from_mesh(dome.data)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.02], context='VERTS')
bm.to_mesh(dome.data); bm.free()

# Ring of crisp rivets around dome shoulder
for k in range(18):
    a = 2.0 * math.pi * k / 18.0
    add_sphere(f'DomeRivet_{k}', 0.016, (0.372*math.cos(a), 0.372*math.sin(a), 0.215), mat=M['silver'], segs=10, rings=8, parent=piv)

# Top dark circular hatch + 2 rear triangular hinge brackets + front latch
add_cyl('TopHatchRim', 0.228, 0.036, (-0.02, 0, 0.382), mat=M['gunmetal'], segs=36, parent=piv, bevel=0.012)
add_sphere('TopHatchCap', 0.218, (-0.02, 0, 0.382), scale=(1.0, 1.0, 0.16), mat=M['gunmetal'], segs=36, rings=14, parent=piv)
add_box('Hinge1', (0.088, 0.050, 0.064), (-0.215,  0.075, 0.415), rot=(0, -0.25, 0), mat=M['gunmetal'], parent=piv, bevel=0.010)
add_box('Hinge2', (0.088, 0.050, 0.064), (-0.215, -0.075, 0.415), rot=(0, -0.25, 0), mat=M['gunmetal'], parent=piv, bevel=0.010)
add_box('Latch',  (0.068, 0.068, 0.040), ( 0.178,  0.000, 0.412), mat=M['gunmetal'], parent=piv, bevel=0.008)

# Front chunky rectangular dark-gray gun mantlet
add_box('Mantlet', (0.21, 0.35, 0.275), (0.315, 0, 0.155), mat=M['gunmetal'], parent=piv, bevel=0.016)
add_box('MantletSlot', (0.06, 0.185, 0.18), (0.405, 0, 0.145), mat=M['dark'], parent=piv)

# ==========================================
# GLOWING YELLOW HEADLAMP WITH CLEAN UPPER VISOR ("帽沿儿")
# ==========================================
lamp_piv = bpy.data.objects.new('LampGroup', None)
lamp_piv.location = (0.315, 0, 0.335)
lamp_piv.parent = piv
scene.collection.objects.link(lamp_piv)

add_sphere('LampBack', 0.098, (-0.008, 0, 0.005), scale=(1.12, 1.02, 1.02), mat=M['silver'], segs=24, rings=16, parent=lamp_piv)
add_torus('LampBezel', 0.090, 0.015, (0.050, 0, -0.004), rot=(0, math.pi/2, 0), mat=M['gunmetal'], parent=lamp_piv, maj_seg=28)
lamp_lens = add_sphere('LampLens', 0.088, (0.064, 0, -0.008), scale=(0.66, 1.02, 0.94), mat=M['yellow_glow'], segs=24, rings=14, parent=lamp_piv)
lamp_lens.visible_glossy = False
lamp_lens.visible_diffuse = False

bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.104, depth=0.105, location=(0.056, 0, 0.022), rotation=(0, math.pi/2 - 0.10, 0))
visor = bpy.context.active_object
visor.name = 'LampVisor'
bm = bmesh.new(); bm.from_mesh(visor.data)
bmesh.ops.delete(bm, geom=[f for f in bm.faces if abs(f.normal.z) > 0.8], context='FACES_ONLY')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.x > -0.012], context='VERTS')
bm.to_mesh(visor.data); bm.free()
solid = visor.modifiers.new('Solidify', 'SOLIDIFY')
solid.thickness = 0.018
solid.offset = 0.0
visor.data.materials.append(M['silver_lt'])
set_smooth(visor)
visor.parent = lamp_piv

# Chunky stepped brushed-silver cannon barrel + deep dark bore
add_cyl('BarrelRear',  0.114, 0.17, (0.425, 0, 0.145), rot=(0, math.pi/2, 0), mat=M['silver_lt'], segs=36, parent=piv, bevel=0.014)
add_cyl('BarrelFront', 0.126, 0.17, (0.565, 0, 0.145), rot=(0, math.pi/2, 0), mat=M['silver_lt'], segs=36, parent=piv, bevel=0.018)
add_cyl('BarrelBore',  0.074, 0.06, (0.640, 0, 0.145), rot=(0, math.pi/2, 0), mat=M['bore'], segs=28, parent=piv)

# ==========================================
# SYMMETRICAL 3+3 SIDE ARTILLERY SHELLS (NO gray block! Directly mounted gray finned shells + red warheads)
# ==========================================
shell_positions = [
    (-0.150, 0.355, 0.258),  # rear (highest — red warhead peeks cleanly over far dome edge too)
    (-0.042, 0.398, 0.172),  # middle
    ( 0.068, 0.415, 0.095),  # front (lowest, clears yellow turntable ring cleanly)
]

for side_name, side_sign in [('L', -1.0), ('R', 1.0)]:
    for k, (sx, sy_abs, sz) in enumerate(shell_positions):
        sy = side_sign * sy_abs
        shell_piv = bpy.data.objects.new(f'ShellPiv_{side_name}_{k}', None)
        shell_piv.location = (sx, sy, sz)
        # Tilt slightly outward along dome flank and slightly rearward
        shell_piv.rotation_euler = (side_sign * math.radians(-11.0), math.radians(-8.0), 0.0)
        shell_piv.parent = piv
        scene.collection.objects.link(shell_piv)

        # Gray metallic cylindrical shell body
        body_h = 0.128 if k < 2 else 0.105
        body_z = -body_h * 0.5
        add_cyl(f'ShellBody_{side_name}_{k}', 0.046, body_h, (0, 0, body_z), mat=M['shell_body'], segs=24, parent=shell_piv, bevel=0.008)

        # Aerodynamic guide ribs / longitudinal strakes ("导流条") around the gray shell body
        for f_idx in range(4):
            fa = math.radians(45 + f_idx * 90)
            fx_r = 0.044 * math.cos(fa)
            fy_r = 0.044 * math.sin(fa)
            add_box(f'ShellFin_{side_name}_{k}_{f_idx}', (0.015, 0.012, body_h * 0.78),
                    (fx_r, fy_r, body_z - 0.004), rot=(0, 0, fa), mat=M['shell_fin'], parent=shell_piv, bevel=0.0025)

        # Crisp metallic driving band / collar ring below red warhead
        add_torus(f'ShellBand_{side_name}_{k}', 0.048, 0.007, (0, 0, -0.006), mat=M['silver_lt'], parent=shell_piv, maj_seg=22, min_seg=8)
        # Small rear base cap on bottom of shell
        add_cyl(f'ShellBase_{side_name}_{k}', 0.040, 0.016, (0, 0, -body_h - 0.004), mat=M['gunmetal'], segs=20, parent=shell_piv, bevel=0.004)

        # Glossy crimson-red rounded ogive warhead tip on top
        add_sphere(f'ShellTip_{side_name}_{k}', 0.052, (0, 0, 0.022), scale=(1.0, 1.0, 1.15), mat=M['red_warhead'], segs=24, rings=16, parent=shell_piv)

muzzle = bpy.data.objects.new('MuzzleTip', None)
muzzle.location = (0.655, 0, 0.145)
muzzle.parent = piv
scene.collection.objects.link(muzzle)

# ==========================================
# LIGHTING & CAMERA (1.93:1 Orthographic Isometric)
# ==========================================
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

add_light('KeyLight',  215, (-2.8, -3.0, 4.2), (48, 0, -40), size=2.6, color=(1.0, 0.99, 0.96))
add_light('FillLight',  70, (3.4, -1.8, 1.8),  (68, 0, 58),  size=3.5, color=(0.86, 0.92, 1.0))
add_light('RimLight',  115, (0.8, 3.4, 3.8),   (-42, 0, 170),size=2.2, color=(1.0, 1.0, 1.0))

cam_data = bpy.data.cameras.new('IsoCam')
cam_data.type = 'ORTHO'
cam_data.ortho_scale = 1.88
cam_obj = bpy.data.objects.new('IsoCam', cam_data)
scene.collection.objects.link(cam_obj)
scene.camera = cam_obj

elev = math.asin(1.0 / 1.93)
dist = 8.0
target = Vector((0.0, 0.0, 0.69))
cam_obj.location = target + Vector((0.0, -dist * math.cos(elev), dist * math.sin(elev)))
cam_obj.rotation_euler = (target - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()

def project_1x(pt):
    co = world_to_camera_view(scene, cam_obj, pt)
    return [round(co.x * W1X, 1), round((1.0 - co.y) * H1X, 1)]

frames = [0] if TEST_ONLY else list(range(32))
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
print(f"[cannon_v3] Rendered {len(frames)} frames.")
