"""
ep14_cold_start_engine.py — EP14 Director's Cut: Cara Manasin Motor Pagi Hari? Jangan Langsung Geber!
Visual Engine v2 (Blender 4.2.16 LTS, Deep Indigo #261A66 + Rim Orange #EF5F18, Zero Character)

18 Dynamic Scenes across 5 Distinct 3D Sets + Brand Outro (2172 frames @ 30fps = 72.40s):
  - Set 1 (X=0):  3D Motorcycle in Reflective Morning Garage + Stopwatch 10:00 + Exhaust Smoke
  - Set 2 (X=12): Cockpit Macro (Starter Button, Twistable Throttle Grip, RPM & Fuel Dashboard)
  - Set 3 (X=24): Organic 4-Stroke Cutaway Engine (Oil Sump, Pump Gears, Rising Oil, Sparks, Spark Plug)
  - Set 4 (X=36): EFI ECU Module + Signal Pulses + Fuel Injector Mist + Uneven Heat Cylinder
  - Set 5 (X=48): Morning Asphalt Road Cruising Scene (Spinning Wheels + Scrolling Lane Dashes)
  - Outro (X=60): @janganpanikdulu 3D Brand Lockup
"""

import math
import os
import sys

import bpy
import bmesh
from mathutils import Vector, Matrix

PIPELINE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PIPELINE_DIR not in sys.path:
    sys.path.insert(0, PIPELINE_DIR)

import jpd_studio as jpd

FPS = 30
TOTAL_FRAMES = 2172  # 72.40s


def smooth_step(t):
    t = max(0.0, min(1.0, float(t)))
    return t * t * (3.0 - 2.0 * t)


def lerp(a, b, t):
    return a + (b - a) * max(0.0, min(1.0, float(t)))


def lerp_vec(v0, v1, t):
    u = max(0.0, min(1.0, float(t)))
    return tuple(v0[i] + (v1[i] - v0[i]) * u for i in range(3))


def make_beveled_box(name, size_xyz, loc_xyz, rot_deg=(0.0, 0.0, 0.0), bevel_w=0.010, mat=None, col="Scene_Parts"):
    bpy.ops.mesh.primitive_cube_add(
        size=1.0,
        location=loc_xyz,
        rotation=tuple(math.radians(a) for a in rot_deg),
    )
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size_xyz
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    jpd.link_to_collection(obj, col)
    if bevel_w > 0:
        jpd.add_bevel(obj, width=bevel_w, segments=3)
    else:
        jpd.shade_smooth(obj)
    if mat:
        jpd.assign_material(obj, mat)
    return obj


def make_cylinder(name, radius, depth, loc_xyz, rot_deg=(0.0, 0.0, 0.0), verts=36, bevel_w=0.006, mat=None, col="Scene_Parts"):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=verts,
        radius=radius,
        depth=depth,
        location=loc_xyz,
        rotation=tuple(math.radians(a) for a in rot_deg),
    )
    obj = bpy.context.active_object
    obj.name = name
    jpd.link_to_collection(obj, col)
    if bevel_w > 0:
        jpd.add_bevel(obj, width=bevel_w, segments=2)
    else:
        jpd.shade_smooth(obj)
    if mat:
        jpd.assign_material(obj, mat)
    return obj


def make_torus(name, major_r, minor_r, loc_xyz, rot_deg=(90.0, 0.0, 0.0), maj_seg=48, min_seg=18, mat=None, col="Scene_Parts"):
    bpy.ops.mesh.primitive_torus_add(
        major_radius=major_r,
        minor_radius=minor_r,
        major_segments=maj_seg,
        minor_segments=min_seg,
        location=loc_xyz,
        rotation=tuple(math.radians(a) for a in rot_deg),
    )
    obj = bpy.context.active_object
    obj.name = name
    jpd.link_to_collection(obj, col)
    jpd.shade_smooth(obj)
    if mat:
        jpd.assign_material(obj, mat)
    return obj


def make_sphere(name, radius, loc_xyz, scale_xyz=(1.0, 1.0, 1.0), segs=20, rings=14, mat=None, col="Scene_Parts"):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=rings, radius=radius, location=loc_xyz)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale_xyz
    jpd.link_to_collection(obj, col)
    jpd.shade_smooth(obj)
    if mat:
        jpd.assign_material(obj, mat)
    return obj


def make_step_badge(name, num_str, loc_xyz, mats, col="JPD_Callouts"):
    """Create a crisp 3D Signal Orange rounded badge with white step number."""
    root = bpy.data.objects.new(name, None)
    root.location = loc_xyz
    jpd.link_to_collection(root, col)

    pill = make_cylinder(
        f"{name}_Pill", 0.145, 0.045, (0.0, 0.0, 0.0), rot_deg=(90.0, 0.0, 0.0),
        verts=36, bevel_w=0.010, mat=mats["orange_paint"], col=col
    )
    pill.parent = root

    ring = make_torus(
        f"{name}_Rim", 0.150, 0.010, (0.0, -0.005, 0.0), rot_deg=(90.0, 0.0, 0.0),
        mat=mats["white_ui"], col=col
    )
    ring.parent = root

    txt = jpd.create_3d_text(
        name=f"{name}_Num", text=str(num_str), location=(0.0, -0.028, -0.006),
        rotation_deg=(90.0, 0.0, 0.0), size=0.165, extrude=0.014, bevel_depth=0.003,
        color_preset="clean_white_ui", collection=col
    )
    txt.parent = root
    return root


