# -*- coding: utf-8 -*-
"""Render low-resolution frame sequences for a compact action-preview GIF."""
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / ".workbuddy" / "gif_frames"
OUT.mkdir(parents=True, exist_ok=True)
ARM = "GH_StarBillyRider_Rig"
CLIPS = ("Idle", "Move", "Attack")


def setup(scene, label):
    for n in ("GifCam", "GifKey", "GifFill", "GifRim"):
        o = bpy.data.objects.get(n)
        if o:
            bpy.data.objects.remove(o, do_unlink=True)
    if label == "Attack":
        loc, look = (-4.8, -6.0, 2.45), (0.0, 0.0, 0.98)
    else:
        loc, look = (4.4, -6.0, 2.5), (0.0, 0.15, 0.95)
    cd = bpy.data.cameras.new("GifCam")
    cam = bpy.data.objects.new("GifCam", cd)
    scene.collection.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (Vector(look) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cd.type = "ORTHO"
    cd.ortho_scale = 3.45
    scene.camera = cam
    for n, pos, energy, size in (
        ("GifKey", (4.0, -4.5, 5.0), 1300, 4.0),
        ("GifFill", (-4.0, -2.0, 3.0), 650, 3.0),
        ("GifRim", (1.0, 4.5, 4.0), 950, 3.0),
    ):
        ld = bpy.data.lights.new(n, "AREA")
        lo = bpy.data.objects.new(n, ld)
        scene.collection.objects.link(lo)
        lo.location = pos
        lo.rotation_euler = (Vector(look) - lo.location).to_track_quat("-Z", "Y").to_euler()
        ld.energy = energy
        ld.size = size
    world = scene.world or bpy.data.worlds.new("GifWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background") or world.node_tree.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.075, 0.085, 0.11, 1.0)
    bg.inputs["Strength"].default_value = 1.2
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 700
    scene.render.resolution_y = 500
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False


def main():
    arm = bpy.data.objects[ARM]
    scene = bpy.context.scene
    if arm.animation_data is None:
        arm.animation_data_create()
    actions = {a.name: a for a in bpy.data.actions}
    for label in CLIPS:
        setup(scene, label)
        action = actions[f"GH_StarBilly_{label}"]
        arm.animation_data.action = action
        if action.slots:
            arm.animation_data.action_slot = action.slots[0]
        end = int(action.frame_range[1])
        for frame in range(1, end + 1, 2):
            scene.frame_set(frame)
            bpy.context.view_layer.update()
            scene.render.filepath = str(OUT / f"{label}_{frame:03d}.png")
            bpy.ops.render.render(write_still=True)
            print(f"[GIF] {label} {frame}", flush=True)


if __name__ == "__main__":
    main()
