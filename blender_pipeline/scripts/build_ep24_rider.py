"""
build_ep24_rider.py
High-craft realistic Indonesian female commuter 3D asset (`ep24_rider.glb`)
built in Blender 4.2.16 LTS for EP24 ("Cara Angkat Motor Matic Roboh Sendirian").

Features:
  1. Sculpted anatomical female face (tucked upper-throat + defined jawline & chin,
     3D nose bridge/tip, orbital eye sockets, 3D sclera + dark iris eyeballs, upper lash
     rims, expressive brows, 3D rose lips, ears) + warm skin PBR.
  2. Closed-forehead Sleek Pearl-Ivory Open-Face Helmet (Indigo/Orange side stripe,
     aluminum visor pivots, chin strap, smoked clear visor peak) + dark temple hair
     & layered multi-strand ponytail.
  3. Sloped organic commuter jacket shoulders (deltoid slope + smooth voxel-fused shell,
     flush contour-following zipper, streamlined pocket welts, collar, ribbed wrist cuffs)
     over seamless continuous sculpted indigo denim jeans + selvedge cuffs + sneakers.
  4. Collinear wrist-aligned slender hands (`+side_sign * a_ang` fixed!) with articulated
     `Hand_L/R` + `Fingers_L/R` bones and exact Three.js local grip vectors printed cleanly.
"""

import json
import math
import os
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ASSETS_DIR = os.path.join(ROOT_DIR, "blender_pipeline", "assets")
PREVIEWS_DIR = os.path.join(ROOT_DIR, "previews_ep24")
TEX_CACHE = os.path.join(ASSETS_DIR, "tex_ep24_rider")
MOTOR_GLB = os.path.join(ASSETS_DIR, "motor_hero.glb")
OUT_GLB = os.path.join(ASSETS_DIR, "ep24_rider.glb")

os.makedirs(PREVIEWS_DIR, exist_ok=True)
os.makedirs(TEX_CACHE, exist_ok=True)


def srgb_to_lin(r, g, b, a=1.0):
    return (r ** 2.2, g ** 2.2, b ** 2.2, a)


def blender_to_three_vec(v):
    return Vector((v.x, v.z, -v.y))


# ---------------------------------------------------------------------------
# 1. Procedural PBR Textures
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


def _height_to_normal_u8(hmap, strength=1.6):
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


def generate_textures():
    size = 512
    yy, xx = np.mgrid[0:size, 0:size]
    rng = np.random.default_rng(2408)

    wx = np.sin(xx * (2 * math.pi * 96 / size))
    wy = np.sin(yy * (2 * math.pi * 96 / size))
    val = np.clip(0.50 + 0.14 * (wx * wy) + 0.22 * _smooth_periodic_noise(size, 20, rng), 0.0, 1.0)
    j_col = np.zeros((size, size, 4), dtype=np.uint8)
    j_col[..., 0] = np.clip(174 + val * 34, 0, 255).astype(np.uint8)
    j_col[..., 1] = np.clip(62 + val * 20, 0, 255).astype(np.uint8)
    j_col[..., 2] = np.clip(32 + val * 14, 0, 255).astype(np.uint8)
    j_col[..., 3] = 255
    img_j = _save_png_from_rgba(os.path.join(TEX_CACHE, "jacket_col.png"), j_col)
    img_j_nrm = _save_png_from_rgba(os.path.join(TEX_CACHE, "jacket_nrm.png"), _height_to_normal_u8(val, 1.6))
    img_j_nrm.colorspace_settings.name = "Non-Color"

    tw = 0.45 + 0.18 * np.sin((xx + yy) * (2 * math.pi * 96 / size))
    tval = np.clip(tw + 0.24 * _smooth_periodic_noise(size, 24, rng), 0.0, 1.0)
    d_col = np.zeros((size, size, 4), dtype=np.uint8)
    d_col[..., 0] = np.clip(24 + tval * 18, 0, 255).astype(np.uint8)
    d_col[..., 1] = np.clip(36 + tval * 22, 0, 255).astype(np.uint8)
    d_col[..., 2] = np.clip(62 + tval * 30, 0, 255).astype(np.uint8)
    d_col[..., 3] = 255
    img_d = _save_png_from_rgba(os.path.join(TEX_CACHE, "denim_col.png"), d_col)
    img_d_nrm = _save_png_from_rgba(os.path.join(TEX_CACHE, "denim_nrm.png"), _height_to_normal_u8(tval, 1.6))
    img_d_nrm.colorspace_settings.name = "Non-Color"

    sval = _smooth_periodic_noise(size, 32, rng)
    sk_col = np.zeros((size, size, 4), dtype=np.uint8)
    sk_col[..., 0] = np.clip(218 + sval * 10, 0, 255).astype(np.uint8)
    sk_col[..., 1] = np.clip(154 + sval * 9, 0, 255).astype(np.uint8)
    sk_col[..., 2] = np.clip(122 + sval * 8, 0, 255).astype(np.uint8)
    sk_col[..., 3] = 255
    img_sk = _save_png_from_rgba(os.path.join(TEX_CACHE, "skin_col.png"), sk_col)

    return {"jacket": (img_j, img_j_nrm), "denim": (img_d, img_d_nrm), "skin": img_sk}


def make_textured_mat(name, img_col, img_nrm=None, roughness=0.78, metallic=0.02, repeat=4.0, normal_strength=0.28):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic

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


