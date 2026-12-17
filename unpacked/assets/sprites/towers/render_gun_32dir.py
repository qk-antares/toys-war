import bpy
import bmesh
import math
import os
import sys
import json
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
TEST_ONLY = '--test' in argv
OUT_DIR = '/working_dir/c_f447ba6573ca3da6/artifacts/file_generation/ttl=63d/intermediate/blender_gun'
os.makedirs(OUT_DIR, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 48 if not TEST_ONLY else 32
scene.cycles.use_denoising = False
scene.cycles.max_bounces = 6
scene.cycles.diffuse_bounces = 3
scene.cycles.glossy_bounces = 3
scene.cycles.transmission_bounces = 4
scene.cycles.transparent_max_bounces = 4
scene.render.film_transparent = True
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'

scene.render.resolution_x = 318
scene.render.resolution_y = 400
scene.render.resolution_percentage = 100

# Rich, crisp 2009 pre-rendered toy miniature color management
scene.view_settings.view_transform = 'Filmic'
scene.view_settings.look = 'Medium High Contrast'
scene.view_settings.exposure = 0.05

def make_mat(name, color, metallic=0.0, roughness=0.3, specular=0.5, clearcoat=0.0, alpha=1.0, transmission=0.0):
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
    return mat

# Deep, faithful 2009 gun.webp materials
mat_steel_blue = make_mat('SteelBlue', (0.14, 0.29, 0.40), metallic=0.28, roughness=0.30, clearcoat=0.25)
mat_foot_dark  = make_mat('FootDark',  (0.08, 0.10, 0.13), metallic=0.18, roughness=0.42)
mat_gear_gold  = make_mat('GearGold',  (0.76, 0.50, 0.02), metallic=0.45, roughness=0.24, clearcoat=0.35)
mat_facemask   = make_mat('Facemask',  (0.18, 0.21, 0.25), metallic=0.52, roughness=0.32)
mat_cavity     = make_mat('Cavity',    (0.03, 0.035, 0.045), metallic=0.05, roughness=0.88)
mat_rivet      = make_mat('Rivet',     (0.68, 0.73, 0.78), metallic=0.12, roughness=0.20, clearcoat=0.45)
mat_pedestal   = make_mat('Pedestal',  (0.10, 0.12, 0.15), metallic=0.45, roughness=0.38)
mat_silver     = make_mat('Silver',    (0.42, 0.46, 0.52), metallic=0.72, roughness=0.25, clearcoat=0.20)
mat_silver_lt  = make_mat('SilverLt',  (0.50, 0.55, 0.61), metallic=0.75, roughness=0.22, clearcoat=0.25)
mat_vent_dark  = make_mat('VentDark',  (0.03, 0.035, 0.045), metallic=0.25, roughness=0.55)
mat_gold_ring  = make_mat('GoldRing',  (0.82, 0.56, 0.03), metallic=0.70, roughness=0.22, clearcoat=0.30)
mat_mag_cyan   = make_mat('MagCyan',   (0.24, 0.48, 0.65), metallic=0.22, roughness=0.26, clearcoat=0.30)
mat_mag_rib    = make_mat('MagRib',    (0.18, 0.34, 0.46), metallic=0.30, roughness=0.32)
mat_knob_gray  = make_mat('KnobGray',  (0.24, 0.27, 0.31), metallic=0.52, roughness=0.30)

mat_marbles = [
    make_mat('MarbleRed',    (0.82, 0.04, 0.04), metallic=0.05, roughness=0.10, clearcoat=0.85),
    make_mat('MarbleBlue',   (0.06, 0.28, 0.82), metallic=0.05, roughness=0.10, clearcoat=0.85),
    make_mat('MarbleGreen',  (0.10, 0.64, 0.12), metallic=0.05, roughness=0.10, clearcoat=0.85),
    make_mat('MarbleYellow', (0.90, 0.68, 0.02), metallic=0.05, roughness=0.10, clearcoat=0.85),
]

def make_helmet_mat():
    mat = bpy.data.materials.new(name='HelmetDome')
    mat.use_nodes = True
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    bsdf = nodes.get('Principled BSDF')
    bsdf.inputs['Metallic'].default_value = 0.10
    bsdf.inputs['Roughness'].default_value = 0.20
    bsdf.inputs['Clearcoat'].default_value = 0.55
    bsdf.inputs['Clearcoat Roughness'].default_value = 0.10

    tex_coord = nodes.new('ShaderNodeTexCoord')
    mapping = nodes.new('ShaderNodeMapping')
    mapping.inputs['Rotation'].default_value = (0.0, 0.0, math.radians(-33.0))
    links.new(tex_coord.outputs['Object'], mapping.inputs['Vector'])

    sep = nodes.new('ShaderNodeSeparateXYZ')
    links.new(mapping.outputs['Vector'], sep.inputs['Vector'])

    abs_x = nodes.new('ShaderNodeMath')
    abs_x.operation = 'ABSOLUTE'
    links.new(sep.outputs['X'], abs_x.inputs[0])

    ramp = nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.interpolation = 'CONSTANT'
    e0 = ramp.color_ramp.elements[0]
    e0.position = 0.0
    e0.color = (0.60, 0.015, 0.02, 1.0)
    e1 = ramp.color_ramp.elements[1]
    e1.position = 0.072
    e1.color = (0.66, 0.71, 0.77, 1.0)
    e2 = ramp.color_ramp.elements.new(0.112)
    e2.color = (0.60, 0.015, 0.02, 1.0)
    e3 = ramp.color_ramp.elements.new(0.138)
    e3.color = (0.66, 0.71, 0.77, 1.0)

    links.new(abs_x.outputs['Value'], ramp.inputs['Fac'])
    links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    return mat

mat_helmet = make_helmet_mat()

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
        b = obj.modifiers.new('Bevel', 'BEVEL')
        b.width = bevel
        b.segments = 3
    set_smooth(obj)
    if parent: obj.parent = parent
    return obj

def add_sphere(name, r, loc, scale=(1,1,1), mat=None, segs=36, rings=24, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=rings, radius=r, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    if mat: obj.data.materials.append(mat)
    set_smooth(obj)
    if parent: obj.parent = parent
    return obj

def make_gear(name, r_outer, r_inner, thickness, teeth=8, mat=None, loc=(0,0,0), rot=(0,0,0), parent=None):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    steps = teeth * 4
    r_hole = r_inner * 0.42
    hf = thickness / 2.0
    outer_f, outer_b, inner_f, inner_b = [], [], [], []
    for i in range(steps):
        ang = 2.0 * math.pi * i / steps
        rad = r_outer if (i % 4) in (1, 2) else r_inner
        x, y = rad * math.cos(ang), rad * math.sin(ang)
        xh, yh = r_hole * math.cos(ang), r_hole * math.sin(ang)
        outer_f.append(bm.verts.new((x, y, hf)))
        outer_b.append(bm.verts.new((x, y, -hf)))
        inner_f.append(bm.verts.new((xh, yh, hf)))
        inner_b.append(bm.verts.new((xh, yh, -hf)))
    for i in range(steps):
        j = (i + 1) % steps
        bm.faces.new((outer_f[i], outer_f[j], inner_f[j], inner_f[i]))
        bm.faces.new((inner_b[i], inner_b[j], outer_b[j], outer_b[i]))
        bm.faces.new((outer_b[i], outer_b[j], outer_f[j], outer_f[i]))
        bm.faces.new((inner_f[i], inner_f[j], inner_b[j], inner_b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = rot
    if mat: obj.data.materials.append(mat)
    b = obj.modifiers.new('Bevel', 'BEVEL')
    b.width = 0.008
    b.segments = 2
    set_smooth(obj)
    if parent: obj.parent = parent
    return obj

# ==========================================
# STATIONARY HELMET BASE
# ==========================================
base_root = bpy.data.objects.new('BaseRoot', None)
scene.collection.objects.link(base_root)

add_cyl('BaseRing', 0.47, 0.14, (0, 0, 0.19), mat=mat_steel_blue, segs=48, parent=base_root, bevel=0.025)

for i, ang_deg in enumerate([-90, 0, 90, 180]):
    ang = math.radians(ang_deg)
    lx, ly = 0.45 * math.cos(ang), 0.45 * math.sin(ang)
    add_cyl(f'Foot_{i}', 0.095, 0.10, (lx, ly, 0.05), mat=mat_foot_dark, segs=24, parent=base_root, bevel=0.015)
    add_cyl(f'Leg_{i}', 0.108, 0.25, (lx, ly, 0.20), mat=mat_steel_blue, segs=24, parent=base_root, bevel=0.025)
    gx, gy = 0.545 * math.cos(ang), 0.545 * math.sin(ang)
    gear_rot = (math.pi/2, 0.0, ang - math.pi/2)
    make_gear(f'Gear_{i}', r_outer=0.095, r_inner=0.068, thickness=0.044, teeth=8,
              mat=mat_gear_gold, loc=(gx, gy, 0.20), rot=gear_rot, parent=base_root)

# Dark inner face cavity clearly visible behind the facemask bars!
add_cyl('FaceCavity', 0.46, 0.34, (0, 0, 0.38), mat=mat_cavity, segs=40, parent=base_root)

# Glossy White Football Helmet Dome (cut front face opening cleanly so dark cavity shows behind grille!)
dome = add_sphere('HelmetDome', 0.50, (0, 0, 0.46), scale=(1.0, 1.0, 0.96), mat=mat_helmet, segs=64, rings=36, parent=base_root)
bm = bmesh.new()
bm.from_mesh(dome.data)
# Cut out the front lower visor opening (z < 0.02 in local dome coords -> z < 0.48 world, for front hemisphere y < 0.12)
to_del = [v for v in bm.verts if (v.co.z < -0.14) or (v.co.z < 0.025 and v.co.y < 0.08)]
bmesh.ops.delete(bm, geom=to_del, context='VERTS')
bm.to_mesh(dome.data)
bm.free()

# Subtle rim along the visor cutout edge
add_sphere('LeftRivet', 0.055, (-0.43, -0.22, 0.48), scale=(0.6, 1.0, 1.0), mat=mat_rivet, parent=base_root)

# Chunky Dark-Gray Facemask Grille (3 horizontal curved bars + 6 vertical struts)
def add_arc_bar(name, radius, z_pos, ang_start_deg, ang_end_deg, tube_r, mat, parent):
    curve_data = bpy.data.curves.new(name, type='CURVE')
    curve_data.dimensions = '3D'
    curve_data.bevel_depth = tube_r
    curve_data.bevel_resolution = 6
    spline = curve_data.splines.new('POLY')
    n_pts = 32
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

for k, (zp, rad) in enumerate([(0.26, 0.508), (0.35, 0.525), (0.44, 0.522)]):
    add_arc_bar(f'MaskH_{k}', rad, zp, -172, 18, 0.023, mat_facemask, base_root)

for k, ang_d in enumerate([-150, -118, -86, -54, -22, 10]):
    a = math.radians(ang_d)
    r_bar = 0.520
    add_cyl(f'MaskV_{k}', 0.021, 0.20, (r_bar*math.cos(a), r_bar*math.sin(a), 0.35), mat=mat_facemask, segs=16, parent=base_root)

# Dark-gray circular swivel pedestal on top of dome
add_cyl('SwivelBase', 0.175, 0.14, (0, 0, 0.94), mat=mat_pedestal, segs=36, parent=base_root, bevel=0.015)

# ==========================================
# ROTATING UPPER TURRET ASSEMBLY
# ==========================================
turret_pivot = bpy.data.objects.new('TurretPivot', None)
turret_pivot.location = (0, 0, 1.08)
scene.collection.objects.link(turret_pivot)

add_cyl('TurretNeck', 0.125, 0.16, (0, 0, 0.02), mat=mat_pedestal, segs=28, parent=turret_pivot)
add_cyl('GunBody', 0.175, 0.44, (-0.04, 0, 0.15), rot=(0, math.pi/2, 0), mat=mat_silver, segs=40, parent=turret_pivot, bevel=0.02)
add_sphere('GunRearCap', 0.175, (-0.26, 0, 0.15), scale=(0.75, 1.0, 1.0), mat=mat_silver, segs=32, rings=20, parent=turret_pivot)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0, 0.32))
sight = bpy.context.active_object
sight.name = 'GunSight'
sight.scale = (0.14, 0.08, 0.05)
sight.data.materials.append(mat_silver_lt)
b = sight.modifiers.new('Bevel', 'BEVEL'); b.width = 0.015; b.segments = 2
set_smooth(sight)
sight.parent = turret_pivot

bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=0.175, radius2=0.125, depth=0.14, location=(0.24, 0, 0.15), rotation=(0, math.pi/2, 0))
nose = bpy.context.active_object
nose.name = 'GunNose'
nose.data.materials.append(mat_silver)
set_smooth(nose)
nose.parent = turret_pivot

for k in range(12):
    ang = 2.0 * math.pi * k / 12.0
    vy = 0.152 * math.cos(ang)
    vz = 0.15 + 0.152 * math.sin(ang)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.23, vy, vz))
    v = bpy.context.active_object
    v.name = f'Vent_{k}'
    v.scale = (0.11, 0.022, 0.022)
    v.rotation_euler = (ang, 0.32, 0.0)
    v.data.materials.append(mat_vent_dark)
    v.parent = turret_pivot

