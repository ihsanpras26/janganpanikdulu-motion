"""
build_ep23_blender_assets.py
Builds realistic, cloth-simulated Blender 4.2.16 LTS PBR 3D assets for EP23
("Bahaya Jas Hujan Ponco Saat Hujan"), grounded in real Indonesian ponco kelelawar
vs two-piece Taslan rainwear anatomy and aligned to `motor_hero.glb`:

  1. blender_pipeline/assets/ep23_rider_poncho.glb
       - Seated commuter with sleek flush full-face helmet + hinged left leg (`Rider_Left_Leg_Group`)
       - ONE continuous cloth-simulated batwing poncho (`Poncho_Cloth_Mesh`) draped
         over shoulders, handlebars, knees, and rear seat under real Blender Cloth Physics,
         with baked Shape Keys / Morph Targets (`Wind_Flutter`, `Parachute_Sail`, `Snag_Left`)
         + folded collar hood (`Poncho_Collar_Hood`)
  2. blender_pipeline/assets/ep23_wheel_tangle_cutaway.glb
       - Preserved high-detail 36-tooth sprocket, chain & jammed poncho cutaway
  3. blender_pipeline/assets/ep23_rider_twopiece.glb
       - Tailored two-piece Taslan rain jacket (Signal Orange + Navy shoulder yoke, storm-flap
         zipper, folded collar, natural elbow folds) & fitted waterproof trousers + hinged
         `TwoPiece_Left_Leg_Group` + flush Scotlight reflective bands
  4. Renders 4 Cycles CPU+OIDN QA stills in `previews_ep23/`:
       - blender_qa_poncho.png (3/4 rear batwing drape & taillight coverage)
       - blender_qa_poncho_front.png (3/4 front handlebar tent drape)
       - blender_qa_poncho_wind.png (Parachute_Sail shape key preview)
       - blender_qa_twopiece.png (3/4 rear two-piece tailored rainwear)
"""

import math
import os
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ASSETS_DIR = os.path.join(ROOT_DIR, "blender_pipeline", "assets")
PREVIEWS_DIR = os.path.join(ROOT_DIR, "previews_ep23")
TEX_CACHE = os.path.join(ROOT_DIR, "blender_pipeline", "assets", "tex_ep23")
MOTOR_GLB = os.path.join(ASSETS_DIR, "motor_hero.glb")

PONCHO_GLB = os.path.join(ASSETS_DIR, "ep23_rider_poncho.glb")
TWOPIECE_GLB = os.path.join(ASSETS_DIR, "ep23_rider_twopiece.glb")

os.makedirs(PREVIEWS_DIR, exist_ok=True)
os.makedirs(TEX_CACHE, exist_ok=True)


def srgb_to_lin(r, g, b, a=1.0):
    return (r ** 2.2, g ** 2.2, b ** 2.2, a)


# ---------------------------------------------------------------------------
# 1. Procedural Tileable PBR Textures (Wet PVC Poncho & Ripstop Taslan)
# ---------------------------------------------------------------------------
def _save_png_from_rgba(filepath, arr_rgba_u8):
    h, w, _ = arr_rgba_u8.shape
    img = bpy.data.images.new(os.path.basename(filepath), width=w, height=h, alpha=True)
    flat = (arr_rgba_u8.astype(np.float32) / 255.0).reshape(-1)
    img.pixels.foreach_set(flat)
    img.filepath_raw = filepath
    img.file_format = "PNG"
    img.save()
    return img


def _smooth_periodic_noise(size, grid_n, rng):
    coarse = rng.uniform(0.0, 1.0, (grid_n, grid_n)).astype(np.float32)
    ys = (np.arange(size, dtype=np.float32) * (grid_n / size)) % grid_n
    xs = (np.arange(size, dtype=np.float32) * (grid_n / size)) % grid_n
    y0 = np.floor(ys).astype(np.int32)
    x0 = np.floor(xs).astype(np.int32)
    y1 = (y0 + 1) % grid_n
    x1 = (x0 + 1) % grid_n
    fy = (ys - y0)[:, None]
    fx = (xs - x0)[None, :]
    top = coarse[y0[:, None], x0[None, :]] * (1.0 - fx) + coarse[y0[:, None], x1[None, :]] * fx
    bot = coarse[y1[:, None], x0[None, :]] * (1.0 - fx) + coarse[y1[:, None], x1[None, :]] * fx
    return top * (1.0 - fy) + bot * fy


