"""
build_ep24_blender_assets.py
Builds realistic, richly detailed Blender 4.2.16 LTS PBR 3D assets for EP24
("Cara Angkat Motor Matic Roboh Sendirian"):
  1. blender_pipeline/assets/ep24_side_stand.glb
       - Articulated left side stand (`SideStand_Bracket`, `SideStand_Pivot`) aligned to
         `motor_hero.glb` so deployed foot pad contacts asphalt cleanly at -10.5 deg roll.
  2. blender_pipeline/assets/ep24_biomech_xray.glb
       - Detailed anatomical X-Ray cutaway for S04-S05:
         * `Hunched_Pose_Root`: bent torso shell, sculpted L1-L5 lumbar vertebrae & glowing
           red compressed discs, pelvis, ribs, skull, and thin arm muscles.
         * `Squat_Pose_Root`: athletic squat shell, straight neutral spine, pelvis/femur/tibia,
           and large sculpted Quadriceps/Glute/Hamstring/Calf muscle bundles glowing orange.
  3. blender_pipeline/assets/ep24_keyless_macro.glb
       - High-detail Honda Vario smart-key rotary ignition module (`Keyless_Housing`,
         `Keyless_LED_Ring`, `Keyless_Knob_Pivot`, seat/fuel rocker switch) with 1024px markings.
  4. Fast Cycles CPU+OIDN QA renders (`previews_ep24/blender_qa_*.png`).
"""

import math
import os
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Euler, Matrix

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ASSETS_DIR = os.path.join(ROOT_DIR, "blender_pipeline", "assets")
PREVIEWS_DIR = os.path.join(ROOT_DIR, "previews_ep24")
TEX_CACHE = os.path.join(ROOT_DIR, "blender_pipeline", "assets", "tex_ep24")
MOTOR_GLB = os.path.join(ASSETS_DIR, "motor_hero.glb")
SIDE_STAND_GLB = os.path.join(ASSETS_DIR, "ep24_side_stand.glb")
BIOMECH_GLB = os.path.join(ASSETS_DIR, "ep24_biomech_xray.glb")
KEYLESS_GLB = os.path.join(ASSETS_DIR, "ep24_keyless_macro.glb")

os.makedirs(PREVIEWS_DIR, exist_ok=True)
os.makedirs(TEX_CACHE, exist_ok=True)

BIKE_CENTER_SHIFT = Vector((0.0, -0.0052, 0.0))
# Blender coords for left-side stand hinge under left floorboard edge:
SIDE_STAND_PIVOT_BLENDER = Vector((0.095, 0.165, 0.155))


def srgb_to_lin(r, g, b, a=1.0):
    return (r ** 2.2, g ** 2.2, b ** 2.2, a)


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


