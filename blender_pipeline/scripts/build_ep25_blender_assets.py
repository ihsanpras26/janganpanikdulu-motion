"""
build_ep25_blender_assets.py
Builds realistic, studio-grade Blender 4.2.16 LTS PBR 3D assets for EP25
("HP Kecemplung Air Jangan Dimasukin ke Beras"):
  Scale: 1 Blender unit = 10 cm (smartphone = 0.76 x 0.084 x 1.56 units).
  Orientation: Blender -Y = Front (Three.js +Z), Blender +Z = Up (Three.js +Y).

Exports 5 modular GLB files:
  1. blender_pipeline/assets/ep25_phone_teardown.glb
     - Phone_Frame, Phone_BackGlass, Phone_FrontGlass, Phone_ScreenSurface (planar UV 0..1),
       Phone_RubberSeal, Phone_InternalPCB, Phone_InternalBattery, Phone_SimTray,
       Phone_Case, Phone_USBC_Shell
  2. blender_pipeline/assets/ep25_rice_bowl.glb
     - RiceBowl_Body, Rice_Mound_Base, Rice_Grain_Single
  3. blender_pipeline/assets/ep25_hairdryer.glb
     - Dryer_Root (Body, Handle, Nozzle, HeatCoil, IntakeGrille, Switch)
  4. blender_pipeline/assets/ep25_desk_fan.glb
     - Fan_Base, Fan_Neck, Fan_MotorHousing, Fan_CageBack, Fan_CageFront, Fan_Blades (pivoted!)
  5. blender_pipeline/assets/ep25_accessories.glb
     - USB_Cable_Plug, Cotton_Bud, Palm_Hand

Also renders 5 Cycles + OIDN QA previews into previews_ep25/blender_qa_*.png.
"""

import math
import os
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Euler, Matrix

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ASSETS_DIR = os.path.join(ROOT_DIR, "blender_pipeline", "assets")
PREVIEWS_DIR = os.path.join(ROOT_DIR, "previews_ep25")
TEX_CACHE = os.path.join(ASSETS_DIR, "tex_ep25")

os.makedirs(ASSETS_DIR, exist_ok=True)
os.makedirs(PREVIEWS_DIR, exist_ok=True)
os.makedirs(TEX_CACHE, exist_ok=True)

PHONE_GLB = os.path.join(ASSETS_DIR, "ep25_phone_teardown.glb")
BOWL_GLB = os.path.join(ASSETS_DIR, "ep25_rice_bowl.glb")
DRYER_GLB = os.path.join(ASSETS_DIR, "ep25_hairdryer.glb")
FAN_GLB = os.path.join(ASSETS_DIR, "ep25_desk_fan.glb")
ACC_GLB = os.path.join(ASSETS_DIR, "ep25_accessories.glb")

# Shared Smartphone Dimensions (1 unit = 10 cm)
PW = 0.76
PH = 1.56
PD = 0.084
PR = 0.092


def srgb_to_lin(r, g, b, a=1.0):
    return (r ** 2.2, g ** 2.2, b ** 2.2, a)


