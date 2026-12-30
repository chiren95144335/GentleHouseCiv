# -*- coding: utf-8 -*-
"""Build a low-poly, single-material rider + motorcycle base for Civ6.

Run with the imported MMD reference blend:
  blender -b Reference/StarlightBilly_MMD/star_billy_reference.blend \
      --python StarlightBillyRider/build_rider_base.py

The script keeps the approved source artwork, removes optional transparent
hair shells, decimates the rider and motorcycle, repacks seven opaque base
colour textures into one atlas, builds a <=60-bone unit rig, retargets the MMD
vertex weights, mounts a pistol in the right hand, and saves stage1_base.blend.
The riding pose and animation clip creation happen in a second stage.
"""
import json
import math
import re
import traceback
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
PROJECT = HERE / "project"
SOURCE = HERE / "source"
ATLAS = SOURCE / "atlas" / "GH_StarBillyRider_BaseColor.png"
REPORT = HERE / "base_stats.json"

ARM_NAME = "GH_StarBillyRider_Rig"
MESH_NAME = "GH_StarBillyRider_Mesh"
MAT_NAME = "GH_StarBillyRiderMat"
BUILD_COL = None

# Decimation targets (triangles).
TARGET_TRIS = {"character": 6000, "moto": 2000, "gun": 250}

# Atlas layout: 4x4 cells of 512 px, six px inset per cell.
GRID = 4
CELL = 512
PAD = 6
ATLAS_SIZE = GRID * CELL
TEX_CELL = {
    "颜": 0,
    "髮": 1,
    "体": 2,      # uses tex_body2.png
    "体2": 3,     # uses tex_body1.png
    "饰": 2,
    "饰2": 2,
    "腕": 4,
    "MAT_SPBilly_Motuoche": 5,
    "MAT_Billy_Weapon": 6,
}
KEEP_CHAR_MATS = {"颜", "髮", "体", "体2", "饰", "饰2", "腕"}

# Motorcycle wheel vertex groups. These groups are rotated by their wheel
# bones; every other motorcycle vertex follows MotoBody.
FRONT_WHEEL_GROUPS = {
    "Skn_Moto_F_Wheel_01", "Skn_Moto_F_Wheel_06",
    "Skn_Moto_F_Wheel_07", "Skn_Moto_F_Wheel_08",
}
REAR_WHEEL_GROUPS = {"Skn_Moto_B_Wheel_02"}


def log(msg):
    print("[BASE] " + msg, flush=True)