def generate_textures():
    size = 512
    yy, xx = np.mgrid[0:size, 0:size]
    rng = np.random.default_rng(2408)

    # 1. Powder-coated satin steel for Side Stand
    sval = np.clip(0.45 + 0.28 * _smooth_periodic_noise(size, 22, rng) + 0.14 * _smooth_periodic_noise(size, 64, rng), 0.0, 1.0)
    steel_col = np.zeros((size, size, 4), dtype=np.uint8)
    steel_col[..., 0] = np.clip(28 + sval * 20, 0, 255).astype(np.uint8)
    steel_col[..., 1] = np.clip(32 + sval * 22, 0, 255).astype(np.uint8)
    steel_col[..., 2] = np.clip(40 + sval * 24, 0, 255).astype(np.uint8)
    steel_col[..., 3] = 255
    img_steel = _save_png_from_rgba(os.path.join(TEX_CACHE, "stand_steel_col.png"), steel_col)
    img_steel_nrm = _save_png_from_rgba(os.path.join(TEX_CACHE, "stand_steel_nrm.png"), _height_to_normal_u8(sval, 1.5))
    img_steel_nrm.colorspace_settings.name = "Non-Color"

    # 2. Muscle fiber texture (striated anatomical pattern)
    striation = 0.5 + 0.25 * np.sin(yy * (2.0 * math.pi * 24.0 / size) + 2.0 * _smooth_periodic_noise(size, 12, rng))
    mval = np.clip(striation + 0.18 * _smooth_periodic_noise(size, 24, rng), 0.0, 1.0)
    mus_col = np.zeros((size, size, 4), dtype=np.uint8)
    mus_col[..., 0] = np.clip(200 + mval * 55, 0, 255).astype(np.uint8)
    mus_col[..., 1] = np.clip(62 + mval * 48, 0, 255).astype(np.uint8)
    mus_col[..., 2] = np.clip(18 + mval * 22, 0, 255).astype(np.uint8)
    mus_col[..., 3] = 255
    img_muscle = _save_png_from_rgba(os.path.join(TEX_CACHE, "muscle_fiber_col.png"), mus_col)
    img_muscle_nrm = _save_png_from_rgba(os.path.join(TEX_CACHE, "muscle_fiber_nrm.png"), _height_to_normal_u8(mval, 2.2))
    img_muscle_nrm.colorspace_settings.name = "Non-Color"

    # 3. Matte textured dashboard ABS plastic for Keyless bezel
    abs_n = np.clip(0.5 + 0.35 * rng.normal(0.0, 0.22, (size, size)) + 0.15 * _smooth_periodic_noise(size, 48, rng), 0.0, 1.0)
    abs_col = np.zeros((size, size, 4), dtype=np.uint8)
    abs_col[..., 0] = np.clip(24 + abs_n * 14, 0, 255).astype(np.uint8)
    abs_col[..., 1] = np.clip(27 + abs_n * 15, 0, 255).astype(np.uint8)
    abs_col[..., 2] = np.clip(34 + abs_n * 18, 0, 255).astype(np.uint8)
    abs_col[..., 3] = 255
    img_abs = _save_png_from_rgba(os.path.join(TEX_CACHE, "dash_abs_col.png"), abs_col)
    img_abs_nrm = _save_png_from_rgba(os.path.join(TEX_CACHE, "dash_abs_nrm.png"), _height_to_normal_u8(abs_n, 1.3))
    img_abs_nrm.colorspace_settings.name = "Non-Color"

    # 4. Crisp 1024x1024 Keyless Bezel Dial Markings ("O", "SEAT", "I", "IGNITION") using PIL if available, else numpy
    dsize = 1024
    dial_arr = np.zeros((dsize, dsize, 4), dtype=np.uint8)
    dial_arr[..., 0] = 28
    dial_arr[..., 1] = 31
    dial_arr[..., 2] = 38
    dial_arr[..., 3] = 255
    try:
        from PIL import Image, ImageDraw, ImageFont
        im = Image.fromarray(dial_arr, mode="RGBA")
        dr = ImageDraw.Draw(im)
        cx, cy = dsize // 2, dsize // 2
        # Subtle concentric ring around knob recess
        dr.ellipse((cx - 340, cy - 340, cx + 340, cy + 340), outline=(90, 98, 114, 255), width=4)
        dr.ellipse((cx - 260, cy - 260, cx + 260, cy + 260), outline=(65, 72, 86, 255), width=3)
        try:
            f_lg = ImageFont.truetype("C:/Windows/Fonts/seguisb.ttf", 58)
            f_md = ImageFont.truetype("C:/Windows/Fonts/seguisb.ttf", 40)
        except Exception:
            f_lg = ImageFont.load_default()
            f_md = ImageFont.load_default()
        # Markings along upper-left & top arc around knob
        # O (OFF) at top-left (-42 deg), SEAT at (-16 deg), I (ON) at (+16 deg)
        dr.text((220, 225), "O", fill=(235, 240, 248, 255), font=f_lg, anchor="mm")
        dr.text((220, 275), "OFF", fill=(160, 172, 192, 255), font=f_md, anchor="mm")
        dr.text((385, 130), "SEAT", fill=(225, 232, 244, 255), font=f_md, anchor="mm")
        dr.text((585, 118), "I", fill=(70, 210, 255, 255), font=f_lg, anchor="mm")
        dr.text((585, 168), "ON", fill=(70, 210, 255, 255), font=f_md, anchor="mm")
        # Tick marks
        for ang_deg, col in [(-132, (235, 240, 248, 255)), (-108, (225, 232, 244, 255)), (-78, (70, 210, 255, 255))]:
            rad = math.radians(ang_deg)
            x1, y1 = cx + 290 * math.cos(rad), cy + 290 * math.sin(rad)
            x2, y2 = cx + 332 * math.cos(rad), cy + 332 * math.sin(rad)
            dr.line((x1, y1, x2, y2), fill=col, width=8)
        dial_arr = np.array(im, dtype=np.uint8)
    except Exception:
        pass
    img_dial = _save_png_from_rgba(os.path.join(TEX_CACHE, "keyless_dial_col.png"), dial_arr)

    return {
        "steel": (img_steel, img_steel_nrm),
        "muscle": (img_muscle, img_muscle_nrm),
        "abs": (img_abs, img_abs_nrm),
        "dial": img_dial,
    }


