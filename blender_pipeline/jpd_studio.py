"""
jpd_studio.py — Realistic PBR 3D Studio Engine for @janganpanikdulu (Blender 4.2.16 LTS)
Targets vertical 9:16 (1080x1920) product-viz / mechanical cutaway realism with AgX tone mapping,
procedural anisotropic metals, glass, SSS, studio cyclorama backdrops, and Colab Cycles presets.
"""

import math
import bpy
import bmesh
from mathutils import Vector, Euler


STUDIO_PRESETS = {
    "cyan_tech": {
        "center": (0.14, 0.44, 0.62, 1.0),
        "edge": (0.04, 0.17, 0.28, 1.0),
        "key_color": (1.0, 0.98, 0.95),
        "fill_color": (0.78, 0.90, 1.0),
        "rim_color": (0.85, 0.95, 1.0),
    },
    "indigo_jpd": {
        "center": (0.13, 0.08, 0.39, 1.0),
        "edge": (0.022, 0.014, 0.085, 1.0),
        "key_color": (1.0, 0.98, 0.96),
        "fill_color": (0.64, 0.72, 1.0),
        "rim_color": (1.0, 0.34, 0.05),
    },
    "warm_macro": {
        "center": (0.45, 0.30, 0.16, 1.0),
        "edge": (0.14, 0.09, 0.05, 1.0),
        "key_color": (1.0, 0.93, 0.84),
        "fill_color": (0.85, 0.90, 1.0),
        "rim_color": (1.0, 0.82, 0.56),
    },
    "clean_light": {
        "center": (0.88, 0.91, 0.95, 1.0),
        "edge": (0.58, 0.66, 0.76, 1.0),
        "key_color": (1.0, 0.99, 0.97),
        "fill_color": (0.86, 0.92, 1.0),
        "rim_color": (1.0, 1.0, 1.0),
    },
}


