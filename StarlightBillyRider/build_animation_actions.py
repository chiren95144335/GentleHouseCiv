# -*- coding: utf-8 -*-
"""Create the three unit actions (Idle, Move, Attack) on stage2_ride.blend.

Only these three clips are authored.  In the AST, every attack-like slot uses
Attack, every run-like slot uses Move, and every other slot uses Idle.
"""
import json
import math
from pathlib import Path

import bpy
from mathutils import Matrix, Quaternion, Vector

HERE = Path(__file__).resolve().parent
ARM = "GH_StarBillyRider_Rig"
REPORT = HERE / "actions_report.json"
FPS = 30
IDLE_NAME = "GH_StarBilly_Idle"
MOVE_NAME = "GH_StarBilly_Move"
ATTACK_NAME = "GH_StarBilly_Attack"


# ---------------------------------------------------------------------------
# local pose helpers


def snapshot(arm):
    return {
        pb.name: {
            "loc": pb.location.copy(),
            "quat": pb.rotation_quaternion.copy(),
            "scale": pb.scale.copy(),
        }
        for pb in arm.pose.bones
    }


def apply_pose(arm, pose):
    for pb in arm.pose.bones:
        data = pose[pb.name]
        pb.rotation_mode = "QUATERNION"
        pb.location = data["loc"]
        pb.rotation_quaternion = data["quat"]
        pb.scale = data["scale"]
    bpy.context.view_layer.update()


def clone_pose(pose):
    return {name: {k: v.copy() for k, v in data.items()} for name, data in pose.items()}


def local_rot(pose, bone, axis, degrees):
    if abs(degrees) < 1e-9:
        return
    pose[bone]["quat"] = pose[bone]["quat"] @ Quaternion(axis, math.radians(degrees))


def add_location(pose, bone, vec):
    pose[bone]["loc"] = pose[bone]["loc"] + Vector(vec)


def depth(arm, name):
    d = 0
    b = arm.data.bones[name]
    while b.parent is not None:
        d += 1
        b = b.parent
    return d


def freeze_current_pose(arm):
    """Convert evaluated IK/constraints to FK local transforms and clear them."""
    bpy.context.view_layer.update()
    evaluated = arm.evaluated_get(bpy.context.evaluated_depsgraph_get())
    matrices = {pb.name: evaluated.pose.bones[pb.name].matrix.copy()
                for pb in arm.pose.bones}
    for pb in arm.pose.bones:
        for con in list(pb.constraints):
            pb.constraints.remove(con)
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
    for name in sorted(matrices, key=lambda n: depth(arm, n)):
        arm.pose.bones[name].matrix = matrices[name]
    bpy.context.view_layer.update()
    return snapshot(arm)


def set_gun_world_orientation(arm, pitch_deg):
    """Set Gun.R's barrel (local -Y) to world-forward, with pitch in degrees.

    Negative pitch raises the muzzle; positive pitch lowers it.  The gun head
    stays at the palm, so the pistol pivots around the grip.
    """
    rest = arm.data.bones["Gun.R"].matrix_local.to_3x3()
    desired = Matrix.Rotation(math.radians(pitch_deg), 3, "X") @ rest
    pb = arm.pose.bones["Gun.R"]
    head = pb.head.copy()
    mat = desired.to_4x4()
    mat.translation = head
    pb.matrix = mat
    bpy.context.view_layer.update()


def solve_right_arm(arm, base_pose, target_loc, gun_pitch_deg):
    apply_pose(arm, base_pose)
    target = bpy.data.objects.new("TMP_AimTarget", None)
    bpy.context.scene.collection.objects.link(target)
    target.location = Vector(target_loc)
    pb = arm.pose.bones["Forearm.R"]
    con = pb.constraints.new("IK")
    con.target = target
    con.chain_count = 2
    con.use_tail = True
    con.use_stretch = False
    con.iterations = 120
    arm.update_tag()
    bpy.context.view_layer.update()
    set_gun_world_orientation(arm, gun_pitch_deg)
    pose = freeze_current_pose(arm)
    bpy.data.objects.remove(target, do_unlink=True)
    bpy.context.view_layer.update()
    return pose