add_cyl('GoldCollar', 0.132, 0.085, (0.33, 0, 0.15), rot=(0, math.pi/2, 0), mat=mat_gold_ring, segs=36, parent=turret_pivot, bevel=0.018)
add_cyl('BarrelMid', 0.102, 0.18, (0.44, 0, 0.15), rot=(0, math.pi/2, 0), mat=mat_silver_lt, segs=36, parent=turret_pivot, bevel=0.012)
add_cyl('BarrelTip', 0.118, 0.13, (0.56, 0, 0.15), rot=(0, math.pi/2, 0), mat=mat_silver_lt, segs=36, parent=turret_pivot, bevel=0.018)
add_cyl('BarrelBore', 0.068, 0.06, (0.61, 0, 0.15), rot=(0, math.pi/2, 0), mat=mat_vent_dark, segs=28, parent=turret_pivot)

muzzle_empty = bpy.data.objects.new('MuzzleTip', None)
muzzle_empty.location = (0.63, 0, 0.15)
muzzle_empty.parent = turret_pivot
scene.collection.objects.link(muzzle_empty)

marble_patterns = [
    [0, 1, 2, 3, 0, 1],
    [1, 2, 3, 0, 2, 3],
    [3, 0, 1, 2, 1, 0],
]

for side_idx, sy in enumerate([-0.30, 0.30]):
    add_cyl(f'MagStrut_{side_idx}', 0.065, 0.14, (-0.04, sy * 0.55, 0.14), rot=(math.pi/2, 0, 0), mat=mat_pedestal, segs=20, parent=turret_pivot)
    add_cyl(f'MagBot_{side_idx}', 0.148, 0.045, (-0.04, sy, -0.04), mat=mat_mag_cyan, segs=32, parent=turret_pivot, bevel=0.012)
    add_cyl(f'MagTop_{side_idx}', 0.148, 0.050, (-0.04, sy, 0.36), mat=mat_mag_cyan, segs=32, parent=turret_pivot, bevel=0.014)
    for k in range(6):
        a = 2.0 * math.pi * k / 6.0 + 0.25
        add_cyl(f'MagBar_{side_idx}_{k}', 0.014, 0.38, (-0.04 + 0.136*math.cos(a), sy + 0.136*math.sin(a), 0.16),
                mat=mat_mag_rib, segs=10, parent=turret_pivot)
    for hz in [0.09, 0.23]:
        bpy.ops.mesh.primitive_torus_add(major_radius=0.138, minor_radius=0.012, location=(-0.04, sy, hz))
        tr = bpy.context.active_object
        tr.name = f'MagRing_{side_idx}_{hz:.2f}'
        tr.data.materials.append(mat_mag_rib)
        set_smooth(tr)
        tr.parent = turret_pivot
    add_cyl(f'MagCore_{side_idx}', 0.060, 0.35, (-0.04, sy, 0.16), mat=mat_pedestal, segs=16, parent=turret_pivot)
    for tier, tz in enumerate([0.29, 0.16, 0.03]):
        pat = marble_patterns[(tier + side_idx) % 3]
        for k in range(6):
            a = 2.0 * math.pi * k / 6.0 + tier * 0.35
            mx = -0.04 + 0.090 * math.cos(a)
            my = sy + 0.090 * math.sin(a)
            add_sphere(f'Marble_{side_idx}_{tier}_{k}', 0.058, (mx, my, tz), mat=mat_marbles[pat[k]], segs=18, rings=12, parent=turret_pivot)
    add_cyl(f'KnobStem_{side_idx}', 0.048, 0.09, (-0.04, sy, 0.42), mat=mat_pedestal, segs=20, parent=turret_pivot)
    add_cyl(f'KnobCap_{side_idx}', 0.090, 0.065, (-0.04, sy, 0.48), mat=mat_knob_gray, segs=28, parent=turret_pivot, bevel=0.018)