def make_gear(name, radius=0.088, thickness=0.045, teeth=10, loc_xyz=(0, 0, 0), mat=None, col="Set3_Engine"):
    bm = bmesh.new()
    pts = []
    steps = teeth * 4
    for i in range(steps):
        ang = (2.0 * math.pi * i) / steps
        r = radius if (i % 4) in (1, 2) else radius * 0.78
        pts.append((r * math.cos(ang), -thickness * 0.5, r * math.sin(ang)))
    verts = [bm.verts.new(p) for p in pts]
    face = bm.faces.new(verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ret = bmesh.ops.extrude_face_region(bm, geom=[face])
    ext_v = [g for g in ret["geom"] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=ext_v, vec=(0.0, thickness, 0.0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc_xyz
    jpd.link_to_collection(obj, col)
    jpd.add_bevel(obj, width=0.003, segments=2)
    if mat:
        jpd.assign_material(obj, mat)
    return obj


def make_cam_lobe(name, base_r=0.062, lobe_lift=0.050, thickness=0.052, loc_xyz=(0, 0, 0), mat=None, col="Set3_Engine"):
    bm = bmesh.new()
    segs = 36
    pts = []
    for i in range(segs):
        ang = 2.0 * math.pi * i / segs
        lift = max(0.0, -math.cos(ang)) ** 3 * lobe_lift
        r = base_r + lift
        pts.append((-thickness * 0.5, r * math.sin(ang), r * math.cos(ang)))
    verts = [bm.verts.new(p) for p in pts]
    face = bm.faces.new(verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ret = bmesh.ops.extrude_face_region(bm, geom=[face])
    ext_v = [g for g in ret["geom"] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=ext_v, vec=(thickness, 0.0, 0.0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc_xyz
    jpd.link_to_collection(obj, col)
    jpd.add_bevel(obj, width=0.004, segments=2)
    if mat:
        jpd.assign_material(obj, mat)
    return obj


def build_motorcycle(prefix, root_loc, mats, col_name, kickstand=True):
    """
    Build a sleek sporty Indonesian scooter/underbone motorcycle facing -X (ground Z=0).
    Returns dict with wheel pivots, exhaust tip, and headlight glow refs.
    """
    bike = bpy.data.objects.new(f"{prefix}_Root", None)
    bike.location = root_loc
    jpd.link_to_collection(bike, col_name)

    def _build_wheel(wname, wx, minor_r):
        wp = bpy.data.objects.new(f"{prefix}_{wname}_Pivot", None)
        wp.location = (wx, 0.0, 0.31)
        jpd.link_to_collection(wp, col_name)
        wp.parent = bike

        # Tire touching Z=0 (0.31 - (0.255 + 0.055) = 0)
        tire = make_torus(f"{prefix}_{wname}_Tire", 0.31 - minor_r, minor_r, (0, 0, 0), mat=mats["rubber"], col=col_name)
        tire.parent = wp

        rim_ring = make_torus(f"{prefix}_{wname}_Rim", 0.21, 0.022, (0, 0, 0), mat=mats["dark_alloy"], col=col_name)
        rim_ring.parent = wp

        hub = make_cylinder(f"{prefix}_{wname}_Hub", 0.062, 0.13, (0, 0, 0), rot_deg=(90, 0, 0), bevel_w=0.005, mat=mats["brushed_steel"], col=col_name)
        hub.parent = wp

        for sidx in range(5):
            ang = sidx * (360.0 / 5.0)
            rad = math.radians(ang)
            spoke = make_beveled_box(
                f"{prefix}_{wname}_Spoke_{sidx}", (0.026, 0.026, 0.19),
                (0.11 * math.sin(rad), 0.0, 0.11 * math.cos(rad)),
                rot_deg=(0.0, -ang, 0.0), bevel_w=0.004, mat=mats["dark_alloy"], col=col_name
            )
            spoke.parent = wp

        # Ventilated brake disc + Signal Orange brake caliper on front/camera side (Y=-0.065)
        disc = make_cylinder(f"{prefix}_{wname}_Disc", 0.135, 0.012, (0, -0.065, 0), rot_deg=(90, 0, 0), bevel_w=0.002, mat=mats["brushed_steel"], col=col_name)
        disc.parent = wp
        return wp

    front_wp = _build_wheel("FrontWheel", -0.69, 0.054)
    rear_wp = _build_wheel("RearWheel", 0.69, 0.062)

    # Static brake calipers (mounted on fork / swingarm, don't spin with wheel)
    cal_f = make_beveled_box(f"{prefix}_CaliperF", (0.075, 0.055, 0.095), (-0.59, -0.065, 0.24), rot_deg=(0, 22, 0), bevel_w=0.008, mat=mats["orange_paint"], col=col_name)
    cal_f.parent = bike
    cal_r = make_beveled_box(f"{prefix}_CaliperR", (0.075, 0.055, 0.085), (0.58, -0.065, 0.39), bevel_w=0.008, mat=mats["orange_paint"], col=col_name)
    cal_r.parent = bike

    # Front Telescopic Fork + Lower Sliders + Fender (rake ~24 deg)
    for side_y in (-0.095, 0.095):
        fork_up = make_cylinder(f"{prefix}_ForkUp_{side_y:.2f}", 0.021, 0.44, (-0.49, side_y, 0.72), rot_deg=(0, -24, 0), bevel_w=0.003, mat=mats["chrome"], col=col_name)
        fork_up.parent = bike
        fork_lo = make_cylinder(f"{prefix}_ForkLo_{side_y:.2f}", 0.029, 0.34, (-0.62, side_y, 0.44), rot_deg=(0, -24, 0), bevel_w=0.004, mat=mats["dark_alloy"], col=col_name)
        fork_lo.parent = bike

    fender_f = make_beveled_box(f"{prefix}_FrontFender", (0.34, 0.145, 0.045), (-0.68, 0.0, 0.59), rot_deg=(0, -18, 0), bevel_w=0.016, mat=mats["indigo_paint"], col=col_name)
    fender_f.parent = bike

    # Sculpted Front Apron / Fairing (Deep Indigo Metallic + Orange & White Trim)
    front_cowl = make_beveled_box(f"{prefix}_FrontCowl", (0.34, 0.32, 0.48), (-0.47, 0.0, 0.79), rot_deg=(0, -24, 0), bevel_w=0.068, mat=mats["indigo_paint"], col=col_name)
    front_cowl.parent = bike
    hl_bezel = make_beveled_box(f"{prefix}_HeadlightBezel", (0.06, 0.26, 0.115), (-0.61, 0.0, 0.78), rot_deg=(0, -18, 0), bevel_w=0.018, mat=mats["dark_alloy"], col=col_name)
    hl_bezel.parent = bike
    # Signal Orange racing side blades on cowl
    for sy in (-0.155, 0.155):
        stripe_f = make_beveled_box(f"{prefix}_CowlStripe_{sy:.2f}", (0.28, 0.025, 0.11), (-0.49, sy, 0.78), rot_deg=(0, -22, 0), bevel_w=0.008, mat=mats["orange_paint"], col=col_name)
        stripe_f.parent = bike

    # Windshield + Glowing LED Headlight + DRL
    windscreen = make_beveled_box(f"{prefix}_Windscreen", (0.18, 0.24, 0.24), (-0.44, 0.0, 1.04), rot_deg=(0, -34, 0), bevel_w=0.014, mat=mats["dark_glass"], col=col_name)
    windscreen.parent = bike

    headlight = make_beveled_box(f"{prefix}_Headlight_LED", (0.08, 0.22, 0.075), (-0.63, 0.0, 0.78), rot_deg=(0, -18, 0), bevel_w=0.015, mat=mats["headlight_led"], col=col_name)
    headlight.parent = bike

    # Handlebars + Grips + Mirrors
    hbar = make_cylinder(f"{prefix}_Handlebar", 0.018, 0.64, (-0.37, 0.0, 1.03), rot_deg=(90, 0, 0), bevel_w=0.004, mat=mats["dark_alloy"], col=col_name)
    hbar.parent = bike
    for sy in (-0.28, 0.28):
        grip = make_cylinder(f"{prefix}_Grip_{sy:.2f}", 0.025, 0.13, (-0.37, sy, 1.03), rot_deg=(90, 0, 0), bevel_w=0.005, mat=mats["rubber"], col=col_name)
        grip.parent = bike
        stalk = make_cylinder(f"{prefix}_MirrorStalk_{sy:.2f}", 0.008, 0.16, (-0.36, sy * 0.85, 1.11), rot_deg=(16 if sy < 0 else -16, 8, 0), bevel_w=0.002, mat=mats["dark_alloy"], col=col_name)
        stalk.parent = bike
        mirror = make_beveled_box(f"{prefix}_Mirror_{sy:.2f}", (0.045, 0.11, 0.065), (-0.35, sy * 0.96, 1.18), bevel_w=0.012, mat=mats["dark_alloy"], col=col_name)
        mirror.parent = bike

    # Center Tunnel + Footboard Floor + Underbone Frame
    footboard = make_beveled_box(f"{prefix}_Footboard", (0.58, 0.34, 0.10), (-0.12, 0.0, 0.36), bevel_w=0.022, mat=mats["dark_alloy"], col=col_name)
    footboard.parent = bike
    tunnel = make_beveled_box(f"{prefix}_CenterTunnel", (0.52, 0.22, 0.22), (-0.18, 0.0, 0.50), rot_deg=(0, 8, 0), bevel_w=0.030, mat=mats["indigo_paint"], col=col_name)
    tunnel.parent = bike

    # Sleek Rear Bodywork (Deep Indigo + White Panel + Signal Orange Stripe) + Stepped Seat
    rear_body = make_beveled_box(f"{prefix}_RearBody", (0.76, 0.34, 0.25), (0.38, 0.0, 0.67), rot_deg=(0, -8, 0), bevel_w=0.042, mat=mats["indigo_paint"], col=col_name)
    rear_body.parent = bike
    for sy in (-0.165, 0.165):
        side_stripe = make_beveled_box(f"{prefix}_RearStripe_{sy:.2f}", (0.58, 0.022, 0.065), (0.40, sy, 0.69), rot_deg=(0, -8, 0), bevel_w=0.006, mat=mats["orange_paint"], col=col_name)
        side_stripe.parent = bike
        white_trim = make_beveled_box(f"{prefix}_RearWhite_{sy:.2f}", (0.44, 0.020, 0.040), (0.44, sy, 0.62), rot_deg=(0, -8, 0), bevel_w=0.005, mat=mats["white_ui"], col=col_name)
        white_trim.parent = bike

    seat_front = make_beveled_box(f"{prefix}_SeatRider", (0.38, 0.27, 0.10), (0.20, 0.0, 0.77), rot_deg=(0, -3, 0), bevel_w=0.032, mat=mats["rubber"], col=col_name)
    seat_front.parent = bike
    seat_pillion = make_beveled_box(f"{prefix}_SeatPillion", (0.36, 0.25, 0.10), (0.54, 0.0, 0.82), rot_deg=(0, -9, 0), bevel_w=0.032, mat=mats["rubber"], col=col_name)
    seat_pillion.parent = bike

    # Glowing Red LED Taillight + Rear Mudguard
    taillight = make_beveled_box(f"{prefix}_Taillight", (0.06, 0.18, 0.055), (0.76, 0.0, 0.75), rot_deg=(0, -14, 0), bevel_w=0.012, mat=mats["taillight_led"], col=col_name)
    taillight.parent = bike
    mudguard = make_beveled_box(f"{prefix}_Mudguard", (0.18, 0.15, 0.035), (0.83, 0.0, 0.56), rot_deg=(0, 38, 0), bevel_w=0.008, mat=mats["dark_alloy"], col=col_name)
    mudguard.parent = bike

    # Visible Engine Block & Crankcase under Center + Swingarm + Coil Shock Spring
    mini_crank = make_cylinder(f"{prefix}_EngineCrank", 0.145, 0.24, (0.08, 0.0, 0.31), rot_deg=(90, 0, 0), bevel_w=0.012, mat=mats["cast_alu"], col=col_name)
    mini_crank.parent = bike
    mini_cyl = make_beveled_box(f"{prefix}_EngineBarrel", (0.20, 0.18, 0.16), (-0.06, 0.0, 0.36), rot_deg=(0, -52, 0), bevel_w=0.012, mat=mats["cast_alu"], col=col_name)
    mini_cyl.parent = bike

    swingarm = make_beveled_box(f"{prefix}_Swingarm", (0.56, 0.22, 0.065), (0.42, 0.0, 0.31), bevel_w=0.012, mat=mats["dark_alloy"], col=col_name)
    swingarm.parent = bike

    # Rear Helical Shock Spring (camera side Y=-0.125)
    shock_core = make_cylinder(f"{prefix}_ShockCore", 0.016, 0.30, (0.48, -0.125, 0.48), rot_deg=(0, 14, 0), bevel_w=0.002, mat=mats["chrome"], col=col_name)
    shock_core.parent = bike
    shock_spring = jpd.create_helical_spring(
        name=f"{prefix}_ShockSpring", coil_radius=0.036, wire_radius=0.009, height=0.23, turns=6.5,
        segments_per_turn=18, location=(0.505, -0.125, 0.37), material=mats["orange_paint"]
    )
    jpd.link_to_collection(shock_spring, col_name)
    shock_spring.rotation_euler = (0.0, math.radians(14.0), 0.0)
    shock_spring.parent = bike

    # Swept Chrome Exhaust Header + Muffler Canister (camera side Y=-0.16)
    ex_header = make_cylinder(f"{prefix}_ExHeader", 0.022, 0.42, (0.20, -0.14, 0.24), rot_deg=(0, 80, 0), bevel_w=0.004, mat=mats["chrome"], col=col_name)
    ex_header.parent = bike
    ex_can = make_cylinder(f"{prefix}_ExMuffler", 0.058, 0.46, (0.62, -0.165, 0.36), rot_deg=(0, 72, 0), bevel_w=0.012, mat=mats["chrome"], col=col_name)
    ex_can.parent = bike
    ex_tip = make_cylinder(f"{prefix}_ExTip", 0.044, 0.05, (0.85, -0.165, 0.435), rot_deg=(0, 72, 0), bevel_w=0.005, mat=mats["dark_alloy"], col=col_name)
    ex_tip.parent = bike

    if kickstand:
        stand = make_cylinder(f"{prefix}_Kickstand", 0.014, 0.28, (0.08, -0.18, 0.12), rot_deg=(24, 18, 0), bevel_w=0.003, mat=mats["dark_alloy"], col=col_name)
        stand.parent = bike

    return {
        "root": bike,
        "front_wheel": front_wp,
        "rear_wheel": rear_wp,
        "exhaust_tip_local": (0.88, -0.165, 0.45),
    }


def _find_hero_asset_path():
    assets_dir = os.path.join(PIPELINE_DIR, "assets")
    if not os.path.isdir(assets_dir):
        return None
    preferred = os.path.join(assets_dir, "motor_hero.glb")
    if os.path.isfile(preferred):
        return preferred
    for fname in sorted(os.listdir(assets_dir)):
        low = fname.lower()
        if low.startswith("motor_raw"):
            continue
        if low.endswith((".glb", ".gltf", ".fbx", ".obj")):
            return os.path.join(assets_dir, fname)
    return None


def _world_mesh_vertex_bounds(mesh_objs):
    xs, ys, zs = [], [], []
    for o in mesh_objs:
        mw = o.matrix_world
        for v in o.data.vertices:
            p = mw @ v.co
            xs.append(p.x)
            ys.append(p.y)
            zs.append(p.z)
    if not xs:
        return (0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
    return (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))


def _polish_imported_materials(mesh_objs):
    """Apply custom JPD Pearl White x Signal Orange factory finish & preserve PBR textures/clearcoat."""
    visited = set()
    for obj in mesh_objs:
        for slot in obj.material_slots:
            mat = slot.material
            if mat is None or mat.name in visited or not mat.use_nodes:
                continue
            visited.add(mat.name)
            bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is None:
                continue
            bc = tuple(bsdf.inputs["Base Color"].default_value)
            low_name = mat.name.lower()
            is_linked_bc = bsdf.inputs["Base Color"].is_linked

            if not is_linked_bc and low_name.startswith("1bodiputi") and bc[2] > 0.20:
                # Fairing body panels -> JPD Pearl Metallic White (crisp contrast vs Deep Indigo + Orange Rim)
                bsdf.inputs["Base Color"].default_value = (0.84, 0.86, 0.90, 1.0)
                bsdf.inputs["Metallic"].default_value = 0.22
                bsdf.inputs["Roughness"].default_value = 0.14
                if "Coat Weight" in bsdf.inputs:
                    bsdf.inputs["Coat Weight"].default_value = 0.65
                if "Coat Roughness" in bsdf.inputs:
                    bsdf.inputs["Coat Roughness"].default_value = 0.06
            elif not is_linked_bc and (
                low_name.startswith("titan")
                or (low_name.startswith("1silv") and bc[2] > 0.50 and bc[1] < 0.10)
                or (low_name.startswith("1bodiputi") and bc[2] < 0.05)
            ):
                # Brake calipers & anodized shock/hub hardware -> JPD Signal Orange metallic
                bsdf.inputs["Base Color"].default_value = (0.90, 0.24, 0.03, 1.0)
                bsdf.inputs["Metallic"].default_value = 0.85
                bsdf.inputs["Roughness"].default_value = 0.22
                if "Coat Weight" in bsdf.inputs:
                    bsdf.inputs["Coat Weight"].default_value = 0.25
            else:
                if "Coat Weight" in bsdf.inputs and bsdf.inputs["Coat Weight"].default_value <= 0.01:
                    bsdf.inputs["Coat Weight"].default_value = 0.28
                if "Coat Roughness" in bsdf.inputs:
                    bsdf.inputs["Coat Roughness"].default_value = 0.08


def load_hero_motorcycle(prefix, root_loc, mats, col_name, asset_path=None, exhaust_tip_local=(-0.835, -0.156, 0.487)):
    """
    Import a realistic hero motorcycle GLB/FBX/OBJ (Honda Vario 150 / Yamaha NMAX),
    auto-normalize scale & ground height if needed, polish PBR clearcoat under AgX,
    attach a directional LED headlight beam, and expose wheel pivots + exhaust tip.
    """
    resolved = asset_path or _find_hero_asset_path()
    if not resolved or not os.path.isfile(resolved):
        print("[JPD] WARNING: No hero scooter GLB found in assets/, falling back to procedural build_motorcycle")
        return build_motorcycle(prefix, root_loc, mats, col_name, kickstand=(prefix == "GarageBike"))

    before_objs = set(bpy.data.objects)
    low = resolved.lower()
    if low.endswith((".glb", ".gltf")):
        bpy.ops.import_scene.gltf(filepath=resolved)
    elif low.endswith(".fbx"):
        bpy.ops.import_scene.fbx(filepath=resolved)
    elif low.endswith(".obj"):
        bpy.ops.wm.obj_import(filepath=resolved)
    else:
        raise ValueError(f"Unsupported hero motorcycle format: {resolved}")

    imported = [o for o in bpy.data.objects if o not in before_objs]
    imported_set = set(imported)
    print(f"[JPD] Loaded hero motorcycle ({prefix}): {resolved} ({len(imported)} objects)")

    # Temporarily place root at world origin so relative normalization math is exact
    root = bpy.data.objects.new(f"{prefix}_Root", None)
    root.location = (0.0, 0.0, 0.0)
    jpd.link_to_collection(root, col_name)

    for obj in imported:
        jpd.link_to_collection(obj, col_name)
    for obj in imported:
        if obj.parent is None or obj.parent not in imported_set:
            mw = obj.matrix_world.copy()
            obj.parent = root
            obj.matrix_world = mw
    bpy.context.view_layer.update()

    # Safeguard auto-normalization if an unnormalized custom model is swapped into assets/
    meshes = [o for o in imported if o.type == "MESH" and len(o.data.vertices) > 0]
    b = _world_mesh_vertex_bounds(meshes)
    dx, dy = b[1] - b[0], b[3] - b[2]
    min_z = b[4]
    if dx < 1.80 or dx > 2.05 or abs(min_z) > 0.03 or abs(0.5 * (b[0] + b[1])) > 0.12:
        mat_xform = Matrix.Identity(4)
        if dy > dx:
            mat_xform = Matrix.Rotation(math.radians(-90.0), 4, "Z")
            root.matrix_world = mat_xform
            bpy.context.view_layer.update()
            b = _world_mesh_vertex_bounds(meshes)
            dx = b[1] - b[0]
        scale_f = 1.93 / max(0.05, dx)
        root.matrix_world = Matrix.Scale(scale_f, 4) @ mat_xform
        bpy.context.view_layer.update()
        b2 = _world_mesh_vertex_bounds(meshes)
        cx, cy = 0.5 * (b2[0] + b2[1]), 0.5 * (b2[2] + b2[3])
        root.matrix_world = Matrix.Translation((-cx, -cy, -b2[4])) @ Matrix.Scale(scale_f, 4) @ mat_xform
        bpy.context.view_layer.update()

    _polish_imported_materials(meshes)

    # Move entire normalized bike cleanly to destination set position
    root.location = root_loc
    bpy.context.view_layer.update()

    # Directional cool-white LED headlight spot lamp illuminating floor/asphalt ahead (+X)
    hl_tgt = bpy.data.objects.new(f"{prefix}_HLTarget", None)
    hl_tgt.location = (2.80, 0.0, 0.0)
    jpd.link_to_collection(hl_tgt, col_name)
    hl_tgt.parent = root

    hl_data = bpy.data.lights.new(name=f"{prefix}_HeadlightBeam", type="SPOT")
    hl_data.energy = 50.0
    hl_data.color = (0.88, 0.95, 1.0)
    hl_data.spot_size = math.radians(52.0)
    hl_data.spot_blend = 0.65
    hl_data.shadow_soft_size = 0.08
    hl_obj = bpy.data.objects.new(f"{prefix}_HeadlightBeam", hl_data)
    hl_obj.location = (0.80, 0.0, 0.78)
    jpd.link_to_collection(hl_obj, col_name)
    hl_obj.parent = root
    trk = hl_obj.constraints.new(type="TRACK_TO")
    trk.target = hl_tgt
    trk.track_axis = "TRACK_NEGATIVE_Z"
    trk.up_axis = "UP_Y"

    # Wheel pivot auto-detection (handles Blender duplicate-name .001/.002 suffixes too)
    front_wp = next((o for o in imported if "JPD_FrontWheel_Pivot" in o.name), None)
    rear_wp = next((o for o in imported if "JPD_RearWheel_Pivot" in o.name), None)
    if front_wp is None:
        front_wp = next((o for o in imported if any(k in o.name.lower() for k in ("wheel_front", "frontwheel", "ban_depan", "ban.001"))), None)
    if rear_wp is None:
        rear_wp = next((o for o in imported if any(k in o.name.lower() for k in ("wheel_rear", "rearwheel", "ban_belakang", "ban_3"))), None)

    return {
        "root": root,
        "front_wheel": front_wp,
        "rear_wheel": rear_wp,
        "exhaust_tip_local": exhaust_tip_local,
    }


def build_ep14_directors_cut():
    scene = jpd.init_scene(fps=FPS, frames=TOTAL_FRAMES, render_mode="preview")
    lights = jpd.setup_studio(style="indigo_jpd", key_energy=240.0, fill_energy=95.0, rim_energy=340.0)
    if lights.get("rim_kick") is not None:
        lights["rim_kick"].location = (-2.7, 2.2, 1.35)
    cam, cam_tgt = jpd.setup_camera(location=(-1.85, -3.55, 0.72), target=(-0.05, 0.0, 0.55), lens=44.0)

    # Parent all 4 studio lights + studio aim to Studio_Light_Rig so lighting follows every set!
    light_rig = bpy.data.objects.new("Studio_Light_Rig", None)
    light_rig.location = (0.0, 0.0, 0.0)
    jpd.link_to_collection(light_rig, "JPD_Studio")
    for k in ("key", "fill", "rim", "rim_kick", "aim"):
        if k in lights and lights[k] is not None:
            lights[k].parent = light_rig

    # ------------------------------------------------------------------
    # Shared PBR Materials
    # ------------------------------------------------------------------
    mats = {
        "cast_alu": jpd.make_material("cast_aluminum", name="Mat_CastAlu"),
        "brushed_steel": jpd.make_material("brushed_steel", name="Mat_BrushedSteel", base_color=(0.64, 0.67, 0.72, 1.0), rough_min=0.16, rough_max=0.28),
        "piston_alu": jpd.make_material("brushed_steel", name="Mat_PistonAlu", base_color=(0.75, 0.77, 0.81, 1.0), rough_min=0.14, rough_max=0.24),
        "chrome": jpd.make_material("chrome_polished", name="Mat_Chrome"),
        "brass": jpd.make_material("brushed_brass", name="Mat_Brass"),
        "dark_alloy": jpd.make_material("anodized_dark_metal", name="Mat_DarkAlloy", base_color=(0.11, 0.12, 0.16, 1.0)),
        "rubber": jpd.make_material("matte_rubber", name="Mat_Rubber", base_color=(0.03, 0.032, 0.04, 1.0), roughness=0.76),
        "indigo_paint": jpd.make_material("glossy_enamel", name="Mat_IndigoMetallic", base_color=(0.08, 0.06, 0.30, 1.0), roughness=0.10),
        "orange_paint": jpd.make_material("glossy_enamel", name="Mat_OrangeAccent", base_color=(0.85, 0.19, 0.02, 1.0), roughness=0.14),
        "orange_accent_low": jpd.make_material("emissive_orange", name="Mat_OrangeAccentLow", emission_strength=0.45),
        "dark_glass": jpd.make_material("clear_glass", name="Mat_DarkGlass", base_color=(0.12, 0.15, 0.24, 1.0), roughness=0.06, transmission=0.65),
        "ceramic_white": jpd.make_material("clean_white_ui", name="Mat_CeramicWhite", emission_strength=0.08),
        "headlight_led": jpd.make_material("clean_white_ui", name="Mat_HeadlightLED", emission_strength=2.2),
        "taillight_led": jpd.make_material("emissive_danger", name="Mat_TaillightLED", emission_strength=1.5),
        "oil": jpd.make_material("engine_oil_amber", name="Mat_EngineOil", base_color=(0.78, 0.32, 0.015, 1.0), roughness=0.03, transmission=0.84),
        "smoke": jpd.make_material("matte_rubber", name="Mat_ExhaustSmoke", base_color=(0.84, 0.88, 0.95, 1.0), roughness=0.90),
        "fuel_mist": jpd.make_material("emissive_safe", name="Mat_FuelMist", base_color=(0.35, 0.85, 1.0, 1.0), emission_strength=1.4),
        "spark": jpd.make_material("emissive_orange", name="Mat_Spark", base_color=(1.0, 0.55, 0.10, 1.0), emission_strength=2.6),
        "orange_ui": jpd.make_material("emissive_orange", name="Mat_UI_Orange", emission_strength=1.15),
        "danger_ui": jpd.make_material("emissive_danger", name="Mat_UI_Danger", emission_strength=1.18),
        "green_ui": jpd.make_material("emissive_safe", name="Mat_UI_Green", emission_strength=1.20),
        "white_ui": jpd.make_material("clean_white_ui", name="Mat_UI_White", emission_strength=0.35),
        "floor_garage": jpd.make_material("anodized_dark_metal", name="Mat_GarageFloor", base_color=(0.045, 0.048, 0.095, 1.0), roughness=0.25),
        "asphalt": jpd.make_material("matte_rubber", name="Mat_AsphaltRoad", base_color=(0.025, 0.028, 0.042, 1.0), roughness=0.82),
    }
    # Wispy translucent exhaust vapor shader ((1 - LayerWeight.Facing)^2.6 * Noise * 0.42 -> Transparent/Principled)
    nt_sm = mats["smoke"].node_tree
    nt_sm.nodes.clear()
    sm_out = nt_sm.nodes.new("ShaderNodeOutputMaterial")
    sm_mix = nt_sm.nodes.new("ShaderNodeMixShader")
    sm_transp = nt_sm.nodes.new("ShaderNodeBsdfTransparent")
    sm_bsdf = nt_sm.nodes.new("ShaderNodeBsdfPrincipled")
    sm_bsdf.inputs["Base Color"].default_value = (0.86, 0.90, 0.96, 1.0)
    sm_bsdf.inputs["Roughness"].default_value = 0.95
    sm_lw = nt_sm.nodes.new("ShaderNodeLayerWeight")
    sm_lw.inputs["Blend"].default_value = 0.28
    sm_inv = nt_sm.nodes.new("ShaderNodeMath")
    sm_inv.operation = "SUBTRACT"
    sm_inv.inputs[0].default_value = 1.0
    sm_pow = nt_sm.nodes.new("ShaderNodeMath")
    sm_pow.operation = "POWER"
    sm_pow.use_clamp = True
    sm_pow.inputs[1].default_value = 2.6
    sm_tc = nt_sm.nodes.new("ShaderNodeTexCoord")
    sm_ns = nt_sm.nodes.new("ShaderNodeTexNoise")
    sm_ns.inputs["Scale"].default_value = 5.5
    sm_ns.inputs["Detail"].default_value = 4.0
    sm_mr = nt_sm.nodes.new("ShaderNodeMapRange")
    sm_mr.inputs["From Min"].default_value = 0.35
    sm_mr.inputs["From Max"].default_value = 0.85
    sm_mr.inputs["To Min"].default_value = 0.25
    sm_mr.inputs["To Max"].default_value = 1.0
    sm_mul1 = nt_sm.nodes.new("ShaderNodeMath")
    sm_mul1.operation = "MULTIPLY"
    sm_mul2 = nt_sm.nodes.new("ShaderNodeMath")
    sm_mul2.operation = "MULTIPLY"
    sm_mul2.inputs[1].default_value = 0.42
    nt_sm.links.new(sm_lw.outputs["Facing"], sm_inv.inputs[1])
    nt_sm.links.new(sm_inv.outputs["Value"], sm_pow.inputs[0])
    nt_sm.links.new(sm_tc.outputs["Object"], sm_ns.inputs["Vector"])
    nt_sm.links.new(sm_ns.outputs["Fac"], sm_mr.inputs["Value"])
    nt_sm.links.new(sm_pow.outputs["Value"], sm_mul1.inputs[0])
    nt_sm.links.new(sm_mr.outputs["Result"], sm_mul1.inputs[1])
    nt_sm.links.new(sm_mul1.outputs["Value"], sm_mul2.inputs[0])
    nt_sm.links.new(sm_mul2.outputs["Value"], sm_mix.inputs["Fac"])
    nt_sm.links.new(sm_transp.outputs["BSDF"], sm_mix.inputs[1])
    nt_sm.links.new(sm_bsdf.outputs["BSDF"], sm_mix.inputs[2])
    nt_sm.links.new(sm_mix.outputs["Shader"], sm_out.inputs["Surface"])

    # Slightly tune indigo_paint metallic look
    bsdf_ip = next(n for n in mats["indigo_paint"].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_ip.inputs["Metallic"].default_value = 0.65

    # Procedural epoxy roughness variation + fine bump on GarageFloor for realistic studio reflections
    nt_gf = mats["floor_garage"].node_tree
    bsdf_gf = next(n for n in nt_gf.nodes if n.type == "BSDF_PRINCIPLED")
    tc_gf = nt_gf.nodes.new("ShaderNodeTexCoord")
    ns_gf = nt_gf.nodes.new("ShaderNodeTexNoise")
    ns_gf.inputs["Scale"].default_value = 18.0
    ns_gf.inputs["Detail"].default_value = 5.0
    mr_gf = nt_gf.nodes.new("ShaderNodeMapRange")
    mr_gf.inputs["To Min"].default_value = 0.14
    mr_gf.inputs["To Max"].default_value = 0.28
    bp_gf = nt_gf.nodes.new("ShaderNodeBump")
    bp_gf.inputs["Distance"].default_value = 0.002
    bp_gf.inputs["Strength"].default_value = 0.12
    nt_gf.links.new(tc_gf.outputs["Object"], ns_gf.inputs["Vector"])
    nt_gf.links.new(ns_gf.outputs["Fac"], mr_gf.inputs["Value"])
    nt_gf.links.new(mr_gf.outputs["Result"], bsdf_gf.inputs["Roughness"])
    nt_gf.links.new(ns_gf.outputs["Fac"], bp_gf.inputs["Height"])
    nt_gf.links.new(bp_gf.outputs["Normal"], bsdf_gf.inputs["Normal"])

    # Procedural micro-grain asphalt Bump + matte specular on AsphaltRoad
    nt_as = mats["asphalt"].node_tree
    bsdf_as = next(n for n in nt_as.nodes if n.type == "BSDF_PRINCIPLED")
    if "Specular IOR Level" in bsdf_as.inputs:
        bsdf_as.inputs["Specular IOR Level"].default_value = 0.18
    tc_as = nt_as.nodes.new("ShaderNodeTexCoord")
    ns_as = nt_as.nodes.new("ShaderNodeTexNoise")
    ns_as.inputs["Scale"].default_value = 85.0
    ns_as.inputs["Detail"].default_value = 8.0
    bp_as = nt_as.nodes.new("ShaderNodeBump")
    bp_as.inputs["Distance"].default_value = 0.004
    bp_as.inputs["Strength"].default_value = 0.25
    nt_as.links.new(tc_as.outputs["Object"], ns_as.inputs["Vector"])
    nt_as.links.new(ns_as.outputs["Fac"], bp_as.inputs["Height"])
    nt_as.links.new(bp_as.outputs["Normal"], bsdf_as.inputs["Normal"])

    # ==================================================================
    # SET 1 (X = 0.0): 3D MOTORCYCLE IN REFLECTIVE MORNING GARAGE
    # ==================================================================
    garage_floor = make_beveled_box("Set1_GarageFloor", (8.5, 6.5, 0.06), (0.0, 0.3, -0.03), bevel_w=0.0, mat=mats["floor_garage"], col="Set1_Garage")
    garage_stripe = make_beveled_box("Set1_FloorAccentLine", (6.5, 0.05, 0.012), (0.0, 1.35, 0.004), bevel_w=0.002, mat=mats["orange_accent_low"], col="Set1_Garage")
    bike_garage = load_hero_motorcycle("GarageBike", (0.0, 0.0, 0.0), mats, "Set1_Garage")

    # Animated Exhaust Smoke Puffs (S02 & S11)
    smoke_puffs = []
    for i in range(5):
        sm = make_sphere(f"Garage_Smoke_{i}", 0.068, bike_garage["exhaust_tip_local"], mat=mats["smoke"], col="Set1_Garage")
        sm.visible_shadow = False
        sm.parent = bike_garage["root"]
        smoke_puffs.append(sm)

    # 3D Stopwatch "10:00" + Red Cross "X" (S02, S03)
    sw_group = bpy.data.objects.new("Stopwatch_10_Group", None)
    sw_group.location = (-0.78, -0.15, 1.28)
    jpd.link_to_collection(sw_group, "Set1_Garage")
    sw_body = make_cylinder("SW_Body", 0.33, 0.06, (0, 0.02, 0), rot_deg=(90, 0, 0), bevel_w=0.01, mat=mats["dark_alloy"], col="Set1_Garage")
    sw_body.parent = sw_group
    sw_bezel = make_torus("SW_Bezel", 0.33, 0.024, (0, -0.01, 0), mat=mats["orange_paint"], col="Set1_Garage")
    sw_bezel.parent = sw_group
    sw_knob = make_cylinder("SW_Knob", 0.045, 0.08, (0, 0.01, 0.37), bevel_w=0.006, mat=mats["chrome"], col="Set1_Garage")
    sw_knob.parent = sw_group
    sw_txt = jpd.create_3d_text("SW_Text_1000", "10:00", (0, -0.032, -0.01), (90, 0, 0), size=0.165, extrude=0.014, bevel_depth=0.003, color_preset="clean_white_ui", collection="Set1_Garage")
    sw_txt.parent = sw_group

    sw_cross = bpy.data.objects.new("SW_RedCross_X", None)
    sw_cross.location = (0.0, -0.075, 0.0)
    jpd.link_to_collection(sw_cross, "Set1_Garage")
    sw_cross.parent = sw_group
    for ang_y in (45.0, -45.0):
        bar = make_beveled_box(f"SW_XBar_{ang_y:.0f}", (0.62, 0.045, 0.085), (0, 0, 0), rot_deg=(0, ang_y, 0), bevel_w=0.010, mat=mats["danger_ui"], col="Set1_Garage")
        bar.parent = sw_cross

    # "10 MENIT" + Slash for S11 above idling motorcycle
    s11_label = bpy.data.objects.new("Set1_10Menit_Group", None)
    s11_label.location = (0.0, -0.10, 1.50)
    jpd.link_to_collection(s11_label, "Set1_Garage")
    s11_txt = jpd.create_3d_text("S11_10Menit", "10 MENIT", (0, 0, 0), (90, 0, 0), size=0.22, extrude=0.024, bevel_depth=0.005, color_preset="clean_white_ui", collection="Set1_Garage")
    s11_txt.parent = s11_label
    s11_slash = make_beveled_box("S11_Slash", (1.35, 0.05, 0.06), (0, -0.04, 0), rot_deg=(0, 8, 0), bevel_w=0.010, mat=mats["danger_ui"], col="Set1_Garage")
    s11_slash.parent = s11_label

    # ==================================================================
    # SET 2 (X = 12.0): COCKPIT MACRO (HANDLEBAR, STARTER, THROTTLE, DASHBOARD)
    # ==================================================================
    cockpit = bpy.data.objects.new("Set2_Cockpit_Root", None)
    cockpit.location = (12.0, 0.0, 0.0)
    jpd.link_to_collection(cockpit, "Set2_Cockpit")

    # Right Handlebar Tube + Switch Housing + Starter Button
    cp_bar = make_cylinder("CP_Handlebar", 0.028, 1.35, (0.0, 0.0, 0.0), rot_deg=(0, 90, 0), bevel_w=0.004, mat=mats["brushed_steel"], col="Set2_Cockpit")
    cp_bar.parent = cockpit
    cp_switch = make_beveled_box("CP_SwitchBox", (0.20, 0.16, 0.21), (-0.24, 0.0, 0.01), bevel_w=0.018, mat=mats["dark_alloy"], col="Set2_Cockpit")
    cp_switch.parent = cockpit

    # Starter button (depresses along +Y toward switch body)
    starter_btn = make_cylinder("CP_StarterBtn", 0.042, 0.065, (-0.24, -0.095, -0.02), rot_deg=(90, 0, 0), bevel_w=0.008, mat=mats["orange_ui"], col="Set2_Cockpit")
    starter_btn.parent = cockpit

    # Twistable Textured Throttle Grip (with raised orange & rubber grip ribs around X axis)
    throttle_pivot = bpy.data.objects.new("CP_Throttle_Pivot", None)
    throttle_pivot.location = (0.16, 0.0, 0.0)
    jpd.link_to_collection(throttle_pivot, "Set2_Cockpit")
    throttle_pivot.parent = cockpit

    grip_core = make_cylinder("CP_ThrottleGrip", 0.052, 0.44, (0.0, 0.0, 0.0), rot_deg=(0, 90, 0), bevel_w=0.008, mat=mats["rubber"], col="Set2_Cockpit")
    grip_core.parent = throttle_pivot
    grip_ring = make_cylinder("CP_ThrottleCollar", 0.058, 0.025, (-0.20, 0.0, 0.0), rot_deg=(0, 90, 0), bevel_w=0.004, mat=mats["orange_paint"], col="Set2_Cockpit")
    grip_ring.parent = throttle_pivot
    for ridx in range(8):
        ang = ridx * (360.0 / 8.0)
        rad = math.radians(ang)
        rib = make_beveled_box(
            f"CP_GripRib_{ridx}", (0.36, 0.012, 0.012), (0.02, 0.054 * math.cos(rad), 0.054 * math.sin(rad)),
            rot_deg=(ang, 0, 0), bevel_w=0.003, mat=mats["orange_ui"] if ridx == 0 else mats["dark_alloy"], col="Set2_Cockpit"
        )
        rib.parent = throttle_pivot

    brake_lever = make_beveled_box("CP_BrakeLever", (0.44, 0.022, 0.032), (0.06, 0.14, -0.01), rot_deg=(0, 0, -10), bevel_w=0.006, mat=mats["chrome"], col="Set2_Cockpit")
    brake_lever.parent = cockpit

    # Digital Dashboard Cluster (tilted nicely toward camera behind handlebar)
    dash = bpy.data.objects.new("CP_Dashboard", None)
    dash.location = (-0.06, 0.34, 0.36)
    dash.rotation_euler = (math.radians(-18.0), 0.0, 0.0)
    jpd.link_to_collection(dash, "Set2_Cockpit")
    dash.parent = cockpit

    dash_case = make_beveled_box("Dash_Bezel", (0.86, 0.08, 0.42), (0, 0, 0), bevel_w=0.022, mat=mats["dark_alloy"], col="Set2_Cockpit")
    dash_case.parent = dash
    dash_screen = make_beveled_box("Dash_Screen", (0.78, 0.03, 0.34), (0, -0.032, 0), bevel_w=0.008, mat=mats["floor_garage"], col="Set2_Cockpit")
    dash_screen.parent = dash

    # 10 Segmented RPM Bars across top/left of dashboard
    rpm_bars = []
    for bidx in range(10):
        bx = -0.31 + bidx * 0.056
        bh = 0.06 + bidx * 0.014
        bz = 0.03 + bidx * 0.005
        bmat = mats["green_ui"] if bidx < 5 else (mats["orange_ui"] if bidx < 8 else mats["danger_ui"])
        bar = make_beveled_box(f"Dash_RPM_Bar_{bidx+1}", (0.038, 0.024, bh), (bx, -0.048, bz), bevel_w=0.004, mat=bmat, col="Set2_Cockpit")
        bar.parent = dash
        rpm_bars.append(bar)

    # 6 Fuel Gauge Bars on right side of dashboard (S13 fuel drain)
    fuel_bars = []
    for fidx in range(6):
        fz = -0.10 + fidx * 0.038
        fmat = mats["danger_ui"] if fidx == 0 else mats["white_ui"]
        fbar = make_beveled_box(f"Dash_Fuel_Bar_{fidx+1}", (0.11, 0.022, 0.024), (0.28, -0.048, fz), bevel_w=0.003, mat=fmat, col="Set2_Cockpit")
        fbar.parent = dash
        fuel_bars.append(fbar)

    fuel_lbl = jpd.create_3d_text("Dash_Fuel_Lbl", "FUEL", (0.28, -0.052, 0.13), (90, 0, 0), size=0.042, extrude=0.005, bevel_depth=0.001, color_preset="emissive_orange", collection="Set2_Cockpit")
    fuel_lbl.parent = dash
    rpm_red_lbl = jpd.create_3d_text("Dash_Redline_Lbl", "8500 RPM", (-0.08, -0.052, -0.10), (90, 0, 0), size=0.068, extrude=0.008, bevel_depth=0.002, color_preset="emissive_danger", collection="Set2_Cockpit")
    rpm_red_lbl.parent = dash

    cp_safe_ring = jpd.create_glow_ring("CP_Safe_Ring", (0.16, -0.14, 0.0), (0, 90, 0), radius=0.14, thickness=0.010, color_preset="emissive_safe", emission_strength=1.20)
    jpd.link_to_collection(cp_safe_ring, "Set2_Cockpit")
    cp_safe_ring.parent = cockpit
    step1_badge = make_step_badge("Step1_Badge", "1", (-0.36, -0.08, 0.34), mats, col="Set2_Cockpit")
    step1_badge.parent = cockpit

    # ==================================================================
    # SET 3 (X = 24.0): UPGRADED ORGANIC 4-STROKE ENGINE CUTAWAY
    # ==================================================================
    engine = bpy.data.objects.new("Set3_Engine_Root", None)
    engine.location = (24.0, 0.0, 0.0)
    engine.rotation_euler = (math.radians(3.0), 0.0, math.radians(-8.0))
    jpd.link_to_collection(engine, "Set3_Engine")

    # Organic cylindrical crankcase drum + lower curved sump pan (manifold UNION then cutaways BEFORE bevel!)
    crankcase = make_cylinder("Set3_CrankDrum", 0.56, 0.44, (0.0, 0.24, -0.45), rot_deg=(90, 0, 0), verts=44, bevel_w=0.0, mat=mats["cast_alu"], col="Set3_Engine")
    sump_pan = make_beveled_box("Set3_SumpPan", (1.16, 0.44, 0.42), (0.04, 0.24, -0.84), bevel_w=0.0, mat=mats["cast_alu"], col="Set3_Engine")
    bpy.context.view_layer.objects.active = crankcase
    u_mod = crankcase.modifiers.new(name="JPD_Union", type="BOOLEAN")
    u_mod.operation = "UNION"
    u_mod.solver = "EXACT"
    u_mod.object = sump_pan
    bpy.ops.object.modifier_apply(modifier=u_mod.name)
    bpy.data.objects.remove(sump_pan, do_unlink=True)

    cut_crank = make_cylinder("Cut3_Crank", 0.42, 0.50, (0.0, 0.04, -0.45), rot_deg=(90, 0, 0), bevel_w=0.0, col="Cutters")
    cut_sump = make_beveled_box("Cut3_Sump", (0.98, 0.42, 0.28), (0.02, 0.04, -0.84), bevel_w=0.0, col="Cutters")
    cut_gal_cc = make_beveled_box("Cut3_GalCC", (0.095, 0.14, 1.20), (0.45, 0.02, -0.10), bevel_w=0.0, col="Cutters")
    bpy.context.view_layer.objects.active = crankcase
    for cobj in (cut_crank, cut_sump, cut_gal_cc):
        m = jpd.apply_cutaway(crankcase, cobj, hide_cutter=True)
        bpy.ops.object.modifier_apply(modifier=m.name)
        bpy.data.objects.remove(cobj, do_unlink=True)
    jpd.add_bevel(crankcase, width=0.012, segments=3)
    crankcase.parent = engine

    # Cylinder barrel & 6 cooling fins (booleans BEFORE bevel!)
    cyl_block = make_cylinder("Set3_CylBlock", 0.49, 0.82, (0.0, 0.0, 0.31), verts=48, bevel_w=0.0, mat=mats["cast_alu"], col="Set3_Engine")
    for cobj in (
        make_beveled_box("Cut3_FrontCyl", (1.30, 0.70, 1.30), (0.0, -0.33, 0.35), bevel_w=0.0, col="Cutters"),
        make_cylinder("Cut3_CylBore", 0.395, 1.0, (0.0, 0.0, 0.31), verts=48, bevel_w=0.0, col="Cutters"),
        make_beveled_box("Cut3_GalCyl", (0.095, 0.14, 1.10), (0.45, 0.02, 0.31), bevel_w=0.0, col="Cutters"),
    ):
        bpy.context.view_layer.objects.active = cyl_block
        m = jpd.apply_cutaway(cyl_block, cobj, hide_cutter=True)
        bpy.ops.object.modifier_apply(modifier=m.name)
        bpy.data.objects.remove(cobj, do_unlink=True)
    jpd.add_bevel(cyl_block, width=0.008, segments=3)
    cyl_block.parent = engine

    for idx, fz in enumerate([0.02, 0.14, 0.26, 0.38, 0.50, 0.62]):
        fin = make_cylinder(f"Set3_Fin_{idx}", 0.59, 0.036, (0.0, 0.02, fz), verts=44, bevel_w=0.0, mat=mats["cast_alu"], col="Set3_Engine")
        for cobj in (
            make_beveled_box(f"Cut3_FinFront_{idx}", (1.35, 0.70, 0.20), (0.0, -0.33, fz), bevel_w=0.0, col="Cutters"),
            make_cylinder(f"Cut3_FinBore_{idx}", 0.42, 0.16, (0.0, 0.0, fz), bevel_w=0.0, col="Cutters"),
            make_beveled_box(f"Cut3_FinGal_{idx}", (0.095, 0.14, 0.16), (0.45, 0.02, fz), bevel_w=0.0, col="Cutters"),
        ):
            bpy.context.view_layer.objects.active = fin
            m = jpd.apply_cutaway(fin, cobj, hide_cutter=True)
            bpy.ops.object.modifier_apply(modifier=m.name)
            bpy.data.objects.remove(cobj, do_unlink=True)
        jpd.add_bevel(fin, width=0.005, segments=2)
        fin.parent = engine

    # Honed Brushed-Steel Liner
    liner = make_cylinder("Set3_Liner", 0.394, 0.80, (0.0, 0.0, 0.31), verts=48, bevel_w=0.0, mat=mats["brushed_steel"], col="Set3_Engine")
    for cobj in (
        make_beveled_box("Cut3_FrontLin", (1.20, 0.60, 1.10), (0.0, -0.28, 0.31), bevel_w=0.0, col="Cutters"),
        make_cylinder("Cut3_InnerLin", 0.335, 0.96, (0.0, 0.0, 0.31), verts=48, bevel_w=0.0, col="Cutters"),
    ):
        bpy.context.view_layer.objects.active = liner
        m = jpd.apply_cutaway(liner, cobj, hide_cutter=True)
        bpy.ops.object.modifier_apply(modifier=m.name)
        bpy.data.objects.remove(cobj, do_unlink=True)
    jpd.add_bevel(liner, width=0.004, segments=2)
    liner.parent = engine

    # Cylinder Head + Spark Plug
    cyl_head = make_beveled_box("Set3_CylHead", (1.18, 0.44, 0.56), (0.0, 0.24, 1.00), bevel_w=0.0, mat=mats["cast_alu"], col="Set3_Engine")
    for cobj in (
        make_beveled_box("Cut3_HeadCav", (0.88, 0.32, 0.40), (0.0, 0.08, 1.00), bevel_w=0.0, col="Cutters"),
        make_cylinder("Cut3_CombDome", 0.33, 0.20, (0.0, 0.0, 0.72), verts=40, bevel_w=0.0, col="Cutters"),
        make_beveled_box("Cut3_GalHd", (0.095, 0.14, 0.45), (0.45, 0.02, 0.90), bevel_w=0.0, col="Cutters"),
    ):
        bpy.context.view_layer.objects.active = cyl_head
        m = jpd.apply_cutaway(cyl_head, cobj, hide_cutter=True)
        bpy.ops.object.modifier_apply(modifier=m.name)
        bpy.data.objects.remove(cobj, do_unlink=True)
    jpd.add_bevel(cyl_head, width=0.011, segments=3)
    cyl_head.parent = engine

    # Spark Plug mounted cleanly at center-top dome (X=0.0, Y=0.08, Z=0.80..1.38)
    sp_hex = make_cylinder("Set3_SparkHex", 0.048, 0.12, (0.0, 0.16, 1.24), verts=6, bevel_w=0.004, mat=mats["chrome"], col="Set3_Engine")
    sp_hex.parent = engine
    sp_cer = make_cylinder("Set3_SparkCeramic", 0.034, 0.14, (0.0, 0.16, 1.36), verts=20, bevel_w=0.004, mat=mats["ceramic_white"], col="Set3_Engine")
    sp_cer.parent = engine
    sp_tip = make_cylinder("Set3_SparkTerm", 0.016, 0.04, (0.0, 0.16, 1.44), verts=16, bevel_w=0.002, mat=mats["brass"], col="Set3_Engine")
    sp_tip.parent = engine

    # Slider-Crank Kinematics
    crank_cz = -0.45
    throw_r = 0.22
    rod_len = 0.62

    crank_pivot = bpy.data.objects.new("Set3_CrankPivot", None)
    crank_pivot.location = (0.0, 0.0, crank_cz)
    jpd.link_to_collection(crank_pivot, "Set3_Engine")
    crank_pivot.parent = engine
    make_cylinder("Set3_CrankWeb", 0.30, 0.09, (0, 0.06, 0), (90, 0, 0), 36, 0.008, mats["dark_alloy"], "Set3_Engine").parent = crank_pivot
    make_cylinder("Set3_CrankPin", 0.054, 0.16, (0, -0.02, throw_r), (90, 0, 0), 24, 0.005, mats["chrome"], "Set3_Engine").parent = crank_pivot

    conrod_pivot = bpy.data.objects.new("Set3_ConrodPivot", None)
    jpd.link_to_collection(conrod_pivot, "Set3_Engine")
    conrod_pivot.parent = engine
    make_beveled_box("Set3_RodBeam", (0.082, 0.048, rod_len), (0, -0.02, rod_len * 0.5), bevel_w=0.008, mat=mats["piston_alu"], col="Set3_Engine").parent = conrod_pivot
    make_cylinder("Set3_RodBig", 0.088, 0.072, (0, -0.02, 0), (90, 0, 0), 28, 0.006, mats["piston_alu"], "Set3_Engine").parent = conrod_pivot
    make_cylinder("Set3_RodSmall", 0.062, 0.072, (0, -0.02, rod_len), (90, 0, 0), 24, 0.005, mats["chrome"], "Set3_Engine").parent = conrod_pivot

    piston_pivot = bpy.data.objects.new("Set3_PistonPivot", None)
    jpd.link_to_collection(piston_pivot, "Set3_Engine")
    piston_pivot.parent = engine
    piston_body = make_cylinder("Set3_PistonBody", 0.320, 0.34, (0, 0, 0.06), verts=44, bevel_w=0.0, mat=mats["piston_alu"], col="Set3_Engine")
    cut_sk = make_beveled_box("Cut3_Skirt", (0.28, 0.25, 0.16), (0, -0.24, -0.02), bevel_w=0.0, col="Cutters")
    bpy.context.view_layer.objects.active = piston_body
    m_sk = jpd.apply_cutaway(piston_body, cut_sk, hide_cutter=True)
    bpy.ops.object.modifier_apply(modifier=m_sk.name)
    bpy.data.objects.remove(cut_sk, do_unlink=True)
    jpd.add_bevel(piston_body, width=0.008, segments=2)
    piston_body.parent = piston_pivot
    make_cylinder("Set3_WristPin", 0.050, 0.40, (0, 0, 0), (90, 0, 0), 24, 0.004, mats["chrome"], "Set3_Engine").parent = piston_pivot
    for ridx, rz in enumerate([0.19, 0.15, 0.11]):
        make_cylinder(f"Set3_Ring_{ridx+1}", 0.327, 0.013, (0, 0, rz), verts=44, bevel_w=0.002, mat=mats["chrome"], col="Set3_Engine").parent = piston_pivot

    # Valvetrain (X horizontal camshaft + YZ cam lobes + 2 helical valve springs)
    cam_pivot = bpy.data.objects.new("Set3_CamPivot", None)
    cam_pivot.location = (0.0, 0.02, 1.14)
    jpd.link_to_collection(cam_pivot, "Set3_Engine")
    cam_pivot.parent = engine
    make_cylinder("Set3_CamBar", 0.044, 0.66, (0, 0, 0), (0, 90, 0), 28, 0.005, mats["chrome"], "Set3_Engine").parent = cam_pivot
    cam_lobe_l = make_cam_lobe("Set3_CamL", 0.062, 0.050, 0.052, (-0.18, 0, 0), mats["dark_alloy"], "Set3_Engine")
    cam_lobe_l.parent = cam_pivot
    cam_lobe_r = make_cam_lobe("Set3_CamR", 0.062, 0.050, 0.052, (0.18, 0, 0), mats["dark_alloy"], "Set3_Engine")
    cam_lobe_r.parent = cam_pivot

    valves = []
    valve_springs = []
    base_vsp_h = 0.25
    for idx, vx in enumerate([-0.18, 0.18]):
        vp = bpy.data.objects.new(f"Set3_Valve_{idx}", None)
        vp.location = (vx, 0.0, 0.72)
        jpd.link_to_collection(vp, "Set3_Engine")
        vp.parent = engine
        make_cylinder(f"Set3_VStem_{idx}", 0.020, 0.34, (0, 0, 0.16), verts=20, bevel_w=0.002, mat=mats["chrome"], col="Set3_Engine").parent = vp
        make_cylinder(f"Set3_VHead_{idx}", 0.102, 0.024, (0, 0, -0.01), verts=32, bevel_w=0.004, mat=mats["chrome"], col="Set3_Engine").parent = vp
        valves.append(vp)
        vsp = jpd.create_helical_spring(f"Set3_VSpring_{idx}", 0.062, 0.012, base_vsp_h, 6.0, 20, (vx, 0.0, 0.76), mats["chrome"])
        jpd.link_to_collection(vsp, "Set3_Engine")
        vsp.parent = engine
        valve_springs.append(vsp)

    # Oil Sump, Pump Gears, Animated Falling Droplets (S05), Rising Gallery Stream (S08/S15), Friction Sparks (S10)
    make_beveled_box("Set3_OilSump", (0.94, 0.24, 0.22), (0.02, 0.12, -0.89), bevel_w=0.022, mat=mats["oil"], col="Set3_Engine").parent = engine
    pump_a = make_gear("Set3_PumpA", 0.086, 0.045, 10, (0.44, -0.01, -0.68), mats["brass"], "Set3_Engine")
    pump_b = make_gear("Set3_PumpB", 0.086, 0.045, 10, (0.44, -0.01, -0.52), mats["brass"], "Set3_Engine")
    pump_a.parent = engine
    pump_b.parent = engine

    # Rising Gallery Capsules (12 beads flowing smoothly up gallery from Z=-0.46 to +1.05)
    gallery_beads = []
    for gidx in range(12):
        gb = make_sphere(f"Set3_GalBead_{gidx}", 0.032, (0.45, 0.02, -0.46), scale_xyz=(0.95, 0.85, 1.55), mat=mats["oil"], col="Set3_Engine")
        gb.parent = engine
        gallery_beads.append(gb)

    # Falling Cold Oil Droplets (S05: gravity pulling oil down into sump)
    gravity_drops = []
    for didx, dx in enumerate([-0.24, -0.10, 0.08, 0.22, -0.18, 0.15]):
        gd = make_sphere(f"Set3_GravDrop_{didx}", 0.028, (dx, -0.04, 0.55), scale_xyz=(0.85, 0.85, 1.45), mat=mats["oil"], col="Set3_Engine")
        gd.parent = engine
        gravity_drops.append((gd, dx, didx))

    # Friction Sparks Spray (S10: 14 glowing orange-gold particles spraying from dry piston/liner gap)
    sparks = []
    for sp_idx in range(14):
        sp = make_sphere(f"Set3_Spark_{sp_idx}", 0.028, (0.0, -0.30, 0.35), scale_xyz=(1.4, 0.8, 0.8), segs=10, rings=8, mat=mats["spark"], col="Set3_Engine")
        sp.parent = engine
        sparks.append(sp)

    # Set 3 Callouts (Friction Ring, Safe Ring, Step 2 Badge, 30-60 DETIK)
    friction_ring = jpd.create_glow_ring("Set3_FrictionRing", (0.0, -0.36, 0.38), (90, 0, 0), radius=0.29, thickness=0.015, color_preset="emissive_danger", emission_strength=0.68)
    jpd.link_to_collection(friction_ring, "Set3_Engine")
    friction_ring.parent = engine

    safe_ring = jpd.create_glow_ring("Set3_SafeRing", (0.0, -0.22, 0.96), (90, 0, 0), radius=0.26, thickness=0.015, color_preset="emissive_safe", emission_strength=1.20)
    jpd.link_to_collection(safe_ring, "Set3_Engine")
    safe_ring.parent = engine

    step2_badge = make_step_badge("Step2_Badge", "2", (-0.64, -0.12, 1.44), mats, col="Set3_Engine")
    step2_badge.parent = engine
    text_3060 = jpd.create_3d_text("Set3_30_60_Detik", "30-60 DETIK", (0.14, -0.12, 1.44), (90, 0, 0), size=0.21, extrude=0.024, bevel_depth=0.005, color_preset="clean_white_ui", collection="Set3_Engine")
    text_3060.parent = engine

    # ==================================================================
    # SET 4 (X = 36.0): EFI SYSTEM (ECU + SIGNAL PULSES + INJECTOR MIST + HEAT CYLINDER)
    # ==================================================================
    efi_root = bpy.data.objects.new("Set4_EFI_Root", None)
    efi_root.location = (36.0, 0.0, 0.0)
    jpd.link_to_collection(efi_root, "Set4_EFI")

    # Anodized Ribbed ECU Box on Left (-0.52, 0, 0.30)
    make_beveled_box("EFI_ECU_Box", (0.54, 0.16, 0.66), (-0.54, 0.04, 0.34), bevel_w=0.016, mat=mats["dark_alloy"], col="Set4_EFI").parent = efi_root
    for ridx in range(4):
        make_beveled_box(f"EFI_ECU_Rib_{ridx}", (0.46, 0.04, 0.025), (-0.54, -0.05, 0.44 + ridx * 0.05), bevel_w=0.004, mat=mats["brushed_steel"], col="Set4_EFI").parent = efi_root
    make_beveled_box("EFI_ECU_LED", (0.08, 0.03, 0.035), (-0.38, -0.05, 0.14), bevel_w=0.004, mat=mats["green_ui"], col="Set4_EFI").parent = efi_root
    make_beveled_box("EFI_ECU_Connector", (0.16, 0.10, 0.14), (-0.22, 0.04, 0.34), bevel_w=0.006, mat=mats["brass"], col="Set4_EFI").parent = efi_root
    jpd.create_3d_text("EFI_ECU_Txt", "ECU", (-0.54, -0.052, 0.24), (90, 0, 0), size=0.145, extrude=0.016, bevel_depth=0.003, color_preset="clean_white_ui", collection="Set4_EFI").parent = efi_root

    # Signal Wire Harness & Fuel Rail toward Injector
    make_cylinder("EFI_Harness", 0.024, 0.68, (0.14, 0.04, 0.34), (0, 90, 0), bevel_w=0.004, mat=mats["rubber"], col="Set4_EFI").parent = efi_root
    make_cylinder("EFI_FuelRail", 0.036, 0.46, (0.58, 0.04, 0.56), (0, 24, 0), bevel_w=0.006, mat=mats["brushed_steel"], col="Set4_EFI").parent = efi_root

    # Machined Fuel Injector Nozzle angled down-right into Intake Port
    make_cylinder("EFI_InjectorBody", 0.068, 0.34, (0.48, 0.0, 0.30), (0, -28, 0), bevel_w=0.008, mat=mats["chrome"], col="Set4_EFI").parent = efi_root
    make_cylinder("EFI_InjectorCollar", 0.084, 0.10, (0.43, 0.0, 0.40), (0, -28, 0), bevel_w=0.006, mat=mats["orange_paint"], col="Set4_EFI").parent = efi_root
    make_cylinder("EFI_InjectorTip", 0.032, 0.10, (0.56, 0.0, 0.14), (0, -28, 0), bevel_w=0.004, mat=mats["brass"], col="Set4_EFI").parent = efi_root

    # Intake Manifold Cutaway Port receiving the spray cone
    intake_port = make_cylinder("EFI_IntakePort", 0.24, 0.64, (0.68, 0.08, -0.18), (0, 60, 0), verts=36, bevel_w=0.0, mat=mats["cast_alu"], col="Set4_EFI")
    for cobj in (
        make_beveled_box("Cut4_PortFront", (0.8, 0.35, 0.8), (0.68, -0.12, -0.18), bevel_w=0.0, col="Cutters"),
        make_cylinder("Cut4_PortInner", 0.18, 0.78, (0.68, 0.08, -0.18), (0, 60, 0), verts=36, bevel_w=0.0, col="Cutters"),
    ):
        bpy.context.view_layer.objects.active = intake_port
        m = jpd.apply_cutaway(intake_port, cobj, hide_cutter=True)
        bpy.ops.object.modifier_apply(modifier=m.name)
        bpy.data.objects.remove(cobj, do_unlink=True)
    jpd.add_bevel(intake_port, width=0.008, segments=2)
    intake_port.parent = efi_root

    # 6 Animated Signal Pulse Beads traveling from ECU (-0.18) to Injector (+0.45)
    efi_pulses = []
    for pidx in range(6):
        pb = make_sphere(f"EFI_Pulse_{pidx}", 0.032, (-0.18, -0.02, 0.34), mat=mats["green_ui"], col="Set4_EFI")
        pb.parent = efi_root
        efi_pulses.append(pb)

    # 16 Animated Fine Fuel Mist Spray Particles fanning out from tip (0.58, 0.0, 0.08)
    fuel_mist = []
    for midx in range(16):
        fm = make_sphere(f"EFI_Mist_{midx}", 0.020, (0.58, 0.0, 0.08), segs=12, rings=8, mat=mats["fuel_mist"], col="Set4_EFI")
        fm.parent = efi_root
        fuel_mist.append(fm)

    # Static Overheated Cylinder Comparison Block (at Set4 X = 38.6, shown S13 second half)
    heat_cyl = bpy.data.objects.new("Set4_StaticHeatCyl", None)
    heat_cyl.location = (38.6, 0.0, 0.15)
    jpd.link_to_collection(heat_cyl, "Set4_EFI")
    make_cylinder("HeatCyl_Core", 0.34, 0.72, (0, 0, 0), verts=36, bevel_w=0.010, mat=mats["cast_alu"], col="Set4_EFI").parent = heat_cyl
    heat_fins = []
    for fidx, fz in enumerate([-0.24, -0.12, 0.0, 0.12, 0.24]):
        # Upper fins glow hot orange/crimson while lower ones stay cool (uneven heat!)
        fmat = mats["danger_ui"] if fidx >= 3 else (mats["orange_ui"] if fidx == 2 else mats["cast_alu"])
        hf = make_cylinder(f"HeatCyl_Fin_{fidx}", 0.48, 0.038, (0, 0, fz), verts=36, bevel_w=0.005, mat=fmat, col="Set4_EFI")
        hf.parent = heat_cyl
        heat_fins.append(hf)

    # ==================================================================
    # SET 5 (X = 48.0): MORNING ASPHALT ROAD RIDING SCENE (S16)
    # ==================================================================
    road_root = bpy.data.objects.new("Set5_Road_Root", None)
    road_root.location = (48.0, 0.0, 0.0)
    jpd.link_to_collection(road_root, "Set5_Road")

    make_beveled_box("Set5_Asphalt", (14.0, 5.5, 0.08), (0.0, 0.2, -0.04), bevel_w=0.0, mat=mats["asphalt"], col="Set5_Road").parent = road_root
    make_beveled_box("Set5_CurbLine", (14.0, 0.08, 0.03), (0.0, 1.65, 0.01), bevel_w=0.004, mat=mats["orange_accent_low"], col="Set5_Road").parent = road_root

    road_dashes = []
    for didx in range(8):
        dash_obj = make_beveled_box(f"Set5_Dash_{didx}", (0.75, 0.12, 0.012), (-5.6 + didx * 1.6, -0.45, 0.004), bevel_w=0.002, mat=mats["white_ui"], col="Set5_Road")
        dash_obj.parent = road_root
        road_dashes.append(dash_obj)

    road_posts = []
    for pidx in range(6):
        post_grp = bpy.data.objects.new(f"Set5_Post_{pidx}", None)
        post_grp.location = (-6.0 + pidx * 2.4, 1.75, 0.0)
        jpd.link_to_collection(post_grp, "Set5_Road")
        post_grp.parent = road_root
        make_cylinder(f"Set5_PostPole_{pidx}", 0.032, 0.62, (0.0, 0.0, 0.31), verts=16, bevel_w=0.004, mat=mats["dark_alloy"], col="Set5_Road").parent = post_grp
        make_cylinder(f"Set5_PostCap_{pidx}", 0.036, 0.09, (0.0, 0.0, 0.54), verts=16, bevel_w=0.003, mat=mats["orange_accent_low"], col="Set5_Road").parent = post_grp
        road_posts.append(post_grp)

    bike_road = load_hero_motorcycle("RoadBike", (48.0, 0.0, 0.0), mats, "Set5_Road")
    step3_badge = make_step_badge("Step3_Badge", "3", (0.65, -0.15, 1.48), mats, col="Set5_Road")
    step3_badge.parent = bike_road["root"]

    # ==================================================================
    # OUTRO STAGE (X = 60.0): CLEAN 3D BRAND LOCKUP (S18)
    # ==================================================================
    outro_stage = bpy.data.objects.new("Outro_Brand_Stage", None)
    outro_stage.location = (60.0, 0.0, 0.15)
    jpd.link_to_collection(outro_stage, "JPD_Outro")

    jpd.create_3d_text("Outro_Handle", "@janganpanikdulu", (0, 0, 0.24), (90, 0, 0), 0.23, 0.028, 0.005, "clean_white_ui", "JPD_Outro").parent = outro_stage
    make_beveled_box("Outro_Pill", (1.80, 0.06, 0.16), (0, 0, -0.08), bevel_w=0.025, mat=mats["orange_ui"], col="JPD_Outro").parent = outro_stage
    jpd.create_3d_text("Outro_CTA", "FOLLOW BIAR NGGAK PANIKAN!", (0, -0.04, -0.08), (90, 0, 0), 0.082, 0.010, 0.002, "clean_white_ui", "JPD_Outro").parent = outro_stage

    # ==================================================================
    # FRAME-BY-FRAME ANIMATION ACROSS ALL 18 SCENES (Frames 1..2172)
    # ==================================================================
    theta = 0.0
    wheel_ang = 0.0
    dt = 1.0 / FPS

    for frame in range(1, TOTAL_FRAMES + 1):
        scene.frame_set(frame)

        # --- Engine RPM profile ---
        if frame <= 522:
            omega = 0.0
        elif frame <= 552:
            omega = 8.0 * smooth_step((frame - 522) / 30.0)
        elif frame <= 714:
            omega = 12.5
        elif frame <= 962:
            omega = lerp(12.5, 44.0, smooth_step((frame - 714) / 26.0))
        elif frame <= 1652:
            omega = 12.5
        else:
            omega = 20.0

        theta += omega * dt

        # Slider-crank & valvetrain (Set 3)
        crank_pivot.rotation_euler = (0.0, theta, 0.0)
        crank_pivot.keyframe_insert(data_path="rotation_euler", frame=frame)
        pin_x = throw_r * math.sin(theta)
        pin_z = crank_cz + throw_r * math.cos(theta)
        wrist_z = pin_z + math.sqrt(max(0.01, rod_len * rod_len - pin_x * pin_x))
        rod_ang = math.atan2(pin_x, wrist_z - pin_z)
        conrod_pivot.location = (pin_x, 0.0, pin_z)
        conrod_pivot.rotation_euler = (0.0, -rod_ang, 0.0)
        conrod_pivot.keyframe_insert(data_path="location", frame=frame)
        conrod_pivot.keyframe_insert(data_path="rotation_euler", frame=frame)
        piston_pivot.location = (0.0, 0.0, wrist_z)
        piston_pivot.keyframe_insert(data_path="location", frame=frame)

        cam_theta = theta * 0.5
        cam_lobe_l.rotation_euler = (cam_theta, 0.0, 0.0)
        cam_lobe_r.rotation_euler = (cam_theta + math.radians(110.0), 0.0, 0.0)
        cam_lobe_l.keyframe_insert(data_path="rotation_euler", frame=frame)
        cam_lobe_r.keyframe_insert(data_path="rotation_euler", frame=frame)

        for v_idx, ph in enumerate((0.0, math.radians(110.0))):
            v_lift = max(0.0, math.cos(cam_theta + ph)) ** 3 * 0.06
            vp = valves[v_idx]
            vp.location = (vp.location.x, 0.0, 0.72 - v_lift)
            vp.keyframe_insert(data_path="location", frame=frame)
            vsp = valve_springs[v_idx]
            vsp.scale = (1.0, 1.0, (base_vsp_h - v_lift) / base_vsp_h)
            vsp.keyframe_insert(data_path="scale", frame=frame)

        pump_a.rotation_euler = (0.0, theta * 0.85, 0.0)
        pump_b.rotation_euler = (0.0, -theta * 0.85, 0.0)
        pump_a.keyframe_insert(data_path="rotation_euler", frame=frame)
        pump_b.keyframe_insert(data_path="rotation_euler", frame=frame)

        # --- Set 3: Gravity Droplets (S05), Flowing Gallery Beads (S08 & S15), Sparks (S10) ---
        for gd, dx, didx in gravity_drops:
            if 309 <= frame <= 522:
                cycle = ((frame - 309) / 55.0 + didx * 0.17) % 1.0
                gz = lerp(0.95 if (didx % 2 == 0) else 0.42, -0.78, cycle ** 1.4)
                gs = 1.0 if 0.05 < cycle < 0.94 else 0.001
            else:
                gz = 0.4
                gs = 0.001
            gd.location = (dx, -0.04, gz)
            gd.scale = (0.85 * gs, 0.85 * gs, 1.45 * gs)
            gd.keyframe_insert(data_path="location", frame=frame)
            gd.keyframe_insert(data_path="scale", frame=frame)

        # Rising gallery oil capsules
        for gidx, gb in enumerate(gallery_beads):
            if 569 <= frame <= 714:
                # Rising from -0.46 to +0.28 in S08
                prog = smooth_step((frame - 569) / 140.0)
                max_z = lerp(-0.30, 0.36, prog)
                phase = ((frame - 569) * 0.035 + gidx / 12.0) % 1.0
                bz = lerp(-0.46, max_z, phase)
                bs = 1.0
            elif 715 <= frame <= 962:
                # Stalled low in gallery during S10 premature high-RPM rev!
                bz = lerp(-0.46, 0.25, (gidx / 11.0))
                bs = 1.0 if gidx < 7 else 0.001
            elif 1529 <= frame <= 1776:
                # Full continuous stream reaching cylinder head in S15!
                phase = ((frame - 1529) * 0.055 + gidx / 12.0) % 1.0
                bz = lerp(-0.46, 1.04, phase)
                bs = 1.0
            else:
                bz = -0.46
                bs = 0.001
            gb.location = (0.45, 0.02, bz)
            gb.scale = (0.95 * bs, 0.85 * bs, 1.55 * bs)
            gb.keyframe_insert(data_path="location", frame=frame)
            gb.keyframe_insert(data_path="scale", frame=frame)

        # S10 High-RPM Dry Friction Sparks
        for sp_idx, sp in enumerate(sparks):
            if 773 <= frame <= 962:
                cycle = ((frame - 773) * 0.14 + sp_idx * 0.23) % 1.0
                ang = (sp_idx * 137.5) * math.pi / 180.0
                sx = 0.28 * math.cos(ang) + (0.30 * cycle * math.cos(ang))
                sy = -0.32 - 0.12 * cycle
                sz = wrist_z + 0.14 + (0.28 * cycle * math.sin(ang)) - 0.22 * (cycle ** 2)
                ss = max(0.001, 1.2 * (1.0 - cycle))
            else:
                sx, sy, sz, ss = 0.0, -0.32, 0.4, 0.001
            sp.location = (sx, sy, sz)
            sp.scale = (1.4 * ss, 0.8 * ss, 0.8 * ss)
            sp.keyframe_insert(data_path="location", frame=frame)
            sp.keyframe_insert(data_path="scale", frame=frame)

        # S10 Friction Ring & S15 Safe Ring + Step 2 + 30-60 DETIK
        fr_s = (1.0 + 0.06 * math.sin((frame - 773) * 0.35)) if (773 <= frame <= 962) else 0.001
        friction_ring.scale = (fr_s, fr_s, fr_s)
        friction_ring.keyframe_insert(data_path="scale", frame=frame)

        sf_s = smooth_step((frame - 1555) / 16.0) if (1555 <= frame <= 1652) else 0.001
        safe_ring.scale = (sf_s, sf_s, sf_s)
        safe_ring.keyframe_insert(data_path="scale", frame=frame)

        s2_s = smooth_step((frame - 1529) / 14.0) if (1529 <= frame <= 1652) else 0.001
        step2_badge.scale = (s2_s, s2_s, s2_s)
        text_3060.scale = (s2_s, s2_s, s2_s)
        step2_badge.keyframe_insert(data_path="scale", frame=frame)
        text_3060.keyframe_insert(data_path="scale", frame=frame)

        # --- Set 1: Garage Smoke Puffs, Stopwatch 10:00, Red X, S11 Label ---
        for idx, sm in enumerate(smoke_puffs):
            if (85 <= frame <= 214) or (963 <= frame <= 1072):
                cyc = (frame * 0.035 + idx * 0.20) % 1.0
                tip = bike_garage["exhaust_tip_local"]
                sm.location = (
                    tip[0] - 0.44 * cyc,
                    tip[1] - 0.08 * cyc + 0.035 * math.sin(cyc * 5.0 + idx),
                    tip[2] + 0.52 * cyc,
                )
                fade_s = (math.sin(cyc * math.pi) ** 0.7) * (0.55 + 1.35 * cyc)
                sm.scale = (
                    (1.35 + 0.35 * (idx % 2)) * max(0.001, fade_s),
                    0.95 * max(0.001, fade_s),
                    0.85 * max(0.001, fade_s),
                )
            else:
                sm.location = bike_garage["exhaust_tip_local"]
                sm.scale = (0.001, 0.001, 0.001)
            sm.keyframe_insert(data_path="location", frame=frame)
            sm.keyframe_insert(data_path="scale", frame=frame)

        sw_s = smooth_step((frame - 85) / 14.0) if (85 <= frame <= 214) else 0.001
        sw_group.scale = (sw_s, sw_s, sw_s)
        sw_group.keyframe_insert(data_path="scale", frame=frame)

        x_s = smooth_step((frame - 159) / 10.0) if (159 <= frame <= 214) else 0.001
        sw_cross.scale = (x_s, x_s, x_s)
        sw_cross.keyframe_insert(data_path="scale", frame=frame)

        s11_s = smooth_step((frame - 963) / 14.0) if (963 <= frame <= 1072) else 0.001
        s11_label.scale = (s11_s, s11_s, s11_s)
        s11_label.keyframe_insert(data_path="scale", frame=frame)

        # --- Set 2: Cockpit Starter, Throttle Twist, RPM & Fuel Bars, Step 1 ---
        btn_y = -0.095
        if (530 <= frame <= 558) or (1345 <= frame <= 1375):
            btn_y = -0.070  # Starter button depressed!
        starter_btn.location = (-0.24, btn_y, -0.02)
        starter_btn.keyframe_insert(data_path="location", frame=frame)

        if 715 <= frame <= 772:
            tw_ang = math.radians(-65.0 * smooth_step((frame - 715) / 28.0))
        else:
            tw_ang = 0.0
        throttle_pivot.rotation_euler = (tw_ang, 0.0, 0.0)
        throttle_pivot.keyframe_insert(data_path="rotation_euler", frame=frame)

        # Active RPM bar count
        if 715 <= frame <= 772:
            active_rpm = int(round(lerp(2, 10, smooth_step((frame - 715) / 26.0))))
            red_s = 1.0 if frame >= 742 else 0.001
        elif 523 <= frame <= 568:
            active_rpm = 3
            red_s = 0.001
        elif 1329 <= frame <= 1528:
            active_rpm = 2
            red_s = 0.001
        else:
            active_rpm = 2
            red_s = 0.001

        for bidx, bar in enumerate(rpm_bars):
            bs = 1.0 if bidx < active_rpm else 0.001
            bar.scale = (bs, bs, bs)
            bar.keyframe_insert(data_path="scale", frame=frame)
        rpm_red_lbl.scale = (red_s, red_s, red_s)
        rpm_red_lbl.keyframe_insert(data_path="scale", frame=frame)

        # Active Fuel bar count (drops from 6 down to 1 in S13 frames 1211..1270)
        if 1211 <= frame <= 1270:
            active_fuel = max(1, int(round(lerp(6, 1, (frame - 1211) / 48.0))))
        else:
            active_fuel = 6
        for fidx, fbar in enumerate(fuel_bars):
            fs = 1.0 if fidx < active_fuel else 0.001
            fbar.scale = (fs, fs, fs)
            fbar.keyframe_insert(data_path="scale", frame=frame)

        s1_s = smooth_step((frame - 1329) / 14.0) if (1329 <= frame <= 1528) else 0.001
        step1_badge.scale = (s1_s, s1_s, s1_s)
        cp_safe_ring.scale = (s1_s, s1_s, s1_s)
        step1_badge.keyframe_insert(data_path="scale", frame=frame)
        cp_safe_ring.keyframe_insert(data_path="scale", frame=frame)

        # --- Set 4: EFI Pulses & Fuel Mist Spray (S12: 1073..1210) ---
        for pidx, pb in enumerate(efi_pulses):
            if 1073 <= frame <= 1210:
                ph = ((frame - 1073) * 0.065 + pidx / 6.0) % 1.0
                px = lerp(-0.18, 0.44, ph)
                ps = 1.0
            else:
                px, ps = -0.18, 0.001
            pb.location = (px, -0.02, 0.34)
            pb.scale = (ps, ps, ps)
            pb.keyframe_insert(data_path="location", frame=frame)
            pb.keyframe_insert(data_path="scale", frame=frame)

        for midx, fm in enumerate(fuel_mist):
            if 1073 <= frame <= 1210:
                ph = ((frame - 1073) * 0.11 + midx * 0.19) % 1.0
                spread = ((midx % 5) - 2) * 0.055
                spread_y = (((midx // 5) % 3) - 1) * 0.045
                mx = 0.58 + (0.28 + spread) * ph
                my = spread_y * ph
                mz = 0.08 - 0.36 * ph
                ms = max(0.001, (1.1 - ph * 0.6))
            else:
                mx, my, mz, ms = 0.58, 0.0, 0.08, 0.001
            fm.location = (mx, my, mz)
            fm.scale = (ms, ms, ms)
            fm.keyframe_insert(data_path="location", frame=frame)
            fm.keyframe_insert(data_path="scale", frame=frame)

        # --- Set 5: Road Bike Wheel Spin, Micro-Bob & Scrolling Dashes/Posts (S16: 1653..1776) ---
        if 1653 <= frame <= 1776:
            wheel_ang += 0.42  # Forward roll toward +X!
            scroll_x = ((frame - 1653) * 0.18) % 1.6
            scroll_post = ((frame - 1653) * 0.18) % 2.4
            bob_z = 0.006 * math.sin(frame * 0.45)
            bob_pitch = math.radians(0.35) * math.sin(frame * 0.35)
        else:
            scroll_x = 0.0
            scroll_post = 0.0
            bob_z = 0.0
            bob_pitch = 0.0

        bike_road["root"].location = (48.0, 0.0, bob_z)
        bike_road["root"].rotation_euler = (0.0, bob_pitch, 0.0)
        bike_road["root"].keyframe_insert(data_path="location", frame=frame)
        bike_road["root"].keyframe_insert(data_path="rotation_euler", frame=frame)

        for wobj in (bike_road["front_wheel"], bike_road["rear_wheel"]):
            if wobj is not None:
                wobj.rotation_euler = (0.0, wheel_ang, 0.0)
                wobj.keyframe_insert(data_path="rotation_euler", frame=frame)

        for didx, dash_obj in enumerate(road_dashes):
            dash_obj.location = (-5.6 + didx * 1.6 - scroll_x, -0.45, 0.004)
            dash_obj.keyframe_insert(data_path="location", frame=frame)
        for pidx, post_grp in enumerate(road_posts):
            post_grp.location = (-6.0 + pidx * 2.4 - scroll_post, 1.75, 0.0)
            post_grp.keyframe_insert(data_path="location", frame=frame)

        # --- 18-Scene Direct-Cut Camera Choreography & Moving Studio Light Rig ---
        if frame <= 84:
            # S01: Hero 3D Motorcycle in Morning Garage
            rig_x = 0.0
            u = smooth_step((frame - 1) / 83.0)
            cloc = lerp_vec((1.75, -4.10, 0.78), (1.35, -3.70, 0.86), u)
            ctgt = lerp_vec((0.02, 0.0, 0.56), (0.0, 0.0, 0.54), u)
        elif frame <= 158:
            # S02: Rear 3/4 Exhaust Smoke + Stopwatch 10:00
            rig_x = 0.0
            u = smooth_step((frame - 85) / 73.0)
            cloc = lerp_vec((-1.45, -3.20, 0.76), (-1.15, -2.95, 0.82), u)
            ctgt = lerp_vec((-0.55, 0.0, 0.72), (-0.58, 0.0, 0.78), u)
        elif frame <= 214:
            # S03: Snap Zoom onto Stopwatch + Red X ("Dua-duanya keliru")
            rig_x = 0.0
            u = smooth_step((frame - 159) / 55.0)
            cloc = lerp_vec((-0.92, -2.15, 1.24), (-0.85, -1.85, 1.26), u)
            ctgt = (-0.76, -0.10, 1.25)
        elif frame <= 308:
            # S04: Dive-in toward Motorcycle Engine Casing
            rig_x = 0.0
            u = smooth_step((frame - 215) / 93.0)
            cloc = lerp_vec((0.55, -2.50, 0.52), (-0.05, -1.45, 0.36), u)
            ctgt = lerp_vec((0.0, 0.0, 0.36), (-0.04, 0.0, 0.35), u)
        elif frame <= 447:
            # S05: Cutaway Engine — Gravity Droplets Falling into Sump
            rig_x = 24.0
            u = smooth_step((frame - 309) / 138.0)
            cloc = lerp_vec((24.55, -5.05, 0.45), (24.30, -4.40, 0.05), u)
            ctgt = lerp_vec((24.0, 0.0, 0.14), (24.0, 0.0, -0.10), u)
        elif frame <= 522:
            # S06: Extreme Low Macro Cold Viscous Oil Sump
            rig_x = 24.0
            u = smooth_step((frame - 448) / 74.0)
            cloc = lerp_vec((23.80, -3.30, -0.55), (24.18, -3.05, -0.68), u)
            ctgt = lerp_vec((24.0, 0.0, -0.68), (24.05, 0.0, -0.76), u)
        elif frame <= 568:
            # S07: Cockpit Macro — Starter Button Pressed
            rig_x = 12.0
            u = smooth_step((frame - 523) / 45.0)
            cloc = lerp_vec((11.75, -2.05, 0.36), (11.90, -1.92, 0.32), u)
            ctgt = lerp_vec((11.96, 0.10, 0.14), (11.98, 0.12, 0.16), u)
        elif frame <= 714:
            # S08: Side Cutaway — Spinning Brass Oil Pump Pushing Stream Up Gallery
            rig_x = 24.0
            u = smooth_step((frame - 569) / 145.0)
            cloc = lerp_vec((24.65, -3.35, -0.25), (24.55, -3.25, 0.30), u)
            ctgt = lerp_vec((24.36, 0.0, -0.32), (24.36, 0.0, 0.25), u)
        elif frame <= 772:
            # S09: Cockpit Macro — Throttle Twist 65° + Redline 8500 RPM
            rig_x = 12.0
            u = smooth_step((frame - 715) / 57.0)
            cloc = lerp_vec((12.38, -2.05, 0.30), (12.15, -2.18, 0.38), u)
            ctgt = lerp_vec((12.05, 0.12, 0.12), (11.98, 0.16, 0.20), u)
        elif frame <= 962:
            # S10: Extreme Macro — High-RPM Dry Piston + Friction Sparks + Crimson Ring
            rig_x = 24.0
            u = smooth_step((frame - 773) / 189.0)
            cloc = lerp_vec((24.28, -2.90, 0.42), (23.82, -2.75, 0.48), u)
            ctgt = lerp_vec((24.0, 0.0, 0.38), (24.0, 0.0, 0.40), u)
        elif frame <= 1072:
            # S11: Idling Motorcycle in Garage + "10 MENIT" Slashed
            rig_x = 0.0
            u = smooth_step((frame - 963) / 109.0)
            cloc = lerp_vec((-0.95, -3.80, 0.92), (-0.35, -3.65, 0.96), u)
            ctgt = (-0.05, 0.0, 0.78)
        elif frame <= 1210:
            # S12: EFI ECU Module + Glowing Signal Pulses + Fuel Injector Mist Spray
            rig_x = 36.0
            u = smooth_step((frame - 1073) / 137.0)
            cloc = lerp_vec((35.85, -3.95, 0.25), (36.12, -3.72, 0.20), u)
            ctgt = lerp_vec((36.02, 0.0, 0.16), (36.08, 0.0, 0.14), u)
        elif frame <= 1270:
            # S13a: Cockpit Fuel Gauge Dropping Rapidly
            rig_x = 12.0
            u = smooth_step((frame - 1211) / 59.0)
            cloc = lerp_vec((12.20, -1.45, 0.48), (12.24, -1.25, 0.42), u)
            ctgt = (12.16, 0.28, 0.34)
        elif frame <= 1328:
            # S13b: Static Overheated Cylinder Uneven Thermal Fins
            rig_x = 38.6
            u = smooth_step((frame - 1271) / 57.0)
            cloc = lerp_vec((38.95, -2.75, 0.32), (38.35, -2.65, 0.28), u)
            ctgt = (38.6, 0.0, 0.16)
        elif frame <= 1528:
            # S14: Step 1 — Starter Pressed Gently, Calm Throttle + Emerald Safe Ring
            rig_x = 12.0
            u = smooth_step((frame - 1329) / 199.0)
            cloc = lerp_vec((11.75, -2.25, 0.35), (12.20, -2.15, 0.38), u)
            ctgt = (11.98, 0.10, 0.16)
        elif frame <= 1652:
            # S15: Step 2 + "30-60 DETIK" — Full Amber Lubrication + Emerald Safe Ring
            rig_x = 24.0
            u = smooth_step((frame - 1529) / 123.0)
            cloc = lerp_vec((24.48, -5.20, 0.45), (23.75, -4.90, 0.55), u)
            ctgt = (24.0, 0.0, 0.26)
        elif frame <= 1776:
            # S16: Step 3 — 3D Motorcycle Cruising Smoothly on Moving Asphalt Road
            rig_x = 48.0
            u = smooth_step((frame - 1653) / 123.0)
            cloc = lerp_vec((49.85, -4.05, 0.78), (49.45, -3.75, 0.84), u)
            ctgt = lerp_vec((48.04, 0.0, 0.60), (47.96, 0.0, 0.58), u)
        elif frame <= 2046:
            # S17: Hero Low Orbit around Motorcycle on Reflective Garage Floor
            rig_x = 0.0
            u = smooth_step((frame - 1777) / 269.0)
            ang = lerp(math.radians(24.0), math.radians(-16.0), u)
            dist = lerp(3.55, 3.85, u)
            cloc = (dist * math.sin(ang) + 0.30, -dist * math.cos(ang), lerp(0.68, 0.86, u))
            ctgt = (0.0, 0.0, 0.54)
        else:
            # S18: Clean 3D Brand Outro Stage
            rig_x = 60.0
            u = smooth_step((frame - 2047) / 125.0)
            cloc = (60.0, lerp(-4.55, -4.25, u), 0.15)
            ctgt = (60.0, 0.0, 0.12)

        light_rig.location = (rig_x, 0.0, 0.0)
        light_rig.keyframe_insert(data_path="location", frame=frame)
        cam.location = cloc
        cam_tgt.location = ctgt
        cam.keyframe_insert(data_path="location", frame=frame)
        cam_tgt.keyframe_insert(data_path="location", frame=frame)

    # ------------------------------------------------------------------
    # Render 6 Local Preview Stills Across ALL 5 Sets (540x960, 20 samples + OIDN)
    # ------------------------------------------------------------------
    out_dir = os.path.join(PIPELINE_DIR, "output")
    os.makedirs(out_dir, exist_ok=True)

    jpd.configure_render(scene, mode="preview")
    scene.cycles.samples = 20
    all_previews = [
        (40, "ep14_v2_s01_garage_motor.png"),
        (120, "ep14_v2_s02_exhaust_stopwatch.png"),
        (545, "ep14_v2_s07_cockpit_starter.png"),
        (845, "ep14_v2_s10_piston_sparks.png"),
        (1140, "ep14_v2_s12_ecu_injector.png"),
        (1710, "ep14_v2_s16_road_riding.png"),
    ]
    pset = os.environ.get("JPD_PREVIEW_SET", "all")
    if pset == "bike":
        preview_targets = [all_previews[0], all_previews[1], all_previews[5]]
    elif pset == "s02":
        preview_targets = [all_previews[1]]
    else:
        preview_targets = all_previews
    for frame_num, fname in preview_targets:
        scene.frame_set(frame_num)
        scene.render.filepath = os.path.join(out_dir, fname)
        bpy.ops.render.render(write_still=True)

    # Save production .blend configured for Colab Cycles GPU
    jpd.configure_render(scene, mode="cycles_colab")
    blend_path = os.path.join(out_dir, "ep14_cold_start_engine.blend")
    jpd.pack_and_save(blend_path)
    print(f"[JPD] Saved 18-scene Director's Cut blend: {blend_path}")


if __name__ == "__main__":
    build_ep14_directors_cut()