def link_only_to(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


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
    rng = np.random.default_rng(2505)

    # 1. Brushed Anodized Titanium Frame texture
    aniso = 0.5 + 0.25 * np.sin(xx * 0.65) * 0.2 + 0.30 * _smooth_periodic_noise(size, 64, rng)[:, :1]
    aniso = np.broadcast_to(aniso, (size, size)).copy()
    aniso = np.clip(aniso + 0.14 * _smooth_periodic_noise(size, 28, rng), 0.0, 1.0)
    ti_col = np.zeros((size, size, 4), dtype=np.uint8)
    ti_col[..., 0] = np.clip(78 + aniso * 36, 0, 255).astype(np.uint8)
    ti_col[..., 1] = np.clip(84 + aniso * 38, 0, 255).astype(np.uint8)
    ti_col[..., 2] = np.clip(96 + aniso * 40, 0, 255).astype(np.uint8)
    ti_col[..., 3] = 255
    img_ti = _save_png_from_rgba(os.path.join(TEX_CACHE, "ti_col.png"), ti_col)
    img_ti_nrm = _save_png_from_rgba(os.path.join(TEX_CACHE, "ti_nrm.png"), _height_to_normal_u8(aniso, 1.4))
    img_ti_nrm.colorspace_settings.name = "Non-Color"

    # 2. Silicone Case soft-touch micrograin
    sil_n = np.clip(0.5 + 0.30 * rng.normal(0.0, 0.22, (size, size)) + 0.15 * _smooth_periodic_noise(size, 48, rng), 0.0, 1.0)
    sil_col = np.zeros((size, size, 4), dtype=np.uint8)
    sil_col[..., 0] = np.clip(32 + sil_n * 14, 0, 255).astype(np.uint8)
    sil_col[..., 1] = np.clip(42 + sil_n * 16, 0, 255).astype(np.uint8)
    sil_col[..., 2] = np.clip(78 + sil_n * 22, 0, 255).astype(np.uint8)
    sil_col[..., 3] = 255
    img_sil = _save_png_from_rgba(os.path.join(TEX_CACHE, "sil_col.png"), sil_col)
    img_sil_nrm = _save_png_from_rgba(os.path.join(TEX_CACHE, "sil_nrm.png"), _height_to_normal_u8(sil_n, 1.1))
    img_sil_nrm.colorspace_settings.name = "Non-Color"

    # 3. Ceramic Bowl glaze subtle speckling
    cer_n = np.clip(0.5 + 0.22 * _smooth_periodic_noise(size, 18, rng) + 0.12 * rng.normal(0.0, 0.14, (size, size)), 0.0, 1.0)
    cer_col = np.zeros((size, size, 4), dtype=np.uint8)
    cer_col[..., 0] = np.clip(226 + cer_n * 20, 0, 255).astype(np.uint8)
    cer_col[..., 1] = np.clip(223 + cer_n * 20, 0, 255).astype(np.uint8)
    cer_col[..., 2] = np.clip(215 + cer_n * 18, 0, 255).astype(np.uint8)
    cer_col[..., 3] = 255
    img_cer = _save_png_from_rgba(os.path.join(TEX_CACHE, "cer_col.png"), cer_col)
    img_cer_nrm = _save_png_from_rgba(os.path.join(TEX_CACHE, "cer_nrm.png"), _height_to_normal_u8(cer_n, 0.7))
    img_cer_nrm.colorspace_settings.name = "Non-Color"

    # 4. Granular Rice Mound Bed texture (for base mound underneath instanced grains)
    rice_h = np.zeros((size, size), dtype=np.float32)
    for _ in range(900):
        cy = rng.integers(0, size)
        cx = rng.integers(0, size)
        ang = rng.uniform(0, math.pi)
        dy = (yy - cy + size // 2) % size - size // 2
        dx = (xx - cx + size // 2) % size - size // 2
        u = dx * math.cos(ang) + dy * math.sin(ang)
        v = -dx * math.sin(ang) + dy * math.cos(ang)
        d = (u / 13.0) ** 2 + (v / 5.0) ** 2
        rice_h = np.maximum(rice_h, np.clip(1.0 - d, 0.0, 1.0))
    rice_col = np.zeros((size, size, 4), dtype=np.uint8)
    rice_col[..., 0] = np.clip(224 + rice_h * 26, 0, 255).astype(np.uint8)
    rice_col[..., 1] = np.clip(217 + rice_h * 28, 0, 255).astype(np.uint8)
    rice_col[..., 2] = np.clip(198 + rice_h * 30, 0, 255).astype(np.uint8)
    rice_col[..., 3] = 255
    img_ricebed = _save_png_from_rgba(os.path.join(TEX_CACHE, "ricebed_col.png"), rice_col)
    img_ricebed_nrm = _save_png_from_rgba(os.path.join(TEX_CACHE, "ricebed_nrm.png"), _height_to_normal_u8(rice_h, 2.4))
    img_ricebed_nrm.colorspace_settings.name = "Non-Color"

    # 5. Internal PCB texture (copper traces + silkscreen + solder pads)
    psize = 512
    pcb_arr = np.zeros((psize, psize, 4), dtype=np.uint8)
    pcb_arr[..., 0] = 10
    pcb_arr[..., 1] = 48
    pcb_arr[..., 2] = 34
    pcb_arr[..., 3] = 255
    try:
        from PIL import Image, ImageDraw
        im = Image.fromarray(pcb_arr, mode="RGBA")
        dr = ImageDraw.Draw(im)
        for _ in range(95):
            x = int(rng.integers(24, psize - 24))
            y = int(rng.integers(24, psize - 24))
            pts = [(x, y)]
            for _ in range(4):
                if rng.random() < 0.5:
                    x = int(np.clip(x + rng.integers(-90, 90), 16, psize - 16))
                else:
                    y = int(np.clip(y + rng.integers(-90, 90), 16, psize - 16))
                pts.append((x, y))
            dr.line(pts, fill=(24, 108, 72, 255), width=3)
            dr.ellipse((x - 4, y - 4, x + 4, y + 4), fill=(214, 174, 72, 255))
        for _ in range(28):
            rx = int(rng.integers(32, psize - 60))
            ry = int(rng.integers(32, psize - 60))
            dr.rectangle((rx, ry, rx + int(rng.integers(14, 42)), ry + int(rng.integers(10, 32))), outline=(228, 232, 224, 210), width=2)
        pcb_arr = np.array(im, dtype=np.uint8)
    except Exception:
        pass
    img_pcb = _save_png_from_rgba(os.path.join(TEX_CACHE, "pcb_col.png"), pcb_arr)

    # 6. Internal Battery label texture
    bsize = 512
    bat_arr = np.zeros((bsize, bsize, 4), dtype=np.uint8)
    bat_arr[..., 0] = 22
    bat_arr[..., 1] = 24
    bat_arr[..., 2] = 30
    bat_arr[..., 3] = 255
    try:
        from PIL import Image, ImageDraw, ImageFont
        im = Image.fromarray(bat_arr, mode="RGBA")
        dr = ImageDraw.Draw(im)
        dr.rounded_rectangle((36, 36, bsize - 36, bsize - 36), radius=24, outline=(72, 78, 92, 255), width=4)
        try:
            f_lg = ImageFont.truetype("C:/Windows/Fonts/seguisb.ttf", 44)
            f_sm = ImageFont.truetype("C:/Windows/Fonts/seguisb.ttf", 28)
        except Exception:
            f_lg = f_sm = ImageFont.load_default()
        dr.text((bsize // 2, 165), "Li-ion Polymer", fill=(210, 218, 232, 255), font=f_lg, anchor="mm")
        dr.text((bsize // 2, 230), "3.87 V  4500 mAh", fill=(239, 95, 24, 255), font=f_lg, anchor="mm")
        dr.text((bsize // 2, 310), "DO NOT PUNCTURE", fill=(150, 160, 178, 255), font=f_sm, anchor="mm")
        bat_arr = np.array(im, dtype=np.uint8)
    except Exception:
        pass
    img_bat = _save_png_from_rgba(os.path.join(TEX_CACHE, "bat_col.png"), bat_arr)

    return {
        "ti": (img_ti, img_ti_nrm),
        "sil": (img_sil, img_sil_nrm),
        "cer": (img_cer, img_cer_nrm),
        "ricebed": (img_ricebed, img_ricebed_nrm),
        "pcb": img_pcb,
        "bat": img_bat,
    }


def make_textured_mat(name, img_col, img_nrm=None, roughness=0.45, metallic=0.1, repeat=1.0, normal_strength=0.3, clearcoat=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs and clearcoat > 0.0:
        bsdf.inputs["Coat Weight"].default_value = clearcoat
        bsdf.inputs["Coat Roughness"].default_value = 0.08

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


def make_solid_mat(name, rgba, roughness=0.4, metallic=0.05, clearcoat=0.0, emissive_rgba=None, emissive_strength=0.0, alpha=1.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs and clearcoat > 0.0:
        bsdf.inputs["Coat Weight"].default_value = clearcoat
        bsdf.inputs["Coat Roughness"].default_value = 0.06
    if alpha < 0.99:
        bsdf.inputs["Alpha"].default_value = alpha
        mat.blend_method = "BLEND"
    if emissive_rgba is not None and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = emissive_rgba
        bsdf.inputs["Emission Strength"].default_value = emissive_strength
    return mat


def make_rounded_rect_mesh(name, width, height, depth, corner_r, mat, col, parent=None, bevel_w=0.004, segs=10, hole_rects=None, hole_ovals=None):
    """Extrude a crisp rounded rectangle in XZ plane centered at origin along Y (-depth/2..+depth/2)."""
    bm = bmesh.new()
    # Generate rounded rectangle outer contour in (x, z)
    hw, hh = width * 0.5, height * 0.5
    r = min(corner_r, hw * 0.9, hh * 0.9)
    pts = []
    corners = [
        (hw - r, hh - r, 0.0, math.pi * 0.5),
        (-hw + r, hh - r, math.pi * 0.5, math.pi),
        (-hw + r, -hh + r, math.pi, math.pi * 1.5),
        (hw - r, -hh + r, math.pi * 1.5, math.pi * 2.0),
    ]
    for cx, cz, a0, a1 in corners:
        for i in range(segs + 1):
            a = a0 + (a1 - a0) * (i / segs)
            pts.append((cx + math.cos(a) * r, cz + math.sin(a) * r))

    # Build extruded prism using bpy curve -> mesh for rock-solid triangulation + holes
    bm.free()

    curve_data = bpy.data.curves.new(name + "_Curve", type="CURVE")
    curve_data.dimensions = "2D"
    curve_data.fill_mode = "BOTH"
    curve_data.extrude = depth * 0.5
    curve_data.bevel_depth = bevel_w
    curve_data.bevel_resolution = 3

    sp = curve_data.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for idx, (x, z) in enumerate(pts):
        sp.points[idx].co = (x, z, 0.0, 1.0)
    sp.use_cyclic_u = True

    if hole_rects:
        for (hx0, hz0, hx1, hz1, hr) in hole_rects:
            hpts = []
            hcx, hcz = (hx0 + hx1) * 0.5, (hz0 + hz1) * 0.5
            hhw, hhh = abs(hx1 - hx0) * 0.5, abs(hz1 - hz0) * 0.5
            r2 = min(hr, hhw * 0.9, hhh * 0.9)
            hcorners = [
                (hcx + hhw - r2, hcz + hhh - r2, 0.0, math.pi * 0.5),
                (hcx - hhw + r2, hcz + hhh - r2, math.pi * 0.5, math.pi),
                (hcx - hhw + r2, hcz - hhh + r2, math.pi, math.pi * 1.5),
                (hcx + hhw - r2, hcz - hhh + r2, math.pi * 1.5, math.pi * 2.0),
            ]
            for cx, cz, a0, a1 in hcorners:
                for i in range(segs + 1):
                    a = a0 + (a1 - a0) * (i / segs)
                    hpts.append((cx + math.cos(a) * r2, cz + math.sin(a) * r2))
            hsp = curve_data.splines.new("POLY")
            hsp.points.add(len(hpts) - 1)
            for idx, (x, z) in enumerate(hpts):
                hsp.points[idx].co = (x, z, 0.0, 1.0)
            hsp.use_cyclic_u = True

    if hole_ovals:
        for (ox, oz, ow, oh) in hole_ovals:
            opts = []
            rr = oh * 0.5
            hw_o = max(0.001, ow * 0.5 - rr)
            for i in range(13):
                a = -math.pi * 0.5 + math.pi * (i / 12)
                opts.append((ox + hw_o + math.cos(a) * rr, oz + math.sin(a) * rr))
            for i in range(13):
                a = math.pi * 0.5 + math.pi * (i / 12)
                opts.append((ox - hw_o + math.cos(a) * rr, oz + math.sin(a) * rr))
            osp = curve_data.splines.new("POLY")
            osp.points.add(len(opts) - 1)
            for idx, (x, z) in enumerate(opts):
                osp.points[idx].co = (x, z, 0.0, 1.0)
            osp.use_cyclic_u = True

    obj_curve = bpy.data.objects.new(name + "_TempC", curve_data)
    col.objects.link(obj_curve)
    # Rotate from XY plane into XZ plane so front faces -Y and up is +Z
    obj_curve.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    bpy.context.view_layer.objects.active = obj_curve
    obj_curve.select_set(True)
    bpy.ops.object.convert(target="MESH")
    obj = bpy.context.active_object
    obj.name = name
    bpy.ops.object.transform_apply(rotation=True)
    bpy.ops.object.shade_smooth()
    obj.data.materials.append(mat)
    link_only_to(obj, col)
    if parent:
        obj.parent = parent
    return obj


def assign_planar_front_uvs(obj, w, h):
    me = obj.data
    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    uv_layer = me.uv_layers.active.data
    for poly in me.polygons:
        for li in poly.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            uv_layer[li].uv = ((v.x / w) + 0.5, (v.z / h) + 0.5)


def add_bevel_box(name, loc, size, radius, mat, col, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size
    bpy.ops.object.transform_apply(scale=True)
    bev = obj.modifiers.new("Bevel", "BEVEL")
    bev.width = radius
    bev.segments = 3
    bev.limit_method = "NONE"
    bpy.ops.object.modifier_apply(modifier="Bevel")
    bpy.ops.object.shade_smooth()
    obj.data.materials.append(mat)
    link_only_to(obj, col)
    if parent:
        obj.parent = parent
    return obj


def add_cylinder(name, loc, rot_deg, radius, depth, verts, mat, col, parent=None, bevel_w=0.0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    bpy.ops.object.transform_apply(rotation=True)
    if bevel_w > 0.0:
        bev = obj.modifiers.new("Bevel", "BEVEL")
        bev.width = bevel_w
        bev.segments = 2
        bpy.ops.object.modifier_apply(modifier="Bevel")
    bpy.ops.object.shade_smooth()
    obj.data.materials.append(mat)
    link_only_to(obj, col)
    if parent:
        obj.parent = parent
    return obj


def build_loft_tube(name, pts, radii_x, radii_y=None, segs=18, col=None):
    if radii_y is None:
        radii_y = radii_x
    bm = bmesh.new()
    rings = []
    n = len(pts)
    for idx, p in enumerate(pts):
        if idx == 0:
            tan = (pts[1] - pts[0]).normalized()
        elif idx == n - 1:
            tan = (pts[-1] - pts[-2]).normalized()
        else:
            tan = (pts[idx + 1] - pts[idx - 1]).normalized()
        up_ref = Vector((1.0, 0.0, 0.0)) if abs(tan.x) < 0.85 else Vector((0.0, 1.0, 0.0))
        bx = tan.cross(up_ref).normalized()
        by = tan.cross(bx).normalized()
        rx = radii_x[idx]
        ry = radii_y[idx]
        ring = []
        for s in range(segs):
            a = 2.0 * math.pi * s / segs
            v_pos = p + bx * (math.cos(a) * rx) + by * (math.sin(a) * ry)
            ring.append(bm.verts.new(v_pos))
        rings.append(ring)
    for r0, r1 in zip(rings[:-1], rings[1:]):
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    col.objects.link(obj)
    return obj


def fuse_and_smooth(parts, name, mat, voxel_size, smooth_iters, col):
    bpy.ops.object.select_all(action="DESELECT")
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    obj = bpy.context.active_object
    obj.name = name
    rem = obj.modifiers.new("Remesh", "REMESH")
    rem.mode = "VOXEL"
    rem.voxel_size = voxel_size
    bpy.ops.object.modifier_apply(modifier="Remesh")
    sm = obj.modifiers.new("Smooth", "SMOOTH")
    sm.factor = 0.55
    sm.iterations = smooth_iters
    bpy.ops.object.modifier_apply(modifier="Smooth")
    bpy.ops.object.shade_smooth()
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    link_only_to(obj, col)
    return obj


def build_lathe(name, profile_rz, segs, mat, col, parent=None):
    bm = bmesh.new()
    rings = []
    for r, z in profile_rz:
        if r <= 1e-5:
            rings.append([bm.verts.new((0.0, 0.0, z))])
        else:
            ring = []
            for s in range(segs):
                a = 2.0 * math.pi * s / segs
                ring.append(bm.verts.new((math.cos(a) * r, math.sin(a) * r, z)))
            rings.append(ring)
    for r0, r1 in zip(rings[:-1], rings[1:]):
        if len(r0) == 1 and len(r1) > 1:
            c = r0[0]
            for s in range(segs):
                bm.faces.new((c, r1[s], r1[(s + 1) % segs]))
        elif len(r0) > 1 and len(r1) == 1:
            c = r1[0]
            for s in range(segs):
                bm.faces.new((r0[s], c, r0[(s + 1) % segs]))
        elif len(r0) > 1 and len(r1) > 1:
            for s in range(segs):
                sn = (s + 1) % segs
                bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    col.objects.link(obj)
    # Cylindrical UVs
    uv_layer = me.uv_layers.new(name="UVMap").data
    for poly in me.polygons:
        for li in poly.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            ang = (math.atan2(v.y, v.x) / (2.0 * math.pi)) + 0.5
            uv_layer[li].uv = (ang, v.z * 0.8 + 0.5)
    for p in me.polygons:
        p.use_smooth = True
    obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    return obj


# ---------------------------------------------------------------------------
# 1. SMARTPHONE TEARDOWN (`ep25_phone_teardown.glb`)
# ---------------------------------------------------------------------------
def build_phone_teardown(mats, col):
    root = bpy.data.objects.new("Phone_Root", None)
    col.objects.link(root)

    # Outer Titanium Frame (hollowed center so internal PCB & battery are genuinely inside!)
    frame_outer = make_rounded_rect_mesh(
        "Phone_Frame", PW, PH, PD * 0.84, PR, mats["titanium"], col, parent=root,
        bevel_w=0.005, hole_rects=[(-PW * 0.445, -PH * 0.455, PW * 0.445, PH * 0.455, PR * 0.72)]
    )
    # Side Buttons attached to Frame (Join into Phone_Frame so frame moves cleanly as one piece)
    btn_parts = [frame_outer]
    # Power button (+X right)
    btn_parts.append(add_bevel_box("Btn_Power", (PW * 0.5 + 0.006, 0.0, 0.24), (0.016, 0.022, 0.145), 0.004, mats["titanium_accent"], col))
    # Volume Up / Down (-X left)
    btn_parts.append(add_bevel_box("Btn_VolUp", (-PW * 0.5 - 0.006, 0.0, 0.34), (0.016, 0.022, 0.105), 0.004, mats["titanium_accent"], col))
    btn_parts.append(add_bevel_box("Btn_VolDn", (-PW * 0.5 - 0.006, 0.0, 0.20), (0.016, 0.022, 0.105), 0.004, mats["titanium_accent"], col))
    # Bottom speaker grille holes (dark recessed dots on -Z bottom edge)
    for sx in (-0.24, -0.205, -0.17, 0.17, 0.205, 0.24):
        btn_parts.append(add_cylinder(f"Spk_{sx:.2f}", (sx, 0.0, -PH * 0.5 + 0.002), (90, 0, 0), 0.0085, 0.018, 12, mats["dark_metal"], col))
    bpy.ops.object.select_all(action="DESELECT")
    for p in btn_parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = frame_outer
    bpy.ops.object.join()
    frame_outer.parent = root

    # Back Glass + Camera Island
    back_glass = make_rounded_rect_mesh("Phone_BackGlass", PW - 0.014, PH - 0.014, 0.014, PR - 0.006, mats["back_glass"], col, parent=root, bevel_w=0.003)
    back_glass.location.y = PD * 0.5 - 0.008
    # Camera Bump joined to back_glass
    cam_island = make_rounded_rect_mesh("Cam_Island", 0.31, 0.33, 0.020, 0.055, mats["cam_island"], col, bevel_w=0.004)
    cam_island.location = (-PW * 0.21, PD * 0.5 + 0.006, PH * 0.345)
    cam_parts = [back_glass, cam_island]
    for idx, (lx, lz) in enumerate([(-PW * 0.28, PH * 0.405), (-PW * 0.28, PH * 0.285), (-PW * 0.14, PH * 0.345)]):
        cam_parts.append(add_cylinder(f"CamRing_{idx}", (lx, PD * 0.5 + 0.018, lz), (90, 0, 0), 0.052, 0.012, 24, mats["titanium_accent"], col, bevel_w=0.002))
        cam_parts.append(add_cylinder(f"CamLens_{idx}", (lx, PD * 0.5 + 0.021, lz), (90, 0, 0), 0.036, 0.008, 24, mats["sapphire"], col))
    cam_parts.append(add_cylinder("CamFlash", (-PW * 0.14, PD * 0.5 + 0.016, PH * 0.415), (90, 0, 0), 0.018, 0.006, 16, mats["flash_led"], col))
    bpy.ops.object.select_all(action="DESELECT")
    for p in cam_parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = back_glass
    bpy.ops.object.join()
    back_glass.parent = root

    # Front Glass Bezel (thin black glass perimeter + punch-hole camera)
    front_glass = make_rounded_rect_mesh(
        "Phone_FrontGlass", PW - 0.012, PH - 0.012, 0.012, PR - 0.005, mats["front_bezel"], col, parent=root,
        bevel_w=0.003, hole_rects=[(-(PW - 0.072) * 0.5, -(PH - 0.072) * 0.5, (PW - 0.072) * 0.5, (PH - 0.072) * 0.5, PR - 0.030)]
    )
    front_glass.location.y = -PD * 0.5 + 0.004
    cam_punch = add_cylinder("SelfieCam", (0.0, -PD * 0.5 - 0.002, PH * 0.435), (90, 0, 0), 0.018, 0.004, 20, mats["dark_metal"], col)
    earpiece = add_bevel_box("Earpiece", (0.0, -PD * 0.5 - 0.001, PH * 0.478), (0.14, 0.004, 0.012), 0.003, mats["dark_metal"], col)
    bpy.ops.object.select_all(action="DESELECT")
    for p in (front_glass, cam_punch, earpiece):
        p.select_set(True)
    bpy.context.view_layer.objects.active = front_glass
    bpy.ops.object.join()
    front_glass.parent = root

    # Live Screen Surface (dedicated mesh with clean 0..1 UVs facing -Y -> Three.js +Z!)
    scr_w, scr_h = PW - 0.070, PH - 0.070
    screen_surf = make_rounded_rect_mesh("Phone_ScreenSurface", scr_w, scr_h, 0.006, PR - 0.028, mats["screen_base"], col, parent=root, bevel_w=0.001)
    assign_planar_front_uvs(screen_surf, scr_w, scr_h)
    screen_surf.location.y = -PD * 0.5 + 0.007

    # Perimeter Waterproof Adhesive Rubber Seal (bright cyan-teal gasket sitting cleanly in frame channel)
    seal = make_rounded_rect_mesh(
        "Phone_RubberSeal", PW - 0.024, PH - 0.024, 0.014, PR - 0.010, mats["rubber_seal"], col, parent=root,
        bevel_w=0.002, hole_rects=[(-(PW - 0.062) * 0.5, -(PH - 0.062) * 0.5, (PW - 0.062) * 0.5, (PH - 0.062) * 0.5, PR - 0.024)]
    )
    seal.location.y = -PD * 0.5 + 0.011

    # Internal Motherboard PCB (L-shaped style rich board inside upper/side cavity)
    pcb = add_bevel_box("Phone_InternalPCB", (-0.12, 0.006, 0.14), (0.34, 0.014, 0.94), 0.004, mats["pcb"], col, parent=root)
    pcb_parts = [pcb]
    pcb_parts.append(add_bevel_box("PCB_SoC", (-0.12, -0.008, 0.28), (0.14, 0.014, 0.14), 0.003, mats["chip_ic"], col))
    pcb_parts.append(add_bevel_box("PCB_Shield1", (-0.12, -0.008, 0.02), (0.20, 0.016, 0.24), 0.004, mats["chrome"], col))
    pcb_parts.append(add_bevel_box("PCB_Shield2", (-0.12, -0.008, -0.20), (0.16, 0.012, 0.14), 0.004, mats["chrome"], col))
    for k in range(6):
        pcb_parts.append(add_bevel_box(f"PCB_SMD_{k}", (-0.24 + (k % 2) * 0.22, -0.005, 0.45 - k * 0.08), (0.028, 0.008, 0.014), 0.002, mats["gold"], col))
    bpy.ops.object.select_all(action="DESELECT")
    for p in pcb_parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = pcb
    bpy.ops.object.join()
    pcb.parent = root

    # Internal Lithium-Ion Battery + Flex Cable
    bat = add_bevel_box("Phone_InternalBattery", (0.12, 0.002, -0.04), (0.36, 0.042, 0.88), 0.010, mats["battery"], col, parent=root)
    flex = add_bevel_box("Bat_Flex", (0.04, -0.006, 0.42), (0.12, 0.006, 0.10), 0.002, mats["copper"], col)
    bpy.ops.object.select_all(action="DESELECT")
    bat.select_set(True); flex.select_set(True)
    bpy.context.view_layer.objects.active = bat
    bpy.ops.object.join()
    bat.parent = root

    # USB-C Receptacle Assembly seated in bottom edge (-Z)
    usbc_shell = add_bevel_box("Phone_USBC_Shell", (0.0, 0.0, -PH * 0.5 + 0.042), (0.105, 0.042, 0.075), 0.012, mats["chrome"], col, parent=root)
    usbc_tongue = add_bevel_box("USBC_Tongue", (0.0, 0.0, -PH * 0.5 + 0.026), (0.070, 0.010, 0.042), 0.003, mats["dark_metal"], col)
    usbc_pins = [usbc_shell, usbc_tongue]
    for pi in range(8):
        px = -0.026 + pi * (0.052 / 7.0)
        usbc_pins.append(add_bevel_box(f"USBC_Pin_{pi}", (px, -0.006, -PH * 0.5 + 0.026), (0.0035, 0.003, 0.036), 0.001, mats["gold"], col))
    bpy.ops.object.select_all(action="DESELECT")
    for p in usbc_pins:
        p.select_set(True)
    bpy.context.view_layer.objects.active = usbc_shell
    bpy.ops.object.join()
    usbc_shell.parent = root

    # Ejectable Nano-SIM Tray (-X left lower rail, origin at tray center so sliding -X is super clean!)
    sim_tray_head = add_bevel_box("Phone_SimTray", (-PW * 0.5 + 0.002, 0.0, -0.32), (0.014, 0.028, 0.165), 0.004, mats["titanium_accent"], col, parent=root)
    sim_sled = add_bevel_box("Sim_Sled", (-PW * 0.5 + 0.082, 0.0, -0.32), (0.155, 0.010, 0.145), 0.003, mats["dark_metal"], col)
    sim_card = add_bevel_box("Sim_Card", (-PW * 0.5 + 0.085, -0.005, -0.32), (0.120, 0.005, 0.095), 0.002, mats["gold"], col)
    bpy.ops.object.select_all(action="DESELECT")
    sim_tray_head.select_set(True); sim_sled.select_set(True); sim_card.select_set(True)
    bpy.context.view_layer.objects.active = sim_tray_head
    bpy.ops.object.join()
    sim_tray_head.parent = root

    # Removable Protective Silicone Case (slides back along +Y in Blender / -Z in Three.js)
    case_outer = make_rounded_rect_mesh(
        "Phone_Case", PW + 0.044, PH + 0.044, PD + 0.024, PR + 0.018, mats["silicone_case"], col, parent=root,
        bevel_w=0.006,
        hole_rects=[
            (-PW * 0.465, -PH * 0.475, PW * 0.465, PH * 0.475, PR - 0.012),
        ]
    )
    case_outer.location.y = 0.008
    # Back plate of silicone case with camera cutout
    case_back = make_rounded_rect_mesh(
        "Case_Back", PW + 0.036, PH + 0.036, 0.014, PR + 0.015, mats["silicone_case"], col,
        bevel_w=0.004,
        hole_rects=[(-PW * 0.37, PH * 0.17, -PW * 0.01, PH * 0.50, 0.060)]
    )
    case_back.location.y = PD * 0.5 + 0.018
    bpy.ops.object.select_all(action="DESELECT")
    case_outer.select_set(True); case_back.select_set(True)
    bpy.context.view_layer.objects.active = case_outer
    bpy.ops.object.join()
    case_outer.parent = root

    return root


# ---------------------------------------------------------------------------
# 2. CERAMIC RICE BOWL & RICE GRAIN (`ep25_rice_bowl.glb`)
# ---------------------------------------------------------------------------
def build_rice_bowl(mats, col):
    root = bpy.data.objects.new("RiceBowl_Root", None)
    col.objects.link(root)

    # Ceramic Bowl profile (radius, z) -> outer lip diameter ~1.88 (18.8 cm), height 0.86 (8.6 cm)
    profile = [
        (0.00, 0.02), (0.36, 0.02), (0.38, 0.00), (0.43, 0.00),
        (0.45, 0.08), (0.58, 0.22), (0.76, 0.46), (0.89, 0.72),
        (0.94, 0.84), (0.91, 0.87), (0.86, 0.85), (0.82, 0.74),
        (0.68, 0.48), (0.48, 0.23), (0.30, 0.10), (0.00, 0.08),
    ]
    bowl = build_lathe("RiceBowl_Body", profile, 56, mats["ceramic_bowl"], col, parent=root)

    # Interior rice bed mound (strictly inside inner bowl radius!)
    mound_prof = [
        (0.00, 0.65), (0.28, 0.63), (0.52, 0.58), (0.70, 0.53),
        (0.64, 0.44), (0.43, 0.22), (0.26, 0.11), (0.00, 0.10),
    ]
    mound = build_lathe("Rice_Mound_Base", mound_prof, 40, mats["rice_bed"], col, parent=root)

    # Single sculpted long-grain rice kernel centered at origin (ready for Three.js InstancedMesh!)
    grain_pts = [
        Vector((-0.036, 0.0, 0.0)),
        Vector((-0.024, 0.001, 0.0)),
        Vector((0.0, 0.002, 0.0)),
        Vector((0.024, 0.001, 0.0)),
        Vector((0.036, 0.0, 0.0)),
    ]
    grain = build_loft_tube(
        "Rice_Grain_Single", grain_pts,
        [0.003, 0.011, 0.014, 0.011, 0.003],
        [0.003, 0.009, 0.012, 0.009, 0.003],
        segs=12, col=col
    )
    bpy.ops.object.select_all(action="DESELECT")
    grain.select_set(True)
    bpy.context.view_layer.objects.active = grain
    bpy.ops.object.shade_smooth()
    grain.data.materials.append(mats["rice_grain"])
    grain.location = (0.0, 0.0, 0.0)
    grain.parent = root

    return root, bowl, mound, grain


# ---------------------------------------------------------------------------
# 3. HAIR DRYER (`ep25_hairdryer.glb`)
# ---------------------------------------------------------------------------
def build_hairdryer(mats, col):
    root = bpy.data.objects.new("HairDryer_Root", None)
    col.objects.link(root)

    # Main Barrel facing -Y (in Blender -> +Z in Three.js)
    # Build lathe along +Z first then rotate -90 deg X so mouth faces -Y
    barrel_prof = [
        (0.00, -0.70), (0.14, -0.70), (0.23, -0.66), (0.27, -0.52),
        (0.28, -0.10), (0.26, 0.25), (0.22, 0.56), (0.19, 0.68),
        (0.16, 0.68), (0.16, 0.25), (0.00, 0.25),
    ]
    barrel = build_lathe("Dryer_Body", barrel_prof, 40, mats["dryer_charcoal"], col, parent=root)
    barrel.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    bpy.ops.object.select_all(action="DESELECT")
    barrel.select_set(True)
    bpy.context.view_layer.objects.active = barrel
    bpy.ops.object.transform_apply(rotation=True)

    # Metallic accent collar ring on barrel
    ring = add_cylinder("Dryer_Ring", (0.0, -0.45, 0.0), (90, 0, 0), 0.270, 0.06, 36, mats["accent_orange"], col, parent=root, bevel_w=0.005)

    # Rear Intake Grille cap (+Y)
    grille = add_cylinder("Dryer_IntakeGrille", (0.0, 0.68, 0.0), (90, 0, 0), 0.220, 0.04, 32, mats["titanium_accent"], col, parent=root, bevel_w=0.004)

    # Tapered Flat Concentrator Nozzle (-Y)
    nozzle = build_loft_tube(
        "Dryer_Nozzle",
        [Vector((0.0, -0.64, 0.0)), Vector((0.0, -0.84, 0.0)), Vector((0.0, -1.04, 0.0))],
        [0.21, 0.22, 0.23],
        [0.21, 0.11, 0.065],
        segs=28, col=col
    )
    nozzle.data.materials.append(mats["dark_metal"])
    bpy.ops.object.select_all(action="DESELECT")
    nozzle.select_set(True)
    bpy.context.view_layer.objects.active = nozzle
    bpy.ops.object.shade_smooth()
    nozzle.parent = root

    # Glowing Internal Nichrome Heat Coil visible inside nozzle mouth
    coil_parts = []
    for ci in range(4):
        z_ang = ci * math.pi * 0.5
        t = add_cylinder(f"HeatCoil_{ci}", (0.0, -0.60 - ci * 0.025, 0.0), (90, 0, 0), 0.13 - ci * 0.015, 0.018, 24, mats["heat_coil"], col)
        coil_parts.append(t)
    bpy.ops.object.select_all(action="DESELECT")
    for p in coil_parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = coil_parts[0]
    bpy.ops.object.join()
    coil_parts[0].name = "Dryer_HeatCoil"
    coil_parts[0].parent = root

    # Ergonomic Tilted Handle
    handle = build_loft_tube(
        "Dryer_Handle",
        [Vector((0.0, -0.04, -0.16)), Vector((0.0, 0.06, -0.62)), Vector((0.0, 0.14, -1.16))],
        [0.13, 0.125, 0.115],
        [0.16, 0.15, 0.135],
        segs=24, col=col
    )
    handle.data.materials.append(mats["dryer_charcoal"])
    bpy.ops.object.select_all(action="DESELECT")
    handle.select_set(True)
    bpy.context.view_layer.objects.active = handle
    bpy.ops.object.shade_smooth()
    handle.parent = root

    # Red Heat Switch on Handle
    sw = add_bevel_box("Dryer_HeatSwitch", (0.0, -0.10, -0.46), (0.048, 0.055, 0.125), 0.010, mats["stress_red"], col, parent=root)

    return root


# ---------------------------------------------------------------------------
# 4. MODERN DESK FAN (`ep25_desk_fan.glb`)
# ---------------------------------------------------------------------------
def build_desk_fan(mats, col):
    root = bpy.data.objects.new("DeskFan_Root", None)
    col.objects.link(root)

    # 1. Weighted Round Base (z = 0..0.14)
    base_prof = [
        (0.00, 0.00), (0.68, 0.00), (0.70, 0.04), (0.67, 0.11),
        (0.45, 0.15), (0.14, 0.17), (0.00, 0.17),
    ]
    base = build_lathe("Fan_Base", base_prof, 44, mats["fan_white"], col, parent=root)
    # Speed buttons on front (-Y) of base (raised clearly above sloped top)
    btns = []
    for idx, bx in enumerate((-0.15, -0.05, 0.05, 0.15)):
        m = mats["accent_orange"] if idx == 2 else mats["titanium_accent"]
        b = add_bevel_box(f"FanBtn_{idx}", (bx, -0.44, 0.145), (0.056, 0.085, 0.052), 0.010, m, col, parent=root)
        b.rotation_euler = (math.radians(8.0), 0.0, 0.0)
        btns.append(b)

    # 2. Brushed Steel Stand Neck
    neck = add_cylinder("Fan_Neck", (0.0, 0.10, 0.92), (0, 0, 0), 0.085, 1.56, 24, mats["titanium_accent"], col, parent=root, bevel_w=0.008)

    # 3. Aerodynamic Motor Pod centered at z = 1.85, tilted slightly upward (-8 deg X)
    hub_z = 1.85
    pod_prof = [
        (0.00, -0.14), (0.18, -0.12), (0.24, 0.04), (0.22, 0.26), (0.14, 0.40), (0.00, 0.42),
    ]
    pod = build_lathe("Fan_MotorHousing", pod_prof, 32, mats["fan_white"], col, parent=root)
    pod.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    bpy.ops.object.select_all(action="DESELECT")
    pod.select_set(True)
    bpy.context.view_layer.objects.active = pod
    bpy.ops.object.transform_apply(rotation=True)
    pod.location = (0.0, 0.12, hub_z)

    # 4. Protective Wire Cages (Front & Back around z = hub_z, y = -0.18..+0.02)
    cage_parts = []
    # Concentric guard rings
    for r_ring, y_off in [(0.94, -0.06), (0.72, -0.15), (0.48, -0.19), (0.24, -0.21), (0.72, 0.06), (0.48, 0.10)]:
        bpy.ops.mesh.primitive_torus_add(
            major_radius=r_ring, minor_radius=0.011,
            major_segments=44, minor_segments=8,
            location=(0.0, y_off, hub_z),
            rotation=(math.radians(90.0), 0.0, 0.0)
        )
        t = bpy.context.active_object
        t.data.materials.append(mats["chrome"])
        link_only_to(t, col)
        cage_parts.append(t)
    # 16 radial wire struts connecting front & rear cage
    for si in range(16):
        ang = 2.0 * math.pi * si / 16.0
        cx, cz = math.cos(ang), math.sin(ang)
        pts = [
            Vector((cx * 0.22, -0.21, hub_z + cz * 0.22)),
            Vector((cx * 0.94, -0.06, hub_z + cz * 0.94)),
            Vector((cx * 0.24, 0.12, hub_z + cz * 0.24)),
        ]
        sp = build_loft_tube(f"FanWire_{si}", pts, [0.0085, 0.009, 0.0085], segs=6, col=col)
        sp.data.materials.append(mats["chrome"])
        cage_parts.append(sp)
    # Front center metal badge
    badge = add_cylinder("Fan_HubBadge", (0.0, -0.215, hub_z), (90, 0, 0), 0.16, 0.024, 28, mats["indigo_badge"], col, bevel_w=0.004)
    cage_parts.append(badge)
    bpy.ops.object.select_all(action="DESELECT")
    for p in cage_parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = cage_parts[0]
    bpy.ops.object.join()
    cage_parts[0].name = "Fan_Cage"
    cage_parts[0].parent = root

    # 5. Fan_Blades (PIVOTED AT LOCAL ORIGIN (0,0,0), located at (0, -0.07, hub_z)!)
    # Because origin is at center of spinner cap, rotating local Y (in Blender -> Z in Three.js) spins cleanly!
    blade_parts = []
    cap = add_cylinder("BladeSpinner", (0.0, 0.0, 0.0), (90, 0, 0), 0.145, 0.09, 28, mats["fan_blade"], col, bevel_w=0.015)
    blade_parts.append(cap)
    for bi in range(5):
        ang = 2.0 * math.pi * bi / 5.0
        # Build flat blade wing along +X then pitch & rotate around Y axis
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.45, 0.0, 0.0))
        bl = bpy.context.active_object
        bl.scale = (0.68, 0.018, 0.26)
        bpy.ops.object.transform_apply(scale=True)
        bev = bl.modifiers.new("Bevel", "BEVEL")
        bev.width = 0.007
        bev.segments = 2
        bpy.ops.object.modifier_apply(modifier="Bevel")
        # Twist & pitch blade around its own X axis, then place around hub
        bl.rotation_euler = (math.radians(24.0), 0.0, 0.0)
        bpy.ops.object.transform_apply(rotation=True)
        bl.rotation_euler = (0.0, ang, 0.0)
        bpy.ops.object.transform_apply(rotation=True)
        bl.data.materials.append(mats["fan_blade"])
        link_only_to(bl, col)
        blade_parts.append(bl)
    bpy.ops.object.select_all(action="DESELECT")
    for p in blade_parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = cap
    bpy.ops.object.join()
    cap.name = "Fan_Blades"
    cap.location = (0.0, -0.07, hub_z)
    cap.parent = root

    return root


# ---------------------------------------------------------------------------
# 5. ACCESSORIES (`ep25_accessories.glb`: USB Plug, Cotton Bud, Palm Hand)
# ---------------------------------------------------------------------------
def build_accessories(mats, col):
    root = bpy.data.objects.new("Accessories_Root", None)
    col.objects.link(root)

    # A. USB_Cable_Plug (Tip facing +Z at local origin for easy alignment to bottom of phone)
    plug_body = add_bevel_box("USB_Cable_Plug", (0.0, 0.0, -0.14), (0.145, 0.068, 0.22), 0.015, mats["fan_white"], col)
    plug_tip = add_bevel_box("USB_Tip", (0.0, 0.0, 0.015), (0.084, 0.025, 0.075), 0.008, mats["chrome"], col)
    plug_strain = add_cylinder("USB_Strain", (0.0, 0.0, -0.29), (0, 0, 0), 0.036, 0.11, 18, mats["fan_white"], col, bevel_w=0.006)
    plug_cord = build_loft_tube(
        "USB_Cord",
        [Vector((0.0, 0.0, -0.34)), Vector((0.04, 0.06, -0.62)), Vector((0.20, 0.18, -0.92))],
        [0.022, 0.022, 0.022], segs=12, col=col
    )
    plug_cord.data.materials.append(mats["fan_white"])
    bpy.ops.object.select_all(action="DESELECT")
    for p in (plug_body, plug_tip, plug_strain, plug_cord):
        p.select_set(True)
    bpy.context.view_layer.objects.active = plug_body
    bpy.ops.object.join()
    plug_body.location = (0.0, 0.0, 0.0)
    plug_body.parent = root

    # B. Cotton_Bud (smooth rounded fluffy oval tips)
    stick = add_cylinder("Cotton_Bud", (0.0, 0.0, 0.0), (0, 0, 0), 0.013, 0.66, 16, mats["fan_white"], col)
    bud_z = [0.28, 0.31, 0.34, 0.37, 0.40, 0.425, 0.44]
    bud_r = [0.014, 0.028, 0.040, 0.043, 0.038, 0.024, 0.005]
    tip1 = build_loft_tube("BudTip1", [Vector((0.0, 0.0, z)) for z in bud_z], bud_r, segs=18, col=col)
    tip2 = build_loft_tube("BudTip2", [Vector((0.0, 0.0, -z)) for z in bud_z], bud_r, segs=18, col=col)
    tip1.data.materials.append(mats["cotton"])
    tip2.data.materials.append(mats["cotton"])
    bpy.ops.object.select_all(action="DESELECT")
    for p in (stick, tip1, tip2):
        p.select_set(True)
    bpy.context.view_layer.objects.active = stick
    bpy.ops.object.join()
    bpy.ops.object.shade_smooth()
    stick.location = (0.0, 0.0, 0.0)
    stick.parent = root

    # C. Palm_Hand (Flat horizontal studio hand in XY plane, all fingers overlap cleanly into palm!)
    hand_parts = []
    # Main rounded palm pad (flat in X/Y, thickness in Z)
    hand_parts.append(add_bevel_box("PalmBlock", (0.0, 0.02, -0.10), (0.78, 0.84, 0.21), 0.095, mats["palm_skin"], col))
    # Tapered flat forearm/wrist connecting smoothly into heel of palm
    hand_parts.append(add_bevel_box("WristBlock", (0.0, 0.62, -0.115), (0.48, 0.64, 0.17), 0.075, mats["palm_skin"], col))
    # Soft thumb muscle pad (thenar eminence) bridging palm and thumb base
    thenar = build_loft_tube(
        "Thenar",
        [Vector((-0.18, 0.24, -0.09)), Vector((-0.30, 0.06, -0.07)), Vector((-0.40, -0.06, -0.05))],
        [0.14, 0.15, 0.11], [0.10, 0.11, 0.08], segs=16, col=col
    )
    hand_parts.append(thenar)
    # 4 Fingers starting well inside palm (-0.30) and extending toward -Y
    finger_specs = [
        (-0.275, 0.56, 0.078),
        (-0.095, 0.66, 0.082),
        (0.090, 0.61, 0.080),
        (0.265, 0.49, 0.070),
    ]
    for fi, (fx, flen, frad) in enumerate(finger_specs):
        pts = [
            Vector((fx, -0.28, -0.09)),
            Vector((fx * 1.02, -0.28 - flen * 0.45, -0.06)),
            Vector((fx * 1.04, -0.28 - flen * 0.82, -0.015)),
            Vector((fx * 1.04, -0.28 - flen, 0.015)),
        ]
        hand_parts.append(build_loft_tube(f"Finger_{fi}", pts, [frad, frad * 0.90, frad * 0.82, frad * 0.54], segs=14, col=col))
    # Opposable Thumb starting inside -X edge of palm
    thumb_pts = [
        Vector((-0.26, 0.16, -0.08)),
        Vector((-0.46, -0.02, -0.04)),
        Vector((-0.60, -0.24, 0.01)),
        Vector((-0.68, -0.38, 0.05)),
    ]
    hand_parts.append(build_loft_tube("Thumb", thumb_pts, [0.115, 0.095, 0.082, 0.054], segs=14, col=col))

    palm = fuse_and_smooth(hand_parts, "Palm_Hand", mats["palm_skin"], voxel_size=0.012, smooth_iters=5, col=col)
    palm.location = (0.0, 0.0, 0.0)
    palm.parent = root

    return root, plug_body, stick, palm


# ---------------------------------------------------------------------------
# 6. QA RENDERS (Cycles + OIDN + AgX)
# ---------------------------------------------------------------------------
def render_qa(phone_col, bowl_col, dryer_col, fan_col, acc_col, plug_obj, bud_obj, palm_obj, only_acc=False):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.render.resolution_x = 720
    scene.render.resolution_y = 720
    scene.view_settings.view_transform = "AgX"

    world = bpy.data.worlds.new("QA_World")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.62, 0.70, 0.82, 1.0)
    bg.inputs["Strength"].default_value = 1.0

    bpy.ops.object.light_add(type="AREA", location=(-2.4, -3.2, 3.6))
    key = bpy.context.active_object
    key.data.energy = 420.0
    key.data.size = 3.2

    bpy.ops.object.light_add(type="AREA", location=(2.6, 2.2, 2.2))
    fill = bpy.context.active_object
    fill.data.energy = 180.0
    fill.data.size = 2.6

    bpy.ops.object.camera_add(location=(0.0, -3.5, 1.2))
    cam = bpy.context.active_object
    scene.camera = cam
    tgt = bpy.data.objects.new("QA_Tgt", None)
    scene.collection.objects.link(tgt)
    con = cam.constraints.new("TRACK_TO")
    con.target = tgt
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"

    cols = [phone_col, bowl_col, dryer_col, fan_col, acc_col]
    def show_only(target_col):
        for c in cols:
            c.hide_render = (c is not target_col)

    if not only_acc:
        # QA 1: Phone Teardown
        show_only(phone_col)
        case_obj = bpy.data.objects.get("Phone_Case")
        tray_obj = bpy.data.objects.get("Phone_SimTray")
        front_obj = bpy.data.objects.get("Phone_FrontGlass")
        scr_obj = bpy.data.objects.get("Phone_ScreenSurface")
        seal_obj = bpy.data.objects.get("Phone_RubberSeal")
        if case_obj: case_obj.location.y = 0.28
        if tray_obj: tray_obj.location.x = -0.18
        if front_obj: front_obj.location.y = -0.32
        if scr_obj: scr_obj.location.y = -0.22
        if seal_obj: seal_obj.location.y = -0.11
        cam.location = (1.55, -2.15, 0.72)
        tgt.location = (0.0, 0.0, 0.0)
        cam.data.lens = 42.0
        scene.render.filepath = os.path.join(PREVIEWS_DIR, "blender_qa_phone.png")
        bpy.ops.render.render(write_still=True)
        if case_obj: case_obj.location.y = 0.008
        if tray_obj: tray_obj.location.x = 0.0
        if front_obj: front_obj.location.y = -PD * 0.5 + 0.004
        if scr_obj: scr_obj.location.y = -PD * 0.5 + 0.007
        if seal_obj: seal_obj.location.y = -PD * 0.5 + 0.011

        # QA 2: Rice Bowl + Sample Grain
        show_only(bowl_col)
        cam.location = (1.75, -2.25, 1.85)
        tgt.location = (0.0, 0.0, 0.42)
        cam.data.lens = 44.0
        scene.render.filepath = os.path.join(PREVIEWS_DIR, "blender_qa_bowl.png")
        bpy.ops.render.render(write_still=True)

        # QA 3: Hair Dryer
        show_only(dryer_col)
        cam.location = (-2.15, -2.05, 0.65)
        tgt.location = (0.0, -0.15, -0.35)
        cam.data.lens = 44.0
        scene.render.filepath = os.path.join(PREVIEWS_DIR, "blender_qa_dryer.png")
        bpy.ops.render.render(write_still=True)

        # QA 4: Desk Fan
        show_only(fan_col)
        cam.location = (2.15, -3.20, 1.95)
        tgt.location = (0.0, 0.0, 1.25)
        cam.data.lens = 44.0
        scene.render.filepath = os.path.join(PREVIEWS_DIR, "blender_qa_fan.png")
        bpy.ops.render.render(write_still=True)

    # QA 5: Accessories (arranged cleanly side by side for QA, then reset to 0,0,0)
    show_only(acc_col)
    plug_obj.location = (-1.05, 0.0, 0.25)
    bud_obj.location = (0.95, 0.0, 0.25)
    palm_obj.location = (0.0, 0.0, 0.0)
    cam.location = (0.55, -2.65, 1.95)
    tgt.location = (0.0, -0.10, 0.05)
    cam.data.lens = 40.0
    scene.render.filepath = os.path.join(PREVIEWS_DIR, "blender_qa_acc.png")
    bpy.ops.render.render(write_still=True)
    plug_obj.location = (0.0, 0.0, 0.0)
    bud_obj.location = (0.0, 0.0, 0.0)
    palm_obj.location = (0.0, 0.0, 0.0)

    for c in cols:
        c.hide_render = False
    for o in (key, fill, cam, tgt):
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
    texs = generate_textures()

    mats = {
        "titanium": make_textured_mat("EP25_Titanium", *texs["ti"], roughness=0.28, metallic=0.88, repeat=2.0, normal_strength=0.25),
        "titanium_accent": make_solid_mat("EP25_TiAccent", srgb_to_lin(0.68, 0.72, 0.78), roughness=0.24, metallic=0.92),
        "back_glass": make_solid_mat("EP25_BackGlass", srgb_to_lin(0.14, 0.19, 0.30), roughness=0.32, metallic=0.10, clearcoat=0.8),
        "cam_island": make_solid_mat("EP25_CamIsland", srgb_to_lin(0.10, 0.13, 0.22), roughness=0.22, metallic=0.25, clearcoat=0.9),
        "sapphire": make_solid_mat("EP25_Sapphire", srgb_to_lin(0.02, 0.03, 0.05), roughness=0.05, metallic=0.1, clearcoat=1.0),
        "flash_led": make_solid_mat("EP25_FlashLED", srgb_to_lin(0.95, 0.90, 0.78), roughness=0.18, emissive_rgba=srgb_to_lin(1.0, 0.96, 0.86), emissive_strength=0.4),
        "front_bezel": make_solid_mat("EP25_FrontBezel", srgb_to_lin(0.03, 0.03, 0.04), roughness=0.08, metallic=0.05, clearcoat=1.0),
        "screen_base": make_solid_mat("EP25_ScreenBase", srgb_to_lin(0.06, 0.08, 0.12), roughness=0.10, metallic=0.02, clearcoat=0.9),
        "dark_metal": make_solid_mat("EP25_DarkMetal", srgb_to_lin(0.08, 0.09, 0.11), roughness=0.35, metallic=0.72),
        "chrome": make_solid_mat("EP25_Chrome", srgb_to_lin(0.86, 0.88, 0.92), roughness=0.16, metallic=0.94),
        "rubber_seal": make_solid_mat("EP25_RubberSeal", srgb_to_lin(0.12, 0.65, 0.72), roughness=0.58, metallic=0.02),
        "pcb": make_textured_mat("EP25_PCB", texs["pcb"], None, roughness=0.36, metallic=0.18, repeat=1.0, clearcoat=0.45),
        "chip_ic": make_solid_mat("EP25_ChipIC", srgb_to_lin(0.09, 0.09, 0.11), roughness=0.44, metallic=0.08),
        "gold": make_solid_mat("EP25_Gold", srgb_to_lin(0.92, 0.74, 0.24), roughness=0.22, metallic=0.95),
        "copper": make_solid_mat("EP25_Copper", srgb_to_lin(0.84, 0.46, 0.24), roughness=0.28, metallic=0.92),
        "battery": make_textured_mat("EP25_Battery", texs["bat"], None, roughness=0.42, metallic=0.08, repeat=1.0),
        "silicone_case": make_textured_mat("EP25_SiliconeCase", *texs["sil"], roughness=0.62, metallic=0.02, repeat=3.0, normal_strength=0.25),
        "ceramic_bowl": make_textured_mat("EP25_CeramicBowl", *texs["cer"], roughness=0.14, metallic=0.02, repeat=2.0, normal_strength=0.15, clearcoat=0.85),
        "rice_bed": make_textured_mat("EP25_RiceBed", *texs["ricebed"], roughness=0.58, metallic=0.0, repeat=3.0, normal_strength=0.55),
        "rice_grain": make_solid_mat("EP25_RiceGrain", srgb_to_lin(0.95, 0.93, 0.86), roughness=0.46, metallic=0.0, clearcoat=0.15),
        "dryer_charcoal": make_solid_mat("EP25_DryerBody", srgb_to_lin(0.14, 0.15, 0.19), roughness=0.38, metallic=0.12, clearcoat=0.3),
        "accent_orange": make_solid_mat("EP25_AccentOrange", srgb_to_lin(0.94, 0.37, 0.09), roughness=0.30, metallic=0.14),
        "stress_red": make_solid_mat("EP25_StressRed", srgb_to_lin(0.92, 0.12, 0.22), roughness=0.28, metallic=0.05),
        "heat_coil": make_solid_mat("EP25_HeatCoil", srgb_to_lin(1.0, 0.32, 0.06), roughness=0.22, emissive_rgba=srgb_to_lin(1.0, 0.28, 0.04), emissive_strength=4.5),
        "fan_white": make_solid_mat("EP25_FanWhite", srgb_to_lin(0.94, 0.95, 0.97), roughness=0.28, metallic=0.04, clearcoat=0.45),
        "fan_blade": make_solid_mat("EP25_FanBlade", srgb_to_lin(0.42, 0.78, 0.92, 0.88), roughness=0.16, metallic=0.08, clearcoat=0.8, alpha=0.88),
        "indigo_badge": make_solid_mat("EP25_IndigoBadge", srgb_to_lin(0.15, 0.10, 0.40), roughness=0.26, metallic=0.25),
        "cotton": make_solid_mat("EP25_Cotton", srgb_to_lin(0.96, 0.96, 0.95), roughness=0.88, metallic=0.0),
        "palm_skin": make_solid_mat("EP25_PalmSkin", srgb_to_lin(0.88, 0.68, 0.56), roughness=0.58, metallic=0.02),
    }

    phone_col = bpy.data.collections.new("EP25_Phone")
    scene.collection.children.link(phone_col)
    build_phone_teardown(mats, phone_col)

    bowl_col = bpy.data.collections.new("EP25_Bowl")
    scene.collection.children.link(bowl_col)
    build_rice_bowl(mats, bowl_col)

    dryer_col = bpy.data.collections.new("EP25_Dryer")
    scene.collection.children.link(dryer_col)
    build_hairdryer(mats, dryer_col)

    fan_col = bpy.data.collections.new("EP25_Fan")
    scene.collection.children.link(fan_col)
    build_desk_fan(mats, fan_col)

    acc_col = bpy.data.collections.new("EP25_Acc")
    scene.collection.children.link(acc_col)
    _, plug_obj, bud_obj, palm_obj = build_accessories(mats, acc_col)

    import sys
    if "--export-only" not in sys.argv:
        only_acc = "--only-acc" in sys.argv
        render_qa(phone_col, bowl_col, dryer_col, fan_col, acc_col, plug_obj, bud_obj, palm_obj, only_acc=only_acc)

    export_collection_glb(phone_col, PHONE_GLB)
    export_collection_glb(bowl_col, BOWL_GLB)
    export_collection_glb(dryer_col, DRYER_GLB)
    export_collection_glb(fan_col, FAN_GLB)
    export_collection_glb(acc_col, ACC_GLB)

    for p in (PHONE_GLB, BOWL_GLB, DRYER_GLB, FAN_GLB, ACC_GLB):
        print("EXPORTED:", p, os.path.getsize(p))


if __name__ == "__main__":
    main()
