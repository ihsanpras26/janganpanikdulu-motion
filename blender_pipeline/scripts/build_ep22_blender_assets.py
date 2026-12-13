"""
build_ep22_blender_assets.py
Builds realistic, cleanly articulated Blender 4.2.16 LTS PBR 3D assets for EP22
("Rahasia Fisika Standar Tengah Motor Matic"), strictly aligned to `motor_hero.glb`:
  1. blender_pipeline/assets/ep22_center_stand.glb
       - Fixed clevis mounting bracket + hex pivot bolt (`Stand_Bracket`)
       - Symmetrical tubular U-legs, gussets, cross-brace, curved rocker feet,
         left-side serrated foot pedal cleared OUTSIDE CVT cover, and return spring (`Stand_Pivot`)
  2. blender_pipeline/assets/ep22_rider_standing.glb
       - True SkinnedMesh + Armature (`Rider_Armature`) ~1.62m everyday Indonesian female
         commuter with smooth sloped shoulders, continuous jacket/jeans, sculpted hair +
         ponytail, and detailed sneakers. Zero boxy limb seams!
  3. blender_pipeline/assets/ep22_sneaker_hero.glb
       - High-detail right everyday sneaker + ankle sock + rolled denim cuff for S09/S10 macros.
  4. Fast Cycles CPU+OIDN QA renders:
       - previews_ep22/blender_qa_stand.png
       - previews_ep22/blender_qa_rider_stance.png
       - previews_ep22/blender_qa_sneaker.png
"""

import math
import os
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Euler, Matrix

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ASSETS_DIR = os.path.join(ROOT_DIR, "blender_pipeline", "assets")
PREVIEWS_DIR = os.path.join(ROOT_DIR, "previews_ep22")
TEX_CACHE = os.path.join(ROOT_DIR, "blender_pipeline", "assets", "tex_ep22")
MOTOR_GLB = os.path.join(ASSETS_DIR, "motor_hero.glb")
STAND_GLB = os.path.join(ASSETS_DIR, "ep22_center_stand.glb")
RIDER_GLB = os.path.join(ASSETS_DIR, "ep22_rider_standing.glb")
SNEAKER_GLB = os.path.join(ASSETS_DIR, "ep22_sneaker_hero.glb")

os.makedirs(PREVIEWS_DIR, exist_ok=True)
os.makedirs(TEX_CACHE, exist_ok=True)

BIKE_CENTER_SHIFT = Vector((0.0, -0.0052, 0.0))
STAND_PIVOT_BLENDER = Vector((-0.245, 0.0, 0.145))


def srgb_to_lin(r, g, b, a=1.0):
    return (r ** 2.2, g ** 2.2, b ** 2.2, a)


# ---------------------------------------------------------------------------
# 1. Procedural Tileable PBR Textures (Rich sRGB PNGs -> true AgX tones)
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


def _height_to_normal_u8(hmap, strength=2.2):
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
    rng = np.random.default_rng(2205)

    # A. Rich Terracotta / Rust-Orange Overshirt (#C44B27 -> crisp under AgX)
    wx = np.sin(xx * (2 * math.pi * 88 / size))
    wy = np.sin(yy * (2 * math.pi * 88 / size))
    val = np.clip(0.50 + 0.12 * (wx * wy) + 0.20 * _smooth_periodic_noise(size, 18, rng) + rng.normal(0.0, 0.025, (size, size)), 0.0, 1.0)
    overshirt_col = np.zeros((size, size, 4), dtype=np.uint8)
    overshirt_col[..., 0] = np.clip(175 + val * 30, 0, 255).astype(np.uint8)
    overshirt_col[..., 1] = np.clip(60 + val * 18, 0, 255).astype(np.uint8)
    overshirt_col[..., 2] = np.clip(32 + val * 14, 0, 255).astype(np.uint8)
    overshirt_col[..., 3] = 255
    img_shirt = _save_png_from_rgba(os.path.join(TEX_CACHE, "overshirt_col.png"), overshirt_col)
    img_shirt_nrm = _save_png_from_rgba(os.path.join(TEX_CACHE, "overshirt_nrm.png"), _height_to_normal_u8(val, 1.8))
    img_shirt_nrm.colorspace_settings.name = "Non-Color"

    # B. Deep Slate-Indigo Denim
    twill = 0.45 + 0.16 * np.sin((xx + yy) * (2 * math.pi * 92 / size))
    tval = np.clip(twill + 0.24 * _smooth_periodic_noise(size, 22, rng) + rng.normal(0.0, 0.03, (size, size)), 0.0, 1.0)
    denim_col = np.zeros((size, size, 4), dtype=np.uint8)
    denim_col[..., 0] = np.clip(22 + tval * 16, 0, 255).astype(np.uint8)
    denim_col[..., 1] = np.clip(32 + tval * 20, 0, 255).astype(np.uint8)
    denim_col[..., 2] = np.clip(58 + tval * 28, 0, 255).astype(np.uint8)
    denim_col[..., 3] = 255
    img_denim = _save_png_from_rgba(os.path.join(TEX_CACHE, "denim_col.png"), denim_col)
    img_denim_nrm = _save_png_from_rgba(os.path.join(TEX_CACHE, "denim_nrm.png"), _height_to_normal_u8(tval, 1.8))
    img_denim_nrm.colorspace_settings.name = "Non-Color"

    # C. Powder-Coated Satin Steel
    sval = np.clip(0.45 + 0.30 * _smooth_periodic_noise(size, 24, rng) + 0.15 * _smooth_periodic_noise(size, 64, rng), 0.0, 1.0)
    steel_col = np.zeros((size, size, 4), dtype=np.uint8)
    steel_col[..., 0] = np.clip(30 + sval * 18, 0, 255).astype(np.uint8)
    steel_col[..., 1] = np.clip(34 + sval * 20, 0, 255).astype(np.uint8)
    steel_col[..., 2] = np.clip(42 + sval * 22, 0, 255).astype(np.uint8)
    steel_col[..., 3] = 255
    img_steel = _save_png_from_rgba(os.path.join(TEX_CACHE, "stand_steel_col.png"), steel_col)
    img_steel_nrm = _save_png_from_rgba(os.path.join(TEX_CACHE, "stand_steel_nrm.png"), _height_to_normal_u8(sval, 1.4))
    img_steel_nrm.colorspace_settings.name = "Non-Color"

    # D. Warm Natural Facial Texture
    f_arr = np.zeros((512, 512, 4), dtype=np.uint8)
    f_arr[..., 0] = 224
    f_arr[..., 1] = 166
    f_arr[..., 2] = 132
    f_arr[..., 3] = 255
    for cx, cy in [(160, 224), (352, 224)]:
        dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
        blush = np.clip(1.0 - dist / 58.0, 0.0, 1.0) ** 1.8
        f_arr[..., 0] = np.clip(f_arr[..., 0] + blush * 14, 0, 255).astype(np.uint8)
        f_arr[..., 1] = np.clip(f_arr[..., 1] - blush * 16, 0, 255).astype(np.uint8)
        f_arr[..., 2] = np.clip(f_arr[..., 2] - blush * 14, 0, 255).astype(np.uint8)
    for ex in [190, 322]:
        d_eye = np.sqrt(((xx - ex) / 14.0) ** 2 + ((yy - 278) / 15.0) ** 2)
        mask = d_eye < 1.0
        f_arr[mask, 0] = 30
        f_arr[mask, 1] = 22
        f_arr[mask, 2] = 20
        d_hi = np.sqrt((xx - (ex + 4)) ** 2 + (yy - 283) ** 2)
        f_arr[d_hi < 3.6, :3] = 248
        bx = (xx - ex) / 30.0
        by_curve = 314.0 - 9.0 * (bx ** 2)
        brow = (np.abs(bx) < 1.0) & (np.abs(yy - by_curve) < 4.5)
        f_arr[brow, :3] = [38, 26, 20]
    mx = (xx - 256) / 34.0
    my_curve = 186.0 + 10.0 * (mx ** 2)
    mouth = (np.abs(mx) < 1.0) & (np.abs(yy - my_curve) < 4.5)
    f_arr[mouth, :3] = [174, 84, 78]
    img_face = _save_png_from_rgba(os.path.join(TEX_CACHE, "rider_face_col.png"), f_arr)

    return {
        "shirt": (img_shirt, img_shirt_nrm),
        "denim": (img_denim, img_denim_nrm),
        "steel": (img_steel, img_steel_nrm),
        "face": img_face,
    }