def select_only(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def clone_mesh(obj, name):
    """Clone mesh data and vertex weights; drop all non-rest pose data."""
    copy = obj.copy()
    copy.data = obj.data.copy()
    copy.name = name
    BUILD_COL.objects.link(copy)
    copy.parent = None
    for coll in list(copy.users_collection):
        if coll != BUILD_COL:
            coll.objects.unlink(copy)
    copy.matrix_world = Matrix.Identity(4)
    copy.location = (0.0, 0.0, 0.0)
    copy.rotation_euler = (0.0, 0.0, 0.0)
    copy.scale = (1.0, 1.0, 1.0)
    for mod in list(copy.modifiers):
        copy.modifiers.remove(mod)
    for const in list(copy.constraints):
        copy.constraints.remove(const)
    copy.animation_data_clear()
    if copy.data.shape_keys:
        copy.shape_key_clear()
    return copy


def strip_faces_by_materials(obj, keep_names):
    """Delete faces using non-kept materials and renumber slots."""
    me = obj.data
    old_names = [(m.name if m else "") for m in me.materials]
    keep_indices = [i for i, n in enumerate(old_names) if n in keep_names]
    remap = {old: new for new, old in enumerate(keep_indices)}
    kept_materials = [me.materials[i] for i in keep_indices]

    bm = bmesh.new()
    bm.from_mesh(me)
    delete_faces = [f for f in bm.faces if f.material_index not in remap]
    if delete_faces:
        bmesh.ops.delete(bm, geom=delete_faces, context="FACES")
    for f in bm.faces:
        f.material_index = remap[f.material_index]
    loose = [v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context="VERTS")
    bm.to_mesh(me)
    bm.free()
    me.materials.clear()
    for mat in kept_materials:
        me.materials.append(mat)
    me.update()
    log(f"{obj.name}: removed {len(delete_faces)} faces; kept materials {[m.name for m in kept_materials]}")


def triangle_count(mesh):
    mesh.calc_loop_triangles()
    return len(mesh.loop_triangles)


def decimate_to(obj, target_tris):
    me = obj.data
    before = triangle_count(me)
    mod = obj.modifiers.new("LowPoly", "DECIMATE")
    mod.decimate_type = "COLLAPSE"
    mod.ratio = min(1.0, float(target_tris) / max(1, before))
    mod.use_collapse_triangulate = True
    select_only(obj)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    after = triangle_count(obj.data)
    log(f"{obj.name}: triangles {before} -> {after} (target {target_tris})")
    return before, after


def create_atlas_material():
    image = bpy.data.images.load(str(ATLAS), check_existing=True)
    mat = bpy.data.materials.new(MAT_NAME)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    tex = nodes.new("ShaderNodeTexImage")
    tex.location = (-420, 120)
    tex.image = image
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (80, 120)
    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (380, 120)
    mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    mat.node_tree.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bsdf.inputs["Roughness"].default_value = 0.72
    bsdf.inputs["Metallic"].default_value = 0.0
    log(f"atlas material created from {ATLAS}")
    return mat


def remap_uvs_and_set_atlas(obj, atlas_mat):
    me = obj.data
    if not me.uv_layers.active:
        raise RuntimeError(f"{obj.name}: source has no UV map")
    uv_data = me.uv_layers.active.data
    material_names = [(m.name if m else "") for m in me.materials]
    per_material_cell = []
    for name in material_names:
        if name not in TEX_CELL:
            raise RuntimeError(f"{obj.name}: no atlas cell for material {name!r}")
        per_material_cell.append(TEX_CELL[name])

    u_values = [loop.uv[0] for loop in uv_data]
    v_values = [loop.uv[1] for loop in uv_data]
    log(f"{obj.name}: source UV range u[{min(u_values):.3f},{max(u_values):.3f}] v[{min(v_values):.3f},{max(v_values):.3f}]")

    for poly in me.polygons:
        cell = per_material_cell[poly.material_index]
        col, row = cell % GRID, cell // GRID
        bottom_row = GRID - 1 - row
        u0 = (col * CELL + PAD) / ATLAS_SIZE
        u1 = (col * CELL + CELL - PAD) / ATLAS_SIZE
        v0 = (bottom_row * CELL + PAD) / ATLAS_SIZE
        v1 = (bottom_row * CELL + CELL - PAD) / ATLAS_SIZE
        for loop_index in poly.loop_indices:
            u, v = uv_data[loop_index].uv
            u = max(0.0, min(1.0, u))
            v = max(0.0, min(1.0, v))
            uv_data[loop_index].uv = (u0 + u * (u1 - u0), v0 + v * (v1 - v0))

    me.materials.clear()
    me.materials.append(atlas_mat)
    for poly in me.polygons:
        poly.material_index = 0
    me.update()
    log(f"{obj.name}: UVs remapped, single material assigned")


def make_armature(src_char_arm):
    data = bpy.data.armatures.new(ARM_NAME)
    arm = bpy.data.objects.new(ARM_NAME, data)
    BUILD_COL.objects.link(arm)
    arm.location = (0.0, 0.0, 0.0)
    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = data.edit_bones

    def src(name):
        b = src_char_arm.data.bones[name]
        return b.head_local.copy(), b.tail_local.copy()

    def add(name, head, tail, parent=None):
        bone = eb.new(name)
        bone.head = head
        bone.tail = tail
        bone.use_deform = True
        if parent:
            bone.parent = eb[parent]
            bone.use_connect = False
        return bone

    def add_src(name, parent, src_name=None):
        h, t = src(src_name or name)
        return add(name, h, t, parent)

    add("Root", Vector((0, 0, 0)), Vector((0, 0, 0.2)))
    add("MotoBody", Vector((0, 0, 0.80)), Vector((0, 0.20, 0.80)), "Root")
    # Three-bone spine chain (keeps the MMD rest positions).
    add("Hips", Vector((0, 0.047, 1.085)), Vector((0, -0.026, 1.098)), "MotoBody")
    add("Spine", src("上半身")[0], src("上半身1")[1], "Hips")
    add("Chest", src("上半身1")[1], src("上半身2")[1], "Spine")
    add("Neck", src("首")[0], src("首")[1], "Chest")
    add("Head", src("頭")[0], src("頭")[1], "Neck")

    for side in ("L", "R"):
        add_src(f"Shoulder.{side}", "Chest", f"肩.{side}")
        add_src(f"UpperArm.{side}", f"Shoulder.{side}", f"腕.{side}")
        add_src(f"Forearm.{side}", f"UpperArm.{side}", f"ひじ.{side}")
        add_src(f"Hand.{side}", f"Forearm.{side}", f"手首.{side}")
        add_src(f"Thigh.{side}", "Hips", f"足.{side}")
        add_src(f"Shin.{side}", f"Thigh.{side}", f"ひざ.{side}")
        add_src(f"Foot.{side}", f"Shin.{side}", f"足首.{side}")
        add_src(f"Toe.{side}", f"Foot.{side}", f"つま先.{side}")

    # Wheel bones: after the +90 degree bike yaw the axles run along world X.
    add("MotoWheelF", Vector((0, -1.147, 0.353)), Vector((0.20, -1.147, 0.353)), "MotoBody")
    add("MotoWheelR", Vector((0, 0.819, 0.353)), Vector((0.20, 0.819, 0.353)), "MotoBody")

    # Right-hand weapon attachment. The gun is translated so its grip sits at
    # this same point in the T-pose (see mount_gun).
    add("Gun.R", Vector((-0.640, 0.006, 1.115)), Vector((-0.640, -0.20, 1.115)), "Hand.R")

    # Four cloth bones for the long scarf/coat tails so they can be directed
    # down/back in the riding pose instead of remaining in the T-pose direction.
    add("ClothBack", src("String1_1")[0], src("String1_17")[1], "Chest")
    add("ClothFront", src("String2_1")[0], src("String2_9")[1], "Chest")
    add("ClothCoat.L", src("String3_1.L")[0], src("String3_21.L")[1], "Chest")
    add("ClothCoat.R", src("String3_1.R")[0], src("String3_21.R")[1], "Chest")

    bpy.ops.object.mode_set(mode="OBJECT")
    arm.data.display_type = "OCTAHEDRAL"
    log(f"final rig built with {len(arm.data.bones)} bones")
    return arm


def char_target(group, src_arm):
    """Map an MMD character vertex group to the simplified rig."""
    if not group or group.startswith("mmd_"):
        return None
    # Side tokens appear both as ".L/.R" and as middle tokens such as
    # "Ctr_L_UpArm_Item_03" / "Skn_L_Ear".  Matching only the suffix would
    # silently bind left-side sleeve/arm attachments to the right arm.
    has_l = bool(re.search(r"(^|[._])L($|[._])", group))
    has_r = bool(re.search(r"(^|[._])R($|[._])", group))
    side = "L" if has_l and not has_r else ("R" if has_r and not has_l else None)
    g = group

    # torso / head
    if g in {"全ての親", "センター", "グルーブ", "腰", "下半身", "腰キャンセル.L", "腰キャンセル.R"}:
        return "Hips"
    if g.startswith("尻"):
        return "Hips"
    if g == "上半身":
        return "Spine"
    if g.startswith("上半身1") or g.startswith("上半身2"):
        return "Chest"
    if g == "首":
        return "Neck"
    if g == "頭" or "Hair" in g or g.startswith("Skn_L_Ear") or g.startswith("Skn_R_Ear"):
        return "Head"

    # clothes and accessories
    if g.startswith("String1"):
        return "ClothBack"
    if g.startswith("String2"):
        return "ClothFront"
    if g.startswith("String3"):
        return f"ClothCoat.{side}" if side else "Chest"
    if g.startswith("Skn_L_Wing_C"):
        return "ClothCoat.L"
    if g.startswith("Skn_R_Wing_C"):
        return "ClothCoat.R"
    if "Scarf" in g or "Coolar" in g or "Collar" in g or "Jacket" in g or "Wing" in g:
        return "Chest"
    if g.startswith("Skn_YaoDai") or g.startswith("Skn_L_Card") or g.startswith("Skn_R_Card"):
        return "Hips"

    # arms
    if g.startswith("肩P") or g.startswith("肩C") or g.startswith("肩."):
        return f"Shoulder.{side}" if side else "Chest"
    if g.startswith("肩補助") or g.startswith("胸"):
        return "Chest"
    if g.startswith("腕補助"):
        return f"Shoulder.{side}" if side else "Chest"
    if g.startswith("腕捩") or g.startswith("腕.") or "UpArm" in g:
        return f"UpperArm.{side}" if side else "UpperArm.R"
    if g.startswith("ひじ補助") or g.startswith("ひじ.") or g.startswith("手捩") or "Forearm" in g or "XiuZi" in g:
        return f"Forearm.{side}" if side else "Forearm.R"
    if g.startswith("手首") or g.startswith("ダミー") or g.startswith("親指") or g.startswith("人指") or g.startswith("中指") or g.startswith("薬指") or g.startswith("小指"):
        return f"Hand.{side}" if side else "Hand.R"

    # legs
    if g.startswith("足首"):
        return f"Foot.{side}" if side else "Foot.R"
    if g.startswith("つま先") or g.startswith("足先"):
        return f"Toe.{side}" if side else "Toe.R"
    if g.startswith("ひざ"):
        return f"Shin.{side}" if side else "Shin.R"
    if "LegSkell" in g:
        return f"Shin.{side}" if side else "Shin.R"
    if g.startswith("足2"):
        return f"Thigh.{side}" if side else "Thigh.R"
    if g.startswith("足D"):
        return f"Thigh.{side}" if side else "Thigh.R"
    if g.startswith("足.") or g.startswith("足IK") or g.startswith("足ＩＫ"):
        return f"Thigh.{side}" if side else "Thigh.R"

    # fallback: nearest explicitly known MMD bone in the parent chain
    explicit = {
        "上半身2": "Chest", "上半身1": "Chest", "上半身": "Spine",
        "首": "Neck", "頭": "Head", "腰": "Hips", "下半身": "Hips",
        "肩.L": "Shoulder.L", "肩.R": "Shoulder.R",
        "腕.L": "UpperArm.L", "腕.R": "UpperArm.R",
        "ひじ.L": "Forearm.L", "ひじ.R": "Forearm.R",
        "手首.L": "Hand.L", "手首.R": "Hand.R",
        "足.L": "Thigh.L", "足.R": "Thigh.R",
        "ひざ.L": "Shin.L", "ひざ.R": "Shin.R",
        "足首.L": "Foot.L", "足首.R": "Foot.R",
        "つま先.L": "Toe.L", "つま先.R": "Toe.R",
    }
    cur = src_arm.data.bones.get(g)
    while cur is not None:
        if cur.name in explicit:
            return explicit[cur.name]
        cur = cur.parent
    return None


def retarget_character_weights(obj, src_arm, final_bone_names):
    me = obj.data
    group_names = {g.index: g.name for g in obj.vertex_groups}
    snapshot = []
    totals_by_target = {}
    unmapped = set()
    for v in me.vertices:
        totals = {}
        for g in v.groups:
            name = group_names.get(g.group, "")
            target = char_target(name, src_arm)
            if target is None:
                if name and not name.startswith("mmd_"):
                    unmapped.add(name)
                continue
            if target not in final_bone_names:
                raise RuntimeError(f"mapped to unknown bone {target}")
            totals[target] = totals.get(target, 0.0) + float(g.weight)
        snapshot.append(totals)
        for target, value in totals.items():
            totals_by_target[target] = totals_by_target.get(target, 0.0) + value

    # clear old vertex groups then create final ones
    obj.vertex_groups.clear()
    groups = {name: obj.vertex_groups.new(name=name) for name in final_bone_names}
    fallback_count = 0
    for index, totals in enumerate(snapshot):
        items = sorted(((name, w) for name, w in totals.items() if w > 1e-5), key=lambda x: -x[1])[:4]
        if not items:
            z = me.vertices[index].co.z
            if z > 1.60:
                target = "Head"
            elif z > 1.30:
                target = "Chest"
            elif z > 1.05:
                target = "Spine"
            else:
                target = "Hips"
            items = [(target, 1.0)]
            fallback_count += 1
        total = sum(w for _, w in items)
        for target, weight in items:
            groups[target].add([index], weight / total, "REPLACE")
    log(f"{obj.name}: retargeted {len(me.vertices)} vertices, fallback {fallback_count}, unused groups {sorted(unmapped)[:20]}")
    log("weight mass: " + str({k: round(v, 1) for k, v in sorted(totals_by_target.items(), key=lambda x: -x[1])[:20]}))


def retarget_moto_weights(obj):
    me = obj.data
    group_names = {g.index: g.name for g in obj.vertex_groups}
    snapshot = []
    counts = {"front": 0, "rear": 0, "body": 0}
    for v in me.vertices:
        front = 0.0
        rear = 0.0
        for g in v.groups:
            name = group_names.get(g.group, "")
            if name in FRONT_WHEEL_GROUPS:
                front += float(g.weight)
            elif name in REAR_WHEEL_GROUPS:
                rear += float(g.weight)
        if front > rear and front > 0.25:
            snapshot.append(("front", 1.0))
            counts["front"] += 1
        elif rear > 0.25:
            snapshot.append(("rear", 1.0))
            counts["rear"] += 1
        else:
            snapshot.append(("body", 1.0))
            counts["body"] += 1
    obj.vertex_groups.clear()
    groups = {name: obj.vertex_groups.new(name=name) for name in ("MotoBody", "MotoWheelF", "MotoWheelR")}
    mapping = {"front": "MotoWheelF", "rear": "MotoWheelR", "body": "MotoBody"}
    for index, (kind, weight) in enumerate(snapshot):
        groups[mapping[kind]].add([index], weight, "REPLACE")
    log(f"{obj.name}: rigid remap counts {counts}")


def mount_gun(obj):
    """Translate the pistol so its grip sits in the right hand in the T-pose."""
    # Grip point from the PMX handgun bones is approximately (0, -0.03, 0.99);
    # palm centre of Hand.R is around (-0.64, 0.006, 1.115).
    offset = Vector((-0.640, 0.036, 0.125))
    obj.data.transform(Matrix.Translation(offset))
    obj.data.update()
    log(f"gun mounted with offset {tuple(round(v, 4) for v in offset)}")


def bind(obj, arm):
    obj.parent = arm
    obj.matrix_parent_inverse = Matrix.Identity(4)
    mod = obj.modifiers.new("Armature", "ARMATURE")
    mod.object = arm


def render_base(arm, mesh):
    # Camera looking at the T-pose asset from the right-front.
    scene = bpy.context.scene
    camera_data = bpy.data.cameras.new("BasePreviewCam")
    camera = bpy.data.objects.new("BasePreviewCam", camera_data)
    BUILD_COL.objects.link(camera)
    camera.location = (3.8, -5.2, 2.6)
    direction = Vector((0.0, 0.35, 1.0)) - camera.location
    camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = 4.0
    scene.camera = camera

    light_data = bpy.data.lights.new("BasePreviewKey", "AREA")
    light = bpy.data.objects.new("BasePreviewKey", light_data)
    BUILD_COL.objects.link(light)
    light.location = (-3.0, -4.0, 5.0)
    light.rotation_euler = (Vector((0, 0.2, 1.0)) - light.location).to_track_quat("-Z", "Y").to_euler()
    light_data.energy = 700
    light_data.size = 4.0

    world = bpy.data.worlds.new("BasePreviewWorld")
    scene.world = world
    world.use_nodes = True
    background = world.node_tree.nodes.get("Background") or world.node_tree.nodes.new("ShaderNodeBackground")
    background.inputs["Color"].default_value = (0.025, 0.028, 0.036, 1.0)
    background.inputs["Strength"].default_value = 0.8

    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1400
    scene.render.resolution_y = 1000
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(HERE / "base_tpose_preview.png")
    scene.render.film_transparent = False
    scene.render.image_settings.color_mode = "RGB"
    bpy.ops.render.render(write_still=True)


def main():
    global BUILD_COL
    result = {"ok": False, "steps": [], "error": None}
    try:
        BUILD_COL = bpy.data.collections.new("SB_RiderBuild")
        bpy.context.scene.collection.children.link(BUILD_COL)
        src_char = bpy.data.objects["SP比利_mesh"]
        src_moto = bpy.data.objects["摩托_mesh"]
        src_gun = bpy.data.objects["枪_mesh"]
        src_arm = bpy.data.objects["SP比利_arm"]

        char = clone_mesh(src_char, "SB_CharacterLow")
        moto = clone_mesh(src_moto, "SB_MotoLow")
        gun = clone_mesh(src_gun, "SB_GunLow")
        result["steps"].append("cloned source meshes")

        strip_faces_by_materials(char, KEEP_CHAR_MATS)
        decimate_to(char, TARGET_TRIS["character"])
        decimate_to(moto, TARGET_TRIS["moto"])
        decimate_to(gun, TARGET_TRIS["gun"])
        result["steps"].append("decimated")

        # All characters face -Y in Blender. The source motorcycle points -X;
        # yaw it +90 degrees so its front faces -Y and its centre aligns with
        # the rider.
        moto.data.transform(Matrix.Rotation(math.radians(90.0), 4, "Z"))
        moto.data.update()
        mount_gun(gun)
        result["steps"].append("aligned motorcycle and mounted gun")

        atlas_mat = create_atlas_material()
        for obj in (char, moto, gun):
            remap_uvs_and_set_atlas(obj, atlas_mat)
        result["steps"].append("atlas applied")

        arm = make_armature(src_arm)
        final_names = set(arm.data.bones.keys())
        retarget_character_weights(char, src_arm, final_names)
        retarget_moto_weights(moto)
        gun.vertex_groups.clear()
        gun_group = gun.vertex_groups.new(name="Gun.R")
        gun_group.add(list(range(len(gun.data.vertices))), 1.0, "REPLACE")
        result["steps"].append("weights retargeted")

        # Join into one mesh for a single material and one armature modifier.
        select_only(char)
        for obj in (moto, gun):
            obj.select_set(True)
        bpy.ops.object.join()
        unit_mesh = bpy.context.object
        unit_mesh.name = MESH_NAME
        unit_mesh.data.name = MESH_NAME
        bind(unit_mesh, arm)
        result["steps"].append("meshes joined and bound")

        # Remove all reference objects / collections, leaving only the asset.
        for obj in list(bpy.data.objects):
            if obj not in (unit_mesh, arm):
                bpy.data.objects.remove(obj, do_unlink=True)
        for coll in list(bpy.data.collections):
            if coll != BUILD_COL:
                bpy.data.collections.remove(coll)
        # Keep the preview camera/light out of the exported asset.
        for obj in list(bpy.data.objects):
            if obj.type in {"CAMERA", "LIGHT"}:
                bpy.data.objects.remove(obj, do_unlink=True)
        bpy.context.scene.frame_set(1)
        bpy.data.orphans_purge(do_recursive=True)

        # Asset stats.
        unit_mesh.data.calc_loop_triangles()
        rest_info = {
            "bones": len(arm.data.bones),
            "bone_names": list(arm.data.bones.keys()),
            "vertices": len(unit_mesh.data.vertices),
            "triangles": len(unit_mesh.data.loop_triangles),
            "materials": [m.name for m in unit_mesh.data.materials],
            "vertex_groups": len(unit_mesh.vertex_groups),
            "dimensions": [round(float(v), 4) for v in unit_mesh.dimensions],
        }
        result.update(rest_info)
        result["steps"].append("reference scene removed")

        blend_path = HERE / "stage1_base.blend"
        bpy.ops.wm.save_as_mainfile(filepath=str(blend_path), check_existing=False)
        bpy.ops.file.make_paths_relative()
        bpy.ops.wm.save_as_mainfile(filepath=str(blend_path), check_existing=False)
        log("saved " + str(blend_path))

        # Render preview from the saved rest pose.
        try:
            render_base(arm, unit_mesh)
            result["preview"] = str(HERE / "base_tpose_preview.png")
        except Exception:
            result["render_error"] = traceback.format_exc()
        result["ok"] = True
    except Exception:
        result["error"] = traceback.format_exc()
        log("EXCEPTION\n" + result["error"])
    finally:
        REPORT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        log("RESULT " + json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