def make_textured_mat(name, img_col, img_nrm=None, roughness=0.65, metallic=0.1, repeat=1.0, normal_strength=0.3, emissive_rgba=None, emissive_strength=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emissive_rgba is not None and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = emissive_rgba
        bsdf.inputs["Emission Strength"].default_value = emissive_strength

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


def make_solid_mat(name, rgba, roughness=0.45, metallic=0.08, emissive_rgba=None, emissive_strength=0.0, alpha=1.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if alpha < 0.99:
        bsdf.inputs["Alpha"].default_value = alpha
        mat.blend_method = "BLEND"
    if emissive_rgba is not None and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = emissive_rgba
        bsdf.inputs["Emission Strength"].default_value = emissive_strength
    return mat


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


def assign_planar_top_uvs(obj, half_span=0.048):
    mesh = obj.data
    if not mesh.uv_layers:
        mesh.uv_layers.new(name="UVMap")
    uv_layer = mesh.uv_layers.active
    for poly in mesh.polygons:
        for li in poly.loop_indices:
            co = mesh.vertices[mesh.loops[li].vertex_index].co
            u = (co.x / (2.0 * half_span)) + 0.5
            v = (co.y / (2.0 * half_span)) + 0.5
            uv_layer.data[li].uv = (u, v)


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


def fuse_and_smooth(parts, new_name, mat, voxel_size=0.007, smooth_iters=4, col=None):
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
    assign_cubic_uvs(obj, scale=2.6)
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
# 1. Asset 1: Articulated Realistic Left Side Stand (`ep24_side_stand.glb`)
# ---------------------------------------------------------------------------
def build_side_stand(mats, col):
    """
    Built in pivot-local coords (0, 0, 0).
    In Blender space (+X forward, +Y left, +Z up):
      When tucked (rot=(0,0,0)), leg extends along -X (-0.195, +0.02, -0.01).
      When deployed via quaternion in Three.js/Blender toward (-0.085, +0.140, -0.0985),
      the chamfered foot pad rests flush on asphalt when bike rolls -10.5 deg left!
    """
    bracket = bpy.data.objects.new("SideStand_Bracket", None)
    col.objects.link(bracket)

    # Clevis bracket + pivot bolt
    add_bevel_box("SS_Clevis", (0.0, 0.0, 0.012), (0.044, 0.036, 0.038), 0.003, mats["frame_dark"], col, parent=bracket)
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.0085, depth=0.052, location=(0.0, 0.0, 0.0))
    bolt = bpy.context.active_object
    bolt.name = "SS_PivotBolt"
    bolt.rotation_euler = (math.pi / 2.0, 0.0, 0.0)
    bpy.ops.object.transform_apply(rotation=True)
    bpy.ops.object.shade_smooth()
    bolt.data.materials.append(mats["chrome"])
    link_only_to(bolt, col)
    bolt.parent = bracket

    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.013, depth=0.009, location=(0.0, 0.028, 0.0))
    nut = bpy.context.active_object
    nut.name = "SS_PivotNut"
    nut.rotation_euler = (math.pi / 2.0, 0.0, 0.0)
    bpy.ops.object.transform_apply(rotation=True)
    nut.data.materials.append(mats["zinc"])
    link_only_to(nut, col)
    nut.parent = bracket

    # Articulated pivot extending along -X in tucked local rest pose (length ~0.191m)
    pivot = bpy.data.objects.new("SideStand_Pivot", None)
    col.objects.link(pivot)

    leg_pts = [
        Vector((0.0, 0.0, 0.0)),
        Vector((-0.025, 0.004, 0.0)),
        Vector((-0.085, 0.010, -0.002)),
        Vector((-0.150, 0.012, -0.004)),
        Vector((-0.184, 0.010, -0.004)),
    ]
    leg = build_loft_tube("SS_Leg", leg_pts, [0.016, 0.015, 0.0125, 0.011, 0.010], [0.014, 0.013, 0.011, 0.010, 0.0095], segs=18, col=col)
    leg.data.materials.clear()
    leg.data.materials.append(mats["stand_steel"])
    leg.parent = pivot

    # Flat chamfered foot pad at end (-0.191, 0.010, -0.004) oriented perpendicular to leg axis
    foot = add_bevel_box(
        "SS_FootPad",
        (-0.189, 0.010, -0.004),
        (0.010, 0.044, 0.056),
        0.003,
        mats["foot_wear"],
        col,
        parent=pivot,
        rot_euler=(0.0, 0.14, 0.0),
    )

    # Boot toe-tang hook protruding gently outward (+Y/+Z in tucked local)
    tang_pts = [
        Vector((-0.135, 0.010, -0.004)),
        Vector((-0.148, 0.036, 0.018)),
        Vector((-0.156, 0.048, 0.028)),
    ]
    tang = build_loft_tube("SS_ToeTang", tang_pts, [0.0055, 0.005, 0.0045], segs=12, col=col)
    tang.data.materials.clear()
    tang.data.materials.append(mats["stand_steel"])
    tang.parent = pivot

    # Return spring
    sp_pts = []
    p0 = Vector((-0.018, -0.014, 0.016))
    p1 = Vector((-0.105, -0.004, -0.006))
    axis = (p1 - p0).normalized()
    u = Vector((0, 0, 1)).cross(axis).normalized()
    v = axis.cross(u).normalized()
    for i in range(72):
        t = i / 71.0
        ang = t * 9 * 2.0 * math.pi
        r = 0.0068 if 0.08 < t < 0.92 else 0.0022
        sp_pts.append(p0.lerp(p1, t) + u * (math.cos(ang) * r) + v * (math.sin(ang) * r))
    sp = build_loft_tube("SS_Spring", sp_pts, [0.0018] * len(sp_pts), segs=8, col=col)
    sp.data.materials.clear()
    sp.data.materials.append(mats["chrome"])
    sp.parent = pivot

    return bracket, pivot


# ---------------------------------------------------------------------------
# 2. Asset 2: Detailed Biomechanical X-Ray Cutaway (`ep24_biomech_xray.glb`)
# ---------------------------------------------------------------------------
def _make_sphere_part(name, loc, scale_xyz, mat, col):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=1.0, location=(0, 0, 0))
    o = bpy.context.active_object
    o.name = name
    o.scale = scale_xyz
    bpy.ops.object.transform_apply(scale=True)
    bpy.ops.object.shade_smooth()
    o.location = loc
    o.data.materials.append(mat)
    link_only_to(o, col)
    return o