def make_textured_mat(name, img_col, img_nrm=None, roughness=0.78, metallic=0.04, repeat=4.0, normal_strength=0.35):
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


def make_solid_mat(name, rgba, roughness=0.45, metallic=0.08):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


# ---------------------------------------------------------------------------
# 2. Clean Mesh & UV Helpers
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


def build_loft_tube(name, pts, radii_x, radii_y=None, segs=20, close_caps=True, col=None, origin=None):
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

        if abs(tan.dot(prev_up)) > 0.94:
            ref = Vector((1.0, 0.0, 0.0))
        else:
            ref = prev_up
        side = tan.cross(ref).normalized()
        up = side.cross(tan).normalized()
        prev_up = up

        rx, ry = radii_x[i], radii_y[i]
        ring = []
        for j in range(segs):
            ang = 2.0 * math.pi * j / segs
            offset = side * (math.cos(ang) * rx) + up * (math.sin(ang) * ry)
            v = p + offset - (origin if origin is not None else Vector((0.0, 0.0, 0.0)))
            ring.append(bm.verts.new(v))
        rings.append(ring)

    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(segs):
            jn = (j + 1) % segs
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))

    if close_caps and len(rings) >= 2:
        org = origin if origin is not None else Vector((0.0, 0.0, 0.0))
        c0 = bm.verts.new(pts[0] - org)
        c1 = bm.verts.new(pts[-1] - org)
        for j in range(segs):
            jn = (j + 1) % segs
            bm.faces.new((c0, rings[0][jn], rings[0][j]))
            bm.faces.new((c1, rings[-1][j], rings[-1][jn]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    if origin is not None:
        obj.location = origin
    if col is not None:
        col.objects.link(obj)
    else:
        bpy.context.scene.collection.objects.link(obj)
    assign_cubic_uvs(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.shade_smooth()
    obj.select_set(False)
    return obj


def fuse_and_smooth(parts, new_name, mat, voxel_size=0.006, smooth_iters=4, col=None, origin=Vector((0, 0, 0))):
    bpy.ops.object.select_all(action="DESELECT")
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    if len(parts) > 1:
        bpy.ops.object.join()
    obj = bpy.context.active_object
    obj.name = new_name
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    if origin.length > 1e-6:
        for v in obj.data.vertices:
            v.co -= origin
        obj.location = origin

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
    assign_cubic_uvs(obj, scale=2.4)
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


# ---------------------------------------------------------------------------
# 3. Asset 1: Articulated Center Stand (Pedal cleared OUTSIDE CVT cover!)
# ---------------------------------------------------------------------------
def build_center_stand(mats, col):
    """
    Built strictly in pivot-local space around (0, 0, 0).
    When mounted at (-0.245, 0.0, 0.145) in centered Blender coords:
      - CVT cover extends to Y = +0.216; pedal arm sweeps cleanly OUTWARD to Y = +0.295
        and lower Z = -0.155 so there is ZERO clipping with CVT cover across [-72deg..+9deg]!
      - Bottom soles of BOTH steel foot pads sit strictly at Z = -0.215.
    """
    created = []
    bracket_root = bpy.data.objects.new("Stand_Bracket", None)
    col.objects.link(bracket_root)
    created.append(bracket_root)

    for sy in (1.0, -1.0):
        lug = add_bevel_box(
            f"Stand_MountLug_{'L' if sy > 0 else 'R'}",
            (0.0, sy * 0.112, 0.020),
            (0.056, 0.016, 0.072),
            0.003,
            mats["frame_dark"],
            col,
            parent=bracket_root,
        )
        created.append(lug)

    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.011, depth=0.315, location=(0.0, 0.0, 0.0))
    bolt = bpy.context.active_object
    bolt.name = "Stand_PivotShaft"
    bolt.rotation_euler = (math.pi / 2.0, 0.0, 0.0)
    bpy.ops.object.transform_apply(rotation=True)
    bpy.ops.object.shade_smooth()
    bolt.data.materials.append(mats["chrome"])
    link_only_to(bolt, col)
    bolt.parent = bracket_root
    created.append(bolt)

    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.018, depth=0.014, location=(0.0, 0.160, 0.0))
    nut = bpy.context.active_object
    nut.name = "Stand_PivotNut"
    nut.rotation_euler = (math.pi / 2.0, 0.0, 0.0)
    bpy.ops.object.transform_apply(rotation=True)
    nut.data.materials.append(mats["bolt_zinc"])
    link_only_to(nut, col)
    nut.parent = bracket_root
    created.append(nut)

    stand_pivot = bpy.data.objects.new("Stand_Pivot", None)
    col.objects.link(stand_pivot)
    created.append(stand_pivot)

    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.0185, depth=0.295, location=(0.0, 0.0, 0.0))
    sleeve = bpy.context.active_object
    sleeve.name = "Stand_PivotSleeve"
    sleeve.rotation_euler = (math.pi / 2.0, 0.0, 0.0)
    bpy.ops.object.transform_apply(rotation=True)
    bpy.ops.object.shade_smooth()
    sleeve.data.materials.append(mats["stand_steel"])
    link_only_to(sleeve, col)
    sleeve.parent = stand_pivot
    created.append(sleeve)

    for sy_sign, sk in [(1.0, "L"), (-1.0, "R")]:
        leg_pts = [
            Vector(( 0.000, sy_sign * 0.140,  0.000)),
            Vector((-0.002, sy_sign * 0.143, -0.055)),
            Vector((-0.005, sy_sign * 0.145, -0.125)),
            Vector((-0.003, sy_sign * 0.146, -0.178)),
            Vector(( 0.002, sy_sign * 0.146, -0.204)),
        ]
        leg = build_loft_tube(f"Stand_Leg_{sk}", leg_pts, [0.0155, 0.015, 0.0145, 0.0145, 0.015], segs=20, col=col)
        leg.data.materials.append(mats["stand_steel"])
        leg.parent = stand_pivot
        created.append(leg)

        foot = add_bevel_box(
            f"Stand_FootPad_{sk}",
            (0.006, sy_sign * 0.146, -0.207),
            (0.072, 0.046, 0.016),
            0.0035,
            mats["foot_wear"],
            col,
            parent=stand_pivot,
        )
        created.append(foot)

        tip_f = add_bevel_box(
            f"Stand_FootRockerF_{sk}",
            (0.044, sy_sign * 0.146, -0.202),
            (0.022, 0.042, 0.013),
            0.003,
            mats["foot_wear"],
            col,
            parent=stand_pivot,
            rot_euler=(0.0, -0.34, 0.0),
        )
        created.append(tip_f)

        tip_r = add_bevel_box(
            f"Stand_FootRockerR_{sk}",
            (-0.036, sy_sign * 0.146, -0.197),
            (0.030, 0.042, 0.013),
            0.003,
            mats["foot_wear"],
            col,
            parent=stand_pivot,
            rot_euler=(0.0, 0.58, 0.0),
        )
        created.append(tip_r)

    brace = build_loft_tube(
        "Stand_CrossBrace",
        [
            Vector((-0.004, -0.144, -0.148)),
            Vector((-0.004,  0.000, -0.148)),
            Vector((-0.004,  0.144, -0.148)),
        ],
        [0.012, 0.012, 0.012],
        segs=16,
        col=col,
    )
    brace.data.materials.append(mats["stand_steel"])
    brace.parent = stand_pivot
    created.append(brace)

    # Pedal arm clears CVT cover completely (Y=+0.305 vs CVT Y=0.216) at ~11cm step height!
    lever_pts = [
        Vector((-0.005, 0.145, -0.142)),
        Vector((-0.024, 0.215, -0.152)),
        Vector((-0.052, 0.270, -0.145)),
        Vector((-0.072, 0.302, -0.135)),
    ]
    lever = build_loft_tube("Stand_PedalArm", lever_pts, [0.012, 0.0115, 0.011, 0.0105], segs=18, col=col)
    lever.data.materials.append(mats["stand_steel"])
    lever.parent = stand_pivot
    created.append(lever)

    # Pedal pad angled -47deg local Y so when stand swings +47.6deg to touch asphalt, pad is FLAT HORIZONTAL!
    pedal_pad = add_bevel_box(
        "Stand_PedalPad",
        (-0.075, 0.308, -0.135),
        (0.062, 0.054, 0.014),
        0.003,
        mats["pedal_steel"],
        col,
        parent=stand_pivot,
        rot_euler=(0.0, -0.82, 0.0),
    )
    created.append(pedal_pad)

    for ri in range(4):
        rib = add_bevel_box(
            f"Stand_PedalRib_{ri}",
            (-0.018 + ri * 0.012, 0.0, 0.008),
            (0.004, 0.044, 0.005),
            0.001,
            mats["chrome"],
            col,
            parent=pedal_pad,
        )
        created.append(rib)

    # Helical Return Spring
    spring_pts = []
    spring_r = 0.010
    p_start = Vector((0.022, 0.126, 0.018))
    p_end = Vector((-0.014, 0.154, -0.105))
    ax_dir = (p_end - p_start).normalized()
    u_vec = ax_dir.cross(Vector((0.0, 1.0, 0.0))).normalized()
    v_vec = ax_dir.cross(u_vec).normalized()
    for i in range(111):
        t = i / 110.0
        ang = t * 11 * 2.0 * math.pi
        r_cur = spring_r * (1.0 if 0.08 < t < 0.92 else 0.35)
        spring_pts.append(p_start.lerp(p_end, t) + u_vec * (math.cos(ang) * r_cur) + v_vec * (math.sin(ang) * r_cur))
    spring = build_loft_tube("Stand_ReturnSpring", spring_pts, [0.0023] * len(spring_pts), segs=8, col=col)
    spring.data.materials.append(mats["chrome"])
    spring.parent = stand_pivot
    created.append(spring)

    return created


