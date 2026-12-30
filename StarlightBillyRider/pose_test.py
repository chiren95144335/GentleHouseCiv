# -*- coding: utf-8 -*-
"""Iteration sandbox: build the riding pose on stage1_base.blend."""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / ".workbuddy"

ARM = "GH_StarBillyRider_Rig"
MESH = "GH_StarBillyRider_Mesh"


def clear_pose(arm):
    for pb in arm.pose.bones:
        pb.matrix_basis.identity()
        pb.rotation_mode = "QUATERNION"
    arm.animation_data_clear()
    arm.data.pose_position = "POSE"
    bpy.context.view_layer.update()


def set_hips(arm, target, rot_x_deg):
    pb = arm.pose.bones["Hips"]
    rest = arm.data.bones["Hips"].matrix_local.copy()
    h = rest.translation.copy()
    rot = Matrix.Rotation(math.radians(rot_x_deg), 4, "X")
    pose = Matrix.Translation(Vector(target)) @ rot @ Matrix.Translation(-h) @ rest
    pb.matrix = pose
    bpy.context.view_layer.update()


def local_x(arm, name, deg):
    pb = arm.pose.bones[name]
    pb.rotation_mode = "XYZ"
    pb.rotation_euler = (math.radians(deg), 0.0, 0.0)
    bpy.context.view_layer.update()


def make_target(name, loc):
    obj = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(obj)
    obj.empty_display_size = 0.08
    obj.location = Vector(loc)
    return obj


def add_ik(arm, bone_name, target, chain=2, pole=None):
    pb = arm.pose.bones[bone_name]
    con = pb.constraints.new("IK")
    con.name = "PoseIK"
    con.target = target
    con.chain_count = chain
    con.use_tail = True
    con.use_stretch = False
    con.iterations = 100
    if pole is not None:
        con.pole_target = pole
    bpy.context.view_layer.update()
    return con


def render(arm, name, camera_loc=(4.2, -5.8, 2.25), look=(0, 0.15, 0.95), scale=3.6):
    scene = bpy.context.scene
    # remove previous preview objects
    for n in ("RideCam", "RideKey", "RideFill"):
        obj = bpy.data.objects.get(n)
        if obj:
            bpy.data.objects.remove(obj, do_unlink=True)
    cam_d = bpy.data.cameras.new("RideCam")
    cam = bpy.data.objects.new("RideCam", cam_d)
    scene.collection.objects.link(cam)
    cam.location = camera_loc
    cam.rotation_euler = (Vector(look) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam_d.type = "ORTHO"
    cam_d.ortho_scale = scale
    scene.camera = cam
    for n, loc, energy, size in (
        ("RideKey", (-3.5, -4.5, 5.0), 850, 4.0),
        ("RideFill", (4.0, -2.0, 3.0), 380, 3.0),
    ):
        ld = bpy.data.lights.new(n, "AREA")
        lo = bpy.data.objects.new(n, ld)
        scene.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = (Vector(look) - lo.location).to_track_quat("-Z", "Y").to_euler()
        ld.energy = energy
        ld.size = size
    world = scene.world or bpy.data.worlds.new("RideWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background") or world.node_tree.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.02, 0.025, 0.035, 1.0)
    bg.inputs["Strength"].default_value = 0.8
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1400
    scene.render.resolution_y = 1000
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(OUT / name)
    bpy.ops.render.render(write_still=True)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    mode = args[0] if args else "a"
    arm = bpy.data.objects[ARM]
    mesh = bpy.data.objects[MESH]
    clear_pose(arm)

    # Base saddle position: sit slightly forward on the seat.
    hips_target = (0.0, 0.135, 0.91)
    set_hips(arm, hips_target, 10.0)
    # Forward lean of torso; neck/head counter-rotate to look ahead.
    local_x(arm, "Spine", 30.0)
    local_x(arm, "Chest", 22.0)
    local_x(arm, "Neck", -34.0)
    local_x(arm, "Head", -26.0)

    # Cloth tails: point them down/back instead of inheriting the T-pose line.
    for name, deg in (("ClothBack", -45.0), ("ClothFront", -25.0),
                      ("ClothCoat.L", -35.0), ("ClothCoat.R", -35.0)):
        local_x(arm, name, deg)

    # IK targets in armature space.
    # Left hand wrist just above/behind the left handlebar grip.
    t_hand_l = make_target("IK_Hand_L", (0.245, -0.595, 0.84))
    # Right hand holds the pistol near the right thigh in the neutral pose.
    t_hand_r = make_target("IK_Hand_R", (-0.37, -0.14, 0.84))
    # Feet/ankles above the foot pegs.
    t_foot_l = make_target("IK_Foot_L", (0.17, 0.32, 0.37))
    t_foot_r = make_target("IK_Foot_R", (-0.17, 0.32, 0.37))
    add_ik(arm, "Forearm.L", t_hand_l, 2)
    add_ik(arm, "Forearm.R", t_hand_r, 2)
    add_ik(arm, "Shin.L", t_foot_l, 2)
    add_ik(arm, "Shin.R", t_foot_r, 2)
    bpy.context.view_layer.update()

    # Debug distances and bone tail positions after IK.
    for name in ("Forearm.L", "Forearm.R", "Shin.L", "Shin.R"):
        pb = arm.pose.bones[name]
        print("[POSE]", name, "tail", tuple(round(v, 3) for v in pb.tail))
    for name in ("UpperArm.L", "UpperArm.R", "Thigh.L", "Thigh.R"):
        pb = arm.pose.bones[name]
        print("[POSE]", name, "head", tuple(round(v, 3) for v in pb.head))

    render(arm, "_ride_pose_a.png")
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "_ride_pose_a.blend"), check_existing=False)
    print("[POSE] saved", mode)


if __name__ == "__main__":
    main()
