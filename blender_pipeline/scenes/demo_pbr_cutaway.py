"""
demo_pbr_cutaway.py — Proof-of-Concept Realistic 3D Mechanical Cutaway (Zero Characters)
Builds a photorealistic 5-pin tumbler lock cutaway + brushed steel key in Blender 4.2.16 LTS:
  - Saves production .blend configured for Google Colab Cycles GPU (`cycles_colab`)
  - Renders 2 fast local Cycles CPU preview stills (540x960, 24 samples + OIDN) for visual QA
"""

import math
import os
import sys

import bpy
import bmesh
from mathutils import Vector

PIPELINE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PIPELINE_DIR not in sys.path:
    sys.path.insert(0, PIPELINE_DIR)

import jpd_studio as jpd


def smooth_step(t):
    t = max(0.0, min(1.0, float(t)))
    return t * t * (3.0 - 2.0 * t)


def build_key_mesh(name, pin_x_positions, valley_heights_above_spine, blade_bottom_z=-0.125):
    """
    Build a precision milled house key along X axis (bow on -X, tip toward +X).
    valley_heights_above_spine: exact Z levels where each pin tip rests when inserted.
    """
    bm = bmesh.new()

    # Key profile in XZ plane (bow left, tip right)
    bow_cx = -0.42
    bow_r = 0.26
    blade_x0 = -0.18
    blade_x1 = 1.24
    blade_top_base = 0.035

    # Build bow outer loop (circle-like octagon/24-gon joined to shoulder)
    pts = []
    # Lower blade edge from right tip back to shoulder
    pts.append((blade_x1, blade_bottom_z))
    # Angled key tip bevel
    pts.append((blade_x1 - 0.06, blade_top_base))

    # Add 5 machined V-notches from right to left matching pin X positions shifted into key local coords
    # When key is seated at x_offset = -0.68, local_x = world_x - (-0.68) = world_x + 0.68
    seat_offset = -0.68
    notch_half_w = 0.072
    local_xs = [wx - seat_offset for wx in pin_x_positions]

    for lx, vz in sorted(zip(local_xs, valley_heights_above_spine), reverse=True):
        pts.append((lx + notch_half_w, blade_top_base))
        pts.append((lx + 0.016, vz))
        pts.append((lx - 0.016, vz))
        pts.append((lx - notch_half_w, blade_top_base))

    # Shoulder step up to bow
    pts.append((blade_x0, blade_top_base))
    pts.append((blade_x0, 0.14))

    # Rounded bow contour (top -> left -> bottom)
    bow_steps = 22
    for i in range(bow_steps + 1):
        ang = math.radians(32.0 + (296.0 * i / bow_steps))
        px = bow_cx + bow_r * math.cos(ang)
        pz = -0.02 + bow_r * math.sin(ang)
        pts.append((px, pz))

    pts.append((blade_x0, -0.16))
    pts.append((blade_x0, blade_bottom_z))

    # Create thin face in XZ and solidify/extrude along Y
    verts = [bm.verts.new((x, -0.048, z)) for (x, z) in pts]
    face = bm.faces.new(verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    # Extrude thickness along +Y (Y in [-0.048, +0.008]) so key silhouette & V-notches stay razor-sharp
    ret = bmesh.ops.extrude_face_region(bm, geom=[face])
    ext_verts = [g for g in ret["geom"] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=ext_verts, vec=(0.0, 0.056, 0.0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    key_obj = bpy.data.objects.new(name, mesh)
    jpd.link_to_collection(key_obj, "Lock_Scene")

    # Punch circular keyring hole in bow via Boolean
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=32,
        radius=0.075,
        depth=0.14,
        location=(bow_cx - 0.07, 0.0, -0.02),
        rotation=(math.radians(90.0), 0.0, 0.0),
    )
    hole_cutter = bpy.context.active_object
    hole_cutter.name = f"{name}_HoleCutter"
    jpd.link_to_collection(hole_cutter, "Lock_Cutters")

    mod = jpd.apply_cutaway(key_obj, hole_cutter, hide_cutter=True)
    bpy.context.view_layer.objects.active = key_obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(hole_cutter, do_unlink=True)

    jpd.add_bevel(key_obj, width=0.0045, segments=3)
    return key_obj


def create_key_pin(name, radius=0.066, height=0.20, tip_h=0.045, mat=None):
    """Create a machined conical-tip brass key pin (origin at bottom tip Z=0)."""
    bm = bmesh.new()
    # Bottom tapered cone tip (from z=0 radius*0.35 to z=tip_h radius)
    segs = 32
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segs,
        radius1=radius * 0.30,
        radius2=radius,
        depth=tip_h,
        matrix=jpd.Matrix_Translation((0, 0, tip_h * 0.5)),
    )
    body_h = max(0.04, height - tip_h)
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segs,
        radius1=radius,
        radius2=radius,
        depth=body_h,
        matrix=jpd.Matrix_Translation((0, 0, tip_h + body_h * 0.5)),
    )
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    jpd.link_to_collection(obj, "Lock_Scene")
    jpd.add_bevel(obj, width=0.004, segments=2)
    if mat:
        jpd.assign_material(obj, mat)
    return obj