# ---------------------------------------------------------------------------
# action keying


def key_all(arm, frame):
    for pb in arm.pose.bones:
        pb.keyframe_insert(data_path="location", frame=frame, group=pb.name)
        pb.keyframe_insert(data_path="rotation_quaternion", frame=frame, group=pb.name)
        pb.keyframe_insert(data_path="scale", frame=frame, group=pb.name)


def iter_fcurves(action):
    for layer in action.layers:
        for strip in layer.strips:
            if strip.type != "KEYFRAME":
                continue
            for bag in strip.channelbags:
                for fcurve in bag.fcurves:
                    yield fcurve


def force_interpolation(action, linear_contains=()):
    for fcurve in iter_fcurves(action):
        is_linear = any(tag in fcurve.data_path for tag in linear_contains)
        for kp in fcurve.keyframe_points:
            kp.interpolation = "LINEAR" if is_linear else "BEZIER"
            if not is_linear:
                kp.handle_left_type = "AUTO_CLAMPED"
                kp.handle_right_type = "AUTO_CLAMPED"


def new_action(arm, base_pose, name, frame_end, pose_keys,
               linear_contains=()):
    """Create an Action by auto-keying the armature and renaming it.

    frame_end is included in the report and scene range. pose_keys is an
    ordered list of (frame, pose).
    """
    if arm.animation_data is None:
        arm.animation_data_create()
    arm.animation_data.action = None
    apply_pose(arm, base_pose)
    scene = bpy.context.scene
    action = None
    for frame, pose in pose_keys:
        scene.frame_set(frame)
        apply_pose(arm, pose)
        key_all(arm, frame)
        if action is None:
            action = arm.animation_data.action
            if action is None:
                raise RuntimeError(f"keyframe insertion did not create an action for {name}")
            action.name = name
            action.use_fake_user = True
    if action is None:
        raise RuntimeError(f"no pose keys for {name}")
    force_interpolation(action, linear_contains=linear_contains)
    arm.animation_data.action = None
    apply_pose(arm, base_pose)
    scene.frame_start = 1
    scene.frame_end = frame_end
    scene.frame_set(1)
    return action


# ---------------------------------------------------------------------------
# pose generators


def idle_pose(base_pose, frame):
    if frame == 1 or frame == 60:
        return clone_pose(base_pose)
    t = (frame - 1) / 59.0
    breath = (1.0 - math.cos(2 * math.pi * t)) * 0.5
    bob = math.sin(2 * math.pi * 3 * t)
    sway = math.sin(2 * math.pi * t)
    pose = clone_pose(base_pose)
    # gentle breathing in the torso; small enough to keep the left hand on the bar
    local_rot(pose, "Spine", (1, 0, 0), 1.2 * breath)
    local_rot(pose, "Chest", (1, 0, 0), 0.8 * breath)
    local_rot(pose, "Neck", (1, 0, 0), -0.9 * breath)
    local_rot(pose, "Head", (1, 0, 0), -0.4 * breath)
    # slight engine vibration and a small head drift
    add_location(pose, "MotoBody", (0.0, 0.0, 0.0028 * bob))
    local_rot(pose, "Head", (0, 1, 0), 0.7 * sway)
    local_rot(pose, "Neck", (0, 1, 0), 0.35 * sway)
    # scarf / coat tails breathe with the idle
    for name, amp in (("ClothBack", 3.0), ("ClothFront", 2.2),
                      ("ClothCoat.L", 2.0), ("ClothCoat.R", 2.0)):
        local_rot(pose, name, (1, 0, 0), amp * sway)
        local_rot(pose, name, (0, 0, 1), 0.35 * amp * sway)
    return pose


