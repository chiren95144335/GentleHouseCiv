# -*- coding: utf-8 -*-
"""Export geometry, animations, material and AST with CivModelTool."""
import json
import traceback
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
PROJECT = HERE / "project"
ARM = "GH_StarBillyRider_Rig"
MESH = "GH_StarBillyRider_Mesh"
REPORT = HERE / "export_report.json"

GEO_NAME = "GH_StarBillyRider_LOD0"
AST_NAME = "GH_StarBillyRider"
MAT_NAME = "GH_StarBillyRiderMat"
ACTION_NAMES = ["GH_StarBilly_Idle", "GH_StarBilly_Move", "GH_StarBilly_Attack"]


def slot_action(slot):
    # attack-like slots share the single Attack clip
    if "ATTACK" in slot:
        return "GH_StarBilly_Attack"
    # movement-like slots share the single Move clip
    if slot.startswith("RUN") or slot.startswith("FORWARD") or slot.startswith("BACKWARD"):
        return "GH_StarBilly_Move"
    # every other gameplay slot uses Idle
    return "GH_StarBilly_Idle"


def main():
    result = {"ok": False, "steps": []}
    try:
        if not hasattr(bpy.context.scene, "CMT"):
            res = bpy.ops.preferences.addon_enable(module="CivModelTool")
            result["addon_enable"] = list(res)
        settings = bpy.context.scene.CMT.ExporterSettings
        settings.ProjectPath = str(PROJECT)
        result["steps"].append("addon enabled")

        arm = bpy.data.objects[ARM]
        mesh = bpy.data.objects[MESH]
        actions = {a.name: a for a in bpy.data.actions if a.name in ACTION_NAMES}
        if set(actions) != set(ACTION_NAMES):
            raise RuntimeError(f"expected actions {ACTION_NAMES}, got {sorted(actions)}")

        # Fresh exporter lists.
        settings.GeoList.clear()
        settings.AnimationList.clear()
        settings.AstList.clear()
        settings.MaterialList.clear()
        settings.ArtdefList.clear()

        geo = settings.GeoList.add()
        geo.FileName = GEO_NAME
        geo.Class = "Unit"
        geo.Geometries.add().value = mesh

        for action_name in ACTION_NAMES:
            item = settings.AnimationList.add()
            item.value = actions[action_name]
            item.Class = "Unit"

        ast = settings.AstList.add()
        ast.FileName = AST_NAME
        ast.Class = "Unit"
        ast.DSG = "potential_any_graph"
        ast.Geometries.add().value = GEO_NAME
        counts = {"attack": 0, "move": 0, "idle": 0}
        mapping = {}
        for anim_slot in ast.Animations:
            target = slot_action(anim_slot.text)
            anim_slot.value = actions[target]
            mapping[anim_slot.text] = target
            counts["attack" if target == ACTION_NAMES[2] else
                   "move" if target == ACTION_NAMES[1] else "idle"] += 1
        result["slot_counts"] = counts
        result["slot_mapping"] = mapping
        result["steps"].append("geometry/animation/AST configured")

        settings.UVCount = 1
        settings.IsTriangulation = True
        settings.Compress = True
        settings.IsExportModel = True
        settings.IsExportAnimation = True
        settings.IsGenerateRef = True
        settings.IsExportAst = True
        settings.IsExportArtdef = False
        settings.TextureCompressionRate = "1"
        # This triggers export_material_update -> matlist_refresh.
        settings.IsExportMaterial = True
        result["material_list_count"] = len(settings.MaterialList)
        for mat_item in settings.MaterialList:
            result.setdefault("materials", []).append({
                "name": mat_item.FileName,
                "class_before": mat_item.Class,
                "textures_before": [(t.text, t.value, t.Channel) for t in mat_item.Textures],
            })
            if mat_item.FileName == MAT_NAME:
                mat_item.Class = "Unit"
                # Explicitly fill the BaseColor slot from the atlas node if the
                # callback has not already done so.
                material = bpy.data.materials[MAT_NAME]
                img = next((node.image for node in material.node_tree.nodes
                            if node.type == "TEX_IMAGE" and node.image), None)
                for tex in mat_item.Textures:
                    if tex.text == "BaseColor" and (not tex.value or tex.value == "None"):
                        if img is None:
                            raise RuntimeError("atlas image node is missing")
                        tex.value = img.name
                        tex.Channel = "BaseColor"
            result["materials"][-1]["class_after"] = mat_item.Class
            result["materials"][-1]["textures_after"] = [(t.text, t.value, t.Channel) for t in mat_item.Textures]

        # Make the mesh use its single material and ensure no selection surprises.
        bpy.ops.object.select_all(action="DESELECT")
        mesh.select_set(True)
        arm.select_set(True)
        bpy.context.view_layer.objects.active = mesh
        bpy.context.scene.frame_set(1)
        bpy.context.view_layer.update()

        result["steps"].append("invoking CivModelTool export")
        export_result = bpy.ops.cmt.exporter_ot_export()
        result["export_result"] = list(export_result)
        result["steps"].append("export returned")
        files = {}
        for p in sorted(PROJECT.rglob("*")):
            if p.is_file():
                files[p.relative_to(PROJECT).as_posix()] = p.stat().st_size
        result["files"] = files
        result["ok"] = True
    except Exception:
        result["error"] = traceback.format_exc()
        print("[EXPORT] EXCEPTION\n" + result["error"], flush=True)
    REPORT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print("[EXPORT] RESULT " + json.dumps(result, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
