"""
build_ep21_blender_assets.py
Builds realistic, anatomically proportioned, seamless Blender 4.2 PBR assets
for EP21 positioned directly against `motor_hero.glb` (Honda Vario 150):
  1. blender_pipeline/assets/rider_hero.glb  (Clothed seated motorcyclist + boots + handlebar gloves)
  2. blender_pipeline/assets/glove_hero.glb  (Detailed continuous-mesh 5-finger leather riding glove)
  3. Three EEVEE Next visual-QA renders:
       - previews_ep21/blender_qa_front34.png
       - previews_ep21/blender_qa_side.png
       - previews_ep21/blender_qa_glove.png
"""

import math
import os
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ASSETS_DIR = os.path.join(ROOT_DIR, "blender_pipeline", "assets")
PREVIEWS_DIR = os.path.join(ROOT_DIR, "previews_ep21")
TEX_CACHE = os.path.join(ROOT_DIR, "blender_pipeline", "assets", "tex_ep21")
MOTOR_GLB = os.path.join(ASSETS_DIR, "motor_hero.glb")
RIDER_GLB = os.path.join(ASSETS_DIR, "rider_hero.glb")
GLOVE_GLB = os.path.join(ASSETS_DIR, "glove_hero.glb")

os.makedirs(PREVIEWS_DIR, exist_ok=True)
os.makedirs(TEX_CACHE, exist_ok=True)

# Verified Honda Vario 150 (`motor_hero.glb`) world centering offset matching ep21.html `nightBikeModelWrap`
# Three.js centers X/Z and puts min Y at 0 -> in Blender Z-up that equals subtracting (0.0, +0.0052, 0.0).
BIKE_CENTER_SHIFT = Vector((0.0, -0.0052, 0.0))

# Exact head/helmet socket coordinate in centered glTF/Blender coords
HELMET_SOCKET_BLENDER = Vector((-0.025, 0.0, 1.375))


# ---------------------------------------------------------------------------
# 1. Procedural Tiled PBR Image Textures (guaranteed glTF 2.0 export!)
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
    """Upsample a periodic coarse random grid cleanly using bilinear interpolation for zero cartesian grid lines."""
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


def generate_pbr_textures():
    """Generate crisp tileable woven Cordura, denim twill, and organic pebble-leather PNG textures."""
    size = 512
    yy, xx = np.mgrid[0:size, 0:size]
    rng = np.random.default_rng(2026)

    # A. Dark Charcoal Cordura Canvas Fabric (Touring Jacket)
    wx = np.sin(xx * (2 * math.pi * 96 / size))
    wy = np.sin(yy * (2 * math.pi * 96 / size))
    macro_var = _smooth_periodic_noise(size, 16, rng)
    weave = 0.48 + 0.14 * (wx * wy) + 0.22 * macro_var + rng.normal(0.0, 0.03, (size, size))
    val = np.clip(weave, 0.0, 1.0)
    cordura_col = np.zeros((size, size, 4), dtype=np.uint8)
    cordura_col[..., 0] = np.clip(24 + val * 14, 0, 255).astype(np.uint8)
    cordura_col[..., 1] = np.clip(29 + val * 16, 0, 255).astype(np.uint8)
    cordura_col[..., 2] = np.clip(40 + val * 20, 0, 255).astype(np.uint8)
    cordura_col[..., 3] = 255
    img_cordura = _save_png_from_rgba(os.path.join(TEX_CACHE, "cordura_col.png"), cordura_col)

    cordura_nrm = _height_to_normal_u8(val, strength=1.8)
    img_cordura_nrm = _save_png_from_rgba(os.path.join(TEX_CACHE, "cordura_nrm.png"), cordura_nrm)
    img_cordura_nrm.colorspace_settings.name = "Non-Color"

    # B. Deep Slate-Indigo Riding Denim Twill (Pants)
    twill = 0.45 + 0.18 * np.sin((xx + yy) * (2 * math.pi * 96 / size))
    twill += 0.25 * _smooth_periodic_noise(size, 20, rng) + rng.normal(0.0, 0.04, (size, size))
    tval = np.clip(twill, 0.0, 1.0)
    denim_col = np.zeros((size, size, 4), dtype=np.uint8)
    denim_col[..., 0] = np.clip(22 + tval * 16, 0, 255).astype(np.uint8)
    denim_col[..., 1] = np.clip(28 + tval * 20, 0, 255).astype(np.uint8)
    denim_col[..., 2] = np.clip(48 + tval * 26, 0, 255).astype(np.uint8)
    denim_col[..., 3] = 255
    img_denim = _save_png_from_rgba(os.path.join(TEX_CACHE, "denim_col.png"), denim_col)

    denim_nrm = _height_to_normal_u8(tval, strength=1.7)
    img_denim_nrm = _save_png_from_rgba(os.path.join(TEX_CACHE, "denim_nrm.png"), denim_nrm)
    img_denim_nrm.colorspace_settings.name = "Non-Color"

    # C. Organic Full-Grain Matte Black Touring Leather (zero grid artifacts!)
    h_lth = (
        0.40 * _smooth_periodic_noise(size, 18, rng)
        + 0.35 * _smooth_periodic_noise(size, 42, rng)
        + 0.25 * _smooth_periodic_noise(size, 84, rng)
    )
    h_lth = np.clip(h_lth + rng.normal(0.0, 0.025, (size, size)), 0.0, 1.0)
    leather_col = np.zeros((size, size, 4), dtype=np.uint8)
    leather_col[..., 0] = np.clip(20 + h_lth * 12, 0, 255).astype(np.uint8)
    leather_col[..., 1] = np.clip(22 + h_lth * 13, 0, 255).astype(np.uint8)
    leather_col[..., 2] = np.clip(27 + h_lth * 15, 0, 255).astype(np.uint8)
    leather_col[..., 3] = 255
    img_leather = _save_png_from_rgba(os.path.join(TEX_CACHE, "leather_col.png"), leather_col)

    leather_nrm = _height_to_normal_u8(h_lth, strength=1.5)
    img_leather_nrm = _save_png_from_rgba(os.path.join(TEX_CACHE, "leather_nrm.png"), leather_nrm)
    img_leather_nrm.colorspace_settings.name = "Non-Color"

    return {
        "cordura": (img_cordura, img_cordura_nrm),
        "denim": (img_denim, img_denim_nrm),
        "leather": (img_leather, img_leather_nrm),
    }


