# -*- coding: utf-8 -*-
"""把Cooker产出的BLP/ArtDef与数据库XML组装为可直接安装的 .modinfo 模组。"""
import os
import shutil

# 以脚本自身位置推导目录：本脚本位于 <模组根>\GentleHouseCiv\。
_HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = _HERE
BUILT = os.path.join(os.path.dirname(_HERE), "GentleHouseCiv_Built")
GAME_MODS = r"C:\Users\86150\Documents\My Games\Sid Meier's Civilization VI\Mods\GentleHouseCiv"
MOD_ID = "7B3A5E21-6C8F-4D29-9E14-2F8A5C01B7D3"
README_SRC = os.path.join(os.path.dirname(PROJ), "README.md")

# 组装 Built 目录（仅保留运行时需要的文件）
for sub in ("Data", "Text", "Scripts", "UI", "ArtDefs", "Maps"):
    dst = os.path.join(BUILT, sub)
    if os.path.exists(dst):
        shutil.rmtree(dst)
    shutil.copytree(os.path.join(PROJ, sub), dst)
# 不把构建/烘焙日志带进发布包。
for _name in sorted(os.listdir(BUILT)):
    _path = os.path.join(BUILT, _name)
    if os.path.isfile(_path) and _name.lower().endswith(".log"):
        os.remove(_path)
# 最小化 .dep：只声明本模组真实提供的两个 BLP 与一个 artdef。
# Cooker 生成的 dep 会带上 <RequiredGameArtIDs> 中不存在的 "Shared" art ID，
# 以及 Clutter.artdef 等未提供的 artdef，导致游戏报
# "Unable to load art for content ... It has missing dependencies." 并整体拒绝美术包。
DEP = """<?xml version="1.0" encoding="UTF-8" ?>
<AssetObjects..GameDependencyData>
\t<ID>
\t\t<name text="GentleHouseCiv"/>
\t\t<id text="7B3A5E21-6C8F-4D29-9E14-2F8A5C01B7D3"/>
\t</ID>
\t<RequiredGameArtIDs/>
\t<SystemDependencies>
\t\t<Element>
\t\t\t<ConsumerName text="UI"/>
\t\t\t<ArtDefDependencyPaths/>
\t\t\t<LibraryDependencies>
\t\t\t\t<Element text="UITexture"/>
\t\t\t</LibraryDependencies>
\t\t\t<LoadsLibraries>true</LoadsLibraries>
\t\t</Element>
\t\t<Element>
\t\t\t<ConsumerName text="LeaderFallback"/>
\t\t\t<ArtDefDependencyPaths>
\t\t\t\t<Element text="FallbackLeaders.artdef"/>
\t\t\t</ArtDefDependencyPaths>
\t\t\t<LibraryDependencies>
\t\t\t\t<Element text="LeaderFallback"/>
\t\t\t</LibraryDependencies>
\t\t\t<LoadsLibraries>true</LoadsLibraries>
\t\t</Element>
\t\t<Element>
\t\t\t<ConsumerName text="Units"/>
\t\t\t<ArtDefDependencyPaths>
\t\t\t\t<Element text="Units.artdef"/>
\t\t\t\t<Element text="Unit_Bins.artdef"/>
\t\t\t</ArtDefDependencyPaths>
\t\t\t<LibraryDependencies>
\t\t\t\t<Element text="Unit"/>
\t\t\t\t<Element text="VFX"/>
\t\t\t\t<Element text="Light"/>
\t\t\t</LibraryDependencies>
\t\t\t<LoadsLibraries>true</LoadsLibraries>
\t\t</Element>
\t</SystemDependencies>
\t<ArtDefDependencies>
\t\t<Element>
\t\t\t<ArtDefPath text="FallbackLeaders.artdef"/>
\t\t\t<ArtDefDependencyPaths/>
\t\t</Element>
\t\t<Element>
\t\t\t<ArtDefPath text="Units.artdef"/>
\t\t\t<ArtDefDependencyPaths/>
\t\t</Element>
\t\t<Element>
\t\t\t<ArtDefPath text="Unit_Bins.artdef"/>
\t\t\t<ArtDefDependencyPaths/>
\t\t</Element>
\t</ArtDefDependencies>
\t<LibraryDependencies>
\t\t<Element>
\t\t\t<LibraryName text="LeaderFallback"/>
\t\t\t<PackageDependencies>
\t\t\t\t<Element text="LeaderFallbacks.blp"/>
\t\t\t</PackageDependencies>
\t\t</Element>
\t\t<Element>
\t\t\t<LibraryName text="UITexture"/>
\t\t\t<PackageDependencies>
\t\t\t\t<Element text="UILeaders.blp"/>
\t\t\t</PackageDependencies>
\t\t</Element>
\t\t<Element>
\t\t\t<LibraryName text="Unit"/>
\t\t\t<PackageDependencies>
\t\t\t\t<Element text="GH_StarBillyUnit.blp"/>
\t\t\t</PackageDependencies>
\t\t</Element>
\t</LibraryDependencies>
</AssetObjects..GameDependencyData>
"""
for root in (BUILT, PROJ):
    with open(os.path.join(root, "GentleHouseCiv.dep"), "w", encoding="utf-8", newline="\n") as f:
        f.write(DEP)