def create_driver_pin(name, radius=0.066, height=0.19, mat=None):
    """Create a polished chrome cylindrical driver pin (origin at bottom face Z=0)."""
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=32,
        radius1=radius,
        radius2=radius,
        depth=height,
        matrix=jpd.Matrix_Translation((0, 0, height * 0.5)),
    )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    jpd.link_to_collection(obj, "Lock_Scene")
    jpd.add_bevel(obj, width=0.004, segments=2)
    if mat:
        jpd.assign_material(obj, mat)
    return obj


def build_demo_scene():
    scene = jpd.init_scene(fps=30, frames=120, render_mode="preview")
    jpd.setup_studio(style="cyan_tech", key_energy=220.0, fill_energy=100.0, rim_energy=155.0)
    cam, cam_tgt = jpd.setup_camera(location=(0.38, -6.30, 0.42), target=(-0.34, 0.0, 0.14), lens=46.0)

    # Materials
    mat_steel_housing = jpd.make_material("brushed_steel", name="Housing_BrushedSteel")
    mat_steel_key = jpd.make_material(
        "brushed_steel",
        name="Key_GunmetalSteel",
        base_color=(0.24, 0.28, 0.34, 1.0),
        rough_min=0.22,
        rough_max=0.36,
    )
    mat_brass = jpd.make_material(
        "brushed_brass",
        name="Plug_BrushedBrass",
        base_color=(0.86, 0.58, 0.18, 1.0),
    )
    mat_chrome = jpd.make_material("chrome_polished", name="Pins_Chrome")

    # Parent assembly angled nicely in 3/4 hero product framing
    assembly = bpy.data.objects.new("Lock_Assembly", None)
    assembly.location = (0.0, 0.0, 0.0)
    assembly.rotation_euler = (math.radians(6.0), math.radians(-2.5), math.radians(-14.0))
    jpd.link_to_collection(assembly, "Lock_Scene")

    # Geometry Constants
    pin_xs = [-0.42, -0.21, 0.0, 0.21, 0.42]
    plug_cz = -0.05
    plug_r = 0.225
    shear_z = plug_cz + plug_r  # +0.175
    chamber_top_z = 0.72
    driver_h = 0.195

    # 5 key pin heights: when seated, key_pin_bottom_z = shear_z - key_pin_h
    key_pin_heights = [0.225, 0.165, 0.255, 0.180, 0.240]
    seated_valleys = [shear_z - h for h in key_pin_heights]  # [-0.05, +0.01, -0.08, -0.005, -0.065]

    # ------------------------------------------------------------------
    # 1. Outer Brushed-Steel Housing with Clean Semicircular Cutaways
    # ------------------------------------------------------------------
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.17, 0.18))
    housing = bpy.context.active_object
    housing.name = "Lock_Housing"
    housing.scale = (1.58, 0.38, 1.26)  # X:[-0.79, 0.79], Y:[-0.02, 0.36], Z:[-0.45, 0.81]
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    jpd.link_to_collection(housing, "Lock_Scene")

    cutters = []
    # Horizontal cylinder bore for plug
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=48,
        radius=plug_r + 0.012,
        depth=1.70,
        location=(0.0, 0.0, plug_cz),
        rotation=(0.0, math.radians(90.0), 0.0),
    )
    bore_cut = bpy.context.active_object
    bore_cut.name = "Cutter_PlugBore"
    jpd.link_to_collection(bore_cut, "Lock_Cutters")
    cutters.append(bore_cut)

    # 5 Vertical Pin Chambers
    for idx, px in enumerate(pin_xs):
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=36,
            radius=0.082,
            depth=0.78,
            location=(px, 0.0, 0.33),
        )
        ch_cut = bpy.context.active_object
        ch_cut.name = f"Cutter_Chamber_{idx+1}"
        jpd.link_to_collection(ch_cut, "Lock_Cutters")
        cutters.append(ch_cut)

    bpy.context.view_layer.objects.active = housing
    for cobj in cutters:
        mod = jpd.apply_cutaway(housing, cobj, hide_cutter=True)
        bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.data.objects.remove(cobj, do_unlink=True)

    jpd.add_bevel(housing, width=0.008, segments=3)
    jpd.assign_material(housing, mat_steel_housing)
    housing.parent = assembly

    # ------------------------------------------------------------------
    # 2. Brushed-Brass Cylindrical Core Plug (Cutaway Half-Shell)
    # ------------------------------------------------------------------
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=48,
        radius=plug_r,
        depth=1.62,
        location=(-0.05, 0.0, plug_cz),
        rotation=(0.0, math.radians(90.0), 0.0),
    )
    plug = bpy.context.active_object
    plug.name = "Brass_Plug"
    jpd.link_to_collection(plug, "Lock_Scene")

    # Slice front-upper quadrant of brass plug to reveal keyway shelf & pins
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.06, -0.14, 0.06))
    plug_cut = bpy.context.active_object
    plug_cut.name = "Cutter_PlugFront"
    plug_cut.scale = (1.60, 0.32, 0.38)  # Leaves nose at X < -0.74 intact, cuts Z > -0.13 in front Y < 0.02
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    jpd.link_to_collection(plug_cut, "Lock_Cutters")

    bpy.context.view_layer.objects.active = plug
    mod_p = jpd.apply_cutaway(plug, plug_cut, hide_cutter=True)
    bpy.ops.object.modifier_apply(modifier=mod_p.name)
    bpy.data.objects.remove(plug_cut, do_unlink=True)

    jpd.add_bevel(plug, width=0.006, segments=3)
    jpd.assign_material(plug, mat_brass)
    plug.parent = assembly

    # ------------------------------------------------------------------
    # 3. Brushed-Steel Key (Glides Into Cylinder From -X)
    # ------------------------------------------------------------------
    key_obj = build_key_mesh("Steel_Key", pin_xs, seated_valleys, blade_bottom_z=-0.125)
    jpd.assign_material(key_obj, mat_steel_key)
    key_obj.parent = assembly

    # ------------------------------------------------------------------
    # 4. 5 Pin Stacks (Brass Key Pin + Chrome Driver Pin + Helical Spring)
    # ------------------------------------------------------------------
    key_pins = []
    driver_pins = []
    springs = []
    base_spring_h = 0.38

    for idx, (px, kh) in enumerate(zip(pin_xs, key_pin_heights)):
        kp = create_key_pin(f"KeyPin_{idx+1}", radius=0.048, height=kh, tip_h=0.040, mat=mat_brass)
        kp.parent = assembly
        key_pins.append(kp)

        dp = create_driver_pin(f"DriverPin_{idx+1}", radius=0.048, height=driver_h, mat=mat_chrome)
        dp.parent = assembly
        driver_pins.append(dp)

        sp = jpd.create_helical_spring(
            name=f"Spring_{idx+1}",
            coil_radius=0.045,
            wire_radius=0.010,
            height=base_spring_h,
            turns=7.5,
            segments_per_turn=22,
            location=(px, 0.0, chamber_top_z),
            material=mat_chrome,
        )
        # Flip spring downward from chamber_top_z so scaling Z pins the top coil cleanly!
        sp.rotation_euler = (math.radians(180.0), 0.0, 0.0)
        sp.parent = assembly
        springs.append(sp)

    # ------------------------------------------------------------------
    # 5. Signal Orange (#EF5F18) Glowing Highlight Ring on Shear Line
    # ------------------------------------------------------------------
    glow_ring = jpd.create_glow_ring(
        name="Shear_Highlight_Ring",
        location=(0.0, -0.075, shear_z),
        rotation_deg=(90.0, 0.0, 0.0),
        radius=0.145,
        thickness=0.011,
        color_preset="emissive_orange",
        emission_strength=2.4,
    )
    glow_ring.parent = assembly

    # ------------------------------------------------------------------
    # 6. Keyframe Animation (Frames 1..120): Key Slides In -> Pins Align!
    # ------------------------------------------------------------------
    # Key travels from X = -1.40 (approaching pin 1) to X = -0.68 (fully seated at frame 90)
    key_start_x = -1.40
    key_end_x = -0.68

    # Helper to sample key top surface Z at world X given current key_offset_x
    def sample_key_surface_z(world_x, key_x):
        lx = world_x - key_x
        if lx > 1.22:
            return -0.115  # Key hasn't reached this pin yet (resting low on shelf)
        if lx > 1.15:
            # Ramp up the beveled key tip
            u = (1.22 - lx) / 0.07
            return -0.115 + smooth_step(u) * (0.035 - (-0.115))
        # Check notches around each pin's local seated x
        seat_offset = -0.68
        best_z = 0.035
        for wx_seat, vz in zip(pin_xs, seated_valleys):
            notch_lx = wx_seat - seat_offset
            dist = abs(lx - notch_lx)
            if dist < 0.072:
                # Linear V-notch interpolation
                if dist <= 0.016:
                    best_z = min(best_z, vz)
                else:
                    u = (dist - 0.016) / (0.072 - 0.016)
                    best_z = min(best_z, vz + u * (0.035 - vz))
        return best_z

    for frame in range(1, 121):
        scene.frame_set(frame)
        if frame <= 12:
            t = 0.0
        elif frame >= 90:
            t = 1.0
        else:
            t = smooth_step((frame - 12) / (90 - 12))

        kx = key_start_x + t * (key_end_x - key_start_x)
        key_obj.location = (kx, 0.0, 0.0)
        key_obj.keyframe_insert(data_path="location", frame=frame)

        # Gentle camera push-in over duration while keeping entire lock & key bow in 9:16 frame
        cam_t = smooth_step((frame - 1) / 119.0)
        cam.location = (
            0.25 - 0.05 * cam_t,
            -6.65 + 1.20 * cam_t,
            0.42 - 0.08 * cam_t,
        )
        cam.keyframe_insert(data_path="location", frame=frame)
        cam_tgt.location = (
            -0.46 + 0.26 * cam_t,
            0.0,
            0.14,
        )
        cam_tgt.keyframe_insert(data_path="location", frame=frame)

        # Animate every pin stack & helical spring riding the key teeth
        for idx, (px, kh) in enumerate(zip(pin_xs, key_pin_heights)):
            kp = key_pins[idx]
            dp = driver_pins[idx]
            sp = springs[idx]

            support_z = sample_key_surface_z(px, kx)
            kp.location = (px, 0.0, support_z)
            kp.keyframe_insert(data_path="location", frame=frame)

            dp_z = support_z + kh
            dp.location = (px, 0.0, dp_z)
            dp.keyframe_insert(data_path="location", frame=frame)

            sp_bottom_z = dp_z + driver_h
            curr_sp_h = max(0.08, chamber_top_z - sp_bottom_z)
            sp.scale = (1.0, 1.0, curr_sp_h / base_spring_h)
            sp.keyframe_insert(data_path="scale", frame=frame)

        # Highlight ring pops in cleanly as shear line aligns (frames 85..102)
        if frame < 85:
            rs = 0.001
        elif frame > 102:
            rs = 1.0
        else:
            rs = smooth_step((frame - 85) / 17.0)
        glow_ring.scale = (rs, rs, rs)
        glow_ring.keyframe_insert(data_path="scale", frame=frame)

    # ------------------------------------------------------------------
    # 7. Render 2 Fast Local Cycles Previews (540x960, 24 samples + OIDN)
    # ------------------------------------------------------------------
    out_dir = os.path.join(PIPELINE_DIR, "output")
    os.makedirs(out_dir, exist_ok=True)

    jpd.configure_render(scene, mode="preview")
    for frame_num, fname in [
        (15, "preview_frame015_key_approach.png"),
        (95, "preview_frame095_cutaway_aligned.png"),
    ]:
        scene.frame_set(frame_num)
        scene.render.filepath = os.path.join(out_dir, fname)
        bpy.ops.render.render(write_still=True)

    # Switch configuration to Google Colab Cycles GPU master (1080x1920, 64 samples) before saving .blend
    jpd.configure_render(scene, mode="cycles_colab")
    blend_path = os.path.join(out_dir, "demo_pbr_cutaway.blend")
    jpd.pack_and_save(blend_path)
    print(f"[JPD] Saved Colab-ready blend: {blend_path}")


if __name__ == "__main__":
    build_demo_scene()
