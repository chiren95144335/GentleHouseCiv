# 星徽·比利｜独立骑乘低模

来源素材：`D:\建模素材\sp比利`（角色、摩托车、手枪，贴图保留在 `source/textures`）。
素材原说明（`source/readme.txt`）要求不得二次配布原始模型、不得商用；如需公开发布本模组，请先确认模型作者与权利方许可。

## 成品

- 低模组成：人物 + 摩托车 + 手枪（未纳入 `武器.pmx` 的臂炮/背武器）。
- 三角面：8,248（人物 6,000、摩托 1,999、手枪 249）。
- 骨骼：30 根（原角色 380 根、摩托 48 根经过精简与权重重定向）。
- 材质：1 个 Unit 材质，1 张 2048×2048 图集（7 张不透明底色贴图重新打包）。
- 已去掉原模型的透明发丝叠层（`髮+`、`髮al`），避免低模出现透明发片和额外材质。
- 动作（30 fps）：
  - `GH_StarBilly_Idle`：60 帧 / 2.0 秒；轻微呼吸、头部微动、发动机微振、披风轻摆。
  - `GH_StarBilly_Move`：30 帧 / 1.0 秒；车轮旋转、车身侧倾和上下起伏、披风飘动。
  - `GH_StarBilly_Attack`：45 帧 / 1.5 秒；右手举枪、瞄准、开火后坐、收回。
- `potential_any_graph` 共 69 个槽位：
  - 4 个 `ATTACK*` 槽用 Attack；
  - 11 个 `RUN*` / `FORWARD_A` / `BACKWARD_A` 槽用 Move；
  - 其余 54 个槽（死亡、受击、闪避、转向等）全部用 Idle。

## 文件

- `星徽比利_骑乘低模_带动作.blend`：带材质、骨架和三段 Action 的 Blender 工程。
- `星徽比利_骑乘低模_动作预览.png`：待机、移动、瞄准、后坐四个关键帧总览。
- `星徽比利_骑乘低模_动作预览.gif`：待机 → 移动 → 进攻的循环动作预览。
- `project/`：CivModelTool 导出的 Civ6 源资产（`.fgx` / `.geo` / `.anm` / `.ast` / `.mtl` / `.tex`）。
- `project/DSGs/`：从官方 `Sid Meier's Civilization VI SDK Assets\Civ6\pantry\DSGs` 复制的
  `potential_any_graph.dsg` 与 `.dsgxml`，供 Cooker 解析 Unit 行为图。
- `cooked/GH_StarBillyUnit.blp` 和 `cooked/SHARED_DATA/`：Cooker 产物。

## 已接入模组

- 单位：`UNIT_GH_STARBILLY_HERO` → 成员类型 `GH_StarBillyRider`（1 个成员，Scout 队形）。
- 新 ArtDef：`UnitMemberTypes/GH_StarBillyRider`、`Unit_Bins/UnitAttachmentBins/GH_StarBillyRider`。
- 模型包：`GH_StarBillyUnit.blp`（Unit XLP 包），贴图/动画共享数据位于
  `Platforms/Windows/BLPs/SHARED_DATA/`。
- 单位图标仍是此前确认的 v2 头部纯勾线。

## 重建顺序

1. `build_atlas.py`（系统 Python）生成 `source/atlas/GH_StarBillyRider_BaseColor.png`。
2. Blender 以参考工程为输入运行 `build_rider_base.py` → `stage1_base.blend`。
3. `build_ride_base.py` → `stage2_ride.blend`（烘焙骑乘 IK 为 FK）。
4. `build_animation_actions.py` → `stage3_actions.blend`（创建三段唯一动作）。
5. `export_civ6_assets.py`：使用 Blender 5.3 + CivModelTool 导出 `project/`。
6. `finalize_civ6_project.py`：补齐 AST 时间轴时长并生成 Unit XLP。
7. Cooker 编译 `project/XLPs/GH_StarBillyUnit.xlp` 到 `cooked/`。
8. `GentleHouseCiv/build_mod.py` 生成模组工程，末尾自动调用
   `integrate_starbilly_unit.py`，将 ArtDef、Art.xml、BLP 与 SHARED_DATA 接好。
9. `GentleHouseCiv/package_mod.py` 生成 `.dep`/`.modinfo` 并部署。

## 验证状态

已通过：Cooker 单位包编译、BLP 与 SHARED_DATA 生成、AST 69 个槽位与时长核对、ArtDef/Art.xml 引用核对、Built 与游戏 Mods 目录哈希一致。
尚未执行：进入实际游戏存档查看模型比例、朝向和播放效果。
