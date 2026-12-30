# -*- coding: utf-8 -*-
"""Build and visually bake the riding pose for GH_StarBillyRider.

Opens stage1_base.blend, applies the IK riding pose, bakes visual bone
transforms into FK pose data, removes constraints/helpers, saves
stage2_ride.blend and renders bright inspection images.
"""
import json
import math
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / ".workbuddy"
ARM = "GH_StarBillyRider_Rig"
MESH = "GH_StarBillyRider_Mesh"
REPORT = HERE / "ride_pose_report.json"


def clear_pose(arm):
    for pb in arm.pose.bones:
        pb.matrix_basis.identity()
        pb.rotation_mode = "QUATERNION"
    if arm.animation_data:
        arm.animation_data_clear()
    bpy.context.view_layer.update()


def set_hips(arm, target, rot_x_deg):
    pb = arm.pose.bones["Hips"]
    rest = arm.data.bones["Hips"].matrix_local.copy()
    h = rest.translation.copy()
    rot = Matrix.Rotation(math.radians(rot_x_deg), 4, "X")
    pb.matrix = Matrix.Translation(Vector(target)) @ rot @ Matrix.Translation(-h) @ rest
    bpy.context.view_layer.update()


def local_x(arm, name, deg):
    pb = arm.pose.bones[name]
    pb.rotation_mode = "XYZ"
    pb.rotation_euler = (math.radians(deg), 0.0, 0.0)
    bpy.context.view_layer.update()


def make_target(collection, name, loc):
    obj = bpy.data.objects.new(name, None)
    collection.objects.link(obj)
    obj.empty_display_size = 0.06
    obj.location = Vector(loc)
    return obj


def add_ik(arm, bone_name, target, chain=2):
    pb = arm.pose.bones[bone_name]
    con = pb.constraints.new("IK")
    con.name = "BuildIK"
    con.target = target
    con.chain_count = chain
    con.use_tail = True
    con.use_stretch = False
    con.iterations = 120
    bpy.context.view_layer.update()
    return con


def bake_visual_pose(arm):
    """Freeze IK/constraint results into ordinary local pose transforms."""
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = arm.evaluated_get(depsgraph)
    matrices = {pb.name: evaluated.pose.bones[pb.name].matrix.copy()
                for pb in arm.pose.bones}

    # Remove every helper constraint once its result has been sampled.
    for pb in arm.pose.bones:
        for con in list(pb.constraints):
            pb.constraints.remove(con)

    def depth(name):
        d = 0
        b = arm.data.bones[name]
        while b.parent is not None:
            d += 1
            b = b.parent
        return d

    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
    for name in sorted(matrices, key=depth):
        arm.pose.bones[name].matrix = matrices[name]
    bpy.context.view_layer.update()

    # Verification: compare constrained sample and final FK transforms.
    final_eval = arm.evaluated_get(bpy.context.evaluated_depsgraph_get())
    max_diff = 0.0
    for name, mat in matrices.items():
        cur = final_eval.pose.bones[name].matrix
        max_diff = max(max_diff, max(abs(cur[i][j] - mat[i][j]) for i in range(4) for j in range(4)))
    return max_diff


def setup_camera(scene, name, loc, look, scale=3.7, res=(1400, 1000)):
    for n in ("RideCam", "RideKey", "RideFill", "RideRim"):
        old = bpy.data.objects.get(n)
        if old:
            bpy.data.objects.remove(old, do_unlink=True)
    cam_d = bpy.data.cameras.new("RideCam")
    cam = bpy.data.objects.new("RideCam", cam_d)
    scene.collection.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (Vector(look) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam_d.type = "ORTHO"
    cam_d.ortho_scale = scale
    scene.camera = cam
    for n, pos, energy, size in (
        ("RideKey", (-3.5, -4.5, 5.0), 1200, 4.0),
        ("RideFill", (4.0, -2.5, 3.0), 600, 3.0),
        ("RideRim", (1.5, 4.0, 4.0), 900, 3.0),
    ):
        ld = bpy.data.lights.new(n, "AREA")
        lo = bpy.data.objects.new(n, ld)
        scene.collection.objects.link(lo)
        lo.location = pos
        lo.rotation_euler = (Vector(look) - lo.location).to_track_quat("-Z", "Y").to_euler()
        ld.energy = energy
        ld.size = size
    world = scene.world or bpy.data.worlds.new("RideWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background") or world.node_tree.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.075, 0.085, 0.11, 1.0)
    bg.inputs["Strength"].default_value = 1.2
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(OUT / name)
    scene.render.film_transparent = False
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    bpy.ops.render.render(write_still=True)