def _build_vertebra_stack(prefix, spine_pts, stress_indices, mat_bone, mat_disc_safe, mat_disc_red, col, parent):
    objs = []
    n = len(spine_pts)
    for i in range(n):
        p = spine_pts[i]
        tan = (spine_pts[min(n - 1, i + 1)] - spine_pts[max(0, i - 1)]).normalized()
        q = Vector((0, 0, 1)).rotation_difference(tan)
        # Vertebral cylinder body
        bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.028 - 0.005 * (i / n), depth=0.024, location=(0, 0, 0))
        v_obj = bpy.context.active_object
        v_obj.name = f"{prefix}_Vert_{i}"
        bev = v_obj.modifiers.new("Bev", type="BEVEL")
        bev.width = 0.004
        bev.segments = 2
        bpy.ops.object.modifier_apply(modifier=bev.name)
        bpy.ops.object.shade_smooth()
        v_obj.rotation_mode = "QUATERNION"
        v_obj.rotation_quaternion = q
        v_obj.location = p
        v_obj.data.materials.append(mat_disc_red if i in stress_indices else mat_bone)
        link_only_to(v_obj, col)
        v_obj.parent = parent
        objs.append(v_obj)

        # Spinous process protruding posteriorly (-X in local forward +X)
        sp_pos = p + q @ Vector((-0.030, 0.0, -0.004))
        sp = add_bevel_box(f"{prefix}_Spinous_{i}", sp_pos, (0.026, 0.010, 0.012), 0.002, mat_disc_red if i in stress_indices else mat_bone, col, parent=parent)
        sp.rotation_mode = "QUATERNION"
        sp.rotation_quaternion = q
        objs.append(sp)

        # Intervertebral disc
        if i < n - 1:
            p_mid = p.lerp(spine_pts[i + 1], 0.5)
            is_bad = (i in stress_indices) or ((i + 1) in stress_indices)
            bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.029 - 0.005 * (i / n), depth=0.011, location=(0, 0, 0))
            d_obj = bpy.context.active_object
            d_obj.name = f"{prefix}_Disc_{i}"
            bpy.ops.object.shade_smooth()
            d_obj.rotation_mode = "QUATERNION"
            d_obj.rotation_quaternion = q
            d_obj.location = p_mid
            d_obj.data.materials.append(mat_disc_red if is_bad else mat_disc_safe)
            link_only_to(d_obj, col)
            d_obj.parent = parent
            objs.append(d_obj)
    return objs