# ==========================================
# BALANCED STUDIO LIGHTING (Rich 3D Spherical Shading)
# ==========================================
world = bpy.data.worlds.new('ToyWorld')
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get('Background')
bg.inputs['Color'].default_value = (0.55, 0.62, 0.72, 1.0)
bg.inputs['Strength'].default_value = 0.28

def add_light(name, ltype, energy, loc, rot_deg, size=2.0, color=(1,1,1)):
    ld = bpy.data.lights.new(name=name, type=ltype)
    ld.energy = energy
    ld.color = color
    if ltype == 'AREA':
        ld.size = size
    lo = bpy.data.objects.new(name=name, object_data=ld)
    scene.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    return lo

add_light('KeyLight', 'AREA', 210, (-2.8, -3.0, 4.0), (48, 0, -40), size=2.6, color=(1.0, 0.99, 0.96))
add_light('FillLight', 'AREA', 65, (3.4, -1.8, 1.8), (68, 0, 58), size=3.5, color=(0.82, 0.90, 1.0))
add_light('RimLight', 'AREA', 110, (0.8, 3.4, 3.8), (-42, 0, 170), size=2.2, color=(1.0, 1.0, 1.0))

# ==========================================
# ORTHOGRAPHIC ISOMETRIC CAMERA (1.93:1)
# ==========================================
cam_data = bpy.data.cameras.new('IsoCam')
cam_data.type = 'ORTHO'
cam_data.ortho_scale = 1.88
cam_obj = bpy.data.objects.new('IsoCam', cam_data)
scene.collection.objects.link(cam_obj)
scene.camera = cam_obj

elev = math.asin(1.0 / 1.93)
dist = 8.0
target = Vector((0.0, 0.0, 0.78))
cam_obj.location = target + Vector((0.0, -dist * math.cos(elev), dist * math.sin(elev)))
direction = target - cam_obj.location
cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()

from bpy_extras.object_utils import world_to_camera_view
def project_1x(pt):
    co = world_to_camera_view(scene, cam_obj, pt)
    return [round(co.x * 159.0, 1), round((1.0 - co.y) * 200.0, 1)]

frames_to_render = [0] if TEST_ONLY else list(range(32))
muzzles = []

for idx in frames_to_render:
    yaw_deg = -45.0 - idx * 11.25
    turret_pivot.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))
    bpy.context.view_layer.update()

    muzzles.append(project_1x(muzzle_empty.matrix_world.translation))
    scene.render.filepath = os.path.join(OUT_DIR, f'frame_{idx:02d}.png')
    bpy.ops.render.render(write_still=True)

if not TEST_ONLY:
    with open(os.path.join(OUT_DIR, 'muzzles.json'), 'w') as f:
        json.dump(muzzles, f, indent=2)
print("Rendered frames:", len(frames_to_render))