def _height_to_normal_u8(hmap, strength=2.5):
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


# ---------------------------------------------------------------------------
# 2. PBR Material Builders
# ---------------------------------------------------------------------------
def make_textured_mat(name, img_col, img_nrm, roughness=0.78, metallic=0.04, repeat=6.0, normal_strength=0.45):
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
    mp.inputs["Scale"].default_value = (repeat, repeat, 1.0)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    tex_c = nt.nodes.new("ShaderNodeTexImage")
    tex_c.image = img_col
    nt.links.new(mp.outputs["Vector"], tex_c.inputs["Vector"])
    nt.links.new(tex_c.outputs["Color"], bsdf.inputs["Base Color"])

    if img_nrm is not None:
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.image = img_nrm
        nrm_node = nt.nodes.new("ShaderNodeNormalMap")
        nrm_node.inputs["Strength"].default_value = normal_strength
        nt.links.new(mp.outputs["Vector"], tex_n.inputs["Vector"])
        nt.links.new(tex_n.outputs["Color"], nrm_node.inputs["Color"])
        nt.links.new(nrm_node.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_solid_mat(name, rgba, roughness=0.45, metallic=0.05):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


# ---------------------------------------------------------------------------
# 3. Seamless Multi-Profile Tube Loft & Organic Sculpting Utilities
# ---------------------------------------------------------------------------
def _tangent_frame(pts, i):
    if i == 0:
        t = (pts[1] - pts[0]).normalized()
    elif i == len(pts) - 1:
        t = (pts[-1] - pts[-2]).normalized()
    else:
        t = (pts[i + 1] - pts[i - 1]).normalized()
    up = Vector((0.0, 0.0, 1.0))
    if abs(t.dot(up)) > 0.96:
        up = Vector((1.0, 0.0, 0.0))
    side = t.cross(up).normalized()
    up_perp = side.cross(t).normalized()
    return t, side, up_perp


def build_loft_tube(name, centers, rx_list, ry_list, segs=24, close_caps=True,
                    fold_amp=0.0, flatten_front=0.0, collection=None):
    """
    Create an elliptical loft mesh along smooth 3D stations.
    centers: list[Vector]
    rx_list: radius along 'side' axis (lateral Y-ish or perpendicular left/right)
    ry_list: radius along 'up_perp' axis (sagittal/anterior-posterior)
    """
    bm = bmesh.new()
    rings = []
    pts = [Vector(c) for c in centers]

    for i, c in enumerate(pts):
        t, side, up_p = _tangent_frame(pts, i)
        # Keep torso/limb frames stable (project world Y onto plane if torso near vertical)
        rx = rx_list[i]
        ry = ry_list[i]
        ring = []
        for j in range(segs):
            ang = 2.0 * math.pi * j / segs
            ca = math.cos(ang)
            sa = math.sin(ang)
            lx = ca * rx
            ly = sa * ry
            # Subtle sternum/chest flatness (+Z_perp or +X forward facing) & natural cloth wrinkle relief
            if flatten_front != 0.0 and sa > 0.0:
                ly *= (1.0 - flatten_front * 0.16 * (sa ** 2))
            radial = side * lx + up_p * ly
            if fold_amp > 0.0:
                u = i / max(1, len(pts) - 1)
                wrinkle = fold_amp * (
                    math.sin(u * math.pi * 7.0 + ang * 2.0) * 0.6
                    + math.cos(u * math.pi * 13.0 - ang * 3.0) * 0.4
                )
                radial += radial.normalized() * wrinkle
            v = bm.verts.new(c + radial)
            ring.append(v)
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
    if collection is not None:
        collection.objects.link(obj)
    else:
        bpy.context.scene.collection.objects.link(obj)
    return obj


def voxel_fuse_and_smooth(objects_to_fuse, new_name, voxel_size=0.0085, smooth_iters=6, subsurf_levels=0, col=None):
    """Join overlapping anatomical parts, voxel-remesh into ONE seamless manifold garment, smooth & UV-project."""
    print(f"[JPD] Fusing {new_name} (voxel={voxel_size})...", flush=True)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objects_to_fuse:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objects_to_fuse[0]
    if len(objects_to_fuse) > 1:
        bpy.ops.object.join()
    obj = bpy.context.active_object
    obj.name = new_name

    # Apply scale/transforms
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    # Voxel Remesh fuses shoulder/chest & hip/thigh seamlessly with ZERO intersections
    rm = obj.modifiers.new("VoxelFuse", type="REMESH")
    rm.mode = "VOXEL"
    rm.voxel_size = voxel_size
    rm.use_smooth_shade = True
    bpy.ops.object.modifier_apply(modifier=rm.name)

    sm = obj.modifiers.new("OrganicSmooth", type="SMOOTH")
    sm.factor = 0.55
    sm.iterations = smooth_iters
    bpy.ops.object.modifier_apply(modifier=sm.name)

    # Optional light SubSurf only if explicitly requested
    if subsurf_levels > 0:
        ss = obj.modifiers.new("SubSurf", type="SUBSURF")
        ss.levels = subsurf_levels
        ss.render_levels = subsurf_levels
        bpy.ops.object.modifier_apply(modifier=ss.name)

    bpy.ops.object.shade_smooth()

    # Clean box/cubic UV projection in real-world meters so woven textures map distortion-free in glTF
    uv_layer = obj.data.uv_layers.new(name="UVMap")
    mesh = obj.data
    for poly in mesh.polygons:
        n = poly.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for li in poly.loop_indices:
            co = mesh.vertices[mesh.loops[li].vertex_index].co
            if ax >= ay and ax >= az:
                uv_layer.data[li].uv = (co.y * 2.2, co.z * 2.2)
            elif ay >= ax and ay >= az:
                uv_layer.data[li].uv = (co.x * 2.2, co.z * 2.2)
            else:
                uv_layer.data[li].uv = (co.x * 2.2, co.y * 2.2)

    if col is not None:
        for c in list(obj.users_collection):
            c.objects.unlink(obj)
        col.objects.link(obj)
    print(f"[JPD] Fused {new_name}: {len(mesh.polygons)} polys", flush=True)
    return obj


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


# ---------------------------------------------------------------------------
# 4. Asset B Builder: Sculpted Continuous 5-Finger Leather Riding Glove
# ---------------------------------------------------------------------------
def build_glove_model(name_prefix, mat_leather, mat_carbon, mat_strap, col, wrist_to_fingers_up=True, mirror_x=False, voxel_size=0.0034, curl_grip=False):
    """
    Build an anatomically proportioned 5-finger motorcycle leather glove centered near palm.
    - curl_grip=False (Hero Wipe Glove): relaxed ergonomic curvature (+Y palm, -Y knuckles, +Z fingers).
    - curl_grip=True  (Seated Grip Hands): fingers & thumb curl tightly around handlebar cylinder!
    """
    sx = -1.0 if mirror_x else 1.0
    parts = []

    # 1. Cuff / Gauntlet + Flattened Anatomical Palm (wider top bridge so fingers fuse with ZERO pinholes!)
    palm_stations = [
        (-0.125, 0.000, 0.044, 0.030),
        (-0.095, 0.000, 0.041, 0.026),
        (-0.068, 0.002, 0.041, 0.023),
        (-0.042, 0.004, 0.046, 0.021),
        (-0.015, 0.004, 0.050, 0.021),
        ( 0.014, 0.002, 0.051, 0.020),
        ( 0.038, 0.001, 0.049, 0.018),
        ( 0.049, 0.000, 0.046, 0.015),
    ]
    bm = bmesh.new()
    rings = []
    segs = 24
    for i, (z, yc, rx, ry) in enumerate(palm_stations):
        ring = []
        for j in range(segs):
            ang = 2.0 * math.pi * j / segs
            x = math.cos(ang) * rx
            sy = math.sin(ang)
            y = yc + sy * ry
            if sy > 0.2 and -0.04 < z < 0.03:
                y -= 0.0025 * (1.0 - abs(x) / max(rx, 0.01))
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)

    for i in range(len(rings) - 1):
        for j in range(segs):
            jn = (j + 1) % segs
            bm.faces.new((rings[i][j], rings[i][jn], rings[i + 1][jn], rings[i + 1][j]))
    c0 = bm.verts.new((0.0, palm_stations[0][1], palm_stations[0][0]))
    c1 = bm.verts.new((0.0, palm_stations[-1][1], palm_stations[-1][0]))
    for j in range(segs):
        jn = (j + 1) % segs
        bm.faces.new((c0, rings[0][jn], rings[0][j]))
        bm.faces.new((c1, rings[-1][j], rings[-1][jn]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m_palm = bpy.data.meshes.new(f"{name_prefix}_PalmRaw")
    bm.to_mesh(m_palm)
    bm.free()
    o_palm = bpy.data.objects.new(f"{name_prefix}_PalmRaw", m_palm)
    col.objects.link(o_palm)
    parts.append(o_palm)

    # 2. Four Articulated Tapered Fingers (safe wall thickness >= 3x voxel_size so zero waist pinching occurs!)
    finger_specs = [
        # x_base, radius, length, splay_x, curl_y
        (-0.033 * sx, 0.0108, 0.074, -0.002 * sx, 0.012),  # Index
        (-0.011 * sx, 0.0112, 0.081, -0.0005 * sx, 0.013), # Middle
        ( 0.011 * sx, 0.0108, 0.075,  0.001 * sx, 0.014),  # Ring
        ( 0.032 * sx, 0.0104, 0.062,  0.002 * sx, 0.014),  # Pinky (gentle uniform curve, zero frame twist)
    ]
    for idx, (fx, fr, flen, splay, curl) in enumerate(finger_specs):
        if curl_grip:
            # Wrap 130 deg clockwise into +Y (around a 2cm handlebar grip cylinder at z~0.045, y~0.022)
            f_centers = [
                Vector((fx, 0.000, 0.016)),
                Vector((fx, 0.002, 0.044)),
                Vector((fx, 0.022, 0.062)),
                Vector((fx, 0.042, 0.052)),
                Vector((fx, 0.042, 0.028)),
                Vector((fx, 0.028, 0.015)),
            ]
            f_rx = [fr * 1.20, fr * 1.05, fr * 0.96, fr * 0.88, fr * 0.78, fr * 0.45]
        else:
            f_centers = [
                Vector((fx, -0.001, 0.026)),
                Vector((fx + splay * 0.25, 0.001, 0.044)),
                Vector((fx + splay * 0.50, curl * 0.30, 0.044 + flen * 0.36)),
                Vector((fx + splay * 0.75, curl * 0.60, 0.044 + flen * 0.68)),
                Vector((fx + splay * 0.92, curl * 0.86, 0.044 + flen * 0.92)),
                Vector((fx + splay * 1.00, curl * 0.96, 0.044 + flen * 1.00)),
            ]
            f_rx = [fr * 0.98, fr * 0.90, fr * 0.88, fr * 0.86, fr * 0.80, fr * 0.56]
        f_ry = [r * 0.98 for r in f_rx]
        f_obj = build_loft_tube(f"{name_prefix}_F{idx}", f_centers, f_rx, f_ry, segs=16, close_caps=True, collection=col)
        parts.append(f_obj)

    # 3. Opposable Anatomical Thumb (smooth silhouette with zero neck pinch!)
    if curl_grip:
        t_centers = [
            Vector((-0.032 * sx, 0.006, -0.018)),
            Vector((-0.046 * sx, 0.022,  0.002)),
            Vector((-0.050 * sx, 0.040,  0.020)),
            Vector((-0.036 * sx, 0.046,  0.032)),
            Vector((-0.022 * sx, 0.042,  0.030)),
        ]
        t_rx = [0.0155, 0.0135, 0.0120, 0.0105, 0.0065]
    else:
        t_centers = [
            Vector((-0.030 * sx, 0.004, -0.024)),
            Vector((-0.046 * sx, 0.010, -0.002)),
            Vector((-0.057 * sx, 0.016,  0.022)),
            Vector((-0.061 * sx, 0.020,  0.042)),
            Vector((-0.060 * sx, 0.023,  0.056)),
            Vector((-0.059 * sx, 0.024,  0.062)),
        ]
        t_rx = [0.0145, 0.0135, 0.0126, 0.0118, 0.0106, 0.0076]
    t_obj = build_loft_tube(f"{name_prefix}_Thumb", t_centers, t_rx, t_rx, segs=16, close_caps=True, collection=col)
    parts.append(t_obj)

    # Fuse palm + 5 fingers into ONE single seamless leather glove mesh!
    # Lower smooth iterations slightly on open wipe glove so finger webs stay deeply carved and separated
    glove_body = voxel_fuse_and_smooth(
        parts,
        f"{name_prefix}_Body",
        voxel_size=voxel_size,
        smooth_iters=3 if not curl_grip else 4,
        subsurf_levels=0,
        col=col,
    )
    glove_body.data.materials.append(mat_leather)

    # 4. Sculpted Molded Carbon Knuckle Protector tightly contoured onto Dorsal Side (-Y)
    k_centers = [
        Vector((-0.040 * sx, -0.016, 0.028)),
        Vector((-0.014 * sx, -0.020, 0.032)),
        Vector(( 0.014 * sx, -0.020, 0.031)),
        Vector(( 0.038 * sx, -0.016, 0.026)),
    ]
    knuckle = build_loft_tube(
        f"{name_prefix}_KnuckleGuard",
        k_centers,
        [0.006, 0.011, 0.011, 0.006],
        [0.004, 0.007, 0.007, 0.004],
        segs=14,
        close_caps=True,
        collection=col,
    )
    assign_cubic_uvs(knuckle, scale=4.0)
    knuckle.data.materials.append(mat_carbon)
    bpy.context.view_layer.objects.active = knuckle
    knuckle.select_set(True)
    bpy.ops.object.shade_smooth()

    # 5. Sleek Wrist Closure Strap (clean, tailored cuff buckle around Z=-0.088)
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.044, depth=0.020, location=(0.0, 0.001, -0.088))
    strap = bpy.context.active_object
    strap.name = f"{name_prefix}_WristStrap"
    strap.scale = (1.02, 0.72, 1.0)
    bpy.ops.object.transform_apply(scale=True)
    bev = strap.modifiers.new("Bev", type="BEVEL")
    bev.width = 0.003
    bev.segments = 2
    bpy.ops.object.modifier_apply(modifier=bev.name)
    bpy.ops.object.shade_smooth()
    assign_cubic_uvs(strap, scale=4.0)
    strap.data.materials.append(mat_strap)
    for c in list(strap.users_collection):
        c.objects.unlink(strap)
    col.objects.link(strap)

    # Parent details to glove_body so the whole glove transforms as a clean root
    knuckle.parent = glove_body
    strap.parent = glove_body
    return glove_body


# ---------------------------------------------------------------------------
# 5. Asset A Builder: Seamless Clothed Motorcyclist Posed on Vario 150
# ---------------------------------------------------------------------------
def build_seated_rider(mats, col):
    """
    Build anatomically proportioned seated rider directly aligned to centered Vario 150 coords
    (bike faces +X, seat around X=-0.22 Z=0.71, grips around X=0.35 Y=+-0.33 Z=0.84, floorboard Z=0.176).
    """
    created = []

    # ---- A. TORSO + SLEEVES (Seamless Athletic Armored Touring Jacket) ----
    bm = bmesh.new()
    # Stronger chest/rib/back sagittal depth (rx) + fitted bottom hem wrapping neatly OVER pants waist!
    torso_stations = [
        (-0.240, 0.675, 0.155, 0.172, 0.002),  # fitted hem overlapping hip/pants
        (-0.228, 0.735, 0.148, 0.165, 0.004),  # hip belt tuck
        (-0.205, 0.815, 0.132, 0.152, 0.005),  # tailored waist
        (-0.172, 0.895, 0.142, 0.164, 0.004),  # lower ribcage / obliques
        (-0.138, 0.980, 0.156, 0.180, 0.003),  # full athletic chest / upper back
        (-0.105, 1.060, 0.162, 0.194, 0.002),  # pectorals & latissimus spread
        (-0.078, 1.140, 0.145, 0.200, 0.001),  # wide shoulder yoke (~42cm human breadth)
        (-0.055, 1.198, 0.105, 0.155, 0.000),  # trapezius slope into neck
        (-0.038, 1.238, 0.076, 0.086, 0.000),  # storm collar base
    ]
    segs = 32
    rings = []
    for i, (cx, cz, rx, ry, fold) in enumerate(torso_stations):
        u = i / (len(torso_stations) - 1)
        tilt = -0.24 * (1.0 - 0.3 * u)  # slight forward torso pitch in XZ
        ring = []
        for j in range(segs):
            ang = 2.0 * math.pi * j / segs  # 0=+X (chest front), PI=-X (back spine), +-PI/2=shoulders/sides
            ca, sa = math.cos(ang), math.sin(ang)
            dx = ca * rx
            dy = sa * ry
            # Flatten front sternum slightly & carve subtle spine valley down back for realism
            if ca > 0.3 and 0.35 < u < 0.82:
                dx *= 0.93
            if ca < -0.5 and 0.25 < u < 0.85:
                dx += 0.012 * (1.0 - abs(sa))
            # Subtle realistic jacket cloth wrinkles around waist/rib flex
            w = fold * math.sin(u * math.pi * 6.0 + ang * 3.0)
            px = cx + dx * math.cos(tilt) + w * ca
            py = dy + w * sa
            pz = cz - dx * math.sin(tilt)
            ring.append(bm.verts.new((px, py, pz)))
        rings.append(ring)

    for i in range(len(rings) - 1):
        for j in range(segs):
            jn = (j + 1) % segs
            bm.faces.new((rings[i][j], rings[i][jn], rings[i + 1][jn], rings[i + 1][j]))
    c0 = bm.verts.new((torso_stations[0][0], 0.0, torso_stations[0][1]))
    c1 = bm.verts.new((torso_stations[-1][0], 0.0, torso_stations[-1][1]))
    for j in range(segs):
        jn = (j + 1) % segs
        bm.faces.new((c0, rings[0][jn], rings[0][j]))
        bm.faces.new((c1, rings[-1][j], rings[-1][jn]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m_torso = bpy.data.meshes.new("Torso_CoreRaw")
    bm.to_mesh(m_torso)
    bm.free()
    o_torso = bpy.data.objects.new("Torso_CoreRaw", m_torso)
    col.objects.link(o_torso)
    jacket_parts = [o_torso]

    # Left (+Y) & Right (-Y) Continuous Arms starting DEEP inside shoulder/chest -> reaching exact Vario grips
    arm_paths = {
        "L": [
            Vector((-0.080,  0.115, 1.125)),  # anchored inside shoulder socket
            Vector((-0.072,  0.175, 1.120)),  # deltoid cap
            Vector((-0.042,  0.225, 1.060)),  # upper bicep
            Vector(( 0.018,  0.262, 0.975)),  # mid upper arm
            Vector(( 0.095,  0.288, 0.905)),  # natural bent elbow
            Vector(( 0.195,  0.310, 0.870)),  # proximal forearm
            Vector(( 0.285,  0.326, 0.850)),  # wrist before glove gauntlet
            Vector(( 0.340,  0.335, 0.840)),  # inside grip cuff
        ],
        "R": [
            Vector((-0.080, -0.115, 1.125)),
            Vector((-0.072, -0.175, 1.120)),
            Vector((-0.042, -0.220, 1.060)),
            Vector(( 0.025, -0.255, 0.980)),
            Vector(( 0.110, -0.280, 0.915)),
            Vector(( 0.215, -0.300, 0.880)),
            Vector(( 0.310, -0.314, 0.860)),
            Vector(( 0.370, -0.320, 0.852)),
        ],
    }
    arm_rx = [0.074, 0.070, 0.060, 0.055, 0.052, 0.046, 0.038, 0.035]
    arm_ry = [0.078, 0.072, 0.062, 0.056, 0.054, 0.047, 0.039, 0.036]
    for side_key, pts in arm_paths.items():
        sleeve = build_loft_tube(
            f"Sleeve_{side_key}",
            pts,
            arm_rx,
            arm_ry,
            segs=20,
            close_caps=True,
            fold_amp=0.0025,
            collection=col,
        )
        jacket_parts.append(sleeve)

    # Fuse torso + L sleeve + R sleeve seamlessly into ONE real continuous touring jacket!
    jacket_mesh = voxel_fuse_and_smooth(
        jacket_parts,
        "Rider_Jacket",
        voxel_size=0.0085,
        smooth_iters=6,
        subsurf_levels=0,
        col=col,
    )
    jacket_mesh.data.materials.append(mats["cordura"])
    created.append(jacket_mesh)

    # ---- B. TAILORED COLLAR + BALACLAVA NECK GAITER (bridges torso -> helmet seamlessly!) ----
    collar_pts = [
        Vector((-0.042, 0.0, 1.215)),
        Vector((-0.036, 0.0, 1.250)),
        Vector((-0.030, 0.0, 1.280)),
    ]
    storm_collar = build_loft_tube(
        "Rider_StormCollar",
        collar_pts,
        [0.088, 0.082, 0.076],
        [0.094, 0.086, 0.080],
        segs=24,
        close_caps=True,
        collection=col,
    )
    bpy.ops.object.select_all(action="DESELECT")
    storm_collar.select_set(True)
    bpy.context.view_layer.objects.active = storm_collar
    bpy.ops.object.shade_smooth()
    assign_cubic_uvs(storm_collar, scale=3.0)
    storm_collar.data.materials.append(mats["armor"])
    created.append(storm_collar)

    neck_pts = [
        Vector((-0.032, 0.0, 1.245)),
        Vector((-0.028, 0.0, 1.310)),
        Vector((-0.025, 0.0, 1.380)),
    ]
    balaclava = build_loft_tube(
        "Rider_NeckBalaclava",
        neck_pts,
        [0.064, 0.060, 0.068],
        [0.066, 0.062, 0.070],
        segs=24,
        close_caps=True,
        collection=col,
    )
    bpy.ops.object.select_all(action="DESELECT")
    balaclava.select_set(True)
    bpy.context.view_layer.objects.active = balaclava
    bpy.ops.object.shade_smooth()
    balaclava.data.materials.append(mats["balaclava"])
    created.append(balaclava)

    # Molded Low-Profile Waist Trim Belt (subtle clean touring hem accent, NO chest rod!)
    hem_pts = [
        Vector((-0.240, 0.0, 0.678)),
        Vector((-0.236, 0.0, 0.700)),
    ]
    hem_trim = build_loft_tube(
        "Rider_JacketHem",
        hem_pts,
        [0.176, 0.174],
        [0.156, 0.154],
        segs=28,
        close_caps=True,
        collection=col,
    )
    bpy.ops.object.select_all(action="DESELECT")
    hem_trim.select_set(True)
    bpy.context.view_layer.objects.active = hem_trim
    bpy.ops.object.shade_smooth()
    hem_trim.data.materials.append(mats["armor"])
    created.append(hem_trim)

    # Molded Low-Profile Shoulder Armor Caps (embedded smoothly on deltoid)
    for sy_sign, sk in [(1.0, "L"), (-1.0, "R")]:
        cap = build_loft_tube(
            f"Rider_ShoulderArmor_{sk}",
            [
                Vector((-0.088, sy_sign * 0.172, 1.158)),
                Vector((-0.068, sy_sign * 0.204, 1.125)),
                Vector((-0.044, sy_sign * 0.222, 1.072)),
            ],
            [0.030, 0.038, 0.024],
            [0.024, 0.026, 0.018],
            segs=16,
            close_caps=True,
            collection=col,
        )
        bpy.ops.object.select_all(action="DESELECT")
        cap.select_set(True)
        bpy.context.view_layer.objects.active = cap
        bpy.ops.object.shade_smooth()
        cap.data.materials.append(mats["armor"])
        created.append(cap)

    # ---- C. SEAMLESS RIDING PANTS (Pelvis Seated Solidly on Seat -> Knees -> Ankles) ----
    pelvis = build_loft_tube(
        "Pants_PelvisRaw",
        [
            Vector((-0.242, 0.0, 0.665)),
            Vector((-0.232, 0.0, 0.720)),
            Vector((-0.218, 0.0, 0.775)),
        ],
        [0.148, 0.142, 0.128],
        [0.128, 0.132, 0.118],
        segs=24,
        close_caps=True,
        collection=col,
    )
    pants_parts = [pelvis]
    for sy_sign, sk in [(1.0, "L"), (-1.0, "R")]:
        leg_pts = [
            Vector((-0.218, sy_sign * 0.105, 0.720)),  # hip socket tucked under jacket
            Vector((-0.112, sy_sign * 0.140, 0.678)),  # muscular upper thigh
            Vector(( 0.018, sy_sign * 0.165, 0.625)),  # mid thigh
            Vector(( 0.128, sy_sign * 0.176, 0.558)),  # anatomical bent knee
            Vector(( 0.178, sy_sign * 0.172, 0.445)),  # upper shin + calf swell
            Vector(( 0.200, sy_sign * 0.166, 0.340)),  # mid calf
            Vector(( 0.210, sy_sign * 0.162, 0.245)),  # fitted ankle cuff over boot
        ]
        leg = build_loft_tube(
            f"Leg_{sk}",
            leg_pts,
            [0.095, 0.088, 0.078, 0.068, 0.066, 0.060, 0.052],
            [0.090, 0.084, 0.074, 0.066, 0.064, 0.058, 0.050],
            segs=20,
            close_caps=True,
            fold_amp=0.0024,
            collection=col,
        )
        pants_parts.append(leg)

    pants_mesh = voxel_fuse_and_smooth(
        pants_parts,
        "Rider_Pants",
        voxel_size=0.0090,
        smooth_iters=5,
        subsurf_levels=0,
        col=col,
    )
    pants_mesh.data.materials.append(mats["denim"])
    created.append(pants_mesh)

    # ---- D. TOURING BOOTS PLANTED FLAT ON VARIO FLOORBOARD (Z = 0.176) ----
    for sy_sign, sk in [(1.0, "L"), (-1.0, "R")]:
        # Sculpt continuous boot foot+shaft loft sitting cleanly on Z=0.176 floorboard
        by = sy_sign * 0.162
        boot_pts = [
            Vector((0.206, by, 0.285)),  # shaft tucked inside pant cuff
            Vector((0.205, by, 0.235)),  # ankle joint
            Vector((0.215, by + sy_sign * 0.004, 0.208)),  # instep bridge
            Vector((0.268, by + sy_sign * 0.008, 0.198)),  # mid foot
            Vector((0.328, by + sy_sign * 0.012, 0.195)),  # toe box
            Vector((0.358, by + sy_sign * 0.014, 0.192)),  # toe tip
        ]
        boot_rx = [0.050, 0.047, 0.052, 0.051, 0.045, 0.025]
        boot_ry = [0.046, 0.042, 0.036, 0.028, 0.024, 0.014]
        boot_upper = build_loft_tube(
            f"Rider_BootUpper_{sk}",
            boot_pts,
            boot_rx,
            boot_ry,
            segs=18,
            close_caps=True,
            collection=col,
        )
        # Sculpted flat rubber sole planted exactly at Z = 0.176 .. 0.194
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.266, by + sy_sign * 0.008, 0.185))
        sole = bpy.context.active_object
        sole.name = f"Rider_BootSole_{sk}"
        sole.scale = (0.190, 0.092, 0.018)
        sole.rotation_euler = (0.0, 0.0, sy_sign * 0.06)
        bpy.ops.object.transform_apply(scale=True, rotation=True)
        bev = sole.modifiers.new("Bev", type="BEVEL")
        bev.width = 0.006
        bev.segments = 2
        bpy.ops.object.modifier_apply(modifier=bev.name)
        bpy.ops.object.shade_smooth()
        for c in list(sole.users_collection):
            c.objects.unlink(sole)
        col.objects.link(sole)

        boot_fused = voxel_fuse_and_smooth(
            [boot_upper, sole],
            f"Rider_Boot_{sk}",
            voxel_size=0.0060,
            smooth_iters=2,
            subsurf_levels=0,
            col=col,
        )
        boot_fused.data.materials.append(mats["leather"])
        created.append(boot_fused)

    # ---- E. SEATED CURLED LEATHER GLOVES GRIPPING VARIO 150 HANDLEBARS ----
    # When local +Z points forearm->palm->knuckles, -Y faces UP (knuckles) and +Y faces DOWN onto grip,
    # pitch ~+90deg puts +Z forward (+X) onto the handlebar and curled fingers wrapping below the bar!
    grip_targets = [
        ("L", Vector((0.352,  0.3348, 0.840)), (math.radians(82),  math.radians(-10), math.radians(102))),
        ("R", Vector((0.390, -0.3262, 0.858)), (math.radians(82),  math.radians(10),  math.radians(78))),
    ]
    for sk, g_pos, g_rot in grip_targets:
        seated_glove = build_glove_model(
            f"Rider_Hand_{sk}",
            mats["leather"],
            mats["carbon"],
            mats["strap"],
            col,
            mirror_x=(sk == "R"),
            voxel_size=0.0046,
            curl_grip=True,
        )
        seated_glove.location = g_pos
        seated_glove.rotation_euler = g_rot
        created.append(seated_glove)
        created.extend(list(seated_glove.children))

    return created


# ---------------------------------------------------------------------------
# 6. Build Proxy Helmet + Render Fast EEVEE Verification Stills
# ---------------------------------------------------------------------------
def build_proxy_helmet_for_qa(location, mats, col):
    """Temporary helmet proxy at exact HELMET_SOCKET_BLENDER ONLY for Blender visual QA (deleted before export!)."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=0.155, location=location)
    h = bpy.context.active_object
    h.name = "QA_Proxy_Helmet"
    h.scale = (1.18, 0.90, 1.06)
    bpy.ops.object.transform_apply(scale=True)
    bpy.ops.object.shade_smooth()
    h.data.materials.append(make_solid_mat("QA_Helmet_Mat", (0.94, 0.96, 0.98, 1.0), roughness=0.14))

    # Forward chin & smoked visor band facing +X so facing direction is crystal clear in QA render!
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.162, depth=0.105, location=location + Vector((0.035, 0.0, -0.005)))
    v = bpy.context.active_object
    v.name = "QA_Proxy_Visor"
    v.scale = (1.16, 0.92, 1.0)
    bpy.ops.object.transform_apply(scale=True)
    bpy.ops.object.shade_smooth()
    v.data.materials.append(make_solid_mat("QA_Visor_Mat", (0.08, 0.14, 0.22, 1.0), roughness=0.06, metallic=0.15))

    for o in (h, v):
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)
    return [h, v]


def render_qa_stills(rider_col, bike_col, glove_col):
    print("[JPD] Rendering 3 QA stills (Cycles CPU fast preview w/ OIDN)...", flush=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 10
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.06
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.max_bounces = 4
    scene.render.resolution_x = 480
    scene.render.resolution_y = 640
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "AgX"

    # Neutral bright workshop studio lighting for clear anatomical inspection
    world = bpy.data.worlds.new("QA_World")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.16, 0.20, 0.28, 1.0)
    bg.inputs["Strength"].default_value = 1.6

    bpy.ops.object.light_add(type="AREA", location=(2.2, -1.8, 2.5))
    key = bpy.context.active_object
    key.data.energy = 320.0
    key.data.size = 2.5

    bpy.ops.object.light_add(type="AREA", location=(-1.8, 2.0, 2.2))
    rim = bpy.context.active_object
    rim.data.energy = 240.0
    rim.data.size = 2.0

    # Ground plane
    bpy.ops.mesh.primitive_plane_add(size=12.0, location=(0.0, 0.0, 0.0))
    ground = bpy.context.active_object
    ground.data.materials.append(make_solid_mat("QA_Floor", (0.14, 0.16, 0.20, 1.0), roughness=0.55))

    bpy.ops.object.camera_add(location=(2.2, -1.55, 1.35))
    cam = bpy.context.active_object
    scene.camera = cam
    tgt = bpy.data.objects.new("QA_Target", None)
    tgt.location = (0.05, 0.0, 0.85)
    scene.collection.objects.link(tgt)
    con = cam.constraints.new("TRACK_TO")
    con.target = tgt
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"
    cam.data.lens = 42.0

    qa_col = bpy.data.collections.new("QA_Temp")
    scene.collection.children.link(qa_col)
    proxy_objs = build_proxy_helmet_for_qa(HELMET_SOCKET_BLENDER, {}, qa_col)

    # Render 1: Front 3/4 seated hero on Honda Vario 150
    glove_col.hide_render = True
    bike_col.hide_render = False
    rider_col.hide_render = False
    scene.render.filepath = os.path.join(PREVIEWS_DIR, "blender_qa_front34.png")
    bpy.ops.render.render(write_still=True)

    # Render 2: Clean side profile verifying pelvis-on-seat, hands-on-grips, boots-on-floorboard
    cam.location = (0.0, -2.85, 0.88)
    tgt.location = (0.0, 0.0, 0.82)
    scene.render.filepath = os.path.join(PREVIEWS_DIR, "blender_qa_side.png")
    bpy.ops.render.render(write_still=True)

    # Render 3: Isolated 5-finger leather riding glove close-up (drop floor so cuff stays visible!)
    bike_col.hide_render = True
    rider_col.hide_render = True
    qa_col.hide_render = True
    glove_col.hide_render = False
    ground.location.z = -0.35
    cam.location = (0.04, -0.38, 0.02)
    tgt.location = (0.0, 0.0, -0.01)
    cam.data.lens = 50.0
    scene.render.filepath = os.path.join(PREVIEWS_DIR, "blender_qa_glove.png")
    bpy.ops.render.render(write_still=True)

    # Clean up temporary QA scene items
    for o in list(proxy_objs) + [key, rim, ground, cam, tgt]:
        if o.name in bpy.data.objects:
            bpy.data.objects.remove(bpy.data.objects[o.name], do_unlink=True)
    bpy.data.collections.remove(qa_col)


def main():
    import sys
    glove_only = "--glove-only" in sys.argv
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    bike_col = bpy.data.collections.new("Bike_Ref")
    scene.collection.children.link(bike_col)
    if not glove_only:
        # Import motor_hero.glb and shift to centered space matching ep21.html nightBikeModelWrap
        bpy.ops.import_scene.gltf(filepath=MOTOR_GLB)
        for o in list(bpy.data.objects):
            for c in list(o.users_collection):
                c.objects.unlink(o)
            bike_col.objects.link(o)
            if o.parent is None:
                o.location += BIKE_CENTER_SHIFT

    bpy.context.view_layer.update()

    texs = generate_pbr_textures()
    mats = {
        "cordura": make_textured_mat("JPD_Cordura_Mat", *texs["cordura"], roughness=0.84, metallic=0.04, repeat=3.2, normal_strength=0.35),
        "denim": make_textured_mat("JPD_Denim_Mat", *texs["denim"], roughness=0.88, metallic=0.02, repeat=3.6, normal_strength=0.32),
        "leather": make_textured_mat("JPD_Leather_Mat", *texs["leather"], roughness=0.46, metallic=0.06, repeat=2.0, normal_strength=0.22),
        "armor": make_solid_mat("JPD_Armor_Mat", (0.045, 0.055, 0.082, 1.0), roughness=0.56, metallic=0.16),
        "balaclava": make_solid_mat("JPD_Balaclava_Mat", (0.028, 0.032, 0.045, 1.0), roughness=0.92, metallic=0.02),
        "carbon": make_solid_mat("JPD_Carbon_Mat", (0.032, 0.038, 0.052, 1.0), roughness=0.28, metallic=0.45),
        "strap": make_solid_mat("JPD_StrapOrange_Mat", (0.88, 0.25, 0.04, 1.0), roughness=0.32, metallic=0.25),
    }

    rider_col = bpy.data.collections.new("Rider_Hero")
    scene.collection.children.link(rider_col)
    if not glove_only:
        build_seated_rider(mats, rider_col)

    glove_col = bpy.data.collections.new("Glove_Hero")
    scene.collection.children.link(glove_col)
    build_glove_model("Hero_WipeGlove", mats["leather"], mats["carbon"], mats["strap"], glove_col, voxel_size=0.0019)

    # 1. Visual QA renders first (verifying anatomy + Vario contact BEFORE export!)
    if glove_only:
        # Render ONLY glove QA still cleanly without re-rendering full bike+rider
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
        bg.inputs["Color"].default_value = (0.16, 0.20, 0.28, 1.0)
        bg.inputs["Strength"].default_value = 1.6
        bpy.ops.object.light_add(type="AREA", location=(1.2, -1.5, 1.5))
        key = bpy.context.active_object
        key.data.energy = 240.0
        bpy.ops.object.camera_add(location=(0.04, -0.38, 0.02))
        cam = bpy.context.active_object
        scene.camera = cam
        tgt = bpy.data.objects.new("QA_Target", None)
        tgt.location = (0.0, 0.0, -0.01)
        scene.collection.objects.link(tgt)
        con = cam.constraints.new("TRACK_TO")
        con.target = tgt
        con.track_axis = "TRACK_NEGATIVE_Z"
        con.up_axis = "UP_Y"
        cam.data.lens = 50.0
        scene.render.filepath = os.path.join(PREVIEWS_DIR, "blender_qa_glove.png")
        bpy.ops.render.render(write_still=True)
        for o in (key, cam, tgt):
            bpy.data.objects.remove(o, do_unlink=True)
    else:
        render_qa_stills(rider_col, bike_col, glove_col)

    # 2. Export Glove_Hero cleanly to glove_hero.glb
    bpy.ops.object.select_all(action="DESELECT")
    for o in glove_col.objects:
        o.hide_viewport = False
        o.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=GLOVE_GLB,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_normals=True,
        export_texcoords=True,
        export_materials="EXPORT",
    )

    if not glove_only:
        # 3. Export Rider_Hero cleanly to rider_hero.glb (without Vario or isolated glove!)
        bpy.ops.object.select_all(action="DESELECT")
        for o in rider_col.objects:
            o.hide_viewport = False
            o.select_set(True)
        bpy.ops.export_scene.gltf(
            filepath=RIDER_GLB,
            export_format="GLB",
            use_selection=True,
            export_apply=True,
            export_normals=True,
            export_texcoords=True,
            export_materials="EXPORT",
        )
        print("EXPORTED_RIDER:", RIDER_GLB, os.path.getsize(RIDER_GLB), "tris~", sum(len(o.data.polygons) for o in rider_col.objects if o.type == "MESH"))

    print("EXPORTED_GLOVE:", GLOVE_GLB, os.path.getsize(GLOVE_GLB), "tris~", sum(len(o.data.polygons) for o in glove_col.objects if o.type == "MESH"))
    print("HELMET_SOCKET_BLENDER:", tuple(HELMET_SOCKET_BLENDER))


if __name__ == "__main__":
    main()