def build_biomech_xray(mats, col):
    """
    Two clean anatomical X-Ray assemblies inside one GLB:
      1. `Hunched_Pose_Root` (X-Ray S04: hunched over pulling, red lumbar stress L1-L5)
      2. `Squat_Pose_Root`   (X-Ray S05: straight-back athletic squat, glowing orange quads/glutes)
    Both sit grounded at Z = 0 in Blender space (+X Forward, +Y Left, +Z Up).
    """
    # --- A. HUNCHED POSE (Bending forward ~52 deg at hip, strained lumbar curve) ---
    h_root = bpy.data.objects.new("Hunched_Pose_Root", None)
    col.objects.link(h_root)

    # Outer translucent shell (fused smoothly for crisp glass silhouette)
    h_torso_pts = [
        Vector((-0.02, 0.0, 0.85)),
        Vector((0.08, 0.0, 0.96)),
        Vector((0.23, 0.0, 1.07)),
        Vector((0.40, 0.0, 1.14)),
        Vector((0.52, 0.0, 1.17)),
    ]
    h_shell_parts = []
    h_shell_parts.append(build_loft_tube("HS_Torso", h_torso_pts, [0.13, 0.115, 0.125, 0.145, 0.08], [0.16, 0.135, 0.155, 0.185, 0.07], segs=22, col=col))
    h_shell_parts.append(_make_sphere_part("HS_Head", Vector((0.63, 0.0, 1.18)), (0.105, 0.090, 0.115), mats["xray_shell"], col))
    for sy in (1.0, -1.0):
        h_shell_parts.append(build_loft_tube(
            f"HS_Leg_{sy}",
            [Vector((-0.02, sy * 0.10, 0.85)), Vector((0.02, sy * 0.11, 0.46)), Vector((0.0, sy * 0.11, 0.02))],
            [0.082, 0.056, 0.044], segs=18, col=col
        ))
        h_shell_parts.append(build_loft_tube(
            f"HS_Arm_{sy}",
            [Vector((0.44, sy * 0.18, 1.14)), Vector((0.47, sy * 0.21, 0.86)), Vector((0.52, sy * 0.18, 0.56))],
            [0.044, 0.036, 0.030], segs=16, col=col
        ))
    h_shell = fuse_and_smooth(h_shell_parts, "Body_Shell_Hunched", mats["xray_shell"], voxel_size=0.011, smooth_iters=3, col=col)
    h_shell.parent = h_root

    # Hunched Spine (lumbar curve heavily stressed in red at indices 0..4!)
    h_spine_pts = [
        Vector((-0.03, 0.0, 0.86)),
        Vector((0.01, 0.0, 0.91)),
        Vector((0.06, 0.0, 0.96)),
        Vector((0.12, 0.0, 1.00)),
        Vector((0.18, 0.0, 1.04)),
        Vector((0.25, 0.0, 1.08)),
        Vector((0.32, 0.0, 1.11)),
        Vector((0.39, 0.0, 1.14)),
        Vector((0.46, 0.0, 1.16)),
        Vector((0.53, 0.0, 1.18)),
    ]
    _build_vertebra_stack("H_Spine", h_spine_pts, {0, 1, 2, 3, 4}, mats["bone_ivory"], mats["disc_cyan"], mats["stress_red"], col, h_root)

    # Lumbar warning halo rings around L3-L4
    for ri, r_rad in enumerate([0.14, 0.20]):
        bpy.ops.mesh.primitive_torus_add(major_radius=r_rad, minor_radius=0.006, major_segments=36, minor_segments=10, location=(0.06, 0.0, 0.96))
        ring = bpy.context.active_object
        ring.name = f"Lumbar_StressRing_{ri}"
        ring.rotation_euler = (0.0, math.radians(42.0), 0.0)
        bpy.ops.object.transform_apply(rotation=True)
        ring.data.materials.append(mats["stress_red"])
        link_only_to(ring, col)
        ring.parent = h_root

    # Pelvis & Leg Bones + Thin Arm Muscles (dimmed to highlight small arm mass)
    pelvis_h = add_bevel_box("H_Pelvis", (-0.02, 0.0, 0.85), (0.10, 0.22, 0.08), 0.025, mats["bone_ivory"], col, parent=h_root)
    for sy in (1.0, -1.0):
        f_pts = [Vector((-0.02, sy * 0.10, 0.84)), Vector((0.02, sy * 0.11, 0.46))]
        fb = build_loft_tube(f"H_Femur_{sy}", f_pts, [0.022, 0.020], segs=14, col=col)
        fb.data.materials.clear(); fb.data.materials.append(mats["bone_ivory"]); fb.parent = h_root
        tb = build_loft_tube(f"H_Tibia_{sy}", [Vector((0.02, sy * 0.11, 0.45)), Vector((0.0, sy * 0.11, 0.04))], [0.018, 0.015], segs=14, col=col)
        tb.data.materials.clear(); tb.data.materials.append(mats["bone_ivory"]); tb.parent = h_root
        # Small strained arm biceps/forearms
        arm_m = build_loft_tube(
            f"H_ArmMuscle_{sy}",
            [Vector((0.44, sy * 0.18, 1.13)), Vector((0.46, sy * 0.20, 0.97)), Vector((0.48, sy * 0.20, 0.84)), Vector((0.52, sy * 0.18, 0.62))],
            [0.022, 0.032, 0.024, 0.018], segs=16, col=col
        )
        arm_m.data.materials.clear(); arm_m.data.materials.append(mats["arm_strain"]); arm_m.parent = h_root

    # --- B. SQUAT POSE (Straight Neutral Spine, Large Hero Quadriceps & Glutes) ---
    s_root = bpy.data.objects.new("Squat_Pose_Root", None)
    col.objects.link(s_root)

    s_shell_parts = []
    # Straight upright torso angled ~16 deg forward, knees deeply bent forward (+X)
    s_torso_pts = [
        Vector((-0.14, 0.0, 0.56)),
        Vector((-0.10, 0.0, 0.72)),
        Vector((-0.06, 0.0, 0.88)),
        Vector((-0.02, 0.0, 1.05)),
        Vector((0.01, 0.0, 1.14)),
    ]
    s_shell_parts.append(build_loft_tube("SS_Torso", s_torso_pts, [0.13, 0.115, 0.125, 0.145, 0.08], [0.16, 0.135, 0.155, 0.185, 0.07], segs=22, col=col))
    s_shell_parts.append(_make_sphere_part("SS_Head", Vector((0.03, 0.0, 1.25)), (0.105, 0.090, 0.115), mats["xray_shell"], col))
    for sy in (1.0, -1.0):
        s_shell_parts.append(build_loft_tube(
            f"SS_Leg_{sy}",
            [Vector((-0.14, sy * 0.13, 0.56)), Vector((0.18, sy * 0.15, 0.41)), Vector((0.06, sy * 0.14, 0.02))],
            [0.098, 0.064, 0.046], segs=20, col=col
        ))
        s_shell_parts.append(build_loft_tube(
            f"SS_Arm_{sy}",
            [Vector((-0.02, sy * 0.18, 1.03)), Vector((-0.08, sy * 0.21, 0.78)), Vector((-0.14, sy * 0.18, 0.56))],
            [0.042, 0.034, 0.028], segs=16, col=col
        ))
    s_shell = fuse_and_smooth(s_shell_parts, "Body_Shell_Squat", mats["xray_shell"], voxel_size=0.011, smooth_iters=3, col=col)
    s_shell.parent = s_root

    # Straight Neutral Spine (cool cyan/safe!)
    s_spine_pts = [
        Vector((-0.15, 0.0, 0.57)) + Vector((0.015, 0.0, 0.056)) * i
        for i in range(10)
    ]
    _build_vertebra_stack("S_Spine", s_spine_pts, set(), mats["bone_ivory"], mats["disc_cyan"], mats["stress_red"], col, s_root)
    add_bevel_box("S_Pelvis", (-0.14, 0.0, 0.56), (0.10, 0.24, 0.08), 0.025, mats["bone_ivory"], col, parent=s_root)

    # HERO SCULPTED QUADRICEPS + HAMSTRINGS + GLUTES + CALVES (Glowing Orange Muscle Power!)
    for sy in (1.0, -1.0):
        # Femur & Tibia core bones
        fb = build_loft_tube(f"S_Femur_{sy}", [Vector((-0.13, sy * 0.12, 0.55)), Vector((0.17, sy * 0.14, 0.41))], [0.021, 0.019], segs=14, col=col)
        fb.data.materials.clear(); fb.data.materials.append(mats["bone_ivory"]); fb.parent = s_root
        tb = build_loft_tube(f"S_Tibia_{sy}", [Vector((0.17, sy * 0.14, 0.40)), Vector((0.06, sy * 0.14, 0.04))], [0.018, 0.015], segs=14, col=col)
        tb.data.materials.clear(); tb.data.materials.append(mats["bone_ivory"]); tb.parent = s_root

        # Quadriceps bellies (Rectus Femoris + Vastus Lateralis + Gluteus + Calf)
        quad_rf = build_loft_tube(
            f"S_QuadRF_{sy}",
            [Vector((-0.09, sy * 0.12, 0.60)), Vector((0.03, sy * 0.135, 0.54)), Vector((0.15, sy * 0.14, 0.44))],
            [0.030, 0.056, 0.030], [0.028, 0.048, 0.024], segs=18, col=col
        )
        quad_vl = build_loft_tube(
            f"S_QuadVL_{sy}",
            [Vector((-0.11, sy * 0.15, 0.57)), Vector((0.02, sy * 0.175, 0.49)), Vector((0.15, sy * 0.16, 0.42))],
            [0.026, 0.046, 0.024], [0.026, 0.042, 0.022], segs=18, col=col
        )
        glute = _make_sphere_part(
            f"S_Glute_{sy}",
            Vector((-0.18, sy * 0.11, 0.57)),
            (0.068, 0.072, 0.078),
            mats["muscle_power"],
            col,
        )
        calf = build_loft_tube(
            f"S_Calf_{sy}",
            [Vector((0.14, sy * 0.14, 0.37)), Vector((0.09, sy * 0.14, 0.25)), Vector((0.05, sy * 0.14, 0.09))],
            [0.024, 0.042, 0.020], segs=16, col=col
        )
        mus_fused = fuse_and_smooth([quad_rf, quad_vl, glute, calf], f"Quads_Power_{sy}", mats["muscle_power"], voxel_size=0.008, smooth_iters=3, col=col)
        mus_fused.parent = s_root

    return h_root, s_root