files = []
for root, _, names in os.walk(BUILT):
    for n in sorted(names):
        if n.endswith(".modinfo") or n.endswith(".blp") or n.endswith(".artdef"):
            continue
        if n.lower() == "readme.md":
            continue
        rel = os.path.relpath(os.path.join(root, n), BUILT).replace("\\", "/")
        files.append(rel)
files.sort(key=lambda x: (0 if x.endswith(".dep") else 1, x))
files_xml = "\n".join(f"\t\t<File>{f}</File>" for f in files)

modinfo = f"""<?xml version="1.0" encoding="utf-8"?>
<Mod id="{MOD_ID}" version="1">
\t<Properties>
\t\t<Name>LOC_MOD_GENTLE_HOUSE_NAME</Name>
\t\t<Teaser>LOC_MOD_GENTLE_HOUSE_TEASER</Teaser>
\t\t<Description>LOC_MOD_GENTLE_HOUSE_DESCRIPTION</Description>
\t\t<Authors>Fan Mod</Authors>
\t\t<CompatibleVersions>1.2,2.0</CompatibleVersions>
\t</Properties>
\t<ActionCriteria>
\t\t<Criteria id="GentleHouseCriteria" any="1">
\t\t\t<LeaderPlayable>Players:StandardPlayers::LEADER_NICOLE,StandardPlayers::LEADER_NICOLE,Players:Expansion1_Players::LEADER_NICOLE,Players:Expansion2_Players::LEADER_NICOLE,Players:StandardPlayers::LEADER_BILLY,StandardPlayers::LEADER_BILLY,Players:Expansion1_Players::LEADER_BILLY,Players:Expansion2_Players::LEADER_BILLY,Players:StandardPlayers::LEADER_ANBY,StandardPlayers::LEADER_ANBY,Players:Expansion1_Players::LEADER_ANBY,Players:Expansion2_Players::LEADER_ANBY,Players:StandardPlayers::LEADER_NEKO,StandardPlayers::LEADER_NEKO,Players:Expansion1_Players::LEADER_NEKO,Players:Expansion2_Players::LEADER_NEKO,Players:StandardPlayers::LEADER_STARBILLY,StandardPlayers::LEADER_STARBILLY,Players:Expansion1_Players::LEADER_STARBILLY,Players:Expansion2_Players::LEADER_STARBILLY</LeaderPlayable>
\t\t\t<RuleSetInUse>RULESET_STANDARD,RULESET_EXPANSION_1,RULESET_EXPANSION_2</RuleSetInUse>
\t\t</Criteria>
\t\t<Criteria id="GH_MapXP2">
\t\t\t<LeaderPlayable>Players:StandardPlayers::LEADER_NICOLE,StandardPlayers::LEADER_NICOLE,Players:Expansion1_Players::LEADER_NICOLE,Players:Expansion2_Players::LEADER_NICOLE,Players:StandardPlayers::LEADER_BILLY,StandardPlayers::LEADER_BILLY,Players:Expansion1_Players::LEADER_BILLY,Players:Expansion2_Players::LEADER_BILLY,Players:StandardPlayers::LEADER_ANBY,StandardPlayers::LEADER_ANBY,Players:Expansion1_Players::LEADER_ANBY,Players:Expansion2_Players::LEADER_ANBY,Players:StandardPlayers::LEADER_NEKO,StandardPlayers::LEADER_NEKO,Players:Expansion1_Players::LEADER_NEKO,Players:Expansion2_Players::LEADER_NEKO,Players:StandardPlayers::LEADER_STARBILLY,StandardPlayers::LEADER_STARBILLY,Players:Expansion1_Players::LEADER_STARBILLY,Players:Expansion2_Players::LEADER_STARBILLY</LeaderPlayable>
\t\t\t<RuleSetInUse>RULESET_EXPANSION_2</RuleSetInUse>
\t\t</Criteria>
\t</ActionCriteria>
\t<InGameActions>
\t\t<UpdateDatabase id="GentleHouseGameplay" criteria="GentleHouseCriteria">
\t\t\t<File>Data/GentleHouse_Civilizations.xml</File>
\t\t\t<File>Data/GentleHouse_Leaders.xml</File>
\t\t\t<File>Data/GentleHouse_Modifiers.xml</File>
			<File>Data/GentleHouse_UnitModifiers.xml</File>
			<File>Data/GentleHouse_EnergyCondenser.xml</File>
			<File>Data/GentleHouse_CunningWisdom.xml</File>
			<File>Data/GentleHouse_DomainExpansion.xml</File>
			<File>Data/GentleHouse_Celebrity.xml</File>
			<File>Data/GentleHouse_ErosiveField.xml</File>
			<File>Data/GentleHouse_Building.xml</File>
\t\t\t<File>Data/GentleHouse_Unit.xml</File>
\t\t\t<File>Data/GentleHouse_BillyAbility.xml</File>
\t\t\t<File>Data/GentleHouse_AnbyAgenda.xml</File>
\t\t\t<File>Data/GentleHouse_NekoAgenda.xml</File>
\t\t\t<File>Data/GentleHouse_StarBillyAgenda.xml</File>
\t\t\t<File>Data/GentleHouse_StarBillyHero.xml</File>
\t\t\t<File>Data/GentleHouse_NekoBirdHunting.xml</File>
\t\t\t<File>Data/GentleHouse_NekoCatAndMouse.xml</File>
\t\t\t<File>Data/GentleHouse_NekoCuriousLeftTail.xml</File>
\t\t\t<File>Data/GentleHouse_NekoClawSharpening.xml</File>
\t\t\t<File>Data/GentleHouse_NekoLuckyRightTail.xml</File>
\t\t\t<File>Data/GentleHouse_NekoPredator.xml</File>
\t\t\t<File>Data/GentleHouse_PrecisionDischarge.xml</File>
\t\t\t<File>Data/GentleHouse_Trained.xml</File>
\t\t\t<File>Data/GentleHouse_ChargeConduction.xml</File>
\t\t\t<File>Data/GentleHouse_StreetExperience.xml</File>
\t\t\t<File>Data/GentleHouse_ChargedField.xml</File>
\t\t</UpdateDatabase>
\t\t<UpdateColors id="GentleHouseColors" criteria="GentleHouseCriteria">
\t\t\t<File>Data/GentleHouse_Colors.xml</File>
\t\t</UpdateColors>
\t\t<UpdateColors id="GentleHousePlayerColors" criteria="GentleHouseCriteria">
\t\t\t<File>Data/GentleHouse_PlayerColors.xml</File>
\t\t\t<File>Data/GentleHouse_PlayerColors_Billy.xml</File>
\t\t\t<File>Data/GentleHouse_PlayerColors_Anby.xml</File>
\t\t\t<File>Data/GentleHouse_PlayerColors_Neko.xml</File>
			<File>Data/GentleHouse_PlayerColors_StarBilly.xml</File>
\t\t</UpdateColors>
\t\t<UpdateIcons id="GentleHouseIcons" criteria="GentleHouseCriteria">
\t\t\t<File>Data/GentleHouse_Icons.xml</File>
\t\t</UpdateIcons>
\t\t<UpdateText id="GentleHouseText" criteria="GentleHouseCriteria">
\t\t\t<File>Text/en_US/GentleHouse_Text.xml</File>
\t\t\t<File>Text/zh_Hans_CN/GentleHouse_Text.xml</File>
\t\t</UpdateText>
\t\t<UpdateArt id="GentleHouseArt" criteria="GentleHouseCriteria">
\t\t\t<File>GentleHouseCiv.dep</File>
\t\t</UpdateArt>
\t\t<AddGameplayScripts id="GentleHouseGameplayScripts" criteria="GentleHouseCriteria">
\t\t\t<File>Scripts/GentleHouse_Gameplay.lua</File>
\t\t\t<File>Scripts/GentleHouse_StarBillyAgenda.lua</File>
\t\t\t<File>Scripts/GentleHouse_StarBillyHero.lua</File>
\t\t</AddGameplayScripts>
\t\t<ImportFiles id="GentleHouseUIFiles" criteria="GentleHouseCriteria">
\t\t\t<File>UI/Additions/GentleHouse_QuestBridge.xml</File>
\t\t\t<File>UI/Additions/GentleHouse_QuestBridge.lua</File>\n\t\t\t<File>UI/Additions/GentleHouse_WonderBuy.xml</File>\n\t\t\t<File>UI/Additions/GentleHouse_WonderBuy.lua</File>\n\t\t\t<File>UI/Additions/GentleHouse_FastCharge.xml</File>\n\t\t\t<File>UI/Additions/GentleHouse_FastCharge.lua</File>
\t\t\t<File>UI/Additions/GentleHouse_RadiantArmament.xml</File>
\t\t\t<File>UI/Additions/GentleHouse_RadiantArmament.lua</File>
\t\t\t<File>UI/Additions/GentleHouse_NekoPredator.xml</File>
\t\t\t<File>UI/Additions/GentleHouse_NekoPredator.lua</File>
\t\t</ImportFiles>
\t\t<AddUserInterfaces id="GentleHouseQuestBridge" criteria="GentleHouseCriteria">
\t\t\t<Properties>
\t\t\t\t<Context>InGame</Context>
\t\t\t</Properties>
\t\t\t<File>UI/Additions/GentleHouse_QuestBridge.xml</File>
\t\t</AddUserInterfaces>\n\t\t<AddUserInterfaces id="GentleHouseWonderBuyUI" criteria="GentleHouseCriteria">\n\t\t\t<Properties>\n\t\t\t\t<Context>InGame</Context>\n\t\t\t</Properties>\n\t\t\t<File>UI/Additions/GentleHouse_WonderBuy.xml</File>\n\t\t</AddUserInterfaces>\n\t\t<AddUserInterfaces id="GentleHouseFastChargeUI" criteria="GentleHouseCriteria">\n\t\t\t<Properties>\n\t\t\t\t<Context>InGame</Context>\n\t\t\t</Properties>\n\t\t\t<File>UI/Additions/GentleHouse_FastCharge.xml</File>\n\t\t</AddUserInterfaces>
\t\t<AddUserInterfaces id="GentleHouseRadiantArmamentUI" criteria="GentleHouseCriteria">
\t\t\t<Properties>
\t\t\t\t<Context>InGame</Context>
\t\t\t</Properties>
\t\t\t<File>UI/Additions/GentleHouse_RadiantArmament.xml</File>
\t\t</AddUserInterfaces>
\t\t<AddUserInterfaces id="GentleHouseNekoPredatorUI" criteria="GentleHouseCriteria">
\t\t\t<Properties>
\t\t\t\t<Context>InGame</Context>
\t\t\t</Properties>
\t\t\t<File>UI/Additions/GentleHouse_NekoPredator.xml</File>
\t\t</AddUserInterfaces>
\t\t<ImportFiles id="GH_MapImport" criteria="GH_MapXP2">
\t\t\t<Properties><LoadOrder>20000</LoadOrder></Properties>
\t\t\t<File>Maps/Utility/AssignStartingPlots.lua</File>
\t\t</ImportFiles>
\t</InGameActions>
\t<FrontEndActions>
\t\t<UpdateDatabase id="GentleHouseConfig">
\t\t\t<File>Data/GentleHouse_Config.xml</File>
\t\t</UpdateDatabase>
\t\t<UpdateColors id="GentleHouseConfigColors">
\t\t\t<File>Data/GentleHouse_Colors.xml</File>
\t\t</UpdateColors>
\t\t<UpdateColors id="GentleHouseConfigPlayerColors">
\t\t\t<File>Data/GentleHouse_PlayerColors.xml</File>
\t\t\t<File>Data/GentleHouse_PlayerColors_Billy.xml</File>
\t\t\t<File>Data/GentleHouse_PlayerColors_Anby.xml</File>
\t\t\t<File>Data/GentleHouse_PlayerColors_Neko.xml</File>
			<File>Data/GentleHouse_PlayerColors_StarBilly.xml</File>
\t\t</UpdateColors>
\t\t<UpdateIcons id="GentleHouseConfigIcons">
\t\t\t<File>Data/GentleHouse_Icons.xml</File>
\t\t</UpdateIcons>
\t\t<UpdateText id="GentleHouseConfigText">
\t\t\t<File>Text/en_US/GentleHouse_Text.xml</File>
\t\t\t<File>Text/zh_Hans_CN/GentleHouse_Text.xml</File>
\t\t</UpdateText>
\t\t<UpdateArt id="GentleHouseConfigArt">
\t\t\t<File>GentleHouseCiv.dep</File>
\t\t</UpdateArt>
\t</FrontEndActions>
\t<Files>
{files_xml}
\t</Files>
</Mod>
"""
with open(os.path.join(BUILT, "GentleHouseCiv.modinfo"), "w", encoding="utf-8", newline="\n") as f:
    f.write(modinfo)

# README 是说明文档，不写入 modinfo 的 <Files> 清单，但随发布包一起分发。
if os.path.exists(README_SRC):
    shutil.copyfile(README_SRC, os.path.join(BUILT, "README.md"))

# 部署到游戏 Mods 目录
if os.path.exists(GAME_MODS):
    shutil.rmtree(GAME_MODS)
shutil.copytree(BUILT, GAME_MODS)

print("packaged files:", len(files))
print("deployed to:", GAME_MODS)
