# -*- coding: utf-8 -*-
"""Sandbox for the attack aim pose."""
import math
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / ".workbuddy"
ARM = "GH_StarBillyRider_Rig"


def add_ik(arm, bone, target, chain=2):
    pb = arm.pose.bones[bone]
    con = pb.constraints.new("IK")
    con.target = target
    con.chain_count = chain
    con.use_tail = True
    con.use_stretch = False
    arm.update_tag()
    bpy.context.view_layer.update()


def set_world_orientation(arm, bone, rotation, head=None):
    pb = arm.pose.bones[bone]
    if head is None:
        head = pb.head.copy()
    mat = rotation.to_4x4()
    mat.translation = head
    pb.matrix = mat
    bpy.context.view_layer.update()


def render(name, camera_loc, look=(0, -0.05, 1.0), scale=3.5):
    scene = bpy.context.scene
    for n in ("AimCam", "AimKey", "AimFill"):
        o = bpy.data.objects.get(n)
        if o:
            bpy.data.objects.remove(o, do_unlink=True)
    cd = bpy.data.cameras.new("AimCam")
    cam = bpy.data.objects.new("AimCam", cd)
    scene.collection.objects.link(cam)
    cam.location = camera_loc
    cam.rotation_euler = (Vector(look) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cd.type = "ORTHO"
    cd.ortho_scale = scale
    scene.camera = cam
    for n, pos, energy, size in (
        ("AimKey", (-3.5, -4.5, 5.0), 1200, 4.0),
        ("AimFill", (4.0, -2.5, 3.0), 600, 3.0),
    ):
        ld = bpy.data.lights.new(n, "AREA")
        lo = bpy.data.objects.new(n, ld)
        scene.collection.objects.link(lo)
        lo.location = pos
        lo.rotation_euler = (Vector(look) - lo.location).to_track_quat("-Z", "Y").to_euler()
        ld.energy = energy
        ld.size = size
    world = scene.world or bpy.data.worlds.new("AimWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background") or world.node_tree.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.075, 0.085, 0.11, 1.0)
    bg.inputs["Strength"].default_value = 1.2
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1400
    scene.render.resolution_y = 1000
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(OUT / name)
    bpy.ops.render.render(write_still=True)


def main():
    arm = bpy.data.objects[ARM]
    target = bpy.data.objects.new("AimTarget", None)
    bpy.context.scene.collection.objects.link(target)
    target.location = Vector((-0.42, -0.47, 1.09))
    add_ik(arm, "Forearm.R", target, 2)
    # Keep the pistol level even though the hand now inherits a new forearm roll.
    rest = arm.data.bones["Gun.R"].matrix_local.to_3x3()
    # Barrel is local -Y. Level/slightly raised in the push-forward aim pose.
    aim = Matrix.Rotation(math.radians(-4.0), 3, "X") @ rest
    # Head position follows the IK-posed hand.
    bpy.context.view_layer.update()
    set_world_orientation(arm, "Gun.R", aim)
    # Hand.R: try to line the palm up with the grip; inspect current result first.
    print("[AIM]", "Forearm.R tail", tuple(round(v, 3) for v in arm.pose.bones["Forearm.R"].tail))
    print("[AIM]", "Hand.R head", tuple(round(v, 3) for v in arm.pose.bones["Hand.R"].head))
    print("[AIM]", "Gun.R head/tail", tuple(round(v, 3) for v in arm.pose.bones["Gun.R"].head), tuple(round(v, 3) for v in arm.pose.bones["Gun.R"].tail))
    render("_aim_pose_front.png", (4.4, -6.0, 2.5))
    render("_aim_pose_right.png", (-5.8, -4.5, 1.9))
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "_aim_pose.blend"), check_existing=False)


if __name__ == "__main__":
    main()