def move_pose(base_pose, frame):
    t = (frame - 1) / 30.0
    pose = clone_pose(base_pose)
    # engine bounce and a gentle side-to-side roll of the whole motorcycle
    add_location(pose, "MotoBody", (0.0, 0.0, 0.004 * math.sin(4 * math.pi * t)))
    local_rot(pose, "MotoBody", (0, 1, 0), 2.0 * math.sin(2 * math.pi * t))
    # small head compensation
    local_rot(pose, "Head", (0, 0, 1), 0.7 * math.sin(2 * math.pi * t))
    # cloth streams back and flutters
    for name, amp in (("ClothBack", 6.0), ("ClothFront", 4.5),
                      ("ClothCoat.L", 5.0), ("ClothCoat.R", 5.0)):
        local_rot(pose, name, (1, 0, 0), amp * math.sin(2 * math.pi * t + 0.35))
        local_rot(pose, name, (0, 0, 1), 0.4 * amp * math.sin(2 * math.pi * t))
    # Wheel bones: local +Y after the bike yaw is the wheel axle.
    for name in ("MotoWheelF", "MotoWheelR"):
        pose[name]["quat"] = Quaternion((0, 1, 0), -2 * math.pi * (frame - 1) / 30.0)
    return pose


def main():
    arm = bpy.data.objects[ARM]
    scene = bpy.context.scene
    result = {"ok": False, "fps": FPS}
    try:
        scene.render.fps = FPS
        scene.render.fps_base = 1.0
        if arm.animation_data is None:
            arm.animation_data_create()
        arm.animation_data.action = None
        # Remove any leftover actions so the file contains exactly three clips.
        for action in list(bpy.data.actions):
            bpy.data.actions.remove(action)

        # Base pose: retain the baked riding posture, but point the pistol
        # low-ready instead of sideways.  Read it back as a reusable snapshot.
        apply_pose(arm, snapshot(arm))
        set_gun_world_orientation(arm, 12.0)
        base = snapshot(arm)

        # Compute the aim and recoil FK poses from the same base.
        aim_target = (-0.42, -0.47, 1.09)
        recoil_target = (-0.41, -0.395, 1.115)
        aim = solve_right_arm(arm, base, aim_target, -4.0)
        recoil = solve_right_arm(arm, base, recoil_target, -10.0)
        apply_pose(arm, base)

        # ---------------- Idle ----------------
        idle_keys = [1, 8, 15, 23, 31, 38, 46, 53, 60]
        idle_poses = [(f, idle_pose(base, f)) for f in idle_keys]
        idle = new_action(arm, base, IDLE_NAME, 60, idle_poses)

        # ---------------- Move ----------------
        move_keys = [1, 6, 11, 16, 21, 26, 30]
        move_poses = [(f, move_pose(base, f)) for f in move_keys]
        move = new_action(arm, base, MOVE_NAME, 30, move_poses,
                          linear_contains=("MotoWheel",))

        # ---------------- Attack ----------------
        attack_spec = [(1, base), (5, base), (14, aim), (17, aim),
                       (20, recoil), (24, aim), (31, aim), (45, base)]
        attack = new_action(arm, base, ATTACK_NAME, 45, attack_spec)

        result["actions"] = {
            a.name: {
                "range": [float(a.frame_range[0]), float(a.frame_range[1])],
                "slots": [s.name_display for s in a.slots],
                "fcurves": len(list(iter_fcurves(a))),
            }
            for a in (idle, move, attack)
        }
        result["base_gun_pitch"] = 12.0
        result["aim_gun_pitch"] = -4.0
        result["recoil_gun_pitch"] = -10.0
        result["aim_target"] = aim_target
        result["recoil_target"] = recoil_target

        # Save with Idle active for easy preview.
        arm.animation_data.action = idle
        if idle.slots:
            arm.animation_data.action_slot = idle.slots[0]
        scene.frame_start = 1
        scene.frame_end = 60
        scene.frame_set(1)
        apply_pose(arm, idle_pose(base, 1))
        # apply_pose above would overwrite active action evaluation; set frame
        bpy.context.view_layer.update()
        blend = HERE / "stage3_actions.blend"
        bpy.ops.wm.save_as_mainfile(filepath=str(blend), check_existing=False)
        result["blend"] = str(blend)
        result["ok"] = True
    except Exception:
        import traceback
        result["error"] = traceback.format_exc()
        print("[ACTIONS] EXCEPTION\n" + result["error"], flush=True)
    REPORT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print("[ACTIONS] RESULT " + json.dumps(result, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