def _height_to_normal_u8(hmap, strength=2.0):
    dx = (np.roll(hmap, -1, axis=1) - np.roll(hmap, 1, axis=1)) * strength
    dy = (np.roll(hmap, -1, axis=0) - np.roll(hmap, 1, axis=0)) * strength
    nz = np.ones_like(hmap)
    norm = np.sqrt(dx * dx + dy * dy + nz * nz) + 1e-6
    nx, ny, nz = -dx / norm, -dy / norm, nz / norm
    out = np.zeros((hmap.shape[0], hmap.shape[1], 4), dtype=np.uint8)
    out[..., 0] = np.clip((nx * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    out[..., 1] = np.clip((ny * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    out[..., 2] = np.clip((nz * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    out[..., 3] = 255
    return out


def generate_pbr_textures():
    size = 512
    yy, xx = np.mgrid[0:size, 0:size]
    rng = np.random.default_rng(2342)

    # A. Satin Matte Coated PVC Poncho (Deep Royal Cobalt #1A6BE0 + beaded rainwater droplets)
    n_low = _smooth_periodic_noise(size, 10, rng)
    n_mid = _smooth_periodic_noise(size, 24, rng)
    n_fine = _smooth_periodic_noise(size, 56, rng)
    drops = np.zeros((size, size), dtype=np.float32)
    for _ in range(210):
        cx = rng.uniform(0, size)
        cy = rng.uniform(0, size)
        r = rng.uniform(1.8, 4.2)
        dx = np.minimum(np.abs(xx - cx), size - np.abs(xx - cx))
        dy = np.minimum(np.abs(yy - cy), size - np.abs(yy - cy))
        d2 = (dx * dx + (dy * 0.78) ** 2) / (r * r)
        drops += np.exp(-d2 * 2.2) * 0.55
    pvc_h = np.clip(0.30 * n_low + 0.22 * n_mid + 0.14 * n_fine + 0.35 * np.clip(drops, 0.0, 1.0), 0.0, 1.0)
    pvc_col = np.zeros((size, size, 4), dtype=np.uint8)
    shade = 0.88 + 0.12 * n_low + 0.07 * n_mid
    pvc_col[..., 0] = np.clip(24 * shade, 0, 255).astype(np.uint8)
    pvc_col[..., 1] = np.clip(104 * shade, 0, 255).astype(np.uint8)
    pvc_col[..., 2] = np.clip(226 * shade, 0, 255).astype(np.uint8)
    pvc_col[..., 3] = 255
    img_pvc = _save_png_from_rgba(os.path.join(TEX_CACHE, "pvc_poncho_albedo.png"), pvc_col)
    img_pvc_n = _save_png_from_rgba(os.path.join(TEX_CACHE, "pvc_poncho_nrm.png"), _height_to_normal_u8(pvc_h, 1.85))
    img_pvc_n.colorspace_settings.name = "Non-Color"

    # B. Matte Ripstop Waterproof Taslan Textile (Signal Orange)
    grid = ((xx % 6) == 0) | ((yy % 6) == 0)
    rip = 0.50 + 0.10 * grid.astype(np.float32) + 0.24 * _smooth_periodic_noise(size, 24, rng)
    ora_col = np.zeros((size, size, 4), dtype=np.uint8)
    ora_col[..., 0] = np.clip(236 * (0.87 + 0.15 * rip), 0, 255).astype(np.uint8)
    ora_col[..., 1] = np.clip(93 * (0.86 + 0.17 * rip), 0, 255).astype(np.uint8)
    ora_col[..., 2] = np.clip(24 * (0.86 + 0.17 * rip), 0, 255).astype(np.uint8)
    ora_col[..., 3] = 255
    img_ora = _save_png_from_rgba(os.path.join(TEX_CACHE, "twopiece_orange_albedo.png"), ora_col)
    img_ora_n = _save_png_from_rgba(os.path.join(TEX_CACHE, "twopiece_nrm.png"), _height_to_normal_u8(rip, 1.6))
    img_ora_n.colorspace_settings.name = "Non-Color"

    return {"pvc": (img_pvc, img_pvc_n), "orange": (img_ora, img_ora_n)}


def make_textured_mat(name, img_col, img_nrm=None, roughness=0.45, metallic=0.02, repeat=2.4, normal_strength=0.40, coat=0.0, double_sided=True):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.use_backface_culling = not double_sided
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.22
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (repeat, repeat, repeat)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    tex_c = nt.nodes.new("ShaderNodeTexImage")
    tex_c.image = img_col
    nt.links.new(mp.outputs["Vector"], tex_c.inputs["Vector"])
    nt.links.new(tex_c.outputs["Color"], bsdf.inputs["Base Color"])

    if img_nrm is not None:
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.image = img_nrm
        nrm = nt.nodes.new("ShaderNodeNormalMap")
        nrm.inputs["Strength"].default_value = normal_strength
        nt.links.new(mp.outputs["Vector"], tex_n.inputs["Vector"])
        nt.links.new(tex_n.outputs["Color"], nrm.inputs["Color"])
        nt.links.new(nrm.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_solid_mat(name, rgba, roughness=0.45, metallic=0.04, coat=0.0, emission=None, emission_strength=0.0, double_sided=False):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.use_backface_culling = not double_sided
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.12
    if emission is not None and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = emission
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


# ---------------------------------------------------------------------------
# 2. Clean BMesh + Pivot Helpers
# ---------------------------------------------------------------------------
def link_only_to(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def assign_cubic_uvs(obj, scale=2.4):
    mesh = obj.data
    if not mesh.uv_layers:
        mesh.uv_layers.new(name="UVMap")
    uv_layer = mesh.uv_layers.active
    for poly in mesh.polygons:
        n = poly.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for li in poly.loop_indices:
            co = mesh.vertices[mesh.loops[li].vertex_index].co
            if ax >= ay and ax >= az:
                uv_layer.data[li].uv = (co.y * scale, co.z * scale)
            elif ay >= ax and ay >= az:
                uv_layer.data[li].uv = (co.x * scale, co.z * scale)
            else:
                uv_layer.data[li].uv = (co.x * scale, co.y * scale)


def finalize_mesh(bm, name, mat, col, origin=Vector((0, 0, 0)), smooth=True, uv_scale=2.2):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = origin
    if origin.length > 1e-6:
        for v in mesh.vertices:
            v.co -= origin
    if mat is not None:
        mesh.materials.append(mat)
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    assign_cubic_uvs(obj, scale=uv_scale)
    col.objects.link(obj)
    return obj


def build_loft_tube(name, pts, rx_list, ry_list=None, segs=24, mat=None, col=None, origin=Vector((0, 0, 0)), cap_ends=True):
    if ry_list is None:
        ry_list = rx_list
    bm = bmesh.new()
    rings = []
    n = len(pts)
    prev_up = Vector((0.0, 0.0, 1.0))
    for i, p in enumerate(pts):
        if i == 0:
            tan = (pts[1] - pts[0]).normalized()
        elif i == n - 1:
            tan = (pts[-1] - pts[-2]).normalized()
        else:
            tan = (pts[i + 1] - pts[i - 1]).normalized()
        if tan.length < 1e-6:
            tan = Vector((0, 0, 1))
        ref = Vector((1, 0, 0)) if abs(tan.dot(prev_up)) > 0.93 else prev_up
        side = tan.cross(ref).normalized()
        up = side.cross(tan).normalized()
        prev_up = up
        rx, ry = rx_list[i], ry_list[i]
        ring = []
        for j in range(segs):
            ang = 2.0 * math.pi * j / segs
            v_pos = p + side * (math.cos(ang) * rx) + up * (math.sin(ang) * ry)
            ring.append(bm.verts.new(v_pos))
        rings.append(ring)

    for i in range(n - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(segs):
            jn = (j + 1) % segs
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))

    if cap_ends:
        bm.faces.new(reversed(rings[0]))
        bm.faces.new(rings[-1])

    return finalize_mesh(bm, name, mat, col, origin=origin)


def join_objects(objs, target_name, col, origin=Vector((0, 0, 0))):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    joined = bpy.context.view_layer.objects.active
    joined.name = target_name
    link_only_to(joined, col)
    if (joined.location - origin).length > 1e-6:
        delta = joined.location - origin
        for v in joined.data.vertices:
            v.co += delta
        joined.location = origin
    return joined


# ---------------------------------------------------------------------------
# 3. Flush Full-Face Commuter Helmet (Tight Contoured Smoke Visor!)
# ---------------------------------------------------------------------------
def helmet_shell_surface(theta, phi, head_c):
    """Exact parametric point on contoured commuter helmet ellipsoid."""
    # phi: polar angle from +Z top (0..pi), theta: azimuth around Z (0 = +X front)
    sx, sy, sz = 0.146 * 1.22, 0.146 * 0.92, 0.146 * 1.04
    cx = math.sin(phi) * math.cos(theta) * sx
    cy = math.sin(phi) * math.sin(theta) * sy
    cz = math.cos(phi) * sz
    if cx > 0.04 and cz < 0.0:
        cx += 0.028 * max(0.0, -cz * 6.0)
        cz -= 0.010
    if cx < -0.10 and 0.02 < cz < 0.09:
        cx -= 0.024 * (1.0 - abs(cy) / 0.14)
    return head_c + Vector((cx, cy, cz))


def build_helmet(col, mats, origin=Vector((0.0, 0.0, 0.0)), accent_mat=None):
    parts = []
    head_c = Vector((-0.072, 0.0, 1.482))
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=36, v_segments=24, radius=0.146)
    for v in bm.verts:
        v.co.x *= 1.22
        v.co.y *= 0.92
        v.co.z *= 1.04
        if v.co.x < -0.10 and 0.02 < v.co.z < 0.09:
            v.co.x -= 0.024 * (1.0 - abs(v.co.y) / 0.14)
        if v.co.x > 0.04 and v.co.z < 0.0:
            v.co.x += 0.028 * max(0.0, -v.co.z * 6.0)
            v.co.z -= 0.010
        v.co += head_c
    parts.append(finalize_mesh(bm, "Helmet_Shell", mats["helmet_white"], col, origin=origin))

    # Flush Smoke Visor Patch conforming directly to helmet front contour (+2.5mm)
    bm_v = bmesh.new()
    v_grid = []
    for ip in range(8):
        phi = math.radians(60.0 + ip * 4.6)  # ~60..92 deg from crown (eyeport!)
        row = []
        for it in range(17):
            th = math.radians(-84.0 + it * 10.5)
            p = helmet_shell_surface(th, phi, head_c)
            n_dir = (p - head_c).normalized()
            row.append(bm_v.verts.new(p + n_dir * 0.0025))
        v_grid.append(row)
    for ip in range(7):
        for it in range(16):
            bm_v.faces.new((v_grid[ip][it], v_grid[ip][it + 1], v_grid[ip + 1][it + 1], v_grid[ip + 1][it]))
    parts.append(finalize_mesh(bm_v, "Helmet_Visor", mats["visor_dark"], col, origin=origin))

    # Matte Black Top Center Vent Strip + Flush Rear Spoiler Fin
    bm_st = bmesh.new()
    st_grid = []
    for ip in range(12):
        phi = math.radians(15.0 + ip * 7.2)
        row = []
        for it in range(3):
            th = math.radians(180.0 - 8.0 + it * 8.0) if ip > 5 else math.radians(-8.0 + it * 8.0)
            # Continuous crown stripe from forehead (-40) back over crown (-160)
            ang = math.radians(-42.0 + ip * 11.0)
            cx = head_c.x - math.sin(ang) * 0.179
            cz = head_c.z + math.cos(ang) * 0.153
            cy = (it - 1) * 0.016
            row.append(bm_st.verts.new(Vector((cx, cy, cz))))
        st_grid.append(row)
    for ip in range(11):
        for it in range(2):
            bm_st.faces.new((st_grid[ip][it], st_grid[ip][it + 1], st_grid[ip + 1][it + 1], st_grid[ip + 1][it]))
    parts.append(finalize_mesh(bm_st, "Helmet_Stripe", accent_mat or mats["accent_orange"], col, origin=origin))

    # Snug Neck Roll Collar
    parts.append(build_loft_tube(
        "Rider_Neck",
        [Vector((-0.108, 0.0, 1.320)), Vector((-0.088, 0.0, 1.400))],
        [0.056, 0.050],
        segs=18,
        mat=mats["dark_fabric"],
        col=col,
        origin=origin,
    ))
    return parts


def build_leg_chain(prefix, side_sign, mat_pants, mat_shoe, mat_sole, col, origin):
    hip = Vector((-0.195, side_sign * 0.106, 0.810))
    knee = Vector((0.125, side_sign * 0.168, 0.560))
    ankle = Vector((0.175, side_sign * 0.156, 0.302))
    pts = [hip, hip.lerp(knee, 0.50) + Vector((0.0, 0.0, 0.015)), knee, knee.lerp(ankle, 0.52), ankle]
    rx = [0.084, 0.072, 0.062, 0.056, 0.048]
    pants = build_loft_tube(f"{prefix}_Pants", pts, rx, rx, segs=22, mat=mat_pants, col=col, origin=origin)

    fx, fy, fz = ankle.x, ankle.y, 0.242
    shoe_pts = [
        Vector((fx - 0.050, fy, fz + 0.036)),
        Vector((fx, fy, fz + 0.042)),
        Vector((fx + 0.085, fy, fz + 0.030)),
        Vector((fx + 0.138, fy, fz + 0.020)),
    ]
    shoe = build_loft_tube(f"{prefix}_Shoe", shoe_pts, [0.044, 0.050, 0.046, 0.030], [0.036, 0.038, 0.028, 0.018], segs=18, mat=mat_shoe, col=col, origin=origin)
    sole = build_loft_tube(
        f"{prefix}_Sole",
        [Vector((fx - 0.052, fy, fz + 0.010)), Vector((fx + 0.040, fy, fz + 0.010)), Vector((fx + 0.142, fy, fz + 0.010))],
        [0.046, 0.048, 0.032], [0.014, 0.014, 0.012], segs=14, mat=mat_sole, col=col, origin=origin,
    )
    return [pants, shoe, sole]


def build_arm_chain(prefix, side_sign, mat_sleeve, mat_glove, col, origin):
    shoulder_core = Vector((-0.125, side_sign * 0.125, 1.245))
    deltoid = Vector((-0.095, side_sign * 0.188, 1.225))
    elbow = Vector((0.085, side_sign * 0.275, 1.015))
    wrist = Vector((0.325, side_sign * 0.325, 0.855))
    grip = Vector((0.355, side_sign * 0.332, 0.840))
    sleeve = build_loft_tube(
        f"{prefix}_Sleeve",
        [shoulder_core, deltoid, deltoid.lerp(elbow, 0.5), elbow, wrist],
        [0.064, 0.066, 0.058, 0.052, 0.042],
        segs=20,
        mat=mat_sleeve,
        col=col,
        origin=origin,
    )
    glove = build_loft_tube(
        f"{prefix}_Glove",
        [wrist, wrist.lerp(grip, 0.55), grip + Vector((0.022, 0.0, -0.010))],
        [0.038, 0.036, 0.026],
        segs=14,
        mat=mat_glove,
        col=col,
        origin=origin,
    )
    return [sleeve, glove]


# ---------------------------------------------------------------------------
# 4. Asset 1: Real Cloth-Simulated Ponco Kelelawar (`ep23_rider_poncho.glb`)
# ---------------------------------------------------------------------------
def build_collision_proxy(sim_col):
    """Builds a smooth watertight proxy collision hull of Seated Rider + Scooter."""
    mat = make_solid_mat("Sim_Proxy_Mat", (0.2, 0.2, 0.2, 1.0))
    parts = []
    # Smooth torso + shoulders bar (holds poncho up at shoulders cleanly!)
    parts.append(build_loft_tube(
        "Sim_Torso",
        [Vector((-0.20, 0.0, 0.82)), Vector((-0.16, 0.0, 1.04)), Vector((-0.11, 0.0, 1.26)), Vector((-0.10, 0.0, 1.33))],
        [0.12, 0.135, 0.135, 0.075], [0.165, 0.185, 0.205, 0.085], segs=18, mat=mat, col=sim_col,
    ))
    # Smooth tent bar across Left & Right out-stretched rider arms -> grips!
    for s in (+1.0, -1.0):
        parts.append(build_loft_tube(
            f"Sim_Arm_{'L' if s > 0 else 'R'}",
            [Vector((-0.11, s * 0.16, 1.25)), Vector((0.085, s * 0.275, 1.025)), Vector((0.345, s * 0.335, 0.86))],
            [0.070, 0.062, 0.052], segs=14, mat=mat, col=sim_col,
        ))
        parts.append(build_loft_tube(
            f"Sim_Thigh_{'L' if s > 0 else 'R'}",
            [Vector((-0.19, s * 0.11, 0.81)), Vector((0.12, s * 0.17, 0.56)), Vector((0.17, s * 0.16, 0.30))],
            [0.088, 0.072, 0.060], segs=14, mat=mat, col=sim_col,
        ))
    # Smooth scooter saddle seat + WIDER rear side body fairing (|Y| <= 0.24 so motor_hero fairings NEVER clip cloth!)
    bm_sc = bmesh.new()
    # Seat cushion wedge from front apron (+0.28) back to rear tail cowl (-0.86)
    bmesh.ops.create_cube(bm_sc, size=1.0, matrix=Matrix.Translation(Vector((-0.34, 0.0, 0.70))) @ Matrix.Diagonal((0.92, 0.40, 0.18, 1.0)))
    # Wide lower body fairing matching widest rear panels & CVT/exhaust clearance
    bmesh.ops.create_cube(bm_sc, size=1.0, matrix=Matrix.Translation(Vector((-0.42, 0.0, 0.48))) @ Matrix.Diagonal((0.90, 0.46, 0.38, 1.0)))
    # Front leg-shield & steering head
    bmesh.ops.create_cube(bm_sc, size=1.0, matrix=Matrix.Translation(Vector((0.35, 0.0, 0.62))) @ Matrix.Diagonal((0.32, 0.42, 0.62, 1.0)))
    # Rear taillight/grabrail bump to drape rear cape CLEANLY over rear tail light
    bmesh.ops.create_cube(bm_sc, size=1.0, matrix=Matrix.Translation(Vector((-0.78, 0.0, 0.72))) @ Matrix.Diagonal((0.26, 0.34, 0.16, 1.0)))
    # Rear wheel collision cylinder (keeps cloth outside spinning rear wheel!)
    bmesh.ops.create_cone(
        bm_sc, cap_ends=True, segments=20, radius1=0.265, radius2=0.265, depth=0.22,
        matrix=Matrix.Translation(Vector((-0.65, 0.0, 0.26))) @ Matrix.Rotation(math.pi * 0.5, 4, "X"),
    )
    parts.append(finalize_mesh(bm_sc, "Sim_Scooter_Hull", mat, sim_col))

    hull = join_objects(parts, "Sim_Collision_Hull", sim_col)
    mod = hull.modifiers.new(name="Collision", type="COLLISION")
    hull.collision.thickness_outer = 0.018
    hull.collision.cloth_friction = 9.0
    hull.collision.damping = 0.45
    return hull


def build_poncho_cloth_mesh(mats, poncho_col, sim_col):
    """Generates one continuous flat/tented 56x56 poncho kelelawar & bakes 4 Cloth Wind States."""
    nx, ny = 56, 56
    x_min, x_max = -1.10, 0.56   # Covers rear tail lamp (-0.84) down & front handlebar apron (+0.56)
    y_min, y_max = -0.80, 0.80   # True wide batwing wingspan covering shoulders + extended arms + sides!
    collar_c = Vector((-0.095, 0.0))
    collar_r = 0.068

    bm = bmesh.new()
    grid = [[None] * ny for _ in range(nx)]
    uv_layer = bm.loops.layers.uv.new("UVMap")

    for ix in range(nx):
        tx = ix / (nx - 1)
        px = x_min + tx * (x_max - x_min)
        for iy in range(ny):
            ty = iy / (ny - 1)
            py = y_min + ty * (y_max - y_min)

            # Broad batwing silhouette: stays wide across arms (+0.35, ±0.45) and drops curved along sides
            ux = (px - (-0.26)) / 0.88
            uy = py / 0.82
            corner_clip = max(0.0, (ux * ux + uy * uy) - 1.24)
            if corner_clip > 0.0:
                px_adj = -0.26 + (px + 0.26) / math.sqrt(1.0 + corner_clip * 0.50)
                py_adj = py / math.sqrt(1.0 + corner_clip * 0.50)
            else:
                px_adj, py_adj = px, py

            dr = math.hypot(px_adj - collar_c.x, py_adj - collar_c.y)
            if dr < collar_r:
                continue

            # Start gently arched tented ABOVE the outstretched arms & wide body so cloth drapes OVER sleeves!
            arm_ridge = 1.38 - 0.44 * max(0.0, (px_adj - collar_c.x) / 0.52) - 0.30 * max(0.0, (collar_c.x - px_adj) / 0.96)
            wing_drop = 0.38 * max(0.0, (abs(py_adj) - 0.34) / 0.46)
            pz = max(0.86, arm_ridge - wing_drop)
            v = bm.verts.new(Vector((px_adj, py_adj, pz)))
            grid[ix][iy] = v

    for ix in range(nx - 1):
        for iy in range(ny - 1):
            v00 = grid[ix][iy]
            v10 = grid[ix + 1][iy]
            v11 = grid[ix + 1][iy + 1]
            v01 = grid[ix][iy + 1]
            if v00 and v10 and v11 and v01:
                f = bm.faces.new((v00, v10, v11, v01))
                for loop in f.loops:
                    co = loop.vert.co
                    loop[uv_layer].uv = ((co.x - x_min) / (x_max - x_min) * 2.0, (co.y - y_min) / (y_max - y_min) * 2.0)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("Poncho_Cloth_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    poncho_obj = bpy.data.objects.new("Poncho_Cloth_Mesh", mesh)
    poncho_obj.data.materials.append(mats["poncho_blue"])
    for p in mesh.polygons:
        p.use_smooth = True
    poncho_col.objects.link(poncho_obj)

    # Pin vertex group (`Pin_Anchors`): collar rim + handlebar wrist grip loops + light shoulder crown hold
    vg_pin = poncho_obj.vertex_groups.new(name="Pin_Anchors")
    wrist_L = Vector((0.33, 0.33))
    wrist_R = Vector((0.33, -0.33))
    for v in mesh.vertices:
        dr_collar = math.hypot(v.co.x - collar_c.x, v.co.y - collar_c.y)
        dr_wl = math.hypot(v.co.x - wrist_L.x, v.co.y - wrist_L.y)
        dr_wr = math.hypot(v.co.x - wrist_R.x, v.co.y - wrist_R.y)
        if dr_collar < collar_r + 0.038:
            vg_pin.add([v.index], 1.0, "REPLACE")
        elif dr_wl < 0.075 or dr_wr < 0.075:
            vg_pin.add([v.index], 0.92, "REPLACE")

    # Configure Blender Cloth Physics!
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = 108

    cloth_mod = poncho_obj.modifiers.new(name="PonchoCloth", type="CLOTH")
    cs = cloth_mod.settings
    cs.quality = 6
    cs.mass = 0.24
    cs.air_damping = 1.25
    cs.tension_stiffness = 18.0
    cs.compression_stiffness = 18.0
    cs.bending_stiffness = 0.35
    cs.vertex_group_mass = "Pin_Anchors"
    cs.pin_stiffness = 1.0
    cloth_mod.collision_settings.use_collision = True
    cloth_mod.collision_settings.distance_min = 0.015
    cloth_mod.collision_settings.use_self_collision = False  # clean smooth folds without snag explodes
    cloth_mod.collision_settings.collection = sim_col

    cloth_mod.point_cache.frame_start = 1
    cloth_mod.point_cache.frame_end = 108

    # Force Fields (Front Wind, Turbulence, Updraft Parachute Wind, Lateral Mirror Snag Wind)
    bpy.ops.object.effector_add(type="WIND", location=(1.4, 0.0, 0.85))
    wind_front = bpy.context.active_object
    wind_front.name = "Wind_Front"
    wind_front.rotation_euler = (0.0, math.radians(-84.0), 0.0)  # blows toward -X (rearward)
    wind_front.field.strength = 8.0
    wind_front.field.noise = 1.5
    link_only_to(wind_front, sim_col)

    bpy.ops.object.effector_add(type="TURBULENCE", location=(-0.3, 0.0, 0.65))
    turb = bpy.context.active_object
    turb.name = "Wind_Turb"
    turb.field.strength = 0.0
    turb.field.size = 0.42
    link_only_to(turb, sim_col)

    bpy.ops.object.effector_add(type="WIND", location=(-0.1, 0.0, 0.20))
    wind_up = bpy.context.active_object
    wind_up.name = "Wind_Parachute"
    wind_up.rotation_euler = (0.0, math.radians(-28.0), 0.0)  # blows upward + rearward under poncho belly!
    wind_up.field.strength = 0.0
    wind_up.field.use_max_distance = True
    wind_up.field.distance_max = 1.35
    link_only_to(wind_up, sim_col)

    bpy.ops.object.effector_add(type="WIND", location=(0.0, -1.1, 0.60))
    wind_side = bpy.context.active_object
    wind_side.name = "Wind_Cross_Left"
    wind_side.rotation_euler = (math.radians(-90.0), 0.0, 0.0)  # blows toward +Y (Three.js -Z left lane!)
    wind_side.field.strength = 0.0
    link_only_to(wind_side, sim_col)

    # Dramatic distinct wind states so Morph Targets pop in motion & stills!
    wind_front.field.strength = 5.0; wind_front.field.keyframe_insert("strength", frame=1)
    wind_front.field.strength = 7.0; wind_front.field.keyframe_insert("strength", frame=28)
    wind_front.field.strength = 34.0; wind_front.field.keyframe_insert("strength", frame=42)
    wind_front.field.strength = 38.0; wind_front.field.keyframe_insert("strength", frame=54)
    wind_front.field.strength = 54.0; wind_front.field.keyframe_insert("strength", frame=76)
    wind_front.field.strength = 12.0; wind_front.field.keyframe_insert("strength", frame=90)

    turb.field.strength = 0.0; turb.field.keyframe_insert("strength", frame=28)
    turb.field.strength = 12.0; turb.field.keyframe_insert("strength", frame=46)
    turb.field.strength = 7.0; turb.field.keyframe_insert("strength", frame=76)
    turb.field.strength = 2.0; turb.field.keyframe_insert("strength", frame=104)

    wind_up.field.strength = 0.0; wind_up.field.keyframe_insert("strength", frame=52)
    wind_up.field.strength = 64.0; wind_up.field.keyframe_insert("strength", frame=72)
    wind_up.field.strength = 70.0; wind_up.field.keyframe_insert("strength", frame=80)
    wind_up.field.strength = 0.0; wind_up.field.keyframe_insert("strength", frame=92)

    wind_side.field.strength = 0.0; wind_side.field.keyframe_insert("strength", frame=80)
    wind_side.field.strength = 52.0; wind_side.field.keyframe_insert("strength", frame=98)
    wind_side.field.strength = 58.0; wind_side.field.keyframe_insert("strength", frame=108)

    # Bake full Cloth timeline cleanly!
    print("[JPD] Simulating Blender Cloth Physics (108 frames) for real Ponco Kelelawar...", flush=True)
    snapshots = {}
    targets = {
        28: "Cruise_Drape",
        50: "Wind_Flutter",
        78: "Parachute_Sail",
        104: "Snag_Left",
    }
    for f in range(1, 109):
        scene.frame_set(f)
        if f in targets:
            dg = bpy.context.evaluated_depsgraph_get()
            ev = poncho_obj.evaluated_get(dg)
            em = ev.to_mesh()
            snapshots[targets[f]] = [v.co.copy() for v in em.vertices]
            ev.to_mesh_clear()
            print(f"  Captured Cloth state '{targets[f]}' at frame {f}", flush=True)

    # Remove dynamic sim modifier & wind force objects, write clean Basis + 3 Shape Keys!
    poncho_obj.modifiers.remove(cloth_mod)
    for o in (wind_front, turb, wind_up, wind_side):
        bpy.data.objects.remove(o, do_unlink=True)

    basis_pts = snapshots["Cruise_Drape"]
    for i, co in enumerate(basis_pts):
        poncho_obj.data.vertices[i].co = co
    poncho_obj.data.update()

    poncho_obj.shape_key_add(name="Basis", from_mix=False)
    for sk_name in ("Wind_Flutter", "Parachute_Sail", "Snag_Left"):
        sk = poncho_obj.shape_key_add(name=sk_name, from_mix=False)
        for i, co in enumerate(snapshots[sk_name]):
            sk.data[i].co = co

    scene.frame_set(1)
    return poncho_obj


def build_rider_poncho(mats, poncho_col, sim_col):
    parts = []
    # Seated Jeans Legs + Boots (Right static on floorboard, Left hinged at Left Hip for S05 leg struggle!)
    parts += build_leg_chain("Poncho_Leg_R", -1.0, mats["denim"], mats["shoe_dark"], mats["shoe_sole"], poncho_col, Vector((0, 0, 0)))

    hip_L = Vector((-0.195, 0.106, 0.810))
    left_leg_parts = build_leg_chain("Poncho_Leg_L_Part", +1.0, mats["denim"], mats["shoe_dark"], mats["shoe_sole"], poncho_col, origin=hip_L)
    parts.append(join_objects(left_leg_parts, "Rider_Left_Leg_Group", poncho_col, origin=hip_L))

    # Batwing PVC sleeves underneath drape + gloved hands on grips + Helmet
    parts += build_helmet(poncho_col, mats, accent_mat=mats["visor_dark"])
    parts += build_arm_chain("Poncho_Arm_L", +1.0, mats["poncho_blue"], mats["glove_black"], poncho_col, Vector((0, 0, 0)))
    parts += build_arm_chain("Poncho_Arm_R", -1.0, mats["poncho_blue"], mats["glove_black"], poncho_col, Vector((0, 0, 0)))

    # Raised Poncho Turtleneck Collar + Folded Back Hood (matches blue PVC fabric!)
    collar_ring = build_loft_tube(
        "Poncho_Collar",
        [Vector((-0.095, 0.0, 1.320)), Vector((-0.092, 0.0, 1.368))],
        [0.088, 0.072],
        [0.092, 0.074],
        segs=22,
        mat=mats["poncho_blue"],
        col=poncho_col,
    )
    hood_fold = build_loft_tube(
        "Poncho_Folded_Hood",
        [Vector((-0.165, -0.052, 1.325)), Vector((-0.205, 0.0, 1.295)), Vector((-0.165, 0.052, 1.325))],
        [0.032, 0.048, 0.032],
        segs=16,
        mat=mats["poncho_blue"],
        col=poncho_col,
    )
    parts += [collar_ring, hood_fold]

    # Collision proxy + Real Blender Cloth Simulation for Poncho_Cloth_Mesh!
    build_collision_proxy(sim_col)
    cloth_obj = build_poncho_cloth_mesh(mats, poncho_col, sim_col)
    parts.append(cloth_obj)
    return parts


# ---------------------------------------------------------------------------
# 5. Asset 3: Tailored Two-Piece Taslan Rain Suit (`ep23_rider_twopiece.glb`)
# ---------------------------------------------------------------------------
def build_rider_twopiece(mats, col):
    parts = []
    parts += build_leg_chain("TwoPiece_Leg_R", -1.0, mats["navy_suit"], mats["shoe_dark"], mats["shoe_sole"], col, Vector((0, 0, 0)))

    hip_L = Vector((-0.195, 0.106, 0.810))
    ll_parts = build_leg_chain("TwoPiece_Leg_L_Part", +1.0, mats["navy_suit"], mats["shoe_dark"], mats["shoe_sole"], col, origin=hip_L)
    calf_L = Vector((0.156, 0.160, 0.395))
    ll_parts.append(build_loft_tube(
        "TwoPiece_Scotlight_Calf_L",
        [calf_L + Vector((-0.004, 0.0, 0.022)), calf_L + Vector((0.004, 0.0, -0.022))],
        [0.059, 0.056],
        segs=22,
        mat=mats["scotlight"],
        col=col,
        origin=hip_L,
    ))
    parts.append(join_objects(ll_parts, "TwoPiece_Left_Leg_Group", col, origin=hip_L))

    calf_R = Vector((0.156, -0.160, 0.395))
    parts.append(build_loft_tube(
        "TwoPiece_Scotlight_Calf_R",
        [calf_R + Vector((-0.004, 0.0, 0.022)), calf_R + Vector((0.004, 0.0, -0.022))],
        [0.059, 0.056],
        segs=22,
        mat=mats["scotlight"],
        col=col,
    ))

    # Seamless seat hip base (matches trousers cleanly, no protruding side bubble!)
    parts.append(build_loft_tube(
        "TwoPiece_Hip_Seat",
        [Vector((-0.205, 0.0, 0.775)), Vector((-0.195, 0.0, 0.835))],
        [0.118, 0.120],
        [0.162, 0.166],
        segs=26,
        mat=mats["navy_suit"],
        col=col,
    ))

    parts += build_helmet(col, mats, accent_mat=mats["scotlight"])
    parts += build_arm_chain("TwoPiece_Arm_L", +1.0, mats["jacket_orange"], mats["glove_black"], col, Vector((0, 0, 0)))
    parts += build_arm_chain("TwoPiece_Arm_R", -1.0, mats["jacket_orange"], mats["glove_black"], col, Vector((0, 0, 0)))

    # Smooth Raglan Two-Piece Rain Jacket (flared bottom jacket skirt covering hip waist cleanly + navy shoulder yoke!)
    parts.append(build_loft_tube(
        "TwoPiece_Jacket_Body",
        [
            Vector((-0.208, 0.0, 0.788)),  # Overlaps navy trouser waist cleanly
            Vector((-0.192, 0.0, 0.855)),  # Slight elastic cinch waist
            Vector((-0.168, 0.0, 0.960)),  # Mid ribcage
            Vector((-0.140, 0.0, 1.115)),  # Chest/upper back
            Vector((-0.120, 0.0, 1.240)),  # Raglan armhole level
        ],
        [0.128, 0.118, 0.122, 0.130, 0.118],
        [0.176, 0.164, 0.172, 0.195, 0.198],
        segs=28,
        mat=mats["jacket_orange"],
        col=col,
    ))
    # Navy Raglan Upper Shoulder Yoke & High Waterproof Collar
    parts.append(build_loft_tube(
        "TwoPiece_Navy_Yoke",
        [
            Vector((-0.122, 0.0, 1.215)),
            Vector((-0.112, 0.0, 1.298)),
            Vector((-0.100, 0.0, 1.358)),
        ],
        [0.122, 0.092, 0.068],
        [0.204, 0.155, 0.076],
        segs=28,
        mat=mats["navy_suit"],
        col=col,
    ))
    parts.append(build_loft_tube(
        "TwoPiece_Storm_Hood",
        [Vector((-0.168, -0.050, 1.320)), Vector((-0.202, 0.0, 1.300)), Vector((-0.168, 0.050, 1.320))],
        [0.030, 0.044, 0.030],
        segs=14,
        mat=mats["navy_suit"],
        col=col,
    ))
    # Navy lower jacket waist piping cuff
    parts.append(build_loft_tube(
        "TwoPiece_Waist_Piping",
        [Vector((-0.208, 0.0, 0.785)), Vector((-0.202, 0.0, 0.818))],
        [0.132, 0.128],
        [0.180, 0.176],
        segs=26,
        mat=mats["navy_suit"],
        col=col,
    ))

    # Flush 3M Scotlight Stripes (+6mm radial proud baked cleanly so ZERO z-fighting!)
    scot_parts = []
    scot_parts.append(build_loft_tube(
        "Scot_Chest_Band",
        [Vector((-0.152, 0.0, 1.032)), Vector((-0.145, 0.0, 1.068))],
        [0.136, 0.138],
        [0.194, 0.198],
        segs=28,
        mat=mats["scotlight"],
        col=col,
    ))
    scot_parts.append(build_loft_tube(
        "Scot_Back_Yoke_Line",
        [Vector((-0.127, 0.0, 1.196)), Vector((-0.122, 0.0, 1.226))],
        [0.128, 0.126],
        [0.206, 0.208],
        segs=28,
        mat=mats["scotlight"],
        col=col,
    ))
    for sy in (0.242, -0.242):
        p0 = Vector((-0.005, sy, 1.112))
        p1 = Vector((0.032, sy * 1.04, 1.072))
        scot_parts.append(build_loft_tube(f"Scot_Arm_{'L' if sy > 0 else 'R'}", [p0, p1], [0.065, 0.063], segs=20, mat=mats["scotlight"], col=col))
    parts.append(join_objects(scot_parts, "Scotlight_Stripes", col))
    return parts


# ---------------------------------------------------------------------------
# 6. Fast Cycles CPU+OIDN QA Stills (Verifies Drape, Shape Keys & Two-Piece)
# ---------------------------------------------------------------------------
def render_qa_stills(bike_col, poncho_col, twopiece_col, cloth_obj):
    print("[JPD] Rendering 4 EP23 Cycles QA stills...", flush=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 10
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.max_bounces = 4
    scene.render.resolution_x = 480
    scene.render.resolution_y = 640
    scene.view_settings.view_transform = "AgX"

    world = bpy.data.worlds.new("QA_World")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.45, 0.56, 0.72, 1.0)
    bg.inputs["Strength"].default_value = 1.05

    bpy.ops.object.light_add(type="AREA", location=(-1.8, 2.5, 2.6))
    key = bpy.context.active_object
    key.data.energy = 380.0
    key.data.size = 2.6

    bpy.ops.object.light_add(type="AREA", location=(1.8, -1.8, 2.0))
    fill = bpy.context.active_object
    fill.data.energy = 200.0
    fill.data.size = 2.2

    bpy.ops.mesh.primitive_plane_add(size=10.0, location=(0.0, 0.0, 0.0))
    floor = bpy.context.active_object
    floor.data.materials.append(make_solid_mat("QA_Asphalt", srgb_to_lin(0.10, 0.12, 0.16), roughness=0.28, coat=0.45))

    bpy.ops.object.camera_add(location=(-1.65, 2.25, 1.25))
    cam = bpy.context.active_object
    scene.camera = cam
    tgt = bpy.data.objects.new("QA_Target", None)
    scene.collection.objects.link(tgt)
    con = cam.constraints.new("TRACK_TO")
    con.target = tgt
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"

    # 1. QA Poncho Rear-Left 3/4 (Basis Drape)
    bike_col.hide_render = False
    poncho_col.hide_render = False
    twopiece_col.hide_render = True
    tgt.location = (-0.22, 0.0, 0.78)
    cam.location = (-1.70, 2.15, 1.25)
    cam.data.lens = 35.0
    scene.render.filepath = os.path.join(PREVIEWS_DIR, "blender_qa_poncho.png")
    bpy.ops.render.render(write_still=True)

    # 2. QA Poncho Front-Left 3/4 (Tent over Handlebars & Knees)
    cam.location = (1.65, 2.10, 1.32)
    scene.render.filepath = os.path.join(PREVIEWS_DIR, "blender_qa_poncho_front.png")
    bpy.ops.render.render(write_still=True)

    # 3. QA Poncho Wind State (Parachute_Sail Shape Key!)
    cloth_obj.data.shape_keys.key_blocks["Parachute_Sail"].value = 1.0
    bpy.context.view_layer.update()
    cam.location = (-1.75, 2.15, 1.25)
    scene.render.filepath = os.path.join(PREVIEWS_DIR, "blender_qa_poncho_wind.png")
    bpy.ops.render.render(write_still=True)
    cloth_obj.data.shape_keys.key_blocks["Parachute_Sail"].value = 0.0

    # 4. QA Tailored Two-Piece Rain Suit
    poncho_col.hide_render = True
    twopiece_col.hide_render = False
    cam.location = (-1.65, -2.05, 1.28)
    scene.render.filepath = os.path.join(PREVIEWS_DIR, "blender_qa_twopiece.png")
    bpy.ops.render.render(write_still=True)

    for o in (key, fill, floor, cam, tgt):
        bpy.data.objects.remove(o, do_unlink=True)


def export_collection_glb(col, filepath):
    bpy.ops.object.select_all(action="DESELECT")
    for o in col.objects:
        o.hide_viewport = False
        o.hide_render = False
        o.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=filepath,
        export_format="GLB",
        use_selection=True,
        export_apply=False,
        export_normals=True,
        export_texcoords=True,
        export_materials="EXPORT",
        export_morph=True,
        export_morph_normal=True,
    )


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    bike_col = bpy.data.collections.new("Bike_Ref")
    scene.collection.children.link(bike_col)
    bpy.ops.import_scene.gltf(filepath=MOTOR_GLB)
    imported = list(bpy.data.objects)
    pts_w = []
    for o in imported:
        link_only_to(o, bike_col)
        if o.type == "MESH":
            for corner in o.bound_box:
                pts_w.append(o.matrix_world @ Vector(corner))
    min_v = Vector((min(p.x for p in pts_w), min(p.y for p in pts_w), min(p.z for p in pts_w)))
    max_v = Vector((max(p.x for p in pts_w), max(p.y for p in pts_w), max(p.z for p in pts_w)))
    shift = Vector((-(min_v.x + max_v.x) * 0.5, -(min_v.y + max_v.y) * 0.5, -min_v.z))
    for o in imported:
        if o.parent is None:
            o.location += shift
    bpy.context.view_layer.update()

    texs = generate_pbr_textures()
    mats = {
        "poncho_blue": make_textured_mat("JPD_PonchoPVC", *texs["pvc"], roughness=0.38, metallic=0.02, repeat=2.0, normal_strength=0.35, coat=0.22, double_sided=True),
        "jacket_orange": make_textured_mat("JPD_TwoPieceOrange", *texs["orange"], roughness=0.58, metallic=0.02, repeat=3.0, normal_strength=0.30, coat=0.06, double_sided=False),
        "navy_suit": make_solid_mat("JPD_NavySuit", srgb_to_lin(0.10, 0.13, 0.30), roughness=0.60, metallic=0.02, coat=0.06),
        "scotlight": make_solid_mat("JPD_Scotlight", srgb_to_lin(0.90, 0.96, 0.98), roughness=0.18, metallic=0.80, coat=0.55, emission=srgb_to_lin(0.75, 0.95, 0.55), emission_strength=0.65),
        "denim": make_solid_mat("JPD_Denim", srgb_to_lin(0.13, 0.18, 0.30), roughness=0.84, metallic=0.02),
        "dark_fabric": make_solid_mat("JPD_DarkFabric", srgb_to_lin(0.10, 0.12, 0.18), roughness=0.72, metallic=0.04),
        "helmet_white": make_solid_mat("JPD_HelmetWhite", srgb_to_lin(0.95, 0.96, 0.98), roughness=0.14, metallic=0.06, coat=0.85),
        "visor_dark": make_solid_mat("JPD_VisorDark", srgb_to_lin(0.05, 0.07, 0.12), roughness=0.08, metallic=0.25, coat=0.95),
        "accent_orange": make_solid_mat("JPD_AccentOrange", srgb_to_lin(0.94, 0.37, 0.09), roughness=0.24, metallic=0.10, coat=0.55),
        "glove_black": make_solid_mat("JPD_GloveBlack", srgb_to_lin(0.11, 0.12, 0.15), roughness=0.62, metallic=0.06),
        "shoe_dark": make_solid_mat("JPD_ShoeDark", srgb_to_lin(0.14, 0.16, 0.22), roughness=0.54, metallic=0.04),
        "shoe_sole": make_solid_mat("JPD_ShoeSole", srgb_to_lin(0.84, 0.86, 0.90), roughness=0.64, metallic=0.02),
    }

    sim_col = bpy.data.collections.new("Cloth_Sim_Proxy")
    scene.collection.children.link(sim_col)

    poncho_col = bpy.data.collections.new("Rider_Poncho")
    scene.collection.children.link(poncho_col)
    build_rider_poncho(mats, poncho_col, sim_col)

    # Clean up simulation collision proxy before QA renders & GLB export!
    for o in list(sim_col.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(sim_col)

    twopiece_col = bpy.data.collections.new("Rider_TwoPiece")
    scene.collection.children.link(twopiece_col)
    build_rider_twopiece(mats, twopiece_col)

    cloth_obj = bpy.data.objects.get("Poncho_Cloth_Mesh")
    render_qa_stills(bike_col, poncho_col, twopiece_col, cloth_obj)

    export_collection_glb(poncho_col, PONCHO_GLB)
    export_collection_glb(twopiece_col, TWOPIECE_GLB)

    print("EXPORTED_PONCHO:", PONCHO_GLB, os.path.getsize(PONCHO_GLB))
    print("EXPORTED_TWOPIECE:", TWOPIECE_GLB, os.path.getsize(TWOPIECE_GLB))


if __name__ == "__main__":
    main()
