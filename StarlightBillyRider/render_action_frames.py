# -*- coding: utf-8 -*-
"""Render inspection frames of the three actions."""
import json
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / ".workbuddy"
ARM = "GH_StarBillyRider_Rig"

SHOTS = {
    "idle": [1, 16, 31, 46],
    "move": [1, 8, 15, 23, 30],
    "attack": [1, 8, 14, 17, 20, 28, 45],
}


def camera(scene, name, loc, look, scale):
    for n in ("PrevCam", "PrevKey", "PrevFill", "PrevRim"):
        o = bpy.data.objects.get(n)
        if o:
            bpy.data.objects.remove(o, do_unlink=True)
    cd = bpy.data.cameras.new("PrevCam")
    cam = bpy.data.objects.new("PrevCam", cd)
    scene.collection.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (Vector(look) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cd.type = "ORTHO"
    cd.ortho_scale = scale
    scene.camera = cam
    for n, pos, energy, size in (
        ("PrevKey", (4.0, -4.5, 5.0), 1300, 4.0),
        ("PrevFill", (-4.0, -2.0, 3.0), 650, 3.0),
        ("PrevRim", (1.0, 4.5, 4.0), 950, 3.0),
    ):
        ld = bpy.data.lights.new(n, "AREA")
        lo = bpy.data.objects.new(n, ld)
        scene.collection.objects.link(lo)
        lo.location = pos
        lo.rotation_euler = (Vector(look) - lo.location).to_track_quat("-Z", "Y").to_euler()
        ld.energy = energy
        ld.size = size
    world = scene.world or bpy.data.worlds.new("PrevWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background") or world.node_tree.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.075, 0.085, 0.11, 1.0)
    bg.inputs["Strength"].default_value = 1.2
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1400
    scene.render.resolution_y = 1000
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass


def main():
    arm = bpy.data.objects[ARM]
    scene = bpy.context.scene
    if arm.animation_data is None:
        arm.animation_data_create()
    actions = {a.name: a for a in bpy.data.actions}
    manifest = {}
    for label, frames in SHOTS.items():
        if label == "attack":
            camera(scene, "attack", (-4.8, -6.0, 2.45), (0.0, 0.0, 0.98), 3.7)
        else:
            camera(scene, label, (4.4, -6.0, 2.5), (0.0, 0.15, 0.95), 3.7)
        action = actions[f"GH_StarBilly_{label.capitalize()}"]
        arm.animation_data.action = action
        if action.slots:
            arm.animation_data.action_slot = action.slots[0]
        for frame in frames:
            scene.frame_set(frame)
            bpy.context.view_layer.update()
            path = OUT / f"_anim_{label}_{frame:02d}.png"
            scene.render.filepath = str(path)
            bpy.ops.render.render(write_still=True)
            manifest[f"{label}_{frame}"] = str(path)
            print(f"[RENDER] {label} frame {frame} -> {path}", flush=True)
    (HERE / "animation_frames.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