def make_solid_mat(name, rgba, roughness=0.45, metallic=0.04, clearcoat=0.0, alpha=1.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = clearcoat
    if alpha < 0.99:
        bsdf.inputs["Alpha"].default_value = alpha
        mat.blend_method = "BLEND"
    return mat


# ---------------------------------------------------------------------------
# 2. Geometry Utilities
# ---------------------------------------------------------------------------
def link_only_to(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def assign_cubic_uvs(obj, scale=2.5):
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


def build_loft_tube(name, pts, radii_x, radii_y=None, segs=22, close_caps=True, col=None, mat=None):
    if radii_y is None:
        radii_y = radii_x
    bm = bmesh.new()
    rings = []
    n_pts = len(pts)
    prev_up = Vector((0.0, 0.0, 1.0))

    for i, p in enumerate(pts):
        if i == 0:
            tan = (pts[1] - pts[0]).normalized()
        elif i == n_pts - 1:
            tan = (pts[-1] - pts[-2]).normalized()
        else:
            tan = (pts[i + 1] - pts[i - 1]).normalized()
        if tan.length < 1e-6:
            tan = Vector((0.0, 0.0, -1.0))
        ref = Vector((1.0, 0.0, 0.0)) if abs(tan.dot(prev_up)) > 0.94 else prev_up
        side = tan.cross(ref).normalized()
        up = side.cross(tan).normalized()
        prev_up = up

        rx, ry = radii_x[i], radii_y[i]
        ring = []
        for j in range(segs):
            ang = 2.0 * math.pi * j / segs
            v = p + side * (math.cos(ang) * rx) + up * (math.sin(ang) * ry)
            ring.append(bm.verts.new(v))
        rings.append(ring)

    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(segs):
            jn = (j + 1) % segs
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))

    if close_caps and len(rings) >= 2:
        c0 = bm.verts.new(pts[0])
        c1 = bm.verts.new(pts[-1])
        for j in range(segs):
            jn = (j + 1) % segs
            bm.faces.new((c0, rings[0][jn], rings[0][j]))
            bm.faces.new((c1, rings[-1][j], rings[-1][jn]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    assign_cubic_uvs(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.shade_smooth()
    obj.select_set(False)
    if mat is not None:
        obj.data.materials.append(mat)
    return obj


def fuse_and_smooth(parts, new_name, mat, voxel_size=0.0045, smooth_iters=5, col=None):
    bpy.ops.object.select_all(action="DESELECT")
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    if len(parts) > 1:
        bpy.ops.object.join()
    obj = bpy.context.active_object
    obj.name = new_name
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    rm = obj.modifiers.new("VoxelFuse", type="REMESH")
    rm.mode = "VOXEL"
    rm.voxel_size = voxel_size
    rm.use_smooth_shade = True
    bpy.ops.object.modifier_apply(modifier=rm.name)

    sm = obj.modifiers.new("Smooth", type="SMOOTH")
    sm.factor = 0.5
    sm.iterations = smooth_iters
    bpy.ops.object.modifier_apply(modifier=sm.name)

    bpy.ops.object.shade_smooth()
    assign_cubic_uvs(obj, scale=2.5)
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    if col is not None:
        link_only_to(obj, col)
    obj.select_set(False)
    return obj


def add_bevel_box(name, center, size_xyz, bevel_w, mat, col, parent=None, rot_euler=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.0))
    o = bpy.context.active_object
    o.name = name
    o.scale = size_xyz
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bev = o.modifiers.new("Bev", type="BEVEL")
    bev.width = bevel_w
    bev.segments = 2
    bpy.ops.object.modifier_apply(modifier=bev.name)
    bpy.ops.object.shade_smooth()
    assign_cubic_uvs(o, scale=3.0)
    o.data.materials.append(mat)
    link_only_to(o, col)
    o.location = center
    if rot_euler is not None:
        o.rotation_euler = rot_euler
    if parent is not None:
        o.parent = parent
    return o


def join_meshes(parts, name, col, mat=None):
    bpy.ops.object.select_all(action="DESELECT")
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    if len(parts) > 1:
        bpy.ops.object.join()
    obj = bpy.context.active_object
    obj.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.shade_smooth()
    if mat is not None:
        obj.data.materials.clear()
        obj.data.materials.append(mat)
    link_only_to(obj, col)
    obj.select_set(False)
    return obj


# ---------------------------------------------------------------------------
# 3. Sculpted Head, Facial Features, Closed-Brow Helmet & Ponytail
# ---------------------------------------------------------------------------
def build_anatomical_head_and_helmet(mats, col, head_origin):
    hx = head_origin.x  # 0.006

    # Slender neck tucked smoothly beneath clean defined jawline & chin!
    z_rings = [
        (1.365, 0.036, 0.036, -0.004),  # lower neck seamlessly entering collar
        (1.402, 0.036, 0.036, -0.005),  # mid neck
        (1.428, 0.039, 0.038, -0.002),  # upper throat (tucked back behind chin!)
        (1.448, 0.068, 0.056,  0.014),  # clean tapered chin & mandible
        (1.468, 0.077, 0.063,  0.015),  # lower jaw
        (1.488, 0.082, 0.068,  0.013),  # mouth
        (1.510, 0.085, 0.072,  0.010),  # cheeks / nose base
        (1.533, 0.087, 0.073,  0.008),  # cheekbones / eyes
        (1.560, 0.087, 0.074,  0.006),  # brow / temples
        (1.590, 0.082, 0.070,  0.001),  # forehead
        (1.615, 0.066, 0.058, -0.004),  # upper cranium
        (1.628, 0.036, 0.032, -0.006),  # crown
    ]

    def interp_ring(z_q):
        if z_q <= z_rings[0][0]:
            return z_rings[0][1:]
        if z_q >= z_rings[-1][0]:
            return z_rings[-1][1:]
        for k in range(len(z_rings) - 1):
            z0, rx0, ry0, cx0 = z_rings[k]
            z1, rx1, ry1, cx1 = z_rings[k + 1]
            if z0 <= z_q <= z1:
                t = (z_q - z0) / (z1 - z0)
                return (
                    rx0 + (rx1 - rx0) * t,
                    ry0 + (ry1 - ry0) * t,
                    cx0 + (cx1 - cx0) * t,
                )
        return z_rings[6][1:]

    def eval_head_pt(ang, rz, rx, ry, cx):
        ca, sa = math.cos(ang), math.sin(ang)
        x = hx + cx + ca * rx
        y = sa * ry
        z = rz

        if 1.442 <= rz <= 1.474 and ca > 0.2:
            ct = max(0.0, 1.0 - abs(rz - 1.454) / 0.022)
            y *= 1.0 - 0.18 * ct * (1.0 - abs(ca - 0.5) * 0.4)
            if abs(ang) < 0.38:
                x += 0.009 * ct * math.cos(ang * math.pi / 0.76)

        if 1.516 <= rz <= 1.546 and ca > 0.40:
            for eye_y in (-0.029, 0.029):
                d_eye = math.sqrt((y - eye_y) ** 2 / (0.015 ** 2) + (z - 1.531) ** 2 / (0.010 ** 2))
                if d_eye < 1.15:
                    x -= 0.0075 * math.cos(d_eye * math.pi * 0.42)

        # Prominent 3D Sculpted Nose Bridge & Delicate Tip
        if 1.495 <= rz <= 1.544 and abs(y) < 0.013 and ca > 0.72:
            ny = abs(y) / 0.013
            wy = max(0.0, 1.0 - ny * ny) ** 1.35
            if rz >= 1.505:
                nz = (1.544 - rz) / 0.039
                x += (0.006 + 0.021 * (nz ** 0.80)) * wy
            else:
                nz = (rz - 1.495) / 0.010
                x += (0.024 * max(0.0, nz)) * wy

        return Vector((x, y, z))

    segs = 48
    bm = bmesh.new()
    rings = []
    for rz, rx, ry, cx in z_rings:
        ring = []
        for j in range(segs):
            ang = 2.0 * math.pi * j / segs - math.pi
            ring.append(bm.verts.new(eval_head_pt(ang, rz, rx, ry, cx)))
        rings.append(ring)

    for i in range(len(rings) - 1):
        for j in range(segs):
            jn = (j + 1) % segs
            bm.faces.new((rings[i][j], rings[i][jn], rings[i + 1][jn], rings[i + 1][j]))
    c_bot = bm.verts.new((hx - 0.004, 0.0, z_rings[0][0]))
    c_top = bm.verts.new((hx - 0.006, 0.0, 1.633))
    for j in range(segs):
        jn = (j + 1) % segs
        bm.faces.new((c_bot, rings[0][jn], rings[0][j]))
        bm.faces.new((c_top, rings[-1][j], rings[-1][jn]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m_head = bpy.data.meshes.new("Rider_HeadMesh")
    bm.to_mesh(m_head)
    bm.free()
    head_obj = bpy.data.objects.new("Rider_HeadMesh", m_head)
    col.objects.link(head_obj)
    assign_cubic_uvs(head_obj, scale=4.0)
    head_obj.data.materials.append(mats["skin"])
    bpy.context.view_layer.objects.active = head_obj
    head_obj.select_set(True)
    bpy.ops.object.shade_smooth()
    head_obj.select_set(False)

    ear_parts = []
    for sk, sy in [("L", 1.0), ("R", -1.0)]:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=0.015, location=(hx - 0.002, sy * 0.072, 1.520))
        e = bpy.context.active_object
        e.scale = (0.65, 0.34, 1.25)
        e.rotation_euler = (0.0, 0.0, sy * 0.16)
        bpy.ops.object.transform_apply(scale=True, rotation=True)
        bpy.ops.object.shade_smooth()
        ear_parts.append(e)
    head_final = join_meshes([head_obj] + ear_parts, "Rider_Head", col, mats["skin"])

    # ---- B. Glossy 3D Eyes, Eyelids, Brows & Lips ----
    eye_sclera_parts, eye_iris_parts, dark_detail_parts = [], [], []

    def head_surface_pt(ang, z_q):
        rx, ry, cx = interp_ring(z_q)
        return eval_head_pt(ang, z_q, rx, ry, cx)

    for sk, sy in [("L", 1.0), ("R", -1.0)]:
        p_eye = head_surface_pt(sy * 0.40, 1.531)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=18, ring_count=12, radius=0.0092, location=(p_eye.x - 0.001, p_eye.y, p_eye.z))
        sc = bpy.context.active_object
        sc.scale = (0.72, 1.02, 0.88)
        bpy.ops.object.transform_apply(scale=True)
        eye_sclera_parts.append(sc)

        bpy.ops.mesh.primitive_uv_sphere_add(segments=18, ring_count=10, radius=0.0054, location=(p_eye.x + 0.0040, p_eye.y, p_eye.z))
        ir = bpy.context.active_object
        ir.scale = (0.58, 0.96, 1.00)
        bpy.ops.object.transform_apply(scale=True)
        eye_iris_parts.append(ir)

        dark_detail_parts.append(build_loft_tube(
            f"Lid_{sk}",
            [
                Vector((p_eye.x - 0.002, p_eye.y - sy * 0.010, p_eye.z + 0.001)),
                Vector((p_eye.x + 0.004, p_eye.y - sy * 0.003, p_eye.z + 0.0060)),
                Vector((p_eye.x + 0.004, p_eye.y + sy * 0.004, p_eye.z + 0.0058)),
                Vector((p_eye.x - 0.002, p_eye.y + sy * 0.010, p_eye.z + 0.0005)),
            ],
            [0.0013, 0.0022, 0.0022, 0.0012],
            segs=10,
            col=col,
        ))
        dark_detail_parts.append(build_loft_tube(
            f"Brow_{sk}",
            [
                head_surface_pt(sy * 0.20, 1.549) + Vector((0.002, 0, 0)),
                head_surface_pt(sy * 0.40, 1.554) + Vector((0.0025, 0, 0)),
                head_surface_pt(sy * 0.62, 1.549) + Vector((0.002, 0, 0)),
            ],
            [0.0018, 0.0020, 0.0012],
            segs=10,
            col=col,
        ))

    upper_lip = build_loft_tube(
        "Lip_Upper",
        [
            head_surface_pt(-0.24, 1.481) + Vector((0.001, 0, 0)),
            head_surface_pt(-0.09, 1.4835) + Vector((0.0018, 0, 0)),
            head_surface_pt( 0.00, 1.4825) + Vector((0.0018, 0, 0)),
            head_surface_pt( 0.09, 1.4835) + Vector((0.0018, 0, 0)),
            head_surface_pt( 0.24, 1.481) + Vector((0.001, 0, 0)),
        ],
        [0.0013, 0.0023, 0.0021, 0.0023, 0.0013],
        segs=10,
        col=col,
    )
    lower_lip = build_loft_tube(
        "Lip_Lower",
        [
            head_surface_pt(-0.21, 1.480) + Vector((0.0008, 0, 0)),
            head_surface_pt(-0.08, 1.4775) + Vector((0.0018, 0, 0)),
            head_surface_pt( 0.00, 1.477) + Vector((0.0020, 0, 0)),
            head_surface_pt( 0.08, 1.4775) + Vector((0.0018, 0, 0)),
            head_surface_pt( 0.21, 1.480) + Vector((0.0008, 0, 0)),
        ],
        [0.0012, 0.0025, 0.0027, 0.0025, 0.0012],
        segs=10,
        col=col,
    )

    sclera_obj = join_meshes(eye_sclera_parts, "Rider_EyesSclera", col, mats["eye_white"])
    iris_obj = join_meshes(eye_iris_parts, "Rider_EyesIris", col, mats["eye_dark"])
    brows_obj = join_meshes(dark_detail_parts, "Rider_BrowsLashes", col, mats["hair"])
    lips_obj = join_meshes([upper_lip, lower_lip], "Rider_Lips", col, mats["lips"])

    # ---- C. Closed-Forehead Open-Face Helmet (2 clean seamless pieces: Closed Crown Dome + Face-Cutout Skirt!) ----
    h_cx, h_cz = hx - 0.004, 1.542
    r_x, r_y, r_z = 0.105, 0.094, 0.106
    thickness = 0.012

    # 1. Closed Top Dome (phi = 17 deg .. 88 deg, full 360 around -> ZERO forehead notch!)
    bm_d = bmesh.new()
    du, dv = 36, 9
    d_out, d_in = [], []
    for iv in range(dv):
        phi = math.radians(17.0 + (88.0 - 17.0) * (iv / (dv - 1)))
        cp, sp = math.cos(phi), math.sin(phi)
        ro, ri = [], []
        for iu in range(du):
            th = 2.0 * math.pi * iu / du
            nx, ny, nz = math.cos(th) * cp, math.sin(th) * cp, sp
            p_o = Vector((h_cx + nx * r_x, ny * r_y, h_cz + nz * r_z))
            ro.append(bm_d.verts.new(p_o))
            ri.append(bm_d.verts.new(p_o - Vector((nx, ny, nz)) * thickness))
        d_out.append(ro)
        d_in.append(ri)
    for iv in range(dv - 1):
        for iu in range(du):
            iun = (iu + 1) % du
            bm_d.faces.new((d_out[iv][iu], d_out[iv][iun], d_out[iv + 1][iun], d_out[iv + 1][iu]))
            bm_d.faces.new((d_in[iv][iu], d_in[iv + 1][iu], d_in[iv + 1][iun], d_in[iv][iun]))
    for iu in range(du):
        iun = (iu + 1) % du
        bm_d.faces.new((d_out[0][iu], d_in[0][iu], d_in[0][iun], d_out[0][iun]))
    top_o = bm_d.verts.new((h_cx, 0.0, h_cz + r_z))
    top_i = bm_d.verts.new((h_cx, 0.0, h_cz + r_z - thickness))
    for iu in range(du):
        iun = (iu + 1) % du
        bm_d.faces.new((d_out[-1][iu], top_o, d_out[-1][iun]))
        bm_d.faces.new((d_in[-1][iu], d_in[-1][iun], top_i))
    bmesh.ops.recalc_face_normals(bm_d, faces=bm_d.faces)
    m_dome = bpy.data.meshes.new("Helm_Dome")
    bm_d.to_mesh(m_dome)
    bm_d.free()
    o_dome = bpy.data.objects.new("Helm_Dome", m_dome)
    col.objects.link(o_dome)

    # 2. Cheek & Back Skirt (`phi = -26 deg .. +20 deg`, `th = 56 .. 304 deg` cleanly lapping into Dome!)
    bm_s = bmesh.new()
    su, sv = 28, 8
    s_out, s_in = [], []
    for iv in range(sv):
        t_v = iv / (sv - 1)
        phi = math.radians(-26.0 + 46.0 * t_v)
        cp, sp = math.cos(phi), math.sin(phi)
        ro, ri = [], []
        for iu in range(su):
            th = math.radians(56.0 + (304.0 - 56.0) * (iu / (su - 1)))
            flare = 0.008 * max(0.0, math.sin(max(0.0, 1.0 - t_v) * math.pi * 0.5)) * abs(math.sin(th))
            nx, ny, nz = math.cos(th) * cp, math.sin(th) * cp, sp
            p_o = Vector((h_cx + nx * (r_x + flare * 0.3), ny * (r_y + flare * 0.4), h_cz + nz * r_z))
            if nx < -0.55 and nz < -0.10:
                p_o.z += 0.022 * (-nx - 0.55)
            ro.append(bm_s.verts.new(p_o))
            ri.append(bm_s.verts.new(p_o - Vector((nx, ny, nz)) * thickness))
        s_out.append(ro)
        s_in.append(ri)
    for iv in range(sv - 1):
        for iu in range(su - 1):
            bm_s.faces.new((s_out[iv][iu], s_out[iv][iu + 1], s_out[iv + 1][iu + 1], s_out[iv + 1][iu]))
            bm_s.faces.new((s_in[iv][iu], s_in[iv + 1][iu], s_in[iv + 1][iu + 1], s_in[iv][iu + 1]))
    for iu in range(su - 1):
        bm_s.faces.new((s_out[0][iu], s_in[0][iu], s_in[0][iu + 1], s_out[0][iu + 1]))
    for iv in range(sv - 1):
        bm_s.faces.new((s_out[iv][0], s_out[iv + 1][0], s_in[iv + 1][0], s_in[iv][0]))
        bm_s.faces.new((s_out[iv][-1], s_in[iv][-1], s_in[iv + 1][-1], s_out[iv + 1][-1]))
    bmesh.ops.recalc_face_normals(bm_s, faces=bm_s.faces)
    m_skirt = bpy.data.meshes.new("Helm_Skirt")
    bm_s.to_mesh(m_skirt)
    bm_s.free()
    o_skirt = bpy.data.objects.new("Helm_Skirt", m_skirt)
    col.objects.link(o_skirt)

    helm_shell = join_meshes([o_dome, o_skirt], "Rider_HelmetShell", col, mats["helmet_shell"])
    assign_cubic_uvs(helm_shell, scale=2.0)

    stripe_pts = [
        Vector((h_cx - math.cos(math.radians(-115 + i * (230 / 16.0))) * 0.106, math.sin(math.radians(-115 + i * (230 / 16.0))) * 0.095, 1.552))
        for i in range(17)
    ]
    helm_stripe = build_loft_tube("Rider_HelmetStripe", stripe_pts, [0.0045] * 17, [0.0095] * 17, segs=10, col=col, mat=mats["helmet_indigo"])

    pivot_parts = []
    for sk, sy in [("L", 1.0), ("R", -1.0)]:
        bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.013, depth=0.008, location=(h_cx + 0.024, sy * 0.095, 1.568))
        pv = bpy.context.active_object
        pv.rotation_euler = (math.pi / 2.0, 0.0, 0.0)
        bpy.ops.object.transform_apply(rotation=True)
        pivot_parts.append(pv)
    pivots_obj = join_meshes(pivot_parts, "Rider_HelmetPivots", col, mats["chrome"])

    chin_strap = build_loft_tube(
        "Rider_HelmetStrap",
        [
            Vector((h_cx + 0.012,  0.066, 1.495)),
            Vector((h_cx + 0.018,  0.044, 1.444)),
            Vector((h_cx + 0.022,  0.000, 1.431)),
            Vector((h_cx + 0.018, -0.044, 1.444)),
            Vector((h_cx + 0.012, -0.066, 1.495)),
        ],
        [0.0028] * 5,
        [0.0075] * 5,
        segs=10,
        col=col,
        mat=mats["helmet_trim"],
    )

    bm_v = bmesh.new()
    v_u, v_v = 22, 5
    v_grid = []
    for iv in range(v_v):
        tz = iv / (v_v - 1)
        z_v = 1.568 + tz * 0.042
        x_shift = -0.022 * tz
        row = []
        for iu in range(v_u):
            th = math.radians(-78 + (iu / (v_u - 1)) * 156)
            row.append(bm_v.verts.new((h_cx + math.cos(th) * (0.111 - tz * 0.008) + x_shift, math.sin(th) * (0.099 - tz * 0.005), z_v)))
        v_grid.append(row)
    for iv in range(v_v - 1):
        for iu in range(v_u - 1):
            bm_v.faces.new((v_grid[iv][iu], v_grid[iv][iu + 1], v_grid[iv + 1][iu + 1], v_grid[iv + 1][iu]))
    bmesh.ops.recalc_face_normals(bm_v, faces=bm_v.faces)
    m_vis = bpy.data.meshes.new("Rider_HelmetVisor")
    bm_v.to_mesh(m_vis)
    bm_v.free()
    visor_obj = bpy.data.objects.new("Rider_HelmetVisor", m_vis)
    col.objects.link(visor_obj)
    visor_obj.data.materials.append(mats["visor"])
    bpy.context.view_layer.objects.active = visor_obj
    visor_obj.select_set(True)
    bpy.ops.object.shade_smooth()
    visor_obj.select_set(False)

    # ---- D. Flowing Dark Espresso Temple Hair + Ponytail ----
    hair_parts = []
    for sk, sy in [("L", 1.0), ("R", -1.0)]:
        hair_parts.append(build_loft_tube(
            f"Hair_Temple_{sk}",
            [
                Vector((hx + 0.056, sy * 0.050, 1.576)),
                Vector((hx + 0.058, sy * 0.064, 1.545)),
                Vector((hx + 0.042, sy * 0.068, 1.505)),
                Vector((hx + 0.024, sy * 0.062, 1.468)),
            ],
            [0.015, 0.016, 0.014, 0.009],
            [0.011, 0.012, 0.011, 0.008],
            segs=12,
            col=col,
        ))
    hair_parts.append(build_loft_tube(
        "Hair_Bangs",
        [
            Vector((hx + 0.072, -0.052, 1.572)),
            Vector((hx + 0.088, -0.018, 1.575)),
            Vector((hx + 0.090,  0.000, 1.574)),
            Vector((hx + 0.088,  0.018, 1.575)),
            Vector((hx + 0.072,  0.052, 1.572)),
        ],
        [0.008, 0.012, 0.010, 0.012, 0.008],
        segs=12,
        col=col,
    ))
    for dy, dz, lm in [(0.0, 0.0, 1.0), (0.016, -0.005, 0.88), (-0.016, -0.005, 0.88)]:
        hair_parts.append(build_loft_tube(
            f"Hair_Tail_{int(dy*100)}",
            [
                Vector((h_cx - 0.086, dy * 0.4, 1.482 + dz)),
                Vector((h_cx - 0.128, dy * 0.9, 1.438 + dz)),
                Vector((h_cx - 0.140, dy * 1.1, 1.368 + dz * lm)),
                Vector((h_cx - 0.130, dy * 0.9, 1.298 + dz * lm)),
                Vector((h_cx - 0.118, dy * 0.4, 1.250 + dz * lm)),
            ],
            [0.022, 0.030, 0.026, 0.018, 0.008],
            [0.024, 0.032, 0.026, 0.018, 0.008],
            segs=14,
            col=col,
        ))
    hair_obj = join_meshes(hair_parts, "Rider_Hair", col, mats["hair"])

    bpy.ops.mesh.primitive_torus_add(major_radius=0.025, minor_radius=0.008, location=(h_cx - 0.092, 0.0, 1.474))
    scrunchy = bpy.context.active_object
    scrunchy.name = "Rider_HairTie"
    scrunchy.rotation_euler = (0.0, math.radians(65.0), 0.0)
    bpy.ops.object.transform_apply(rotation=True)
    bpy.ops.object.shade_smooth()
    scrunchy.data.materials.append(mats["helmet_indigo"])
    link_only_to(scrunchy, col)

    return [
        (head_final, "Head"),
        (sclera_obj, "Head"),
        (iris_obj, "Head"),
        (brows_obj, "Head"),
        (lips_obj, "Head"),
        (helm_shell, "Head"),
        (helm_stripe, "Head"),
        (pivots_obj, "Head"),
        (chin_strap, "Head"),
        (visor_obj, "Head"),
        (hair_obj, "Head"),
        (scrunchy, "Head"),
    ]


# ---------------------------------------------------------------------------
# 4. Crisp Paneled Sneaker & Articulated Collinear Hand (`+side_sign * a_ang`!)
# ---------------------------------------------------------------------------
def build_sneaker_joined(name, ankle_pos, mats, col):
    parts = [
        build_loft_tube(
            f"{name}_Upper",
            [
                ankle_pos + Vector((-0.056, 0.0, -0.044)),
                ankle_pos + Vector((-0.018, 0.0, -0.040)),
                ankle_pos + Vector(( 0.032, 0.0, -0.044)),
                ankle_pos + Vector(( 0.092, 0.0, -0.052)),
                ankle_pos + Vector(( 0.145, 0.0, -0.058)),
                ankle_pos + Vector(( 0.172, 0.0, -0.065)),
            ],
            [0.033, 0.040, 0.041, 0.042, 0.037, 0.017],
            [0.030, 0.031, 0.028, 0.022, 0.016, 0.008],
            segs=22,
            col=col,
            mat=mats["sneaker_white"],
        ),
        build_loft_tube(
            f"{name}_Collar",
            [ankle_pos + Vector((-0.016, 0, -0.045)), ankle_pos + Vector((-0.006, 0, -0.022)), ankle_pos + Vector((0, 0, -0.003))],
            [0.040, 0.037, 0.035],
            [0.038, 0.035, 0.033],
            segs=20,
            col=col,
            mat=mats["sneaker_white"],
        ),
        build_loft_tube(
            f"{name}_Sole",
            [
                ankle_pos + Vector((-0.060, 0.0, -0.072)),
                ankle_pos + Vector(( 0.000, 0.0, -0.073)),
                ankle_pos + Vector(( 0.085, 0.0, -0.073)),
                ankle_pos + Vector(( 0.155, 0.0, -0.073)),
                ankle_pos + Vector(( 0.178, 0.0, -0.070)),
            ],
            [0.036, 0.043, 0.044, 0.039, 0.018],
            [0.011, 0.011, 0.011, 0.011, 0.009],
            segs=22,
            col=col,
            mat=mats["sneaker_sole"],
        ),
        build_loft_tube(
            f"{name}_Heel",
            [ankle_pos + Vector((-0.056, 0, -0.056)), ankle_pos + Vector((-0.052, 0, -0.036)), ankle_pos + Vector((-0.042, 0, -0.020))],
            [0.035, 0.036, 0.034],
            [0.011, 0.011, 0.009],
            segs=16,
            col=col,
            mat=mats["accent_orange"],
        ),
        build_loft_tube(
            f"{name}_Sock",
            [ankle_pos + Vector((0, 0, -0.020)), ankle_pos + Vector((0, 0, 0.032))],
            [0.029, 0.030],
            [0.029, 0.030],
            segs=16,
            col=col,
            mat=mats["sock_dark"],
        ),
    ]
    return join_meshes(parts, name, col)


def build_slender_articulated_hand(name, side_sign, wrist_world, a_pose_rad, mat_skin, col):
    """
    Build slender anatomical female hand in wrist-local space then rotate `+side_sign * a_pose_rad`
    so the hand runs strictly COLLINEAR with `Elbow -> Wrist -> Knuckle` in A-pose!
    In wrist-local coords:
      - Local -Z = distally down forearm -> MCP knuckles -> fingertips
      - Local +X = radial / Thumb side (anterior in A-pose)
      - Local -side_sign * Y = PALM facing side (medially inward toward thigh/body!)
    """
    palm_parts = [
        build_loft_tube(
            f"{name}_Palm",
            [Vector((0.0, 0.0, 0.008)), Vector((0.002, 0.0, -0.018)), Vector((0.002, 0.0, -0.044)), Vector((0.001, 0.0, -0.068))],
            [0.018, 0.024, 0.026, 0.024],
            [0.010, 0.010, 0.009, 0.008],
            segs=18,
            col=col,
            mat=mat_skin,
        ),
        build_loft_tube(
            f"{name}_Thumb",
            [
                Vector((0.013, -side_sign * 0.004, -0.018)),
                Vector((0.024, -side_sign * 0.010, -0.036)),
                Vector((0.028, -side_sign * 0.015, -0.054)),
                Vector((0.024, -side_sign * 0.017, -0.066)),
            ],
            [0.0072, 0.0065, 0.0056, 0.0046],
            segs=12,
            col=col,
            mat=mat_skin,
        ),
        build_loft_tube(
            f"{name}_WristSkin",
            [Vector((0, 0, 0.032)), Vector((0, 0, 0.000))],
            [0.019, 0.017],
            [0.016, 0.014],
            segs=16,
            col=col,
            mat=mat_skin,
        ),
    ]
    palm_obj = join_meshes(palm_parts, f"{name}_PalmGroup", col, mat_skin)

    finger_parts = []
    specs = [
        ( 0.018, 0.060, 0.0060, 0.016),
        ( 0.006, 0.066, 0.0062, 0.019),
        (-0.006, 0.061, 0.0058, 0.021),
        (-0.018, 0.049, 0.0050, 0.023),
    ]
    for fi, (fx, flen, frad, curl_in) in enumerate(specs):
        pts = [
            Vector((fx, 0.0, -0.065)),
            Vector((fx, -side_sign * curl_in * 0.25, -0.065 - flen * 0.36)),
            Vector((fx, -side_sign * curl_in * 0.65, -0.065 - flen * 0.72)),
            Vector((fx, -side_sign * curl_in,        -0.065 - flen * 0.96)),
        ]
        finger_parts.append(build_loft_tube(f"{name}_F{fi}", pts, [frad, frad * 0.92, frad * 0.84, frad * 0.66], segs=10, col=col, mat=mat_skin))
    fingers_obj = join_meshes(finger_parts, f"{name}_FingersGroup", col, mat_skin)

    # CRITICAL FIX: `+side_sign * a_pose_rad` aligns `(0, 0, -1)` cleanly with `(0, +side_sign*sin(a), -cos(a))`!
    mat_hand_a = Matrix.Translation(wrist_world) @ Matrix.Rotation(+side_sign * a_pose_rad, 4, "X")
    for obj in (palm_obj, fingers_obj):
        obj.matrix_world = mat_hand_a
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    grip_pocket_world = mat_hand_a @ Vector((0.002, -side_sign * 0.022, -0.084))
    palm_normal_world = (mat_hand_a.to_3x3() @ Vector((0.0, -side_sign * 1.0, 0.0))).normalized()
    bar_axis_world = (mat_hand_a.to_3x3() @ Vector((1.0, 0.0, 0.0))).normalized()
    curl_axis_world = (mat_hand_a.to_3x3() @ Vector((-side_sign * 1.0, 0.0, 0.0))).normalized()

    return palm_obj, fingers_obj, grip_pocket_world, palm_normal_world, bar_axis_world, curl_axis_world


# ---------------------------------------------------------------------------
# 5. Full Rigged Commuter Builder (`ep24_rider.glb`)
# ---------------------------------------------------------------------------
def build_ep24_rider(mats, col):
    a_ang = math.radians(44.0)
    ca, sa = math.cos(a_ang), math.sin(a_ang)
    sh_y, sh_z = 0.148, 1.300  # Sloped organic female shoulders!
    u_len, f_len = 0.295, 0.275
    el_y = sh_y + u_len * sa
    el_z = sh_z - u_len * ca
    wr_y = el_y + f_len * sa
    wr_z = el_z - f_len * ca
    kn_y = wr_y + 0.068 * sa
    kn_z = wr_z - 0.068 * ca
    ft_y = kn_y + 0.066 * sa
    ft_z = kn_z - 0.066 * ca

    J = {
        "Pelvis":     Vector((0.000,  0.000, 0.905)),
        "Spine":      Vector((0.000,  0.000, 0.985)),
        "Chest":      Vector((0.000,  0.000, 1.155)),
        "Neck":       Vector((0.000,  0.000, 1.375)),
        "Head":       Vector((0.006,  0.000, 1.455)),
        "Shoulder_L": Vector((0.000,  sh_y,  sh_z)),
        "Elbow_L":    Vector((0.000,  el_y,  el_z)),
        "Wrist_L":    Vector((0.000,  wr_y,  wr_z)),
        "Knuckle_L":  Vector((0.000,  kn_y,  kn_z)),
        "FingerTip_L":Vector((0.000,  ft_y,  ft_z)),
        "Shoulder_R": Vector((0.000, -sh_y,  sh_z)),
        "Elbow_R":    Vector((0.000, -el_y,  el_z)),
        "Wrist_R":    Vector((0.000, -wr_y,  wr_z)),
        "Knuckle_R":  Vector((0.000, -kn_y,  kn_z)),
        "FingerTip_R":Vector((0.000, -ft_y,  ft_z)),
        "Hip_L":      Vector((0.000,  0.088, 0.885)),
        "Knee_L":     Vector((0.000,  0.090, 0.475)),
        "Ankle_L":    Vector((0.000,  0.090, 0.084)),
        "Toe_L":      Vector((0.130,  0.090, 0.000)),
        "Hip_R":      Vector((0.000, -0.088, 0.885)),
        "Knee_R":     Vector((0.000, -0.090, 0.475)),
        "Ankle_R":    Vector((0.000, -0.090, 0.084)),
        "Toe_R":      Vector((0.130, -0.090, 0.000)),
    }

    # ---- A. Seamless Fused Indigo Denim Jeans (NO dangling crotch block in deep squat!) ----
    pelvis_raw = build_loft_tube(
        "Raw_Jeans_Pelvis",
        [Vector((0, 0, 0.855)), Vector((0, 0, 0.905)), Vector((0, 0, 0.955))],
        [0.122, 0.126, 0.114],
        [0.068, 0.072, 0.064],
        segs=24,
        col=col,
    )
    jeans_parts = [pelvis_raw]
    cuff_parts = []
    for sk, sy in [("L", 1.0), ("R", -1.0)]:
        jeans_parts.append(build_loft_tube(
            f"Raw_Leg_{sk}",
            [
                Vector((0.000, sy * 0.068, 0.895)),
                Vector((-0.002, sy * 0.086, 0.785)),
                Vector((0.002, sy * 0.089, 0.625)),
                Vector((0.004, sy * 0.090, 0.475)),
                Vector((-0.002, sy * 0.090, 0.310)),
                Vector((0.000, sy * 0.090, 0.130)),
            ],
            [0.064, 0.066, 0.061, 0.053, 0.055, 0.046],
            [0.064, 0.065, 0.060, 0.052, 0.054, 0.045],
            segs=22,
            col=col,
        ))
        cuff_parts.append(build_loft_tube(
            f"Jeans_Cuff_{sk}",
            [Vector((0.0, sy * 0.090, 0.136)), Vector((0.0, sy * 0.090, 0.112))],
            [0.050, 0.050],
            [0.049, 0.049],
            segs=24,
            col=col,
            mat=mats["denim_cuff"],
        ))
    jeans_obj = fuse_and_smooth(jeans_parts, "Rider_Jeans", mats["denim"], voxel_size=0.0062, smooth_iters=5, col=col)
    cuffs_obj = join_meshes(cuff_parts, "Rider_JeansCuffs", col, mats["denim_cuff"])

    # ---- B. Sloped Organic Commuter Jacket + Flush Trim ----
    bm_t = bmesh.new()
    segs_t = 34
    torso_stations = [
        (0.835, 0.104, 0.154, 0.002),
        (0.915, 0.098, 0.146, 0.003),
        (1.015, 0.090, 0.128, 0.004),
        (1.115, 0.102, 0.138, 0.008),
        (1.205, 0.108, 0.150, 0.012),
        (1.280, 0.088, 0.148, 0.006),
        (1.335, 0.066, 0.098, 0.002),
        (1.375, 0.050, 0.060, 0.000),
    ]

    def front_jacket_x(z_q):
        for k in range(len(torso_stations) - 1):
            z0, rx0, _, cx0 = torso_stations[k]
            z1, rx1, _, cx1 = torso_stations[k + 1]
            if z0 <= z_q <= z1:
                t = (z_q - z0) / (z1 - z0)
                return (cx0 + rx0) * (1.0 - t) + (cx1 + rx1) * t
        return 0.108

    t_rings = []
    for i, (cz, rx, ry, cx) in enumerate(torso_stations):
        ring = []
        for j in range(segs_t):
            ang = 2.0 * math.pi * j / segs_t
            ca_j, sa_j = math.cos(ang), math.sin(ang)
            x = cx + ca_j * rx
            y = sa_j * ry
            if ca_j > 0.25 and 3 <= i <= 5:
                x += 0.014 * (ca_j - 0.25) * (1.0 - abs(i - 4) * 0.45)
            ring.append(bm_t.verts.new((x, y, cz)))
        t_rings.append(ring)
    for i in range(len(t_rings) - 1):
        for j in range(segs_t):
            jn = (j + 1) % segs_t
            bm_t.faces.new((t_rings[i][j], t_rings[i][jn], t_rings[i + 1][jn], t_rings[i + 1][j]))
    ct0 = bm_t.verts.new((0.0, 0.0, torso_stations[0][0]))
    ct1 = bm_t.verts.new((0.0, 0.0, torso_stations[-1][0]))
    for j in range(segs_t):
        jn = (j + 1) % segs_t
        bm_t.faces.new((ct0, t_rings[0][jn], t_rings[0][j]))
        bm_t.faces.new((ct1, t_rings[-1][j], t_rings[-1][jn]))
    bmesh.ops.recalc_face_normals(bm_t, faces=bm_t.faces)
    m_tor = bpy.data.meshes.new("Raw_Torso")
    bm_t.to_mesh(m_tor)
    bm_t.free()
    o_tor = bpy.data.objects.new("Raw_Torso", m_tor)
    col.objects.link(o_tor)

    shell_parts = [o_tor]
    cuff_trim_parts = []
    for sk, sy in [("L", 1.0), ("R", -1.0)]:
        p_sh = J[f"Shoulder_{sk}"]
        p_el = J[f"Elbow_{sk}"]
        p_wr = J[f"Wrist_{sk}"]
        slv = build_loft_tube(
            f"Raw_Sleeve_{sk}",
            [
                Vector((0.002, sy * 0.095, 1.300)),
                p_sh,
                p_sh.lerp(p_el, 0.35),
                p_sh.lerp(p_el, 0.72),
                p_el,
                p_el.lerp(p_wr, 0.50),
                p_el.lerp(p_wr, 0.98),
            ],
            [0.052, 0.045, 0.040, 0.037, 0.034, 0.030, 0.025],
            [0.052, 0.045, 0.040, 0.037, 0.034, 0.030, 0.025],
            segs=22,
            col=col,
        )
        shell_parts.append(slv)

        cuff_trim_parts.append(build_loft_tube(
            f"Jacket_Cuff_{sk}",
            [p_el.lerp(p_wr, 0.90), p_wr + (p_wr - p_el).normalized() * 0.008],
            [0.027, 0.025],
            [0.027, 0.025],
            segs=20,
            col=col,
            mat=mats["jacket_trim"],
        ))

    jacket_shell = fuse_and_smooth(shell_parts, "Rider_JacketShell", mats["jacket"], voxel_size=0.0046, smooth_iters=5, col=col)
    cuff_trim_obj = join_meshes(cuff_trim_parts, "Rider_JacketCuffs", col, mats["jacket_trim"])

    collar_band = build_loft_tube(
        "Rider_JacketCollar",
        [
            Vector((0.054,  0.030, 1.358)),
            Vector((0.032,  0.060, 1.368)),
            Vector((-0.022, 0.055, 1.380)),
            Vector((-0.052, 0.000, 1.385)),
            Vector((-0.022,-0.055, 1.380)),
            Vector((0.032, -0.060, 1.368)),
            Vector((0.054, -0.030, 1.358)),
        ],
        [0.011] * 7,
        [0.016] * 7,
        segs=14,
        col=col,
        mat=mats["jacket_trim"],
    )

    zip_pts = []
    for zi in range(9):
        zq = 0.855 + (1.330 - 0.855) * (zi / 8.0)
        xz = front_jacket_x(zq) + (0.009 if 1.12 <= zq <= 1.28 else 0.005)
        zip_pts.append(Vector((xz, 0.0, zq)))
    zip_track = build_loft_tube("Zip_Track", zip_pts, [0.0038] * 9, [0.0075] * 9, segs=10, col=col, mat=mats["chrome"])
    zip_pull = add_bevel_box("Zip_Pull", (front_jacket_x(1.325) + 0.011, 0.0, 1.315), (0.005, 0.008, 0.020), 0.0015, mats["chrome"], col)
    zipper_obj = join_meshes([zip_track, zip_pull], "Rider_Zipper", col, mats["chrome"])

    # Sleek Flush Pocket Welts (thin stitched horizontal piping, ZERO jutting shelf blocks!)
    pocket_parts = []
    x_chest_fl = front_jacket_x(1.195) + 0.006
    for sk, sy in [("L", 1.0), ("R", -1.0)]:
        pocket_parts.append(build_loft_tube(
            f"Pocket_Welt_{sk}",
            [
                Vector((x_chest_fl - 0.004, sy * 0.042, 1.195)),
                Vector((x_chest_fl + 0.001, sy * 0.064, 1.195)),
                Vector((x_chest_fl - 0.006, sy * 0.086, 1.195)),
            ],
            [0.0028, 0.0030, 0.0028],
            [0.005, 0.005, 0.005],
            segs=8,
            col=col,
            mat=mats["jacket_trim"],
        ))
    pockets_obj = join_meshes(pocket_parts, "Rider_JacketPockets", col, mats["jacket_trim"])

    inner_tee = build_loft_tube(
        "Rider_InnerTee",
        [Vector((0.014, 0.0, 1.250)), Vector((0.015, 0.0, 1.315)), Vector((0.011, 0.0, 1.365))],
        [0.048, 0.046, 0.040],
        [0.046, 0.044, 0.038],
        segs=18,
        col=col,
        mat=mats["white_top"],
    )

    # ---- C. Sculpted Head, Facial Features, Helmet, Visor, Ponytail ----
    head_parts = build_anatomical_head_and_helmet(mats, col, J["Head"])

    # ---- D. Slender Articulated Collinear Hands (`Hand_L/R` + `Fingers_L/R`) ----
    hand_specs = {}
    hand_meshes = []
    for sk, sy in [("L", 1.0), ("R", -1.0)]:
        palm_o, fing_o, pocket_w, palm_n_w, bar_ax_w, curl_ax_w = build_slender_articulated_hand(
            f"Rider_Hand_{sk}", sy, J[f"Wrist_{sk}"], a_ang, mats["skin"], col
        )
        hand_meshes.append((sk, palm_o, fing_o))
        hand_specs[sk] = {
            "wrist": J[f"Wrist_{sk}"],
            "knuckle": J[f"Knuckle_{sk}"],
            "pocket": pocket_w,
            "palm_n": palm_n_w,
            "bar_ax": bar_ax_w,
            "curl_ax": curl_ax_w,
        }

    # ---- E. Crisp Athletic Sneakers ----
    shoe_l = build_sneaker_joined("Rider_Sneaker_L", J["Ankle_L"], mats, col)
    shoe_r = build_sneaker_joined("Rider_Sneaker_R", J["Ankle_R"], mats, col)

    # ---- F. Create Hierarchical 23-Bone Armature (`Rider_Armature`) ----
    arm_data = bpy.data.armatures.new("Rider_Armature_Data")
    arm_obj = bpy.data.objects.new("Rider_Armature", arm_data)
    col.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def add_bone(name, head, tail, parent=None, connect=False):
        b = eb.new(name)
        b.head = head
        b.tail = tail
        b.roll = 0.0
        if parent is not None:
            b.parent = parent
            b.use_connect = connect
        return b

    b_pelvis = add_bone("Pelvis", J["Pelvis"], J["Spine"])
    b_spine = add_bone("Spine", J["Spine"], J["Chest"], b_pelvis, True)
    b_chest = add_bone("Chest", J["Chest"], J["Neck"], b_spine, True)
    b_neck = add_bone("Neck", J["Neck"], J["Head"], b_chest, True)
    add_bone("Head", J["Head"], J["Head"] + Vector((0.0, 0.0, 0.18)), b_neck, True)

    for sk in ("L", "R"):
        b_u = add_bone(f"UpperArm_{sk}", J[f"Shoulder_{sk}"], J[f"Elbow_{sk}"], b_chest, False)
        b_f = add_bone(f"Forearm_{sk}", J[f"Elbow_{sk}"], J[f"Wrist_{sk}"], b_u, True)
        b_h = add_bone(f"Hand_{sk}", J[f"Wrist_{sk}"], J[f"Knuckle_{sk}"], b_f, True)
        add_bone(f"Fingers_{sk}", J[f"Knuckle_{sk}"], J[f"FingerTip_{sk}"], b_h, True)

        b_t = add_bone(f"Thigh_{sk}", J[f"Hip_{sk}"], J[f"Knee_{sk}"], b_pelvis, False)
        b_s = add_bone(f"Shin_{sk}", J[f"Knee_{sk}"], J[f"Ankle_{sk}"], b_t, True)
        add_bone(f"Foot_{sk}", J[f"Ankle_{sk}"], J[f"Toe_{sk}"], b_s, True)

    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.view_layer.update()

    # Exact Three.js bone-local grip axes
    three_grip_cfg = {}
    for sk in ("L", "R"):
        b_h = arm_obj.data.bones[f"Hand_{sk}"]
        b_fg = arm_obj.data.bones[f"Fingers_{sk}"]
        m_h_bl = b_h.matrix_local.to_3x3()
        bx_t = blender_to_three_vec(m_h_bl @ Vector((1, 0, 0))).normalized()
        by_t = blender_to_three_vec(m_h_bl @ Vector((0, 1, 0))).normalized()
        bz_t = blender_to_three_vec(m_h_bl @ Vector((0, 0, 1))).normalized()

        def to_h_local(v_bl):
            vt = blender_to_three_vec(v_bl)
            return [round(vt.dot(bx_t), 5), round(vt.dot(by_t), 5), round(vt.dot(bz_t), 5)]

        sp = hand_specs[sk]
        m_fg_bl = b_fg.matrix_local.to_3x3()
        fx_t = blender_to_three_vec(m_fg_bl @ Vector((1, 0, 0))).normalized()
        fy_t = blender_to_three_vec(m_fg_bl @ Vector((0, 1, 0))).normalized()
        fz_t = blender_to_three_vec(m_fg_bl @ Vector((0, 0, 1))).normalized()
        curl_t = blender_to_three_vec(sp["curl_ax"])
        three_grip_cfg[sk] = {
            "gripOffsetLocal": to_h_local(sp["pocket"] - sp["wrist"]),
            "palmNormalLocal": to_h_local(sp["palm_n"]),
            "barAxisLocal": to_h_local(sp["bar_ax"]),
            "fingerCurlAxisLocal": [round(curl_t.dot(fx_t), 5), round(curl_t.dot(fy_t), 5), round(curl_t.dot(fz_t), 5)],
        }

    # ---- G. Smooth Deterministic Vertex Weighting ----
    def add_vw(obj, gname, idx, w):
        if w <= 1e-4:
            return
        vg = obj.vertex_groups.get(gname) or obj.vertex_groups.new(name=gname)
        vg.add([idx], min(1.0, max(0.0, w)), "ADD")

    def smooth01(t):
        t = min(1.0, max(0.0, t))
        return t * t * (3.0 - 2.0 * t)

    def bind_armature(obj):
        obj.parent = arm_obj
        mod = obj.modifiers.new("Armature", type="ARMATURE")
        mod.object = arm_obj

    # 1. Jeans & Cuffs: Pelvis weight stops strictly ABOVE Z=0.87 so thighs hinge cleanly!
    for m_obj in (jeans_obj, cuffs_obj):
        for v in m_obj.data.vertices:
            vi = v.index
            co = v.co
            sk = "L" if co.y >= 0.0 else "R"
            if co.z >= 0.905:
                add_vw(m_obj, "Pelvis", vi, 1.0)
            elif co.z >= 0.815:
                lat = 0.25 + 0.75 * smooth01(abs(co.y) / 0.065)
                hb = smooth01((0.905 - co.z) / 0.090) * lat
                add_vw(m_obj, "Pelvis", vi, 1.0 - hb)
                add_vw(m_obj, f"Thigh_{sk}", vi, hb)
            elif co.z >= 0.515:
                add_vw(m_obj, f"Thigh_{sk}", vi, 1.0)
            elif co.z >= 0.435:
                kb = smooth01((0.515 - co.z) / 0.080)
                add_vw(m_obj, f"Thigh_{sk}", vi, 1.0 - kb)
                add_vw(m_obj, f"Shin_{sk}", vi, kb)
            else:
                add_vw(m_obj, f"Shin_{sk}", vi, 1.0)
        bind_armature(m_obj)

    for v in jacket_shell.data.vertices:
        vi = v.index
        co = v.co
        ay = abs(co.y)
        sk = "L" if co.y >= 0.0 else "R"
        p_sh = J[f"Shoulder_{sk}"]
        p_el = J[f"Elbow_{sk}"]
        p_wr = J[f"Wrist_{sk}"]
        seg_u = p_el - p_sh
        t_u = max(0.0, min(1.0, (co - p_sh).dot(seg_u) / seg_u.length_squared))
        d_u = (co - (p_sh + seg_u * t_u)).length
        seg_f = p_wr - p_el
        t_f = max(0.0, min(1.0, (co - p_el).dot(seg_f) / seg_f.length_squared))
        d_f = (co - (p_el + seg_f * t_f)).length

        is_arm = (ay > 0.130 and min(d_u, d_f) < 0.080 and co.z < 1.345) or (ay > 0.165)
        if is_arm:
            if t_u < 0.25 and d_u <= d_f:
                sh_b = smooth01((ay - 0.125) / 0.055)
                if sh_b < 0.999:
                    add_vw(jacket_shell, "Chest", vi, 1.0 - sh_b)
                add_vw(jacket_shell, f"UpperArm_{sk}", vi, sh_b)
            elif d_u < d_f and t_u < 0.85:
                add_vw(jacket_shell, f"UpperArm_{sk}", vi, 1.0)
            elif d_u < d_f:
                eb = smooth01((t_u - 0.85) / 0.15) * 0.5
                add_vw(jacket_shell, f"UpperArm_{sk}", vi, 1.0 - eb)
                add_vw(jacket_shell, f"Forearm_{sk}", vi, eb)
            elif t_f < 0.15:
                eb = 0.5 + smooth01(t_f / 0.15) * 0.5
                add_vw(jacket_shell, f"UpperArm_{sk}", vi, 1.0 - eb)
                add_vw(jacket_shell, f"Forearm_{sk}", vi, eb)
            else:
                add_vw(jacket_shell, f"Forearm_{sk}", vi, 1.0)
        else:
            if co.z <= 0.920:
                add_vw(jacket_shell, "Pelvis", vi, 1.0)
            elif co.z < 1.005:
                sp = smooth01((co.z - 0.920) / 0.085)
                add_vw(jacket_shell, "Pelvis", vi, 1.0 - sp)
                add_vw(jacket_shell, "Spine", vi, sp)
            elif co.z < 1.155:
                ch = smooth01((co.z - 1.055) / 0.100)
                add_vw(jacket_shell, "Spine", vi, 1.0 - ch)
                add_vw(jacket_shell, "Chest", vi, ch)
            else:
                add_vw(jacket_shell, "Chest", vi, 1.0)
    bind_armature(jacket_shell)

    for v in cuff_trim_obj.data.vertices:
        sk = "L" if v.co.y >= 0.0 else "R"
        add_vw(cuff_trim_obj, f"Forearm_{sk}", v.index, 1.0)
    bind_armature(cuff_trim_obj)

    for m_obj in (collar_band, pockets_obj, inner_tee, zipper_obj):
        for v in m_obj.data.vertices:
            z = v.co.z
            if z <= 0.920:
                add_vw(m_obj, "Pelvis", v.index, 1.0)
            elif z < 1.005:
                sp = smooth01((z - 0.920) / 0.085)
                add_vw(m_obj, "Pelvis", v.index, 1.0 - sp)
                add_vw(m_obj, "Spine", v.index, sp)
            elif z < 1.155:
                ch = smooth01((z - 1.055) / 0.100)
                add_vw(m_obj, "Spine", v.index, 1.0 - ch)
                add_vw(m_obj, "Chest", v.index, ch)
            else:
                add_vw(m_obj, "Chest", v.index, 1.0)
        bind_armature(m_obj)

    for sk, palm_o, fing_o in hand_meshes:
        p_wr = J[f"Wrist_{sk}"]
        p_kn = J[f"Knuckle_{sk}"]
        h_axis = (p_kn - p_wr).normalized()
        for v in palm_o.data.vertices:
            dist_along = (v.co - p_wr).dot(h_axis)
            wb = smooth01((dist_along + 0.015) / 0.025)
            add_vw(palm_o, f"Forearm_{sk}", v.index, 1.0 - wb)
            add_vw(palm_o, f"Hand_{sk}", v.index, wb)
        bind_armature(palm_o)

        for v in fing_o.data.vertices:
            dist_kn = (v.co - p_kn).dot(h_axis)
            fb = smooth01((dist_kn + 0.004) / 0.010)
            add_vw(fing_o, f"Hand_{sk}", v.index, 1.0 - fb)
            add_vw(fing_o, f"Fingers_{sk}", v.index, fb)
        bind_armature(fing_o)

    # Neck-head vertices below Z=1.41 blend into Chest/Neck; everything upper -> Head!
    head_mesh_obj = head_parts[0][0]
    for v in head_mesh_obj.data.vertices:
        z = v.co.z
        if z < 1.385:
            t_n = smooth01((z - 1.365) / 0.020)
            add_vw(head_mesh_obj, "Chest", v.index, 1.0 - t_n)
            add_vw(head_mesh_obj, "Neck", v.index, t_n)
        elif z < 1.430:
            t_h = smooth01((z - 1.395) / 0.035)
            add_vw(head_mesh_obj, "Neck", v.index, 1.0 - t_h)
            add_vw(head_mesh_obj, "Head", v.index, t_h)
        else:
            add_vw(head_mesh_obj, "Head", v.index, 1.0)
    bind_armature(head_mesh_obj)

    rigid_binds = head_parts[1:] + [(shoe_l, "Foot_L"), (shoe_r, "Foot_R")]
    for m_obj, bname in rigid_binds:
        vg = m_obj.vertex_groups.new(name=bname)
        vg.add([v.index for v in m_obj.data.vertices], 1.0, "REPLACE")
        bind_armature(m_obj)

    return arm_obj, J, three_grip_cfg


# ---------------------------------------------------------------------------
# 6. Fast Cycles CPU+OIDN QA Stills
# ---------------------------------------------------------------------------
def pose_bone_to_world_dir(bone_name, target_dir_world, arm_obj):
    bpy.context.view_layer.update()
    pb = arm_obj.pose.bones[bone_name]
    bone_world_mat = arm_obj.matrix_world @ pb.matrix
    cur_dir_world = (bone_world_mat.to_3x3() @ Vector((0, 1, 0))).normalized()
    q_world_delta = cur_dir_world.rotation_difference(target_dir_world.normalized())
    bone_rot3 = bone_world_mat.to_3x3()
    q_local_delta = (bone_rot3.inverted() @ q_world_delta.to_matrix() @ bone_rot3).to_quaternion()
    pb.rotation_mode = "QUATERNION"
    pb.rotation_quaternion = pb.rotation_quaternion @ q_local_delta


def render_qa_stills(rider_col, arm_obj):
    print("[EP24-RIDER] Rendering 3 Cycles CPU+OIDN QA stills...", flush=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 16
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.max_bounces = 4
    scene.render.resolution_x = 540
    scene.render.resolution_y = 720
    scene.view_settings.view_transform = "AgX"

    world = bpy.data.worlds.new("QA_World")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.72, 0.78, 0.86, 1.0)
    bg.inputs["Strength"].default_value = 1.15

    bpy.ops.object.light_add(type="AREA", location=(1.8, -1.6, 2.6))
    key = bpy.context.active_object
    key.data.energy = 320.0
    key.data.size = 2.2
    bpy.ops.object.light_add(type="AREA", location=(-1.4, 2.0, 2.0))
    fill = bpy.context.active_object
    fill.data.energy = 160.0
    fill.data.size = 2.4

    bpy.ops.mesh.primitive_plane_add(size=12.0, location=(0.0, 0.0, 0.0))
    floor = bpy.context.active_object
    floor.data.materials.append(make_solid_mat("QA_Floor", srgb_to_lin(0.28, 0.30, 0.35), roughness=0.75))

    bpy.ops.object.camera_add(location=(2.1, 0.9, 1.18))
    cam = bpy.context.active_object
    scene.camera = cam
    tgt = bpy.data.objects.new("QA_Target", None)
    tgt.location = (0.0, 0.0, 0.90)
    scene.collection.objects.link(tgt)
    con = cam.constraints.new("TRACK_TO")
    con.target = tgt
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"
    cam.data.lens = 38.0

    # Pose 1: Relaxed Standing (+X Forward)
    pose_bone_to_world_dir("UpperArm_L", Vector((0.05, 0.14, -0.98)), arm_obj)
    pose_bone_to_world_dir("Forearm_L", Vector((0.20, 0.04, -0.97)), arm_obj)
    pose_bone_to_world_dir("UpperArm_R", Vector((0.05, -0.14, -0.98)), arm_obj)
    pose_bone_to_world_dir("Forearm_R", Vector((0.20, -0.04, -0.97)), arm_obj)
    bpy.context.view_layer.update()
    scene.render.filepath = os.path.join(PREVIEWS_DIR, "blender_qa_rider_front.png")
    bpy.ops.render.render(write_still=True)

    # Pose 2: Close-up Face & Closed-Forehead Helmet
    cam.location = (0.88, 0.36, 1.48)
    tgt.location = (0.01, 0.0, 1.42)
    cam.data.lens = 48.0
    scene.render.filepath = os.path.join(PREVIEWS_DIR, "blender_qa_rider_closeup.png")
    bpy.ops.render.render(write_still=True)

    # Pose 3: Deep Squat with Seamless Pelvis & Hands Gripping Behind (`motor_hero.glb`)
    for b in arm_obj.pose.bones:
        b.rotation_mode = "QUATERNION"
        b.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
    bpy.context.view_layer.update()

    pre_objs = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=MOTOR_GLB)
    bike_objs = [o for o in bpy.data.objects if o not in pre_objs]
    bike_root = bpy.data.objects.new("QA_BikeRoot", None)
    scene.collection.objects.link(bike_root)
    for o in bike_objs:
        if o.parent is None:
            o.parent = bike_root
    bike_root.rotation_euler = (-1.12, 0.0, 0.0)
    bike_root.location = (0.0, 0.0, 0.14)

    arm_obj.location = (-0.18, -0.84, -0.40)
    arm_obj.rotation_euler = (0.0, 0.0, -math.pi / 2.0)
    bpy.context.view_layer.update()
    pose_bone_to_world_dir("Spine", Vector((0.0, -0.15, 0.99)), arm_obj)
    pose_bone_to_world_dir("Thigh_L", Vector((0.12, -0.88, 0.45)), arm_obj)
    pose_bone_to_world_dir("Shin_L", Vector((0.04, 0.15, -0.99)), arm_obj)
    pose_bone_to_world_dir("Foot_L", Vector((0.15, -0.98, 0.0)), arm_obj)
    pose_bone_to_world_dir("Thigh_R", Vector((-0.12, -0.88, 0.45)), arm_obj)
    pose_bone_to_world_dir("Shin_R", Vector((-0.04, 0.15, -0.99)), arm_obj)
    pose_bone_to_world_dir("Foot_R", Vector((-0.15, -0.98, 0.0)), arm_obj)
    pose_bone_to_world_dir("UpperArm_L", Vector((0.28, 0.42, -0.86)), arm_obj)
    pose_bone_to_world_dir("Forearm_L", Vector((0.45, 0.15, -0.88)), arm_obj)
    pose_bone_to_world_dir("UpperArm_R", Vector((-0.30, 0.40, -0.86)), arm_obj)
    pose_bone_to_world_dir("Forearm_R", Vector((-0.42, 0.25, -0.87)), arm_obj)
    bpy.context.view_layer.update()

    cam.location = (1.65, -2.15, 1.00)
    tgt.location = (-0.12, -0.35, 0.48)
    cam.data.lens = 35.0
    scene.render.filepath = os.path.join(PREVIEWS_DIR, "blender_qa_rider_squat.png")
    bpy.ops.render.render(write_still=True)

    for b in arm_obj.pose.bones:
        b.rotation_mode = "QUATERNION"
        b.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        b.location = (0.0, 0.0, 0.0)
    arm_obj.location = (0.0, 0.0, 0.0)
    arm_obj.rotation_euler = (0.0, 0.0, 0.0)

    for obj in list(bike_objs) + [bike_root, key, fill, floor, cam, tgt]:
        if obj and obj.name in bpy.data.objects:
            bpy.data.objects.remove(bpy.data.objects[obj.name], do_unlink=True)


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
        export_skins=True,
    )


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    texs = generate_textures()

    mats = {
        "jacket": make_textured_mat("EP24_Jacket", *texs["jacket"], roughness=0.78, metallic=0.02, repeat=3.2, normal_strength=0.28),
        "jacket_trim": make_solid_mat("EP24_JacketTrim", srgb_to_lin(0.68, 0.25, 0.14), roughness=0.72),
        "white_top": make_solid_mat("EP24_InnerTee", srgb_to_lin(0.96, 0.95, 0.93), roughness=0.82),
        "denim": make_textured_mat("EP24_Denim", *texs["denim"], roughness=0.85, metallic=0.02, repeat=3.6, normal_strength=0.28),
        "denim_cuff": make_solid_mat("EP24_DenimCuff", srgb_to_lin(0.24, 0.30, 0.44), roughness=0.88),
        "skin": make_textured_mat("EP24_Skin", texs["skin"], None, roughness=0.54, metallic=0.02, repeat=1.0),
        "hair": make_solid_mat("EP24_Hair", srgb_to_lin(0.10, 0.07, 0.05), roughness=0.50, metallic=0.05),
        "lips": make_solid_mat("EP24_Lips", srgb_to_lin(0.72, 0.38, 0.36), roughness=0.40),
        "eye_white": make_solid_mat("EP24_EyeWhite", srgb_to_lin(0.96, 0.96, 0.95), roughness=0.16),
        "eye_dark": make_solid_mat("EP24_EyeDark", srgb_to_lin(0.10, 0.06, 0.04), roughness=0.06, clearcoat=0.8),
        "helmet_shell": make_solid_mat("EP24_HelmetShell", srgb_to_lin(0.94, 0.93, 0.90), roughness=0.26, clearcoat=0.6),
        "helmet_indigo": make_solid_mat("EP24_HelmetIndigo", srgb_to_lin(0.15, 0.10, 0.40), roughness=0.24, clearcoat=0.5),
        "helmet_trim": make_solid_mat("EP24_HelmetTrim", srgb_to_lin(0.12, 0.14, 0.17), roughness=0.72),
        "chrome": make_solid_mat("EP24_Chrome", srgb_to_lin(0.86, 0.88, 0.92), roughness=0.20, metallic=0.88),
        "visor": make_solid_mat("EP24_VisorClear", srgb_to_lin(0.18, 0.24, 0.34), roughness=0.05, metallic=0.12, clearcoat=1.0, alpha=0.30),
        "sneaker_white": make_solid_mat("EP24_SneakerWhite", srgb_to_lin(0.96, 0.97, 0.98), roughness=0.45),
        "sneaker_sole": make_solid_mat("EP24_SneakerSole", srgb_to_lin(0.84, 0.86, 0.90), roughness=0.68),
        "accent_orange": make_solid_mat("EP24_AccentOrange", srgb_to_lin(0.94, 0.37, 0.09), roughness=0.38),
        "sock_dark": make_solid_mat("EP24_SockDark", srgb_to_lin(0.18, 0.22, 0.30), roughness=0.85),
    }

    rider_col = bpy.data.collections.new("EP24_Rider")
    scene.collection.children.link(rider_col)
    arm_obj, J, three_grip_cfg = build_ep24_rider(mats, rider_col)

    render_qa_stills(rider_col, arm_obj)
    export_collection_glb(rider_col, OUT_GLB)

    print("EXPORTED_EP24_RIDER:", OUT_GLB, os.path.getsize(OUT_GLB))
    print("GRIP_CONFIG_EP24=" + json.dumps(three_grip_cfg))


if __name__ == "__main__":
    main()