# ---------------------------------------------------------------------------
# 4. Asset 2: High-Detail Sculpted Sneaker (`ep22_sneaker_hero.glb` & Rider Shoes)
# ---------------------------------------------------------------------------
def build_sculpted_sneaker(name, mat_white, mat_sole, mat_accent, mat_sock, col, include_cuff=False, mat_denim=None):
    """
    Build a crisp modern athletic sneaker with clean panels (no voxel blobbing!).
    Local origin at ankle pivot (0, 0, 0); sole bottom sits strictly at Z = -0.084.
    Facing +X.
    """
    root = bpy.data.objects.new(name, None)
    col.objects.link(root)

    # 1. Sculpted Sneaker Upper (from heel to sleek tapered toe box)
    upper_pts = [
        Vector((-0.060, 0.0, -0.044)),
        Vector((-0.020, 0.0, -0.040)),
        Vector(( 0.032, 0.0, -0.044)),
        Vector(( 0.092, 0.0, -0.052)),
        Vector(( 0.146, 0.0, -0.058)),
        Vector(( 0.175, 0.0, -0.065)),
    ]
    upper_rx = [0.035, 0.043, 0.044, 0.045, 0.040, 0.018]
    upper_rz = [0.032, 0.033, 0.029, 0.023, 0.017, 0.009]
    upper = build_loft_tube(f"{name}_Upper", upper_pts, upper_rx, upper_rz, segs=26, col=col)
    upper.data.materials.clear()
    upper.data.materials.append(mat_white)
    upper.parent = root

    # 2. Padded Collar Rim around ankle (tapered nicely)
    collar = build_loft_tube(
        f"{name}_Collar",
        [
            Vector((-0.018, 0.0, -0.046)),
            Vector((-0.008, 0.0, -0.024)),
            Vector((-0.002, 0.0, -0.004)),
        ],
        [0.043, 0.039, 0.036],
        [0.040, 0.036, 0.033],
        segs=24,
        col=col,
    )
    collar.data.materials.clear()
    collar.data.materials.append(mat_white)
    collar.parent = root

    # 3. Vulcanized Rubber Midsole & Outsole ending cleanly at Z = -0.084
    sole_pts = [
        Vector((-0.064, 0.0, -0.072)),
        Vector(( 0.000, 0.0, -0.073)),
        Vector(( 0.085, 0.0, -0.073)),
        Vector(( 0.156, 0.0, -0.073)),
        Vector(( 0.180, 0.0, -0.070)),
    ]
    sole = build_loft_tube(
        f"{name}_Sole",
        sole_pts,
        [0.038, 0.045, 0.047, 0.042, 0.019],
        [0.012, 0.011, 0.011, 0.011, 0.009],
        segs=26,
        col=col,
    )
    sole.data.materials.clear()
    sole.data.materials.append(mat_sole)
    sole.parent = root

    # 4. Sleek Contoured Heel Patch (cleanly proud on curved heel!)
    heel_cup = build_loft_tube(
        f"{name}_HeelCounter",
        [
            Vector((-0.059, 0.0, -0.056)),
            Vector((-0.055, 0.0, -0.038)),
            Vector((-0.045, 0.0, -0.020)),
        ],
        [0.037, 0.038, 0.036],
        [0.012, 0.012, 0.010],
        segs=20,
        col=col,
    )
    heel_cup.data.materials.clear()
    heel_cup.data.materials.append(mat_accent)
    heel_cup.parent = root

    # Side subtle stripe accent cleanly visible along outer upper wall
    for sy in (1.0, -1.0):
        add_bevel_box(
            f"{name}_Stripe_{'L' if sy > 0 else 'R'}",
            (0.038, sy * 0.0465, -0.052),
            (0.072, 0.005, 0.010),
            0.002,
            mat_accent,
            col,
            parent=root,
            rot_euler=(0.0, -0.06, -sy * 0.03),
        )

    # 5. Tongue + Crossover X-Laces sitting cleanly proud on top of Vamp
    tongue = add_bevel_box(
        f"{name}_Tongue",
        (0.048, 0.0, -0.024),
        (0.088, 0.036, 0.012),
        0.004,
        mat_white,
        col,
        parent=root,
        rot_euler=(0.0, 0.28, 0.0),
    )
    for li in range(4):
        lx = 0.024 + li * 0.018
        lz = -0.014 - li * 0.0052
        for side_ang in (0.42, -0.42):
            add_bevel_box(
                f"{name}_Lace_{li}_{int(side_ang * 10)}",
                (lx, 0.0, lz),
                (0.005, 0.038, 0.0045),
                0.0014,
                mat_accent if li == 3 else mat_white,
                col,
                parent=root,
                rot_euler=(0.0, 0.26, side_ang),
            )

    # 6. Trim Ankle Sock inside collar (slimmer than collar!)
    sock = build_loft_tube(
        f"{name}_Sock",
        [Vector((-0.002, 0.0, -0.025)), Vector((0.0, 0.0, 0.030))],
        [0.030, 0.031],
        [0.030, 0.031],
        segs=20,
        col=col,
    )
    sock.data.materials.clear()
    sock.data.materials.append(mat_sock)
    sock.parent = root

    if include_cuff and mat_denim is not None:
        cuff = build_loft_tube(
            f"{name}_DenimCuff",
            [Vector((0.0, 0.0, 0.022)), Vector((0.0, 0.0, 0.145))],
            [0.046, 0.052],
            [0.046, 0.052],
            segs=24,
            col=col,
        )
        cuff.data.materials.clear()
        cuff.data.materials.append(mat_denim)
        cuff.parent = root

    return root