def main():
    result = {"ok": False}
    try:
        arm = bpy.data.objects[ARM]
        mesh = bpy.data.objects[MESH]
        clear_pose(arm)

        # Saddle and torso pose, chosen from the side-view inspection.
        set_hips(arm, (0.0, 0.135, 0.91), 10.0)
        for name, deg in (("Spine", 30.0), ("Chest", 22.0),
                          ("Neck", -34.0), ("Head", -26.0)):
            local_x(arm, name, deg)
        for name, deg in (("ClothBack", -45.0), ("ClothFront", -25.0),
                          ("ClothCoat.L", -35.0), ("ClothCoat.R", -35.0)):
            local_x(arm, name, deg)

        tmp = bpy.data.collections.new("SB_IKHelpers")
        bpy.context.scene.collection.children.link(tmp)
        targets = {
            "IK_Hand_L": (0.245, -0.595, 0.84),
            "IK_Hand_R": (-0.37, -0.14, 0.84),
            "IK_Foot_L": (0.17, 0.32, 0.37),
            "IK_Foot_R": (-0.17, 0.32, 0.37),
        }
        empties = {k: make_target(tmp, k, v) for k, v in targets.items()}
        add_ik(arm, "Forearm.L", empties["IK_Hand_L"], 2)
        add_ik(arm, "Forearm.R", empties["IK_Hand_R"], 2)
        add_ik(arm, "Shin.L", empties["IK_Foot_L"], 2)
        add_ik(arm, "Shin.R", empties["IK_Foot_R"], 2)
        bpy.context.view_layer.update()

        before = {}
        for name in ("Forearm.L", "Forearm.R", "Shin.L", "Shin.R", "Hand.L", "Hand.R"):
            pb = arm.pose.bones[name]
            before[name] = [round(float(v), 4) for v in pb.tail]

        max_diff = bake_visual_pose(arm)
        result["fk_matrix_max_diff"] = max_diff
        result["tail_before"] = before
        result["tail_after"] = {
            name: [round(float(v), 4) for v in arm.pose.bones[name].tail]
            for name in ("Forearm.L", "Forearm.R", "Shin.L", "Shin.R", "Hand.L", "Hand.R")
        }
        result["max_diff_ok"] = max_diff < 1e-4

        # Remove IK target empties and collection after baking.
        for obj in list(tmp.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.collections.remove(tmp)

        # Save the FK riding base.
        # Avoid saving render-only camera/lights: save first, then render.
        blend_path = HERE / "stage2_ride.blend"
        bpy.ops.wm.save_as_mainfile(filepath=str(blend_path), check_existing=False)
        result["blend"] = str(blend_path)

        scene = bpy.context.scene
        setup_camera(scene, "_ride_pose_front.png", (4.4, -6.0, 2.5), (0.0, 0.15, 0.95), 3.7)
        bpy.ops.render.render(write_still=True)
        setup_camera(scene, "_ride_pose_side.png", (7.2, 0.05, 1.45), (0.0, 0.05, 0.95), 3.7)
        bpy.ops.render.render(write_still=True)
        setup_camera(scene, "_ride_pose_back.png", (-4.0, 5.2, 2.3), (0.0, 0.15, 0.95), 3.7)
        bpy.ops.render.render(write_still=True)
        result["previews"] = ["_ride_pose_front.png", "_ride_pose_side.png", "_ride_pose_back.png"]
        result["ok"] = True
    except Exception:
        import traceback
        result["error"] = traceback.format_exc()
        print("[RIDE] EXCEPTION\n" + result["error"], flush=True)
    REPORT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print("[RIDE] RESULT " + json.dumps(result, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