def init_scene(fps=30, frames=120, render_mode="preview"):
    """Reset the Blender scene cleanly and lock 9:16 vertical format + AgX color management."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    scene.render.resolution_x = 1080
    scene.render.resolution_y = 1920
    scene.render.pixel_aspect_x = 1.0
    scene.render.pixel_aspect_y = 1.0
    scene.render.fps = int(fps)
    scene.frame_start = 1
    scene.frame_end = int(frames)
    scene.frame_set(1)

    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.color_depth = "8"
    scene.render.film_transparent = False

    # AgX Color Management (Blender 4.2)
    vs = scene.view_settings
    try:
        vs.view_transform = "AgX"
        try:
            vs.look = "AgX - Medium High Contrast"
        except Exception:
            vs.look = "None"
    except Exception:
        vs.view_transform = "Filmic"
    vs.exposure = 0.0
    vs.gamma = 1.0

    configure_render(scene, mode=render_mode)
    return scene


def configure_render(scene=None, mode="preview"):
    """Configure Cycles/EEVEE settings for local preview vs Google Colab Cycles GPU."""
    if scene is None:
        scene = bpy.context.scene

    if mode == "eevee_local":
        scene.render.engine = "BLENDER_EEVEE_NEXT"
        scene.render.resolution_percentage = 100
        if hasattr(scene, "eevee"):
            scene.eevee.taa_render_samples = 32
            if hasattr(scene.eevee, "use_raytracing"):
                scene.eevee.use_raytracing = False
        return scene

    scene.render.engine = "CYCLES"
    c = scene.cycles
    c.device = "CPU"
    c.use_adaptive_sampling = True
    c.use_denoising = True
    c.denoiser = "OPENIMAGEDENOISE"
    c.sample_clamp_indirect = 10.0

    if mode == "preview":
        scene.render.resolution_percentage = 50  # 540x960 fast faithful preview
        c.samples = 24
        c.adaptive_threshold = 0.04
        if hasattr(c, "denoising_prefilter"):
            c.denoising_prefilter = "FAST"
        c.max_bounces = 6
        c.diffuse_bounces = 3
        c.glossy_bounces = 3
        c.transmission_bounces = 4
        c.transparent_max_bounces = 4
    elif mode == "cycles_colab":
        scene.render.resolution_percentage = 100  # 1080x1920 production master
        c.samples = 64
        c.adaptive_threshold = 0.02
        if hasattr(c, "denoising_prefilter"):
            c.denoising_prefilter = "ACCURATE"
        c.use_persistent_data = True
        c.max_bounces = 8
        c.diffuse_bounces = 4
        c.glossy_bounces = 4
        c.transmission_bounces = 6
        c.transparent_max_bounces = 6
    else:
        raise ValueError(f"Unknown render_mode: {mode!r}")

    return scene


def _get_or_create_collection(name="JPD_Studio"):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col


def link_to_collection(obj, collection_name="JPD_Scene"):
    col = _get_or_create_collection(collection_name)
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)
    return obj


def setup_studio(style="cyan_tech", key_energy=180.0, fill_energy=75.0, rim_energy=140.0):
    """
    Build a decoupled Studio World (screen-space radial cyclorama for Camera rays +
    bright studio softbox reflection environment for glossy/metallic rays) and a 3-point
    area softbox lighting rig.
    """
    preset = STUDIO_PRESETS.get(style, STUDIO_PRESETS["cyan_tech"])
    scene = bpy.context.scene

    world = bpy.data.worlds.new(f"JPD_World_{style}")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    out.location = (900, 0)

    mix_shader = nt.nodes.new("ShaderNodeMixShader")
    mix_shader.location = (680, 0)

    light_path = nt.nodes.new("ShaderNodeLightPath")
    light_path.location = (420, 320)

    # --- Branch 1: Camera-visible smooth radial studio backdrop (9:16 aspect corrected) ---
    tc_cam = nt.nodes.new("ShaderNodeTexCoord")
    tc_cam.location = (-700, 180)

    sub = nt.nodes.new("ShaderNodeVectorMath")
    sub.operation = "SUBTRACT"
    sub.inputs[1].default_value = (0.5, 0.52, 0.0)
    sub.location = (-480, 180)

    scale = nt.nodes.new("ShaderNodeVectorMath")
    scale.operation = "MULTIPLY"
    scale.inputs[1].default_value = (1.0, 1920.0 / 1080.0, 0.0)
    scale.location = (-280, 180)

    length = nt.nodes.new("ShaderNodeVectorMath")
    length.operation = "LENGTH"
    length.location = (-80, 180)

    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.clamp = True
    map_r.inputs["From Min"].default_value = 0.0
    map_r.inputs["From Max"].default_value = 0.88
    map_r.location = (110, 180)

    ramp_cam = nt.nodes.new("ShaderNodeValToRGB")
    ramp_cam.color_ramp.interpolation = "EASE"
    ramp_cam.color_ramp.elements[0].position = 0.0
    ramp_cam.color_ramp.elements[0].color = preset["center"]
    ramp_cam.color_ramp.elements[1].position = 1.0
    ramp_cam.color_ramp.elements[1].color = preset["edge"]
    ramp_cam.location = (290, 180)

    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.inputs["Strength"].default_value = 1.0
    bg_cam.location = (490, 140)

    # --- Branch 2: Studio Softbox HDRI-like reflection environment for PBR metals ---
    tc_env = nt.nodes.new("ShaderNodeTexCoord")
    tc_env.location = (-700, -180)

    sep_env = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_env.location = (-480, -180)

    ramp_env = nt.nodes.new("ShaderNodeValToRGB")
    ramp_env.color_ramp.interpolation = "B_SPLINE"
    el0 = ramp_env.color_ramp.elements[0]
    el0.position = 0.0
    el0.color = (0.06, 0.09, 0.14, 1.0)
    el1 = ramp_env.color_ramp.elements[1]
    el1.position = 0.42
    el1.color = (0.28, 0.34, 0.42, 1.0)
    el2 = ramp_env.color_ramp.elements.new(0.56)
    el2.color = (0.95, 0.97, 1.0, 1.0)
    el3 = ramp_env.color_ramp.elements.new(0.76)
    el3.color = (0.22, 0.27, 0.34, 1.0)
    el4 = ramp_env.color_ramp.elements.new(0.92)
    el4.color = (1.15, 1.15, 1.18, 1.0)
    ramp_env.location = (-220, -180)

    bg_env = nt.nodes.new("ShaderNodeBackground")
    bg_env.inputs["Strength"].default_value = 0.95
    bg_env.location = (490, -140)

    # Links
    nt.links.new(tc_cam.outputs["Window"], sub.inputs[0])
    nt.links.new(sub.outputs["Vector"], scale.inputs[0])
    nt.links.new(scale.outputs["Vector"], length.inputs[0])
    nt.links.new(length.outputs["Value"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], ramp_cam.inputs["Fac"])
    nt.links.new(ramp_cam.outputs["Color"], bg_cam.inputs["Color"])

    nt.links.new(tc_env.outputs["Generated"], sep_env.inputs["Vector"])
    nt.links.new(sep_env.outputs["Z"], ramp_env.inputs["Fac"])
    nt.links.new(ramp_env.outputs["Color"], bg_env.inputs["Color"])

    nt.links.new(light_path.outputs["Is Camera Ray"], mix_shader.inputs["Fac"])
    nt.links.new(bg_env.outputs["Background"], mix_shader.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix_shader.inputs[2])
    nt.links.new(mix_shader.outputs["Shader"], out.inputs["Surface"])

    # --- 3-Point Studio Area Softboxes ---
    target = bpy.data.objects.get("JPD_Studio_Aim")
    if target is None:
        target = bpy.data.objects.new("JPD_Studio_Aim", None)
        target.location = (0.0, 0.0, 0.0)
        link_to_collection(target, "JPD_Studio")

    def _add_softbox(name, loc, size, size_y, energy, color, spread_deg=85.0):
        ldata = bpy.data.lights.new(name=name, type="AREA")
        ldata.shape = "RECTANGLE"
        ldata.size = size
        ldata.size_y = size_y
        ldata.energy = energy
        ldata.color = color
        if hasattr(ldata, "spread"):
            ldata.spread = math.radians(spread_deg)
        lobj = bpy.data.objects.new(name, ldata)
        lobj.location = loc
        link_to_collection(lobj, "JPD_Studio")
        trk = lobj.constraints.new(type="TRACK_TO")
        trk.target = target
        trk.track_axis = "TRACK_NEGATIVE_Z"
        trk.up_axis = "UP_Y"
        return lobj

    key = _add_softbox("Key_Softbox", (-2.6, -3.0, 2.4), 2.4, 3.2, key_energy, preset["key_color"], 90.0)
    fill = _add_softbox("Fill_Softbox", (3.1, -2.4, 0.7), 3.2, 2.6, fill_energy, preset["fill_color"], 115.0)
    rim = _add_softbox("Rim_Softbox", (1.8, 3.0, 2.4), 2.8, 1.6, rim_energy, preset["rim_color"], 72.0)

    out_lights = {"world": world, "key": key, "fill": fill, "rim": rim, "aim": target}
    if style == "indigo_jpd":
        rim_kick = _add_softbox(
            "Rim_Kick_Orange", (-2.7, 2.2, 0.5), 2.2, 2.0, rim_energy * 0.85, preset["rim_color"], 75.0
        )
        out_lights["rim_kick"] = rim_kick
    return out_lights


def setup_camera(location=(0.0, -3.2, 0.25), target=(0.0, 0.0, 0.0), lens=65.0, fstop=None):
    """Create a tracked studio camera; passes optional fstop for shallow macro DoF."""
    scene = bpy.context.scene
    tgt = bpy.data.objects.new("JPD_Cam_Target", None)
    tgt.empty_display_type = "PLAIN_AXES"
    tgt.empty_display_size = 0.2
    tgt.location = target
    link_to_collection(tgt, "JPD_Studio")

    cam_data = bpy.data.cameras.new("JPD_Camera")
    cam_data.lens = float(lens)
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.01
    cam_data.clip_end = 100.0

    if fstop is not None:
        cam_data.dof.use_dof = True
        cam_data.dof.focus_object = tgt
        cam_data.dof.aperture_fstop = float(fstop)
    else:
        cam_data.dof.use_dof = False

    cam = bpy.data.objects.new("JPD_Camera", cam_data)
    cam.location = location
    link_to_collection(cam, "JPD_Studio")

    trk = cam.constraints.new(type="TRACK_TO")
    trk.target = tgt
    trk.track_axis = "TRACK_NEGATIVE_Z"
    trk.up_axis = "UP_Y"

    scene.camera = cam
    return cam, tgt


def _set_bsdf(bsdf, name, value):
    if name in bsdf.inputs:
        bsdf.inputs[name].default_value = value


def make_material(preset="brushed_steel", name=None, **overrides):
    """Create procedural PBR materials calibrated for Blender 4.2 Principled BSDF."""
    mat_name = name or f"JPD_Mat_{preset}"
    mat = bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (650, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (320, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    if preset in ("brushed_steel", "brushed_brass"):
        is_brass = preset == "brushed_brass"
        base_col = overrides.get(
            "base_color",
            (0.84, 0.62, 0.23, 1.0) if is_brass else (0.58, 0.61, 0.65, 1.0),
        )
        _set_bsdf(bsdf, "Base Color", base_col)
        _set_bsdf(bsdf, "Metallic", 1.0)
        _set_bsdf(bsdf, "Anisotropic", overrides.get("anisotropic", 0.58))
        _set_bsdf(bsdf, "Anisotropic Rotation", overrides.get("anisotropic_rot", 0.0))

        tc = nt.nodes.new("ShaderNodeTexCoord")
        tc.location = (-720, -100)
        mp = nt.nodes.new("ShaderNodeMapping")
        # Vertical directional grain across object faces
        mp.inputs["Scale"].default_value = overrides.get("grain_scale", (220.0, 220.0, 5.0))
        mp.location = (-520, -100)

        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = overrides.get("noise_scale", 18.0)
        noise.inputs["Detail"].default_value = 8.0
        noise.inputs["Roughness"].default_value = 0.6
        noise.location = (-310, -40)

        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value = 0.25
        mr.inputs["From Max"].default_value = 0.78
        mr.inputs["To Min"].default_value = overrides.get("rough_min", 0.16 if is_brass else 0.20)
        mr.inputs["To Max"].default_value = overrides.get("rough_max", 0.31 if is_brass else 0.34)
        mr.location = (-60, 40)

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = overrides.get("bump_strength", 0.075)
        bump.inputs["Distance"].default_value = 0.002
        bump.location = (-60, -180)

        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    elif preset == "chrome_polished":
        _set_bsdf(bsdf, "Base Color", overrides.get("base_color", (0.86, 0.88, 0.91, 1.0)))
        _set_bsdf(bsdf, "Metallic", 1.0)
        _set_bsdf(bsdf, "Roughness", overrides.get("roughness", 0.055))

    elif preset == "anodized_dark_metal":
        _set_bsdf(bsdf, "Base Color", overrides.get("base_color", (0.09, 0.10, 0.12, 1.0)))
        _set_bsdf(bsdf, "Metallic", 0.90)
        _set_bsdf(bsdf, "Roughness", overrides.get("roughness", 0.32))

    elif preset == "glossy_enamel":
        _set_bsdf(bsdf, "Base Color", overrides.get("base_color", (0.04, 0.05, 0.07, 1.0)))
        _set_bsdf(bsdf, "Metallic", 0.05)
        _set_bsdf(bsdf, "Roughness", overrides.get("roughness", 0.12))
        _set_bsdf(bsdf, "Coat Weight", 1.0)
        _set_bsdf(bsdf, "Coat Roughness", 0.04)

    elif preset in ("clear_glass", "frosted_glass"):
        frosted = preset == "frosted_glass"
        _set_bsdf(bsdf, "Base Color", overrides.get("base_color", (0.94, 0.97, 1.0, 1.0)))
        _set_bsdf(bsdf, "Metallic", 0.0)
        _set_bsdf(bsdf, "Roughness", overrides.get("roughness", 0.18 if frosted else 0.025))
        _set_bsdf(bsdf, "IOR", overrides.get("ior", 1.48))
        _set_bsdf(bsdf, "Transmission Weight", overrides.get("transmission", 0.92 if frosted else 0.97))

    elif preset == "translucent_organic_sss":
        _set_bsdf(bsdf, "Base Color", overrides.get("base_color", (0.86, 0.67, 0.34, 1.0)))
        _set_bsdf(bsdf, "Metallic", 0.0)
        _set_bsdf(bsdf, "Roughness", overrides.get("roughness", 0.36))
        _set_bsdf(bsdf, "Subsurface Weight", overrides.get("subsurface", 0.65))
        _set_bsdf(bsdf, "Subsurface Scale", overrides.get("subsurface_scale", 0.025))
        _set_bsdf(bsdf, "Subsurface Radius", (1.0, 0.45, 0.22))

    elif preset == "matte_rubber":
        _set_bsdf(bsdf, "Base Color", overrides.get("base_color", (0.04, 0.045, 0.055, 1.0)))
        _set_bsdf(bsdf, "Metallic", 0.0)
        _set_bsdf(bsdf, "Roughness", overrides.get("roughness", 0.78))
        _set_bsdf(bsdf, "Specular IOR Level", 0.25)

    elif preset == "cast_aluminum":
        _set_bsdf(bsdf, "Base Color", overrides.get("base_color", (0.48, 0.51, 0.56, 1.0)))
        _set_bsdf(bsdf, "Metallic", overrides.get("metallic", 0.88))
        tc = nt.nodes.new("ShaderNodeTexCoord")
        tc.location = (-720, -100)
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = overrides.get("grain_scale", 140.0)
        noise.inputs["Detail"].default_value = 10.0
        noise.inputs["Roughness"].default_value = 0.7
        noise.location = (-440, -60)
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value = 0.28
        mr.inputs["From Max"].default_value = 0.74
        mr.inputs["To Min"].default_value = overrides.get("rough_min", 0.30)
        mr.inputs["To Max"].default_value = overrides.get("rough_max", 0.44)
        mr.location = (-120, 40)
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = overrides.get("bump_strength", 0.14)
        bump.inputs["Distance"].default_value = 0.0025
        bump.location = (-120, -180)
        nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    elif preset == "engine_oil_amber":
        _set_bsdf(bsdf, "Base Color", overrides.get("base_color", (0.86, 0.44, 0.04, 1.0)))
        _set_bsdf(bsdf, "Metallic", 0.0)
        _set_bsdf(bsdf, "Roughness", overrides.get("roughness", 0.045))
        _set_bsdf(bsdf, "IOR", overrides.get("ior", 1.47))
        _set_bsdf(bsdf, "Transmission Weight", overrides.get("transmission", 0.72))
        _set_bsdf(bsdf, "Coat Weight", 1.0)
        _set_bsdf(bsdf, "Coat Roughness", 0.02)

    elif preset == "overheat_metal":
        col = overrides.get("base_color", (0.95, 0.24, 0.06, 1.0))
        _set_bsdf(bsdf, "Base Color", col)
        _set_bsdf(bsdf, "Metallic", 0.45)
        _set_bsdf(bsdf, "Roughness", 0.32)
        _set_bsdf(bsdf, "Emission Color", col)
        _set_bsdf(bsdf, "Emission Strength", overrides.get("emission_strength", 2.2))

    elif preset == "clean_white_ui":
        _set_bsdf(bsdf, "Base Color", overrides.get("base_color", (0.95, 0.96, 0.98, 1.0)))
        _set_bsdf(bsdf, "Metallic", 0.0)
        _set_bsdf(bsdf, "Roughness", overrides.get("roughness", 0.22))
        _set_bsdf(bsdf, "Emission Color", (1.0, 1.0, 1.0, 1.0))
        _set_bsdf(bsdf, "Emission Strength", overrides.get("emission_strength", 0.28))

    elif preset in ("emissive_orange", "emissive_danger", "emissive_safe"):
        palette = {
            "emissive_orange": (0.937, 0.373, 0.094, 1.0),  # #EF5F18
            "emissive_danger": (0.882, 0.114, 0.282, 1.0),  # #E11D48
            "emissive_safe": (0.059, 0.663, 0.408, 1.0),    # #0FA968
        }
        col = overrides.get("base_color", palette[preset])
        strength = overrides.get("emission_strength", 2.4)
        _set_bsdf(bsdf, "Base Color", col)
        _set_bsdf(bsdf, "Roughness", 0.2)
        _set_bsdf(bsdf, "Emission Color", col)
        _set_bsdf(bsdf, "Emission Strength", strength)

    else:
        raise ValueError(f"Unknown material preset: {preset!r}")

    return mat


def assign_material(obj, mat):
    if obj.data is None:
        return obj
    if len(obj.data.materials) == 0:
        obj.data.materials.append(mat)
    else:
        obj.data.materials[0] = mat
    return obj


def shade_smooth(obj):
    """Enable smooth polygon normals safely on Blender 4.2+ (without removed use_auto_smooth)."""
    if obj.type != "MESH" or not obj.data:
        return obj
    mesh = obj.data
    n = len(mesh.polygons)
    if n > 0:
        mesh.polygons.foreach_set("use_smooth", [True] * n)
        mesh.update()
    return obj


def add_bevel(obj, width=0.008, segments=3, angle_deg=30.0, weighted_normal=True):
    """Add crisp machined bevels + weighted normals for clean metallic edge highlights."""
    shade_smooth(obj)
    bev = obj.modifiers.new(name="JPD_Bevel", type="BEVEL")
    bev.width = float(width)
    bev.segments = int(segments)
    bev.limit_method = "ANGLE"
    bev.angle_limit = math.radians(angle_deg)
    bev.miter_outer = "MITER_ARC"
    bev.harden_normals = False

    if weighted_normal:
        wn = obj.modifiers.new(name="JPD_WeightedNormal", type="WEIGHTED_NORMAL")
        wn.keep_sharp = False
        wn.weight = 50
    return obj


def apply_cutaway(target_obj, cutter_obj, hide_cutter=True):
    """Apply an exact Boolean DIFFERENCE modifier cleanly onto target_obj."""
    mod = target_obj.modifiers.new(name="JPD_Cutaway", type="BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    mod.object = cutter_obj
    if hide_cutter:
        cutter_obj.hide_render = True
        cutter_obj.hide_viewport = True
        cutter_obj.display_type = "WIRE"
    return mod


def create_helical_spring(
    name="HelicalSpring",
    coil_radius=0.055,
    wire_radius=0.011,
    height=0.45,
    turns=7.5,
    segments_per_turn=24,
    location=(0.0, 0.0, 0.0),
    material=None,
):
    """Build a smooth 3D helical spring via NURBS/POLY curve + bevel depth, converted to mesh."""
    curve_data = bpy.data.curves.new(name=f"{name}_Curve", type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.resolution_u = 6
    curve_data.bevel_depth = float(wire_radius)
    curve_data.bevel_resolution = 5
    curve_data.use_fill_caps = True

    total_pts = int(round(turns * segments_per_turn)) + 1
    spline = curve_data.splines.new("POLY")
    spline.points.add(total_pts - 1)

    for i in range(total_pts):
        t = i / (total_pts - 1)
        ang = t * turns * 2.0 * math.pi
        x = coil_radius * math.cos(ang)
        y = coil_radius * math.sin(ang)
        z = t * height
        spline.points[i].co = (x, y, z, 1.0)

    curve_obj = bpy.data.objects.new(name, curve_data)
    curve_obj.location = location
    link_to_collection(curve_obj)

    depsgraph = bpy.context.evaluated_depsgraph_get()
    eval_obj = curve_obj.evaluated_get(depsgraph)
    mesh = bpy.data.meshes.new_from_object(eval_obj)
    mesh_obj = bpy.data.objects.new(name, mesh)
    mesh_obj.location = location
    link_to_collection(mesh_obj)

    bpy.data.objects.remove(curve_obj, do_unlink=True)
    bpy.data.curves.remove(curve_data, do_unlink=True)
    for fnt in list(bpy.data.fonts):
        if fnt.users == 0:
            bpy.data.fonts.remove(fnt)

    shade_smooth(mesh_obj)
    if material is not None:
        assign_material(mesh_obj, material)
    return mesh_obj


def create_glow_ring(
    name="GlowRing",
    location=(0.0, 0.0, 0.0),
    rotation_deg=(90.0, 0.0, 0.0),
    radius=0.22,
    thickness=0.012,
    color_preset="emissive_orange",
    emission_strength=6.0,
):
    """Create a glowing 3D circular highlight ring matching clean technical explainer callouts."""
    bpy.ops.mesh.primitive_torus_add(
        major_radius=radius,
        minor_radius=thickness,
        major_segments=48,
        minor_segments=16,
        location=location,
        rotation=tuple(math.radians(a) for a in rotation_deg),
    )
    ring = bpy.context.active_object
    ring.name = name
    link_to_collection(ring, "JPD_Callouts")
    shade_smooth(ring)
    mat = make_material(color_preset, name=f"Mat_{name}", emission_strength=emission_strength)
    assign_material(ring, mat)
    return ring


def create_3d_pointer_arrow(
    name="PointerArrow",
    start=(0.0, -0.3, -0.65),
    end=(0.0, -0.25, -0.25),
    shaft_radius=0.016,
    head_radius=0.048,
    head_length=0.11,
    color_preset="emissive_danger",
    emission_strength=3.2,
):
    """Create a crisp 3D pointer arrow pointing from caption zone toward a mechanical part."""
    p0 = Vector(start)
    p1 = Vector(end)
    vec = p1 - p0
    total_len = vec.length
    if total_len < head_length + 0.02:
        total_len = head_length + 0.02
    direction = vec.normalized()
    shaft_len = total_len - head_length

    bm = bmesh.new()
    # Shaft along +Z from 0 to shaft_len
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=20,
        radius1=shaft_radius,
        radius2=shaft_radius,
        depth=shaft_len,
        matrix=Matrix_Translation((0, 0, shaft_len * 0.5)),
    )
    # Cone head along +Z from shaft_len to total_len
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=24,
        radius1=head_radius,
        radius2=0.0,
        depth=head_length,
        matrix=Matrix_Translation((0, 0, shaft_len + head_length * 0.5)),
    )
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    arrow = bpy.data.objects.new(name, mesh)
    arrow.location = p0
    arrow.rotation_euler = direction.to_track_quat("Z", "Y").to_euler()
    link_to_collection(arrow, "JPD_Callouts")
    shade_smooth(arrow)
    mat = make_material(color_preset, name=f"Mat_{name}", emission_strength=emission_strength)
    assign_material(arrow, mat)
    return arrow


def create_3d_text(
    name="Text3D",
    text="TEXT",
    location=(0.0, 0.0, 0.0),
    rotation_deg=(90.0, 0.0, 0.0),
    size=0.35,
    extrude=0.04,
    bevel_depth=0.007,
    color_preset="clean_white_ui",
    collection="JPD_Callouts",
    **mat_overrides,
):
    """Create bold 3D extruded typography converted to Mesh for 100% Colab font parity."""
    import os

    curve_data = bpy.data.curves.new(name=f"{name}_Curve", type="FONT")
    curve_data.body = str(text)
    curve_data.align_x = "CENTER"
    curve_data.align_y = "CENTER"
    curve_data.size = float(size)
    curve_data.extrude = float(extrude)
    curve_data.bevel_depth = float(bevel_depth)
    curve_data.bevel_resolution = 3
    curve_data.space_character = 1.02

    for fpath in (
        r"C:\Windows\Fonts\segoeuib.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
        r"C:\Windows\Fonts\calibrib.ttf",
    ):
        if os.path.exists(fpath):
            try:
                curve_data.font = bpy.data.fonts.load(fpath, check_existing=True)
                break
            except Exception:
                pass

    curve_obj = bpy.data.objects.new(f"{name}_Tmp", curve_data)
    curve_obj.location = location
    curve_obj.rotation_euler = tuple(math.radians(a) for a in rotation_deg)
    link_to_collection(curve_obj, collection)

    depsgraph = bpy.context.evaluated_depsgraph_get()
    eval_obj = curve_obj.evaluated_get(depsgraph)
    mesh = bpy.data.meshes.new_from_object(eval_obj)
    mesh_obj = bpy.data.objects.new(name, mesh)
    mesh_obj.location = location
    mesh_obj.rotation_euler = curve_obj.rotation_euler
    link_to_collection(mesh_obj, collection)

    bpy.data.objects.remove(curve_obj, do_unlink=True)
    bpy.data.curves.remove(curve_data, do_unlink=True)
    for fnt in list(bpy.data.fonts):
        if fnt.users == 0:
            bpy.data.fonts.remove(fnt)

    shade_smooth(mesh_obj)
    mat = make_material(color_preset, name=f"Mat_{name}", **mat_overrides)
    assign_material(mesh_obj, mat)
    return mesh_obj


def Matrix_Translation(xyz):
    from mathutils import Matrix
    return Matrix.Translation(Vector(xyz))


def pack_and_save(filepath):
    """Purge orphan fonts/datablocks, pack any external dependencies, and save compressed .blend."""
    import os
    os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
    try:
        bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    except Exception:
        pass
    try:
        bpy.ops.file.pack_all()
    except Exception:
        pass
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(filepath), compress=True)
    return filepath