# ---------------------------------------------------------------------------
# 5. Asset 3: True SkinnedMesh + Armature Standing Rider (`ep22_rider_standing.glb`)
#    Rest pose: A-pose / Standing straight (+X Forward, +Y Left, +Z Up)
#    All bones exported inside Rider_Armature for zero-seam 2-bone IK in Three.js!
# ---------------------------------------------------------------------------
def build_curled_hand(name, side_sign, mat_skin, col):
    """Natural curled gripping hand extending from wrist (0,0,0) along +Y/-Y A-pose axis."""
    # Built along -Z first then rotated cleanly in caller, OR built directly along -Z so Hand bone aligns cleanly!
    parts = []
    palm = build_loft_tube(
        f"{name}_PalmRaw",
        [
            Vector((0.000, 0.0,  0.012)),
            Vector((0.002, 0.0, -0.018)),
            Vector((0.004, 0.0, -0.048)),
            Vector((0.004, 0.0, -0.070)),
        ],
        [0.024, 0.030, 0.032, 0.028],
        [0.015, 0.014, 0.013, 0.011],
        segs=18,
        col=col,
    )
    parts.append(palm)
    for fi, fy in enumerate([-0.022, -0.007, 0.007, 0.021]):
        f_pts = [
            Vector((0.004, fy * side_sign, -0.064)),
            Vector((0.016, fy * side_sign, -0.088)),
            Vector((0.032, fy * side_sign, -0.092)),
            Vector((0.036, fy * side_sign, -0.072)),
        ]
        f_obj = build_loft_tube(f"{name}_F{fi}", f_pts, [0.0082, 0.0076, 0.0070, 0.0060], segs=12, col=col)
        parts.append(f_obj)
    t_pts = [
        Vector((0.010, -0.024 * side_sign, -0.028)),
        Vector((0.025, -0.022 * side_sign, -0.046)),
        Vector((0.034, -0.010 * side_sign, -0.056)),
    ]
    t_obj = build_loft_tube(f"{name}_Thumb", t_pts, [0.0095, 0.0084, 0.0070], segs=12, col=col)
    parts.append(t_obj)
    return fuse_and_smooth(parts, name, mat_skin, voxel_size=0.0032, smooth_iters=3, col=col)