# ---------------------------------------------------------------------------
# 3. Asset 3: High-Detail Macro Keyless Ignition Knob (`ep24_keyless_macro.glb`)
# ---------------------------------------------------------------------------
def build_keyless_macro(mats, col):
    """
    Honda Vario smart-key ignition bezel + LED halo + brushed rotary knob (`Knob_Pivot`).
    Origin centered on rotary knob axis (Z up).
    """
    root = bpy.data.objects.new("Keyless_Root", None)
    col.objects.link(root)

    # Outer dashboard housing
    housing = add_bevel_box("Keyless_Housing", (0.010, 0.0, -0.012), (0.112, 0.106, 0.020), 0.005, mats["dash_abs"], col, parent=root)

    # Dial face plate with printed ON / SEAT / OFF markings
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.042, depth=0.004, location=(0.0, 0.0, -0.001))
    dial = bpy.context.active_object
    dial.name = "Keyless_DialPlate"
    bpy.ops.object.shade_smooth()
    assign_planar_top_uvs(dial, half_span=0.045)
    dial.data.materials.append(mats["dial_plate"])
    link_only_to(dial, col)
    dial.parent = root

    # Raised metallic collar ring
    bpy.ops.mesh.primitive_torus_add(major_radius=0.029, minor_radius=0.0032, major_segments=48, minor_segments=14, location=(0.0, 0.0, 0.002))
    collar = bpy.context.active_object
    collar.name = "Keyless_Collar"
    collar.data.materials.append(mats["gunmetal"])
    link_only_to(collar, col)
    collar.parent = root

    # Recessed Blue LED Ring (glows when ON, turns off when turned to OFF!)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.0245, minor_radius=0.0022, major_segments=48, minor_segments=12, location=(0.0, 0.0, 0.0015))
    led = bpy.context.active_object
    led.name = "Keyless_LED_Ring"
    led.data.materials.append(mats["led_blue"])
    link_only_to(led, col)
    led.parent = root

    # Adjacent SEAT / FUEL dual rocker switch on right (+X)
    rocker = add_bevel_box("Keyless_SeatFuelRocker", (0.044, 0.0, 0.001), (0.022, 0.046, 0.010), 0.002, mats["dash_abs"], col, parent=root)
    add_bevel_box("Keyless_RockerGroove", (0.044, 0.0, 0.0062), (0.018, 0.002, 0.0015), 0.0005, mats["frame_dark"], col, parent=root)

    # Articulated Rotary Knob Pivot (`Knob_Pivot`)
    knob_pivot = bpy.data.objects.new("Knob_Pivot", None)
    col.objects.link(knob_pivot)
    knob_pivot.parent = root

    # Base drum
    bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=0.021, depth=0.012, location=(0.0, 0.0, 0.006))
    drum = bpy.context.active_object
    drum.name = "Knob_Drum"
    bev = drum.modifiers.new("Bev", type="BEVEL"); bev.width = 0.0018; bev.segments = 2
    bpy.ops.object.modifier_apply(modifier=bev.name)
    bpy.ops.object.shade_smooth()
    drum.data.materials.append(mats["gunmetal"])
    link_only_to(drum, col)
    drum.parent = knob_pivot

    # Sculpted thumb wing (aligned along +X when at 0 deg; rotates cleanly!)
    wing = add_bevel_box("Knob_Wing", (0.0, 0.0, 0.016), (0.044, 0.014, 0.014), 0.0025, mats["gunmetal"], col, parent=knob_pivot)
    # Brushed chrome pointer bar + orange indicator dot on front end
    add_bevel_box("Knob_ChromeStrip", (0.0, 0.0, 0.0235), (0.036, 0.005, 0.0022), 0.0008, mats["chrome"], col, parent=knob_pivot)
    add_bevel_box("Knob_PointerTip", (0.017, 0.0, 0.0238), (0.006, 0.006, 0.0025), 0.0008, mats["accent_orange"], col, parent=knob_pivot)

    return root, knob_pivot