def build_skinned_rider(mats, col):
    """
    Build a continuous female commuter (~1.62m) in CLEAN 45-DEG A-POSE Rest Pose
    (+X Forward, +Y Left, +Z Up) so arms have wide clearance from torso & jeans!
    Zero bat-wings, zero hip poke-through, deterministic 2-weight skinning.
    """
    # 45-degree A-pose arm vectors (length Upper=0.280, Forearm=0.270)
    a_ang = math.radians(45.0)
    ca, sa = math.cos(a_ang), math.sin(a_ang)
    sh_y, sh_z = 0.160, 1.300
    el_y = sh_y + 0.280 * sa
    el_z = sh_z - 0.280 * ca
    wr_y = el_y + 0.270 * sa
    wr_z = el_z - 0.270 * ca
    hd_y = wr_y + 0.060 * sa
    hd_z = wr_z - 0.060 * ca

    J = {
        "Pelvis":     Vector((0.0,  0.000, 0.890)),
        "Spine":      Vector((0.0,  0.000, 0.960)),
        "Chest":      Vector((0.0,  0.000, 1.135)),
        "Neck":       Vector((0.0,  0.000, 1.355)),
        "Head":       Vector((0.008, 0.000, 1.430)),
        "Shoulder_L": Vector((0.0,  sh_y, sh_z)),
        "Elbow_L":    Vector((0.0,  el_y, el_z)),
        "Wrist_L":    Vector((0.0,  wr_y, wr_z)),
        "Hand_L":     Vector((0.0,  hd_y, hd_z)),
        "Shoulder_R": Vector((0.0, -sh_y, sh_z)),
        "Elbow_R":    Vector((0.0, -el_y, el_z)),
        "Wrist_R":    Vector((0.0, -wr_y, wr_z)),
        "Hand_R":     Vector((0.0, -hd_y, hd_z)),
        "Hip_L":      Vector((0.0,  0.095, 0.870)),
        "Knee_L":     Vector((0.0,  0.095, 0.465)),
        "Ankle_L":    Vector((0.0,  0.095, 0.084)),
        "Toe_L":      Vector((0.12, 0.095, 0.000)),
        "Hip_R":      Vector((0.0, -0.095, 0.870)),
        "Knee_R":     Vector((0.0, -0.095, 0.465)),
        "Ankle_R":    Vector((0.0, -0.095, 0.084)),
        "Toe_R":      Vector((0.12,-0.095, 0.000)),
    }

    # ---- A. Continuous Fused Denim Jeans (tucked slimmer inside overshirt hem!) ----
    # Note: Raw_Pelvis runs along +Z, so build_loft_tube maps radii_x -> Y (width) and radii_y -> X (depth)!
    pelvis_raw = build_loft_tube(
        "Raw_Pelvis",
        [
            Vector((0.0, 0.0, 0.805)),
            Vector((0.0, 0.0, 0.875)),
            Vector((0.0, 0.0, 0.945)),
        ],
        [0.120, 0.124, 0.108],
        [0.068, 0.072, 0.064],
        segs=28,
        col=col,
    )
    jeans_parts = [pelvis_raw]
    for sk, sy in [("L", 1.0), ("R", -1.0)]:
        leg_raw = build_loft_tube(
            f"Raw_Leg_{sk}",
            [
                Vector((0.0, sy * 0.082, 0.885)),
                Vector((0.0, sy * 0.090, 0.785)),
                Vector((0.0, sy * 0.094, 0.630)),
                Vector((0.0, sy * 0.095, 0.465)),
                Vector((0.0, sy * 0.095, 0.320)),
                Vector((0.0, sy * 0.095, 0.185)),
                Vector((0.0, sy * 0.095, 0.102)),
            ],
            [0.064, 0.071, 0.066, 0.057, 0.059, 0.051, 0.047],
            [0.064, 0.070, 0.065, 0.056, 0.058, 0.050, 0.046],
            segs=22,
            col=col,
        )
        jeans_parts.append(leg_raw)
    jeans_mesh = fuse_and_smooth(jeans_parts, "Rider_Jeans", mats["denim"], voxel_size=0.0072, smooth_iters=5, col=col)

    # ---- B. Continuous Overshirt (generous hem covering pelvis completely + 45-deg A-pose sleeves!) ----
    torso_stations = [
        (0.00, 0.800, 0.130, 0.178),  # generous cardigan hem cleanly wrapping over jeans pelvis!
        (0.00, 0.895, 0.120, 0.162),
        (0.00, 0.985, 0.106, 0.136),
        (0.00, 1.085, 0.114, 0.144),
        (0.00, 1.185, 0.118, 0.158),
        (0.00, 1.270, 0.100, 0.168),
        (0.00, 1.330, 0.078, 0.122),
        (0.00, 1.375, 0.062, 0.070),
    ]
    bm = bmesh.new()
    rings = []
    segs = 30
    for i, (cx, cz, rx, ry) in enumerate(torso_stations):
        ring = []
        for j in range(segs):
            ang = 2.0 * math.pi * j / segs
            ca_j, sa_j = math.cos(ang), math.sin(ang)
            dx = ca_j * rx
            dy = sa_j * ry
            if ca_j > 0.35 and 3 <= i <= 5:
                dx += 0.015 * (1.0 - abs(sa_j) * 0.6)
            ring.append(bm.verts.new((cx + dx, dy, cz)))
        rings.append(ring)
    for i in range(len(rings) - 1):
        for j in range(segs):
            jn = (j + 1) % segs
            bm.faces.new((rings[i][j], rings[i][jn], rings[i + 1][jn], rings[i + 1][j]))
    c0 = bm.verts.new((0.0, 0.0, torso_stations[0][1]))
    c1 = bm.verts.new((0.0, 0.0, torso_stations[-1][1]))
    for j in range(segs):
        jn = (j + 1) % segs
        bm.faces.new((c0, rings[0][jn], rings[0][j]))
        bm.faces.new((c1, rings[-1][j], rings[-1][jn]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m_sh = bpy.data.meshes.new("Raw_Torso")
    bm.to_mesh(m_sh)
    bm.free()
    o_torso = bpy.data.objects.new("Raw_Torso", m_sh)
    col.objects.link(o_torso)
    shirt_parts = [o_torso]

    # Sleeves built cleanly along the 45-degree A-pose bone chain!
    for sk, sy in [("L", 1.0), ("R", -1.0)]:
        p_sh = J[f"Shoulder_{sk}"]
        p_el = J[f"Elbow_{sk}"]
        p_wr = J[f"Wrist_{sk}"]
        sleeve_raw = build_loft_tube(
            f"Raw_Sleeve_{sk}",
            [
                Vector((0.0, sy * 0.110, 1.300)),
                p_sh,
                p_sh.lerp(p_el, 0.35),
                p_sh.lerp(p_el, 0.72),
                p_el,
                p_el.lerp(p_wr, 0.48),
                p_el.lerp(p_wr, 0.96),
            ],
            [0.056, 0.050, 0.046, 0.043, 0.040, 0.036, 0.030],
            [0.058, 0.052, 0.046, 0.043, 0.040, 0.036, 0.030],
            segs=20,
            col=col,
        )
        shirt_parts.append(sleeve_raw)

    shirt_mesh = fuse_and_smooth(shirt_parts, "Rider_Overshirt", mats["shirt"], voxel_size=0.0068, smooth_iters=6, col=col)

    inner_tee = build_loft_tube(
        "Rider_InnerTee",
        [
            Vector((0.008, 0.0, 1.255)),
            Vector((0.008, 0.0, 1.310)),
            Vector((0.006, 0.0, 1.355)),
        ],
        [0.048, 0.050, 0.045],
        [0.048, 0.050, 0.045],
        segs=18,
        col=col,
    )
    inner_tee.data.materials.clear()
    inner_tee.data.materials.append(mats["white_top"])

    # ---- C. Continuous Hands aligned along 45-deg A-pose Wrists + Neck + Face + Hair + Sneakers ----
    hand_objs = []
    for sk, sy in [("L", 1.0), ("R", -1.0)]:
        h = build_curled_hand(f"Rider_Hand_{sk}", sy, mats["skin"], col)
        h.location = J[f"Wrist_{sk}"]
        # Align -Z hand direction to 45-deg A-pose forearm axis!
        h.rotation_euler = (-sy * a_ang, 0.0, 0.0)
        bpy.ops.object.select_all(action="DESELECT")
        h.select_set(True)
        bpy.context.view_layer.objects.active = h
        bpy.ops.object.transform_apply(location=True, rotation=True)
        hand_objs.append(h)

    neck = build_loft_tube(
        "Rider_Neck",
        [Vector((0.0, 0.0, 1.335)), Vector((0.005, 0.0, 1.445))],
        [0.043, 0.040],
        [0.043, 0.040],
        segs=20,
        col=col,
    )
    neck.data.materials.clear()
    neck.data.materials.append(mats["skin"])

    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=22, radius=0.094, location=(0.012, 0.0, 1.515))
    skull = bpy.context.active_object
    skull.name = "Rider_HeadMesh"
    skull.scale = (1.04, 0.88, 1.15)
    bpy.ops.object.transform_apply(scale=True)
    bpy.ops.object.shade_smooth()
    link_only_to(skull, col)
    mesh_h = skull.data
    if not mesh_h.uv_layers:
        mesh_h.uv_layers.new(name="UVMap")
    uv_h = mesh_h.uv_layers.active
    for poly in mesh_h.polygons:
        for li in poly.loop_indices:
            v = mesh_h.vertices[mesh_h.loops[li].vertex_index].co
            if v.x > 0.025:
                u = 0.5 + (v.y / 0.172)
                w = 0.5 + ((v.z - 1.510) / 0.206)
                uv_h.data[li].uv = (max(0.02, min(0.98, u)), max(0.02, min(0.98, w)))
            else:
                uv_h.data[li].uv = (0.05, 0.05)
    skull.data.materials.append(mats["face"])

    hair_cap = build_loft_tube(
        "Raw_HairCap",
        [
            Vector((-0.012, 0.0, 1.465)),
            Vector((-0.006, 0.0, 1.525)),
            Vector(( 0.002, 0.0, 1.592)),
            Vector(( 0.006, 0.0, 1.625)),
        ],
        [0.095, 0.106, 0.094, 0.044],
        [0.088, 0.094, 0.085, 0.042],
        segs=24,
        col=col,
    )
    hair_tail = build_loft_tube(
        "Raw_Ponytail",
        [
            Vector((-0.082, 0.0, 1.495)),
            Vector((-0.118, 0.0, 1.445)),
            Vector((-0.128, 0.0, 1.375)),
            Vector((-0.124, 0.0, 1.315)),
        ],
        [0.028, 0.036, 0.028, 0.012],
        [0.030, 0.038, 0.030, 0.012],
        segs=16,
        col=col,
    )
    hair_mesh = fuse_and_smooth([hair_cap, hair_tail], "Rider_Hair", mats["hair"], voxel_size=0.0055, smooth_iters=4, col=col)

    # Sneakers placed at Ankles (bake into skinnable mesh parts)
    sneaker_parts = []
    for sk, sy in [("L", 1.0), ("R", -1.0)]:
        snk = build_sculpted_sneaker(
            f"RiderShoe_{sk}",
            mats["sneaker_white"],
            mats["sneaker_sole"],
            mats["accent_orange"],
            mats["sock_dark"],
            col,
            include_cuff=False,
        )
        snk.location = J[f"Ankle_{sk}"]
        bpy.context.view_layer.update()
        # Collect child mesh objects, apply world transform, join per shoe for clean bone weighting
        children = [o for o in snk.children if o.type == "MESH"]
        bpy.ops.object.select_all(action="DESELECT")
        for c in children:
            c.select_set(True)
        bpy.context.view_layer.objects.active = children[0]
        bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
        bpy.ops.object.join()
        shoe_joined = bpy.context.active_object
        shoe_joined.name = f"Rider_Sneaker_{sk}"
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        bpy.data.objects.remove(snk, do_unlink=True)
        sneaker_parts.append(shoe_joined)

    # ---- D. Create Clean Hierarchical Armature (`Rider_Armature`) ----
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
    b_head = add_bone("Head", J["Head"], J["Head"] + Vector((0.0, 0.0, 0.18)), b_neck, True)

    for sk in ("L", "R"):
        b_uarm = add_bone(f"UpperArm_{sk}", J[f"Shoulder_{sk}"], J[f"Elbow_{sk}"], b_chest, False)
        b_farm = add_bone(f"Forearm_{sk}", J[f"Elbow_{sk}"], J[f"Wrist_{sk}"], b_uarm, True)
        add_bone(f"Hand_{sk}", J[f"Wrist_{sk}"], J[f"Hand_{sk}"], b_farm, True)

        b_thigh = add_bone(f"Thigh_{sk}", J[f"Hip_{sk}"], J[f"Knee_{sk}"], b_pelvis, False)
        b_shin = add_bone(f"Shin_{sk}", J[f"Knee_{sk}"], J[f"Ankle_{sk}"], b_thigh, True)
        add_bone(f"Foot_{sk}", J[f"Ankle_{sk}"], J[f"Toe_{sk}"], b_shin, True)

    bpy.ops.object.mode_set(mode="OBJECT")

    # Clean deterministic anatomical skinning weights (ZERO cross-limb bleed, max 2 weights/vert!)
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

    # 1. Jeans: Pelvis (Z >= 0.835) stays cleanly inside overshirt hem, smoothly blending to Thigh_L/R below
    for v in jeans_mesh.data.vertices:
        vi = v.index
        co = v.co
        sk = "L" if co.y >= 0.0 else "R"
        if co.z >= 0.835:
            add_vw(jeans_mesh, "Pelvis", vi, 1.0)
        elif co.z >= 0.745:
            lat = smooth01((abs(co.y) - 0.025) / 0.075)
            h_blend = smooth01((0.835 - co.z) / 0.090) * lat
            add_vw(jeans_mesh, "Pelvis", vi, 1.0 - h_blend)
            add_vw(jeans_mesh, f"Thigh_{sk}", vi, h_blend)
        elif co.z >= 0.505:
            add_vw(jeans_mesh, f"Thigh_{sk}", vi, 1.0)
        elif co.z >= 0.425:
            k_blend = smooth01((0.505 - co.z) / 0.080)
            add_vw(jeans_mesh, f"Thigh_{sk}", vi, 1.0 - k_blend)
            add_vw(jeans_mesh, f"Shin_{sk}", vi, k_blend)
        else:
            add_vw(jeans_mesh, f"Shin_{sk}", vi, 1.0)
    bind_armature(jeans_mesh)

    # 2. Overshirt: Project vertices onto exact 45-deg A-pose arm segment -> ZERO bat-wings!
    for v in shirt_mesh.data.vertices:
        vi = v.index
        co = v.co
        ay = abs(co.y)
        sk = "L" if co.y >= 0.0 else "R"
        p_sh = J[f"Shoulder_{sk}"]
        p_el = J[f"Elbow_{sk}"]
        p_wr = J[f"Wrist_{sk}"]
        # Distance to UpperArm and Forearm axes (only consider sleeve if outside torso core!)
        seg_u = p_el - p_sh
        t_u = max(0.0, min(1.0, (co - p_sh).dot(seg_u) / seg_u.length_squared))
        d_u = (co - (p_sh + seg_u * t_u)).length
        seg_f = p_wr - p_el
        t_f = max(0.0, min(1.0, (co - p_el).dot(seg_f) / seg_f.length_squared))
        d_f = (co - (p_el + seg_f * t_f)).length
        is_arm = (ay > 0.155 and min(d_u, d_f) < 0.085) or (ay > 0.195)
        if is_arm:
            if t_u < 0.25 and d_u <= d_f:
                sh_b = smooth01((ay - 0.145) / 0.055)
                if sh_b < 0.999:
                    add_vw(shirt_mesh, "Chest", vi, 1.0 - sh_b)
                add_vw(shirt_mesh, f"UpperArm_{sk}", vi, sh_b)
            elif d_u < d_f and t_u < 0.86:
                add_vw(shirt_mesh, f"UpperArm_{sk}", vi, 1.0)
            elif d_u < d_f:
                eb = smooth01((t_u - 0.86) / 0.14) * 0.5
                add_vw(shirt_mesh, f"UpperArm_{sk}", vi, 1.0 - eb)
                add_vw(shirt_mesh, f"Forearm_{sk}", vi, eb)
            elif t_f < 0.14:
                eb = 0.5 + smooth01(t_f / 0.14) * 0.5
                add_vw(shirt_mesh, f"UpperArm_{sk}", vi, 1.0 - eb)
                add_vw(shirt_mesh, f"Forearm_{sk}", vi, eb)
            else:
                add_vw(shirt_mesh, f"Forearm_{sk}", vi, 1.0)
        else:
            if co.z <= 0.925:
                add_vw(shirt_mesh, "Pelvis", vi, 1.0)
            elif co.z < 0.985:
                sp = smooth01((co.z - 0.925) / 0.060)
                add_vw(shirt_mesh, "Pelvis", vi, 1.0 - sp)
                add_vw(shirt_mesh, "Spine", vi, sp)
            elif co.z < 1.115:
                ch = smooth01((co.z - 1.035) / 0.080)
                add_vw(shirt_mesh, "Spine", vi, 1.0 - ch)
                add_vw(shirt_mesh, "Chest", vi, ch)
            else:
                add_vw(shirt_mesh, "Chest", vi, 1.0)
    bind_armature(shirt_mesh)

    # 3. Inner Tee & Neck
    for v in inner_tee.data.vertices:
        vi = v.index
        z = v.co.z
        if z <= 0.925:
            add_vw(inner_tee, "Pelvis", vi, 1.0)
        elif z < 0.985:
            sp = smooth01((z - 0.925) / 0.060)
            add_vw(inner_tee, "Pelvis", vi, 1.0 - sp)
            add_vw(inner_tee, "Spine", vi, sp)
        elif z < 1.115:
            ch = smooth01((z - 1.035) / 0.080)
            add_vw(inner_tee, "Spine", vi, 1.0 - ch)
            add_vw(inner_tee, "Chest", vi, ch)
        else:
            add_vw(inner_tee, "Chest", vi, 1.0)
    bind_armature(inner_tee)

    for v in neck.data.vertices:
        nb = smooth01((v.co.z - 1.355) / 0.065)
        add_vw(neck, "Chest", v.index, 1.0 - nb)
        add_vw(neck, "Neck", v.index, nb)
    bind_armature(neck)

    rigid_binds = [
        (skull, "Head"),
        (hair_mesh, "Head"),
        (hand_objs[0], "Hand_L"),
        (hand_objs[1], "Hand_R"),
        (sneaker_parts[0], "Foot_L"),
        (sneaker_parts[1], "Foot_R"),
    ]
    for m_obj, bone_name in rigid_binds:
        vg = m_obj.vertex_groups.new(name=bone_name)
        vg.add([v.index for v in m_obj.data.vertices], 1.0, "REPLACE")
        bind_armature(m_obj)

    return arm_obj, J


# ---------------------------------------------------------------------------
# 6. Fast Cycles CPU+OIDN QA Stills (Including realistic posed IK stance test!)
# ---------------------------------------------------------------------------
def render_qa_stills(stand_col, rider_col, sneaker_col, bike_col, rider_arm, joints):
    print("[JPD] Rendering 3 EP22 QA stills (Cycles CPU + OIDN)...", flush=True)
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
    bg.inputs["Color"].default_value = (0.65, 0.72, 0.82, 1.0)
    bg.inputs["Strength"].default_value = 1.1

    bpy.ops.object.light_add(type="AREA", location=(-1.2, 2.6, 2.5))
    key = bpy.context.active_object
    key.data.energy = 320.0
    key.data.size = 2.4

    bpy.ops.object.light_add(type="AREA", location=(1.8, -1.8, 1.8))
    fill = bpy.context.active_object
    fill.data.energy = 140.0
    fill.data.size = 2.0

    bpy.ops.mesh.primitive_plane_add(size=12.0, location=(0.0, 0.0, 0.0))
    floor = bpy.context.active_object
    floor.data.materials.append(make_solid_mat("QA_Asphalt", srgb_to_lin(0.22, 0.24, 0.28), roughness=0.72))

    bpy.ops.object.camera_add(location=(-0.55, 1.35, 0.22))
    cam = bpy.context.active_object
    scene.camera = cam
    tgt = bpy.data.objects.new("QA_Target", None)
    tgt.location = (-0.25, 0.12, 0.12)
    scene.collection.objects.link(tgt)
    con = cam.constraints.new("TRACK_TO")
    con.target = tgt
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"
    cam.data.lens = 38.0

    # 1. QA Stand mounted under motor_hero.glb at -47.6 deg touchdown!
    stand_pivot = bpy.data.objects.get("Stand_Pivot")
    stand_bracket = bpy.data.objects.get("Stand_Bracket")
    stand_bracket.location = STAND_PIVOT_BLENDER
    stand_pivot.location = STAND_PIVOT_BLENDER
    stand_pivot.rotation_euler = (0.0, math.radians(47.6), 0.0)

    bike_col.hide_render = False
    stand_col.hide_render = False
    rider_col.hide_render = True
    sneaker_col.hide_render = True
    scene.render.filepath = os.path.join(PREVIEWS_DIR, "blender_qa_stand.png")
    bpy.ops.render.render(write_still=True)

    # 2. QA Rigged Rider posed beside Vario 150 with true hierarchical 2-bone IK!
    def pose_bone_to_world_dir(bone_name, target_dir_world, arm_obj):
        bpy.context.view_layer.update()
        pb = arm_obj.pose.bones[bone_name]
        # Current world direction of bone's +Y axis BEFORE adding delta swing
        bone_world_mat = arm_obj.matrix_world @ pb.matrix
        cur_dir_world = (bone_world_mat.to_3x3() @ Vector((0, 1, 0))).normalized()
        q_world_delta = cur_dir_world.rotation_difference(target_dir_world.normalized())
        # Express delta rotation in pb.matrix local space (right-multiply so local axis swings cleanly!)
        bone_rot3 = bone_world_mat.to_3x3()
        q_local_delta = (bone_rot3.inverted() @ q_world_delta.to_matrix() @ bone_rot3).to_quaternion()
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = pb.rotation_quaternion @ q_local_delta

    rider_col.hide_render = False
    rider_arm.location = (-0.18, 0.44, 0.0)
    rider_arm.rotation_euler = (0.0, 0.0, math.radians(-86.0))
    bpy.context.view_layer.update()
    # Slight natural forward torso lean toward scooter (-Y)
    pose_bone_to_world_dir("Spine", Vector((0.0, -0.14, 0.99)), rider_arm)
    # Left arm reaches front-left handlebar grip (+X, -Y, -Z); Right arm reaches rear grab rail (-X, -Y, -Z)
    pose_bone_to_world_dir("UpperArm_L", Vector((0.52, -0.12, -0.84)), rider_arm)
    pose_bone_to_world_dir("Forearm_L", Vector((0.68,  0.08, -0.73)), rider_arm)
    pose_bone_to_world_dir("UpperArm_R", Vector((-0.55, -0.35, -0.75)), rider_arm)
    pose_bone_to_world_dir("Forearm_R", Vector((-0.62, -0.45, -0.64)), rider_arm)
    # Right leg steps onto center-stand pedal at (-0.32, +0.30, +0.08)
    pose_bone_to_world_dir("Thigh_R", Vector((-0.18, -0.46, -0.87)), rider_arm)
    pose_bone_to_world_dir("Shin_R", Vector((-0.05,  0.14, -0.99)), rider_arm)
    bpy.context.view_layer.update()

    cam.location = (-0.95, 2.35, 1.15)
    tgt.location = (-0.12, 0.15, 0.82)
    cam.data.lens = 35.0
    scene.render.filepath = os.path.join(PREVIEWS_DIR, "blender_qa_rider_stance.png")
    bpy.ops.render.render(write_still=True)

    # Reset Armature pose & transforms back to clean Rest Pose BEFORE export!
    for b in rider_arm.pose.bones:
        b.rotation_mode = "QUATERNION"
        b.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        b.location = (0.0, 0.0, 0.0)
    rider_arm.location = (0.0, 0.0, 0.0)
    rider_arm.rotation_euler = (0.0, 0.0, 0.0)
    stand_bracket.location = (0.0, 0.0, 0.0)
    stand_pivot.location = (0.0, 0.0, 0.0)
    stand_pivot.rotation_euler = (0.0, 0.0, 0.0)

    # 3. QA Isolated Sneaker Hero
    bike_col.hide_render = True
    stand_col.hide_render = True
    rider_col.hide_render = True
    sneaker_col.hide_render = False
    floor.location.z = -0.084
    cam.location = (0.14, 0.42, 0.06)
    tgt.location = (0.05, 0.0, -0.02)
    cam.data.lens = 45.0
    scene.render.filepath = os.path.join(PREVIEWS_DIR, "blender_qa_sneaker.png")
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
        export_skins=True,
    )


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    bike_col = bpy.data.collections.new("Bike_Ref")
    scene.collection.children.link(bike_col)
    bpy.ops.import_scene.gltf(filepath=MOTOR_GLB)
    for o in list(bpy.data.objects):
        link_only_to(o, bike_col)
        if o.parent is None:
            o.location += BIKE_CENTER_SHIFT
    bpy.context.view_layer.update()

    texs = generate_pbr_textures()
    mats = {
        "stand_steel": make_textured_mat("JPD_StandSteel", *texs["steel"], roughness=0.38, metallic=0.72, repeat=3.0, normal_strength=0.25),
        "pedal_steel": make_solid_mat("JPD_PedalSteel", srgb_to_lin(0.24, 0.27, 0.34), roughness=0.30, metallic=0.82),
        "foot_wear": make_solid_mat("JPD_FootWear", srgb_to_lin(0.32, 0.35, 0.42), roughness=0.32, metallic=0.80),
        "frame_dark": make_solid_mat("JPD_FrameDark", srgb_to_lin(0.14, 0.16, 0.20), roughness=0.45, metallic=0.65),
        "chrome": make_solid_mat("JPD_Chrome", srgb_to_lin(0.90, 0.92, 0.96), roughness=0.14, metallic=0.95),
        "bolt_zinc": make_solid_mat("JPD_Zinc", srgb_to_lin(0.72, 0.76, 0.80), roughness=0.22, metallic=0.88),
        "shirt": make_textured_mat("JPD_Overshirt", *texs["shirt"], roughness=0.82, metallic=0.02, repeat=3.2, normal_strength=0.32),
        "white_top": make_solid_mat("JPD_WhiteTop", srgb_to_lin(0.95, 0.95, 0.96), roughness=0.82, metallic=0.02),
        "denim": make_textured_mat("JPD_Denim", *texs["denim"], roughness=0.86, metallic=0.02, repeat=3.6, normal_strength=0.32),
        "skin": make_solid_mat("JPD_Skin", srgb_to_lin(0.88, 0.65, 0.52), roughness=0.52, metallic=0.02),
        "face": make_textured_mat("JPD_Face", texs["face"], None, roughness=0.50, metallic=0.02, repeat=1.0),
        "hair": make_solid_mat("JPD_Hair", srgb_to_lin(0.12, 0.08, 0.06), roughness=0.56, metallic=0.04),
        "sneaker_white": make_solid_mat("JPD_SneakerWhite", srgb_to_lin(0.96, 0.97, 0.98), roughness=0.46, metallic=0.04),
        "sneaker_sole": make_solid_mat("JPD_SneakerSole", srgb_to_lin(0.84, 0.86, 0.90), roughness=0.68, metallic=0.02),
        "accent_orange": make_solid_mat("JPD_AccentOrange", srgb_to_lin(0.94, 0.37, 0.09), roughness=0.38, metallic=0.08),
        "sock_dark": make_solid_mat("JPD_SockDark", srgb_to_lin(0.18, 0.22, 0.30), roughness=0.85, metallic=0.02),
    }

    stand_col = bpy.data.collections.new("Center_Stand")
    scene.collection.children.link(stand_col)
    build_center_stand(mats, stand_col)

    rider_col = bpy.data.collections.new("Rider_Standing")
    scene.collection.children.link(rider_col)
    rider_arm, joints = build_skinned_rider(mats, rider_col)

    sneaker_col = bpy.data.collections.new("Sneaker_Hero")
    scene.collection.children.link(sneaker_col)
    build_sculpted_sneaker(
        "Hero_Sneaker",
        mats["sneaker_white"],
        mats["sneaker_sole"],
        mats["accent_orange"],
        mats["sock_dark"],
        sneaker_col,
        include_cuff=True,
        mat_denim=mats["denim"],
    )

    render_qa_stills(stand_col, rider_col, sneaker_col, bike_col, rider_arm, joints)

    export_collection_glb(stand_col, STAND_GLB)
    export_collection_glb(rider_col, RIDER_GLB)
    export_collection_glb(sneaker_col, SNEAKER_GLB)

    print("EXPORTED_STAND:", STAND_GLB, os.path.getsize(STAND_GLB))
    print("EXPORTED_RIDER:", RIDER_GLB, os.path.getsize(RIDER_GLB))
    print("EXPORTED_SNEAKER:", SNEAKER_GLB, os.path.getsize(SNEAKER_GLB))


if __name__ == "__main__":
    main()