# ---------------------------------------------------------------------------
# 4. Fast Cycles QA Renders
# ---------------------------------------------------------------------------
def render_qa(stand_col, biomech_col, keyless_col, bike_col, ss_bracket, ss_pivot, h_root, s_root, knob_pivot):
    print("[JPD] Rendering 3 EP24 QA stills (Cycles CPU + OIDN)...", flush=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 12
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
    bg.inputs["Color"].default_value = (0.55, 0.64, 0.76, 1.0)
    bg.inputs["Strength"].default_value = 1.0

    bpy.ops.object.light_add(type="AREA", location=(-1.4, 2.4, 2.2))
    key = bpy.context.active_object
    key.data.energy = 280.0
    key.data.size = 2.2

    bpy.ops.object.light_add(type="AREA", location=(1.8, -1.6, 1.6))
    fill = bpy.context.active_object
    fill.data.energy = 120.0
    fill.data.size = 1.8

    bpy.ops.mesh.primitive_plane_add(size=10.0, location=(0.0, 0.0, 0.0))
    floor = bpy.context.active_object
    floor.data.materials.append(make_solid_mat("QA_Floor", srgb_to_lin(0.20, 0.22, 0.26), roughness=0.72))

    bpy.ops.object.camera_add(location=(-0.5, 1.5, 0.4))
    cam = bpy.context.active_object
    scene.camera = cam
    tgt = bpy.data.objects.new("QA_Tgt", None)
    scene.collection.objects.link(tgt)
    con = cam.constraints.new("TRACK_TO")
    con.target = tgt
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"

    # QA 1: Left Side Stand mounted under Vario rolled -10.5 deg!
    bike_roll_root = bpy.data.objects.new("QA_BikeRoll", None)
    scene.collection.objects.link(bike_roll_root)
    for o in bike_col.objects:
        if o.parent is None:
            o.parent = bike_roll_root
        if o.name == "Object_147":
            o.hide_render = True
    ss_bracket.parent = bike_roll_root
    ss_pivot.parent = bike_roll_root
    ss_bracket.location = SIDE_STAND_PIVOT_BLENDER
    ss_pivot.location = SIDE_STAND_PIVOT_BLENDER
    # Rotate (-0.191, 0, 0) -> (-0.085, +0.140, -0.0985)
    d_from = Vector((-1.0, 0.0, 0.0))
    d_to = Vector((-0.085, 0.140, -0.0985)).normalized()
    ss_pivot.rotation_mode = "QUATERNION"
    ss_pivot.rotation_quaternion = d_from.rotation_difference(d_to)
    bike_roll_root.rotation_euler = (math.radians(-10.5), 0.0, 0.0)

    stand_col.hide_render = False
    biomech_col.hide_render = True
    keyless_col.hide_render = True
    cam.location = (-0.55, 1.25, 0.35)
    tgt.location = (0.0, 0.16, 0.16)
    cam.data.lens = 36.0
    scene.render.filepath = os.path.join(PREVIEWS_DIR, "blender_qa_sidestand.png")
    bpy.ops.render.render(write_still=True)

    # Reset side stand & bike hierarchy
    bike_roll_root.rotation_euler = (0.0, 0.0, 0.0)
    ss_bracket.parent = None
    ss_pivot.parent = None
    link_only_to(ss_bracket, stand_col)
    link_only_to(ss_pivot, stand_col)
    ss_bracket.location = (0, 0, 0)
    ss_pivot.location = (0, 0, 0)
    ss_pivot.rotation_quaternion = (1, 0, 0, 0)
    bike_col.hide_render = True
    stand_col.hide_render = True

    # QA 2: Biomech X-Ray (Hunched + Squat side-by-side)
    biomech_col.hide_render = False
    bg.inputs["Color"].default_value = (0.04, 0.025, 0.14, 1.0)
    h_root.location = (0.0, 0.45, 0.0)
    s_root.location = (0.0, -0.45, 0.0)
    cam.location = (1.65, 2.15, 0.95)
    tgt.location = (0.08, 0.0, 0.72)
    cam.data.lens = 38.0
    scene.render.filepath = os.path.join(PREVIEWS_DIR, "blender_qa_biomech.png")
    bpy.ops.render.render(write_still=True)
    h_root.location = (0.0, 0.0, 0.0)
    s_root.location = (0.0, 0.0, 0.0)
    biomech_col.hide_render = True

    # QA 3: Keyless Macro Knob
    keyless_col.hide_render = False
    bg.inputs["Color"].default_value = (0.12, 0.15, 0.22, 1.0)
    knob_pivot.rotation_euler = (0.0, 0.0, math.radians(78.0))
    cam.location = (0.02, -0.14, 0.15)
    tgt.location = (0.01, 0.0, 0.0)
    cam.data.lens = 50.0
    scene.render.filepath = os.path.join(PREVIEWS_DIR, "blender_qa_keyless.png")
    bpy.ops.render.render(write_still=True)
    knob_pivot.rotation_euler = (0.0, 0.0, 0.0)

    for o in (key, fill, floor, cam, tgt, bike_roll_root):
        if o and o.name in bpy.data.objects:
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

    texs = generate_textures()
    mats = {
        "stand_steel": make_textured_mat("JPD_SS_Steel", *texs["steel"], roughness=0.38, metallic=0.75, repeat=3.0, normal_strength=0.25),
        "foot_wear": make_solid_mat("JPD_SS_Foot", srgb_to_lin(0.32, 0.35, 0.42), roughness=0.32, metallic=0.80),
        "frame_dark": make_solid_mat("JPD_FrameDark", srgb_to_lin(0.14, 0.16, 0.20), roughness=0.45, metallic=0.65),
        "chrome": make_solid_mat("JPD_Chrome", srgb_to_lin(0.90, 0.92, 0.96), roughness=0.14, metallic=0.95),
        "zinc": make_solid_mat("JPD_Zinc", srgb_to_lin(0.72, 0.76, 0.80), roughness=0.22, metallic=0.88),
        "xray_shell": make_solid_mat("JPD_XRayShell", srgb_to_lin(0.28, 0.46, 0.92, 0.22), roughness=0.24, metallic=0.05, alpha=0.22),
        "bone_ivory": make_solid_mat("JPD_BoneIvory", srgb_to_lin(0.86, 0.88, 0.96), roughness=0.36, metallic=0.04, emissive_rgba=srgb_to_lin(0.55, 0.65, 0.95), emissive_strength=0.25),
        "disc_cyan": make_solid_mat("JPD_DiscCyan", srgb_to_lin(0.12, 0.78, 0.96), roughness=0.25, metallic=0.05, emissive_rgba=srgb_to_lin(0.10, 0.80, 1.00), emissive_strength=0.95),
        "stress_red": make_solid_mat("JPD_StressRed", srgb_to_lin(0.95, 0.12, 0.26), roughness=0.22, metallic=0.05, emissive_rgba=srgb_to_lin(1.00, 0.14, 0.28), emissive_strength=2.2),
        "arm_strain": make_solid_mat("JPD_ArmStrain", srgb_to_lin(0.76, 0.24, 0.34), roughness=0.42, metallic=0.04, emissive_rgba=srgb_to_lin(0.85, 0.22, 0.32), emissive_strength=0.45),
        "muscle_power": make_textured_mat("JPD_MusclePower", *texs["muscle"], roughness=0.35, metallic=0.04, repeat=4.0, normal_strength=0.4, emissive_rgba=srgb_to_lin(0.95, 0.36, 0.08), emissive_strength=1.15),
        "dash_abs": make_textured_mat("JPD_DashABS", *texs["abs"], roughness=0.68, metallic=0.05, repeat=3.0, normal_strength=0.3),
        "dial_plate": make_textured_mat("JPD_KeylessDial", texs["dial"], None, roughness=0.48, metallic=0.05, repeat=1.0),
        "gunmetal": make_solid_mat("JPD_Gunmetal", srgb_to_lin(0.24, 0.27, 0.32), roughness=0.28, metallic=0.88),
        "led_blue": make_solid_mat("JPD_KeylessLED", srgb_to_lin(0.05, 0.72, 1.0), roughness=0.18, metallic=0.05, emissive_rgba=srgb_to_lin(0.05, 0.72, 1.0), emissive_strength=3.2),
        "accent_orange": make_solid_mat("JPD_AccentOrange", srgb_to_lin(0.94, 0.37, 0.09), roughness=0.34, metallic=0.10),
    }

    stand_col = bpy.data.collections.new("EP24_SideStand")
    scene.collection.children.link(stand_col)
    ss_bracket, ss_pivot = build_side_stand(mats, stand_col)

    biomech_col = bpy.data.collections.new("EP24_BiomechXRay")
    scene.collection.children.link(biomech_col)
    h_root, s_root = build_biomech_xray(mats, biomech_col)

    keyless_col = bpy.data.collections.new("EP24_KeylessMacro")
    scene.collection.children.link(keyless_col)
    k_root, knob_pivot = build_keyless_macro(mats, keyless_col)

    render_qa(stand_col, biomech_col, keyless_col, bike_col, ss_bracket, ss_pivot, h_root, s_root, knob_pivot)

    export_collection_glb(stand_col, SIDE_STAND_GLB)
    export_collection_glb(biomech_col, BIOMECH_GLB)
    export_collection_glb(keyless_col, KEYLESS_GLB)

    print("EXPORTED_SIDESTAND:", SIDE_STAND_GLB, os.path.getsize(SIDE_STAND_GLB))
    print("EXPORTED_BIOMECH:", BIOMECH_GLB, os.path.getsize(BIOMECH_GLB))
    print("EXPORTED_KEYLESS:", KEYLESS_GLB, os.path.getsize(KEYLESS_GLB))


if __name__ == "__main__":
    main()
