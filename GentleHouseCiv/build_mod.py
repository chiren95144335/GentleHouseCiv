# -*- coding: utf-8 -*-
"""从 GentleHouseEmblem/Textures 生成《文明6》可直接安装的「狡兔屋 / 妮可·德玛拉」空壳模组。"""
import os
import re
import shutil
import struct
import uuid
import zipfile

# 以脚本自身位置推导项目根目录（GentleHouseCiv 的上一级），整个模组文件夹可任意移动。
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_TEX = os.path.join(ROOT, "GentleHouseEmblem", "Textures")
PROJ = os.path.join(ROOT, "GentleHouseCiv")
BUILT = os.path.join(ROOT, "GentleHouseCiv_Built")
SDK = r"E:\SteamLibrary\steamapps\common\Sid Meier's Civilization VI SDK"
TEMPLATE_ZIP = os.path.join(
    SDK, r"ModBuddy\Extensions\Application\ProjectTemplates\Civ6ModProject\1033\NewLeader.zip"
)
GAME_MODS = r"C:\Users\86150\Documents\My Games\Sid Meier's Civilization VI\Mods\GentleHouseCiv"

MOD_ID = "7B3A5E21-6C8F-4D29-9E14-2F8A5C01B7D3"
MOD_NAME = "Gentle House - Nicole Demara"
CIV = "CIVILIZATION_GENTLE_HOUSE"
LEADER = "LEADER_NICOLE"
CIV_TRAIT = "TRAIT_CIVILIZATION_GENTLE_HOUSE"
LEADER_TRAIT = "TRAIT_LEADER_NICOLE"
# Leader-only unit display trait, mirroring TRAIT_LEADER_UNIT_BYZANTINE_TAGMA.
# It lets the load screen associate UNIT_GH_STARBILLY_HERO with LEADER_STARBILLY
# without hiding the real leader-ability trait from GetLeaderUniqueTraits.
STARBILLY_UNIT_TRAIT = "TRAIT_LEADER_UNIT_GH_STARBILLY"

CIV_SIZES = [22, 30, 32, 36, 44, 45, 48, 50, 64, 80, 128, 200, 256]
BUILDING_SIZES = CIV_SIZES
UNIT_SIZES = [22, 32, 38, 50, 80, 256]
LEADER_SIZES = [32, 45, 50, 55, 64, 80, 256]
UI_TEXTURES = (
    [f"ICON_CIVILIZATION_GENTLE_HOUSE{s}" for s in CIV_SIZES]
    + [f"ICON_BUILDING_GH_OFFICE{s}" for s in BUILDING_SIZES]
    + [f"ICON_UNIT_GH_TUNNELER{s}" for s in UNIT_SIZES]
    + [f"ICON_UNIT_GH_STARBILLY_HERO{s}" for s in UNIT_SIZES]
    + [f"ICON_LEADER_NICOLE{s}" for s in LEADER_SIZES]
    + [f"ICON_LEADER_BILLY{s}" for s in LEADER_SIZES]
    + [f"ICON_LEADER_ANBY{s}" for s in LEADER_SIZES]
    + [f"ICON_LEADER_NEKO{s}" for s in LEADER_SIZES]
    + [f"ICON_LEADER_STARBILLY{s}" for s in LEADER_SIZES]
    + [
        "LEADER_NICOLE_PORTRAIT_FRONTEND",
        "LEADER_NICOLE_BACKGROUND",
        "LEADER_NICOLE_BACKGROUND_LOAD",
        "LEADER_NICOLE_NEUTRAL",
        "LEADER_NICOLE_NEUTRAL_EMPTY",
        "LEADER_BILLY_PORTRAIT_FRONTEND",
        "LEADER_BILLY_BACKGROUND",
        "LEADER_BILLY_BACKGROUND_LOAD",
        "LEADER_BILLY_NEUTRAL",
        "LEADER_BILLY_NEUTRAL_EMPTY",
        "LEADER_ANBY_PORTRAIT_FRONTEND",
        "LEADER_ANBY_BACKGROUND",
        "LEADER_ANBY_BACKGROUND_LOAD",
        "LEADER_ANBY_NEUTRAL",
        "LEADER_ANBY_NEUTRAL_EMPTY",
        "LEADER_NEKO_PORTRAIT_FRONTEND",
        "LEADER_NEKO_BACKGROUND",
        "LEADER_NEKO_BACKGROUND_LOAD",
        "LEADER_NEKO_NEUTRAL",
        "LEADER_NEKO_NEUTRAL_EMPTY",
        "LEADER_STARBILLY_PORTRAIT_FRONTEND",
        "LEADER_STARBILLY_BACKGROUND",
        "LEADER_STARBILLY_BACKGROUND_LOAD",
        "LEADER_STARBILLY_NEUTRAL",
        "LEADER_STARBILLY_NEUTRAL_EMPTY",
    ]
)
FALLBACK_TEX = ["FALLBACK_NEUTRAL_NICOLE", "FALLBACK_NEUTRAL_BILLY", "FALLBACK_NEUTRAL_ANBY", "FALLBACK_NEUTRAL_NEKO",
                "FALLBACK_NEUTRAL_STARBILLY"]
PLAYABLE_LEADERS = ["LEADER_NICOLE", "LEADER_BILLY", "LEADER_ANBY", "LEADER_NEKO", "LEADER_STARBILLY"]
LEADER_PLAYABLE = ",".join(
    part for leader in PLAYABLE_LEADERS for part in (
        f"Players:StandardPlayers::{leader}", f"StandardPlayers::{leader}",
        f"Players:Expansion1_Players::{leader}", f"Players:Expansion2_Players::{leader}",
    )
)

for d in (PROJ, BUILT, os.path.join(PROJ, "ArtDefs"), os.path.join(PROJ, "XLPs"),
          os.path.join(PROJ, "Textures"), os.path.join(PROJ, "Data"),
          os.path.join(PROJ, "Text", "en_US"), os.path.join(PROJ, "Text", "zh_Hans_CN"),
          os.path.join(PROJ, "Scripts"), os.path.join(PROJ, "UI", "Additions")):
    os.makedirs(d, exist_ok=True)


def w(path, content):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content.strip() + "\n")


def dds_info(path):
    d = open(path, "rb").read(128)
    assert d[:4] == b"DDS "
    h, w_, mips = struct.unpack("<I", d[12:16])[0], struct.unpack("<I", d[16:20])[0], struct.unpack("<I", d[28:32])[0]
    return w_, h, mips


def make_tex(name):
    path = os.path.join(SRC_TEX, name + ".dds")
    width, height, mips = dds_info(path)
    is_fallback = name in FALLBACK_TEX
    cls = "Leader_Fallback" if is_fallback else "UserInterface"
    tags = ("<Element text=\"Leader_Fallback\"/>\n\t\t<Element text=\"Leader\"/>\n\t\t<Element text=\"Fallback\"/>"
            if is_fallback else "<Element text=\"UserInterface\"/>")
    return f"""<?xml version="1.0" encoding="UTF-8" ?>
<AssetObjects::TextureInstance>
\t<m_ExportSettings>
\t\t<ePixelformat>PF_R8G8B8A8_UNORM</ePixelformat>
\t\t<eFilterType>FT_BOX</eFilterType>
\t\t<bUseMips>{'true' if mips > 1 else 'false'}</bUseMips>
\t\t<iNumManualMips>0</iNumManualMips>
\t\t<bCompleteMipChain>false</bCompleteMipChain>
\t\t<fValueClampMin>0.000000</fValueClampMin>
\t\t<fValueClampMax>1.000000</fValueClampMax>
\t\t<fSupportScale>1.000000</fSupportScale>
\t\t<fGammaIn>2.200000</fGammaIn>
\t\t<fGammaOut>2.200000</fGammaOut>
\t\t<iSlabWidth>0</iSlabWidth>
\t\t<iSlabHeight>0</iSlabHeight>
\t\t<iColorKeyX>64</iColorKeyX>
\t\t<iColorKeyY>64</iColorKeyY>
\t\t<iColorKeyZ>64</iColorKeyZ>
\t\t<eExportMode>TEXTURE_2D</eExportMode>
\t\t<bSampleFromTopLayer>false</bSampleFromTopLayer>
\t</m_ExportSettings>
\t<m_CookParams>
\t\t<m_Values/>
\t</m_CookParams>
\t<m_Version>
\t\t<major>4</major>
\t\t<minor>0</minor>
\t\t<build>253</build>
\t\t<revision>293</revision>
\t</m_Version>
\t<m_Height>{height}</m_Height>
\t<m_Width>{width}</m_Width>
\t<m_Depth>1</m_Depth>
\t<m_NumMipMaps>{mips - 1}</m_NumMipMaps>
\t<m_SourceFilePath text=""/>
\t<m_SourceObjectName text=""/>
\t<m_ImportedTime>0</m_ImportedTime>
\t<m_ExportedTime>0</m_ExportedTime>
\t<m_ClassName text="{cls}"/>
\t<m_DataFiles>
\t\t<Element>
\t\t\t<m_ID text="DDS"/>
\t\t\t<m_RelativePath text="{name}.dds"/>
\t\t</Element>
\t</m_DataFiles>
\t<m_Name text="{name}"/>
\t<m_Description text=""/>
\t<m_Tags>
\t\t{tags}
\t</m_Tags>
\t<m_Groups/>
</AssetObjects::TextureInstance>
"""


# 1. 复制 DDS 并生成同名 .tex
for name in UI_TEXTURES + FALLBACK_TEX:
    src = os.path.join(SRC_TEX, name + ".dds")
    assert os.path.exists(src), "missing " + src
    shutil.copy2(src, os.path.join(PROJ, "Textures", name + ".dds"))
    w(os.path.join(PROJ, "Textures", name + ".tex"), make_tex(name))

# 2. XLP
def xlp(class_name, package_name, entries):
    items = "\n".join(
        f"\t\t<Element>\n\t\t\t<m_EntryID text=\"{n}\"/>\n\t\t\t<m_ObjectName text=\"{n}\"/>\n\t\t</Element>"
        for n in entries
    )
    return f"""<?xml version="1.0" encoding="UTF-8" ?>
<AssetObjects..XLP>
\t<m_Version>
\t\t<major>4</major>
\t\t<minor>0</minor>
\t\t<build>253</build>
\t\t<revision>293</revision>
\t</m_Version>
\t<m_ClassName text="{class_name}"/>
\t<m_PackageName text="{package_name}"/>
\t<m_Entries>
{items}
\t</m_Entries>
\t<m_AllowedPlatforms>
\t\t<Element>WINDOWS</Element>
\t\t<Element>LINUX</Element>
\t\t<Element>MACOS</Element>
\t\t<Element>IOS</Element>
\t</m_AllowedPlatforms>
</AssetObjects..XLP>
"""


w(os.path.join(PROJ, "XLPs", "LeaderFallbacks.xlp"),
  xlp("LeaderFallback", "LeaderFallbacks", FALLBACK_TEX))
w(os.path.join(PROJ, "XLPs", "UILeaders.xlp"),
  xlp("UITexture", "UILeaders", UI_TEXTURES))

# 3. FallbackLeaders.artdef
w(os.path.join(PROJ, "ArtDefs", "FallbackLeaders.artdef"), """<?xml version="1.0" encoding="UTF-8" ?>
<AssetObjects..ArtDefSet>
\t<m_Version>
\t\t<major>4</major>
\t\t<minor>0</minor>
\t\t<build>253</build>
\t\t<revision>293</revision>
\t</m_Version>
\t<m_TemplateName text="LeaderFallback"/>
\t<m_RootCollections>
\t\t<Element>
\t\t\t<m_CollectionName text="Leaders"/>
\t\t\t<m_ReplaceMergedCollectionElements>false</m_ReplaceMergedCollectionElements>
\t\t\t<Element>
\t\t\t\t<m_Fields>
\t\t\t\t\t<m_Values/>
\t\t\t\t</m_Fields>
\t\t\t\t<m_ChildCollections>
\t\t\t\t\t<Element>
\t\t\t\t\t\t<m_CollectionName text="Animations"/>
\t\t\t\t\t\t<m_ReplaceMergedCollectionElements>false</m_ReplaceMergedCollectionElements>
\t\t\t\t\t\t<Element>
\t\t\t\t\t\t\t<m_Fields>
\t\t\t\t\t\t\t\t<m_Values>
\t\t\t\t\t\t\t\t\t<Element class="AssetObjects..BLPEntryValue">
\t\t\t\t\t\t\t\t\t\t<m_EntryName text="FALLBACK_NEUTRAL_NICOLE"/>
\t\t\t\t\t\t\t\t\t\t<m_XLPClass text="LeaderFallback"/>
\t\t\t\t\t\t\t\t\t\t<m_XLPPath text="LeaderFallbacks.xlp"/>
\t\t\t\t\t\t\t\t\t\t<m_BLPPackage text="LeaderFallbacks"/>
\t\t\t\t\t\t\t\t\t\t<m_LibraryName text="LeaderFallback"/>
\t\t\t\t\t\t\t\t\t\t<m_ParamName text="BLP Entry"/>
\t\t\t\t\t\t\t\t\t</Element>
\t\t\t\t\t\t\t\t</m_Values>
\t\t\t\t\t\t\t</m_Fields>
\t\t\t\t\t\t\t<m_ChildCollections/>
\t\t\t\t\t\t\t<m_Name text="DEFAULT"/>
\t\t\t\t\t\t\t<m_AppendMergedParameterCollections>false</m_AppendMergedParameterCollections>
\t\t\t\t\t\t</Element>
\t\t\t\t\t</Element>
\t\t\t\t</m_ChildCollections>
\t\t\t\t<m_Name text="LEADER_NICOLE"/>
\t\t\t\t<m_AppendMergedParameterCollections>false</m_AppendMergedParameterCollections>
\t\t\t</Element>
\t\t\t<Element>
\t\t\t\t<m_Fields>
\t\t\t\t\t<m_Values/>
\t\t\t\t</m_Fields>
\t\t\t\t<m_ChildCollections>
\t\t\t\t\t<Element>
\t\t\t\t\t\t<m_CollectionName text="Animations"/>
\t\t\t\t\t\t<m_ReplaceMergedCollectionElements>false</m_ReplaceMergedCollectionElements>
\t\t\t\t\t\t<Element>
\t\t\t\t\t\t\t<m_Fields>
\t\t\t\t\t\t\t\t<m_Values>
\t\t\t\t\t\t\t\t\t<Element class="AssetObjects..BLPEntryValue">
\t\t\t\t\t\t\t\t\t\t<m_EntryName text="FALLBACK_NEUTRAL_BILLY"/>
\t\t\t\t\t\t\t\t\t\t<m_XLPClass text="LeaderFallback"/>
\t\t\t\t\t\t\t\t\t\t<m_XLPPath text="LeaderFallbacks.xlp"/>
\t\t\t\t\t\t\t\t\t\t<m_BLPPackage text="LeaderFallbacks"/>
\t\t\t\t\t\t\t\t\t\t<m_LibraryName text="LeaderFallback"/>
\t\t\t\t\t\t\t\t\t\t<m_ParamName text="BLP Entry"/>
\t\t\t\t\t\t\t\t\t</Element>
\t\t\t\t\t\t\t\t</m_Values>
\t\t\t\t\t\t\t</m_Fields>
\t\t\t\t\t\t\t<m_ChildCollections/>
\t\t\t\t\t\t\t<m_Name text="DEFAULT"/>
\t\t\t\t\t\t\t<m_AppendMergedParameterCollections>false</m_AppendMergedParameterCollections>
\t\t\t\t\t\t</Element>
\t\t\t\t\t</Element>
\t\t\t\t</m_ChildCollections>
\t\t\t\t<m_Name text="LEADER_BILLY"/>
\t\t\t\t<m_AppendMergedParameterCollections>false</m_AppendMergedParameterCollections>
\t\t\t</Element>
\t\t\t<Element>
\t\t\t\t<m_Fields>
\t\t\t\t\t<m_Values/>
\t\t\t\t</m_Fields>
\t\t\t\t<m_ChildCollections>
\t\t\t\t\t<Element>
\t\t\t\t\t\t<m_CollectionName text="Animations"/>
\t\t\t\t\t\t<m_ReplaceMergedCollectionElements>false</m_ReplaceMergedCollectionElements>
\t\t\t\t\t\t<Element>
\t\t\t\t\t\t\t<m_Fields>
\t\t\t\t\t\t\t\t<m_Values>
\t\t\t\t\t\t\t\t\t<Element class="AssetObjects..BLPEntryValue">
\t\t\t\t\t\t\t\t\t\t<m_EntryName text="FALLBACK_NEUTRAL_ANBY"/>
\t\t\t\t\t\t\t\t\t\t<m_XLPClass text="LeaderFallback"/>
\t\t\t\t\t\t\t\t\t\t<m_XLPPath text="LeaderFallbacks.xlp"/>
\t\t\t\t\t\t\t\t\t\t<m_BLPPackage text="LeaderFallbacks"/>
\t\t\t\t\t\t\t\t\t\t<m_LibraryName text="LeaderFallback"/>
\t\t\t\t\t\t\t\t\t\t<m_ParamName text="BLP Entry"/>
\t\t\t\t\t\t\t\t\t</Element>
\t\t\t\t\t\t\t\t</m_Values>
\t\t\t\t\t\t\t</m_Fields>
\t\t\t\t\t\t\t<m_ChildCollections/>
\t\t\t\t\t\t\t<m_Name text="DEFAULT"/>
\t\t\t\t\t\t\t<m_AppendMergedParameterCollections>false</m_AppendMergedParameterCollections>
\t\t\t\t\t\t</Element>
\t\t\t\t\t</Element>
\t\t\t\t</m_ChildCollections>
\t\t\t\t<m_Name text="LEADER_ANBY"/>
\t\t\t\t<m_AppendMergedParameterCollections>false</m_AppendMergedParameterCollections>
\t\t\t</Element>
\t\t\t<Element>
\t\t\t\t<m_Fields>
\t\t\t\t\t<m_Values/>
\t\t\t\t</m_Fields>
\t\t\t\t<m_ChildCollections>
\t\t\t\t\t<Element>
\t\t\t\t\t\t<m_CollectionName text="Animations"/>
\t\t\t\t\t\t<m_ReplaceMergedCollectionElements>false</m_ReplaceMergedCollectionElements>
\t\t\t\t\t\t<Element>
\t\t\t\t\t\t\t<m_Fields>
\t\t\t\t\t\t\t\t<m_Values>
\t\t\t\t\t\t\t\t\t<Element class="AssetObjects..BLPEntryValue">
\t\t\t\t\t\t\t\t\t\t<m_EntryName text="FALLBACK_NEUTRAL_NEKO"/>
\t\t\t\t\t\t\t\t\t\t<m_XLPClass text="LeaderFallback"/>
\t\t\t\t\t\t\t\t\t\t<m_XLPPath text="LeaderFallbacks.xlp"/>
\t\t\t\t\t\t\t\t\t\t<m_BLPPackage text="LeaderFallbacks"/>
\t\t\t\t\t\t\t\t\t\t<m_LibraryName text="LeaderFallback"/>
\t\t\t\t\t\t\t\t\t\t<m_ParamName text="BLP Entry"/>
\t\t\t\t\t\t\t\t\t</Element>
\t\t\t\t\t\t\t\t</m_Values>
\t\t\t\t\t\t\t</m_Fields>
\t\t\t\t\t\t\t<m_ChildCollections/>
\t\t\t\t\t\t\t<m_Name text="DEFAULT"/>
\t\t\t\t\t\t\t<m_AppendMergedParameterCollections>false</m_AppendMergedParameterCollections>
\t\t\t\t\t\t</Element>
\t\t\t\t\t</Element>
\t\t\t\t</m_ChildCollections>
\t\t\t\t<m_Name text="LEADER_NEKO"/>
\t\t\t\t<m_AppendMergedParameterCollections>false</m_AppendMergedParameterCollections>
\t\t\t</Element>
\t\t\t<Element>
\t\t\t\t<m_Fields>
\t\t\t\t\t<m_Values/>
\t\t\t\t</m_Fields>
\t\t\t\t<m_ChildCollections>
\t\t\t\t\t<Element>
\t\t\t\t\t\t<m_CollectionName text="Animations"/>
\t\t\t\t\t\t<m_ReplaceMergedCollectionElements>false</m_ReplaceMergedCollectionElements>
\t\t\t\t\t\t<Element>
\t\t\t\t\t\t\t<m_Fields>
\t\t\t\t\t\t\t\t<m_Values>
\t\t\t\t\t\t\t\t\t<Element class="AssetObjects..BLPEntryValue">
\t\t\t\t\t\t\t\t\t\t<m_EntryName text="FALLBACK_NEUTRAL_STARBILLY"/>
\t\t\t\t\t\t\t\t\t\t<m_XLPClass text="LeaderFallback"/>
\t\t\t\t\t\t\t\t\t\t<m_XLPPath text="LeaderFallbacks.xlp"/>
\t\t\t\t\t\t\t\t\t\t<m_BLPPackage text="LeaderFallbacks"/>
\t\t\t\t\t\t\t\t\t\t<m_LibraryName text="LeaderFallback"/>
\t\t\t\t\t\t\t\t\t\t<m_ParamName text="BLP Entry"/>
\t\t\t\t\t\t\t\t\t</Element>
\t\t\t\t\t\t\t\t</m_Values>
\t\t\t\t\t\t\t</m_Fields>
\t\t\t\t\t\t\t<m_ChildCollections/>
\t\t\t\t\t\t\t<m_Name text="DEFAULT"/>
\t\t\t\t\t\t\t<m_AppendMergedParameterCollections>false</m_AppendMergedParameterCollections>
\t\t\t\t\t\t</Element>
\t\t\t\t\t</Element>
\t\t\t\t</m_ChildCollections>
\t\t\t\t<m_Name text="LEADER_STARBILLY"/>
\t\t\t\t<m_AppendMergedParameterCollections>false</m_AppendMergedParameterCollections>
\t\t\t</Element>
\t\t</Element>
\t</m_RootCollections>
</AssetObjects..ArtDefSet>
""")

# 3b. Units.artdef（特色单位《盗洞客》零建模：仅复用官方 Scout 单人成员，不带 ScoutDog）
w(os.path.join(PROJ, "ArtDefs", "Units.artdef"), """<?xml version="1.0" encoding="UTF-8" ?>
<AssetObjects..ArtDefSet>
\t<m_Version>
\t\t<major>4</major>
\t\t<minor>0</minor>
\t\t<build>762</build>
\t\t<revision>531</revision>
\t</m_Version>
\t<m_TemplateName text="Units"/>
\t<m_RootCollections>
\t\t<Element>
\t\t\t<m_CollectionName text="Units"/>
\t\t\t<m_ReplaceMergedCollectionElements>false</m_ReplaceMergedCollectionElements>
\t\t\t<Element>
\t\t\t\t<m_Fields>
\t\t\t\t\t<m_Values>
\t\t\t\t\t\t<Element class="AssetObjects..ArtDefReferenceValue">
\t\t\t\t\t\t\t<m_ElementName text="Scout"/>
\t\t\t\t\t\t\t<m_RootCollectionName text="UnitFormationTypes"/>
\t\t\t\t\t\t\t<m_ArtDefPath text="Units.artdef"/>
\t\t\t\t\t\t\t<m_CollectionIsLocked>true</m_CollectionIsLocked>
\t\t\t\t\t\t\t<m_TemplateName text=""/>
\t\t\t\t\t\t\t<m_ParamName text="Formation"/>
\t\t\t\t\t\t</Element>
\t\t\t\t\t\t<Element class="AssetObjects..ArtDefReferenceValue">
\t\t\t\t\t\t\t<m_ElementName text=""/>
\t\t\t\t\t\t\t<m_RootCollectionName text="UnitCombat"/>
\t\t\t\t\t\t\t<m_ArtDefPath text="Units.artdef"/>
\t\t\t\t\t\t\t<m_CollectionIsLocked>false</m_CollectionIsLocked>
\t\t\t\t\t\t\t<m_TemplateName text=""/>
\t\t\t\t\t\t\t<m_ParamName text="UnitCombat"/>
\t\t\t\t\t\t</Element>
\t\t\t\t\t\t<Element class="AssetObjects..ArtDefReferenceValue">
\t\t\t\t\t\t\t<m_ElementName text=""/>
\t\t\t\t\t\t\t<m_RootCollectionName text="UnitFormationTypes"/>
\t\t\t\t\t\t\t<m_ArtDefPath text="Units.artdef"/>
\t\t\t\t\t\t\t<m_CollectionIsLocked>true</m_CollectionIsLocked>
\t\t\t\t\t\t\t<m_TemplateName text=""/>
\t\t\t\t\t\t\t<m_ParamName text="EscortFormation"/>
\t\t\t\t\t\t</Element>
\t\t\t\t\t\t<Element class="AssetObjects..ArtDefReferenceValue">
\t\t\t\t\t\t\t<m_ElementName text="UNIT_ANCIENTEMBARK_SINGLE"/>
\t\t\t\t\t\t\t<m_RootCollectionName text="Units"/>
\t\t\t\t\t\t\t<m_ArtDefPath text="Units.artdef"/>
\t\t\t\t\t\t\t<m_CollectionIsLocked>true</m_CollectionIsLocked>
\t\t\t\t\t\t\t<m_TemplateName text="Units"/>
\t\t\t\t\t\t\t<m_ParamName text="EmbarkedUnit"/>
\t\t\t\t\t\t</Element>
\t\t\t\t\t\t<Element class="AssetObjects..BoolValue">
\t\t\t\t\t\t\t<m_bValue>false</m_bValue>
\t\t\t\t\t\t\t<m_ParamName text="DoNotDisplayCharges"/>
\t\t\t\t\t\t</Element>
\t\t\t\t\t\t<Element class="AssetObjects..ArtDefReferenceValue">
\t\t\t\t\t\t\t<m_ElementName text=""/>
\t\t\t\t\t\t\t<m_RootCollectionName text="UnitCulture"/>
\t\t\t\t\t\t\t<m_ArtDefPath text="Cultures.artdef"/>
\t\t\t\t\t\t\t<m_CollectionIsLocked>true</m_CollectionIsLocked>
\t\t\t\t\t\t\t<m_TemplateName text=""/>
\t\t\t\t\t\t\t<m_ParamName text="Culture"/>
\t\t\t\t\t\t</Element>
\t\t\t\t\t\t<Element class="AssetObjects..ArtDefReferenceValue">
\t\t\t\t\t\t\t<m_ElementName text=""/>
\t\t\t\t\t\t\t<m_RootCollectionName text="Era"/>
\t\t\t\t\t\t\t<m_ArtDefPath text="Eras.artdef"/>
\t\t\t\t\t\t\t<m_CollectionIsLocked>true</m_CollectionIsLocked>
\t\t\t\t\t\t\t<m_TemplateName text=""/>
\t\t\t\t\t\t\t<m_ParamName text="Era"/>
\t\t\t\t\t\t</Element>
\t\t\t\t\t\t<Element class="AssetObjects..ArtDefReferenceValue">
\t\t\t\t\t\t\t<m_ElementName text=""/>
\t\t\t\t\t\t\t<m_RootCollectionName text="Units"/>
\t\t\t\t\t\t\t<m_ArtDefPath text="Units.artdef"/>
\t\t\t\t\t\t\t<m_CollectionIsLocked>true</m_CollectionIsLocked>
\t\t\t\t\t\t\t<m_TemplateName text=""/>
\t\t\t\t\t\t\t<m_ParamName text="ProxyUnit"/>
\t\t\t\t\t\t</Element>
\t\t\t\t\t\t<Element class="AssetObjects..BoolValue">
\t\t\t\t\t\t\t<m_bValue>false</m_bValue>
\t\t\t\t\t\t\t<m_ParamName text="PlayDeathOnDestroy"/>
\t\t\t\t\t\t</Element>
\t\t\t\t\t\t<Element class="AssetObjects..IntValue">
\t\t\t\t\t\t\t<m_nValue>0</m_nValue>
\t\t\t\t\t\t\t<m_ParamName text="DisplayLevel"/>
\t\t\t\t\t\t</Element>
\t\t\t\t\t</m_Values>
\t\t\t\t</m_Fields>
\t\t\t\t<m_ChildCollections>
\t\t\t\t\t<Element>
\t\t\t\t\t\t<m_CollectionName text="Members"/>
\t\t\t\t\t\t<m_ReplaceMergedCollectionElements>false</m_ReplaceMergedCollectionElements>
\t\t\t\t\t\t<Element>
\t\t\t\t\t\t\t<m_Fields>
\t\t\t\t\t\t\t\t<m_Values>
\t\t\t\t\t\t\t\t\t<Element class="AssetObjects..FloatValue">
\t\t\t\t\t\t\t\t\t\t<m_fValue>1.000000</m_fValue>
\t\t\t\t\t\t\t\t\t\t<m_ParamName text="Scale"/>
\t\t\t\t\t\t\t\t\t</Element>
\t\t\t\t\t\t\t\t\t<Element class="AssetObjects..IntValue">
\t\t\t\t\t\t\t\t\t\t<m_nValue>1</m_nValue>
\t\t\t\t\t\t\t\t\t\t<m_ParamName text="Count"/>
\t\t\t\t\t\t\t\t\t</Element>
\t\t\t\t\t\t\t\t\t<Element class="AssetObjects..ArtDefReferenceValue">
\t\t\t\t\t\t\t\t\t\t<m_ElementName text="Scout"/>
\t\t\t\t\t\t\t\t\t\t<m_RootCollectionName text="UnitMemberTypes"/>
\t\t\t\t\t\t\t\t\t\t<m_ArtDefPath text="Units.artdef"/>
\t\t\t\t\t\t\t\t\t\t<m_CollectionIsLocked>true</m_CollectionIsLocked>
\t\t\t\t\t\t\t\t\t\t<m_TemplateName text="Units"/>
\t\t\t\t\t\t\t\t\t\t<m_ParamName text="Type"/>
\t\t\t\t\t\t\t\t\t</Element>
\t\t\t\t\t\t\t\t</m_Values>
\t\t\t\t\t\t\t</m_Fields>
\t\t\t\t\t\t\t<m_ChildCollections/>
\t\t\t\t\t\t\t<m_Name text="Members1"/>
\t\t\t\t\t\t\t<m_AppendMergedParameterCollections>false</m_AppendMergedParameterCollections>
\t\t\t\t\t\t</Element>
\t\t\t\t\t</Element>
\t\t\t\t\t<Element>
\t\t\t\t\t\t<m_CollectionName text="Audio"/>
\t\t\t\t\t\t<m_ReplaceMergedCollectionElements>false</m_ReplaceMergedCollectionElements>
\t\t\t\t\t\t<Element>
\t\t\t\t\t\t\t<m_Fields>
\t\t\t\t\t\t\t\t<m_Values>
\t\t\t\t\t\t\t\t\t<Element class="AssetObjects..StringValue">
\t\t\t\t\t\t\t\t\t\t<m_Value text="Scout"/>
\t\t\t\t\t\t\t\t\t\t<m_ParamName text="XrefName"/>
\t\t\t\t\t\t\t\t\t</Element>
\t\t\t\t\t\t\t\t</m_Values>
\t\t\t\t\t\t\t</m_Fields>
\t\t\t\t\t\t\t<m_ChildCollections/>
\t\t\t\t\t\t\t<m_Name text="SCOUT"/>
\t\t\t\t\t\t\t<m_AppendMergedParameterCollections>false</m_AppendMergedParameterCollections>
\t\t\t\t\t\t</Element>
\t\t\t\t\t</Element>
\t\t\t\t\t<Element>
\t\t\t\t\t\t<m_CollectionName text="AttachmentVisibility"/>
\t\t\t\t\t\t<m_ReplaceMergedCollectionElements>false</m_ReplaceMergedCollectionElements>
\t\t\t\t\t</Element>
\t\t\t\t</m_ChildCollections>
\t\t\t\t<m_Name text="UNIT_GH_TUNNELER"/>
\t\t\t\t<m_AppendMergedParameterCollections>false</m_AppendMergedParameterCollections>
\t\t\t</Element>
            <!-- 星徽·比利：复用官方 Horseman 的模型、动画与双人骑兵队形，不新增贴图或模型。 -->
            <Element>
                <m_Fields>
                    <m_Values>
                        <Element class="AssetObjects..ArtDefReferenceValue">
                            <m_ElementName text="Horsemen"/>
                            <m_RootCollectionName text="UnitFormationTypes"/>
                            <m_ArtDefPath text="Units.artdef"/>
                            <m_CollectionIsLocked>false</m_CollectionIsLocked>
                            <m_TemplateName text=""/>
                            <m_ParamName text="Formation"/>
                        </Element>
                        <Element class="AssetObjects..ArtDefReferenceValue">
                            <m_ElementName text="Knight"/>
                            <m_RootCollectionName text="UnitCombat"/>
                            <m_ArtDefPath text="Units.artdef"/>
                            <m_CollectionIsLocked>true</m_CollectionIsLocked>
                            <m_TemplateName text="Units"/>
                            <m_ParamName text="UnitCombat"/>
                        </Element>
                        <Element class="AssetObjects..ArtDefReferenceValue">
                            <m_ElementName text=""/>
                            <m_RootCollectionName text="UnitFormationTypes"/>
                            <m_ArtDefPath text="Units.artdef"/>
                            <m_CollectionIsLocked>true</m_CollectionIsLocked>
                            <m_TemplateName text=""/>
                            <m_ParamName text="EscortFormation"/>
                        </Element>
                        <Element class="AssetObjects..ArtDefReferenceValue">
                            <m_ElementName text="UNIT_ANCIENTEMBARK"/>
                            <m_RootCollectionName text="Units"/>
                            <m_ArtDefPath text="Units.artdef"/>
                            <m_CollectionIsLocked>true</m_CollectionIsLocked>
                            <m_TemplateName text="Units"/>
                            <m_ParamName text="EmbarkedUnit"/>
                        </Element>
                        <Element class="AssetObjects..BoolValue">
                            <m_bValue>false</m_bValue>
                            <m_ParamName text="DoNotDisplayCharges"/>
                        </Element>
                        <Element class="AssetObjects..ArtDefReferenceValue">
                            <m_ElementName text=""/>
                            <m_RootCollectionName text="UnitCulture"/>
                            <m_ArtDefPath text="Cultures.artdef"/>
                            <m_CollectionIsLocked>true</m_CollectionIsLocked>
                            <m_TemplateName text=""/>
                            <m_ParamName text="Culture"/>
                        </Element>
                        <Element class="AssetObjects..ArtDefReferenceValue">
                            <m_ElementName text=""/>
                            <m_RootCollectionName text="Era"/>
                            <m_ArtDefPath text="Eras.artdef"/>
                            <m_CollectionIsLocked>true</m_CollectionIsLocked>
                            <m_TemplateName text=""/>
                            <m_ParamName text="Era"/>
                        </Element>
                        <Element class="AssetObjects..ArtDefReferenceValue">
                            <m_ElementName text=""/>
                            <m_RootCollectionName text="Units"/>
                            <m_ArtDefPath text="Units.artdef"/>
                            <m_CollectionIsLocked>true</m_CollectionIsLocked>
                            <m_TemplateName text=""/>
                            <m_ParamName text="ProxyUnit"/>
                        </Element>
                        <Element class="AssetObjects..BoolValue">
                            <m_bValue>false</m_bValue>
                            <m_ParamName text="PlayDeathOnDestroy"/>
                        </Element>
                        <Element class="AssetObjects..IntValue">
                            <m_nValue>0</m_nValue>
                            <m_ParamName text="DisplayLevel"/>
                        </Element>
                    </m_Values>
                </m_Fields>
                <m_ChildCollections>
                    <Element>
                        <m_CollectionName text="Members"/>
                        <m_ReplaceMergedCollectionElements>false</m_ReplaceMergedCollectionElements>
                        <Element>
                            <m_Fields>
                                <m_Values>
                                    <Element class="AssetObjects..FloatValue">
                                        <m_fValue>1.000000</m_fValue>
                                        <m_ParamName text="Scale"/>
                                    </Element>
                                    <Element class="AssetObjects..IntValue">
                                        <m_nValue>2</m_nValue>
                                        <m_ParamName text="Count"/>
                                    </Element>
                                    <Element class="AssetObjects..ArtDefReferenceValue">
                                        <m_ElementName text="Horseman"/>
                                        <m_RootCollectionName text="UnitMemberTypes"/>
                                        <m_ArtDefPath text="Units.artdef"/>
                                        <m_CollectionIsLocked>false</m_CollectionIsLocked>
                                        <m_TemplateName text=""/>
                                        <m_ParamName text="Type"/>
                                    </Element>
                                </m_Values>
                            </m_Fields>
                            <m_ChildCollections/>
                            <m_Name text="Members1"/>
                            <m_AppendMergedParameterCollections>false</m_AppendMergedParameterCollections>
                        </Element>
                    </Element>
                    <Element>
                        <m_CollectionName text="Audio"/>
                        <m_ReplaceMergedCollectionElements>false</m_ReplaceMergedCollectionElements>
                        <Element>
                            <m_Fields>
                                <m_Values>
                                    <Element class="AssetObjects..StringValue">
                                        <m_Value text=""/>
                                        <m_ParamName text="XrefName"/>
                                    </Element>
                                </m_Values>
                            </m_Fields>
                            <m_ChildCollections/>
                            <m_Name text=""/>
                            <m_AppendMergedParameterCollections>false</m_AppendMergedParameterCollections>
                        </Element>
                        <Element>
                            <m_Fields>
                                <m_Values>
                                    <Element class="AssetObjects..StringValue">
                                        <m_Value text="Horseman"/>
                                        <m_ParamName text="XrefName"/>
                                    </Element>
                                </m_Values>
                            </m_Fields>
                            <m_ChildCollections/>
                            <m_Name text="HORSEMAN"/>
                            <m_AppendMergedParameterCollections>false</m_AppendMergedParameterCollections>
                        </Element>
                    </Element>
                    <Element>
                        <m_CollectionName text="AttachmentVisibility"/>
                        <m_ReplaceMergedCollectionElements>false</m_ReplaceMergedCollectionElements>
                    </Element>
                </m_ChildCollections>
                <m_Name text="UNIT_GH_STARBILLY_HERO"/>
                <m_AppendMergedParameterCollections>false</m_AppendMergedParameterCollections>
            </Element>
\t\t</Element>
\t</m_RootCollections>
</AssetObjects..ArtDefSet>
""")

# 4. Art.xml（直接基于官方 NewLeader 模板）
with zipfile.ZipFile(TEMPLATE_ZIP) as z:
    art_xml = z.read("NewLeader.Art.xml").decode("utf-8")
art_xml = art_xml.replace("$safeprojectname$", "GentleHouseCiv")
art_xml = art_xml.replace("$guid1$", MOD_ID)
art_xml = art_xml.replace("$base-project-name$", "Shared")
art_xml = art_xml.replace("$base-project-guid$", "725760e3-7fc0-4be7-abf1-17bc756d5436")
art_xml = art_xml.replace("<Element text=\"FallbackLeaders.artdef\"/>", "<Element text=\"FallbackLeaders.artdef\"/>")
w(os.path.join(PROJ, "GentleHouseCiv.Art.xml"), art_xml)

# 5. .civ6proj（ModBuddy 工程，方便后续重建）
CRITERIA = ("<ActionCriteria><Criteria id=\"GentleHouseCriteria\">"
            f"<LeaderPlayable>{LEADER_PLAYABLE}</LeaderPlayable>"
            "<RuleSetInUse>RULESET_STANDARD,RULESET_EXPANSION_1,RULESET_EXPANSION_2</RuleSetInUse>"
            "</Criteria></ActionCriteria>")
IN_GAME = ("<InGameActions>"
           "<UpdateDatabase id=\"Gameplay\"><Criteria>GentleHouseCriteria</Criteria>"
           "<File>Data/GentleHouse_Civilizations.xml</File>"
           "<File>Data/GentleHouse_Leaders.xml</File></UpdateDatabase>"
           "<UpdateColors id=\"Colors\"><Criteria>GentleHouseCriteria</Criteria>"
           "<File>Data/GentleHouse_Colors.xml</File></UpdateColors>"
           "<UpdateColors id=\"PlayerColors\"><Criteria>GentleHouseCriteria</Criteria>"
           "<File>Data/GentleHouse_PlayerColors.xml</File>"
           "<File>Data/GentleHouse_PlayerColors_Billy.xml</File>"
           "<File>Data/GentleHouse_PlayerColors_Anby.xml</File>"
           "<File>Data/GentleHouse_PlayerColors_Neko.xml</File>"
           "<File>Data/GentleHouse_PlayerColors_StarBilly.xml</File></UpdateColors>"
           "<UpdateIcons id=\"Icons\"><Criteria>GentleHouseCriteria</Criteria>"
           "<File>Data/GentleHouse_Icons.xml</File></UpdateIcons>"
           "<UpdateText id=\"Text\"><Criteria>GentleHouseCriteria</Criteria>"
           "<File>Text/en_US/GentleHouse_Text.xml</File>"
           "<File>Text/zh_Hans_CN/GentleHouse_Text.xml</File></UpdateText>"
           "<UpdateArt id=\"Art\"><Criteria>GentleHouseCriteria</Criteria>"
           "<File>(Mod Art Dependency File)</File></UpdateArt>"
           "</InGameActions>")
FRONT_END = ("<FrontEndActions>"
             "<UpdateDatabase id=\"Config\"><File>Data/GentleHouse_Config.xml</File></UpdateDatabase>"
             "<UpdateColors id=\"ConfigColors\"><File>Data/GentleHouse_Colors.xml</File></UpdateColors>"
             "<UpdateColors id=\"ConfigPlayerColors\"><File>Data/GentleHouse_PlayerColors.xml</File>"
             "<File>Data/GentleHouse_PlayerColors_Billy.xml</File>"
           "<File>Data/GentleHouse_PlayerColors_Anby.xml</File>"
           "<File>Data/GentleHouse_PlayerColors_Neko.xml</File>"
           "<File>Data/GentleHouse_PlayerColors_StarBilly.xml</File></UpdateColors>"
             "<UpdateIcons id=\"ConfigIcons\"><File>Data/GentleHouse_Icons.xml</File></UpdateIcons>"
             "<UpdateText id=\"ConfigText\"><File>Text/en_US/GentleHouse_Text.xml</File>"
             "<File>Text/zh_Hans_CN/GentleHouse_Text.xml</File></UpdateText>"
             "<UpdateArt id=\"ConfigArt\"><File>(Mod Art Dependency File)</File></UpdateArt>"
             "</FrontEndActions>")
tex_items = "\n".join(
    f'    <None Include="Textures\\{n}.dds" />\n    <None Include="Textures\\{n}.tex" />'
    for n in UI_TEXTURES + FALLBACK_TEX
)
w(os.path.join(PROJ, "GentleHouseCiv.civ6proj"), f"""<?xml version="1.0" encoding="utf-8"?>
<Project ToolsVersion="12.0" DefaultTargets="Default" xmlns="http://schemas.microsoft.com/developer/msbuild/2003">
  <PropertyGroup>
    <Configuration Condition=" '$(Configuration)' == '' ">Default</Configuration>
    <Name>{MOD_NAME}</Name>
    <Guid>{MOD_ID}</Guid>
    <ProjectGuid>{uuid.uuid4()}</ProjectGuid>
    <ModVersion>1</ModVersion>
    <Teaser>Gentle House / Nicole Demara - fan-made civilization shell mod</Teaser>
    <Description>Non-official fan mod. Art rights belong to miHoYo.</Description>
    <AffectsSavedGames>true</AffectsSavedGames>
    <SupportsSinglePlayer>true</SupportsSinglePlayer>
    <SupportsMultiplayer>true</SupportsMultiplayer>
    <SupportsHotSeat>true</SupportsHotSeat>
    <CompatibleVersions>1.2,2.0</CompatibleVersions>
    <InGameActionData><![CDATA[{IN_GAME}]]></InGameActionData>
    <FrontEndActionData><![CDATA[{FRONT_END}]]></FrontEndActionData>
    <ActionCriteriaData><![CDATA[{CRITERIA}]]></ActionCriteriaData>
  </PropertyGroup>
  <PropertyGroup Condition=" '$(Configuration)' == 'Default' ">
    <OutputPath>.</OutputPath>
  </PropertyGroup>
  <ItemGroup>
    <Folder Include="ArtDefs\\"/>
    <Folder Include="Textures\\"/>
    <Folder Include="XLPs\\"/>
    <Content Include="Data/GentleHouse_Config.xml" />
    <Content Include="Data/GentleHouse_Civilizations.xml" />
    <Content Include="Data/GentleHouse_Leaders.xml" />
    <Content Include="Data/GentleHouse_Icons.xml" />
    <Content Include="Data/GentleHouse_Colors.xml" />
    <Content Include="Data/GentleHouse_PlayerColors.xml" />
    <Content Include="Data/GentleHouse_PlayerColors_Billy.xml" />
    <Content Include="Data/GentleHouse_PlayerColors_Anby.xml" />
    <Content Include="Data/GentleHouse_PlayerColors_Neko.xml" />
    <Content Include="Data/GentleHouse_PlayerColors_StarBilly.xml" />
    <Content Include="Text/en_US/GentleHouse_Text.xml" />
    <Content Include="Text/zh_Hans_CN/GentleHouse_Text.xml" />
    <None Include="ArtDefs/FallbackLeaders.artdef" />
    <None Include="XLPs/LeaderFallbacks.xlp" />
    <None Include="XLPs/UILeaders.xlp" />
    <None Include="GentleHouseCiv.Art.xml" />
{tex_items}
  </ItemGroup>
  <Import Project="$(MSBuildLocalExtensionPath)Civ6.targets"/>
</Project>
""")

# 6. Config.xml（前端选人界面）
def player_row(domain):
    dom = "" if domain is None else f' Domain="{domain}"'
    return f"""\t\t<Row{dom}
\t\t\tCivilizationType="{CIV}" LeaderType="{LEADER}"
\t\t\tCivilizationName="LOC_CIVILIZATION_GENTLE_HOUSE_NAME"
\t\t\tCivilizationIcon="ICON_CIVILIZATION_GENTLE_HOUSE"
\t\t\tLeaderName="LOC_LEADER_NICOLE_NAME"
\t\t\tLeaderIcon="ICON_LEADER_NICOLE"
\t\t\tCivilizationAbilityName="LOC_TRAIT_CIVILIZATION_GENTLE_HOUSE_NAME"
\t\t\tCivilizationAbilityDescription="LOC_TRAIT_CIVILIZATION_GENTLE_HOUSE_DESCRIPTION"
\t\t\tCivilizationAbilityIcon="ICON_CIVILIZATION_GENTLE_HOUSE"
\t\t\tLeaderAbilityName="LOC_TRAIT_LEADER_NICOLE_NAME"
\t\t\tLeaderAbilityDescription="LOC_TRAIT_LEADER_NICOLE_DESCRIPTION"
\t\t\tLeaderAbilityIcon="ICON_LEADER_NICOLE"
\t\t\tPortrait="LEADER_NICOLE_PORTRAIT_FRONTEND"
\t\t\tPortraitBackground="LEADER_NICOLE_BACKGROUND"/>"""


def billy_player_row(domain):
    dom = "" if domain is None else f' Domain="{domain}"'
    return f"""\t\t<Row{dom}
\t\t\tCivilizationType="{CIV}" LeaderType="LEADER_BILLY"
\t\t\tCivilizationName="LOC_CIVILIZATION_GENTLE_HOUSE_NAME"
\t\t\tCivilizationIcon="ICON_CIVILIZATION_GENTLE_HOUSE"
\t\t\tLeaderName="LOC_LEADER_BILLY_NAME"
\t\t\tLeaderIcon="ICON_LEADER_BILLY"
\t\t\tCivilizationAbilityName="LOC_TRAIT_CIVILIZATION_GENTLE_HOUSE_NAME"
\t\t\tCivilizationAbilityDescription="LOC_TRAIT_CIVILIZATION_GENTLE_HOUSE_DESCRIPTION"
\t\t\tCivilizationAbilityIcon="ICON_CIVILIZATION_GENTLE_HOUSE"
\t\t\tLeaderAbilityName="LOC_TRAIT_LEADER_BILLY_NAME"
\t\t\tLeaderAbilityDescription="LOC_TRAIT_LEADER_BILLY_DESCRIPTION"
\t\t\tLeaderAbilityIcon="ICON_LEADER_BILLY"
\t\t\tPortrait="LEADER_BILLY_PORTRAIT_FRONTEND"
\t\t\tPortraitBackground="LEADER_BILLY_BACKGROUND"/>"""


def anby_player_row(domain):
    """安比·德玛拉：仅填充美术引用，文本键与领袖能力待后续填充。"""
    dom = "" if domain is None else f' Domain="{domain}"'
    return f"""\t\t<Row{dom}
\t\t\tCivilizationType="{CIV}" LeaderType="LEADER_ANBY"
\t\t\tCivilizationName="LOC_CIVILIZATION_GENTLE_HOUSE_NAME"
\t\t\tCivilizationIcon="ICON_CIVILIZATION_GENTLE_HOUSE"
\t\t\tLeaderName="LOC_LEADER_ANBY_NAME"
\t\t\tLeaderIcon="ICON_LEADER_ANBY"
\t\t\tCivilizationAbilityName="LOC_TRAIT_CIVILIZATION_GENTLE_HOUSE_NAME"
\t\t\tCivilizationAbilityDescription="LOC_TRAIT_CIVILIZATION_GENTLE_HOUSE_DESCRIPTION"
\t\t\tCivilizationAbilityIcon="ICON_CIVILIZATION_GENTLE_HOUSE"
\t\t\tLeaderAbilityName="LOC_TRAIT_LEADER_ANBY_NAME"
\t\t\tLeaderAbilityDescription="LOC_TRAIT_LEADER_ANBY_DESCRIPTION"
\t\t\tLeaderAbilityIcon="ICON_LEADER_ANBY"
\t\t\tPortrait="LEADER_ANBY_PORTRAIT_FRONTEND"
\t\t\tPortraitBackground="LEADER_ANBY_BACKGROUND"/>"""


def neko_player_row(domain):
    """猫宫·又奈：仅填充美术引用，文本键与领袖能力待后续填充。"""
    dom = "" if domain is None else f' Domain="{domain}"'
    return f"""\t\t<Row{dom}
\t\t\tCivilizationType="{CIV}" LeaderType="LEADER_NEKO"
\t\t\tCivilizationName="LOC_CIVILIZATION_GENTLE_HOUSE_NAME"
\t\t\tCivilizationIcon="ICON_CIVILIZATION_GENTLE_HOUSE"
\t\t\tLeaderName="LOC_LEADER_NEKO_NAME"
\t\t\tLeaderIcon="ICON_LEADER_NEKO"
\t\t\tCivilizationAbilityName="LOC_TRAIT_CIVILIZATION_GENTLE_HOUSE_NAME"
\t\t\tCivilizationAbilityDescription="LOC_TRAIT_CIVILIZATION_GENTLE_HOUSE_DESCRIPTION"
\t\t\tCivilizationAbilityIcon="ICON_CIVILIZATION_GENTLE_HOUSE"
\t\t\tLeaderAbilityName="LOC_TRAIT_LEADER_NEKO_NAME"
\t\t\tLeaderAbilityDescription="LOC_TRAIT_LEADER_NEKO_DESCRIPTION"
\t\t\tLeaderAbilityIcon="ICON_LEADER_NEKO"
\t\t\tPortrait="LEADER_NEKO_PORTRAIT_FRONTEND"
\t\t\tPortraitBackground="LEADER_NEKO_BACKGROUND"/>"""


def starbilly_player_row(domain):
    """星徽·比利·奇德：独立第五领袖；新美术、新配色与《骑士飞踢》文本。"""
    dom = "" if domain is None else f' Domain="{domain}"'
    return f"""\t\t<Row{dom}
\t\t\tCivilizationType="{CIV}" LeaderType="LEADER_STARBILLY"
\t\t\tCivilizationName="LOC_CIVILIZATION_GENTLE_HOUSE_NAME"
\t\t\tCivilizationIcon="ICON_CIVILIZATION_GENTLE_HOUSE"
\t\t\tLeaderName="LOC_LEADER_STARBILLY_NAME"
\t\t\tLeaderIcon="ICON_LEADER_STARBILLY"
\t\t\tCivilizationAbilityName="LOC_TRAIT_CIVILIZATION_GENTLE_HOUSE_NAME"
\t\t\tCivilizationAbilityDescription="LOC_TRAIT_CIVILIZATION_GENTLE_HOUSE_DESCRIPTION"
\t\t\tCivilizationAbilityIcon="ICON_CIVILIZATION_GENTLE_HOUSE"
\t\t\tLeaderAbilityName="LOC_TRAIT_LEADER_STARBILLY_NAME"
\t\t\tLeaderAbilityDescription="LOC_TRAIT_LEADER_STARBILLY_DESCRIPTION"
\t\t\tLeaderAbilityIcon="ICON_LEADER_STARBILLY"
\t\t\tPortrait="LEADER_STARBILLY_PORTRAIT_FRONTEND"
\t\t\tPortraitBackground="LEADER_STARBILLY_BACKGROUND"/>"""


def player_item_row(domain, item_type, icon, sort_index, leader=None):
    dom = "" if domain is None else f' Domain="{domain}"'
    ldr = leader or LEADER
    return f"""\t\t<Row{dom}
\t\t\tCivilizationType="{CIV}" LeaderType="{ldr}"
\t\t\tType="{item_type}" Icon="{icon}"
\t\t\tName="LOC_{item_type}_NAME"
\t\t\tDescription="LOC_{item_type}_DESCRIPTION" SortIndex="{sort_index}"/>"""


def player_items(domain):
    return "\n".join([
        player_item_row(domain, "UNIT_GH_TUNNELER", "ICON_UNIT_GH_TUNNELER", 10),
        player_item_row(domain, "BUILDING_GH_OFFICE", "ICON_BUILDING_GH_OFFICE", 20),
        player_item_row(domain, "UNIT_GH_TUNNELER", "ICON_UNIT_GH_TUNNELER", 10, leader="LEADER_BILLY"),
        player_item_row(domain, "BUILDING_GH_OFFICE", "ICON_BUILDING_GH_OFFICE", 20, leader="LEADER_BILLY"),
        player_item_row(domain, "UNIT_GH_TUNNELER", "ICON_UNIT_GH_TUNNELER", 10, leader="LEADER_ANBY"),
        player_item_row(domain, "BUILDING_GH_OFFICE", "ICON_BUILDING_GH_OFFICE", 20, leader="LEADER_ANBY"),
        player_item_row(domain, "UNIT_GH_TUNNELER", "ICON_UNIT_GH_TUNNELER", 10, leader="LEADER_NEKO"),
        player_item_row(domain, "BUILDING_GH_OFFICE", "ICON_BUILDING_GH_OFFICE", 20, leader="LEADER_NEKO"),
        player_item_row(domain, "UNIT_GH_TUNNELER", "ICON_UNIT_GH_TUNNELER", 10, leader="LEADER_STARBILLY"),
        player_item_row(domain, "UNIT_GH_STARBILLY_HERO", "ICON_UNIT_GH_STARBILLY_HERO", 20, leader="LEADER_STARBILLY"),
        player_item_row(domain, "BUILDING_GH_OFFICE", "ICON_BUILDING_GH_OFFICE", 30, leader="LEADER_STARBILLY"),
    ])


w(os.path.join(PROJ, "Data", "GentleHouse_Config.xml"), f"""<?xml version="1.0" encoding="utf-8"?>
<GameInfo>
\t<Players>
{player_row(None)}
{billy_player_row(None)}
{anby_player_row(None)}
{neko_player_row(None)}
{starbilly_player_row(None)}
{player_row("Players:Expansion1_Players")}
{billy_player_row("Players:Expansion1_Players")}
{anby_player_row("Players:Expansion1_Players")}
{neko_player_row("Players:Expansion1_Players")}
{starbilly_player_row("Players:Expansion1_Players")}
{player_row("Players:Expansion2_Players")}
{billy_player_row("Players:Expansion2_Players")}
{anby_player_row("Players:Expansion2_Players")}
{neko_player_row("Players:Expansion2_Players")}
{starbilly_player_row("Players:Expansion2_Players")}
\t</Players>
\t<PlayerItems>
{player_items(None)}
{player_items("Players:Expansion1_Players")}
{player_items("Players:Expansion2_Players")}
\t</PlayerItems>
</GameInfo>
""")

# 7. Civilizations.xml
CITY_NAMES = [
    "LOC_CITY_NAME_GH_SIXTH_STREET", "LOC_CITY_NAME_GH_LUMEN", "LOC_CITY_NAME_GH_BRANT_STREET",
    "LOC_CITY_NAME_GH_SCOOP_VALLEY", "LOC_CITY_NAME_GH_BLACK_GULL", "LOC_CITY_NAME_GH_REVERB_ARENA",
    "LOC_CITY_NAME_GH_BALLET_TWINS", "LOC_CITY_NAME_GH_WATERFALL_STREET", "LOC_CITY_NAME_GH_PORT_ELPIS",
    "LOC_CITY_NAME_GH_HARUMASAN", "LOC_CITY_NAME_GH_CITY_HALL", "LOC_CITY_NAME_GH_HOLLOW_OUTER",
]
CITIZENS = [
    ("LOC_CITIZEN_GH_1", "0"), ("LOC_CITIZEN_GH_2", "0"), ("LOC_CITIZEN_GH_3", "0"),
    ("LOC_CITIZEN_GH_4", "0"), ("LOC_CITIZEN_GH_5", "0"), ("LOC_CITIZEN_GH_6", "0"),
    ("LOC_CITIZEN_GH_7", "1"), ("LOC_CITIZEN_GH_8", "1"), ("LOC_CITIZEN_GH_9", "1"),
    ("LOC_CITIZEN_GH_10", "1"), ("LOC_CITIZEN_GH_11", "1"), ("LOC_CITIZEN_GH_12", "1"),
]
w(os.path.join(PROJ, "Data", "GentleHouse_Civilizations.xml"), f"""<?xml version="1.0" encoding="utf-8"?>
<GameInfo>
\t<Types>
\t\t<Row Type="{CIV}" Kind="KIND_CIVILIZATION"/>
\t\t<Row Type="{CIV_TRAIT}" Kind="KIND_TRAIT"/>
\t</Types>
\t<Civilizations>
\t\t<Row CivilizationType="{CIV}"
\t\t\tName="LOC_CIVILIZATION_GENTLE_HOUSE_NAME"
\t\t\tDescription="LOC_CIVILIZATION_GENTLE_HOUSE_DESCRIPTION"
\t\t\tAdjective="LOC_CIVILIZATION_GENTLE_HOUSE_ADJECTIVE"
\t\t\tStartingCivilizationLevelType="CIVILIZATION_LEVEL_FULL_CIV"
\t\t\tRandomCityNameDepth="10"
\t\t\tEthnicity="ETHNICITY_ASIAN"/>
\t</Civilizations>
\t<CivilizationLeaders>
\t\t<Row CivilizationType="{CIV}" LeaderType="{LEADER}" CapitalName="{CITY_NAMES[0]}"/>
\t\t<Row CivilizationType="{CIV}" LeaderType="LEADER_BILLY" CapitalName="{CITY_NAMES[0]}"/>
\t\t<Row CivilizationType="{CIV}" LeaderType="LEADER_ANBY" CapitalName="{CITY_NAMES[0]}"/>
\t\t<Row CivilizationType="{CIV}" LeaderType="LEADER_NEKO" CapitalName="{CITY_NAMES[0]}"/>
\t\t<Row CivilizationType="{CIV}" LeaderType="LEADER_STARBILLY" CapitalName="{CITY_NAMES[0]}"/>
\t</CivilizationLeaders>
\t<CivilizationTraits>
\t\t<Row CivilizationType="{CIV}" TraitType="{CIV_TRAIT}"/>
\t</CivilizationTraits>
\t<Traits>
\t\t<Row TraitType="{CIV_TRAIT}" Name="LOC_TRAIT_CIVILIZATION_GENTLE_HOUSE_NAME" Description="LOC_TRAIT_CIVILIZATION_GENTLE_HOUSE_DESCRIPTION"/>
\t</Traits>
\t<CityNames>
{"".join(f'\t\t<Row CivilizationType="{CIV}" CityName="{n}"/>\n' for n in CITY_NAMES)}
\t</CityNames>
\t<CivilizationCitizenNames>
{"".join(f'\t\t<Row CivilizationType="{CIV}" CitizenName="{n}" Female="{f}"/>\n' for n, f in CITIZENS)}
\t</CivilizationCitizenNames>
\t<CivilizationInfo>
\t\t<Row CivilizationType="{CIV}" Header="LOC_CIVINFO_GH_ORIGIN" Caption="LOC_CIVINFO_GH_ORIGIN_CAPTION" SortIndex="10"/>
\t</CivilizationInfo>
\t<LoadingInfo>
\t\t<Row LeaderType="{LEADER}" ForegroundImage="LEADER_NICOLE_NEUTRAL_EMPTY" BackgroundImage="LEADER_NICOLE_BACKGROUND_LOAD" LeaderText="LOADING_INFO_LEADER_NICOLE" PlayDawnOfManAudio="0"/>
\t\t<Row LeaderType="LEADER_BILLY" ForegroundImage="LEADER_BILLY_NEUTRAL_EMPTY" BackgroundImage="LEADER_BILLY_BACKGROUND_LOAD" LeaderText="LOADING_INFO_LEADER_BILLY" PlayDawnOfManAudio="0"/>
\t\t<Row LeaderType="LEADER_ANBY" ForegroundImage="LEADER_ANBY_NEUTRAL_EMPTY" BackgroundImage="LEADER_ANBY_BACKGROUND_LOAD" LeaderText="LOADING_INFO_LEADER_ANBY" PlayDawnOfManAudio="0"/>
\t\t<Row LeaderType="LEADER_NEKO" ForegroundImage="LEADER_NEKO_NEUTRAL_EMPTY" BackgroundImage="LEADER_NEKO_BACKGROUND_LOAD" LeaderText="LOADING_INFO_LEADER_NEKO" PlayDawnOfManAudio="0"/>
\t\t<Row LeaderType="LEADER_STARBILLY" ForegroundImage="LEADER_STARBILLY_NEUTRAL_EMPTY" BackgroundImage="LEADER_STARBILLY_BACKGROUND_LOAD" LeaderText="LOC_LOADING_INFO_LEADER_STARBILLY" PlayDawnOfManAudio="0"/>
\t</LoadingInfo>
\t<DiplomacyInfo>
\t\t<Row Type="{LEADER}" BackgroundImage="LEADER_NICOLE_BACKGROUND"/>
\t\t<Row Type="LEADER_BILLY" BackgroundImage="LEADER_BILLY_BACKGROUND"/>
\t\t<Row Type="LEADER_ANBY" BackgroundImage="LEADER_ANBY_BACKGROUND"/>
\t\t<Row Type="LEADER_NEKO" BackgroundImage="LEADER_NEKO_BACKGROUND"/>
\t\t<Row Type="LEADER_STARBILLY" BackgroundImage="LEADER_STARBILLY_BACKGROUND"/>
\t</DiplomacyInfo>
</GameInfo>
""")

# 8. Leaders.xml
w(os.path.join(PROJ, "Data", "GentleHouse_Leaders.xml"), f"""<?xml version="1.0" encoding="utf-8"?>
<GameInfo>
\t<Types>
\t\t<Row Type="{LEADER}" Kind="KIND_LEADER"/>
\t\t<Row Type="{LEADER_TRAIT}" Kind="KIND_TRAIT"/>
\t\t<Row Type="LEADER_BILLY" Kind="KIND_LEADER"/>
\t\t<Row Type="TRAIT_LEADER_BILLY" Kind="KIND_TRAIT"/>
\t\t<Row Type="LEADER_ANBY" Kind="KIND_LEADER"/>
\t\t<Row Type="TRAIT_LEADER_ANBY" Kind="KIND_TRAIT"/>
\t\t<Row Type="LEADER_NEKO" Kind="KIND_LEADER"/>
\t\t<Row Type="TRAIT_LEADER_NEKO" Kind="KIND_TRAIT"/>
\t\t<Row Type="LEADER_STARBILLY" Kind="KIND_LEADER"/>
\t\t<Row Type="TRAIT_LEADER_STARBILLY" Kind="KIND_TRAIT"/>
\t\t<Row Type="{STARBILLY_UNIT_TRAIT}" Kind="KIND_TRAIT"/>
\t</Types>
\t<Leaders>
\t\t<Row LeaderType="{LEADER}" Name="LOC_LEADER_NICOLE_NAME" InheritFrom="LEADER_DEFAULT" Sex="Female" SceneLayers="4"/>
\t\t<Row LeaderType="LEADER_BILLY" Name="LOC_LEADER_BILLY_NAME" InheritFrom="LEADER_DEFAULT" Sex="Male" SceneLayers="4"/>
\t\t<Row LeaderType="LEADER_ANBY" Name="LOC_LEADER_ANBY_NAME" InheritFrom="LEADER_DEFAULT" Sex="Female" SceneLayers="4"/>
\t\t<Row LeaderType="LEADER_NEKO" Name="LOC_LEADER_NEKO_NAME" InheritFrom="LEADER_DEFAULT" Sex="Female" SceneLayers="4"/>
\t\t<Row LeaderType="LEADER_STARBILLY" Name="LOC_LEADER_STARBILLY_NAME" InheritFrom="LEADER_DEFAULT" Sex="Male" SceneLayers="4"/>
\t</Leaders>
\t<LeaderQuotes>
\t\t<Row LeaderType="{LEADER}" Quote="LOC_LEADER_NICOLE_QUOTE"/>
\t\t<Row LeaderType="LEADER_BILLY" Quote="LOC_LEADER_BILLY_QUOTE"/>
\t\t<Row LeaderType="LEADER_ANBY" Quote="LOC_PEDIA_LEADERS_PAGE_LEADER_ANBY_QUOTE"/>
\t\t<Row LeaderType="LEADER_STARBILLY" Quote="LOC_PEDIA_LEADERS_PAGE_LEADER_STARBILLY_QUOTE"/>
\t</LeaderQuotes>
\t<LeaderTraits>
\t\t<Row LeaderType="{LEADER}" TraitType="{LEADER_TRAIT}"/>
\t\t<Row LeaderType="LEADER_BILLY" TraitType="TRAIT_LEADER_BILLY"/>
\t\t<Row LeaderType="LEADER_ANBY" TraitType="TRAIT_LEADER_ANBY"/>
\t\t<Row LeaderType="LEADER_NEKO" TraitType="TRAIT_LEADER_NEKO"/>
\t\t<Row LeaderType="LEADER_STARBILLY" TraitType="TRAIT_LEADER_STARBILLY"/>
\t\t<Row LeaderType="LEADER_STARBILLY" TraitType="{STARBILLY_UNIT_TRAIT}"/>
\t</LeaderTraits>
\t<Traits>
\t\t<Row TraitType="{LEADER_TRAIT}" Name="LOC_TRAIT_LEADER_NICOLE_NAME" Description="LOC_TRAIT_LEADER_NICOLE_DESCRIPTION"/>
\t\t<Row TraitType="TRAIT_LEADER_BILLY" Name="LOC_TRAIT_LEADER_BILLY_NAME" Description="LOC_TRAIT_LEADER_BILLY_DESCRIPTION"/>
\t\t<Row TraitType="TRAIT_LEADER_ANBY" Name="LOC_TRAIT_LEADER_ANBY_NAME" Description="LOC_TRAIT_LEADER_ANBY_DESCRIPTION"/>
\t\t<Row TraitType="TRAIT_LEADER_NEKO" Name="LOC_TRAIT_LEADER_NEKO_NAME" Description="LOC_TRAIT_LEADER_NEKO_DESCRIPTION"/>
\t\t<Row TraitType="TRAIT_LEADER_STARBILLY" Name="LOC_TRAIT_LEADER_STARBILLY_NAME" Description="LOC_TRAIT_LEADER_STARBILLY_DESCRIPTION"/>
\t\t<Row TraitType="{STARBILLY_UNIT_TRAIT}" Name="LOC_UNIT_GH_STARBILLY_HERO_NAME"/>
\t</Traits>
</GameInfo>
""")

# 9. Icons.xml
atlas_rows = []
for s in CIV_SIZES:
    atlas_rows.append(f'\t\t<Row Name="ICON_ATLAS_GENTLE_HOUSE_CIV" IconSize="{s}" IconsPerRow="1" IconsPerColumn="1" Filename="ICON_CIVILIZATION_GENTLE_HOUSE{s}"/>')
for s in BUILDING_SIZES:
    atlas_rows.append(f'\t\t<Row Name="ICON_ATLAS_GH_OFFICE" IconSize="{s}" IconsPerRow="1" IconsPerColumn="1" Filename="ICON_BUILDING_GH_OFFICE{s}"/>')
for s in UNIT_SIZES:
    atlas_rows.append(f'\t\t<Row Name="ICON_ATLAS_GH_TUNNELER" IconSize="{s}" IconsPerRow="1" IconsPerColumn="1" Filename="ICON_UNIT_GH_TUNNELER{s}"/>')
for s in UNIT_SIZES:
    atlas_rows.append(f'\t\t<Row Name="ICON_ATLAS_GH_STARBILLY_HERO" IconSize="{s}" IconsPerRow="1" IconsPerColumn="1" Filename="ICON_UNIT_GH_STARBILLY_HERO{s}"/>')
for s in LEADER_SIZES:
    atlas_rows.append(f'\t\t<Row Name="ICON_ATLAS_GENTLE_HOUSE_LEADER" IconSize="{s}" IconsPerRow="1" IconsPerColumn="1" Filename="ICON_LEADER_NICOLE{s}"/>')
for s in LEADER_SIZES:
    atlas_rows.append(f'\t\t<Row Name="ICON_ATLAS_GENTLE_HOUSE_LEADER_BILLY" IconSize="{s}" IconsPerRow="1" IconsPerColumn="1" Filename="ICON_LEADER_BILLY{s}"/>')
for s in LEADER_SIZES:
    atlas_rows.append(f'\t\t<Row Name="ICON_ATLAS_GENTLE_HOUSE_LEADER_ANBY" IconSize="{s}" IconsPerRow="1" IconsPerColumn="1" Filename="ICON_LEADER_ANBY{s}"/>')
for s in LEADER_SIZES:
    atlas_rows.append(f'\t\t<Row Name="ICON_ATLAS_GENTLE_HOUSE_LEADER_NEKO" IconSize="{s}" IconsPerRow="1" IconsPerColumn="1" Filename="ICON_LEADER_NEKO{s}"/>')
for s in LEADER_SIZES:
    atlas_rows.append(f'\t\t<Row Name="ICON_ATLAS_GENTLE_HOUSE_LEADER_STARBILLY" IconSize="{s}" IconsPerRow="1" IconsPerColumn="1" Filename="ICON_LEADER_STARBILLY{s}"/>')
w(os.path.join(PROJ, "Data", "GentleHouse_Icons.xml"), f"""<?xml version="1.0" encoding="utf-8"?>
<GameInfo>
\t<IconTextureAtlases>
{"".join(a + chr(10) for a in atlas_rows)}
\t</IconTextureAtlases>
\t<IconDefinitions>
\t\t<Row Name="ICON_CIVILIZATION_GENTLE_HOUSE" Atlas="ICON_ATLAS_GENTLE_HOUSE_CIV" Index="0"/>
\t\t<Row Name="ICON_LEADER_NICOLE" Atlas="ICON_ATLAS_GENTLE_HOUSE_LEADER" Index="0"/>
\t\t<Row Name="ICON_LEADER_BILLY" Atlas="ICON_ATLAS_GENTLE_HOUSE_LEADER_BILLY" Index="0"/>
\t\t<Row Name="ICON_LEADER_ANBY" Atlas="ICON_ATLAS_GENTLE_HOUSE_LEADER_ANBY" Index="0"/>
\t\t<Row Name="ICON_LEADER_NEKO" Atlas="ICON_ATLAS_GENTLE_HOUSE_LEADER_NEKO" Index="0"/>
\t\t<Row Name="ICON_LEADER_STARBILLY" Atlas="ICON_ATLAS_GENTLE_HOUSE_LEADER_STARBILLY" Index="0"/>
\t\t<Row Name="ICON_BUILDING_GH_OFFICE" Atlas="ICON_ATLAS_GH_OFFICE" Index="0"/>
\t\t<Row Name="ICON_UNIT_GH_TUNNELER" Atlas="ICON_ATLAS_GH_TUNNELER" Index="0"/>
\t\t<Row Name="ICON_UNIT_GH_STARBILLY_HERO" Atlas="ICON_ATLAS_GH_STARBILLY_HERO" Index="0"/>
\t\t<Row Name="ICON_UNIT_GH_STARBILLY_HERO_FOW" Atlas="ICON_ATLAS_GH_STARBILLY_HERO" Index="0"/>
\t\t<Row Name="ICON_UNIT_GH_STARBILLY_HERO_PORTRAIT" Atlas="ICON_ATLAS_GENTLE_HOUSE_LEADER_STARBILLY" Index="0"/>
\t\t<Row Name="ICON_UNIT_GH_STARBILLY_HERO_WHITE" Atlas="ICON_ATLAS_GH_STARBILLY_HERO" Index="0"/>
\t\t<Row Name="ICON_UNIT_GH_STARBILLY_HERO_BLACK" Atlas="ICON_ATLAS_GH_STARBILLY_HERO" Index="0"/>
\t</IconDefinitions>
</GameInfo>
""")

# 10. Colors.xml + PlayerColors.xml（粉配黑）
w(os.path.join(PROJ, "Data", "GentleHouse_Colors.xml"), """<?xml version="1.0" encoding="utf-8"?>
<GameInfo>
\t<Colors>
\t\t<Row><Type>COLOR_GH_PINK</Type><Color>255,124,164,255</Color></Row>
\t\t<Row><Type>COLOR_GH_PINK_LT</Type><Color>255,168,196,255</Color></Row>
\t\t<Row><Type>COLOR_GH_PINK_DK</Type><Color>198,72,116,255</Color></Row>
\t\t<Row><Type>COLOR_GH_BLACK</Type><Color>26,22,26,255</Color></Row>
\t\t<Row><Type>COLOR_GH_CHARCOAL</Type><Color>52,44,50,255</Color></Row>
\t\t<Row><Type>COLOR_GH_RED</Type><Color>214,40,40,255</Color></Row>
\t\t<Row><Type>COLOR_GH_RED_LT</Type><Color>236,92,84,255</Color></Row>
\t\t<Row><Type>COLOR_GH_RED_DK</Type><Color>150,22,28,255</Color></Row>
\t\t<Row><Type>COLOR_GH_SCARLET</Type><Color>224,66,41,255</Color></Row>
\t\t<Row><Type>COLOR_GH_SCARLET_LT</Type><Color>247,124,91,255</Color></Row>
\t\t<Row><Type>COLOR_GH_SCARLET_DK</Type><Color>156,39,30,255</Color></Row>
\t\t<Row><Type>COLOR_GH_GREEN</Type><Color>180,215,30,255</Color></Row>
\t\t<Row><Type>COLOR_GH_GREEN_LT</Type><Color>216,242,21,255</Color></Row>
\t\t<Row><Type>COLOR_GH_GREEN_DK</Type><Color>43,103,33,255</Color></Row>
\t\t<Row><Type>COLOR_GH_GRAY</Type><Color>128,132,140,255</Color></Row>
\t\t<Row><Type>COLOR_GH_GRAY_LT</Type><Color>188,192,198,255</Color></Row>
\t\t<Row><Type>COLOR_GH_GRAY_DK</Type><Color>64,68,76,255</Color></Row>
\t</Colors>
</GameInfo>
""")
w(os.path.join(PROJ, "Data", "GentleHouse_PlayerColors.xml"), f"""<?xml version="1.0" encoding="utf-8"?>
<GameInfo>
\t<PlayerColors>
\t\t<Row>
\t\t\t<Type>{LEADER}</Type>
\t\t\t<Usage>Unique</Usage>
\t\t\t<PrimaryColor>COLOR_GH_PINK</PrimaryColor>
\t\t\t<SecondaryColor>COLOR_GH_BLACK</SecondaryColor>
\t\t\t<Alt1PrimaryColor>COLOR_GH_BLACK</Alt1PrimaryColor>
\t\t\t<Alt1SecondaryColor>COLOR_GH_PINK</Alt1SecondaryColor>
\t\t\t<Alt2PrimaryColor>COLOR_GH_PINK_LT</Alt2PrimaryColor>
\t\t\t<Alt2SecondaryColor>COLOR_GH_CHARCOAL</Alt2SecondaryColor>
\t\t\t<Alt3PrimaryColor>COLOR_GH_PINK_DK</Alt3PrimaryColor>
\t\t\t<Alt3SecondaryColor>COLOR_GH_BLACK</Alt3SecondaryColor>
\t\t</Row>
\t</PlayerColors>
</GameInfo>
""")

# 10b. 比利·奇德：红黑配色（独立 PlayerColors 行，主色红、副色黑）
w(os.path.join(PROJ, "Data", "GentleHouse_PlayerColors_Billy.xml"), f"""<?xml version="1.0" encoding="utf-8"?>
<GameInfo>
\t<PlayerColors>
\t\t<Row>
\t\t\t<Type>LEADER_BILLY</Type>
\t\t\t<Usage>Unique</Usage>
\t\t\t<PrimaryColor>COLOR_GH_RED</PrimaryColor>
\t\t\t<SecondaryColor>COLOR_GH_BLACK</SecondaryColor>
\t\t\t<Alt1PrimaryColor>COLOR_GH_BLACK</Alt1PrimaryColor>
\t\t\t<Alt1SecondaryColor>COLOR_GH_RED</Alt1SecondaryColor>
\t\t\t<Alt2PrimaryColor>COLOR_GH_RED_LT</Alt2PrimaryColor>
\t\t\t<Alt2SecondaryColor>COLOR_GH_CHARCOAL</Alt2SecondaryColor>
\t\t\t<Alt3PrimaryColor>COLOR_GH_RED_DK</Alt3PrimaryColor>
\t\t\t<Alt3SecondaryColor>COLOR_GH_BLACK</Alt3SecondaryColor>
\t\t</Row>
\t</PlayerColors>
</GameInfo>
""")

# 10c. 安比·德玛拉：青柠绿黑配色（独立 PlayerColors 行，主色绿、副色黑）
w(os.path.join(PROJ, "Data", "GentleHouse_PlayerColors_Anby.xml"), f"""<?xml version="1.0" encoding="utf-8"?>
<GameInfo>
\t<PlayerColors>
\t\t<Row>
\t\t\t<Type>LEADER_ANBY</Type>
\t\t\t<Usage>Unique</Usage>
\t\t\t<PrimaryColor>COLOR_GH_GREEN</PrimaryColor>
\t\t\t<SecondaryColor>COLOR_GH_BLACK</SecondaryColor>
\t\t\t<Alt1PrimaryColor>COLOR_GH_BLACK</Alt1PrimaryColor>
\t\t\t<Alt1SecondaryColor>COLOR_GH_GREEN</Alt1SecondaryColor>
\t\t\t<Alt2PrimaryColor>COLOR_GH_GREEN_LT</Alt2PrimaryColor>
\t\t\t<Alt2SecondaryColor>COLOR_GH_CHARCOAL</Alt2SecondaryColor>
\t\t\t<Alt3PrimaryColor>COLOR_GH_GREEN_DK</Alt3PrimaryColor>
\t\t\t<Alt3SecondaryColor>COLOR_GH_BLACK</Alt3SecondaryColor>
\t\t</Row>
\t</PlayerColors>
</GameInfo>
""")

# 10d. 猫宫·又奈：红灰配色（独立 PlayerColors 行，主色红、副色灰）
w(os.path.join(PROJ, "Data", "GentleHouse_PlayerColors_Neko.xml"), f"""<?xml version="1.0" encoding="utf-8"?>
<GameInfo>
\t<PlayerColors>
\t\t<Row>
\t\t\t<Type>LEADER_NEKO</Type>
\t\t\t<Usage>Unique</Usage>
\t\t\t<PrimaryColor>COLOR_GH_RED</PrimaryColor>
\t\t\t<SecondaryColor>COLOR_GH_GRAY</SecondaryColor>
\t\t\t<Alt1PrimaryColor>COLOR_GH_GRAY</Alt1PrimaryColor>
\t\t\t<Alt1SecondaryColor>COLOR_GH_RED</Alt1SecondaryColor>
\t\t\t<Alt2PrimaryColor>COLOR_GH_RED_LT</Alt2PrimaryColor>
\t\t\t<Alt2SecondaryColor>COLOR_GH_GRAY_LT</Alt2SecondaryColor>
\t\t\t<Alt3PrimaryColor>COLOR_GH_RED_DK</Alt3PrimaryColor>
\t\t\t<Alt3SecondaryColor>COLOR_GH_GRAY_DK</Alt3SecondaryColor>
\t\t</Row>
\t</PlayerColors>
</GameInfo>
""")

# 10e. 星徽·比利·奇德：朱红黑配色（主色 COLOR_GH_SCARLET，较旧比利的红色更偏朱橙）
w(os.path.join(PROJ, "Data", "GentleHouse_PlayerColors_StarBilly.xml"), f"""<?xml version="1.0" encoding="utf-8"?>
<GameInfo>
\t<PlayerColors>
\t\t<Row>
\t\t\t<Type>LEADER_STARBILLY</Type>
\t\t\t<Usage>Unique</Usage>
\t\t\t<PrimaryColor>COLOR_GH_SCARLET</PrimaryColor>
\t\t\t<SecondaryColor>COLOR_GH_BLACK</SecondaryColor>
\t\t\t<Alt1PrimaryColor>COLOR_GH_BLACK</Alt1PrimaryColor>
\t\t\t<Alt1SecondaryColor>COLOR_GH_SCARLET</Alt1SecondaryColor>
\t\t\t<Alt2PrimaryColor>COLOR_GH_SCARLET_LT</Alt2PrimaryColor>
\t\t\t<Alt2SecondaryColor>COLOR_GH_CHARCOAL</Alt2SecondaryColor>
\t\t\t<Alt3PrimaryColor>COLOR_GH_SCARLET_DK</Alt3PrimaryColor>
\t\t\t<Alt3SecondaryColor>COLOR_GH_BLACK</Alt3SecondaryColor>
\t\t</Row>
\t</PlayerColors>
</GameInfo>
""")

# 11. 本地化文本（中英）
EN = {
    "LOC_CIVILIZATION_GENTLE_HOUSE_NAME": "Gentle House",
    "LOC_CIVILIZATION_GENTLE_HOUSE_DESCRIPTION": "A scrappy Hollow-response agency that takes any commission so long as the invoice clears.",
    "LOC_CIVILIZATION_GENTLE_HOUSE_ADJECTIVE": "Gentle House",
    "LOC_LEADER_NICOLE_NAME": "Nicole Demara",
    'LOC_TRAIT_CIVILIZATION_GENTLE_HOUSE_NAME': 'Street-Side Jack-of-All-Trades',
    'LOC_TRAIT_CIVILIZATION_GENTLE_HOUSE_DESCRIPTION': "Each time a City-State quest is completed, receive [ICON_Gold] Gold equal to 40 x the Cunning Hares' current [ICON_Citizen] Population this turn. For each active trade deal with the Cunning Hares (excluding [ICON_TradeRoute] Trade Routes run by Traders), +5% [ICON_Gold] Gold per turn.",
    'LOC_TRAIT_LEADER_NICOLE_NAME': "A Hundred Burrows",
    'LOC_TRAIT_LEADER_NICOLE_DESCRIPTION': "A Hundred Burrows[NEWLINE]The Industry's Go-To: After establishing your own [ICON_TradingPost] Trading Post in a City-State, send 1 free [ICON_Envoy] Envoy there; establishing your own [ICON_TradingPost] Trading Post in another civilization's city grants +1 level of diplomatic visibility with that civilization.[NEWLINE]Cunning of the Hares: Districts, buildings and units (including military and civilian units) may be purchased with [ICON_Gold] Gold; Wonders may be purchased for twice their remaining [ICON_Production] Production in Gold.[NEWLINE]Supercharged Shells: Siege units gain +5 [ICON_Strength] Combat Strength; after unlocking the Machinery technology, siege units gain a further +5 [ICON_Strength] Combat Strength and +1 [ICON_Movement] Movement.[NEWLINE]Energy Condenser: Every building in an Industrial Zone gains +1 [ICON_Production] Production. Each Industrial Zone provides 1 free [ICON_Power] Power.[NEWLINE]Domain Expansion: After completing a district, gain Gold equal to that district's base Production cost; purchasing plots costs 50% less.[NEWLINE]Erosive Energy Field: Units of other civilizations, City-States and Barbarians lose 5 [ICON_Strength] Combat Strength and 1 [ICON_Movement] Movement while inside Cunning Hares territory.",
    "LOC_LEADER_NICOLE_QUOTE": "Did the deposit go through?",
    "LOC_LEADER_BILLY_NAME": "Billy Kid",
    'LOC_TRAIT_LEADER_BILLY_NAME': "Starlight Shines Here",
    'LOC_TRAIT_LEADER_BILLY_DESCRIPTION': "Starlight Shines Here[NEWLINE]Flashy Debut: Unlock the Refining technology at the start of the game, reveal Oil resources on the map, and unlock the ability to build the Oil Well improvement with Builders.[NEWLINE]Running and Gunning: Ranged units on land gain +10 Ranged Attack Strength and ignore Zone of Control.[NEWLINE]Teachings of the Starlight Knight: When a Barbarian unit is killed, gain Science and Culture equal to 20% of that unit's Combat Strength.[NEWLINE]Starlight - Punisher Rounds: Ranged units gain +5 Ranged Attack Strength when attacking Barbarian units, Free City units, or Free Cities.[NEWLINE]Lost-Tech Construct: The city-center building Cunning Hares Agency gains +1 Relic slot. Every completed Industrial Zone provides +1 Relic slot. Each Relic provides an additional +4 Science and +2 Production (this bonus applies wherever the Relic is placed), and each government tier you unlock doubles all Relic yields. Each Oil Well improvement you improve rewards one Relic. Water resources provide no Housing bonus, and every improved tile and district provides +1 Housing on top of its original Housing.[NEWLINE]Starlight - Heroic Moment: If a Historical Moment is earned this turn, all units gain +1 Movement this turn.",
    "LOC_LEADER_BILLY_QUOTE": "Locked and loaded. Let's see who's paying.",
    "LOC_LEADER_ANBY_NAME": "Anby Demara",
    "LOC_LEADER_NEKO_NAME": "Nekomiya Mana",
    "LOC_TRAIT_LEADER_ANBY_NAME": "Overload Engine",
    "LOC_TRAIT_LEADER_ANBY_DESCRIPTION": "Overload Engine[NEWLINE]Fast Charge: Spend [ICON_Power] Power to complete a city's current production directly; each 1 [ICON_Power] Power is worth 300 [ICON_Production] Production. After Power is converted into Production, this ability goes on cooldown for 5 turns.[NEWLINE]Precision Discharge: Cities with sufficient [ICON_Power] Power gain +15% to all yields.[NEWLINE]Well-Drilled: Military units gain +1 [ICON_Strength] Combat Strength each turn; this bonus can reach at most +5.[NEWLINE]Charge Conduction: Each specialty district provides 1 additional [ICON_Power] Power (other districts provide none).[NEWLINE]Street Experience: Removes the experience cap on military units defeating Barbarian units; military units gain experience normally from defeating Barbarians.[NEWLINE]Charged Field: At the start of a turn, units within your territory gain +2 [ICON_Movement] Movement.",
    "LOC_CIVINFO_GH_ORIGIN": "Origin",
    "LOC_CIVINFO_GH_ORIGIN_CAPTION": "Sixth Street",
    "LOC_CITY_NAME_GH_SIXTH_STREET": "Sixth Street",
    "LOC_CITY_NAME_GH_LUMEN": "Lumen Square",
    "LOC_CITY_NAME_GH_BRANT_STREET": "Brant Street",
    "LOC_CITY_NAME_GH_SCOOP_VALLEY": "Scoop Valley",
    "LOC_CITY_NAME_GH_BLACK_GULL": "Black Gull Construction Site",
    "LOC_CITY_NAME_GH_REVERB_ARENA": "Reverb Arena",
    "LOC_CITY_NAME_GH_BALLET_TWINS": "Ballet Twins",
    "LOC_CITY_NAME_GH_WATERFALL_STREET": "Waterfall Street",
    "LOC_CITY_NAME_GH_PORT_ELPIS": "Port Elpis",
    "LOC_CITY_NAME_GH_HARUMASAN": "Harumasan",
    "LOC_CITY_NAME_GH_CITY_HALL": "City Hall",
    "LOC_CITY_NAME_GH_HOLLOW_OUTER": "Outer Hollow",
}
ZH = {
    "LOC_CIVILIZATION_GENTLE_HOUSE_NAME": "狡兔屋",
    "LOC_CIVILIZATION_GENTLE_HOUSE_DESCRIPTION": "从六分街起步的空洞灾害应对事务所，只要委托费到账，什么活都敢接。",
    "LOC_CIVILIZATION_GENTLE_HOUSE_ADJECTIVE": "狡兔屋",
    "LOC_LEADER_NICOLE_NAME": "妮可·德玛拉",
    'LOC_TRAIT_CIVILIZATION_GENTLE_HOUSE_NAME': '街头万事屋',
    'LOC_TRAIT_CIVILIZATION_GENTLE_HOUSE_DESCRIPTION': '每完成一次城邦任务，获得数额相当于本回合现有 [ICON_Citizen] 人口数×40 的 [ICON_Gold] 金币。每有一项与狡兔屋文明生效中的交易（不含商人拉出的 [ICON_TradeRoute] 贸易路线），狡兔屋每回合获得的 [ICON_Gold] 金币+5%。',
    'LOC_TRAIT_LEADER_NICOLE_NAME': '狡兔三百窟',
    'LOC_TRAIT_LEADER_NICOLE_DESCRIPTION': '《狡兔三百窟》[NEWLINE]《业界红人》：在城邦中建立起自己的 [ICON_TradingPost] 贸易站后，向该城邦派遣 1 名免费的 [ICON_Envoy] 使者。在其他文明的城市中建立起自己的 [ICON_TradingPost] 贸易站后，对该文明的外交能见度+1级。[NEWLINE]《狡兔智慧》：可使用 [ICON_Gold] 金币购买区域、建筑和单位（包括军事单位与平民单位），亦可以2倍于所需生产力的金币购买奇观。[NEWLINE]《增压强化弹》：攻城单位+5 [ICON_Strength] 战斗力。解锁「机械」科技后，攻城单位再+5 [ICON_Strength] 战斗力与+1 [ICON_Movement] 移动力。[NEWLINE]《聚能装置》：工业区中的每个建筑+1 [ICON_Production] 生产力。每个工业区免费提供1点 [ICON_Power] 电力。[NEWLINE]《领域扩增》：每建成一个区域，获得等同于该区域基础生产力成本的金币；购买地块的费用降低50%。[NEWLINE]《侵蚀能量场》：其他文明、城邦与蛮族的单位位于狡兔屋领土内时，-5 [ICON_Strength] 战斗力与-1 [ICON_Movement] 移动力。',
    "LOC_LEADER_NICOLE_QUOTE": "定金到账了吗？",
    "LOC_LEADER_BILLY_NAME": "比利·奇德",
    'LOC_TRAIT_LEADER_BILLY_NAME': '星辉在此闪耀',
    'LOC_TRAIT_LEADER_BILLY_DESCRIPTION': '《星辉在此闪耀》[NEWLINE]《闪亮登场》：开局解锁「精炼」科技，探明地图上的石油资源，解锁建造者改良「油井」的能力。[NEWLINE]《游斗射术》：陆地远程单位+10远程攻击力，且无视控制区。[NEWLINE]《星辉骑士的教导》：击杀蛮族单位时，获得等同于被击杀蛮族战斗力20%的科技值与文化值。[NEWLINE]《星辉-惩戒弹药》：远程单位攻击蛮族单位、自由城市单位或自由城市时+5远程攻击力。[NEWLINE]《失落技术构造体》：市中心建筑「狡兔万事屋」+1遗物槽位。每个工业区额外提供1个遗物槽位。每个遗物额外+4科技值、+2生产力（无论遗物陈列于何处均生效）；每解锁一级政体，所有遗物产出翻倍。每改良一处「油井」奖励一个遗物。水资源无法提供住房加成，所有改良地块与区域在原版基础上额外+1住房。[NEWLINE]《星辉-英雄时刻》：本回合如果获得了历史时刻，本回合所有单位+1移动力。',
    "LOC_LEADER_BILLY_QUOTE": "上膛完毕。看看这单是谁付钱。",
    "LOC_LEADER_ANBY_NAME": "安比·德玛拉",
    "LOC_LEADER_NEKO_NAME": "猫宫·又奈",
    "LOC_TRAIT_LEADER_ANBY_NAME": "过载引擎",
    "LOC_TRAIT_LEADER_ANBY_DESCRIPTION": "《过载引擎》[NEWLINE]《快充模式》：可使用 [ICON_Power] 电力直接完成城市当前的生产项目，每 1 点 [ICON_Power] 电力折合 300 [ICON_Production] 生产力。使用电力转换生产力后，此能力冷却 5 回合。[NEWLINE]《精准放电》：[ICON_Power] 供电充足的城市各项产出 +15%。[NEWLINE]《训练有素》：军事单位每经过一回合便 +1 [ICON_Strength] 战斗力，此项战斗力加成最多 +5。[NEWLINE]《电荷传导》：每个专业区域额外提供 1 点 [ICON_Power] 电力（其他区域不提供）。[NEWLINE]《街头经验》：取消军事单位击杀蛮族后的经验值限制，军事单位击杀蛮族单位后可正常获得经验值。[NEWLINE]《充能电场》：回合开始时，若单位位于己方领土内，则 +2 [ICON_Movement] 移动力。",
    "LOC_CIVINFO_GH_ORIGIN": "据点",
    "LOC_CIVINFO_GH_ORIGIN_CAPTION": "六分街",
    "LOC_CITY_NAME_GH_SIXTH_STREET": "六分街",
    "LOC_CITY_NAME_GH_LUMEN": "光映广场",
    "LOC_CITY_NAME_GH_BRANT_STREET": "布兰特街",
    "LOC_CITY_NAME_GH_SCOOP_VALLEY": "桶之谷",
    "LOC_CITY_NAME_GH_BLACK_GULL": "黑雁工地",
    "LOC_CITY_NAME_GH_REVERB_ARENA": "耀亚竞技场",
    "LOC_CITY_NAME_GH_BALLET_TWINS": "芭蕾双子塔",
    "LOC_CITY_NAME_GH_WATERFALL_STREET": "瀑水街",
    "LOC_CITY_NAME_GH_PORT_ELPIS": "厄匹斯港",
    "LOC_CITY_NAME_GH_HARUMASAN": "晴空山",
    "LOC_CITY_NAME_GH_CITY_HALL": "市政厅",
    "LOC_CITY_NAME_GH_HOLLOW_OUTER": "外环空洞",
}
CITIZEN_EN = ["Anby", "Corin", "Amon", "Lucy", "Eli", "Nekomata", "Billy", "Piper", "Soukaku", "Yanagi", "Grace", "Nicole"]
CITIZEN_ZH = ["安比", "可琳", "阿蒙", "露西", "伊莱", "猫又", "比利", "派派", "蒼角", "柳", "格莉丝", "妮可"]
for i, (tag, _) in enumerate(CITIZENS):
    EN[tag] = CITIZEN_EN[i]
    ZH[tag] = CITIZEN_ZH[i]


# 敲定的文本草案（TextDraft/生成草案.py 为单一数据源；此处为固化副本，
# 保证重跑构建不会把已敲定文本覆盖掉）。共 81 键，不含任何机制/效果数据。
DRAFT_EN = {
    'LOADING_INFO_LEADER_NICOLE': "Nicole Demara, boss of the Cunning Hares and the sharpest ledger-keeper on New Eridu's streets, it falls to you to turn this little jack-of-all-trades agency into a legend. From a perpetually indebted office on Sixth Street, your road runs past Hollows that swallow everything, Ethereals that hunt everything, and invoices that never quite balance. Your entire capital is a flexible head, a ledger full of clauses reading 'surcharge applies', and a slogan you have never once revised. Carry the business to the ends of the earth and build a commercial empire that will stand the test of time - provided, of course, that the deposit has cleared.",
    'LOC_PEDIA_CIVILIZATIONS_PAGE_CIVILIZATION_GENTLE_HOUSE_CHAPTER_HISTORY_PARA_1': 'Before there was any business at all, there was a city that refused to die. Old Eridu was swallowed by the Zero Hollow, and on its edge rose New Eridu, the last and first of cities, kept alive by Ether drawn from the very disaster that had erased its predecessor. Around it, Hollows appear without warning: spherical wounds in the world where space and time come undone, where the unknown substance called Ether hangs in the air like breath, and where the twisted creatures known as Ethereals wait for anything that wanders in.',
    'LOC_PEDIA_CIVILIZATIONS_PAGE_CIVILIZATION_GENTLE_HOUSE_CHAPTER_HISTORY_PARA_2': "Necessity invented a whole economy around these wounds. Agents with Ether aptitude enter the Hollows to fight; Proxies, officially 'unlawful Hollow investigation coordinators', guide them back out through the anonymous commissions of the Inter-Knot; Bangboo, knee-high intelligent units originally built for evacuation, beep their way along the streets. Between the official Hollow Investigative Association and the freebooters called Hollow Raiders lies a grey and busy middle ground - and it is there that the smallest jack-of-all-trades agency in the city set up its desk.",
    'LOC_PEDIA_CIVILIZATIONS_PAGE_CIVILIZATION_GENTLE_HOUSE_CHAPTER_HISTORY_PARA_3': "The Cunning Hares began as a micro-sized staffing agency founded by Nicole Demara, registered under the rather gentle name of 'Gentle House'. Its line of business was, in the official wording, 'any commission related to Hollow disasters'. Because its founder proved slippery and sly in her dealings, the street bestowed on it the name 'Cunning Hares'. Nicole preferred the nickname to her own registered title, and so the team took it as their banner and went to work on the streets of New Eridu.",
    'LOC_PEDIA_CIVILIZATIONS_PAGE_CIVILIZATION_GENTLE_HOUSE_CHAPTER_HISTORY_PARA_4': "Their advertisement has never changed: 'So long as the pay is right, whether you have lost a cat or an enemy, the Cunning Hares are at your service!' The scope of work is correspondingly wide - finding a missing cat, finding a missing person, hauling supplies out of a Hollow, or clearing out high-threat Ethereals. The official introduction adds, with some pride, that although the agency is small, every member possesses remarkable ability.",
    'LOC_PEDIA_CIVILIZATIONS_PAGE_CIVILIZATION_GENTLE_HOUSE_CHAPTER_HISTORY_PARA_5': "The roster is short and, as a rule, not posted anywhere. What is posted is the house style: the boss sets a ceiling on expenses, pays for the crew's movie tickets and burgers without much argument, buys food in bulk after every job, and treats the children of the nearby orphanage to noodles. 'Follow me, that's the most effective strategy - you only need to think about how to celebrate the win.' Nobody at the Cunning Hares has ever been asked to fill in a form about their past, and nobody has ever gone hungry on the job.",
    'LOC_PEDIA_CIVILIZATIONS_PAGE_CIVILIZATION_GENTLE_HOUSE_CHAPTER_HISTORY_PARA_6': "The books, unfortunately, tell a different story from the advertisement. Commissions are priced dearly, yet the agency has hovered at the edge of deficit for years and carries a quantity of debts; Nicole is said to love money while possessing a spectacularly improbable talent for managing it. A thread on the Inter-Knot once demanded to know what she does with all the money she chases; her public reply was that she has never crawled into the money - because there isn't any. The same woman who pinches every line of the budget is described as unusually generous when the orphanage children are eating. The arithmetic never works, and somehow everyone eats.",
    'LOC_PEDIA_CIVILIZATIONS_PAGE_CIVILIZATION_GENTLE_HOUSE_CHAPTER_HISTORY_PARA_7': "Commissions come in through the Inter-Knot, prices are argued over in person, and the terms always leave someone a way out - usually the Hares. She is known for keeping one more trick in the box when the fee is being settled, and her black-and-white way of doing business has put her on a great many clients' blacklists. Yet the record shows her bringing her crew out of desperate situations again and again, which is why the agency's name and its experience keep growing even while its balance sheet does not. In a city that measures everyone by what they can clear out of a Hollow, the Cunning Hares measure themselves by what they can bring back.",
    'LOC_PEDIA_CIVILIZATIONS_PAGE_CIVILIZATION_GENTLE_HOUSE_CHAPTER_HISTORY_PARA_8': "Among colleagues Nicole enjoys the 'compliment' that 'a cunning hare has three burrows, but Nicole has three hundred' - a nod to the way she always keeps another exit open. Neither outstanding force nor abundant resources: what kept the Cunning Hares running was, as the street puts it, a flexible head. It is a small outfit, and it has never pretended otherwise; the sign above the door says what it does, and the slogan under it says what it costs.",
    'LOC_PEDIA_CIVILIZATIONS_PAGE_CIVILIZATION_GENTLE_HOUSE_CHAPTER_HISTORY_PARA_9': "The Cunning Hares never set out to be a page in anyone's history book. There is nothing of theirs to draw onto a map, no charter read aloud at the opening, only a slogan about cats and grudges and a ledger that never balances. From Sixth Street they carried the business beyond the city, a book in one hand and a smoke bomb in the other. Whether it will stand the test of time is not a question an agency asks; it asks only whether the fee column on the next commission has been filled in.",
    'LOC_PEDIA_LEADERS_PAGE_LEADER_NICOLE_TITLE': 'Nicole Demara',
    'LOC_PEDIA_LEADERS_PAGE_LEADER_NICOLE_SUBTITLE': 'Founder and boss of the Cunning Hares; Sixth Street regular; the sharpest ledger-keeper in New Eridu',
    'LOC_PEDIA_LEADERS_PAGE_LEADER_NICOLE_QUOTE': "A wise choice! Fair warning, though - my appearance fee isn't cheap.",
    'LOC_PEDIA_LEADERS_PAGE_LEADER_NICOLE_CHAPTER_CAPSULE_BODY': 'Do not mistake the deficit for weakness, or the haggling for greed. Nicole runs a tiny agency on the edge of insolvency and has never once lost one of her own. She will quote you an outrageous fee, argue about a ten percent subsidy, and then spend the margin on food in bulk and noodles for the orphanage. Trust the ledger last and the boss first.',
    'LOC_PEDIA_LEADERS_PAGE_LEADER_NICOLE_CHAPTER_DETAILED_BODY': "You will not find her settling accounts on a battlefield; her ground is the negotiating table and the ledger. Her fees are dear, she will haggle over a ten percent subsidy, and every deal she signs leaves her one more way out; the margin then goes straight back into the crew's meals and the orphanage's noodles. Do business with her and accept two things: the quote always carries extra clauses, and the people she has taken under her wing all come home. The civilization and leader abilities of this mod have been written down, but their in-game effects are not yet implemented; this chapter therefore describes the character rather than any gameplay effect. Rewrite this section once those effects are implemented.",
    'LOC_PEDIA_LEADERS_PAGE_LEADER_NICOLE_CHAPTER_HISTORY_PARA_1': "The database returns three lines on her: 'operator of the jack-of-all-trades agency Cunning Hares', 'a street-sharpened operator', 'an orphan of unknown parentage'. She spent a considerable part of her early years in an orphanage. There are rumors of an adoption agreement with a prominent family; not long afterwards she was back on the streets of New Eridu alone, and there she stayed.",
    'LOC_PEDIA_LEADERS_PAGE_LEADER_NICOLE_CHAPTER_HISTORY_PARA_2': "What the streets made of her is recorded more vividly by her peers. A veteran operator with 'a cunning hare has three burrows, Nicole has three hundred' as her celebrated reputation; slick, sly, at home on both sides of the law, and consequently blacklisted by a great many clients. A thread on the Inter-Knot once demanded to know what she does with all the money she chases; her public reply was that she has never crawled into the money - because there isn't any.",
    'LOC_PEDIA_LEADERS_PAGE_LEADER_NICOLE_CHAPTER_HISTORY_PARA_3': "She founded the agency under the registered name 'Gentle House', and kept the nickname 'Cunning Hares' because she liked it better. The crew was gathered one at a time, nobody asked to explain where they came from, and the house rules were simple: an expense ceiling, movie tickets and burgers paid without argument, food bought in bulk after every job, and noodles for the children at the orphanage. 'Follow me, that's the most effective strategy - you only need to think about how to celebrate the win.' The name Gentle House, some say, was never entirely wrong about her.",
    'LOC_PEDIA_LEADERS_PAGE_LEADER_NICOLE_CHAPTER_HISTORY_PARA_4': "The money is the joke and the point at once. Commissions are dear, the books are permanently in the red, the debts owed around Sixth Street have to be consolidated into a list, and she will still ask for 'ten percent more subsidy' with a straight face. The same woman who pinches every line of the budget is described as unusually generous when treating the orphanage children to noodles. She is also, by reliable account, afraid of ghosts, and chooses her nail colour for its reputed ability to attract money.",
    'LOC_PEDIA_LEADERS_PAGE_LEADER_NICOLE_CHAPTER_HISTORY_PARA_5': "Her way of doing business leaves a way out, and usually more than one: one more trick held back when the fee is settled, one more exit kept open behind the joke. That habit has earned her blacklists and an odd kind of trust in equal measure, and the record shows her leading her crew out of desperate situations again and again. The line she would not cross is a simple one - when a client's safety was put on the table as the price of a clean exit, she refused. Neither outstanding force nor abundant resources: a flexible head, and a refusal that never got negotiated.",
    'LOC_PEDIA_LEADERS_PAGE_LEADER_NICOLE_CHAPTER_HISTORY_PARA_6': "If the game insists on filing her under 'leader', what she heads is not a civilization at all but a commercial empire built out of a jack-of-all-trades agency: no charter read at the opening, only a slogan about cats and grudges, and a ledger that never balances. Whether it will stand the test of time is not a question she has ever quoted a price for answering. She would presumably meet the honour with the same first question she asks of every client: has the deposit cleared?",
    'LOC_MOD_GENTLE_HOUSE_NAME': 'Cunning Hares',
    'LOC_MOD_GENTLE_HOUSE_TEASER': 'So long as the pay is right, whether you have lost a cat or an enemy, the Cunning Hares are at your service!',
    'LOC_MOD_GENTLE_HOUSE_DESCRIPTION': 'A non-official fan-made shell mod themed on the Cunning Hares and Nicole Demara from Zenless Zone Zero, occupying a civilization slot; abilities, unique units and buildings are not yet implemented. Art and related assets belong to miHoYo/HoYoverse; for personal, non-commercial use only, and not affiliated with or endorsed by the official game.',
    'LOC_CITIZEN_GH_MODERN_MALE_1': 'Zhe',
    'LOC_CITIZEN_GH_MODERN_MALE_2': 'Kevin',
    'LOC_CITIZEN_GH_MODERN_MALE_3': 'Chen',
    'LOC_CITIZEN_GH_MODERN_MALE_4': 'Roy',
    'LOC_CITIZEN_GH_MODERN_MALE_5': 'Tommy',
    'LOC_CITIZEN_GH_MODERN_MALE_6': 'Archer',
    'LOC_CITIZEN_GH_MODERN_MALE_7': 'Milo',
    'LOC_CITIZEN_GH_MODERN_MALE_8': 'Leon',
    'LOC_CITIZEN_GH_MODERN_MALE_9': 'Noah',
    'LOC_CITIZEN_GH_MODERN_MALE_10': 'Fu',
    'LOC_CITIZEN_GH_MODERN_FEMALE_1': 'Xiaoman',
    'LOC_CITIZEN_GH_MODERN_FEMALE_2': 'Amy',
    'LOC_CITIZEN_GH_MODERN_FEMALE_3': 'Rita',
    'LOC_CITIZEN_GH_MODERN_FEMALE_4': 'Aya',
    'LOC_CITIZEN_GH_MODERN_FEMALE_5': 'Mia',
    'LOC_CITIZEN_GH_MODERN_FEMALE_6': 'Selin',
    'LOC_CITIZEN_GH_MODERN_FEMALE_7': 'Ning',
    'LOC_CITIZEN_GH_MODERN_FEMALE_8': 'Vera',
    'LOC_CITIZEN_GH_MODERN_FEMALE_9': 'Doris',
    'LOC_CITIZEN_GH_MODERN_FEMALE_10': 'Nina',
    'LOC_DIPLO_FIRST_MEET_LEADER_NICOLE_ANY': "Cunning Hares, Nicole Demara. Relax, I only get serious when we're talking money. Has the deposit cleared?",
    'LOC_DIPLO_GREETING_LEADER_NICOLE_ANY': "You're here? Let's settle the ledger first, then everything else.",
    'LOC_DIPLO_DECLARE_FRIEND_FROM_AI_LEADER_NICOLE_ANY': 'Doing business with you has been smooth. How about a long-term arrangement? Friendship rate, one time only.',
    'LOC_DIPLO_ACCEPT_DECLARE_FRIEND_FROM_HUMAN_LEADER_NICOLE_ANY': "Deal. I'll put you down for a discount. Don't go telling everyone.",
    'LOC_DIPLO_REJECT_DECLARE_FRIEND_FROM_HUMAN_LEADER_NICOLE_ANY': "Friendship isn't discounted. Let's see your payment history first.",
    'LOC_DIPLO_DECLARE_WAR_FROM_AI_LEADER_NICOLE_ANY': "Don't take it personally. Your outstanding balance is worth more than your cities. I took the commission.",
    'LOC_DIPLO_DECLARE_WAR_FROM_HUMAN_LEADER_NICOLE_ANY': "War? Fine. Let's settle the breach fee first.",
    'LOC_DIPLO_DENOUNCE_FROM_AI_LEADER_NICOLE_ANY': "Let everyone hear it: this one welched on the deposit. That's no way to do business.",
    'LOC_DIPLO_DENOUNCE_FROM_HUMAN_LEADER_NICOLE_ANY': 'Denouncing me? Then the quote on this job just went up.',
    'LOC_DIPLO_MAKE_DEAL_AI_ACCEPT_DEAL_LEADER_NICOLE_ANY': 'The numbers add up. Done.',
    'LOC_DIPLO_MAKE_DEAL_AI_REFUSE_DEAL_LEADER_NICOLE_ANY': "That wouldn't even cover expenses. Come back with a proper offer.",
    'LOC_DIPLO_MAKE_DEAL_AI_ADJUST_DEAL_LEADER_NICOLE_ANY': "Ten percent more, and I'll pretend I didn't see you haggling.",
    'LOC_DIPLO_ACCEPT_MAKE_DEAL_FROM_AI_LEADER_NICOLE_ANY': 'A wise choice! Fair warning, extra clauses are billed separately.',
    'LOC_DIPLO_REJECT_MAKE_DEAL_FROM_AI_LEADER_NICOLE_ANY': "Can't spot a bargain. I'll save this price for the next client.",
    'LOC_DIPLO_AI_ACCEPT_DEMAND_LEADER_NICOLE_ANY': "Fine, call it a favor. It's going in the ledger.",
    'LOC_DIPLO_AI_REFUSE_DEMAND_LEADER_NICOLE_ANY': "For free? The Cunning Hares aren't a charity.",
    'LOC_DIPLO_MAKE_PEACE_FROM_AI_LEADER_NICOLE_ANY': "This isn't cost-effective anymore. Let's stop. We'll settle the bill later.",
    'LOC_DIPLO_MAKE_PEACE_AI_ACCEPT_DEAL_LEADER_NICOLE_ANY': 'Peace is fine. Reparations per the clause.',
    'LOC_DIPLO_MAKE_PEACE_AI_REFUSE_DEAL_LEADER_NICOLE_ANY': "That's supposed to end it? I'm still in the red.",
    'LOC_DIPLO_DEFEAT_FROM_AI_LEADER_NICOLE_ANY': '...This job is a total loss. Settle the balance, will you?',
    'LOC_DIPLO_OPEN_BORDERS_FROM_AI_LEADER_NICOLE_ANY': 'Let my people through; we can talk about the toll.',
    'LOC_DIPLO_ACCEPT_OPEN_BORDERS_FROM_HUMAN_LEADER_NICOLE_ANY': "Come in. Just don't touch the shelves.",
    'LOC_DIPLO_REJECT_OPEN_BORDERS_FROM_HUMAN_LEADER_NICOLE_ANY': 'Small operation. No walk-ins.',
    'LOC_DIPLO_MAKE_ALLIANCE_FROM_AI_LEADER_NICOLE_ANY': "A long-term partnership? Sure. Let's discuss the split first.",
    'LOC_DIPLO_ACCEPT_MAKE_ALLIANCE_FROM_AI_LEADER_NICOLE_ANY': 'Signed. Read clause three on penalties carefully.',
    'LOC_DIPLO_REJECT_MAKE_ALLIANCE_FROM_AI_LEADER_NICOLE_ANY': "The books don't match. Not signing yet.",
    'LOC_DIPLO_FIRST_MEET_NEAR_INITIATOR_POSITIVE_LEADER_NICOLE_ANY': 'Close by? Perfect, saves on delivery.',
    'LOC_DIPLO_FIRST_MEET_NO_MANS_INFO_EXCHANGE_LEADER_NICOLE_ANY': "Tell me about your patch and I'll tell you about Sixth Street. We bill each other for the information - fair, no?",
    'LOC_DIPLO_FIRST_MEET_VISIT_RECIPIENT_LEADER_NICOLE_ANY': 'Want a look around? Sure. The tour is billed separately.',
    'LOC_DIPLO_WARNING_TOO_MANY_TROOPS_NEAR_ME_LEADER_NICOLE_ANY': 'That many troops at my door - here to deal or to wreck the place?',
    'LOC_DIPLO_DELEGATION_FROM_AI_LEADER_NICOLE_ANY': 'A Cunning Hares delegation with a few gifts. You know how return gifts are priced.',
    'LOC_DIPLO_KUDO_EXIT_LEADER_NICOLE_ANY': 'Your line in the ledger looks good. Keep it up and you get first refusal on the next commission.',
    'LOC_DIPLO_WARNING_EXIT_LEADER_NICOLE_ANY': 'Not much gold and not a single deal with me - and you expect a friendly face?',
    'LOC_DIPLO_KUDO_LEADER_NICOLE_REASON_ANY': '(A healthy treasury and an established trade relationship with the Cunning Hares)',
    'LOC_DIPLO_WARNING_LEADER_NICOLE_REASON_ANY': '(A thin treasury and no trade relationship with the Cunning Hares)',
    'LOC_AGENDA_NICOLE_NAME': 'The Fee Column',
    'LOC_AGENDA_NICOLE_DESCRIPTION': 'Judges others by two lines in the ledger: a healthy [ICON_Gold] Gold treasury, and business actually concluded with the Cunning Hares. Likes wealthy civilizations with an established trade relationship; dislikes poor ones with none. Deals struck, not trader routes.',

    'LOC_PEDIA_LEADERS_PAGE_LEADER_BILLY_TITLE': 'Billy Kid',
    'LOC_PEDIA_LEADERS_PAGE_LEADER_BILLY_SUBTITLE': "Cunning Hares' ace gunman; maybe a legend once (?); the Starlight Knight lives on",
    'LOC_PEDIA_LEADERS_PAGE_LEADER_BILLY_QUOTE': '"Name\'s Billy Kid. Locked, loaded, and at your service — so long as the pay\'s right."',
    'LOC_PEDIA_LEADERS_PAGE_LEADER_BILLY_CHAPTER_CAPSULE_BODY': 'A synthetic construct who decided to be a hero, and then decided to be cool about it. Billy Kid is the Cunning Hares\' fastest gun and loudest mouth: he calls himself "this great one," quotes comics nobody else has read, and would take a bullet for the boss without being asked. Under the bravado there is something quietly stubborn — the Starlight Knight never falls, and that is a line he has never only said.',
    'LOC_PEDIA_LEADERS_PAGE_LEADER_BILLY_CHAPTER_DETAILED_BODY': 'You will not find him hunched over a ledger; his ground is the open street and the split second before the trigger. He talks big, moves faster, and treats every firefight like the climax of a comic he is starring in — yet the shot always lands where it needs to, and the people behind him always come home. Do business with him and accept two things: he will call you "sidekick" within the hour, and he will never leave a job half-finished. The civilization and leader abilities of this mod have been written down, but their in-game effects are not yet implemented; this chapter therefore describes the character rather than any gameplay effect. Rewrite this section once those effects are implemented.',
    'LOC_PEDIA_LEADERS_PAGE_LEADER_BILLY_CHAPTER_HISTORY_PARA_1': 'The database returns three lines on him: "Cunning Hares\' gunman", "a synthetic construct obsessed with the Starlight Knight", "self-declared coolest man in New Eridu". He is no mere creation — built to think, he found a stack of old hero comics somewhere and decided, firmly, that this was how a person ought to live.',
    'LOC_PEDIA_LEADERS_PAGE_LEADER_BILLY_CHAPTER_HISTORY_PARA_2': 'What the streets made of him is recorded more vividly by the people he shoots beside. A gunman with a quick trigger and a quicker mouth, forever striking a pose, forever narrating his own entrance. He calls himself "this great one," insists he does not get nervous, and has been known to fire a warning shot purely so the warning can be delivered in style.',
    'LOC_PEDIA_LEADERS_PAGE_LEADER_BILLY_CHAPTER_HISTORY_PARA_3': 'He makes no secret of his love for the Starlight Knight: he collects out-of-print merch, rewatches every old instalment, and can recite the dialogue word for word. Some call it childish; he answers with total seriousness — "the Starlight Knight never falls." To him it is not worship, but an answer to what a hero is supposed to be.',
    'LOC_PEDIA_LEADERS_PAGE_LEADER_BILLY_CHAPTER_HISTORY_PARA_4': 'The bravado is the joke and the armor at once. He will tell you a synthetic construct has no heart, then spend the rest of the evening insisting he is not worried about the crew, then quietly stand guard outside their door anyway. He is, by reliable account, a hopeless romantic about comics and a hopeless soft touch about stray cats, and he will deny both with a straight face.',
    'LOC_PEDIA_LEADERS_PAGE_LEADER_BILLY_CHAPTER_HISTORY_PARA_5': "His way of doing a job leaves nothing half-done: the shot lands, the client comes home, the fee is collected. He has a line he will not cross, and it is the same line the whole agency holds — when someone put a client's safety on the table as the price of a clean exit, he refused before anyone could finish the sentence. A synthetic construct who decided to be a hero has to mean it.",
    'LOC_PEDIA_LEADERS_PAGE_LEADER_BILLY_CHAPTER_HISTORY_PARA_6': 'If the game insists on filing him under "leader", what he stands at the head of is not a civilization at all, but a small agency with a big mouth and a steady trigger finger: no charter read aloud at the opening, only a slogan about cats and grudges and a ledger that never balances. Whether it will stand the test of time is not a question he has ever posed. He would presumably meet the honour the way he meets every job — sunglasses on, arms crossed, and a line he has been saving for exactly this moment.',
    'LOC_DIPLO_FIRST_MEET_LEADER_BILLY_ANY': "Don't be nervous — I'm just a Starlight Knight passing by.",
    'LOC_DIPLO_GREETING_LEADER_BILLY_ANY': "Yo, you're here? Relax, this great one's in a good mood today — so tell me what you need done.",
    'LOC_DIPLO_DECLARE_FRIEND_FROM_AI_LEADER_BILLY_ANY': "You're a Starlight Knight fan too?! Great — this great one finally found a fellow fan! Come on, shake hands — we're on the same side from today.",
    'LOC_DIPLO_ACCEPT_DECLARE_FRIEND_FROM_HUMAN_LEADER_BILLY_ANY': "Ha, you know your stuff! This great one counts you as a fellow fan now — we'll talk Starlight Knight all you like!",
    'LOC_DIPLO_REJECT_DECLARE_FRIEND_FROM_HUMAN_LEADER_BILLY_ANY': "You haven't even seen the Starlight Knight and want to be my friend? Go finish all twenty-five episodes first.",
    'LOC_DIPLO_DECLARE_WAR_FROM_AI_LEADER_BILLY_ANY': "This great one's gun barrel is whispering — it says your name is worthy of the Starlight Knight's judgment.",
    'LOC_DIPLO_DECLARE_WAR_FROM_HUMAN_LEADER_BILLY_ANY': "War? Excellent — let this great one see if you're worthy of standing on this battlefield as my opponent.",
    'LOC_DIPLO_DENOUNCE_FROM_AI_LEADER_BILLY_ANY': 'In the name of the Starlight Knight — this great one declares: this one has forsaken honour, and is unworthy to walk in the light.',
    'LOC_DIPLO_DENOUNCE_FROM_HUMAN_LEADER_BILLY_ANY': 'Denounce this great one? Ha — then let this star remember what you said today.',
    'LOC_DIPLO_MAKE_DEAL_AI_ACCEPT_DEAL_LEADER_BILLY_ANY': "Deal! This batch of limited-edition Starlight Knight merch is yours — miss it and it's gone.",
    'LOC_DIPLO_MAKE_DEAL_AI_REFUSE_DEAL_LEADER_BILLY_ANY': "That's it? This won't even cover this great one's limited-edition Starlight Knight figure. Go think again.",
    'LOC_DIPLO_MAKE_DEAL_AI_ADJUST_DEAL_LEADER_BILLY_ANY': "Sweeten it a little, and this great one will reluctantly part with a first-edition limited piece — don't make me say it twice.",
    'LOC_DIPLO_ACCEPT_MAKE_DEAL_FROM_AI_LEADER_BILLY_ANY': 'Wise choice! This limited Starlight Knight edition is the treasure this great one keeps at the bottom of the box.',
    'LOC_DIPLO_REJECT_MAKE_DEAL_FROM_AI_LEADER_BILLY_ANY': 'No taste at all. This great one will keep this limited-edition Starlight Knight figure for the next one who knows their stuff.',
    'LOC_DIPLO_AI_ACCEPT_DEMAND_LEADER_BILLY_ANY': "Fine, call it a favour — this great one doesn't give in often.",
    'LOC_DIPLO_AI_REFUSE_DEMAND_LEADER_BILLY_ANY': 'For nothing? Dream on. This is limited-edition Starlight Knight merch — not something you give away.',
    'LOC_DIPLO_MAKE_PEACE_FROM_AI_LEADER_BILLY_ANY': "No profit in dragging this on — this great one's calling it. This fight ends here.",
    'LOC_DIPLO_MAKE_PEACE_AI_ACCEPT_DEAL_LEADER_BILLY_ANY': "Peace? Fine — this great one's word is good.",
    'LOC_DIPLO_MAKE_PEACE_AI_REFUSE_DEAL_LEADER_BILLY_ANY': "Think that settles it? This great one isn't done yet.",
    'LOC_DIPLO_DEFEAT_FROM_AI_LEADER_BILLY_ANY': "...Lost this one. This great one will own it — but don't count that as losing for good.",
    'LOC_DIPLO_OPEN_BORDERS_FROM_AI_LEADER_BILLY_ANY': "Let this great one's people through, and bring a few Starlight Knight pieces along — we can talk about the road.",
    'LOC_DIPLO_ACCEPT_OPEN_BORDERS_FROM_HUMAN_LEADER_BILLY_ANY': "Come in — just don't touch this great one's Starlight Knight collection.",
    'LOC_DIPLO_REJECT_OPEN_BORDERS_FROM_HUMAN_LEADER_BILLY_ANY': "This great one's collection room is closed to outsiders — no walk-ins.",
    'LOC_DIPLO_MAKE_ALLIANCE_FROM_AI_LEADER_BILLY_ANY': "A lasting alliance? That's just 'fellow fan' upgraded! This great one wouldn't miss it — let's take the Starlight Knight's support worldwide!",
    'LOC_DIPLO_ACCEPT_MAKE_ALLIANCE_FROM_HUMAN_LEADER_BILLY_ANY': 'Signed! From now on, anyone who dares say the Starlight Knight is outdated will answer to this great one first.',
    'LOC_DIPLO_REJECT_MAKE_ALLIANCE_FROM_HUMAN_LEADER_BILLY_ANY': "An alliance? Answer this great one one question first — what's the Starlight Knight's finishing move called? Can't answer, no deal.",
    'LOC_DIPLO_FIRST_MEET_NEAR_INITIATOR_POSITIVE_LEADER_BILLY_ANY': 'Close by, nice — this great one can swing past on the way.',
    'LOC_DIPLO_FIRST_MEET_NO_MANS_INFO_EXCHANGE_LEADER_BILLY_ANY': "Tell me about your patch, and this great one will trade you news of Sixth Street — fair's fair.",
    'LOC_DIPLO_FIRST_MEET_VISIT_RECIPIENT_LEADER_BILLY_ANY': "A tour? Sure — this great one will show you around personally. You don't get this kind of treatment often.",
    'LOC_DIPLO_WARNING_TOO_MANY_TROOPS_NEAR_ME_LEADER_BILLY_ANY': 'That many troops at my door — here to talk, or to give this great one a warm-up?',
    'LOC_DIPLO_DELEGATION_FROM_AI_LEADER_BILLY_ANY': 'The Cunning Hares delegation has arrived, with a little gift — limited-edition Starlight Knight merch; anyone who knows, knows how rare it is.',
    'LOC_DIPLO_KUDO_EXIT_LEADER_BILLY_ANY': "You're straightforward about things — this great one will remember that. Next good job goes to you first.",
    'LOC_DIPLO_WARNING_EXIT_LEADER_BILLY_ANY': 'No good faith, no history between us — why should this great one give you a warm face?',
    'LOC_DIPLO_KUDO_LEADER_BILLY_REASON_ANY': '(Generous, straight about it, and a friend to everyone)',
    'LOC_DIPLO_WARNING_LEADER_BILLY_REASON_ANY': '(Backward in tech, and at odds with everyone)',
    'LOC_AGENDA_BILLY_NAME': 'Starlight Resonance',
    'LOC_AGENDA_BILLY_DESCRIPTION': 'Likes civilizations that are advanced in technology and allied with many others; dislikes those that lag behind in tech and feud with the world.',
    'LOADING_INFO_LEADER_BILLY': "Billy Kid, the Cunning Hares' most flamboyant agent and a self-proclaimed Starlight Knight. He came out of a corner called Old Eridu, and he has walked a long road since then; now the road runs through Sixth Street, and it falls to you to light it up with one Starlight Hero's shining moment. Your start is not much: a smart companion who is always around, a crew that never runs out of trouble, and a belief that anyone in danger deserves someone to stand up for them. So go ahead and make the trip worth it — a Heroic Moment is waiting for you to seize it, every time.",
}
DRAFT_ZH = {
    'LOADING_INFO_LEADER_NICOLE': '妮可·德玛拉，狡兔屋的老大，新艾利都街头最会算账的人，如今轮到您来把这家万事屋做成一段传奇了。从六分街一间常年赤字的办公室起步，前路是吞噬一切的空洞、见人就扑的以骸，还有永远算不平的委托费。您手上的全部本钱，只是一副灵活的头脑、一本写满「报酬另算」的账本，和一句从不改口的「只要薪酬到位」。把生意做到世界的尽头吧，建立一个经得起时间考验的商业帝国——当然，前提是定金已经到账。',
    'LOC_PEDIA_CIVILIZATIONS_PAGE_CIVILIZATION_GENTLE_HOUSE_CHAPTER_HISTORY_PARA_1': '在一切生意之前，先有一座不肯死去的城市。旧艾利都被零号空洞吞噬，人们在其近旁建起「最后也是最初之城」新艾利都，靠从那场毁城之灾中采掘的以太维系灯火。城外，空洞仍会凭空出现：那是世界上凭空裂开的球体伤口，内部时空紊乱无序，被称为以太的未知物质像空气一样弥漫，被侵蚀而成的异形「以骸」则等候着每一个误入其中的活物。',
    'LOC_PEDIA_CIVILIZATIONS_PAGE_CIVILIZATION_GENTLE_HOUSE_CHAPTER_HISTORY_PARA_2': '灾难催生了一整套围绕空洞谋生的行当：具备以太适性的「代理人」深入空洞作战；官方称作「违法空洞事务调查协调人员」的「绳匠」，借「绳网」上的匿名委托为人引路；原本为避难引导而造、只有成人膝盖高的小型智能设备「邦布」，在街上「嗯呢嗯呢」地穿行。在空洞调查协会这样的官方机构与「盗洞客」之间，是一片灰色而忙碌的地带——这座城市里规模最小的一家万事屋，正是在这里摆了张桌子。',
    'LOC_PEDIA_CIVILIZATIONS_PAGE_CIVILIZATION_GENTLE_HOUSE_CHAPTER_HISTORY_PARA_3': '狡兔屋最初是妮可·德玛拉创立的一家微型人力资源派遣商社，注册名温温柔柔，叫「温柔之家」（Gentle House）；主营业务按官方说法，是「解决空洞灾害相关的任意委托」。只因创始人行事狡黠圆滑，街头便把「狡兔屋」这个名号扣在了它头上。比起原名，妮可本人反倒更喜欢这个外号，于是团队干脆以此为名，在新艾利都的街巷间开张营业。',
    'LOC_PEDIA_CIVILIZATIONS_PAGE_CIVILIZATION_GENTLE_HOUSE_CHAPTER_HISTORY_PARA_4': '它的广告词从未改过：「只要薪酬到位，不论是寻猫还是寻仇，狡兔屋随时为您服务！」业务范围因此宽得离谱：找走失的猫、找失踪的人、从空洞里抢运物资，或清剿高危的以骸。官方阵营介绍里还带着几分得意地补了一句——虽然规模不大，但团队成员都拥有值得瞩目的实力。',
    'LOC_PEDIA_CIVILIZATIONS_PAGE_CIVILIZATION_GENTLE_HOUSE_CHAPTER_HISTORY_PARA_5': '名册很短，而且从不对外张贴；挂在外头的是这家店的规矩：老板会给开销定上限，替伙计付电影票和汉堡钱时倒不怎么还价，任务结束就成批地买吃的，还请附近孤儿院的孩子吃拉面。「追随我就是最有效的战略！你们只要考虑怎么庆祝胜利就行！」在狡兔屋，没人被要求填过关于自己过去的表格，也没人在出任务时饿过肚子。',
    'LOC_PEDIA_CIVILIZATIONS_PAGE_CIVILIZATION_GENTLE_HOUSE_CHAPTER_HISTORY_PARA_6': '可惜账本和广告词讲的不是同一个故事。委托费要价不菲，事务所却常年在赤字边缘徘徊，还欠了不少债；官方对妮可的评语是「喜欢钱，理财能力却出奇地离谱」。绳网上曾有热帖追问她钻进钱眼里到底要做什么，当事人的公开回应是：她从来没有钻到钱眼里——因为根本就没钱。这个连每一笔开销都要抠的老板，被写进角色印象里的一句话是「在请孤儿院孩子吃饭时却格外大方」。这笔账怎么算都算不平，可偏偏没人饿着。',
    'LOC_PEDIA_CIVILIZATIONS_PAGE_CIVILIZATION_GENTLE_HOUSE_CHAPTER_HISTORY_PARA_7': '委托从绳网上来，价钱当面磨，谈成的条件里总留着一条后路——通常留给狡兔屋。她谈报酬时惯常还藏着一手，圆滑狡黠、黑白通吃的作风也把她送进了不少委托人的黑名单。可记录又明明白白写着，她屡次把伙计从九死一生的险境里带出来，于是名气与经验 steadily 上涨，账面上的余额却始终没跟上。在这座拿「能从空洞里清出什么」衡量人的城市里，狡兔屋衡量自己的标准，是「能带回来什么」。',
    'LOC_PEDIA_CIVILIZATIONS_PAGE_CIVILIZATION_GENTLE_HOUSE_CHAPTER_HISTORY_PARA_8': '同行给妮可的「美誉」是「狡兔有三窟，妮可三百窟」——说的是她永远还留着一条退路。没有卓绝的武力，也没有丰厚的资源，能把狡兔屋开到今天的，用街坊的话说，是「灵活的头脑」。它是家小买卖，也从不装成别的什么：门上的招牌写着它干什么，招牌底下那行字写着干这个要多少钱。',
    'LOC_PEDIA_CIVILIZATIONS_PAGE_CIVILIZATION_GENTLE_HOUSE_CHAPTER_HISTORY_PARA_9': '狡兔屋从没打算把自己写成史书里的一页。它没有可以画进地图的东西，开张时也没宣读过什么章程，只有一句关于猫与寻仇的广告词，和一本怎么算都不平的账。它从六分街一路把生意做到城外，一手账本，一手烟雾弹。至于能不能经得起时间考验，万事屋不问这种问题——它只关心下一张委托单上，报酬那一栏填了没有。',
    'LOC_PEDIA_LEADERS_PAGE_LEADER_NICOLE_TITLE': '妮可·德玛拉',
    'LOC_PEDIA_LEADERS_PAGE_LEADER_NICOLE_SUBTITLE': '狡兔屋创始人兼老大 · 六分街常驻 · 新艾利都街头最会算账的人',
    'LOC_PEDIA_LEADERS_PAGE_LEADER_NICOLE_QUOTE': '明智之选！不过提前说好，我出场费可不低哦！',
    'LOC_PEDIA_LEADERS_PAGE_LEADER_NICOLE_CHAPTER_CAPSULE_BODY': '别把赤字当成软弱，也别把算计当成贪心。妮可经营着一家常年濒临破产的小事务所，却从没弄丢过她认作自己人的任何一个。她会报出一个离谱的价，为百分之十的补贴跟你磨半天，转头把这点差价花在成批的吃食和孤儿院的拉面上。账本最后再信，老大可以先信。',
    'LOC_PEDIA_LEADERS_PAGE_LEADER_NICOLE_CHAPTER_DETAILED_BODY': '别指望在战场上找她算账——妮可的战场在谈判桌和账本上。委托费要价不菲，百分之十的补贴也要磨半天，谈成的条件里永远留着一条能让她全身而退的后路；转头她又把这点差价花在伙计们的吃喝与孤儿院的拉面上。想跟她做生意，先接受两件事：报价单永远有附加条款，而她认下的人一个都不会少。本模组的文明能力与领袖能力已拟定文本，但游戏内效果尚未实装，因此本章只写人设；等效果实装后需重写此节。',
    'LOC_PEDIA_LEADERS_PAGE_LEADER_NICOLE_CHAPTER_HISTORY_PARA_1': '数据库里关于她只有三行：「万能事务所『狡兔屋』的经营者」「街头摸爬滚打出来的人精」「父母成谜的孤儿」。她早年在孤儿院里待过较长时间，有传闻说曾与有名望的家庭达成过收养协议，可不久之后，她又独自出现在新艾利都的某处，从此混迹街巷，直到现在。',
    'LOC_PEDIA_LEADERS_PAGE_LEADER_NICOLE_CHAPTER_HISTORY_PARA_2': '街头把她塑成了什么模样，同行的记录比档案生动：在新艾利都摸爬滚打多年的「老江湖」，享有「狡兔有三窟，妮可三百窟」的「美誉」；圆滑狡黠、黑白通吃，也因此被很多委托人拉进了黑名单。绳网上曾有热帖追问她钻进钱眼里到底要做什么，当事人的公开回应是：她从来没有钻到钱眼里——因为根本就没钱。',
    'LOC_PEDIA_LEADERS_PAGE_LEADER_NICOLE_CHAPTER_HISTORY_PARA_3': '她以「温柔之家」为名注册了商社，却因为更喜欢「狡兔屋」这个外号而把团队改了口。伙计是一个一个聚起来的，没人被要求交代来历；店里的规矩也简单：给开销定个上限，电影票和汉堡钱照付不误，任务结束就成批买吃的，再请孤儿院的孩子吃拉面。「追随我就是最有效的战略！你们只要考虑怎么庆祝胜利就行！」于是有人说，「温柔之家」这名字，其实从来没叫错人。',
    'LOC_PEDIA_LEADERS_PAGE_LEADER_NICOLE_CHAPTER_HISTORY_PARA_4': '钱既是笑点，也是题眼。委托费要价不菲，账本常年在赤字边缘，欠六分街街坊的账多到得整理成一份清单，她却还能面不改色地再要「10% 的补贴」。这个连每一笔开销都要抠的老板，被写进角色印象里的一句话是「在请孤儿院孩子吃饭时却格外大方」。另据可靠消息，她怕鬼，做美甲时挑的是据说招财的颜色。',
    'LOC_PEDIA_LEADERS_PAGE_LEADER_NICOLE_CHAPTER_HISTORY_PARA_5': '她做生意总留着后路，而且往往不止一条：谈报酬时藏起的一手，玩笑底下留着的退路。这习惯给她招来黑名单，也换来一种奇特的信任；记录里她屡次带着伙计从九死一生的险境里全身而退。她不肯越的那条线其实很简单——有人把委托人的安危摆上桌，当作平安脱身的价码时，她拒绝了。没有卓绝的武力，也没有丰厚的资源：靠的是灵活的头脑，以及一个从来不拿来谈的「不」。',
    'LOC_PEDIA_LEADERS_PAGE_LEADER_NICOLE_CHAPTER_HISTORY_PARA_6': '若非要把她按游戏里的名目登记成一位「领袖」，那她管的也不是什么文明，而是一间万事屋撑起来的商业帝国：开张时没宣读过章程，只有一句关于猫与寻仇的广告词，和一本怎么算都不平的账。至于能不能经得起时间考验，她从没为回答这个问题报过价。面对这份殊荣，她大约还是会先问那句问过每一位委托人的话：定金到账了吗？',
    'LOC_MOD_GENTLE_HOUSE_NAME': '狡兔屋',
    'LOC_MOD_GENTLE_HOUSE_TEASER': '只要薪酬到位，不论是寻猫还是寻仇，狡兔屋随时为您服务！',
    'LOC_MOD_GENTLE_HOUSE_DESCRIPTION': '以《绝区零》狡兔屋与妮可·德玛拉为主题的非官方同人空壳模组（占用一个文明槽位），能力、特色单位与建筑尚未实装。美术与相关素材版权归米哈游/HoYoverse 所有，仅供个人非商业使用，与官方无关、亦未获官方授权。',
    'LOC_CITIZEN_GH_MODERN_MALE_1': '阿哲',
    'LOC_CITIZEN_GH_MODERN_MALE_2': '凯文',
    'LOC_CITIZEN_GH_MODERN_MALE_3': '老陈',
    'LOC_CITIZEN_GH_MODERN_MALE_4': '罗伊',
    'LOC_CITIZEN_GH_MODERN_MALE_5': '汤米',
    'LOC_CITIZEN_GH_MODERN_MALE_6': '阿彻',
    'LOC_CITIZEN_GH_MODERN_MALE_7': '米洛',
    'LOC_CITIZEN_GH_MODERN_MALE_8': '莱昂',
    'LOC_CITIZEN_GH_MODERN_MALE_9': '诺亚',
    'LOC_CITIZEN_GH_MODERN_MALE_10': '阿福',
    'LOC_CITIZEN_GH_MODERN_FEMALE_1': '小满',
    'LOC_CITIZEN_GH_MODERN_FEMALE_2': '艾米',
    'LOC_CITIZEN_GH_MODERN_FEMALE_3': '莉塔',
    'LOC_CITIZEN_GH_MODERN_FEMALE_4': '阿雅',
    'LOC_CITIZEN_GH_MODERN_FEMALE_5': '米娅',
    'LOC_CITIZEN_GH_MODERN_FEMALE_6': '瑟琳',
    'LOC_CITIZEN_GH_MODERN_FEMALE_7': '阿柠',
    'LOC_CITIZEN_GH_MODERN_FEMALE_8': '薇拉',
    'LOC_CITIZEN_GH_MODERN_FEMALE_9': '桃乐丝',
    'LOC_CITIZEN_GH_MODERN_FEMALE_10': '妮娜',
    'LOC_DIPLO_FIRST_MEET_LEADER_NICOLE_ANY': '狡兔屋，妮可·德玛拉。别紧张，我只在谈钱的时候才认真——定金到账了吗？',
    'LOC_DIPLO_GREETING_LEADER_NICOLE_ANY': '来啦？先把账对一下，再谈别的。',
    'LOC_DIPLO_DECLARE_FRIEND_FROM_AI_LEADER_NICOLE_ANY': '跟你做生意挺顺的，要不要签个长期？友情价，只此一次。',
    'LOC_DIPLO_ACCEPT_DECLARE_FRIEND_FROM_HUMAN_LEADER_NICOLE_ANY': '成，记你一笔优惠。别到处说啊。',
    'LOC_DIPLO_REJECT_DECLARE_FRIEND_FROM_HUMAN_LEADER_NICOLE_ANY': '交情不打折，先看看你的付款记录吧。',
    'LOC_DIPLO_DECLARE_WAR_FROM_AI_LEADER_NICOLE_ANY': '别怪我，你欠的账比你的城值钱。这单我接了。',
    'LOC_DIPLO_DECLARE_WAR_FROM_HUMAN_LEADER_NICOLE_ANY': '宣战？行，先把违约金算清楚。',
    'LOC_DIPLO_DENOUNCE_FROM_AI_LEADER_NICOLE_ANY': '各位都听听：这位连定金都赖，生意场上不能这么办。',
    'LOC_DIPLO_DENOUNCE_FROM_HUMAN_LEADER_NICOLE_ANY': '谴责我？那这单的报价，可就要往上调了。',
    'LOC_DIPLO_MAKE_DEAL_AI_ACCEPT_DEAL_LEADER_NICOLE_ANY': '数对了，成交。',
    'LOC_DIPLO_MAKE_DEAL_AI_REFUSE_DEAL_LEADER_NICOLE_ANY': '这点钱连报销都不够，回去重报。',
    'LOC_DIPLO_MAKE_DEAL_AI_ADJUST_DEAL_LEADER_NICOLE_ANY': '再加百分之十，我就当没看见你砍价。',
    'LOC_DIPLO_ACCEPT_MAKE_DEAL_FROM_AI_LEADER_NICOLE_ANY': '明智之选！不过提前说好，附加条款另算。',
    'LOC_DIPLO_REJECT_MAKE_DEAL_FROM_AI_LEADER_NICOLE_ANY': '不识货。这价我留给下一个客人。',
    'LOC_DIPLO_AI_ACCEPT_DEMAND_LEADER_NICOLE_ANY': '行吧，就当做了回人情——记账上。',
    'LOC_DIPLO_AI_REFUSE_DEMAND_LEADER_NICOLE_ANY': '白要？狡兔屋不做公益。',
    'LOC_DIPLO_MAKE_PEACE_FROM_AI_LEADER_NICOLE_ANY': '打下去不划算，停战吧。账回头再算。',
    'LOC_DIPLO_MAKE_PEACE_AI_ACCEPT_DEAL_LEADER_NICOLE_ANY': '停战可以，赔款按条款来。',
    'LOC_DIPLO_MAKE_PEACE_AI_REFUSE_DEAL_LEADER_NICOLE_ANY': '这点就想收场？我还亏着呢。',
    'LOC_DIPLO_DEFEAT_FROM_AI_LEADER_NICOLE_ANY': '……这单亏大了。记得把尾款结了。',
    'LOC_DIPLO_OPEN_BORDERS_FROM_AI_LEADER_NICOLE_ANY': '让我的人过去，过路费好商量。',
    'LOC_DIPLO_ACCEPT_OPEN_BORDERS_FROM_HUMAN_LEADER_NICOLE_ANY': '进吧，别碰货架就行。',
    'LOC_DIPLO_REJECT_OPEN_BORDERS_FROM_HUMAN_LEADER_NICOLE_ANY': '我这小本经营，不接待闲人。',
    'LOC_DIPLO_MAKE_ALLIANCE_FROM_AI_LEADER_NICOLE_ANY': '长期合作？可以，先谈分成。',
    'LOC_DIPLO_ACCEPT_MAKE_ALLIANCE_FROM_AI_LEADER_NICOLE_ANY': '签了。违约条款第三条，看清楚。',
    'LOC_DIPLO_REJECT_MAKE_ALLIANCE_FROM_AI_LEADER_NICOLE_ANY': '账目没对上，先不签。',
    'LOC_DIPLO_FIRST_MEET_NEAR_INITIATOR_POSITIVE_LEADER_NICOLE_ANY': '离得近好啊，送货费都省了。',
    'LOC_DIPLO_FIRST_MEET_NO_MANS_INFO_EXCHANGE_LEADER_NICOLE_ANY': '把你的地盘告诉我，我也可以说说六分街——信息互相算钱，公平吧？',
    'LOC_DIPLO_FIRST_MEET_VISIT_RECIPIENT_LEADER_NICOLE_ANY': '想来看看？可以，参观费另算。',
    'LOC_DIPLO_WARNING_TOO_MANY_TROOPS_NEAR_ME_LEADER_NICOLE_ANY': '你在我门口摆这么多人，是来谈生意还是来砸场子的？',
    'LOC_DIPLO_DELEGATION_FROM_AI_LEADER_NICOLE_ANY': '狡兔屋的使团到了，带了点小礼……回礼的行情，你懂的。',
    'LOC_DIPLO_KUDO_EXIT_LEADER_NICOLE_ANY': '账本上你这一栏挺好看的……继续保持，下次委托优先给你。',
    'LOC_DIPLO_WARNING_EXIT_LEADER_NICOLE_ANY': '钱不多，也没跟我做成过一笔生意，还想让我给好脸色？',
    'LOC_DIPLO_KUDO_LEADER_NICOLE_REASON_ANY': '（金库够鼓，且与狡兔屋有贸易往来）',
    'LOC_DIPLO_WARNING_LEADER_NICOLE_REASON_ANY': '（金库拮据，且与狡兔屋没有贸易往来）',
    'LOC_AGENDA_NICOLE_NAME': '报酬那一栏',
    'LOC_AGENDA_NICOLE_DESCRIPTION': '只认账本上的两行：[ICON_Gold] 金币够不够鼓，以及有没有跟狡兔屋做成过生意。喜欢钱多、且与她有贸易往来的文明；厌恶钱少、且与她没有贸易往来的文明。这里说的是做成过的交易，不是商人拉出来的商路。',
    'LOC_PEDIA_LEADERS_PAGE_LEADER_BILLY_TITLE': '比利·奇德',
    'LOC_PEDIA_LEADERS_PAGE_LEADER_BILLY_SUBTITLE': '狡兔屋的王牌枪手 · 曾经可能是个传奇（？） · 星辉骑士永不灭',
    'LOC_PEDIA_LEADERS_PAGE_LEADER_BILLY_QUOTE': '「本大爷比利·奇德，上膛待命——只要薪酬到位，随时为你效劳。」',
    'LOC_PEDIA_LEADERS_PAGE_LEADER_BILLY_CHAPTER_CAPSULE_BODY': '一台决定去当英雄、又决定要当得很帅的智能构造体。比利·奇德是狡兔屋最快的枪，也是嗓门最大的那个：他一口一个「本大爷」，引用着没人看过的漫画台词，还会不等人吩咐就替老大挡下子弹。浮夸底下藏着一点安静的倔强——星辉骑士永不灭，这句话他从来不只是说说而已。',
    'LOC_PEDIA_LEADERS_PAGE_LEADER_BILLY_CHAPTER_DETAILED_BODY': '别指望在账本前找到他——他的战场是开阔的街面，和扣下扳机前的那一瞬。他话说得大，动作更快，把每一场枪战都当成自己主演的漫画高潮；可子弹永远落在该落的地方，他身后的人也永远能平安回家。想跟他打交道，先接受两件事：不出一个小时他就会管你叫「小弟」，而且他从不把一单活干到一半就撂下。本模组的文明能力与领袖能力已拟定文本，但游戏内效果尚未实装，因此本章只写人设；等效果实装后需重写此节。',
    'LOC_PEDIA_LEADERS_PAGE_LEADER_BILLY_CHAPTER_HISTORY_PARA_1': '数据库里关于他只有三行：「狡兔屋的枪手」「一个对星辉骑士痴迷到极点的智能构造体」「自称新艾利都最帅的男人」。他不像寻常的造物——造出他的是一颗会思考的心，在某个角落翻到一摞旧英雄漫画，然后斩钉截铁地认定：人，就该这么活。',
    'LOC_PEDIA_LEADERS_PAGE_LEADER_BILLY_CHAPTER_HISTORY_PARA_2': '街头把他塑成了什么模样，和他并肩开过枪的人记得更生动：一个手快嘴更快的枪手，永远在摆造型，永远在给自己的登场配旁白。他一口一个「本大爷」，一口咬定自己从不怕事，还会为了把一句警告「说得帅一点」而先打一枪示警。',
    'LOC_PEDIA_LEADERS_PAGE_LEADER_BILLY_CHAPTER_HISTORY_PARA_3': '他从不掩饰自己对星辉骑士的痴迷：搜集绝版周边、追着每一部旧作重温、连台词都能背得一字不差。有人说他幼稚，他反倒一本正经地回一句——「星辉骑士永不灭」。在他看来，这不是崇拜谁，而是一份「英雄是怎样的」的答案。',
    'LOC_PEDIA_LEADERS_PAGE_LEADER_BILLY_CHAPTER_HISTORY_PARA_4': '浮夸既是笑点，也是他的盔甲。他会告诉你智能构造体没有心脏，转头又花一整晚坚称自己没在担心伙计们，最后还是会默默站到他们门外守夜。据可靠消息，他对漫画浪漫得一塌糊涂，对流浪猫也心软得一塌糊涂，而这两样他都会面不改色地矢口否认。',
    'LOC_PEDIA_LEADERS_PAGE_LEADER_BILLY_CHAPTER_HISTORY_PARA_5': '他做起活来从不留半截：子弹落在该落的地方，委托人平安回家，报酬这才收下。他有一条不肯越的线，和整间事务所守的是同一条——有人把委托人的安危摆上桌、当作平安脱身的价码时，没等对方把话说完，他就已经回绝了。一台决定去当英雄的智能构造体，是要说到做到的。',
    'LOC_PEDIA_LEADERS_PAGE_LEADER_BILLY_CHAPTER_HISTORY_PARA_6': '若非要把他也按游戏里的名目登记成一位「领袖」，那他站在这前头的也不是什么文明，而是一间嗓门很大、枪口很稳的小事务所：开张时没宣读过章程，只有一句关于猫与寻仇的广告词，和一本怎么算都不平的账。至于能不能经得起时间考验，这种问题他从没问过。面对这份殊荣，他大约还是会照接每一单活的样子来赴约——墨镜一戴，双臂一抱，说一句早就为此刻备好的台词。',
    'LOC_DIPLO_FIRST_MEET_LEADER_BILLY_ANY': '别紧张，我只是一个路过的星辉骑士。',
    'LOC_DIPLO_GREETING_LEADER_BILLY_ANY': '哟，来了？别紧张，本大爷今天心情不错——先说说你要办什么事。',
    'LOC_DIPLO_DECLARE_FRIEND_FROM_AI_LEADER_BILLY_ANY': '你也是星辉骑士的粉丝？！太好了，本大爷总算找到同担了——来，握个手，从今天起就是自己人！',
    'LOC_DIPLO_ACCEPT_DECLARE_FRIEND_FROM_HUMAN_LEADER_BILLY_ANY': '哈，算你识货！本大爷认下你这个同担了——以后星辉骑士的话题，咱们聊个痛快！',
    'LOC_DIPLO_REJECT_DECLARE_FRIEND_FROM_HUMAN_LEADER_BILLY_ANY': '连星辉骑士都没看过，还想跟本大爷交朋友？先去补完二十五话再来。',
    'LOC_DIPLO_DECLARE_WAR_FROM_AI_LEADER_BILLY_ANY': '本大爷的枪口在低语——它说你的名字，配得上被星辉骑士审判。',
    'LOC_DIPLO_DECLARE_WAR_FROM_HUMAN_LEADER_BILLY_ANY': '宣战？很好——让本大爷看看，你够不够资格站上这片战场，做我的对手。',
    'LOC_DIPLO_DENOUNCE_FROM_AI_LEADER_BILLY_ANY': '以星辉骑士之名——本大爷在此宣告：此人背弃信义，不配与光明同行。',
    'LOC_DIPLO_DENOUNCE_FROM_HUMAN_LEADER_BILLY_ANY': '谴责本大爷？哈——那就让这颗星记住，你今天说过的话。',
    'LOC_DIPLO_MAKE_DEAL_AI_ACCEPT_DEAL_LEADER_BILLY_ANY': '成交！这批限量版星辉骑士周边归你了，错过这村可没这店。',
    'LOC_DIPLO_MAKE_DEAL_AI_REFUSE_DEAL_LEADER_BILLY_ANY': '就这？这点钱连本大爷的限定版星辉骑士手办都买不起，回去再想想。',
    'LOC_DIPLO_MAKE_DEAL_AI_ADJUST_DEAL_LEADER_BILLY_ANY': '再加点，本大爷就忍痛出一件初版限定——别让我说第二遍。',
    'LOC_DIPLO_ACCEPT_MAKE_DEAL_FROM_AI_LEADER_BILLY_ANY': '明智的选择！这件星辉骑士限定版可是本大爷压箱底的宝贝。',
    'LOC_DIPLO_REJECT_MAKE_DEAL_FROM_AI_LEADER_BILLY_ANY': '不识货啊。这只限量版星辉骑士手办，本大爷留着给下一个懂行的。',
    'LOC_DIPLO_AI_ACCEPT_DEMAND_LEADER_BILLY_ANY': '行吧，就当给个面子——本大爷可不常松口。',
    'LOC_DIPLO_AI_REFUSE_DEMAND_LEADER_BILLY_ANY': '白要？想得美。这可是限量版星辉骑士周边，可不是白送的东西。',
    'LOC_DIPLO_MAKE_PEACE_FROM_AI_LEADER_BILLY_ANY': '打下去不划算，本大爷收手。这仗到这儿为止。',
    'LOC_DIPLO_MAKE_PEACE_AI_ACCEPT_DEAL_LEADER_BILLY_ANY': '停战？行，本大爷说话算话。',
    'LOC_DIPLO_MAKE_PEACE_AI_REFUSE_DEAL_LEADER_BILLY_ANY': '这点就想收场？本大爷还没打够呢。',
    'LOC_DIPLO_DEFEAT_FROM_AI_LEADER_BILLY_ANY': '……这单栽了。本大爷认——但别以为我就是输了。',
    'LOC_DIPLO_OPEN_BORDERS_FROM_AI_LEADER_BILLY_ANY': '让本大爷的人过去，顺便带几件星辉骑士周边——路上的事好商量。',
    'LOC_DIPLO_ACCEPT_OPEN_BORDERS_FROM_HUMAN_LEADER_BILLY_ANY': '进吧——别乱碰本大爷的星辉骑士收藏就行。',
    'LOC_DIPLO_REJECT_OPEN_BORDERS_FROM_HUMAN_LEADER_BILLY_ANY': '本大爷的收藏室概不外借，闲人不接待。',
    'LOC_DIPLO_MAKE_ALLIANCE_FROM_AI_LEADER_BILLY_ANY': '长期同盟？就是『同担』的升级版吧！本大爷求之不得——一起把星辉骑士的应援打到全世界！',
    'LOC_DIPLO_ACCEPT_MAKE_ALLIANCE_FROM_HUMAN_LEADER_BILLY_ANY': '签了！从此谁再说星辉骑士过时，本大爷第一个不答应。',
    'LOC_DIPLO_REJECT_MAKE_ALLIANCE_FROM_HUMAN_LEADER_BILLY_ANY': '同盟？先回答本大爷一个灵魂问题——星辉骑士的必杀技叫什么名字？答不上来免谈。',
    'LOC_DIPLO_FIRST_MEET_NEAR_INITIATOR_POSITIVE_LEADER_BILLY_ANY': '离得近好啊，本大爷出趟门就能顺道瞧瞧。',
    'LOC_DIPLO_FIRST_MEET_NO_MANS_INFO_EXCHANGE_LEADER_BILLY_ANY': '你把你的地盘说说，本大爷也跟你换点六分街的消息——这买卖不亏。',
    'LOC_DIPLO_FIRST_MEET_VISIT_RECIPIENT_LEADER_BILLY_ANY': '想参观？行啊，本大爷亲自带你逛——这排场可不多见。',
    'LOC_DIPLO_WARNING_TOO_MANY_TROOPS_NEAR_ME_LEADER_BILLY_ANY': '你在我门口摆这么多人，是想谈事，还是想让本大爷热热身？',
    'LOC_DIPLO_DELEGATION_FROM_AI_LEADER_BILLY_ANY': '狡兔屋的使团到了，还带了点见面礼——星辉骑士限量周边，识货的都知道多稀罕。',
    'LOC_DIPLO_KUDO_EXIT_LEADER_BILLY_ANY': '你这人做事够爽快，本大爷记下了——下次有好处优先想着你。',
    'LOC_DIPLO_WARNING_EXIT_LEADER_BILLY_ANY': '又没诚意，又没交情，本大爷凭什么给你好脸色？',
    'LOC_DIPLO_KUDO_LEADER_BILLY_REASON_ANY': '（出手大方、又够爽快、朋友遍天下的家伙）',
    'LOC_DIPLO_WARNING_LEADER_BILLY_REASON_ANY': '（科技落后、又到处树敌的家伙）',
    'LOC_AGENDA_BILLY_NAME': '星辉骑士的共鸣',
    'LOC_AGENDA_BILLY_DESCRIPTION': '喜欢科技发达、又与众多文明结为盟友的文明；厌恶科技落后、又与四方交恶的文明。',
    'LOADING_INFO_LEADER_BILLY': '比利·奇德，狡兔屋最张扬的代理人，一位自封的星辉骑士。他从旧艾利都的一处角落而来，此后走了很远的路；如今这条路铺到了六分街——轮到您来用星辉英雄闪耀的一刻，把这条街照亮了。您的家底并不丰厚：一个总在身边打转的智能伙伴，一个永远不缺麻烦的团队，还有一股「谁有危险就该有人站出来」的信念。放手去闯吧——每一次，都有一个等着被您抓住的英雄时刻。',
}
EN.update(DRAFT_EN)
ZH.update(DRAFT_ZH)
ANBY_EN = {
    "LOC_PEDIA_LEADERS_PAGE_LEADER_ANBY_TITLE": "Anby Demara",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_ANBY_SUBTITLE": "Cunning Hares' frontline agent; quiet and sparing with words; the Burger Devourer",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_ANBY_QUOTE": "\"...Mm. I'll take this job.\"",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_ANBY_CHAPTER_CAPSULE_BODY": "Anby Demara is the quietest member of the Cunning Hares, and the one you are glad to have at your side when a job turns ugly. White hair, a calm gaze that often seems a half-beat behind the conversation, and a single \"Mm, understood\" after anyone finishes laying out terms. She does not bargain, does not complain, and does not ask unnecessary questions; she simply does what needs doing until the job is closed. The one exception is burgers — when eating one, even her blinks slow down. Her silence is not coldness; everything she would have said is in what she actually does.",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_ANBY_CHAPTER_DETAILED_BODY": "Do not expect a flourish of words from her. Her reports are as short as a receipt: location, target, outcome — three lines, then back to her post. Beneath that brevity sits a set of rules she will not discount: a job taken is a job finished, and anyone she promised to shield stays shielded. When someone offers to hand over a client to save themselves, she does not even hear out the offer. To deal with her, accept two things: she rarely speaks first, and when she says \"Understood,\" it is already a promise. The leader ability for this mod has not been designed yet, so this chapter covers characterization only and will be expanded once the ability is finalized.",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_ANBY_CHAPTER_HISTORY_PARA_1": "The database carries only three lines on her: \"agent of the Cunning Hares,\" \"sparse with words, no prior records,\" and \"carries a longsword.\" The early chapters of her life are nearly blank, and she cannot quite account for them herself; asked, she blinks once, says \"I don't remember,\" and goes back to wiping down her blade. Nobody asks a second time — on Sixth Street, minding your own business about where someone came from is an unwritten rule.",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_ANBY_CHAPTER_HISTORY_PARA_2": "The street remembers her better than the files do: a silver-haired girl always at the front of a job, moving with almost no wasted motion and never bothering with a tagline of her own. Some say she is slow on the uptake — tell a joke and it takes a few seconds before an \"Mm\" arrives; others say that is because one hand is busy holding a burger. Yet the instant a Hollow threat lunges, she is already moving ahead of everyone. The regulars will tell you she is not slow; she simply saves her attention for what actually matters.",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_ANBY_CHAPTER_HISTORY_PARA_3": "She takes the name \"Cunning Hares\" seriously. Other agents weigh their own stakes; what she wants to know first is who sent the job. When the boss gives an order, she is out the door without asking for details. Back from a job, she stows her gear in silence and waits by the door for the next instruction, like a duty roster that is never closed. Asked once why she stays, she thought about it for a long while and answered, \"It's good here.\"",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_ANBY_CHAPTER_HISTORY_PARA_4": "Her kindness is not something she knows how to announce. If someone gets scratched on a job, she hands over the bandages and quietly steers them half a step toward the safe side; if someone is put on the table as leverage, she steps in front of them first and only then says, slowly, \"That's not right.\" If someone is too busy to eat, she holds out the burger still warm in her hand and goes back to wiping down her blade. She remembers everyone she was meant to bring home — she never brings it up, and she has never forgotten a single one.",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_ANBY_CHAPTER_HISTORY_PARA_5": "Even her refusals are quiet. No slammed tables, no raised voice — just her blade laid across the front of her and one word: \"No.\" Great rewards offered for a client's whereabouts, or pleas not to drag the rest of the agency into trouble, have all met the same answer: if she took the job, she brings the person back. That line is not something she bargains with, and not something she trades for favors.",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_ANBY_CHAPTER_HISTORY_PARA_6": "If the game insists on filing her under the heading of \"leader,\" what she stands in front of is still no grand banner, but a small agency with job sheets plastered across its door: no charter was ever read at its opening, only an advertisement about lost cats and settled scores, and a table that never quite gets clean. Faced with the honor, she would likely show up the same way she shows up for any job — give one nod, sheathe her blade, take a bite of burger, and say the short line she has already prepared.",
    "LOADING_INFO_LEADER_ANBY": "Anby Demara, the quietest agent of the Cunning Hares. White hair, a longsword, a burger that never seems to run out, and a single \"Mm, understood\" whenever a job comes in; she does not bargain, does not complain, and does not ask about what came before. A modest office on Sixth Street has kept a desk for her, a duty roster for her, and one line she will not bend: take the job, and bring the person back. From here on, it falls to you to carry that sentence forward, one assignment at a time.",
    "LOC_DIPLO_FIRST_MEET_LEADER_ANBY_ANY": "\"...Mm.\" (looks up, hand resting on her hilt)",
    "LOC_DIPLO_GREETING_LEADER_ANBY_ANY": "\"Mm.\" (reaches for the job sheet, a burger in her other hand)",
    "LOC_DIPLO_DECLARE_FRIEND_FROM_AI_LEADER_ANBY_ANY": "\"...Mm.\" (a half-beat's pause, then holds out a spare burger)",
    "LOC_DIPLO_ACCEPT_DECLARE_FRIEND_FROM_HUMAN_LEADER_ANBY_ANY": "\"Mm.\" (takes the burger and bites into it)",
    "LOC_DIPLO_REJECT_DECLARE_FRIEND_FROM_HUMAN_LEADER_ANBY_ANY": "\"...\" (tucks the burger bag behind her, steps aside)",
    "LOC_DIPLO_DECLARE_WAR_FROM_AI_LEADER_ANBY_ANY": "\"...\" (draws her blade and holds it across her front)",
    "LOC_DIPLO_DECLARE_WAR_FROM_HUMAN_LEADER_ANBY_ANY": "\"Mm.\" (draws her blade)",
    "LOC_DIPLO_DENOUNCE_FROM_AI_LEADER_ANBY_ANY": "\"...Mm.\" (sheathes her blade without looking back)",
    "LOC_DIPLO_DENOUNCE_FROM_HUMAN_LEADER_ANBY_ANY": "\"...\" (looks up, fingertips tapping her hilt)",
    "LOC_DIPLO_MAKE_DEAL_AI_ACCEPT_DEAL_LEADER_ANBY_ANY": "\"Mm.\" (takes the document)",
    "LOC_DIPLO_MAKE_DEAL_AI_REFUSE_DEAL_LEADER_ANBY_ANY": "\"...No.\" (pushes the document back)",
    "LOC_DIPLO_MAKE_DEAL_AI_ADJUST_DEAL_LEADER_ANBY_ANY": "\"...\" (taps one line with her fingertip)",
    "LOC_DIPLO_ACCEPT_MAKE_DEAL_FROM_AI_LEADER_ANBY_ANY": "\"Mm.\" (nods and takes it)",
    "LOC_DIPLO_REJECT_MAKE_DEAL_FROM_AI_LEADER_ANBY_ANY": "\"...Not right.\" (closes the file and sets it down)",
    "LOC_DIPLO_AI_ACCEPT_DEMAND_LEADER_ANBY_ANY": "\"Mm.\" (a pause, then a nod)",
    "LOC_DIPLO_AI_REFUSE_DEMAND_LEADER_ANBY_ANY": "\"...No.\" (holds out a hand to block the way)",
    "LOC_DIPLO_MAKE_PEACE_FROM_AI_LEADER_ANBY_ANY": "\"...Mm.\" (sheathes her blade)",
    "LOC_DIPLO_MAKE_PEACE_AI_ACCEPT_DEAL_LEADER_ANBY_ANY": "\"Mm.\" (nods)",
    "LOC_DIPLO_MAKE_PEACE_AI_REFUSE_DEAL_LEADER_ANBY_ANY": "\"...\" (her hand stays on her hilt)",
    "LOC_DIPLO_DEFEAT_FROM_AI_LEADER_ANBY_ANY": "\"...\" (lowers her blade, drops to one knee)",
    "LOC_DIPLO_OPEN_BORDERS_FROM_AI_LEADER_ANBY_ANY": "\"...Mm.\" (steps half aside)",
    "LOC_DIPLO_ACCEPT_OPEN_BORDERS_FROM_HUMAN_LEADER_ANBY_ANY": "\"Mm.\" (nods and passes through)",
    "LOC_DIPLO_REJECT_OPEN_BORDERS_FROM_HUMAN_LEADER_ANBY_ANY": "\"...No.\" (raises a hand to stop them)",
    "LOC_DIPLO_MAKE_ALLIANCE_FROM_AI_LEADER_ANBY_ANY": "\"...Mm.\" (burger in one hand, the other extended)",
    "LOC_DIPLO_ACCEPT_MAKE_ALLIANCE_FROM_HUMAN_LEADER_ANBY_ANY": "\"Mm.\" (splits the burger in half and offers half)",
    "LOC_DIPLO_REJECT_MAKE_ALLIANCE_FROM_HUMAN_LEADER_ANBY_ANY": "\"...Not yet.\" (bites into her burger and shakes her head)",
    "LOC_DIPLO_FIRST_MEET_NEAR_INITIATOR_POSITIVE_LEADER_ANBY_ANY": "\"...Mm.\" (lifts the burger in a small greeting)",
    "LOC_DIPLO_FIRST_MEET_NO_MANS_INFO_EXCHANGE_LEADER_ANBY_ANY": "\"Mm.\" (spreads out a map, burger still in one hand)",
    "LOC_DIPLO_FIRST_MEET_VISIT_RECIPIENT_LEADER_ANBY_ANY": "\"Mm.\" (steps aside to let you in)",
    "LOC_DIPLO_WARNING_TOO_MANY_TROOPS_NEAR_ME_LEADER_ANBY_ANY": "\"...\" (draws her blade halfway, then stops)",
    "LOC_DIPLO_DELEGATION_FROM_AI_LEADER_ANBY_ANY": "\"Mm.\" (the delegation hands over burgers; she takes one)",
    "LOC_DIPLO_KUDO_EXIT_LEADER_ANBY_ANY": "\"...Mm.\" (swallows the last bite, gives a small nod)",
    "LOC_DIPLO_WARNING_EXIT_LEADER_ANBY_ANY": "\"...\" (turns her back)",
    "LOC_DIPLO_KUDO_LEADER_ANBY_REASON_ANY": "(Keeps their word, works cleanly, never hands over a client)",
    "LOC_DIPLO_WARNING_LEADER_ANBY_REASON_ANY": "(Changes terms constantly, treats people as leverage)",
    "LOC_AGENDA_ANBY_NAME": "A Quiet Distance",
    "LOC_AGENDA_ANBY_DESCRIPTION": "Likes civilizations that stay out of international affairs; dislikes those heavily involved in them.",
}
ANBY_ZH = {
    "LOC_PEDIA_LEADERS_PAGE_LEADER_ANBY_TITLE": "安比·德玛拉",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_ANBY_SUBTITLE": "狡兔屋的武力担当 · 沉默寡言 · 汉堡吞噬者",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_ANBY_QUOTE": "「……嗯。这单，我接。」",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_ANBY_CHAPTER_CAPSULE_BODY": "安比·德玛拉是狡兔屋话最少的人，也是出任务时最让人安心的那个。银白的短发，总是一副平静得近乎慢半拍的眼神，听人把一长串条件说完，通常只回一句「嗯，明白了」。她不提条件、不抱怨、也不多问，只把该做的事一件件做完；等对面回过神来，委托已经结了。她唯一的破例是汉堡——吃起汉堡来，连眨眼都比平时慢。沉默不是冷淡，她把要说的话都留在了行动里。",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_ANBY_CHAPTER_DETAILED_BODY": "别指望在她那里听到漂亮的开场白。她的汇报永远短得像一条回执：地点、目标、结果，三句说完就站回原位。可这份简短底下，是一整套不肯打折的规矩：接下的委托就要做完，答应护住的人就要护住；有人想把委托人交出去换自己脱身时，她连条件都不会听完。想跟她打交道，先接受两件事：她几乎不主动开口，但她说「明白」的时候，就已经是承诺。本模组的领袖能力尚未设计，因此本章只写人设；等能力定稿后再补写能力段落。",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_ANBY_CHAPTER_HISTORY_PARA_1": "数据库里关于她只有三行：「狡兔屋的代理人」「沉默寡言、缺少过往记录」「随身带着一柄长剑」。她早年的履历几乎是一片空白，连自己也说不清从前的事；被问起时，她只是眨一下眼，回一句「不记得了」，然后继续擦剑。没有谁追问第二次——在六分街，不追问别人的来历，本来就是一条不成文的规矩。",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_ANBY_CHAPTER_HISTORY_PARA_2": "街头对她的印象比档案生动：一个总站在任务现场最前头的银发少女，动作干净得几乎没有多余的话，也不给自己配什么宣传词。有人说她反应慢半拍，讲个玩笑要等上几秒才「嗯」一声；也有人说，那是因为她正腾出一只手拿着汉堡。可真到以骸扑过来的那一瞬，她比谁都先动。熟一点的街坊会说，她不是迟钝，只是把注意力全留给了真正要紧的事。",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_ANBY_CHAPTER_HISTORY_PARA_3": "她把「狡兔屋」这三个字看得很重。别的代理人谈的是各自的打算，她接单时更在意「这单是谁派下来的」；老大一声令下，她连细节都不多问就会出门。任务结束回来，她会安静地把装备收好，站在门边等下一句吩咐，像一本从不合上的值班表。有人问过她为什么留在这儿，她想了很久，只答了四个字：「这儿挺好。」",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_ANBY_CHAPTER_HISTORY_PARA_4": "她的温柔也不太会用话讲出来。谁在任务里擦了伤，她会把药递过去，顺手把人往安全的那一侧拨半步；谁被摆上台面当筹码，她会先站到那人前头，再慢慢说一句「不妥」。有人忙到顾不上吃饭，她会把手里那份还热着的汉堡递过去，自己低头继续擦剑。她记得每一单活里该护住的人——这些她从不提，却一件都没忘。",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_ANBY_CHAPTER_HISTORY_PARA_5": "她拒绝事情的方式同样安静。不拍桌子，不抬高声音，只把剑往身前一横，说一句「不行」。有人许以重利要她交出委托人的位置，有人拿「别连累大家」劝她松口，她的回答始终没变过：接了这单，就得把人带回来。这条线她从来不拿来谈条件，也不拿来换人情。",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_ANBY_CHAPTER_HISTORY_PARA_6": "若非要把她也按游戏里的名目登记成一位「领袖」，那她站在这前头的，依旧不是什么宏大的名号，而是一间门上贴满委托单的小事务所：开张时没宣读过章程，只有一句关于猫与寻仇的广告词，和一张总也擦不干净的桌子。面对这份殊荣，她大约还是会照接每一单活的样子来赴约——点一下头，把剑收好，咬一口汉堡，轻声说一句早就备好的回答。",
    "LOADING_INFO_LEADER_ANBY": "安比·德玛拉，狡兔屋话最少的代理人。银白的短发，一柄长剑，一只总也吃不完的汉堡，接单时只回一句「嗯，明白了」；她不提条件、不抱怨，也不追问从前的事。六分街一间不大的办公室给她留了张桌子、一份值班表，也留了一条不肯退让的线：接下的委托，就得把人带回来。从今往后，轮到您来替她把这句话，一站一站地走下去。",
    "LOC_DIPLO_FIRST_MEET_LEADER_ANBY_ANY": "「……嗯。」（抬眼，手按在剑柄上）",
    "LOC_DIPLO_GREETING_LEADER_ANBY_ANY": "「嗯。」（伸手接过委托单，另一只手拿着汉堡）",
    "LOC_DIPLO_DECLARE_FRIEND_FROM_AI_LEADER_ANBY_ANY": "「……嗯。」（迟疑半拍，把手里多出来的汉堡递过去）",
    "LOC_DIPLO_ACCEPT_DECLARE_FRIEND_FROM_HUMAN_LEADER_ANBY_ANY": "「嗯。」（接过汉堡，低头咬了一口）",
    "LOC_DIPLO_REJECT_DECLARE_FRIEND_FROM_HUMAN_LEADER_ANBY_ANY": "「……。」（把汉堡袋往身后收了收，侧身避开）",
    "LOC_DIPLO_DECLARE_WAR_FROM_AI_LEADER_ANBY_ANY": "「……。」（拔刀，横在身前）",
    "LOC_DIPLO_DECLARE_WAR_FROM_HUMAN_LEADER_ANBY_ANY": "「嗯。」（拔刀）",
    "LOC_DIPLO_DENOUNCE_FROM_AI_LEADER_ANBY_ANY": "「……嗯。」（把剑收回鞘里，没再看对方）",
    "LOC_DIPLO_DENOUNCE_FROM_HUMAN_LEADER_ANBY_ANY": "「……。」（抬眼，指尖轻敲剑柄）",
    "LOC_DIPLO_MAKE_DEAL_AI_ACCEPT_DEAL_LEADER_ANBY_ANY": "「嗯。」（伸手接过文件）",
    "LOC_DIPLO_MAKE_DEAL_AI_REFUSE_DEAL_LEADER_ANBY_ANY": "「……不行。」（把文件推回去）",
    "LOC_DIPLO_MAKE_DEAL_AI_ADJUST_DEAL_LEADER_ANBY_ANY": "「……。」（指尖点了点其中一行）",
    "LOC_DIPLO_ACCEPT_MAKE_DEAL_FROM_AI_LEADER_ANBY_ANY": "「嗯。」（点头，收下）",
    "LOC_DIPLO_REJECT_MAKE_DEAL_FROM_AI_LEADER_ANBY_ANY": "「……不妥。」（合上文件，放回桌面）",
    "LOC_DIPLO_AI_ACCEPT_DEMAND_LEADER_ANBY_ANY": "「嗯。」（一顿，点头）",
    "LOC_DIPLO_AI_REFUSE_DEMAND_LEADER_ANBY_ANY": "「……不行。」（伸手挡在前头）",
    "LOC_DIPLO_MAKE_PEACE_FROM_AI_LEADER_ANBY_ANY": "「……嗯。」（收剑入鞘）",
    "LOC_DIPLO_MAKE_PEACE_AI_ACCEPT_DEAL_LEADER_ANBY_ANY": "「嗯。」（点头）",
    "LOC_DIPLO_MAKE_PEACE_AI_REFUSE_DEAL_LEADER_ANBY_ANY": "「……。」（手仍按在剑柄上）",
    "LOC_DIPLO_DEFEAT_FROM_AI_LEADER_ANBY_ANY": "「……」（垂下剑，单膝点地）",
    "LOC_DIPLO_OPEN_BORDERS_FROM_AI_LEADER_ANBY_ANY": "「……嗯。」（侧身让开半步）",
    "LOC_DIPLO_ACCEPT_OPEN_BORDERS_FROM_HUMAN_LEADER_ANBY_ANY": "「嗯。」（低头借过）",
    "LOC_DIPLO_REJECT_OPEN_BORDERS_FROM_HUMAN_LEADER_ANBY_ANY": "「……不行。」（伸手拦住）",
    "LOC_DIPLO_MAKE_ALLIANCE_FROM_AI_LEADER_ANBY_ANY": "「……嗯。」（一手拿汉堡，一手伸出来）",
    "LOC_DIPLO_ACCEPT_MAKE_ALLIANCE_FROM_HUMAN_LEADER_ANBY_ANY": "「嗯。」（把汉堡分了一半过去）",
    "LOC_DIPLO_REJECT_MAKE_ALLIANCE_FROM_HUMAN_LEADER_ANBY_ANY": "「……还早。」（咬了口汉堡，摇摇头）",
    "LOC_DIPLO_FIRST_MEET_NEAR_INITIATOR_POSITIVE_LEADER_ANBY_ANY": "「……嗯。」（抬手晃了晃手里的汉堡）",
    "LOC_DIPLO_FIRST_MEET_NO_MANS_INFO_EXCHANGE_LEADER_ANBY_ANY": "「嗯。」（摊开地图，一只手还拿着汉堡）",
    "LOC_DIPLO_FIRST_MEET_VISIT_RECIPIENT_LEADER_ANBY_ANY": "「嗯。」（侧身让路）",
    "LOC_DIPLO_WARNING_TOO_MANY_TROOPS_NEAR_ME_LEADER_ANBY_ANY": "「……。」（拔刀半寸，停住）",
    "LOC_DIPLO_DELEGATION_FROM_AI_LEADER_ANBY_ANY": "「嗯。」（使团递上汉堡，她接过）",
    "LOC_DIPLO_KUDO_EXIT_LEADER_ANBY_ANY": "「……嗯。」（咽下最后一口汉堡，轻轻点头）",
    "LOC_DIPLO_WARNING_EXIT_LEADER_ANBY_ANY": "「……。」（转身背对）",
    "LOC_DIPLO_KUDO_LEADER_ANBY_REASON_ANY": "（守约定、办事利落、从不把委托人交出去的家伙）",
    "LOC_DIPLO_WARNING_LEADER_ANBY_REASON_ANY": "（反复变卦、把人当筹码的家伙）",
    "LOC_AGENDA_ANBY_NAME": "安静的距离",
    "LOC_AGENDA_ANBY_DESCRIPTION": "喜欢较少参与国际事务的文明；厌恶较多参与国际事务的文明。",
}
EN.update(ANBY_EN)
ZH.update(ANBY_ZH)

# 猫宫·又奈第二版文案（2026-12-27 拍板实装）：领袖百科 11 + 外交台词 35 + 载入旁白 1 + 议程 2
# 议程局内效果（Agendas / HistoricalAgendas / AgendaTraits）暂不实装，仅落地名称与描述文本
NEKO_EN = {
    "LOC_PEDIA_LEADERS_PAGE_LEADER_NEKO_TITLE": "Nekomiya Mana",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_NEKO_SUBTITLE": "A nimble cat-thiren assassin; far too curious; long live the great mackerel",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_NEKO_QUOTE": "The best mackerel is always the one you haven't eaten yet~",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_NEKO_CHAPTER_CAPSULE_BODY": "Playful, mischievous, and fond of your wallet — that part is not a joke. Nekomiya Mana, who usually just calls herself Neko, is the most restless of the Cunning Hares: two tails, two blades, and more curiosity than is good for her. She will slip into even the nastiest Hollow simply to see what is on the other side. Cat-loves-fish is supposedly an inaccurate stereotype, yet she really does love fish, and insists the best mackerel is always the one still uneaten. She may be a little bad, but nobody gets to trade away someone she has decided is hers.",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_NEKO_CHAPTER_DETAILED_BODY": "Do not expect her to sit through a negotiation from start to finish. She will circle your desk once to see what shines, then guess most of your terms before you have spoken. Under all that restlessness sits a set of rules she will not discount: a job taken is a job finished, and anyone she promised to shield stays shielded. When someone offers to hand over a client to save themselves, she does not even hear out the offer. To deal with her, accept two things: she will ask outright for anything that catches her eye, and whatever she agrees to with a grin always gets done. The leader ability for this mod has not been designed yet, so this chapter covers characterization only and will be expanded once the ability is finalized.",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_NEKO_CHAPTER_HISTORY_PARA_1": "The database carries only three lines on her: agent of the Cunning Hares; a cat thiren with two tails; currently most interested in other people's wallets. She grew up in an old New Eridu gang, raised like a daughter by the man who ran it; later, over matters she could not quite square with herself, she walked away and drifted on her own for a long while. After that, a string of jobs nobody can fully account for brought her to the little office on Sixth Street, where she became its third hire. Nobody asked where she came from — on Sixth Street, minding your own business about where someone came from is an unwritten rule.",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_NEKO_CHAPTER_HISTORY_PARA_2": "The street remembers her better than the files do: bright, mischievous, given to harmless little pranks, quick on her feet and far too bold — hear the bell and she is already up on the roof. Her curiosity about the outside world is almost excessive; she has lived through any number of curiosity-killed-the-cat moments and seen plenty of secrets best left unmentioned. Tell her cat-loves-fish is a stereotype and she only flicks her tails, because she really does love fish, and the last mackerel buffet is still a fond memory. The regulars' advice is practical: in her company, keep track of where your wallet went.",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_NEKO_CHAPTER_HISTORY_PARA_3": "She takes the name Cunning Hares seriously. Others ask about the pay first; she asks whether the job sounds fun and whether it takes her somewhere new. Yet she never leaves a job half done, and the moment one ends she slips back to the office and puts every shiny trinket she lifted neatly back where it came from — a cat's repayment, delivered as though it were the most obvious thing in the world. Asked once why she stays, she did not even have to think; her tails went up first. There is fish here, and... well, there is somewhere to come back to. The stray cat finally had a place to return to, and places like that are usually called home.",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_NEKO_CHAPTER_HISTORY_PARA_4": "Her kindness never comes out properly. If someone gets scratched on a job, she tosses over bandages she somehow acquired, pretending she never meant to keep them. If someone is too busy to eat, she holds out half of a still-warm mackerel and insists she does not even like fish, honestly. She remembers everyone she was meant to bring home, and everyone who ever bought her a fish — none of it is ever mentioned, and none of it is forgotten. As for the wallet she lifted, it is usually back where it belongs by the next day, with a strip of dried fish tucked inside.",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_NEKO_CHAPTER_HISTORY_PARA_5": "Her refusals are the rare moments when she is not smiling. No joke, no unsheathed claws — just her blades laid across her front and one line: not this one, meow. Great rewards offered for a client's whereabouts, or pleas not to drag the rest of the agency into trouble, have all met the same answer: if she took the job, she brings the person back. A stray cat knows exactly what it feels like to be dropped and left behind. That line is not something she bargains with, and not something she trades for favors, not even for a whole basket of mackerel.",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_NEKO_CHAPTER_HISTORY_PARA_6": "If the game insists on filing her under the heading of leader, what she stands in front of is still no grand banner, but a small agency with job sheets plastered across its door: no charter was ever read at its opening, only an advertisement about lost cats and settled scores, and a ledger that never balances. Faced with the honor, she would likely show up the same way she shows up for any job — dip a paw into your pocket, wave the lifted wallet back at you, and say the line she has had ready all along: the best mackerel is always the one you have not eaten yet~",
    "LOC_DIPLO_FIRST_MEET_LEADER_NEKO_ANY": "I'm Neko, an agent of the Cunning Hares. Huh, is your wallet shaking? Never mind, tell me what you called me for, meow.",
    "LOC_DIPLO_GREETING_LEADER_NEKO_ANY": "Back again? You still owe me that mackerel. Let's finish the business first and settle up after, meow.",
    "LOC_DIPLO_DECLARE_FRIEND_FROM_AI_LEADER_NEKO_ANY": "You're fun to deal with. How about friends? Just one condition: you're buying the great mackerel, meow.",
    "LOC_DIPLO_ACCEPT_DECLARE_FRIEND_FROM_HUMAN_LEADER_NEKO_ANY": "Deal! From today you're one of ours, and I can keep an eye on your wallet for you, meow.",
    "LOC_DIPLO_REJECT_DECLARE_FRIEND_FROM_HUMAN_LEADER_NEKO_ANY": "Not yet, I'm booked solid with jobs right now. Ask me again another day, meow.",
    "LOC_DIPLO_DECLARE_WAR_FROM_AI_LEADER_NEKO_ANY": "I'm taking this job. You put a client on the table as leverage, so there's nothing left to talk about, meow.",
    "LOC_DIPLO_DECLARE_WAR_FROM_HUMAN_LEADER_NEKO_ANY": "A fight? Sure, but I won't warn you first. You'd better hold on to your wallet right now, meow.",
    "LOC_DIPLO_DENOUNCE_FROM_AI_LEADER_NEKO_ANY": "Everyone listen up: this one even cheats on dried fish. That's not how business is done, meow.",
    "LOC_DIPLO_DENOUNCE_FROM_HUMAN_LEADER_NEKO_ANY": "Denouncing me? You'd better watch your wallet from here on. I'm not joking, meow.",
    "LOC_DIPLO_MAKE_DEAL_AI_ACCEPT_DEAL_LEADER_NEKO_ANY": "That's the right number, sold! I took this one gladly, let's keep the same rate next time, meow.",
    "LOC_DIPLO_MAKE_DEAL_AI_REFUSE_DEAL_LEADER_NEKO_ANY": "That's it? Can't even buy one mackerel. Go rethink the terms, meow.",
    "LOC_DIPLO_MAKE_DEAL_AI_ADJUST_DEAL_LEADER_NEKO_ANY": "Just a little more, a teeny bit, and I promise that's my last counteroffer, meow.",
    "LOC_DIPLO_ACCEPT_MAKE_DEAL_FROM_AI_LEADER_NEKO_ANY": "Smart choice! I didn't read the fine print, but if you dare bring it, I dare sign it, meow.",
    "LOC_DIPLO_REJECT_MAKE_DEAL_FROM_AI_LEADER_NEKO_ANY": "No taste. I'll save this price for the next customer, take your time, meow.",
    "LOC_DIPLO_AI_ACCEPT_DEMAND_LEADER_NEKO_ANY": "Fine, call it a cat's repayment, but it goes on the tab. Don't pretend you forgot, meow.",
    "LOC_DIPLO_AI_REFUSE_DEMAND_LEADER_NEKO_ANY": "For free? This cat's pockets only go one way. Come back with a different pitch, meow.",
    "LOC_DIPLO_MAKE_PEACE_FROM_AI_LEADER_NEKO_ANY": "This isn't paying off, let's stop. We'll talk reparations separately, meow.",
    "LOC_DIPLO_MAKE_PEACE_AI_ACCEPT_DEAL_LEADER_NEKO_ANY": "Truce is fine, just hand over the dried fish, I'll let the rest slide, meow.",
    "LOC_DIPLO_MAKE_PEACE_AI_REFUSE_DEAL_LEADER_NEKO_ANY": "That's all? I'm still hungry. Add at least a basket of mackerel before we talk, meow.",
    "LOC_DIPLO_DEFEAT_FROM_AI_LEADER_NEKO_ANY": "This job was a loss. Here's your wallet back, and I'm keeping the dried fish as medical expenses, meow.",
    "LOC_DIPLO_OPEN_BORDERS_FROM_AI_LEADER_NEKO_ANY": "Let my people through, we'll just have a look at what's on the road, and the toll is negotiable, meow.",
    "LOC_DIPLO_ACCEPT_OPEN_BORDERS_FROM_HUMAN_LEADER_NEKO_ANY": "Come in, come in, just don't touch the fish basket. Look anywhere else you like, meow.",
    "LOC_DIPLO_REJECT_OPEN_BORDERS_FROM_HUMAN_LEADER_NEKO_ANY": "No visitors today, I'm busy with a sunbeam and counting coins. Another day, meow.",
    "LOC_DIPLO_MAKE_ALLIANCE_FROM_AI_LEADER_NEKO_ANY": "Long-term? That's just sharing dried fish, and I'm great at that. Deal, meow.",
    "LOC_DIPLO_ACCEPT_MAKE_ALLIANCE_FROM_HUMAN_LEADER_NEKO_ANY": "Signed! Here, a return gift, a really fine mackerel. Don't lose it, meow.",
    "LOC_DIPLO_REJECT_MAKE_ALLIANCE_FROM_HUMAN_LEADER_NEKO_ANY": "Too soon for an alliance. Settle the dried fish from last time first, then we'll talk, meow.",
    "LOC_DIPLO_FIRST_MEET_NEAR_INITIATOR_POSITIVE_LEADER_NEKO_ANY": "Close by is nice, easy to drop in, and anything good to eat arrives while it's still warm, meow.",
    "LOC_DIPLO_FIRST_MEET_NO_MANS_INFO_EXCHANGE_LEADER_NEKO_ANY": "Tell me about your turf, and I'll trade you secrets about Sixth Street. You won't lose out, meow.",
    "LOC_DIPLO_FIRST_MEET_VISIT_RECIPIENT_LEADER_NEKO_ANY": "Want a look around? Sure. The tour fee... take a guess first, meow.",
    "LOC_DIPLO_WARNING_TOO_MANY_TROOPS_NEAR_ME_LEADER_NEKO_ANY": "All these troops at my door — business, or are you asking me to unsheathe my claws? Say it plainly, meow.",
    "LOC_DIPLO_DELEGATION_FROM_AI_LEADER_NEKO_ANY": "The Cunning Hares delegation is here with a basket of mackerel as a greeting gift. You know how return gifts work, meow.",
    "LOC_DIPLO_KUDO_EXIT_LEADER_NEKO_ANY": "You're fun, next interesting job goes to you first. The fee is still extra, of course, meow.",
    "LOC_DIPLO_WARNING_EXIT_LEADER_NEKO_ANY": "No fish, nothing fun, and you expect a friendly face? Dream on, meow.",
    "LOC_DIPLO_KUDO_LEADER_NEKO_REASON_ANY": "(Improves the most sea resources, keeps the fish basket full)",
    "LOC_DIPLO_WARNING_LEADER_NEKO_REASON_ANY": "(Improves only land resources, never a fish in the basket)",
    "LOADING_INFO_LEADER_NEKO": "Nekomiya Mana, the most curious hire the Cunning Hares ever took on. Two tails, two blades, and a wallet that is never quite where you left it; she will slip into even the nastiest Hollow just to see what is on the other side. Raised like a daughter in an old street gang, she walked away over matters she could not square with herself, until a modest office on Sixth Street gave her somewhere to come back to. From here on, it falls to you to keep hunting that best mackerel with her, one job at a time — do keep an eye on your wallet.",
    "LOC_AGENDA_NEKO_NAME": "The Great Mackerel",
    "LOC_AGENDA_NEKO_DESCRIPTION": "Likes civilizations that improve the most sea resources; dislikes those that improve only land resources.",
    "LOC_TRAIT_LEADER_NEKO_NAME": "Blade Claw Assault",
    "LOC_TRAIT_LEADER_NEKO_DESCRIPTION": "Blade Claw Assault[NEWLINE]Bird Hunting Techniques: All units ignore Zone of Control; cities cannot be besieged.[NEWLINE]Cat and Mouse: When a unit fights, if its Combat Strength is higher than the enemy's, it gains an additional +5 [ICON_Strength] Combat Strength.[NEWLINE]Curious Left Tail: Improved Fish resources provide an additional +2 [ICON_Food] Food, +2 [ICON_Amenities] Amenities, and +1 [ICON_Culture] Culture; water tiles provide a standard adjacency bonus to districts; water tiles gain +2 [ICON_Food] Food, +1 [ICON_Production] Production, +1 [ICON_Science] Science, and +1 [ICON_Culture] Culture for each era.[NEWLINE]Claw Sharpening: Purchasing military units with [ICON_Gold] Gold grants a 25% discount; military units gain +25% experience.[NEWLINE]Lucky Right Tail: +50% [ICON_Production] Production when building the Harbor and its buildings; cities with a Harbor gain +1 [ICON_Production] Production on all water tiles and +1 [ICON_Food] Food +2 [ICON_Production] Production on all districts; cities with a Harbor purchase civilian units with [ICON_Gold] Gold at half price.[NEWLINE]Predator Bloodline: When a military unit kills an enemy, there is a 50% chance to convert the enemy into a Builder and capture it; when a Builder is in a Harbor district, it can spend its remaining build charges to advance the city's production progress, with each charge advancing it by 5%.",
}
NEKO_ZH = {
    "LOC_PEDIA_LEADERS_PAGE_LEADER_NEKO_TITLE": "猫宫·又奈",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_NEKO_SUBTITLE": "灵巧的猫希人刺客 · 好奇心过剩 · 大青花鱼天下第一",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_NEKO_QUOTE": "「最好吃的青花鱼，永远是还没吃到的那一条~」",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_NEKO_CHAPTER_CAPSULE_BODY": "活泼调皮会耍坏，你的钱包她也爱——这不是玩笑。猫宫·又奈，通常自称「猫又」，狡兔屋最好动的一位：两条尾巴，两把匕首，一股过剩的好奇心，再危险的空洞也敢往里钻，只为看看那边有什么。「猫爱吃鱼」据说是不正确的刻板印象，可她确实爱吃鱼，还咬定最好吃的青花鱼永远是还没吃到的那一条。小坏归小坏，她认下的人，谁也别想拿去换条件。",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_NEKO_CHAPTER_DETAILED_BODY": "别指望她把一场谈判从头坐到尾。她会先绕着你的桌子转半圈，看看有什么亮晶晶的，再在你开口前把条件猜个八九不离十。可这份跳脱底下，是一整套不肯打折的规矩：接下的委托就要做完，答应护住的人就要护住；有人想把委托人交出去换自己脱身时，她连条件都不会听完。想跟她打交道，先接受两件事：她盯上的东西自己会开口要，以及她笑着答应下来的事，一件都不会落空。本模组的领袖能力尚未设计，因此本章只写人设；等能力定稿后再补写能力段落。",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_NEKO_CHAPTER_HISTORY_PARA_1": "数据库里关于她只有三行：「狡兔屋的代理人」「猫希人，两条尾巴」「目前最感兴趣的东西是别人的钱包」。她自小在新艾利都一处老牌帮派里长大，被一位老大当作自家孩子照料；后来因为一些想不明白的事，她自己走掉了，独自在外面漂泊了很久。再往后，一连串谁也说不清来龙去脉的差事，把她带到了六分街的这间小事务所，成了这里的第三位雇员。没有谁追问过她从哪来——在六分街，不追问别人的来历，本来就是一条不成文的规矩。",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_NEKO_CHAPTER_HISTORY_PARA_2": "街头对她的印象比档案生动：一个活泼调皮、会耍点无伤大雅小坏的少女，身手矫健，行事大胆，铃铛一响人已经在屋顶上了。她对外界怀有近乎过剩的好奇，经历过不少「好奇心害死猫」的瞬间，也见识过许多不能说的秘密。有人说「猫爱吃鱼」是刻板印象，她听见了只会晃晃尾巴——因为她确实爱吃鱼，上一顿青花鱼自助到现在还挂在嘴边。街坊的提醒很实在：与她相处时，请时刻关注自己钱包的去向。",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_NEKO_CHAPTER_HISTORY_PARA_3": "她把「狡兔屋」这三个字看得很重。别人接单先谈报酬，她先问有没有意思、能不能顺路看看没去过的地方；答应下来的事却从不撂挑子，任务一结束就溜回办公室，把顺手拿走的亮晶晶小玩意一件件摆回原处——猫的报恩，她做起来一脸理所当然。有人问过她为什么留在这儿，她想都没想，尾巴先翘了起来：「这儿有鱼，还有……反正能回来。」野猫终于也有了可以回去的地方，那里通常被叫做「家」。",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_NEKO_CHAPTER_HISTORY_PARA_4": "她的温柔也不肯好好说出口。谁在任务里擦了伤，她会把不知从哪顺来的绷带丢过去，装作本来就没打算留；谁忙到顾不上吃饭，她会把还热着的青花鱼分一半递过去，嘴里硬说「我不爱吃鱼，真的」。她记得每一单活里该护住的人，也记得谁请过她一顿鱼——这些都是她不说的事，却一件都没漏。至于被她顺走的钱包，通常第二天就会回到原处，里面还会多一条小鱼干。",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_NEKO_CHAPTER_HISTORY_PARA_5": "她拒绝事情时难得不笑。不开玩笑，也不伸爪子，只把匕首往身前一横，说一句「这个不行喵」。有人许以重利要她交出委托人的位置，有人拿「别连累大家」劝她松口，她的回答始终没变过：接了这单，就得把人带回来。野猫最清楚被人随手丢掉是什么滋味。这条线她从来不拿来谈条件，也不拿来换人情，哪怕对面摆的是一整篓青花鱼。",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_NEKO_CHAPTER_HISTORY_PARA_6": "若非要把她也按游戏里的名目登记成一位「领袖」，那她站在这前头的，依旧不是什么宏大的名号，而是一间门上贴满委托单的小事务所：开张时没宣读过章程，只有一句关于猫与寻仇的广告词，和一本怎么算都不平的账。面对这份殊荣，她大约还是会照接每一单活的样子来赴约——先伸爪翻翻你的口袋，再把顺走的钱包晃回来，笑着说一句早就备好的话：最好吃的青花鱼，永远是还没吃到的那一条~",
    "LOC_DIPLO_FIRST_MEET_LEADER_NEKO_ANY": "我叫猫又，狡兔屋的代理人。咦，你的钱包是不是在抖？算了，先说说你找我来干什么喵。",
    "LOC_DIPLO_GREETING_LEADER_NEKO_ANY": "又来啦？上回说好的青花鱼可还没请呢，先把正事办完再算喵。",
    "LOC_DIPLO_DECLARE_FRIEND_FROM_AI_LEADER_NEKO_ANY": "跟你打交道挺有意思的，交个朋友怎么样？条件只有一个：请客要请大青花鱼喵。",
    "LOC_DIPLO_ACCEPT_DECLARE_FRIEND_FROM_HUMAN_LEADER_NEKO_ANY": "成交！从今天起你就是自己人了，钱包我也可以顺手替你看着喵。",
    "LOC_DIPLO_REJECT_DECLARE_FRIEND_FROM_HUMAN_LEADER_NEKO_ANY": "现在还不行啦，我这边的委托排得满满的，改天再来问吧喵。",
    "LOC_DIPLO_DECLARE_WAR_FROM_AI_LEADER_NEKO_ANY": "这单我接了。谁让你把委托人摆上桌当筹码的，那就没什么好谈的了喵。",
    "LOC_DIPLO_DECLARE_WAR_FROM_HUMAN_LEADER_NEKO_ANY": "要打架？行呀，不过我可不会先打招呼，你最好现在就把钱包捂紧喵。",
    "LOC_DIPLO_DENOUNCE_FROM_AI_LEADER_NEKO_ANY": "各位都听听：这位连小鱼干都要赖，生意场上可不能这么办喵。",
    "LOC_DIPLO_DENOUNCE_FROM_HUMAN_LEADER_NEKO_ANY": "谴责我？那接下来你可要小心自己的钱包了，我可不是说着玩的喵。",
    "LOC_DIPLO_MAKE_DEAL_AI_ACCEPT_DEAL_LEADER_NEKO_ANY": "数对了，成交！这单我接得很爽快，下次也照这个价来喵。",
    "LOC_DIPLO_MAKE_DEAL_AI_REFUSE_DEAL_LEADER_NEKO_ANY": "就这点？连一条青花鱼都买不起，回去再想想条件吧喵。",
    "LOC_DIPLO_MAKE_DEAL_AI_ADJUST_DEAL_LEADER_NEKO_ANY": "再加一点点就好，就一点点，我保证这是最后一句还价喵。",
    "LOC_DIPLO_ACCEPT_MAKE_DEAL_FROM_AI_LEADER_NEKO_ANY": "明智之选！附加条款我可没细看，不过你既然敢拿来，我就敢签喵。",
    "LOC_DIPLO_REJECT_MAKE_DEAL_FROM_AI_LEADER_NEKO_ANY": "不识货，这价我留给下一个客人了，你慢慢想喵。",
    "LOC_DIPLO_AI_ACCEPT_DEMAND_LEADER_NEKO_ANY": "行吧，就当是猫的报恩，不过这笔我记在账上，别装作忘了喵。",
    "LOC_DIPLO_AI_REFUSE_DEMAND_LEADER_NEKO_ANY": "白要？猫猫的口袋可是只进不出的，你换个说法再来吧喵。",
    "LOC_DIPLO_MAKE_PEACE_FROM_AI_LEADER_NEKO_ANY": "打下去不划算，停战吧，赔款怎么算我们另外再谈喵。",
    "LOC_DIPLO_MAKE_PEACE_AI_ACCEPT_DEAL_LEADER_NEKO_ANY": "停战可以，鱼干拿来就行，其余的我不计较喵。",
    "LOC_DIPLO_MAKE_PEACE_AI_REFUSE_DEAL_LEADER_NEKO_ANY": "这点就想收场？我还饿着呢，至少添一篓青花鱼再说喵。",
    "LOC_DIPLO_DEFEAT_FROM_AI_LEADER_NEKO_ANY": "这单亏大了，钱包我还给你，鱼干就当医药费了喵。",
    "LOC_DIPLO_OPEN_BORDERS_FROM_AI_LEADER_NEKO_ANY": "让我的人过去嘛，路上的东西随便看看，过路费好商量喵。",
    "LOC_DIPLO_ACCEPT_OPEN_BORDERS_FROM_HUMAN_LEADER_NEKO_ANY": "进吧进吧，别碰鱼篓就行，其余地方随你逛喵。",
    "LOC_DIPLO_REJECT_OPEN_BORDERS_FROM_HUMAN_LEADER_NEKO_ANY": "今天不接待闲人，我正忙着晒太阳和数钱，改天吧喵。",
    "LOC_DIPLO_MAKE_ALLIANCE_FROM_AI_LEADER_NEKO_ANY": "长期合作？那不就是一起分鱼干嘛，我最擅长这个了，成交喵。",
    "LOC_DIPLO_ACCEPT_MAKE_ALLIANCE_FROM_HUMAN_LEADER_NEKO_ANY": "签了！喏，这是回礼，一条顶好的青花鱼，别弄丢了喵。",
    "LOC_DIPLO_REJECT_MAKE_ALLIANCE_FROM_HUMAN_LEADER_NEKO_ANY": "同盟还早啦，先把上次的鱼干结了，我们再谈正事喵。",
    "LOC_DIPLO_FIRST_MEET_NEAR_INITIATOR_POSITIVE_LEADER_NEKO_ANY": "离得近好呀，串门顺路，有好吃的也能趁热送过来喵。",
    "LOC_DIPLO_FIRST_MEET_NO_MANS_INFO_EXCHANGE_LEADER_NEKO_ANY": "把你的地盘说说嘛，我拿六分街的秘密跟你换，保证不亏喵。",
    "LOC_DIPLO_FIRST_MEET_VISIT_RECIPIENT_LEADER_NEKO_ANY": "想来参观？可以呀，参观费嘛……你先猜猜看喵。",
    "LOC_DIPLO_WARNING_TOO_MANY_TROOPS_NEAR_ME_LEADER_NEKO_ANY": "你在我门口摆这么多人，是来谈事，还是来让我伸爪子的？说清楚喵。",
    "LOC_DIPLO_DELEGATION_FROM_AI_LEADER_NEKO_ANY": "狡兔屋的使团到了，带了一篓青花鱼当见面礼，回礼的行情你懂的喵。",
    "LOC_DIPLO_KUDO_EXIT_LEADER_NEKO_ANY": "你这人挺有意思的，下次好玩的委托优先给你，报酬照旧另算喵。",
    "LOC_DIPLO_WARNING_EXIT_LEADER_NEKO_ANY": "又不带鱼，又不带好玩的，还想让我给好脸色？想得美喵。",
    "LOC_DIPLO_KUDO_LEADER_NEKO_REASON_ANY": "（改良了最多海洋资源、鱼篓从不空着的家伙）",
    "LOC_DIPLO_WARNING_LEADER_NEKO_REASON_ANY": "（只改良陆地资源、鱼篓里一条鱼都没有的家伙）",
    "LOADING_INFO_LEADER_NEKO": "猫宫·又奈，狡兔屋好奇心最盛的雇员。两条尾巴、两把匕首，还有一只永远看不住的钱包；再危险的空洞也敢往里钻，只为看看那边有什么。她曾在街头的老帮派里被当作自家孩子养大，又为了想不明白的事独自出走，直到六分街一间不大的办公室给了她一个能回去的地方。从今往后，轮到您来陪她把那条「最好吃的青花鱼」，一单一单地找下去——请记得看好自己的钱包。",
    "LOC_AGENDA_NEKO_NAME": "大青花鱼",
    "LOC_AGENDA_NEKO_DESCRIPTION": "喜欢改良最多海洋资源的文明；讨厌只改良陆地资源的文明。",
    "LOC_TRAIT_LEADER_NEKO_NAME": "刃爪强袭",
    "LOC_TRAIT_LEADER_NEKO_DESCRIPTION": "《刃爪强袭》[NEWLINE]《猎鸟技巧》：所有单位无视控制区，城市无法被围攻。[NEWLINE]《猫鼠游戏》：单位战斗时，若自身攻击力高于敌人，则额外 +5 [ICON_Strength] 战斗力。[NEWLINE]《好奇的左尾》：鱼资源被改良后，额外 +2 [ICON_Food] 食物、+2 [ICON_Amenities] 宜居度、+1 [ICON_Culture] 文化值；水域单元格能为区域提供标准的相邻加成；水域单元格每过一个时代便 +2 [ICON_Food] 食物、+1 [ICON_Production] 生产力、+1 [ICON_Science] 科技值、+1 [ICON_Culture] 文化值。[NEWLINE]《磨爪》：使用 [ICON_Gold] 金币购买军事单位时获得 25% 折扣；军事单位获得的经验值 +25%。[NEWLINE]《幸运的右尾》：建造港口及其中的建筑时 +50% [ICON_Production] 生产力加成；拥有港口的城市所有水域单元格 +1 [ICON_Production] 生产力，所有区域 +1 [ICON_Food] 食物 +2 [ICON_Production] 生产力；拥有港口的城市使用 [ICON_Gold] 金币购买平民单位时价格减半。[NEWLINE]《捕食者血统》：军事单位击杀敌人时，有 50% 概率把敌人转化为建造者并俘获；建造者处于港口区域时，能够消耗自身剩余劳动力为城市生产推进进度，每消耗一点劳动力便推进 5%。",
}
EN.update(NEKO_EN)
ZH.update(NEKO_ZH)

# 星徽·比利·奇德定稿文本（2026-12-28 用户确认）：
# 领袖百科 11 + 外交台词 35 + 议程文本 2；议程机制见 §30b/§30c。
STARBILLY_EN = {
    "LOC_PEDIA_LEADERS_PAGE_LEADER_STARBILLY_TITLE": "Starlight - Billy Kid",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_STARBILLY_SUBTITLE": "The Cunning Hares' Starlight Knight · Riding my beloved little motorbike · Hopefully Boss Nicole won't hit me",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_STARBILLY_QUOTE": "The Starlight Knight doesn't pick his stage. An alley, a rooftop, some corner nobody else will go to—call out once, and this great one will be there.",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_STARBILLY_CHAPTER_CAPSULE_BODY": "Starlight - Billy Kid is that loud, pose-loving fixture of Sixth Street who prizes looking cool above winning. He once wore the red scarf of Calydon out beyond the city limits, and built a name that made rivals flinch before a fight began. When the crew scattered, the scarf went to the bottom of a box, and he learned to be someone people could lean on in ordinary days. Now the white fur collar is up again and the red scarf is back around his neck—not to become anyone's legend again, but because somebody has to stand in front of the dreams other people laughed at.",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_STARBILLY_CHAPTER_DETAILED_BODY": "He doesn't look much like the hero people imagine: he loves a compliment, finds a camera before anyone else and strikes a pose, and if you look twice he'll say 'this great one' twice as loud. But the moment someone is truly cornered, all the jokes fold away. The hand he holds out is steady; the shoulder he puts in front does not move. Ask him why, and he'll tilt his head and say: if I don't do this, I won't be able to look at myself in the mirror and call it cool. The Starlight Knight's rules are simple in his keeping—someone has to guard the dreams people laugh at, and whoever walks in front doesn't get to leave the crew behind. He doesn't promise he's always right. He only promises that when his turn comes to stand, he won't hide.",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_STARBILLY_CHAPTER_HISTORY_PARA_1": "Out in the wind and dust beyond the city, there was once a biker crew called Calydon. People there said the one thing you didn't want to cross wasn't the lead bike—it was that red scarf snapping in the wind. Young Billy Kid wore it. He won many hard fights others wouldn't touch, and his name was repeated louder and louder until it became a title that made rivals flinch before a fight began. People only saw how well those three words 'red scarf' worked; few stopped to ask whether the young man pushed out in front of that name wanted to be a fine weapon, or something else.",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_STARBILLY_CHAPTER_HISTORY_PARA_2": "Then Calydon fell apart. Some left, some stayed, and the wind slowly filled in the tire tracks. The red scarf did not follow him straight into Sixth Street; it was folded and buried at the bottom of a trunk. Old-timers still brought up the red scarf now and then, and when he heard it he let the subject slide. It wasn't that he didn't miss it. He simply knew, better than most, that being feared and being trusted are not the same thing. You don't prove yourself a hero by making other people shake.",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_STARBILLY_CHAPTER_HISTORY_PARA_3": "Sixth Street took him in. Nobody here asked who the old scarf used to belong to, or expected him to be a loaded gun at all hours. He took jobs, insisted on covering the bill, gave his old comics the most prominent spot on the shelf, and stuck his head out whenever a neighbor called his name. He took the small days seriously: finding stray cats, standing in for a regular when trouble came around, tipping his umbrella toward somebody else in a downpour. The Starlight Knight show still played in reruns on TV, and he slowly understood that hero stories don't have only one opening scene.",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_STARBILLY_CHAPTER_HISTORY_PARA_4": "Then one day he dug that red scarf back out of the trunk. Some thought it was just a flashier outfit, a bid for the spotlight again. He didn't rush to explain; he just lowered his head and pulled the knot tight, the white collar lifting in the wind like a flag that had finally decided to unfurl. Only people who knew him very well could tell: he wasn't trying to be the undefeated champion again, or settle a score with an old name. He had walked through enough long nights to know that when someone is waiting in the dark for a hand, you can't always count on the hero on TV to arrive in time.",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_STARBILLY_CHAPTER_HISTORY_PARA_5": "To him, the Starlight Knight was never just a pretty slogan. He knew he was playful, a show-off, sometimes got his own lines wrong, and knew that the word 'cool' couldn't stop a hard fight. Yet whenever someone needed to clear a path, take a hit, or be the first to step out while everyone else went quiet, he'd straighten his red scarf or strike a pose that only he considered ten out of ten. And once the pose was done, the real work never got left behind. To him, courage wasn't having no fear. It was standing where you belonged with sweaty palms and your heart pounding.",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_STARBILLY_CHAPTER_HISTORY_PARA_6": "Ask him why he has to shout such a long opening speech before every entrance, and he'll probably clear his throat and perform the whole thing on the spot, then rush the ending because he ran out of time. But ask what he's actually guarding, and he'll think it over in earnest before giving a very ordinary answer: the things people still choose to believe in after they've been laughed at, the dreams still quietly held tight after being called impractical, and the people he promised to walk home with. As for whether the name 'Starlight - Billy Kid' sounds impressive enough—he's long since made up his mind. A name is only a button on the outside of a cape. What matters is whether you dare put the cape on when the wind rises.",
    "LOC_DIPLO_FIRST_MEET_LEADER_STARBILLY_ANY": "Easy, easy—I'm just a Starlight Knight passing through. Wait, does that sound too old-fashioned? ...Eh, it's cool enough. So—anything this great one can help you with?",
    "LOC_DIPLO_FIRST_MEET_NEAR_INITIATOR_POSITIVE_LEADER_STARBILLY_ANY": "Living close is handy. Somebody shouts down any alley and this great one can hop a wall and be there—with a much cooler landing, obviously.",
    "LOC_DIPLO_FIRST_MEET_NO_MANS_INFO_EXCHANGE_LEADER_STARBILLY_ANY": "Word for word, fair trade. But let's get one thing straight: this great one only trades information that can actually help. Other people's private affairs aren't bargaining chips.",
    "LOC_DIPLO_FIRST_MEET_VISIT_RECIPIENT_LEADER_STARBILLY_ANY": "A tour? Sure, keep up. This great one will show you around personally. You'd better pay attention—an offer like this doesn't come often.",
    "LOC_DIPLO_GREETING_LEADER_STARBILLY_ANY": "Right on time—this great one just finished striking a pose. Business first. The cool part comes at the end.",
    "LOC_DIPLO_DELEGATION_FROM_AI_LEADER_STARBILLY_ANY": "The Cunning Hares delegation has arrived. Relax, this great one didn't come to wreck the place—though I admit the outfit gives that impression. We brought some good faith and a pair of ears. You first.",
    "LOC_DIPLO_DECLARE_FRIEND_FROM_AI_LEADER_STARBILLY_ANY": "What this great one likes about you is how you act: you don't back down when it's time to stand up, and you keep the people beside you safe. That's a cool way to be. Worth a friendship.",
    "LOC_DIPLO_ACCEPT_DECLARE_FRIEND_FROM_HUMAN_LEADER_STARBILLY_ANY": "Ha, good taste! Then we're friends. Just so we're clear: this great one doesn't care about rank or show. I only care whether you'll still stand in the right place next time.",
    "LOC_DIPLO_REJECT_DECLARE_FRIEND_FROM_HUMAN_LEADER_STARBILLY_ANY": "Friendship isn't something you shake hands on today and use as a human shield tomorrow. When you care more about the people around you than your own pride, come talk to this great one again.",
    "LOC_DIPLO_DECLARE_WAR_FROM_AI_LEADER_STARBILLY_ANY": "You've crossed a line you shouldn't have. This great one isn't going to stand here lecturing you—but when someone needs protecting, I won't give up one step. Get ready.",
    "LOC_DIPLO_DECLARE_WAR_FROM_HUMAN_LEADER_STARBILLY_ANY": "You want a fight? Fine, this great one accepts. But dragging innocent people into it? That's not cool. You want to fight, come at me.",
    "LOC_DIPLO_DENOUNCE_FROM_AI_LEADER_STARBILLY_ANY": "This great one thought you were just hard to get along with. Turns out you can step on the weak and laugh while you do it. Even the villains in the old shows would be embarrassed by that script.",
    "LOC_DIPLO_DENOUNCE_FROM_HUMAN_LEADER_STARBILLY_ANY": "Denounce this great one? Go ahead. But don't expect me to toss aside the people I promised to protect just so you'll like me. That's not how this great one's story goes.",
    "LOC_DIPLO_WARNING_TOO_MANY_TROOPS_NEAR_ME_LEADER_STARBILLY_ANY": "Bringing this many people to this great one's doorstep—are you here to talk, or to watch me warm up? State your business clearly, so nobody has to lose face.",
    "LOC_DIPLO_MAKE_DEAL_AI_ACCEPT_DEAL_LEADER_STARBILLY_ANY": "Deal. Now that the price is settled, this great one will get every last thing done—not because I like you, but because it's the cool thing to do.",
    "LOC_DIPLO_MAKE_DEAL_AI_REFUSE_DEAL_LEADER_STARBILLY_ANY": "This great one doesn't take that offer. It's not about the money. If I did this your way, I wouldn't be able to look at this face in the mirror.",
    "LOC_DIPLO_MAKE_DEAL_AI_ADJUST_DEAL_LEADER_STARBILLY_ANY": "Sweeten it a little. Leave us both a way to walk away with some dignity. Don't make this great one feel bad about taking the job.",
    "LOC_DIPLO_ACCEPT_MAKE_DEAL_FROM_AI_LEADER_STARBILLY_ANY": "Fine, we'll do it your way. Don't keep this great one up all night rereading the contract. What we agreed on, you'd better deliver.",
    "LOC_DIPLO_REJECT_MAKE_DEAL_FROM_AI_LEADER_STARBILLY_ANY": "Your price is a bet that this great one has no other choice. Too bad—what I never run short of is the guts to stand up and walk away.",
    "LOC_DIPLO_AI_ACCEPT_DEMAND_LEADER_STARBILLY_ANY": "Take it. Don't get the wrong idea: this great one isn't afraid of you. I just don't want anyone caught in the middle over something this small. Remember who did you the favor.",
    "LOC_DIPLO_AI_REFUSE_DEMAND_LEADER_STARBILLY_ANY": "You want it for nothing? Then you'd better have a reason that could convince this great one. Wearing that 'I'm entitled to it' face won't get you anything of the Starlight Knight's.",
    "LOC_DIPLO_MAKE_PEACE_FROM_AI_LEADER_STARBILLY_ANY": "Keep this up and only more people who never asked to be here will get hurt. This great one is stopping first. Don't call it surrender. Call it finally figuring things out.",
    "LOC_DIPLO_MAKE_PEACE_AI_ACCEPT_DEAL_LEADER_STARBILLY_ANY": "A truce? Fine. Now put the weapons down, and we'll have a proper talk about making things right for the people caught in it.",
    "LOC_DIPLO_MAKE_PEACE_AI_REFUSE_DEAL_LEADER_STARBILLY_ANY": "You call that peace? This great one has no interest in finishing a sloppy performance with you. Go write up something that at least looks like a real offer.",
    "LOC_DIPLO_DEFEAT_FROM_AI_LEADER_STARBILLY_ANY": "...This round goes to you. Don't make that face. Heroes fall on their backsides too. As long as you can still stand up, the next round isn't over.",
    "LOC_DIPLO_OPEN_BORDERS_FROM_AI_LEADER_STARBILLY_ANY": "Coming through. This great one is only taking a look around. If somebody happens to need a hand, I don't mind helping.",
    "LOC_DIPLO_ACCEPT_OPEN_BORDERS_FROM_HUMAN_LEADER_STARBILLY_ANY": "Welcome, welcome. Look around all you like. Just don't go rummaging through the display cabinet—those are this great one's most prized possessions.",
    "LOC_DIPLO_REJECT_OPEN_BORDERS_FROM_HUMAN_LEADER_STARBILLY_ANY": "Not today. Someone inside is resting, and this great one has to watch the door for them. I'll invite you another day.",
    "LOC_DIPLO_MAKE_ALLIANCE_FROM_AI_LEADER_STARBILLY_ANY": "An alliance? So when somebody pushes you around, this great one steps in; and when I turn around, you don't pretend not to see? Sounds pretty cool. You in?",
    "LOC_DIPLO_ACCEPT_MAKE_ALLIANCE_FROM_HUMAN_LEADER_STARBILLY_ANY": "Signed! From now on, whoever touches you answers to this great one's—wait, no. Answers to the Starlight Knight. Don't worry, you can borrow the name.",
    "LOC_DIPLO_REJECT_MAKE_ALLIANCE_FROM_HUMAN_LEADER_STARBILLY_ANY": "An alliance isn't posing for a photo together. When the punches start coming and you don't step back, then come talk to this great one.",
    "LOC_DIPLO_KUDO_EXIT_LEADER_STARBILLY_ANY": "You don't drag your feet, and you take commitments seriously. These days, people who put 'I keep my word' into their actions instead of just their mouth? Not many. That's cool.",
    "LOC_DIPLO_WARNING_EXIT_LEADER_STARBILLY_ANY": "Sweet words from the mouth, then shoving somebody else out front to take the hit. This great one doesn't mind an enemy who comes at me straight. That particular trick is what I can't stand.",
    "LOC_DIPLO_KUDO_LEADER_STARBILLY_REASON_ANY": "(Someone who shields the weak, keeps their word, and gets back up with a grin)",
    "LOC_DIPLO_WARNING_LEADER_STARBILLY_REASON_ANY": "(Someone who steps on others and laughs at their dreams)",
    "LOC_AGENDA_STARBILLY_NAME": "A Joyride Through Industry",
    "LOC_AGENDA_STARBILLY_DESCRIPTION": "Likes civilizations that build the most Industrial Zones; dislikes civilizations that show no interest in Industrial Zones.",
    "LOC_TRAIT_LEADER_STARBILLY_NAME": "Knight's Flying Kick",
    "LOC_TRAIT_LEADER_STARBILLY_DESCRIPTION": "Knight's Flying Kick[NEWLINE]Hero's Entrance: After you establish your capital, gain the special unit Starlight - Billy Kid: 4 [ICON_Movement] Movement, 20 [ICON_Strength] Melee Strength, 25 [ICON_Ranged] Ranged Strength, and 1 [ICON_Range] Range; when killed, it retains 1 HP and retreats to your capital; +1 [ICON_Strength] Combat Strength for each technology completed. This unit uses the Light Cavalry promotion class.[NEWLINE]Wasteland Automaton: Desert tiles gain +3 [ICON_Production] Production, +2 [ICON_Food] Food, and +1 [ICON_Faith] Faith.[NEWLINE]Chivalry: Military units suffer no [ICON_Strength] Combat Strength penalty when damaged.[NEWLINE]Judgment Primer: Units gain +10 [ICON_Strength] Combat Strength when fighting units that follow a different religion or no religion at all.[NEWLINE]Radiant Armament: Units can be promoted using [ICON_Gold] Gold. The first Gold promotion costs twice the unit's required Promotion XP; each subsequent promotion purchased this way doubles the Gold cost.[NEWLINE]Starlight Knight: After you found a religion, all units gain +1 [ICON_Movement] Movement. The special unit Starlight - Billy Kid knocks enemy units back into the tile behind them each time it attacks; if the knocked-back enemy unit cannot retreat, it takes an additional 50% damage from Starlight - Billy Kid.",
}
STARBILLY_ZH = {
    "LOC_PEDIA_LEADERS_PAGE_LEADER_STARBILLY_TITLE": "星徽·比利·奇德",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_STARBILLY_SUBTITLE": "狡兔屋的星徽骑士 ·骑上我心爱的小摩托 · 希望妮可老大不要打我",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_STARBILLY_QUOTE": "「星徽骑士不挑舞台。巷口、天台、没人肯去的角落——只要有人喊一声，本大爷就到。」",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_STARBILLY_CHAPTER_CAPSULE_BODY": "星徽·比利·奇德，六分街那个爱摆姿势、嗓门很大的家伙，也是把“帅”看得比输赢更重的人。他曾系着外环卡吕冬的红围巾，闯出过让对手先怯三分的名声；后来队伍散了，红围巾被收进箱底，他也学会了在平凡日子里做一个被人需要的人。如今白毛领重新扬起，红围巾又回到颈间——不是为再当谁的传说，只因有些被笑话过的梦，总得有人站在前头守着。",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_STARBILLY_CHAPTER_DETAILED_BODY": "他看上去不太像人们想象中的英雄：爱听夸奖，听见镜头响会比谁都先摆好姿势；被人多看两眼，就忍不住把“本大爷”三个字说得更响。可只要真有人被逼到墙角，那些弯弯绕绕的玩笑就会忽然收起来。伸出去的手很稳，挡在前面的肩膀也不会挪。问他为什么，他大概会歪着头说：这事不做，回头照镜子会觉得不够帅。星徽骑士的规矩在他这里并不复杂——被嘲笑的梦要有人守，走在前头的人不能回头把同伴落下。他不保证自己永远正确，但轮到他站出来的时候，他不会躲。",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_STARBILLY_CHAPTER_HISTORY_PARA_1": "外环的风沙里，曾有一支叫卡吕冬的车队。那里的人说，最不好惹的不是车头，而是那条迎风飘的红围巾。年轻的比利·奇德就系着它。他打赢过许多旁人不敢接的硬仗，名字被越传越响，最后传成一个让对手先怯三分的名号。人们只看见“红围巾”三个字有多管用，却很少有人问过，那个被推在名字前头的年轻人，究竟想成为一把好用的枪，还是别的什么。",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_STARBILLY_CHAPTER_HISTORY_PARA_2": "后来，卡吕冬散了。有人离开，有人留下，风把车辙一点点填平。那条红围巾没有立刻跟他走进六分街，而是被叠好压在箱子最底下。外头的人偶尔还提起“红围巾”的旧事，他听见了也不接话，只把话题岔到别处。不是不怀念，只是他比谁都清楚：被害怕和被相信不是一回事；要当英雄，不能靠别人发抖来证明。",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_STARBILLY_CHAPTER_HISTORY_PARA_3": "六分街收留了他。这里没人追问一条旧围巾曾经属于谁，也没人要求他随时像一把上了膛的枪。他接活、抢着付账、给旧漫画摆最显眼的位置，听见街坊喊一声就探头出来。他把这些琐碎日子过得很认真：帮人找回走丢的猫，替熟客顶过麻烦，在暴雨里把伞往别人那边偏。星徽骑士的戏还在电视里重播，而他慢慢明白，英雄故事从来不止一种开场。",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_STARBILLY_CHAPTER_HISTORY_PARA_4": "再后来，他从箱底翻出了那条红围巾。有人以为那不过是一身更威风的行头，是为了再次出风头；他也没急着解释，只低头把结系紧，白毛领叫风掀起来，像一面终于肯展开的旗。只有极熟的人看得出，他这次不为当回常胜冠军，也不为向旧名字讨个说法。他只是走过足够长的夜路，知道有人在暗处等人拉一把的时候，不能总指望电视里的英雄及时赶到。",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_STARBILLY_CHAPTER_HISTORY_PARA_5": "星徽骑士在他这里，不是一句永远漂亮的口号。他知道自己贪玩、爱现，偶尔还会把台词念错，也知道“帅”这个字挡不住一场硬仗。可每逢要有人让路、要有人挡一下、要有人在所有人都沉默时装作毫不紧张地走出来，他还是会先把红围巾理好，或者先摆一个只有他自己觉得满分的姿势。等姿势摆完，正事也绝不会落下。对他来说，勇敢不是从不害怕，而是手心冒了汗，仍然站在该站的位置上。",
    "LOC_PEDIA_LEADERS_PAGE_LEADER_STARBILLY_CHAPTER_HISTORY_PARA_6": "若有人非要问他，每次出场前为什么要喊那么长一串开场白，他大概会清清嗓子当场再演一遍，再因为超时匆匆收尾。可若问他在守着什么，他反而会认真想一会儿，然后给出一个再普通不过的回答：那些笑过之后还愿意相信的东西，那些被说不切实际却仍有人偷偷攥在手里的梦，还有约好了要一起回家的人。至于“星徽·比利·奇德”这个名字够不够响——他早就想通了，名字不过是披风外面的扣子，真正要紧的，是风来时敢不敢把披风披上。",
    "LOC_DIPLO_FIRST_MEET_LEADER_STARBILLY_ANY": "「别紧张，只是路过的星徽骑士——等等，这句是不是太老套了？……算了，帅就行。你这边有什么需要帮忙的吗？」",
    "LOC_DIPLO_FIRST_MEET_NEAR_INITIATOR_POSITIVE_LEADER_STARBILLY_ANY": "「住得近好啊，哪条巷子里有人喊一声，本大爷翻个墙就能赶到——顺便还能挑个帅点的落地姿势。」",
    "LOC_DIPLO_FIRST_MEET_NO_MANS_INFO_EXCHANGE_LEADER_STARBILLY_ANY": "「拿消息换消息，公平。不过先说好，本大爷只换能帮上忙的情报，不拿谁的家底出来当筹码。」",
    "LOC_DIPLO_FIRST_MEET_VISIT_RECIPIENT_LEADER_STARBILLY_ANY": "「想参观？行，跟紧点。本大爷亲自带路，你可得认真看——这种机会可不常有。」",
    "LOC_DIPLO_GREETING_LEADER_STARBILLY_ANY": "「来得正好，本大爷刚把姿势摆好。先谈正事，耍帅的部分留到最后再讲。」",
    "LOC_DIPLO_DELEGATION_FROM_AI_LEADER_STARBILLY_ANY": "「狡兔屋的使团到了。别紧张，本大爷今天不是来砸场的——虽然这身打扮确实很像。我们带了点诚意，也带了耳朵，你先说。」",
    "LOC_DIPLO_DECLARE_FRIEND_FROM_AI_LEADER_STARBILLY_ANY": "「本大爷看上的是你做事的样子：该站出来时不往后缩，身边人也护得牢牢的。这种帅法，值得交个朋友。」",
    "LOC_DIPLO_ACCEPT_DECLARE_FRIEND_FROM_HUMAN_LEADER_STARBILLY_ANY": "「哈哈，有眼光！那以后就是朋友了。事先声明，本大爷交朋友不看身份排场，只看你下次还敢不敢站对地方。」",
    "LOC_DIPLO_REJECT_DECLARE_FRIEND_FROM_HUMAN_LEADER_STARBILLY_ANY": "「朋友不是今天握手、明天就能拿来挡枪的东西。等你真把身边人看得比自己那点面子重，再来找本大爷聊。」",
    "LOC_DIPLO_DECLARE_WAR_FROM_AI_LEADER_STARBILLY_ANY": "「你踩到不该踩的底线了。本大爷不站在这儿跟你讲大道理——但有人要被护住的时候，我一步都不会让。准备好吧。」",
    "LOC_DIPLO_DECLARE_WAR_FROM_HUMAN_LEADER_STARBILLY_ANY": "「想动手？行，本大爷奉陪。不过把不相干的人牵连进来，可就不帅了。你要打，就冲着我来。」",
    "LOC_DIPLO_DENOUNCE_FROM_AI_LEADER_STARBILLY_ANY": "「本大爷原以为你只是不好相处，没想到你把弱者当垫脚石还能笑得出来。这种戏码，连反派都嫌难看。」",
    "LOC_DIPLO_DENOUNCE_FROM_HUMAN_LEADER_STARBILLY_ANY": "「谴责本大爷？随你。可别指望我为了让你顺眼，就把该护的人丢在身后——那不是本大爷的戏路。」",
    "LOC_DIPLO_WARNING_TOO_MANY_TROOPS_NEAR_ME_LEADER_STARBILLY_ANY": "「带这么多人到本大爷门口，是来谈事，还是想看我热身？先把来意说明白，别让大伙都下不了台。」",
    "LOC_DIPLO_MAKE_DEAL_AI_ACCEPT_DEAL_LEADER_STARBILLY_ANY": "「成交。价钱谈妥了，答应的事本大爷一件不少地办到——这跟喜不喜欢你没关系，跟帅不帅有关系。」",
    "LOC_DIPLO_MAKE_DEAL_AI_REFUSE_DEAL_LEADER_STARBILLY_ANY": "「这条件本大爷不接。不是嫌钱少，是照你这么办，回头照镜子都觉得这张脸没法要。」",
    "LOC_DIPLO_MAKE_DEAL_AI_ADJUST_DEAL_LEADER_STARBILLY_ANY": "「再添一点，给彼此都留个下台的位置。别让本大爷觉得这单接得不痛快。」",
    "LOC_DIPLO_ACCEPT_MAKE_DEAL_FROM_AI_LEADER_STARBILLY_ANY": "「行，就按这个来。你可别让本大爷回去翻合同翻到失眠——说好的事，就好好做到。」",
    "LOC_DIPLO_REJECT_MAKE_DEAL_FROM_AI_LEADER_STARBILLY_ANY": "「你开的价，是在赌本大爷没得选。可惜了，本大爷最不缺的就是站起来走人的勇气。」",
    "LOC_DIPLO_AI_ACCEPT_DEMAND_LEADER_STARBILLY_ANY": "「拿去。别误会，本大爷不是怕你，只是不想为这点东西让谁在中间为难。记住这份面子是谁给的。」",
    "LOC_DIPLO_AI_REFUSE_DEMAND_LEADER_STARBILLY_ANY": "「想白拿？你总得有个能说服本大爷的理由。光靠摆出这副理所当然的脸，可换不来星徽骑士的东西。」",
    "LOC_DIPLO_MAKE_PEACE_FROM_AI_LEADER_STARBILLY_ANY": "「再打下去，受伤的只会是更多不该被卷进来的人。本大爷先收手。这不算认输，算我想明白了。」",
    "LOC_DIPLO_MAKE_PEACE_AI_ACCEPT_DEAL_LEADER_STARBILLY_ANY": "「停战？好。把武器放下之后，再好好谈谈怎么补偿那些被波及的人。」",
    "LOC_DIPLO_MAKE_PEACE_AI_REFUSE_DEAL_LEADER_STARBILLY_ANY": "「这种条件也叫和平？本大爷没兴趣陪你把一场糊弄演完。回去重新拟一份像样的。」",
    "LOC_DIPLO_DEFEAT_FROM_AI_LEADER_STARBILLY_ANY": "「……这局是本大爷输了。别摆出那种表情，英雄也有摔跤的时候。只要还站得起来，下一场就还没完。」",
    "LOC_DIPLO_OPEN_BORDERS_FROM_AI_LEADER_STARBILLY_ANY": "「借个道。本大爷只是路过看看，要是碰巧有人需要帮忙，也不介意顺手管一管。」",
    "LOC_DIPLO_ACCEPT_OPEN_BORDERS_FROM_HUMAN_LEADER_STARBILLY_ANY": "「欢迎。随便看，别乱翻收藏柜就行——那里面的宝贝，可都是本大爷的命根子。」",
    "LOC_DIPLO_REJECT_OPEN_BORDERS_FROM_HUMAN_LEADER_STARBILLY_ANY": "「今天不方便。屋里有人在休息，本大爷得替他们看着门，改天再请你来。」",
    "LOC_DIPLO_MAKE_ALLIANCE_FROM_AI_LEADER_STARBILLY_ANY": "「同盟？就是以后你被人欺负，本大爷替你出头；本大爷回头，你也别装作没看见——听起来很帅，干不干？」",
    "LOC_DIPLO_ACCEPT_MAKE_ALLIANCE_FROM_HUMAN_LEADER_STARBILLY_ANY": "「签了！以后谁敢动你，先问过本大爷的——不对，先问过星徽骑士的名号。放心吧，这名字借你用。」",
    "LOC_DIPLO_REJECT_MAKE_ALLIANCE_FROM_HUMAN_LEADER_STARBILLY_ANY": "「同盟不是一起拍照摆姿势。真到了要挨打的时候不后退，再来跟本大爷谈这个。」",
    "LOC_DIPLO_KUDO_EXIT_LEADER_STARBILLY_ANY": "「你做事不拖泥带水，答应过的事也放在心上。这年头，肯把“说到做到”写在行动里的人，不多，挺帅的。」",
    "LOC_DIPLO_WARNING_EXIT_LEADER_STARBILLY_ANY": "「嘴上说得漂亮，转头就把旁人推到前头挨着。本大爷不讨厌明着来的对手，最看不上的就是这一套。」",
    "LOC_DIPLO_KUDO_LEADER_STARBILLY_REASON_ANY": "（会把弱小护在身后、说了就做到、跌倒了还能笑着站起来的人）",
    "LOC_DIPLO_WARNING_LEADER_STARBILLY_REASON_ANY": "（拿旁人当垫脚石、还把别人的梦想当笑话的人）",
    "LOC_AGENDA_STARBILLY_NAME": "小摩托的工业巡礼",
    "LOC_AGENDA_STARBILLY_DESCRIPTION": "喜欢拥有最多工业区的文明；讨厌不关注工业区的文明。",
    "LOC_TRAIT_LEADER_STARBILLY_NAME": "骑士飞踢",
    "LOC_TRAIT_LEADER_STARBILLY_DESCRIPTION": "《骑士飞踢》[NEWLINE]《英雄登场》：建立首都后获得特殊单位“星徽·比利”：4 [ICON_Movement] 移动力、20 [ICON_Strength] 近战攻击力、25 [ICON_Ranged] 远程攻击力、1 [ICON_Range] 射程；被击杀时保留 1 点体力值并撤退至首都；每完成一项科技，+1 [ICON_Strength] 战斗力。该单位走轻骑兵晋升路线。[NEWLINE]《荒原机兵》：沙漠单元格 +3 [ICON_Production] 生产力、+2 [ICON_Food] 食物、+1 [ICON_Faith] 信仰。[NEWLINE]《骑士精神》：军事单位受伤后不会受到 [ICON_Strength] 战斗力减益。[NEWLINE]《审判底火》：单位与信仰不同宗教或没有宗教信仰的单位战斗时，+10 [ICON_Strength] 战斗力。[NEWLINE]《辉光武装》：可使用 [ICON_Gold] 金币为单位完成晋升；首次花费为该单位本次晋升所需经验值的 2 倍，此后每次以此方式晋升时所需金币翻倍。[NEWLINE]《星徽骑士》：创立宗教后，所有单位 +1 [ICON_Movement] 移动力。特殊单位“星徽·比利”每次进攻时都会将敌方单位击退到其后方的单元格；若被击退的敌方单位无法后退，则额外受到星徽·比利 50% 的伤害。",
}
EN.update(STARBILLY_EN)
ZH.update(STARBILLY_ZH)


# 《增压强化弹》战斗预览来源文本（ModifierStrings Preview 引用）
EN['LOC_MOD_GH_SIEGE_STRENGTH_BASE_PREVIEW'] = '+{1_Amount} [ICON_Strength] Combat Strength (Supercharged Shells)'
EN['LOC_MOD_GH_SIEGE_STRENGTH_MACH_PREVIEW'] = '+{1_Amount} [ICON_Strength] Combat Strength (Supercharged Shells, Machinery)'
ZH['LOC_MOD_GH_SIEGE_STRENGTH_BASE_PREVIEW'] = '+{1_Amount} [ICON_Strength] 战斗力（增压强化弹）'
ZH['LOC_MOD_GH_SIEGE_STRENGTH_MACH_PREVIEW'] = '+{1_Amount} [ICON_Strength] 战斗力（增压强化弹·机械）'

# 《侵蚀能量场》战斗预览来源文本（ModifierStrings Preview 引用）
EN['LOC_MOD_GH_EROSIVE_STRENGTH_PREVIEW'] = '{1_Amount} [ICON_Strength] Combat Strength (Erosive Energy Field)'
ZH['LOC_MOD_GH_EROSIVE_STRENGTH_PREVIEW'] = '{1_Amount} [ICON_Strength] 战斗力（侵蚀能量场）'

# 《游斗射术》战斗预览来源文本（ModifierStrings Preview 引用）
EN['LOC_MOD_GH_BILLY_RANGED_PREVIEW'] = '+{1_Amount} [ICON_Strength] Combat Strength (Running and Gunning)'
ZH['LOC_MOD_GH_BILLY_RANGED_PREVIEW'] = '+{1_Amount} [ICON_Strength] 战斗力（游斗射术）'

# 《猫鼠游戏》战斗预览来源文本（ModifierStrings Preview 引用）
# 《好奇的左尾》- 水域相邻加成的区域描述文本（ModifierArgument Description 引用）
EN['LOC_MOD_GH_NEKO_WATER_ADJ_SCIENCE'] = '+1 Science from adjacent Water tiles'
ZH['LOC_MOD_GH_NEKO_WATER_ADJ_SCIENCE'] = '相邻水域单元格 +1 科技值'
EN['LOC_MOD_GH_NEKO_WATER_ADJ_FAITH'] = '+1 Faith from adjacent Water tiles'
ZH['LOC_MOD_GH_NEKO_WATER_ADJ_FAITH'] = '相邻水域单元格 +1 信仰值'
EN['LOC_MOD_GH_NEKO_WATER_ADJ_PRODUCTION'] = '+1 Production from adjacent Water tiles'
ZH['LOC_MOD_GH_NEKO_WATER_ADJ_PRODUCTION'] = '相邻水域单元格 +1 生产力'
EN['LOC_MOD_GH_NEKO_WATER_ADJ_CULTURE'] = '+1 Culture from adjacent Water tiles'
ZH['LOC_MOD_GH_NEKO_WATER_ADJ_CULTURE'] = '相邻水域单元格 +1 文化值'

EN['LOC_MOD_GH_NEKO_CAT_AND_MOUSE_PREVIEW'] = '+{1_Amount} [ICON_Strength] Combat Strength (Cat and Mouse: stronger than the enemy)'
ZH['LOC_MOD_GH_NEKO_CAT_AND_MOUSE_PREVIEW'] = '+{1_Amount} [ICON_Strength] 战斗力（猫鼠游戏：战力高于敌人）'
EN['LOC_MOD_GH_NEKO_CAT_AND_MOUSE_BACK_PREVIEW'] = '{1_Amount} [ICON_Strength] Combat Strength (Cat and Mouse: enemy is stronger)'
ZH['LOC_MOD_GH_NEKO_CAT_AND_MOUSE_BACK_PREVIEW'] = '{1_Amount} [ICON_Strength] 战斗力（猫鼠游戏：敌强于己，抵消）'

# 《审判底火》战斗预览来源文本（ModifierStrings Preview 引用）
EN['LOC_MOD_GH_STARBILLY_JUDGMENT_PREVIEW'] = '+{1_Amount} [ICON_Strength] Combat Strength (Judgment Primer: opponent follows a different religion or no religion)'
ZH['LOC_MOD_GH_STARBILLY_JUDGMENT_PREVIEW'] = '+{1_Amount} [ICON_Strength] 战斗力（《审判底火》：对手信奉不同宗教或没有宗教信仰）'

# 《辉光武装》单位操作按钮与提示文本
EN['LOC_GH_RADIANT_ARMAMENT_NO_UNIT'] = 'Radiant Armament: Select an owned unit with a promotion tree to buy its next promotion with [ICON_Gold] Gold.'
ZH['LOC_GH_RADIANT_ARMAMENT_NO_UNIT'] = '《辉光武装》：选中己方拥有晋升树的单位后，可用 [ICON_Gold] 金币购买下一次晋升。'
EN['LOC_GH_RADIANT_ARMAMENT_READY'] = 'Radiant Armament: Spend {1} [ICON_Gold] Gold to gain the next promotion (full promotion XP: {2}; Gold multiplier: x{3}). Existing partial XP does not reduce the Gold cost. Click, then choose the promotion.'
ZH['LOC_GH_RADIANT_ARMAMENT_READY'] = '《辉光武装》：花费 {1} [ICON_Gold] 金币购买下一次晋升资格（升到下一级需 {2} 经验；本次金币倍率 x{3}）。已有零散经验不抵扣金币花费。点击后选择晋升。'
EN['LOC_GH_RADIANT_ARMAMENT_NOT_ENOUGH_GOLD'] = 'Radiant Armament: Need {1} [ICON_Gold] Gold for the next promotion (full promotion XP: {2}; Gold multiplier: x{3}). Treasury is short; existing partial XP does not reduce the cost.'
ZH['LOC_GH_RADIANT_ARMAMENT_NOT_ENOUGH_GOLD'] = '《辉光武装》：购买下一次晋升资格需要 {1} [ICON_Gold] 金币（升到下一级需 {2} 经验；本次金币倍率 x{3}）。国库不足；已有零散经验不抵扣花费。'
EN['LOC_GH_RADIANT_ARMAMENT_ALREADY_READY'] = 'Radiant Armament: This unit already has a promotion waiting. Use the normal promotion action instead.'
ZH['LOC_GH_RADIANT_ARMAMENT_ALREADY_READY'] = '《辉光武装》：该单位已有待选择的晋升，请直接使用原版晋升按钮。'
EN['LOC_GH_RADIANT_ARMAMENT_MAXED'] = 'Radiant Armament: This unit cannot gain further promotions.'
ZH['LOC_GH_RADIANT_ARMAMENT_MAXED'] = '《辉光武装》：该单位已达到最高晋升等级，无法继续购买。'
EN['LOC_GH_RADIANT_ARMAMENT_UNAVAILABLE'] = 'Radiant Armament: This unit cannot buy promotions with Gold.'
ZH['LOC_GH_RADIANT_ARMAMENT_UNAVAILABLE'] = '《辉光武装》：该单位不能通过金币购买晋升。'

# 《捕食者血统》港口劳动力按钮与提示文本
EN['LOC_GH_NEKO_PREDATOR_CHARGE_READY'] = 'Predator Bloodline: Spend 1 build charge to add {1} [ICON_Production] Production to "{2}" (5% of its total cost of {3} [ICON_Production]). Remaining build charges: {4}.'
ZH['LOC_GH_NEKO_PREDATOR_CHARGE_READY'] = '《捕食者血统》：消耗 1 点劳动力，为“{2}”推进 {1} [ICON_Production] 生产力（按其总成本 {3} [ICON_Production] 的 5% 计算）。剩余劳动力：{4}。'
EN['LOC_GH_NEKO_PREDATOR_CHARGE_NOT_HARBOR'] = 'Predator Bloodline: This Builder must stand on the tile of a Harbor district owned by one of your cities.'
ZH['LOC_GH_NEKO_PREDATOR_CHARGE_NOT_HARBOR'] = '《捕食者血统》：建造者必须站在己方城市所属港口区域所在的单元格上。'
EN['LOC_GH_NEKO_PREDATOR_CHARGE_NO_CHARGES'] = 'Predator Bloodline: This Builder has no build charges left.'
ZH['LOC_GH_NEKO_PREDATOR_CHARGE_NO_CHARGES'] = '《捕食者血统》：该建造者已没有剩余劳动力。'
EN['LOC_GH_NEKO_PREDATOR_CHARGE_NO_PRODUCTION'] = 'Predator Bloodline: The city that owns this Harbor has no active production.'
ZH['LOC_GH_NEKO_PREDATOR_CHARGE_NO_PRODUCTION'] = '《捕食者血统》：拥有该港口的城市当前没有正在进行的生产项目。'
EN['LOC_GH_NEKO_PREDATOR_CHARGE_UNAVAILABLE'] = 'Predator Bloodline: This ability is currently unavailable.'
ZH['LOC_GH_NEKO_PREDATOR_CHARGE_UNAVAILABLE'] = '《捕食者血统》：当前无法使用该能力。'

# 星徽·比利·奇德：独立第五领袖。领袖名单独登记；百科、外交与议程文本见上方 STARBILLY_*。
EN["LOC_LEADER_STARBILLY_NAME"] = "Starlight - Billy Kid"
ZH["LOC_LEADER_STARBILLY_NAME"] = "星徽·比利·奇德"
EN["LOC_LOADING_INFO_LEADER_STARBILLY"] = (
    "Starlight - Billy Kid, Sixth Street's lights are coming on again. "
    "You always say looking cool matters more than winning, yet whenever someone truly needs you, "
    "you tie that red scarf tight and step out in front. "
    "Start up that beloved little motorbike, bring the Cunning Hares along, and ride. "
    "Some may laugh at the dream you carry, but the Starlight Knight never picks his stage—"
    "as long as you keep charging forward, the people you shield will always have somewhere to come home to."
)
ZH["LOC_LOADING_INFO_LEADER_STARBILLY"] = (
    "星徽·比利，六分街的灯又亮起来了。"
    "你总说帅不帅比赢不赢更要紧，可每逢真有人需要你，你还是会先系紧红围巾，站到前面去。"
    "骑上心爱的小摩托，带上狡兔屋的伙伴出发吧。"
    "这条路也许会被人笑作不切实际的梦，但星徽骑士从不挑舞台——"
    "只要你还肯向前冲，被你护在身后的人，就永远有一个可以回去的地方。"
)

# 《英雄登场》专属单位显示键：名称与说明只取已定稿文本及定稿单位名。
EN["LOC_UNIT_GH_STARBILLY_HERO_NAME"] = "Starlight - Billy Kid"
ZH["LOC_UNIT_GH_STARBILLY_HERO_NAME"] = "星徽·比利"
EN["LOC_UNIT_GH_STARBILLY_HERO_DESCRIPTION"] = (
    "4 [ICON_Movement] Movement, 20 [ICON_Strength] Melee Strength, "
    "25 [ICON_Ranged] Ranged Strength, and 1 [ICON_Range] Range; "
    "when killed, it retains 1 HP and retreats to your capital; "
    "+1 [ICON_Strength] Combat Strength for each technology completed. "
    "This unit uses the Light Cavalry promotion class."
)
ZH["LOC_UNIT_GH_STARBILLY_HERO_DESCRIPTION"] = (
    "4 [ICON_Movement] 移动力、20 [ICON_Strength] 近战攻击力、"
    "25 [ICON_Ranged] 远程攻击力、1 [ICON_Range] 射程；"
    "被击杀时保留 1 点体力值并撤退至首都；"
    "每完成一项科技，+1 [ICON_Strength] 战斗力。该单位走轻骑兵晋升路线。"
)
# 隐藏科技战力能力的内部显示键；不进入轻骑兵晋升树。
EN["LOC_ABILITY_GH_STARBILLY_TECH_NAME"] = "Hero's Entrance"
ZH["LOC_ABILITY_GH_STARBILLY_TECH_NAME"] = "英雄登场"
EN["LOC_ABILITY_GH_STARBILLY_TECH_DESCRIPTION"] = "+1 [ICON_Strength] Combat Strength for each technology completed."
ZH["LOC_ABILITY_GH_STARBILLY_TECH_DESCRIPTION"] = "+1 [ICON_Strength] 战斗力（每完成一项科技）。"
EN["LOC_MOD_GH_STARBILLY_TECH_PREVIEW"] = "+{1_Amount} [ICON_Strength] Combat Strength (Hero's Entrance)"
ZH["LOC_MOD_GH_STARBILLY_TECH_PREVIEW"] = "+{1_Amount} [ICON_Strength] 战斗力（《英雄登场》）"

# 《星辉-惩戒弹药》战斗预览来源文本
EN['LOC_MOD_GH_BILLY_PUNISHER_PREVIEW'] = '+{1_Amount} [ICON_Strength] Combat Strength (Starlight - Punisher Rounds)'
ZH['LOC_MOD_GH_BILLY_PUNISHER_PREVIEW'] = '+{1_Amount} [ICON_Strength] 战斗力（星辉-惩戒弹药）'

# 《狡兔智慧》城市操作栏「金币购买奇观」按钮提示文本
EN['LOC_GH_WONDER_BUY_TOOLTIP'] = 'Cunning of the Hares: Spend {1} Gold to complete "{2}" immediately (2 x {3} remaining Production).'
EN['LOC_GH_WONDER_BUY_TOOLTIP_NONE'] = 'Cunning of the Hares: Select a Gentle House city currently building a Wonder to purchase its remaining Production for 2x Gold.'
ZH['LOC_GH_WONDER_BUY_TOOLTIP'] = '《狡兔智慧》：花费 {1} 金币立即完成「{2}」（2 × 剩余 {3} 生产力）'
ZH['LOC_GH_WONDER_BUY_TOOLTIP_NONE'] = '《狡兔智慧》：选中正在建造奇观的狡兔屋城市后，可用 2 倍于剩余生产力的金币立即完成'

# 《过载引擎》-《快充模式》城市操作栏按钮提示文本
EN['LOC_GH_ANBY_FAST_CHARGE_READY'] = 'Fast Charge: Spend {1} [ICON_Power] Power to add {3} [ICON_Production] Production to "{2}" (1 [ICON_Power] Power = 300 [ICON_Production] Production). Cooldown: 5 turns. Available Power: {4}.'
EN['LOC_GH_ANBY_FAST_CHARGE_COOLDOWN'] = 'Fast Charge: Cooling down, {1} turn(s) remaining.'
EN['LOC_GH_ANBY_FAST_CHARGE_LOW_POWER'] = 'Fast Charge: No [ICON_Power] Power available in this city (up to {1} Power needed to complete the current production).'
EN['LOC_GH_ANBY_FAST_CHARGE_NONE'] = 'Fast Charge: Select a production item in the city first.'
ZH['LOC_GH_ANBY_FAST_CHARGE_READY'] = '《快充模式》：消耗 {1} 点 [ICON_Power] 电力，为「{2}」注入 {3} [ICON_Production] 生产力（1 点 [ICON_Power] 电力 = 300 [ICON_Production] 生产力）。使用后冷却 5 回合。当前可用电力：{4} 点。'
ZH['LOC_GH_ANBY_FAST_CHARGE_COOLDOWN'] = '《快充模式》：冷却中，还需 {1} 回合。'
ZH['LOC_GH_ANBY_FAST_CHARGE_LOW_POWER'] = '《快充模式》：本城当前没有可用 [ICON_Power] 电力（完成当前生产最多需要 {1} 点）。'
ZH['LOC_GH_ANBY_FAST_CHARGE_NONE'] = '《快充模式》：请先为城市选择一个生产项目。'

# 特色建筑《狡兔万事屋》名称与描述（措辞对齐官方影响力点数 / 使者口径）
EN['LOC_BUILDING_GH_OFFICE_NAME'] = 'Cunning Hares Agency'
EN['LOC_BUILDING_GH_OFFICE_DESCRIPTION'] = 'A building unique to the Cunning Hares. +1 Influence point per turn toward earning city-state [ICON_Envoy] Envoys. Gain 1 [ICON_Envoy] Envoy upon completion.'
ZH['LOC_BUILDING_GH_OFFICE_NAME'] = '狡兔万事屋'
ZH['LOC_BUILDING_GH_OFFICE_DESCRIPTION'] = '狡兔万事屋特色建筑。影响力点数每回合+1，以获得城邦 [ICON_Envoy] 使者。建成时获得1名 [ICON_Envoy] 使者。'

# 比利《失落技术构造体》专属工业区遗物槽承载建筑（方案 A：隐藏内部建筑）
EN['LOC_BUILDING_GH_BILLY_IZ_RELIC_NAME'] = 'Lost-Tech Relic Cradle'
EN['LOC_BUILDING_GH_BILLY_IZ_RELIC_DESCRIPTION'] = 'A hidden Lost-Tech Construct slot structure. Provides 1 Relic slot to a completed Industrial Zone; ordinary Industrial Zone buildings gain no Relic slot.'
ZH['LOC_BUILDING_GH_BILLY_IZ_RELIC_NAME'] = '失落技术遗物槽座'
ZH['LOC_BUILDING_GH_BILLY_IZ_RELIC_DESCRIPTION'] = '《失落技术构造体》的隐藏遗物槽承载结构。为已建成的工业区提供1个遗物槽位；工业区内的普通建筑不会获得遗物槽位。'

# 特色单位《盗洞客》名称、描述与能力文本（口径：收束在委托/通行，不点名角色）
EN['LOC_UNIT_GH_TUNNELER_NAME'] = 'Hollow Digger'
EN['LOC_UNIT_GH_TUNNELER_DESCRIPTION'] = 'A unique Cunning Hares unit that replaces the Scout. 4 [ICON_Movement] Movement; ignores Zone of Control; +10 [ICON_Strength] Combat Strength when attacking Barbarians.'
EN['LOC_ABILITY_GH_TUNNELER_IGNORE_ZOC_NAME'] = 'Slide Through'
EN['LOC_ABILITY_GH_TUNNELER_IGNORE_ZOC_DESCRIPTION'] = 'Ignores Zone of Control.'
EN['LOC_ABILITY_GH_TUNNELER_BARBARIAN_BONUS_NAME'] = 'Barbarian Hunter'
EN['LOC_ABILITY_GH_TUNNELER_BARBARIAN_BONUS_DESCRIPTION'] = '+10 [ICON_Strength] Combat Strength when attacking Barbarians.'
ZH['LOC_UNIT_GH_TUNNELER_NAME'] = '盗洞客'
ZH['LOC_UNIT_GH_TUNNELER_DESCRIPTION'] = '狡兔屋特色单位，替代侦察兵。4 [ICON_Movement] 移动力；无视控制区；攻击蛮族时 +10 [ICON_Strength] 战斗力。'
ZH['LOC_ABILITY_GH_TUNNELER_IGNORE_ZOC_NAME'] = '如入无人'
ZH['LOC_ABILITY_GH_TUNNELER_IGNORE_ZOC_DESCRIPTION'] = '无视控制区。'
ZH['LOC_ABILITY_GH_TUNNELER_BARBARIAN_BONUS_NAME'] = '蛮族猎人'
ZH['LOC_ABILITY_GH_TUNNELER_BARBARIAN_BONUS_DESCRIPTION'] = '攻击蛮族时 +10 [ICON_Strength] 战斗力。'

# 《训练有素》晋升显示文本（每经过一回合 +1 战斗力，最多 +5）
EN['LOC_PROMOTION_CLASS_GH_ANBY_TRAINED_NAME'] = 'Well-Trained'
ZH['LOC_PROMOTION_CLASS_GH_ANBY_TRAINED_NAME'] = '训练有素'
for _gh_i, _gh_roman in enumerate(('I', 'II', 'III', 'IV', 'V'), 1):
    EN[f'LOC_PROMOTION_GH_ANBY_TRAINED_{_gh_i}_NAME'] = f'Well-Trained {_gh_roman}'
    ZH[f'LOC_PROMOTION_GH_ANBY_TRAINED_{_gh_i}_NAME'] = f'训练有素 {_gh_roman}'
    EN[f'LOC_PROMOTION_GH_ANBY_TRAINED_{_gh_i}_DESCRIPTION'] = '+1 [ICON_Strength] Combat Strength (Well-Trained: +1 each turn, max +5).'
    ZH[f'LOC_PROMOTION_GH_ANBY_TRAINED_{_gh_i}_DESCRIPTION'] = '+1 [ICON_Strength] 战斗力（《训练有素》：每经过一回合 +1，最多 +5）。'
    # 战斗预览（战力对比界面）来源文本：ModifierStrings(Context=Preview) 引用。
    # 每层 +1 单独一行，写明第几回合与累计值，即可看出每回合加了多少、当前共加了多少。
    EN[f'LOC_MOD_GH_ANBY_TRAINED_PREVIEW_{_gh_i}'] = f'+{{1_Amount}} [ICON_Strength] Combat Strength (Well-Trained: turn {_gh_i} of 5, total +{_gh_i})'
    ZH[f'LOC_MOD_GH_ANBY_TRAINED_PREVIEW_{_gh_i}'] = f'+{{1_Amount}} [ICON_Strength] 战斗力（《训练有素》第 {_gh_i} 回合，累计 +{_gh_i}）'


def text_xml(d, lang):
    rows = "\n".join(
        f'\t\t<Row Tag="{k}" Language="{lang}">\n\t\t\t<Text>{v}</Text>\n\t\t</Row>'
        for k, v in d.items()
    )
    return f"<?xml version=\"1.0\" encoding=\"utf-8\"?>\n<GameData>\n\t<LocalizedText>\n{rows}\n\t</LocalizedText>\n</GameData>\n"


w(os.path.join(PROJ, "Text", "en_US", "GentleHouse_Text.xml"), text_xml(EN, "en_US"))
w(os.path.join(PROJ, "Text", "zh_Hans_CN", "GentleHouse_Text.xml"), text_xml(ZH, "zh_Hans_CN"))

# 12. .dep（按官方 DLC3.dep 结构精简）
w(os.path.join(PROJ, "GentleHouseCiv.dep"), f"""<?xml version="1.0" encoding="UTF-8" ?>
<AssetObjects..GameDependencyData>
\t<ID>
\t\t<name text="GentleHouseCiv"/>
\t\t<id text="{MOD_ID}"/>
\t</ID>
\t<RequiredGameArtIDs/>
\t<SystemDependencies>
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
\t\t\t<ConsumerName text="UI"/>
\t\t\t<ArtDefDependencyPaths/>
\t\t\t<LibraryDependencies>
\t\t\t\t<Element text="UITexture"/>
\t\t\t</LibraryDependencies>
\t\t\t<LoadsLibraries>true</LoadsLibraries>
\t\t</Element>
\t\t<Element>
\t\t\t<ConsumerName text="Units"/>
\t\t\t<ArtDefDependencyPaths>
\t\t\t\t<Element text="Units.artdef"/>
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
\t\t\t\t<Element text="UI/UILeaders.blp"/>
\t\t\t</PackageDependencies>
\t\t</Element>
\t</LibraryDependencies>
</AssetObjects..GameDependencyData>
""")


# 13. 《街头万事屋》文明能力脚本（gameplay + UI 桥接）
w(os.path.join(PROJ, "Scripts", "GentleHouse_Gameplay.lua"), r"""-- ===========================================================================
--  Gentle House civilization ability: "Street-Side Jack-of-All-Trades"
--  Gameplay-side script, loaded by AddGameplayScripts.
--    * City-State quest completed -> Gold equal to 40 x current total population.
--    * Each civilization that currently has a running diplomatic deal with us
--      (NOT a Trader trade route) compounds the CIVILIZATION NET GOLD INCOME
--      (GetGoldYield - GetTotalMaintenance, i.e. the top-bar "+X Gold/turn")
--      by 1.05: n partners -> 1.05^n.  The engine has no "player net income
--      percentage" Modifier, so the bonus is applied as a player-level flat
--      Gold/turn Modifier (EFFECT_ADJUST_PLAYER_YIELD_CHANGE), which DOES move
--      the top-bar number.  Its amount is recomputed from net income every turn
--      and applied as binary bit tiers; the engine has no detach API, so
--      opposite-signed bit Modifiers cancel the previous amount.
-- ===========================================================================

local GH_CIV            = "CIVILIZATION_GENTLE_HOUSE";
local GH_GOLD_PER_POP   = 40;
local GH_MAX_PARTNERS   = 20;
local GH_BITS           = 14;                 -- 2^0 .. 2^13, covers 0..16383
local GH_COPIES         = 32;
local GH_MAX_BONUS      = 16383;
local GH_LAST_QUEST_KEY = "GH_LastQuestKey";

if ExposedMembers == nil then ExposedMembers = {}; end
ExposedMembers.GH = ExposedMembers.GH or {};

local function Log(msg)
    print("[GentleHouse] " .. tostring(msg));
end

local function IsGentleHouse(playerID)
    if playerID == nil or playerID < 0 then return false; end
    local cfg = PlayerConfigurations[playerID];
    return cfg ~= nil and cfg:GetCivilizationTypeName() == GH_CIV;
end

local GH_NICOLE = "LEADER_NICOLE";

local function IsNicole(playerID)
    if playerID == nil or playerID < 0 then return false; end
    local cfg = PlayerConfigurations[playerID];
    return cfg ~= nil and cfg:GetLeaderTypeName() == GH_NICOLE;
end

local function TotalPopulation(playerID)
    local p = Players[playerID];
    if p == nil then return 0; end
    local cities = p:GetCities();
    if cities == nil then return 0; end
    local total = 0;
    for _, city in cities:Members() do
        total = total + city:GetPopulation();
    end
    return total;
end

-- Called by the UI-side bridge (Events.QuestChanged is a UI-context event).
function ExposedMembers.GH.OnQuestCompleted(cityStateID, completedPlayerID)
    if not IsGentleHouse(completedPlayerID) then return; end
    local turn = Game.GetCurrentGameTurn();
    local key = tostring(turn) .. ":" .. tostring(cityStateID) .. ":" .. tostring(completedPlayerID);
    if Game:GetProperty(GH_LAST_QUEST_KEY) == key then return; end
    Game:SetProperty(GH_LAST_QUEST_KEY, key);
    local pop = TotalPopulation(completedPlayerID);
    local gold = pop * GH_GOLD_PER_POP;
    Players[completedPlayerID]:GetTreasury():ChangeGoldBalance(gold);
    Log("quest completed: citystate=" .. tostring(cityStateID) ..
        " player=" .. tostring(completedPlayerID) .. " pop=" .. pop .. " gold=+" .. gold);
end

-- One count per PARTNER civilization that currently has a running deal item.
-- DealManager.GetPlayerDeals covers the diplomatic deal system only, so
-- Trader-run trade routes are naturally excluded.
local function CountActiveDealPartners(ghID)
    if DealManager == nil then return 0; end
    local turn = Game.GetCurrentGameTurn();
    local players = Game.GetPlayers();
    if players == nil then return 0; end
    local count = 0;
    for _, other in pairs(players) do
        local otherID = other:GetID();
        if otherID ~= ghID and not other:IsBarbarian() and other:IsAlive() then
            local deals = DealManager.GetPlayerDeals(ghID, otherID);
            if deals ~= nil then
                local found = false;
                for _, deal in ipairs(deals) do
                    if not found and deal ~= nil and deal.Items ~= nil then
                        for item in deal:Items() do
                            local dur = item:GetDuration();
                            if dur ~= nil and dur > 0 then
                                local enacted = item:GetEnactedTurn();
                                if enacted == nil then enacted = 0; end
                                if (turn - enacted) < dur then
                                    found = true;
                                    break;
                                end
                            end
                        end
                    end
                end
                if found then count = count + 1; end
            end
        end
    end
    return count;
end

-- Pick a not-yet-used ID for this bit/sign (GH_COPIES copies per bit), so we
-- never rely on whether AttachModifierByID stacks the same ID twice.
local function BitID(k, negative)
    local sign = negative and "n" or "p";
    local key = "GH_Copy_" .. tostring(k) .. "_" .. sign;
    local used = Game:GetProperty(key);
    if used == nil then used = 0; end
    used = used + 1;
    Game:SetProperty(key, used);
    local copy = ((used - 1) % GH_COPIES) + 1;
    return string.format("GH_GOLD_BIT%s_%02d_%d", negative and "_NEG" or "", k, copy);
end

-- Express |delta| in binary and attach one Modifier per set bit, with the
-- sign of delta.  A negative delta is applied as negative-amount Modifiers,
-- which additively cancel the previously attached positive ones.
local function ApplyDelta(playerID, delta)
    local p = Players[playerID];
    local negative = delta < 0;
    local mag = math.abs(delta);
    if mag > GH_MAX_BONUS then mag = GH_MAX_BONUS; end
    for k = 0, GH_BITS - 1 do
        if mag % 2 == 1 then
            p:AttachModifierByID(BitID(k, negative));
        end
        mag = math.floor(mag / 2);
        if mag == 0 then break; end
    end
end

local function SyncGoldBonus(playerID, target)
    local key = "GH_GoldBonus_" .. tostring(playerID);
    local current = Game:GetProperty(key);
    if current == nil then current = 0; end
    if current == target then return current; end
    ApplyDelta(playerID, target - current);
    Game:SetProperty(key, target);
    return current;
end

-- Net income as shown in the top bar, minus the bonus we already attached, so
-- the percentage is applied to the civilization's own net income (not to a
-- city's Gold yield, and never compounded on itself).
local function GetNetGoldBase(playerID, currentBonus)
    local ok, gross, maint = pcall(function()
        local t = Players[playerID]:GetTreasury();
        return t:GetGoldYield(), t:GetTotalMaintenance();
    end);
    if not ok or gross == nil then return 0, 0, 0; end
    if maint == nil then maint = 0; end
    local net = gross - maint;
    local base = net - currentBonus;
    -- If the flat Modifier is NOT folded into GetGoldYield, net is already
    -- the unmodified net income; subtracting currentBonus would undercount.
    if base < 0 then base = net; end
    return base, gross, maint;
end

local function OnPlayerTurnStarted(playerID)
    if not IsGentleHouse(playerID) then return; end
    local ok, n = pcall(CountActiveDealPartners, playerID);
    if not ok then
        Log("deal scan failed: " .. tostring(n));
        return;
    end
    if n > GH_MAX_PARTNERS then n = GH_MAX_PARTNERS; end
    local key = "GH_GoldBonus_" .. tostring(playerID);
    local current = Game:GetProperty(key);
    if current == nil then current = 0; end
    local base, gross, maint = GetNetGoldBase(playerID, current);
    local factor = 1.05 ^ n;
    local target = math.floor(base * (factor - 1) + 0.5);
    if target < 0 then target = 0; end
    if target > GH_MAX_BONUS then target = GH_MAX_BONUS; end
    local ok2, err = pcall(SyncGoldBonus, playerID, target);
    if not ok2 then
        Log("modifier sync failed: " .. tostring(err));
        return;
    end
    Log("turn " .. tostring(Game.GetCurrentGameTurn()) .. " player=" ..
        tostring(playerID) .. " partners=" .. n ..
        " gross=" .. tostring(gross) .. " maintenance=" .. tostring(maint) ..
        " netBase=" .. tostring(base) .. " factor=" .. string.format("%.4f", factor) ..
        " goldBonus=" .. current .. " -> " .. target ..
        " (top-bar " .. tostring(base + current) .. " -> " .. tostring(base + target) .. ")");
end

-- ===========================================================================
--  Leader ability "Cunning of the Hares": buy the Wonder currently under
--  construction for 2 x remaining Production in Gold.
--  Official Lua API context split (verified against BuildQueue definitions):
--    UI-only:      GetCurrentProductionTypeHash(), GetBuildingCost(index),
--                  GetBuildingProgress(index)
--    Gameplay-only: CurrentlyBuilding() -> buildingIndex, AddProgress(),
--                   FinishProgress()
--  So the InGame UI context computes the exact remaining Production and passes
--  the Wonder's BuildingType + remaining to this gameplay script, which
--  validates, charges Gold, and applies the progress.
-- ===========================================================================

local GH_WONDER_GOLD_PER_PROD = 2;

-- 《狡兔智慧》是妮可的领袖能力，只有妮可执掌狡兔屋时才允许金币买奇观。
function ExposedMembers.GH.BuyWonder(playerID, cityID, wonderType, uiRemaining)
    if not IsNicole(playerID) then return false; end
    local p = Players[playerID];
    if p == nil then return false; end
    local cities = p:GetCities();
    if cities == nil then return false; end
    local pCity = cities:FindID(cityID);
    if pCity == nil then return false; end
    local bq = pCity:GetBuildQueue();
    if bq == nil then return false; end

    local bRow = wonderType ~= nil and GameInfo.Buildings[wonderType] or nil;
    if bRow == nil or bRow.IsWonder ~= true then
        Log("wonder buy rejected: not a wonder " .. tostring(wonderType));
        return false;
    end
    -- CurrentlyBuilding() returns a buildingIndex number in the annotated API,
    -- but at runtime may return the BuildingType string (e.g. BUILDING_STONEHENGE).
    -- Accept both representations so the validated UI wonder matches.
    local okIdx, idx = pcall(function() return bq:CurrentlyBuilding(); end);
    local idxMatches = false;
    if type(idx) == "string" then
        idxMatches = (idx == bRow.BuildingType);
    elseif type(idx) == "number" then
        idxMatches = (idx == bRow.Index or idx == bRow.Hash);
    end
    if not okIdx or not idxMatches then
        Log("wonder buy rejected: not building " .. tostring(wonderType) ..
            " (CurrentlyBuilding=" .. tostring(idx) .. " type=" .. type(idx) .. ")");
        return false;
    end

    local cost = bRow.Cost or 0;
    local remaining = math.floor(tonumber(uiRemaining) or 0);
    if remaining <= 0 or remaining > cost then
        Log("wonder buy rejected: invalid remaining=" .. tostring(remaining) .. " cost=" .. tostring(cost));
        return false;
    end
    local price = remaining * GH_WONDER_GOLD_PER_PROD;
    local treasury = p:GetTreasury();
    if treasury == nil or treasury:GetGoldBalance() < price then
        Log("wonder buy rejected: not enough gold " ..
            tostring(treasury ~= nil and treasury:GetGoldBalance() or 0) .. " < " .. tostring(price));
        return false;
    end

    treasury:ChangeGoldBalance(-price);
    local ok2, err = pcall(function()
        bq:AddProgress(remaining);
    end);
    if not ok2 then
        treasury:ChangeGoldBalance(price);
        Log("wonder buy failed: " .. tostring(err));
        return false;
    end
    -- Only force completion if the wonder is still the active production item;
    -- otherwise AddProgress may have already completed it and moved the queue on.
    if bq.FinishProgress ~= nil then
        local okStill, still = pcall(function() return bq:CurrentlyBuilding(); end);
        local stillMatches = false;
        if type(still) == "string" then
            stillMatches = (still == bRow.BuildingType);
        elseif type(still) == "number" then
            stillMatches = (still == bRow.Index or still == bRow.Hash);
        end
        if okStill and stillMatches then
            pcall(function() bq:FinishProgress(); end);
        end
    end
    Log("wonder buy: player=" .. tostring(playerID) .. " city=" .. tostring(pCity:GetID()) ..
        " building=" .. tostring(bRow.BuildingType) .. " remaining=" .. tostring(remaining) ..
        " gold=-" .. tostring(price) .. " -> " .. tostring(treasury:GetGoldBalance()));
    return true, price, remaining, bRow.BuildingType;
end

-- ===========================================================================
--  Leader ability "Domain Expansion" (complete a district -> refund its base
--  Production cost as Gold; one refund per city+district type).
--  Called from the UI bridge (Events.CityProductionCompleted is a UI-context
--  event).  District enumeration via pCity:GetDistricts() is available here
--  in Gameplay too -- membership only, no CityCulture needed.
--  Amount = GameInfo.Districts[districtType].Cost (official base cost).
--  Dedupe key is a city property so a district can only pay once per city.
-- ===========================================================================
function ExposedMembers.GH.OnCityDistrictCompleted(playerID, cityID, districtType)
    if not IsGentleHouse(playerID) then return false; end
    local pPlayer = Players[playerID];
    if pPlayer == nil then return false; end
    local pCity = pPlayer:GetCities():FindID(cityID);
    if pCity == nil then return false; end
    local row = GameInfo.Districts[districtType];
    if row == nil or row.Cost == nil then
        Log("district refund skipped: unknown district " .. tostring(districtType));
        return false;
    end
    local key = "GH_DistrictRefund_" .. tostring(cityID) .. "_" .. tostring(districtType);
    if pCity:GetProperty(key) ~= nil then
        Log("district refund skipped: already paid " .. tostring(districtType) .. " city=" .. tostring(cityID));
        return false;
    end
    local amount = math.floor(row.Cost + 0.5);
    if amount <= 0 then return false; end
    pCity:SetProperty(key, 1);
    pPlayer:GetTreasury():ChangeGoldBalance(amount);
    Log("district refund: player=" .. tostring(playerID) .. " city=" .. tostring(cityID) ..
        " district=" .. tostring(districtType) .. " gold=+" .. tostring(amount) ..
        " -> " .. tostring(pPlayer:GetTreasury():GetGoldBalance()));
    return true;
end

-- ===========================================================================
--  Leader ability "The Industry's Go-To": trading post in a City-State
--  -> send 1 free Envoy there (once per City-State per player).
--  Called from the UI bridge on NOTIFICATION_TRADING_POST_CREATED.
--  Official Lua: Players[playerID]:GetInfluence():GiveFreeTokenToPlayer(csID)
--  (AlexanderScenario.lua / WarMachineScenario.lua).
-- ===========================================================================
function ExposedMembers.GH.OnTradingPostInCityState(playerID, cityStateID)
    if not IsGentleHouse(playerID) then return false; end
    local pPlayer = Players[playerID];
    if pPlayer == nil or cityStateID == nil or cityStateID == playerID then return false; end
    local key = "GH_TradingPostEnvoy_" .. tostring(cityStateID);
    if Game:GetProperty(key) ~= nil then return false; end
    local influence = pPlayer:GetInfluence();
    if influence == nil or influence.GiveFreeTokenToPlayer == nil then return false; end
    Game:SetProperty(key, 1);
    local ok, err = pcall(function() influence:GiveFreeTokenToPlayer(cityStateID); end);
    if not ok then
        Log("trading post envoy failed: " .. tostring(err));
        return false;
    end
    Log("trading post envoy: player=" .. tostring(playerID) .. " citystate=" .. tostring(cityStateID));
    return true;
end

-- ===========================================================================
--  Leader ability "Erosive Energy Field": units of other civilizations,
--  City-States and Barbarians inside Gentle House territory lose 5 Combat
--  Strength and 1 Movement.
--  Engine chain (official PiratesScenario_UnitCommands.lua / StartScript.lua):
--    pUnit:GetAbility():GetAbilityCount(abilityName)
--    pUnit:GetAbility():ChangeAbilityCount(abilityName, +/-1)
--  "Unit Ability Earned / Revoked - Attaching / Detaching modifiers" makes
--  the UnitAbilityModifiers (-5 Strength, -1 Movement) attach/detach on that
--  exact unit, so the debuff is exact for plot ownership and unit ownership
--  (no trait requirement-set ambiguity, works for civs, CS and barbarians).
--  Events: full resync at game turn start and every player turn start; single
--  unit sync on OnUnitMoved and UnitCreated (territory changes, new units).
-- ===========================================================================
local GH_EROSIVE_ABILITY = "ABILITY_GH_EROSIVE_FIELD";

local function GetGentleHouseID()
    if PlayerManager == nil or PlayerManager.GetAliveIDs == nil then return -1; end
    for _, id in ipairs(PlayerManager.GetAliveIDs()) do
        if IsGentleHouse(id) then return id; end
    end
    return -1;
end

local function SyncErosiveUnit(pUnit, ghID)
    if pUnit == nil or ghID < 0 then return false; end
    local unitOwner = pUnit:GetOwner();
    if unitOwner == nil then return false; end
    local ok, result = pcall(function()
        local ability = pUnit:GetAbility();
        if ability == nil then return false; end
        local inField = false;
        if unitOwner ~= ghID then
            local x, y = pUnit:GetX(), pUnit:GetY();
            if x ~= nil and y ~= nil then
                local pPlot = Map.GetPlot(x, y);
                if pPlot ~= nil then
                    inField = (pPlot:GetOwner() == ghID);
                end
            end
        end
        local count = ability:GetAbilityCount(GH_EROSIVE_ABILITY) or 0;
        if inField and count == 0 then
            ability:ChangeAbilityCount(GH_EROSIVE_ABILITY, 1);
            Log("erosive field ON: unit=" .. tostring(pUnit:GetID()) .. " owner=" .. tostring(unitOwner));
            return true;
        elseif not inField and count > 0 then
            ability:ChangeAbilityCount(GH_EROSIVE_ABILITY, -count);
            Log("erosive field OFF: unit=" .. tostring(pUnit:GetID()) .. " owner=" .. tostring(unitOwner));
            return true;
        end
        return false;
    end);
    if not ok then
        Log("erosive field sync failed: " .. tostring(result));
    end
    return false;
end

local function SyncAllErosiveUnits()
    local ghID = GetGentleHouseID();
    if ghID < 0 then return; end
    if PlayerManager == nil or PlayerManager.GetAliveIDs == nil then return; end
    for _, playerID in ipairs(PlayerManager.GetAliveIDs()) do
        local p = Players[playerID];
        if p ~= nil and p.GetUnits ~= nil then
            local units = p:GetUnits();
            if units ~= nil then
                for _, pUnit in units:Members() do
                    SyncErosiveUnit(pUnit, ghID);
                end
            end
        end
    end
end

local function OnErosiveUnitEvent(iPlayerID, iUnitID)
    local ghID = GetGentleHouseID();
    if ghID < 0 or iPlayerID == nil or iUnitID == nil then return; end
    local p = Players[iPlayerID];
    if p == nil or p.GetUnits == nil then return; end
    local units = p:GetUnits();
    if units == nil or units.FindID == nil then return; end
    SyncErosiveUnit(units:FindID(iUnitID), ghID);
end

function OnErosiveGameTurnStarted()
    SyncAllErosiveUnits();
end

function OnErosivePlayerTurnStarted(playerID)
    SyncAllErosiveUnits();
end

if GameEvents ~= nil then
    if GameEvents.OnGameTurnStarted ~= nil then
        GameEvents.OnGameTurnStarted.Add(OnErosiveGameTurnStarted);
    end
    if GameEvents.OnUnitMoved ~= nil then
        GameEvents.OnUnitMoved.Add(OnErosiveUnitEvent);
    end
    if GameEvents.UnitCreated ~= nil then
        GameEvents.UnitCreated.Add(OnErosiveUnitEvent);
    end
end

GameEvents.PlayerTurnStarted.Add(OnPlayerTurnStarted);
GameEvents.PlayerTurnStarted.Add(OnErosivePlayerTurnStarted);

-- ===========================================================================
--  Billy Kid - Leader ability "Starlight Shines Here":
--   * Flashy Debut - unlock the Refining technology at the start of the game.
--     (Reveal Oil + Valid Oil Well improvement are data-layer Modifiers in
--      Data/GentleHouse_BillyAbility.xml.)
--   * Hidden: when Billy leads the Cunning Hares, the start position is bound
--     to Oil (see AssignStartingPlots patch below).
-- ===========================================================================
local GH_BILLY = "LEADER_BILLY";

local function IsBilly(playerID)
    if playerID == nil or playerID < 0 then return false; end
    local cfg = PlayerConfigurations[playerID];
    return cfg ~= nil and cfg:GetLeaderTypeName() == GH_BILLY;
end

-- Grant TECH_REFINING to a Billy player, once.  TECH_REFINING is an
-- Expansion 2 (XP2) technology; in rule sets where it does not exist we skip
-- silently so the standard/XP1 rule sets do not error.
local function GrantBillyRefining(playerID)
    if not IsBilly(playerID) then return; end
    local flag = "GH_BillyRefining_" .. tostring(playerID);
    if Game:GetProperty(flag) == "1" then return; end
    local pTechs = Players[playerID]:GetTechs();
    if pTechs == nil then return; end
    local tech = GameInfo.Technologies["TECH_REFINING"];
    if tech == nil then
        Log("billy refining: TECH_REFINING not in this rule set, skipped");
        Game:SetProperty(flag, "1");
        return;
    end
    if not pTechs:HasTech(tech.Index) then
        pTechs:SetResearchProgress(tech.Index, pTechs:GetResearchCost(tech.Index));
    end
    Game:SetProperty(flag, "1");
    Log("billy refining: granted to player=" .. tostring(playerID));
end

local function OnBillyTurnStarted(playerID)
    GrantBillyRefining(playerID);
end

if GameEvents ~= nil and GameEvents.PlayerTurnStarted ~= nil then
    GameEvents.PlayerTurnStarted.Add(OnBillyTurnStarted);
end

-- ===========================================================================
--  Billy Kid - "Lost-Tech Construct" (part): each Oil Well improvement rewards
--  one Relic.
--  The engine has no "improvement completed -> grant Relic" hook, so on every
--  Billy turn we scan every owned plot by coordinates (Player:GetImprovements()
--  is NOT available in Gameplay scripts -- it threw
--  "function expected instead of nil") and for each IMPROVEMENT_OIL_WELL not yet
--  rewarded we attach the one-shot GH_BILLY_OIL_WELL_RELIC modifier
--  (MODIFIER_PLAYER_GRANT_RELIC, RunOnce, Permanent; official pattern: goody
--  hut / emergency reward / Apostle Martyr).  Rewarded well plots are stored
--  in a game property as "x,y;" tokens so demolishing & rebuilding a well is
--  never double-counted.
-- ===========================================================================
local function GetOilWellIndex()
    local row = GameInfo.Improvements["IMPROVEMENT_OIL_WELL"];
    if row == nil then return -1; end
    return row.Index;
end

local function BillyOwnedOilWells(playerID)
    local wells = {};
    local pMap = Map or (Game and Game.GetMap and Game.GetMap());
    if pMap == nil then return wells; end
    local oilWell = GetOilWellIndex();
    if oilWell < 0 then return wells; end
    local w, h = pMap:GetGridSize();
    for x = 0, w - 1 do
        for y = 0, h - 1 do
            local pPlot = pMap:GetPlot(x, y);
            if pPlot ~= nil and pPlot:GetImprovementType() == oilWell and pPlot:GetOwner() == playerID then
                wells[#wells + 1] = tostring(x) .. "," .. tostring(y);
            end
        end
    end
    return wells;
end

local function RewardBillyOilWells(playerID, wells)
    if not IsBilly(playerID) then return; end
    local pPlayer = Players[playerID];
    if pPlayer == nil then return; end
    if wells == nil or #wells == 0 then return; end
    local key = "GH_BillyOilWells_" .. tostring(playerID);
    local raw = Game:GetProperty(key);
    local rewarded = {};
    if raw ~= nil and raw ~= "" then
        for token in string.gmatch(raw, "([^;]+)") do
            rewarded[token] = true;
        end
    end
    local count = 0;
    for _, token in ipairs(wells) do
        if not rewarded[token] then
            rewarded[token] = true;
            pPlayer:AttachModifierByID("GH_BILLY_OIL_WELL_RELIC");
            count = count + 1;
            Log("billy oil well relic: player=" .. tostring(playerID) .. " plot=" .. token);
        end
    end
    if count > 0 then
        local parts = {};
        for token, _ in pairs(rewarded) do
            parts[#parts + 1] = token;
        end
        table.sort(parts);
        Game:SetProperty(key, table.concat(parts, ";"));
        Log("billy oil well relic: attached " .. tostring(count) .. " modifier(s)");
    end
end

local function OnBillyOilWells(playerID)
    if not IsBilly(playerID) then return; end
    RewardBillyOilWells(playerID, BillyOwnedOilWells(playerID));
end

-- Called from the UI bridge (Events.ImprovementAddedToMap / Events.PlayerTurnActivated
-- on the UI side, where Player:GetImprovements() exists).  wells = { "x,y", ... }
function ExposedMembers.GH.OnBillyOilWells(playerID, wells)
    RewardBillyOilWells(playerID, wells);
end

local function OnBillyOilWellsTurnStarted(playerID)
    OnBillyOilWells(playerID);
end

if GameEvents ~= nil and GameEvents.PlayerTurnStarted ~= nil then
    GameEvents.PlayerTurnStarted.Add(OnBillyOilWellsTurnStarted);
end

-- ===========================================================================
--  Billy Kid - "Lost-Tech Construct" (part): every completed Industrial Zone
--  provides 1 Relic slot.
--  Civ VI cannot put a Great Work slot directly on a District, so a dedicated
--  InternalOnly building (BUILDING_GH_BILLY_IZ_RELIC, defined with
--  PrereqDistrict=DISTRICT_INDUSTRIAL_ZONE and one Building_GreatWorks Relic
--  slot) is granted to each Billy city that owns a completed Industrial Zone.
--  Ordinary Industrial Zone buildings (Workshop, Factory, Power Plant, ...)
--  receive no slot.  The existing Cunning Hares Agency +1 Relic slot stays
--  untouched; this new slot is independent of it.
--  Granting is idempotent (HasBuilding) and runs on Billy's turn start, when
--  an Industrial Zone is constructed, and when a save is loaded.  This also
--  back-fills existing saves that already contain finished Industrial Zones.
-- ===========================================================================
local GH_BILLY_IZ_RELIC_BUILDING = "BUILDING_GH_BILLY_IZ_RELIC";
local GH_BILLY_IZ_DISTRICT = "DISTRICT_INDUSTRIAL_ZONE";

local function SyncBillyIndustrialZoneRelicSlots(playerID)
    if not IsBilly(playerID) then return; end
    local pPlayer = Players[playerID];
    if pPlayer == nil then return; end
    local building = GameInfo.Buildings[GH_BILLY_IZ_RELIC_BUILDING];
    local district = GameInfo.Districts[GH_BILLY_IZ_DISTRICT];
    if building == nil or district == nil then
        Log("billy iz relic slot: definition missing building=" .. GH_BILLY_IZ_RELIC_BUILDING
            .. " district=" .. GH_BILLY_IZ_DISTRICT);
        return;
    end
    local granted = 0;
    local failed = 0;
    local cities = pPlayer:GetCities();
    if cities == nil then return; end
    for _, city in cities:Members() do
        local pDistrict = city:GetDistricts():GetDistrict(district.Index);
        if pDistrict ~= nil and pDistrict:IsComplete() then
            local buildings = city:GetBuildings();
            if buildings ~= nil and not buildings:HasBuilding(building.Index) then
                local ok, err = pcall(function()
                    city:GetBuildQueue():CreateBuilding(building.Index);
                end);
                if ok then
                    granted = granted + 1;
                    Log("billy iz relic slot: granted city=" .. tostring(city:GetID())
                        .. " name=" .. tostring(city:GetName())
                        .. " player=" .. tostring(playerID));
                else
                    failed = failed + 1;
                    Log("billy iz relic slot: CreateBuilding failed city=" .. tostring(city:GetID())
                        .. " player=" .. tostring(playerID) .. " err=" .. tostring(err));
                end
            end
        end
    end
    if granted > 0 or failed > 0 then
        Log("billy iz relic slot: sync player=" .. tostring(playerID)
            .. " granted=" .. tostring(granted) .. " failed=" .. tostring(failed));
    end
end

local function OnBillyIndustrialZoneConstructed(playerID, eDistrictType, iX, iY)
    if not IsBilly(playerID) then return; end
    local district = GameInfo.Districts[GH_BILLY_IZ_DISTRICT];
    if district == nil or eDistrictType ~= district.Index then return; end
    SyncBillyIndustrialZoneRelicSlots(playerID);
end

-- ===========================================================================
--  Billy Kid - "Lost-Tech Construct" (part): each unlocked government tier
--  doubles all Relic yields.
--  "Unlocked" follows the standard government-tier table: a tier counts once
--  the player has completed the PrereqCivic of any government of that tier.
--  Chiefdom has no tier and is intentionally not counted.  Standard Civ VI
--  (and the installed HD ruleset) has Tier1..Tier4, hence 4 possible doublings.
--  All four yields use native ScalingFactor=200 per tier: the percentage is
--  applied on top of each Relic's base yield plus the leader's flat +4 Science
--  / +2 Production, and multiple percentage modifiers multiply together.  Flat
--  YieldChange modifiers for the same GreatWorkObjectType/YieldType do NOT
--  stack in Civ VI, so Science/Production must use ScalingFactor too.
--  Faith/Tourism scaling and the legacy flat Science/Production tier modifiers
--  are tracked by GH_BillyRelicGovernmentTier_<playerID>; the new Science and
--  Production ScalingFactor tiers are tracked separately by
--  GH_BillyRelicScaleTier_<playerID>.  That second property is what back-fills
--  already-unlocked tiers (including a save that recorded only Tier1) without
--  re-attaching the Faith/Tourism tier modifiers those saves already have.
-- ===========================================================================
local GH_BILLY_RELIC_GOV_TIER_CAP = 4;
local GH_BILLY_RELIC_GOV_STATE = "GH_BillyRelicGovernmentTier_";
local GH_BILLY_RELIC_SCALE_STATE = "GH_BillyRelicScaleTier_";

local function BillyUnlockedGovernmentTierCount(playerID)
    local pPlayer = Players[playerID];
    if pPlayer == nil then return 0; end
    local pCulture = pPlayer:GetCulture();
    if pCulture == nil then return 0; end
    local unlocked = {};
    local count = 0;
    for row in GameInfo.Governments() do
        if row.Tier ~= nil and row.Tier ~= ""
            and row.PrereqCivic ~= nil and row.PrereqCivic ~= "" then
            local tierInfo = GameInfo.GovernmentTiers[row.Tier];
            local tier = tierInfo ~= nil and tierInfo.Sorting or 0;
            if tier >= 1 and tier <= GH_BILLY_RELIC_GOV_TIER_CAP and not unlocked[tier] then
                local civic = GameInfo.Civics[row.PrereqCivic];
                if civic ~= nil and pCulture:HasCivic(civic.Index) then
                    unlocked[tier] = true;
                    count = count + 1;
                end
            end
        end
    end
    return count;
end

local function SyncBillyRelicGovernmentTiers(playerID)
    if not IsBilly(playerID) then return; end
    local pPlayer = Players[playerID];
    if pPlayer == nil then return; end
    local unlocked = BillyUnlockedGovernmentTierCount(playerID);
    if unlocked > GH_BILLY_RELIC_GOV_TIER_CAP then unlocked = GH_BILLY_RELIC_GOV_TIER_CAP; end
    -- Game:GetProperty returns ZERO values (not nil) when the property does not
    -- exist.  Passing that directly to tonumber() raises "value expected" and
    -- aborts the whole tier-grant path, so read it into a local first.
    local legacyKey = GH_BILLY_RELIC_GOV_STATE .. tostring(playerID);
    local savedLegacyTier = Game:GetProperty(legacyKey);
    local legacyTier = 0;
    if savedLegacyTier ~= nil and savedLegacyTier ~= "" then
        legacyTier = math.floor(tonumber(savedLegacyTier) or 0);
    end
    -- Faith/Tourism keep their original per-tier ScalingFactor modifiers.  Old
    -- saves already have these attached up to legacyTier, so only grant the
    -- newly unlocked tiers.  The legacy flat Science/Production tier modifiers
    -- are intentionally not attached anymore.
    for tier = legacyTier + 1, unlocked do
        pPlayer:AttachModifierByID("GH_BILLY_RELIC_TIER" .. tostring(tier) .. "_FAITH");
        pPlayer:AttachModifierByID("GH_BILLY_RELIC_TIER" .. tostring(tier) .. "_TOURISM");
        legacyTier = tier;
        Game:SetProperty(legacyKey, tostring(legacyTier));
        Log("billy relic government tier: granted faith/tourism tier=" .. tostring(tier)
            .. " player=" .. tostring(playerID));
    end

    local scaleKey = GH_BILLY_RELIC_SCALE_STATE .. tostring(playerID);
    local savedScaleTier = Game:GetProperty(scaleKey);
    local scaleTier = 0;
    if savedScaleTier ~= nil and savedScaleTier ~= "" then
        scaleTier = math.floor(tonumber(savedScaleTier) or 0);
    end
    -- Science/Production now also use ScalingFactor=200, which is applied on
    -- top of the leader's existing flat +4/+2 Relic bonuses and multiplies
    -- across tiers.  This loop back-fills all tiers already unlocked (including
    -- old Tier1 saves) without duplicating the Faith/Tourism tier modifiers.
    for tier = scaleTier + 1, unlocked do
        pPlayer:AttachModifierByID("GH_BILLY_RELIC_SCALE_T" .. tostring(tier) .. "_SCIENCE");
        pPlayer:AttachModifierByID("GH_BILLY_RELIC_SCALE_T" .. tostring(tier) .. "_PRODUCTION");
        scaleTier = tier;
        Game:SetProperty(scaleKey, tostring(scaleTier));
        Log("billy relic government tier: granted science/production scaling tier=" .. tostring(tier)
            .. " player=" .. tostring(playerID));
    end
end

local function OnBillyRelicSystemsTurnStarted(playerID)
    SyncBillyIndustrialZoneRelicSlots(playerID);
    SyncBillyRelicGovernmentTiers(playerID);
end

if GameEvents ~= nil and GameEvents.PlayerTurnStarted ~= nil then
    GameEvents.PlayerTurnStarted.Add(OnBillyRelicSystemsTurnStarted);
end
if GameEvents ~= nil and GameEvents.OnDistrictConstructed ~= nil then
    GameEvents.OnDistrictConstructed.Add(OnBillyIndustrialZoneConstructed);
end
if Events ~= nil and Events.CivicCompleted ~= nil and Events.CivicCompleted.Add ~= nil then
    Events.CivicCompleted.Add(function(playerID, civicID, isCanceled)
        if isCanceled then return; end
        SyncBillyRelicGovernmentTiers(playerID);
    end);
end
if Events ~= nil and Events.LoadGameViewStateDone ~= nil and Events.LoadGameViewStateDone.Add ~= nil then
    Events.LoadGameViewStateDone.Add(function()
        local localPlayer = Game.GetLocalPlayer();
        if localPlayer == nil or localPlayer < 0 then return; end
        SyncBillyIndustrialZoneRelicSlots(localPlayer);
        SyncBillyRelicGovernmentTiers(localPlayer);
    end);
end

-- ===========================================================================
--  Billy Kid - "Starlight - Heroic Moment": if Billy earns a Historic Moment
--  this turn, all of Billy's units gain +1 Movement this turn.
--  UI bridge (GentleHouse_QuestBridge.lua) listens for
--  NOTIFICATION_PRIDE_MOMENT_RECORDED and calls
--  ExposedMembers.GH.OnBillyHistoricMoment(playerID), which sets a per-player
--  flag.  Gameplay grants each of the player's units +1 Movement with the
--  official unit API ChangeExtraMoves(1) (DLC/AustraliaScenario usage).  At the
--  start of Billy's next turn the +1 is taken back with ChangeExtraMoves(-1)
--  and the unit IDs are remembered in a game property, so the bonus lasts
--  exactly one turn.  NOTE: if a boosted unit dies before the next turn the
--  -1 is skipped (unit no longer exists).
-- ===========================================================================
local GH_BILLY_MOMENT_FLAG = "GH_BillyHistoricMoment_";
local GH_BILLY_MOMENT_UNITS = "GH_BillyMomentUnits_";

local function UnitStillAlive(pPlayer, unitID)
    if pPlayer == nil or pPlayer.GetUnits == nil then return nil; end
    local units = pPlayer:GetUnits();
    if units == nil or units.FindID == nil then return nil; end
    return units:FindID(unitID);
end

local function RevertBillyMomentUnits(playerID)
    local pPlayer = Players[playerID];
    if pPlayer == nil then return; end
    local key = GH_BILLY_MOMENT_UNITS .. tostring(playerID);
    local raw = Game:GetProperty(key);
    if raw == nil or raw == "" then return; end
    for token in string.gmatch(raw, "([^;]+)") do
        local unitID = tonumber(token);
        if unitID ~= nil then
            local pUnit = UnitStillAlive(pPlayer, unitID);
            if pUnit ~= nil then
                local ok, err = pcall(function() pUnit:ChangeExtraMoves(-1); end);
                if ok then
                    Log("heroic moment: -1 move reverted unit=" .. tostring(unitID));
                else
                    Log("heroic moment: Revert ChangeExtraMoves failed: " .. tostring(err));
                end
            end
        end
    end
    Game:SetProperty(key, "");
end

local function GrantBillyMomentUnits(playerID)
    local pPlayer = Players[playerID];
    if pPlayer == nil then return; end
    local units = pPlayer:GetUnits();
    if units == nil then return; end
    local ids = {};
    for _, pUnit in units:Members() do
        local ok, err = pcall(function() pUnit:ChangeExtraMoves(1); end);
        if ok then
            ids[#ids + 1] = tostring(pUnit:GetID());
        else
            Log("heroic moment: ChangeExtraMoves(1) failed: " .. tostring(err));
        end
    end
    Game:SetProperty(GH_BILLY_MOMENT_UNITS .. tostring(playerID), table.concat(ids, ";"));
    Log("heroic moment: +1 move granted to " .. tostring(#ids) .. " unit(s) player=" .. tostring(playerID));
end

function ExposedMembers.GH.OnBillyHistoricMoment(playerID)
    if not IsBilly(playerID) then return false; end
    Game:SetProperty(GH_BILLY_MOMENT_FLAG .. tostring(playerID), "1");
    Log("heroic moment: flag set player=" .. tostring(playerID));
    return true;
end

local function ReadBillyMomentFlag(playerID)
    local raw = Game:GetProperty(GH_BILLY_MOMENT_FLAG .. tostring(playerID));
    return raw ~= nil and tostring(raw) == "1";
end

local function OnBillyHeroicMomentTurnStarted(playerID)
    if not IsBilly(playerID) then return; end
    Log("heroic moment: turn-start hook fired player=" .. tostring(playerID) ..
        " flag=" .. tostring(ReadBillyMomentFlag(playerID)));
    RevertBillyMomentUnits(playerID);
    local key = GH_BILLY_MOMENT_FLAG .. tostring(playerID);
    if ReadBillyMomentFlag(playerID) then
        Game:SetProperty(key, "0");
        GrantBillyMomentUnits(playerID);
    end
end

-- ---------------------------------------------------------------------------
--  Runtime extra move: the +1 Movement of "Heroic Moment" is applied as
--  "remaining movement" (UnitManager.ChangeMovesRemaining / RestoreMovement),
--  NOT as a permanent ChangeExtraMoves.  The engine resets remaining movement
--  at the start of the next turn by itself, so no revert bookkeeping is needed.
--  Each boosted unit is remembered (unitID -> +1) only to make sure the bonus
--  is delivered at most once per unit per turn.
-- ---------------------------------------------------------------------------
local GH_BILLY_MOVED_BONUS = "GH_BillyMomentMoveBonus_";

local function BillyBoostedUnits(playerID)
    local raw = Game:GetProperty(GH_BILLY_MOVED_BONUS .. tostring(playerID));
    if raw == nil or raw == "" then return {}; end
    local set = {};
    for token in string.gmatch(tostring(raw), "([^;]+)") do
        local id = tonumber(token);
        if id ~= nil then set[id] = true; end
    end
    return set;
end

local function SaveBillyBoostedUnits(playerID, set)
    local ids = {};
    for id in pairs(set) do ids[#ids + 1] = tostring(id); end
    table.sort(ids);
    Game:SetProperty(GH_BILLY_MOVED_BONUS .. tostring(playerID), table.concat(ids, ";"));
end

local function ApplyRuntimeExtraMove(playerID, pUnit)
    local name = "?";
    if pUnit.GetType ~= nil then
        local unitType = pUnit:GetType();
        local info = unitType ~= nil and GameInfo.Units[unitType] or nil;
        if info ~= nil then name = info.UnitType; end
    end
    local remaining = -1;
    if pUnit.GetMovesRemaining ~= nil then remaining = pUnit:GetMovesRemaining(); end
    local done = false;
    if UnitManager ~= nil and UnitManager.ChangeMovesRemaining ~= nil then
        local ok, err = pcall(function() UnitManager.ChangeMovesRemaining(pUnit, 1); end);
        if ok then done = true;
        else Log("heroic moment: ChangeMovesRemaining failed unit=" .. name .. " err=" .. tostring(err)); end
    end
    if not done and UnitManager ~= nil and UnitManager.RestoreMovement ~= nil then
        local ok, err = pcall(function() UnitManager.RestoreMovement(pUnit); end);
        if ok then done = true;
        else Log("heroic moment: RestoreMovement failed unit=" .. name .. " err=" .. tostring(err)); end
    end
    if not done and UnitManager ~= nil and UnitManager.RestoreMovementToFormation ~= nil then
        local ok, err = pcall(function() UnitManager.RestoreMovementToFormation(pUnit); end);
        if ok then done = true;
        else Log("heroic moment: RestoreMovementToFormation failed unit=" .. name .. " err=" .. tostring(err)); end
    end
    if not done and pUnit.SetMovesRemaining ~= nil and pUnit.GetMaxMoves ~= nil then
        local ok, err = pcall(function() pUnit:SetMovesRemaining(math.max(pUnit:GetMaxMoves(), remaining) + 1); end);
        if ok then done = true;
        else Log("heroic moment: SetMovesRemaining failed unit=" .. name .. " err=" .. tostring(err)); end
    end
    Log("heroic moment: runtime extra move unit=" .. name .. " id=" .. tostring(pUnit:GetID()) ..
        " remainingBefore=" .. tostring(remaining) .. " applied=" .. tostring(done));
    return done;
end

local function GrantBillyHeroicMoment(playerID)
    local pPlayer = Players[playerID];
    if pPlayer == nil or pPlayer.GetUnits == nil then return; end
    local units = pPlayer:GetUnits();
    if units == nil then return; end
    local boosted = BillyBoostedUnits(playerID);
    local changed = false;
    for _, pUnit in units:Members() do
        local id = pUnit:GetID();
        if not boosted[id] then
            if ApplyRuntimeExtraMove(playerID, pUnit) then
                boosted[id] = true;
                changed = true;
            end
        end
    end
    if changed then
        SaveBillyBoostedUnits(playerID, boosted);
    end
    Log("heroic moment: grant hook finished player=" .. tostring(playerID));
end

function ExposedMembers.GH.GrantBillyHeroicMomentNow(playerID)
    if not IsBilly(playerID) then return false; end
    GrantBillyHeroicMoment(playerID);
    return true;
end

function ExposedMembers.GH.OnBillyUnitMoveForMoment(playerID, unitID)
    if not IsBilly(playerID) then return false; end
    if not ReadBillyMomentFlag(playerID) then return false; end
    local pPlayer = Players[playerID];
    if pPlayer == nil then return false; end
    local pUnit = UnitStillAlive(pPlayer, unitID);
    if pUnit == nil then return false; end
    local boosted = BillyBoostedUnits(playerID);
    if boosted[unitID] then return false; end
    if ApplyRuntimeExtraMove(playerID, pUnit) then
        boosted[unitID] = true;
        SaveBillyBoostedUnits(playerID, boosted);
    end
    return true;
end

local function OnBillyHeroicMomentRegister()
    if GameEvents ~= nil and GameEvents.PlayerTurnStartComplete ~= nil then
        GameEvents.PlayerTurnStartComplete.Add(OnBillyHeroicMomentTurnStarted);
    end
    if GameEvents ~= nil and GameEvents.PlayerTurnStarted ~= nil then
        GameEvents.PlayerTurnStarted.Add(OnBillyHeroicMomentTurnStarted);
    end
end
OnBillyHeroicMomentRegister();

-- ===========================================================================
--  Anby Demara - "Overload Engine" / "Fast Charge":
--  Convert city [ICON_Power] Power directly into [ICON_Production] Production
--  (1 Power = 300 Production) for the city's current production item,
--  followed by a 5-turn cooldown.  Available Power may be less than the amount
--  needed to finish the whole item, in which case it injects as much Production
--  as the city's Power can pay for (capped at the item's remaining Production).
--  Engine boundary: XP2 CityPower exposes only read accessors
--  (GetFreePower / GetTemporaryPower / GetRequiredPower /
--  GetGeneratedPowerSources); there is NO Lua API to deduct Power from a city,
--  and those accessors are bound only on the UI city object (not the gameplay
--  city object).  So "available Power" = the UI-computed city supply
--  (free + temporary) minus what has already been spent this turn.
--  The UI-side button computes the exact remaining Production and available
--  Power and passes both to ExposedMembers.GH.FastCharge; this gameplay script
--  validates, adds the progress, finishes the item if fully paid for, and
--  records the cooldown.
-- ===========================================================================
local GH_ANBY = "LEADER_ANBY";
local GH_FAST_CHARGE_PER_POWER = 300;
local GH_FAST_CHARGE_COOLDOWN = 5;

local function IsAnby(playerID)
    if playerID == nil or playerID < 0 then return false; end
    local cfg = PlayerConfigurations[playerID];
    return cfg ~= nil and cfg:GetLeaderTypeName() == GH_ANBY;
end

local function FastChargeReadyTurn(playerID)
    local key = "GH_AnbyFastChargeReady_" .. tostring(playerID);
    local v = Game:GetProperty(key);
    if type(v) == "number" then return v; end
    return 0;
end

local function FastChargeSpentPower(playerID, turn)
    local key = "GH_AnbyFastChargeSpent_" .. tostring(playerID) .. "_" .. tostring(turn);
    local v = Game:GetProperty(key);
    if type(v) == "number" then return v; end
    return 0;
end

-- Scalar getters avoid passing tables across UI/Gameplay Lua contexts.
function ExposedMembers.GH.GetAnbyFastChargeReadyTurn(playerID)
    if not IsAnby(playerID) then return 0; end
    return FastChargeReadyTurn(playerID);
end

function ExposedMembers.GH.GetAnbyFastChargeSpentPower(playerID)
    if not IsAnby(playerID) then return 0; end
    return FastChargeSpentPower(playerID, Game.GetCurrentGameTurn());
end

function ExposedMembers.GH.FastCharge(playerID, cityID, uiRemaining, uiAvailable)
    if not IsAnby(playerID) then
        Log("fast charge rejected: not Anby player=" .. tostring(playerID));
        return false;
    end
    local turn = Game.GetCurrentGameTurn();
    local readyTurn = FastChargeReadyTurn(playerID);
    if turn < readyTurn then
        Log("fast charge rejected: cooldown until " .. tostring(readyTurn));
        return false;
    end
    local p = Players[playerID];
    if p == nil or p.GetCities == nil then return false; end
    local pCity = p:GetCities():FindID(cityID);
    if pCity == nil then return false; end
    local bq = pCity:GetBuildQueue();
    if bq == nil then return false; end
    local okCur, cur = pcall(function() return bq:CurrentlyBuilding(); end);
    if not okCur or cur == nil then
        Log("fast charge rejected: no active production city=" .. tostring(cityID));
        return false;
    end

    local remaining = math.floor(tonumber(uiRemaining) or 0);
    if remaining <= 0 then return false; end
    local fullNeeded = math.ceil(remaining / GH_FAST_CHARGE_PER_POWER);

    -- CityPower's GetFreePower/GetTemporaryPower accessors are only bound on the
    -- UI city object, not on the gameplay city object.  The UI button already
    -- computed the city's current supply, so pass it across as a validated
    -- scalar (same pattern as BuyWonder passing uiRemaining).
    local uiPower = tonumber(uiAvailable);
    local available = -1;
    if uiPower ~= nil and uiPower > 0 then
        available = math.floor(uiPower) - FastChargeSpentPower(playerID, turn);
    else
        if pCity.GetPower ~= nil then
            local ok, pCityPower = pcall(function() return pCity:GetPower(); end);
            if ok and pCityPower ~= nil and pCityPower.GetFreePower ~= nil then
                local ok2, free, temporary = pcall(function()
                    return pCityPower:GetFreePower(), pCityPower:GetTemporaryPower();
                end);
                if ok2 and free ~= nil then
                    if temporary == nil then temporary = 0; end
                    available = (free + temporary) - FastChargeSpentPower(playerID, turn);
                end
            end
        end
        Log("fast charge: gameplay power API unavailable, uiAvailable=" .. tostring(uiAvailable));
    end
    if available == nil or available <= 0 then
        Log("fast charge rejected: available=" .. tostring(available) .. " fullNeeded=" .. tostring(fullNeeded));
        return false;
    end

    local spend = math.min(math.floor(available), fullNeeded);
    if spend <= 0 then return false; end
    local prodGain = math.min(remaining, spend * GH_FAST_CHARGE_PER_POWER);

    local ok3, err = pcall(function() bq:AddProgress(prodGain); end);
    if not ok3 then
        Log("fast charge failed: " .. tostring(err));
        return false;
    end
    -- Only force completion when we paid for the whole remaining Production and
    -- AddProgress has not already advanced the queue to the next item.
    if prodGain >= remaining and bq.FinishProgress ~= nil then
        local okStill, still = pcall(function() return bq:CurrentlyBuilding(); end);
        if okStill and still == cur then
            pcall(function() bq:FinishProgress(); end);
        end
    end

    Game:SetProperty("GH_AnbyFastChargeReady_" .. tostring(playerID), turn + GH_FAST_CHARGE_COOLDOWN);
    Game:SetProperty("GH_AnbyFastChargeSpent_" .. tostring(playerID) .. "_" .. tostring(turn),
        FastChargeSpentPower(playerID, turn) + spend);
    Log("fast charge: player=" .. tostring(playerID) .. " city=" .. tostring(cityID) ..
        " prod=+" .. tostring(prodGain) .. " power=-" .. tostring(spend) ..
        " availableBefore=" .. tostring(available) .. " readyTurn=" .. tostring(turn + GH_FAST_CHARGE_COOLDOWN));
    return true, spend, prodGain;
end

-- ===========================================================================
--  Anby Demara - "Overload Engine" / "Well-Trained":
--  Military units gain +1 [ICON_Strength] Combat Strength each turn under
--  Anby's command, up to +5.  Implemented as five custom promotions (each
--  carrying +1 Combat Strength via MODIFIER_UNIT_ADJUST_COMBAT_STRENGTH);
--  UnitExperience:SetPromotion grants them without spending promotion points.
--  A per-unit property stores the first turn observed so the stack count is
--  saved with the unit and survives save/load.
-- ===========================================================================
local GH_ANBY_TRAINED_MAX = 5;
local GH_ANBY_TRAINED_FIRST_TURN_KEY = "GH_AnbyTrainedFirstTurn";
local GH_ANBY_TRAINED_PROMOTIONS = {};

local function GetAnbyTrainedPromotions()
    if GH_ANBY_TRAINED_PROMOTIONS[1] == nil and GameInfo ~= nil and GameInfo.UnitPromotions ~= nil then
        for i = 1, GH_ANBY_TRAINED_MAX do
            local row = GameInfo.UnitPromotions["PROMOTION_GH_ANBY_TRAINED_" .. tostring(i)];
            if row ~= nil then
                GH_ANBY_TRAINED_PROMOTIONS[i] = row.Index;
            end
        end
    end
    return GH_ANBY_TRAINED_PROMOTIONS;
end

local function IsAnbyMilitaryUnit(pUnit)
    if pUnit == nil or GameInfo == nil or GameInfo.Units == nil then return false; end
    local info = GameInfo.Units[pUnit:GetType()];
    if info == nil then return false; end
    return (info.Combat or 0) > 0 or (info.RangedCombat or 0) > 0;
end

local function ApplyAnbyWellTrained(playerID)
    if not IsAnby(playerID) then return; end
    local turn = Game.GetCurrentGameTurn();
    local p = Players[playerID];
    if p == nil or p.GetUnits == nil then return; end
    local units = p:GetUnits();
    if units == nil or units.Members == nil then return; end
    local promos = GetAnbyTrainedPromotions();
    if promos[1] == nil then return; end

    for _, pUnit in units:Members() do
        if IsAnbyMilitaryUnit(pUnit) and pUnit.GetProperty ~= nil
           and pUnit.SetProperty ~= nil and pUnit.GetExperience ~= nil then
            local firstTurn = pUnit:GetProperty(GH_ANBY_TRAINED_FIRST_TURN_KEY);
            if type(firstTurn) ~= "number" then
                firstTurn = turn;
                pUnit:SetProperty(GH_ANBY_TRAINED_FIRST_TURN_KEY, firstTurn);
            end
            local stacks = math.min(GH_ANBY_TRAINED_MAX, math.max(0, turn - firstTurn));
            local exp = pUnit:GetExperience();
            if exp ~= nil and exp.HasPromotion ~= nil and exp.SetPromotion ~= nil then
                for k = 1, stacks do
                    if promos[k] ~= nil and not exp:HasPromotion(promos[k]) then
                        exp:SetPromotion(promos[k]);
                        Log("well trained: player=" .. tostring(playerID) ..
                            " unit=" .. tostring(pUnit:GetID()) ..
                            " tier=" .. tostring(k) .. " turn=" .. tostring(turn));
                    end
                end
            end
        end
    end
end

local function OnAnbyWellTrainedTurn(playerID)
    ApplyAnbyWellTrained(playerID);
end

if GameEvents ~= nil and GameEvents.PlayerTurnStarted ~= nil then
    GameEvents.PlayerTurnStarted.Add(OnAnbyWellTrainedTurn);
end
if Events ~= nil and Events.PlayerTurnActivated ~= nil then
    Events.PlayerTurnActivated.Add(OnAnbyWellTrainedTurn);
end

-- ===========================================================================
--  Anby Demara - "Overload Engine" / "Charged Field":
--  At the start of the turn, units standing inside Anby's own territory gain
--  +2 Movement for that turn.
--  Data layer: ABILITY_GH_CHARGED_FIELD (Inactive) with
--  MODIFIER_PLAYER_UNIT_ADJUST_MOVEMENT Amount=2 via UnitAbilityModifiers —
--  the exact chain already proven in-game by "Erosive Energy Field" (-1 move).
--  Gameplay Lua grants/revokes that ability at each turn start according to
--  Map.GetPlot(x,y):GetOwner() == playerID, so the check is a turn-start
--  snapshot and the bonus lasts the whole turn.  The ability count is set
--  (not accumulated), so the several turn-start hooks stay idempotent.
--  (The official policy "Logistics" chain
--   EFFECT_ADJUST_UNIT_FRIENDLY_TERRITORY_START_MOVEMENT on TraitModifiers
--   was tried first and does not fire: in-game warrior still 2/2 in capital.)
-- ===========================================================================
local GH_ANBY_FIELD_ABILITY = "ABILITY_GH_CHARGED_FIELD";

local function SyncAnbyChargedFieldUnit(pUnit, playerID)
    if pUnit == nil then return false; end
    local ok, result = pcall(function()
        local ability = pUnit:GetAbility();
        if ability == nil then return false; end
        local inField = false;
        local x, y = pUnit:GetX(), pUnit:GetY();
        if x ~= nil and y ~= nil then
            local pPlot = Map.GetPlot(x, y);
            if pPlot ~= nil then inField = (pPlot:GetOwner() == playerID); end
        end
        local count = ability:GetAbilityCount(GH_ANBY_FIELD_ABILITY) or 0;
        if inField and count == 0 then
            ability:ChangeAbilityCount(GH_ANBY_FIELD_ABILITY, 1);
            return true;
        elseif not inField and count > 0 then
            ability:ChangeAbilityCount(GH_ANBY_FIELD_ABILITY, -count);
            return true;
        end
        return false;
    end);
    if not ok then
        Log("charged field: sync failed: " .. tostring(result));
        return false;
    end
    return result == true;
end

-- Idempotent: every turn-start hook re-evaluates the whole unit list; the
-- ability count is set (not accumulated), so repeated hooks never stack.
local function SyncAnbyChargedField(playerID)
    if not IsAnby(playerID) then return; end
    local turn = Game.GetCurrentGameTurn();
    local pPlayer = Players[playerID];
    if pPlayer == nil or pPlayer.GetUnits == nil then return; end
    local units = pPlayer:GetUnits();
    if units == nil then return; end
    local synced = 0;
    for _, pUnit in units:Members() do
        if SyncAnbyChargedFieldUnit(pUnit, playerID) then synced = synced + 1; end
    end
    Log("charged field: turn=" .. tostring(turn) .. " player=" .. tostring(playerID) ..
        " synced=" .. tostring(synced));
end

function ExposedMembers.GH.SyncAnbyChargedFieldNow(playerID)
    if not IsAnby(playerID) then return false; end
    SyncAnbyChargedField(playerID);
    return true;
end

local function OnAnbyChargedFieldTurn(playerID)
    SyncAnbyChargedField(playerID);
end

if GameEvents ~= nil and GameEvents.PlayerTurnStartComplete ~= nil then
    GameEvents.PlayerTurnStartComplete.Add(OnAnbyChargedFieldTurn);
end
if GameEvents ~= nil and GameEvents.PlayerTurnStarted ~= nil then
    GameEvents.PlayerTurnStarted.Add(OnAnbyChargedFieldTurn);
end
if Events ~= nil and Events.PlayerTurnActivated ~= nil then
    Events.PlayerTurnActivated.Add(OnAnbyChargedFieldTurn);
end

-- ===========================================================================
--  Nekomiya Mana leader ability "Blade Claw Assault" - "Predator Bloodline"
--  When one of Neko's military units kills an enemy combat unit in combat,
--  50% chance the killed enemy is converted into a Builder and captured.
--  * Event: GameEvents.OnCombatOccurred(attackerPlayerID, attackerUnitID,
--    defenderPlayerID, defenderUnitID) - a gameplay-context event (used by
--    the official CivRoyale/Pirates scenario scripts).  The killed unit
--    still exists as an object but reports IsDead()/IsDelayedDeath().
--  * NOTE: by the time the event fires, the killed unit's GetX()/GetY() is
--    invalid (-9999) because it has already been removed, so the Builder is
--    placed at the surviving winner's plot (falls back to the killed unit's
--    plot if it is still a valid coordinate).
--  * "Enemy combat unit" = not a civilian: GetCombat()>0 or GetRangedCombat()>0
--    (with a pcall fallback to GameInfo.Units[type]).  "Converted into a
--    Builder and captured" = create a Builder owned by Neko's player.
-- ===========================================================================
local GH_PREDATOR_LEADER = "LEADER_NEKO";
local GH_PREDATOR_CHANCE = 50;            -- percent
local GH_PREDATOR_UNIT = "UNIT_BUILDER";

local function IsPredatorLeader(playerID)
    if playerID == nil or playerID < 0 then return false; end
    local cfg = PlayerConfigurations[playerID];
    return cfg ~= nil and cfg:GetLeaderTypeName() == GH_PREDATOR_LEADER;
end

local function IsPredatorCombatUnit(pUnit)
    if pUnit == nil then return false; end
    local ok, combat, ranged = pcall(function()
        return pUnit:GetCombat(), pUnit:GetRangedCombat();
    end);
    if ok and combat ~= nil and ranged ~= nil then
        if combat > 0 or ranged > 0 then return true; end
        return false;
    end
    local okType, unitType = pcall(function() return pUnit:GetType(); end);
    if okType and unitType ~= nil then
        local info = GameInfo.Units[unitType];
        if info ~= nil and ((info.Combat or 0) > 0 or (info.RangedCombat or 0) > 0) then
            return true;
        end
    end
    return false;
end

local function IsPredatorKilled(pUnit)
    if pUnit == nil then return false; end
    local ok, dead = pcall(function() return pUnit:IsDead(); end);
    if ok and dead then return true; end
    local ok2, delayed = pcall(function() return pUnit:IsDelayedDeath(); end);
    if ok2 and delayed then return true; end
    return false;
end

local function FindPredatorUnit(playerID, unitID)
    if playerID == nil or playerID < 0 then return nil; end
    if unitID == nil or unitID < 0 then return nil; end
    local pPlayer = Players[playerID];
    if pPlayer == nil then return nil; end
    local units = pPlayer:GetUnits();
    if units == nil then return nil; end
    return units:FindID(unitID);
end

local function TryPredatorConvert(pWinnerPlayer, pWinnerUnit, pKilledUnit)
    if pWinnerPlayer == nil or pKilledUnit == nil then return; end
    if not IsPredatorCombatUnit(pKilledUnit) then return; end
    local roll = math.random(1, 100);
    if roll > GH_PREDATOR_CHANCE then
        Log("Predator Bloodline: roll=" .. tostring(roll) .. " no capture");
        return;
    end
    local unitInfo = GameInfo.Units[GH_PREDATOR_UNIT];
    if unitInfo == nil then return; end
    local units = pWinnerPlayer:GetUnits();
    if units == nil then return; end
    local x, y = nil, nil;
    local okKill, kx, ky = pcall(function() return pKilledUnit:GetX(), pKilledUnit:GetY(); end);
    if okKill and kx ~= nil and ky ~= nil and kx >= 0 and ky >= 0 then
        x, y = kx, ky;
    end
    if x == nil or y == nil then
        if pWinnerUnit == nil then return; end
        local okWin, wx, wy = pcall(function() return pWinnerUnit:GetX(), pWinnerUnit:GetY(); end);
        if not okWin or wx == nil or wy == nil or wx < 0 or wy < 0 then return; end
        x, y = wx, wy;
    end
    local newUnit = units:Create(unitInfo.Index, x, y);
    if newUnit ~= nil then
        Log("Predator Bloodline: captured at " .. tostring(x) .. "," .. tostring(y) .. " roll=" .. tostring(roll));
    else
        Log("Predator Bloodline: create failed at " .. tostring(x) .. "," .. tostring(y));
    end
end

local function OnPredatorCombat(attackerPlayerID, attackerUnitID, defenderPlayerID, defenderUnitID)
    -- Attacker (Neko) killed the defender (enemy combat unit)
    if IsPredatorLeader(attackerPlayerID) and not IsPredatorLeader(defenderPlayerID) then
        local pDefender = FindPredatorUnit(defenderPlayerID, defenderUnitID);
        if IsPredatorKilled(pDefender) then
            local pWinner = FindPredatorUnit(attackerPlayerID, attackerUnitID);
            TryPredatorConvert(Players[attackerPlayerID], pWinner, pDefender);
        end
        return;
    end
    -- Defender (Neko) killed the attacker (enemy combat unit)
    if IsPredatorLeader(defenderPlayerID) and not IsPredatorLeader(attackerPlayerID) then
        local pAttacker = FindPredatorUnit(attackerPlayerID, attackerUnitID);
        if IsPredatorKilled(pAttacker) then
            local pWinner = FindPredatorUnit(defenderPlayerID, defenderUnitID);
            TryPredatorConvert(Players[defenderPlayerID], pWinner, pAttacker);
        end
        return;
    end
end

if GameEvents ~= nil and GameEvents.OnCombatOccurred ~= nil then
    GameEvents.OnCombatOccurred.Add(OnPredatorCombat);
    Log("Predator Bloodline: OnCombatOccurred registered");
end

-- ===========================================================================
--  Nekomiya Mana leader ability "Blade Claw Assault" - "Predator Bloodline"
--  When one of Neko's military units kills an enemy combat unit in combat,
--  50% chance the killed enemy is converted into a Builder and captured.
--  * Event: GameEvents.OnCombatOccurred(attackerPlayerID, attackerUnitID,
--    defenderPlayerID, defenderUnitID) - a gameplay-context event (used by
--    the official CivRoyale/Pirates scenario scripts).  The killed unit
--    still exists as an object but reports IsDead()/IsDelayedDeath().
--  * NOTE: by the time the event fires, the killed unit's GetX()/GetY() is
--    invalid (-9999) because it has already been removed, so the Builder is
--    placed at the surviving winner's plot (falls back to the killed unit's
--    plot if it is still a valid coordinate).
--  * "Enemy combat unit" = not a civilian: GetCombat()>0 or GetRangedCombat()>0
--    (with a pcall fallback to GameInfo.Units[type]).  "Converted into a
--    Builder and captured" = create a Builder owned by Neko's player.
-- ===========================================================================
local GH_PREDATOR_LEADER = "LEADER_NEKO";
local GH_PREDATOR_CHANCE = 50;            -- percent
local GH_PREDATOR_UNIT = "UNIT_BUILDER";

local function IsPredatorLeader(playerID)
    if playerID == nil or playerID < 0 then return false; end
    local cfg = PlayerConfigurations[playerID];
    return cfg ~= nil and cfg:GetLeaderTypeName() == GH_PREDATOR_LEADER;
end

local function IsPredatorCombatUnit(pUnit)
    if pUnit == nil then return false; end
    local ok, combat, ranged = pcall(function()
        return pUnit:GetCombat(), pUnit:GetRangedCombat();
    end);
    if ok and combat ~= nil and ranged ~= nil then
        if combat > 0 or ranged > 0 then return true; end
        return false;
    end
    local okType, unitType = pcall(function() return pUnit:GetType(); end);
    if okType and unitType ~= nil then
        local info = GameInfo.Units[unitType];
        if info ~= nil and ((info.Combat or 0) > 0 or (info.RangedCombat or 0) > 0) then
            return true;
        end
    end
    return false;
end

local function IsPredatorKilled(pUnit)
    if pUnit == nil then return false; end
    local ok, dead = pcall(function() return pUnit:IsDead(); end);
    if ok and dead then return true; end
    local ok2, delayed = pcall(function() return pUnit:IsDelayedDeath(); end);
    if ok2 and delayed then return true; end
    return false;
end

local function FindPredatorUnit(playerID, unitID)
    if playerID == nil or playerID < 0 then return nil; end
    if unitID == nil or unitID < 0 then return nil; end
    local pPlayer = Players[playerID];
    if pPlayer == nil then return nil; end
    local units = pPlayer:GetUnits();
    if units == nil then return nil; end
    return units:FindID(unitID);
end

local function TryPredatorConvert(pWinnerPlayer, pWinnerUnit, pKilledUnit)
    if pWinnerPlayer == nil or pKilledUnit == nil then return; end
    if not IsPredatorCombatUnit(pKilledUnit) then return; end
    local roll = math.random(1, 100);
    if roll > GH_PREDATOR_CHANCE then
        Log("Predator Bloodline: roll=" .. tostring(roll) .. " no capture");
        return;
    end
    local unitInfo = GameInfo.Units[GH_PREDATOR_UNIT];
    if unitInfo == nil then return; end
    local units = pWinnerPlayer:GetUnits();
    if units == nil then return; end
    local x, y = nil, nil;
    local okKill, kx, ky = pcall(function() return pKilledUnit:GetX(), pKilledUnit:GetY(); end);
    if okKill and kx ~= nil and ky ~= nil and kx >= 0 and ky >= 0 then
        x, y = kx, ky;
    end
    if x == nil or y == nil then
        if pWinnerUnit == nil then return; end
        local okWin, wx, wy = pcall(function() return pWinnerUnit:GetX(), pWinnerUnit:GetY(); end);
        if not okWin or wx == nil or wy == nil or wx < 0 or wy < 0 then return; end
        x, y = wx, wy;
    end
    local newUnit = units:Create(unitInfo.Index, x, y);
    if newUnit ~= nil then
        Log("Predator Bloodline: captured at " .. tostring(x) .. "," .. tostring(y) .. " roll=" .. tostring(roll));
    else
        Log("Predator Bloodline: create failed at " .. tostring(x) .. "," .. tostring(y));
    end
end

local function OnPredatorCombat(attackerPlayerID, attackerUnitID, defenderPlayerID, defenderUnitID)
    -- Attacker (Neko) killed the defender (enemy combat unit)
    if IsPredatorLeader(attackerPlayerID) and not IsPredatorLeader(defenderPlayerID) then
        local pDefender = FindPredatorUnit(defenderPlayerID, defenderUnitID);
        if IsPredatorKilled(pDefender) then
            local pWinner = FindPredatorUnit(attackerPlayerID, attackerUnitID);
            TryPredatorConvert(Players[attackerPlayerID], pWinner, pDefender);
        end
        return;
    end
    -- Defender (Neko) killed the attacker (enemy combat unit)
    if IsPredatorLeader(defenderPlayerID) and not IsPredatorLeader(attackerPlayerID) then
        local pAttacker = FindPredatorUnit(attackerPlayerID, attackerUnitID);
        if IsPredatorKilled(pAttacker) then
            local pWinner = FindPredatorUnit(defenderPlayerID, defenderUnitID);
            TryPredatorConvert(Players[defenderPlayerID], pWinner, pAttacker);
        end
        return;
    end
end

if GameEvents ~= nil and GameEvents.OnCombatOccurred ~= nil then
    GameEvents.OnCombatOccurred.Add(OnPredatorCombat);
    Log("Predator Bloodline: OnCombatOccurred registered");
end

-- 30g. 《辉光武装》/ Radiant Armament shared gameplay API
-- ===========================================================================
--  Starlight - Billy Kid: "Radiant Armament" / "辉光武装"
--  Gold purchase of the next normal promotion.
-- ===========================================================================

if ExposedMembers == nil then ExposedMembers = {}; end
ExposedMembers.GH = ExposedMembers.GH or {};

local GH_RA_LEADER = "LEADER_STARBILLY";
local GH_RA_PURCHASES_KEY = "GH_RadiantArmamentGoldPurchases";

local function LogRadiantArmament(message)
    print("[GentleHouse] [RadiantArmament] " .. tostring(message));
end

local function IsStarBilly(playerID)
    if playerID == nil or playerID < 0 then return false; end
    local cfg = PlayerConfigurations[playerID];
    return cfg ~= nil and cfg:GetLeaderTypeName() == GH_RA_LEADER;
end

local function GetPurchaseCount(pUnit)
    if pUnit == nil or pUnit.GetProperty == nil then return 0; end
    local ok, raw = pcall(function() return pUnit:GetProperty(GH_RA_PURCHASES_KEY); end);
    if not ok then return 0; end
    local count = tonumber(raw) or 0;
    if count < 0 then count = 0; end
    return math.floor(count);
end

-- Some rulesets expose GetLevel only to UI scripts.  Gameplay-side code can
-- still price the next promotion from GetExperienceForNextLevel(); when the
-- level reader is unavailable, use 0 and rely on the XP threshold for maxing.
local function GetExperienceLevel(exp)
    if exp == nil or exp.GetLevel == nil then return 0; end
    local ok, value = pcall(function() return exp:GetLevel(); end);
    if not ok then return 0; end
    return tonumber(value) or 0;
end

local function GetUnit(playerID, unitID)
    local pPlayer = Players[playerID];
    if pPlayer == nil or pPlayer.GetUnits == nil then return nil, nil; end
    local units = pPlayer:GetUnits();
    if units == nil or units.FindID == nil then return pPlayer, nil; end
    return pPlayer, units:FindID(unitID);
end

local function GetCostInfo(playerID, unitID)
    local info = {
        eligible = false,
        reason = "invalid",
        cost = 0,
        xpNeed = 0,
        currentXP = 0,
        purchases = 0,
        multiplier = 0,
        level = 0,
        gold = 0,
    };
    local pPlayer, pUnit = GetUnit(playerID, unitID);
    if pPlayer == nil then info.reason = "no_player"; return info; end
    if not IsStarBilly(playerID) then info.reason = "not_starbilly"; return info; end
    local treasury = pPlayer:GetTreasury();
    if treasury ~= nil and treasury.GetGoldBalance ~= nil then
        local okGold, gold = pcall(function() return treasury:GetGoldBalance(); end);
        if okGold and gold ~= nil then info.gold = tonumber(gold) or 0; end
    end
    if pUnit == nil then info.reason = "missing_unit"; return info; end
    if pUnit:GetOwner() ~= playerID then info.reason = "not_owned"; return info; end

    local unitDef = GameInfo.Units[pUnit:GetType()];
    if unitDef == nil or unitDef.PromotionClass == nil
       or unitDef.PromotionClass == "" or unitDef.PromotionClass == "PROMOTION_CLASS_NONE" then
        info.reason = "no_promotion";
        return info;
    end
    -- Apostles and Spies use the separate random-promotion picker.  They are
    -- deliberately handled by the vanilla action, not this Gold button.
    if (tonumber(unitDef.NumRandomChoices) or 0) > 0 then
        info.reason = "random_promotion";
        return info;
    end
    local exp = pUnit:GetExperience();
    if exp == nil then info.reason = "no_experience"; return info; end

    local xpNeed = tonumber(exp:GetExperienceForNextLevel()) or 0;
    local currentXP = tonumber(exp:GetExperiencePoints()) or 0;
    local level = GetExperienceLevel(exp);
    info.xpNeed = xpNeed;
    info.currentXP = currentXP;
    info.level = level;
    info.purchases = GetPurchaseCount(pUnit);

    local canPromote = false;
    if exp.CanPromote ~= nil then
        local ok, value = pcall(function() return exp:CanPromote(); end);
        if ok then canPromote = value == true; end
    end
    if xpNeed <= 0 then
        info.reason = "maxed";
        return info;
    end
    if canPromote or currentXP >= xpNeed then
        info.reason = "already_ready";
        return info;
    end
    local maxLevel = tonumber(GlobalParameters.EXPERIENCE_MAX_LEVEL) or 6;
    if level >= maxLevel then
        info.reason = "maxed";
        return info;
    end

    info.eligible = true;
    info.reason = "eligible";
    -- First purchase: x2.  Every later Gold promotion on this unit doubles
    -- the multiplier again: x4, x8, x16...
    info.multiplier = 2 ^ (info.purchases + 1);
    info.cost = math.floor(xpNeed * info.multiplier + 0.5);
    return info;
end

function ExposedMembers.GH.GetRadiantArmamentInfo(playerID, unitID)
    return GetCostInfo(playerID, unitID);
end

function ExposedMembers.GH.PurchaseRadiantArmament(playerID, unitID)
    local info = GetCostInfo(playerID, unitID);
    local result = {
        success = false,
        ready = false,
        reason = info.reason,
        cost = info.cost,
        xpNeed = info.xpNeed,
        currentXP = info.currentXP,
        purchases = info.purchases,
        multiplier = info.multiplier,
        unitID = unitID,
    };
    if not info.eligible then return result; end

    local pPlayer, pUnit = GetUnit(playerID, unitID);
    if pPlayer == nil or pUnit == nil then result.reason = "missing_unit"; return result; end
    local treasury = pPlayer:GetTreasury();
    if treasury == nil or treasury.ChangeGoldBalance == nil then
        result.reason = "no_treasury";
        return result;
    end
    if info.gold < info.cost then
        result.reason = "not_enough_gold";
        return result;
    end
    local exp = pUnit:GetExperience();
    if exp == nil or exp.ChangeExperience == nil then
        result.reason = "no_experience";
        return result;
    end
    local delta = info.xpNeed - info.currentXP;
    if delta <= 0 then
        result.reason = "already_ready";
        return result;
    end

    -- Pay first.  If the XP change fails, refund immediately.
    local paid, payError = pcall(function() treasury:ChangeGoldBalance(-info.cost); end);
    if not paid then
        LogRadiantArmament("gold deduction failed player=" .. tostring(playerID)
            .. " unit=" .. tostring(unitID) .. " err=" .. tostring(payError));
        result.reason = "payment_failed";
        return result;
    end
    if exp.SetExperienceLocked ~= nil then
        pcall(function() exp:SetExperienceLocked(false); end);
    end
    local changed, xpError = pcall(function() exp:ChangeExperience(delta); end);
    if not changed then
        pcall(function() treasury:ChangeGoldBalance(info.cost); end);
        LogRadiantArmament("xp grant failed, refunded player=" .. tostring(playerID)
            .. " unit=" .. tostring(unitID) .. " err=" .. tostring(xpError));
        result.reason = "xp_failed";
        return result;
    end

    local purchases = info.purchases + 1;
    pcall(function() pUnit:SetProperty(GH_RA_PURCHASES_KEY, purchases); end);
    result.success = true;
    result.reason = "purchased";
    result.purchases = purchases;
    result.newXP = tonumber(exp:GetExperiencePoints()) or 0;
    result.newLevel = GetExperienceLevel(exp);
    if result.newLevel <= 0 then result.newLevel = info.level; end
    if exp.CanPromote ~= nil then
        local ok, value = pcall(function() return exp:CanPromote(); end);
        if ok then result.ready = value == true; end
    end
    if not result.ready and result.newXP >= info.xpNeed then result.ready = true; end
    LogRadiantArmament("purchased player=" .. tostring(playerID)
        .. " unit=" .. tostring(unitID)
        .. " level=" .. tostring(info.level)
        .. " xpNeed=" .. tostring(info.xpNeed)
        .. " partialXP=" .. tostring(info.currentXP)
        .. " cost=" .. tostring(info.cost)
        .. " multiplier=" .. tostring(info.multiplier)
        .. " purchases=" .. tostring(purchases)
        .. " ready=" .. tostring(result.ready));
    return result;
end

-- ===========================================================================
--  Neko - "Curious Left Tail" (part): all owned water tiles gain
--  +2 Food, +1 Production, +1 Science and +1 Culture per era.
--  All stacks are attached by Lua on load/turn start as the player's era
--  advances and tracked in a game property.  The first sync (first turn start
--  or load) attaches the tier-1 stack, so the bonus is active from the start
--  of the game and existing saves are back-filled.  The modifier is
--  MODIFIER_PLAYER_ADJUST_PLOT_YIELD with a TerrainClass=Water requirement,
--  covering every owned water plot (not only worked plots, with no city
--  population limit).
-- ===========================================================================
local GH_NEKO_WATER_ERA_LEADER = "LEADER_NEKO";
local GH_NEKO_WATER_ERA_STATE = "GH_NekoCuriousLeftWaterEra_";
local GH_NEKO_WATER_ERA_MAX = 12;

local function IsNekoWaterEraLeader(playerID)
    if playerID == nil or playerID < 0 then return false; end
    local cfg = PlayerConfigurations[playerID];
    return cfg ~= nil and cfg:GetLeaderTypeName() == GH_NEKO_WATER_ERA_LEADER;
end

local function SyncNekoCuriousLeftWaterEra(playerID)
    if not IsNekoWaterEraLeader(playerID) then return; end
    local pPlayer = Players[playerID];
    if pPlayer == nil then return; end
    local okEra, rawEra = pcall(function() return pPlayer:GetEra(); end);
    if not okEra then
        Log("neko curious left water era: GetEra failed " .. tostring(rawEra));
        return;
    end
    local era = math.floor(tonumber(rawEra) or 0);
    local target = era + 1;
    if target < 1 then target = 1; end
    if target > GH_NEKO_WATER_ERA_MAX then target = GH_NEKO_WATER_ERA_MAX; end
    local key = GH_NEKO_WATER_ERA_STATE .. tostring(playerID);
    -- Game:GetProperty returns ZERO values (not nil) when the property does not
    -- exist; read into a local before tonumber().
    local saved = Game:GetProperty(key);
    local applied = 0;
    if saved ~= nil and saved ~= "" then
        applied = math.floor(tonumber(saved) or 0);
    end
    if applied < 0 then applied = 0; end
    if target <= applied then return; end
    for stack = applied + 1, target do
        pPlayer:AttachModifierByID("GH_NEKO_CURIOUS_LEFT_WATER_T" .. tostring(stack) .. "_FOOD");
        pPlayer:AttachModifierByID("GH_NEKO_CURIOUS_LEFT_WATER_T" .. tostring(stack) .. "_PRODUCTION");
        pPlayer:AttachModifierByID("GH_NEKO_CURIOUS_LEFT_WATER_T" .. tostring(stack) .. "_SCIENCE");
        pPlayer:AttachModifierByID("GH_NEKO_CURIOUS_LEFT_WATER_T" .. tostring(stack) .. "_CULTURE");
        applied = stack;
        Game:SetProperty(key, tostring(applied));
        Log("neko curious left water era: granted stack=" .. tostring(stack)
            .. " era=" .. tostring(era) .. " player=" .. tostring(playerID));
    end
end

local function OnNekoCuriousLeftTurnStarted(playerID)
    SyncNekoCuriousLeftWaterEra(playerID);
end

if GameEvents ~= nil and GameEvents.PlayerTurnStarted ~= nil then
    GameEvents.PlayerTurnStarted.Add(OnNekoCuriousLeftTurnStarted);
end
if Events ~= nil and Events.LoadGameViewStateDone ~= nil and Events.LoadGameViewStateDone.Add ~= nil then
    Events.LoadGameViewStateDone.Add(function()
        local okPlayers, allPlayers = pcall(function() return Game.GetPlayers(); end);
        if okPlayers and allPlayers ~= nil then
            for _, pPlayer in pairs(allPlayers) do
                if pPlayer ~= nil then
                    SyncNekoCuriousLeftWaterEra(pPlayer:GetID());
                end
            end
        else
            local localPlayer = Game.GetLocalPlayer();
            if localPlayer ~= nil and localPlayer >= 0 then
                SyncNekoCuriousLeftWaterEra(localPlayer);
            end
        end
    end);
end
if Events ~= nil and Events.PlayerEraChanged ~= nil and Events.PlayerEraChanged.Add ~= nil then
    Events.PlayerEraChanged.Add(function(playerID, era)
        SyncNekoCuriousLeftWaterEra(playerID);
    end);
end

Log("neko curious left water era: hooks registered");

-- ===========================================================================
--  Neko - "Lucky Right Tail" (part): cities with a completed Harbor can buy
--  Settler, Builder, Trader and Archaeologist with Gold at half price.
--  The four purchase-cost modifiers carry the city requirement
--  GH_REQSET_NEKO_CITY_HAS_HARBOR, so they apply only in cities that have
--  completed the Harbor district (buildings in it are irrelevant).  They are
--  attached once per Neko player by Lua so existing saves are back-filled.
-- ===========================================================================
local GH_NEKO_LUCKY_PURCHASE_STATE = "GH_NekoLuckyRightPurchase_";
local GH_NEKO_LUCKY_PURCHASE_IDS = {
    "GH_NEKO_LUCKY_RIGHT_PURCHASE_SETTLER",
    "GH_NEKO_LUCKY_RIGHT_PURCHASE_BUILDER",
    "GH_NEKO_LUCKY_RIGHT_PURCHASE_TRADER",
    "GH_NEKO_LUCKY_RIGHT_PURCHASE_ARCHAEOLOGIST",
};

local function IsNekoLuckyRightLeader(playerID)
    if playerID == nil or playerID < 0 then return false; end
    local cfg = PlayerConfigurations[playerID];
    return cfg ~= nil and cfg:GetLeaderTypeName() == "LEADER_NEKO";
end

local function SyncNekoLuckyRightPurchase(playerID)
    if not IsNekoLuckyRightLeader(playerID) then return; end
    local pPlayer = Players[playerID];
    if pPlayer == nil then return; end
    local key = GH_NEKO_LUCKY_PURCHASE_STATE .. tostring(playerID);
    local saved = Game:GetProperty(key);
    -- GetProperty may return the value as either a number or a string; compare
    -- numerically so a stored 1 is recognized in either form.
    if saved ~= nil and (tonumber(saved) or 0) >= 1 then return; end
    for _, modifierID in ipairs(GH_NEKO_LUCKY_PURCHASE_IDS) do
        pPlayer:AttachModifierByID(modifierID);
    end
    Game:SetProperty(key, "1");
    Log("neko lucky right purchase discount: attached player=" .. tostring(playerID));
end

local function OnNekoLuckyRightTurnStarted(playerID)
    SyncNekoLuckyRightPurchase(playerID);
end

if GameEvents ~= nil and GameEvents.PlayerTurnStarted ~= nil then
    GameEvents.PlayerTurnStarted.Add(OnNekoLuckyRightTurnStarted);
end
if Events ~= nil and Events.LoadGameViewStateDone ~= nil and Events.LoadGameViewStateDone.Add ~= nil then
    Events.LoadGameViewStateDone.Add(function()
        local okPlayers, allPlayers = pcall(function() return Game.GetPlayers(); end);
        if okPlayers and allPlayers ~= nil then
            for _, pPlayer in pairs(allPlayers) do
                if pPlayer ~= nil then
                    SyncNekoLuckyRightPurchase(pPlayer:GetID());
                end
            end
        else
            local localPlayer = Game.GetLocalPlayer();
            if localPlayer ~= nil and localPlayer >= 0 then
                SyncNekoLuckyRightPurchase(localPlayer);
            end
        end
    end);
end

Log("neko lucky right purchase discount: hooks registered");

-- ===========================================================================
--  Neko - "Predator Bloodline" (part): Harbor build-charge production.
--  A Builder standing on the tile of one of the player's Harbor districts can
--  spend ONE of its remaining build charges to advance the owning city's
--  current production by 5% of that item's total cost.  All production
--  categories (units, districts, buildings/wonders, projects) are handled by
--  the UI, which resolves the current item's total cost and remaining cost;
--  gameplay re-validates the unit, Harbor tile, city, production queue and
--  charge count before applying AddProgress.  The added amount is clamped to
--  the remaining cost, so any excess from the 5% is discarded and never spills
--  into the next production item.  After a successful use the Builder's
--  remaining movement is set to zero.
--
--  The standard Lua API exposes Unit:GetBuildCharges() but no setter.  To
--  spend exactly one charge, the script activates the next unused hidden unit
--  ability (20 are defined); each carries
--  MODIFIER_UNIT_ADJUST_BUILDER_CHARGES (-1) on the unit's own collection.
--  The charge count is read before and after activation and the use is
--  rejected/rolled back unless it drops by exactly one.  Used ability stacks
--  are stored on the unit, so consumed charges persist through save/load
--  without a separate bookkeeping property.
-- ===========================================================================
local GH_NEKO_PREDATOR_CHARGE_MAX = 20;
local GH_NEKO_PREDATOR_CHARGE_PERCENT = 5;
local GH_NEKO_PREDATOR_CHARGE_PREFIX = "ABILITY_GH_NEKO_PREDATOR_CHARGE_";

local function IsNekoPredatorChargeLeader(playerID)
    if playerID == nil or playerID < 0 then return false; end
    local cfg = PlayerConfigurations[playerID];
    return cfg ~= nil and cfg:GetLeaderTypeName() == "LEADER_NEKO";
end

local function FindNekoPredatorChargeUnit(playerID, unitID)
    if playerID == nil or playerID < 0 then return nil; end
    if unitID == nil or unitID < 0 then return nil; end
    local pPlayer = Players[playerID];
    if pPlayer == nil or pPlayer.GetUnits == nil then return nil; end
    local units = pPlayer:GetUnits();
    if units == nil or units.FindID == nil then return nil; end
    return units:FindID(unitID);
end

local function IsNekoPredatorChargeBuilder(pUnit)
    if pUnit == nil then return false; end
    local okType, unitType = pcall(function() return pUnit:GetType(); end);
    if not okType or unitType == nil then return false; end
    local info = GameInfo.Units[unitType];
    if info == nil then return false; end
    -- Base-game Builders (and any civilian builder-type unit with build
    -- charges) qualify.  Military Engineers (SUPPORT) and Roman Legions
    -- (LAND_COMBAT) are deliberately not Builders.
    if info.FormationClass ~= "FORMATION_CLASS_CIVILIAN" then return false; end
    return (info.BuildCharges or 0) > 0;
end

local function GetNekoPredatorChargeCount(pUnit)
    if pUnit == nil then return nil; end
    local ok, charges = pcall(function() return pUnit:GetBuildCharges(); end);
    if not ok or charges == nil then return nil; end
    return math.floor(tonumber(charges) or 0);
end

local function FindNekoPredatorHarborCity(playerID, pUnit)
    if playerID == nil or pUnit == nil then return nil; end
    local pPlayer = Players[playerID];
    if pPlayer == nil or pPlayer.GetCities == nil then return nil; end
    local harbor = GameInfo.Districts["DISTRICT_HARBOR"];
    if harbor == nil then return nil; end
    local okXY, ux, uy = pcall(function() return pUnit:GetX(), pUnit:GetY(); end);
    if not okXY or ux == nil or uy == nil or ux < 0 or uy < 0 then return nil; end
    local cities = pPlayer:GetCities();
    if cities == nil then return nil; end
    for _, pCity in cities:Members() do
        local okDistrict, pDistrict = pcall(function()
            return pCity:GetDistricts():GetDistrict(harbor.Index);
        end);
        if okDistrict and pDistrict ~= nil then
            local okDXY, dx, dy = pcall(function()
                return pDistrict:GetX(), pDistrict:GetY();
            end);
            if okDXY and dx == ux and dy == uy then
                return pCity;
            end
        end
    end
    return nil;
end

local function ConsumeNekoPredatorCharge(pUnit, chargesBefore)
    local okAbility, ability = pcall(function() return pUnit:GetAbility(); end);
    if okAbility and ability ~= nil
       and ability.GetAbilityCount ~= nil and ability.ChangeAbilityCount ~= nil then
        local foundSlot = false;
        for index = 1, GH_NEKO_PREDATOR_CHARGE_MAX do
            local abilityName = GH_NEKO_PREDATOR_CHARGE_PREFIX .. string.format("%02d", index);
            local okGet, count = pcall(function() return ability:GetAbilityCount(abilityName); end);
            if okGet and (tonumber(count) or 0) == 0 then
                foundSlot = true;
                local okChange, changeErr = pcall(function()
                    ability:ChangeAbilityCount(abilityName, 1);
                end);
                if not okChange then
                    Log("neko predator charge: ChangeAbilityCount failed ability=" ..
                        tostring(abilityName) .. " err=" .. tostring(changeErr));
                    break;
                end
                local after = GetNekoPredatorChargeCount(pUnit);
                if after ~= nil and after == chargesBefore - 1 then
                    return true, { mode = "ability", ability = abilityName };
                end
                pcall(function() ability:ChangeAbilityCount(abilityName, -1); end);
                Log("neko predator charge: ability did not reduce one charge ability=" ..
                    tostring(abilityName) .. " before=" .. tostring(chargesBefore) ..
                    " after=" .. tostring(after));
                break;
            end
        end
        if not foundSlot then
            Log("neko predator charge: no unused hidden ability slot (max=" ..
                tostring(GH_NEKO_PREDATOR_CHARGE_MAX) .. ")");
        end
    else
        Log("neko predator charge: Unit:GetAbility unavailable err=" .. tostring(ability));
    end

    -- The standard Lua API has no build-charge setter.  These paths are
    -- defensive fallbacks for custom GameCore builds that may expose one.
    if pUnit.ChangeBuildCharges ~= nil then
        local ok, err = pcall(function() pUnit:ChangeBuildCharges(-1); end);
        if ok then
            local after = GetNekoPredatorChargeCount(pUnit);
            if after ~= nil and after == chargesBefore - 1 then
                return true, { mode = "unit.ChangeBuildCharges" };
            end
            Log("neko predator charge: unit.ChangeBuildCharges did not reduce one charge before=" ..
                tostring(chargesBefore) .. " after=" .. tostring(after));
        else
            Log("neko predator charge: unit.ChangeBuildCharges failed err=" .. tostring(err));
        end
    end
    if pUnit.SetBuildCharges ~= nil then
        local ok, err = pcall(function() pUnit:SetBuildCharges(chargesBefore - 1); end);
        if ok then
            local after = GetNekoPredatorChargeCount(pUnit);
            if after ~= nil and after == chargesBefore - 1 then
                return true, { mode = "unit.SetBuildCharges", previous = chargesBefore };
            end
            Log("neko predator charge: unit.SetBuildCharges did not reduce one charge before=" ..
                tostring(chargesBefore) .. " after=" .. tostring(after));
        else
            Log("neko predator charge: unit.SetBuildCharges failed err=" .. tostring(err));
        end
    end
    if UnitManager ~= nil and UnitManager.ChangeBuildCharges ~= nil then
        local ok, err = pcall(function() UnitManager.ChangeBuildCharges(pUnit, -1); end);
        if ok then
            local after = GetNekoPredatorChargeCount(pUnit);
            if after ~= nil and after == chargesBefore - 1 then
                return true, { mode = "UnitManager.ChangeBuildCharges" };
            end
            Log("neko predator charge: UnitManager.ChangeBuildCharges did not reduce one charge before=" ..
                tostring(chargesBefore) .. " after=" .. tostring(after));
        else
            Log("neko predator charge: UnitManager.ChangeBuildCharges failed err=" .. tostring(err));
        end
    end
    return false, nil;
end

local function RestoreNekoPredatorCharge(pUnit, spendInfo)
    if pUnit == nil or spendInfo == nil then return; end
    local mode = spendInfo.mode;
    if mode == "ability" then
        pcall(function() pUnit:GetAbility():ChangeAbilityCount(spendInfo.ability, -1); end);
    elseif mode == "unit.ChangeBuildCharges" and pUnit.ChangeBuildCharges ~= nil then
        pcall(function() pUnit:ChangeBuildCharges(1); end);
    elseif mode == "unit.SetBuildCharges" and pUnit.SetBuildCharges ~= nil then
        pcall(function() pUnit:SetBuildCharges(spendInfo.previous); end);
    elseif mode == "UnitManager.ChangeBuildCharges" then
        if UnitManager ~= nil and UnitManager.ChangeBuildCharges ~= nil then
            pcall(function() UnitManager.ChangeBuildCharges(pUnit, 1); end);
        end
    end
end

local function ClearNekoPredatorMovement(pUnit)
    if pUnit == nil then return false; end
    local okGet, rawMoves = pcall(function() return pUnit:GetMovesRemaining(); end);
    if not okGet or rawMoves == nil then return false; end
    local movesLeft = tonumber(rawMoves) or 0;
    if movesLeft <= 0 then return true; end
    if pUnit.ChangeMovesRemaining ~= nil then
        pcall(function() pUnit:ChangeMovesRemaining(-movesLeft); end);
    end
    local okAfter, afterRaw = pcall(function() return pUnit:GetMovesRemaining(); end);
    local after = tonumber(afterRaw) or 0;
    if okAfter and after <= 0 then return true; end
    if UnitManager ~= nil and UnitManager.ChangeMovesRemaining ~= nil then
        local left = movesLeft;
        if okAfter and after > 0 then left = after; end
        pcall(function() UnitManager.ChangeMovesRemaining(pUnit, -left); end);
    end
    local okFinal, finalRaw = pcall(function() return pUnit:GetMovesRemaining(); end);
    local finalLeft = tonumber(finalRaw) or 0;
    if okFinal and finalLeft <= 0 then return true; end
    Log("neko predator charge: could not clear movement unit=" .. tostring(pUnit:GetID()) ..
        " moves=" .. tostring(movesLeft) .. " left=" .. tostring(finalRaw));
    return false;
end

-- UI-facing state.  The UI hides the fish button for anything that is not an
-- owned Builder; for a Builder it shows the button disabled with one of the
-- reason strings computed on the UI side.
function ExposedMembers.GH.GetNekoPredatorChargeState(playerID, unitID)
    if not IsNekoPredatorChargeLeader(playerID) then return nil; end
    local pUnit = FindNekoPredatorChargeUnit(playerID, unitID);
    if pUnit == nil then return nil; end
    local state = {
        isBuilder = IsNekoPredatorChargeBuilder(pUnit),
        charges = GetNekoPredatorChargeCount(pUnit) or 0,
        onHarbor = false,
        cityID = -1,
    };
    if state.isBuilder then
        local pCity = FindNekoPredatorHarborCity(playerID, pUnit);
        if pCity ~= nil then
            state.onHarbor = true;
            state.cityID = pCity:GetID();
        end
    end
    return state;
end

function ExposedMembers.GH.SpendNekoPredatorCharge(playerID, unitID, uiTotalCost, uiRemaining, uiNextMayMatchCurrent)
    local function Reject(reason, detail)
        Log("neko predator charge rejected: " .. tostring(reason) ..
            " player=" .. tostring(playerID) .. " unit=" .. tostring(unitID) ..
            (detail ~= nil and (" " .. tostring(detail)) or ""));
        return { ok = false, reason = reason };
    end

    if not IsNekoPredatorChargeLeader(playerID) then
        return Reject("not_neko");
    end
    local pUnit = FindNekoPredatorChargeUnit(playerID, unitID);
    if pUnit == nil then return Reject("no_unit"); end
    if not IsNekoPredatorChargeBuilder(pUnit) then return Reject("not_builder"); end
    local pCity = FindNekoPredatorHarborCity(playerID, pUnit);
    if pCity == nil then return Reject("not_harbor"); end
    local chargesBefore = GetNekoPredatorChargeCount(pUnit);
    if chargesBefore == nil or chargesBefore <= 0 then return Reject("no_charges"); end
    local total = math.floor(tonumber(uiTotalCost) or 0);
    local remaining = math.floor(tonumber(uiRemaining) or 0);
    if total <= 0 or remaining <= 0 then
        return Reject("invalid_production", "total=" .. tostring(total) .. " remaining=" .. tostring(remaining));
    end
    if remaining > total then remaining = total; end
    local bq = pCity:GetBuildQueue();
    if bq == nil then return Reject("no_build_queue"); end
    local okCur, current = pcall(function() return bq:CurrentlyBuilding(); end);
    if not okCur or current == nil then return Reject("no_production"); end

    -- Spend the charge first so a failure to pay can never grant production.
    local spent, spendInfo = ConsumeNekoPredatorCharge(pUnit, chargesBefore);
    if not spent then return Reject("charge_failed"); end

    local gain = math.floor(total * GH_NEKO_PREDATOR_CHARGE_PERCENT / 100);
    if gain < 1 then gain = 1; end
    if gain > remaining then gain = remaining; end

    local okAdd, addErr = pcall(function() bq:AddProgress(gain); end);
    if not okAdd then
        RestoreNekoPredatorCharge(pUnit, spendInfo);
        return Reject("progress_failed", "err=" .. tostring(addErr));
    end

    local completed = (gain >= remaining);
    -- Only force-complete if AddProgress did not complete the item by itself.
    -- Also skip forcing when the next queued item is the same production type:
    -- CurrentlyBuilding() would be identical before and after an automatic
    -- advance, so forcing could wrongly finish the next queue entry too.
    if completed and uiNextMayMatchCurrent ~= true and bq.FinishProgress ~= nil then
        local okStill, still = pcall(function() return bq:CurrentlyBuilding(); end);
        if okStill and still == current then
            pcall(function() bq:FinishProgress(); end);
        end
    end

    local movesCleared = ClearNekoPredatorMovement(pUnit);
    local chargesAfter = GetNekoPredatorChargeCount(pUnit);
    if chargesAfter == nil then chargesAfter = chargesBefore - 1; end

    Log("neko predator charge: player=" .. tostring(playerID) ..
        " unit=" .. tostring(unitID) .. " city=" .. tostring(pCity:GetID()) ..
        " total=" .. tostring(total) .. " remaining=" .. tostring(remaining) ..
        " gain=" .. tostring(gain) .. " charges=" .. tostring(chargesBefore) ..
        "->" .. tostring(chargesAfter) .. " completed=" .. tostring(completed) ..
        " movesCleared=" .. tostring(movesCleared) ..
        " mode=" .. tostring(spendInfo and spendInfo.mode));
    return {
        ok = true,
        gain = gain,
        chargesLeft = chargesAfter,
        completed = completed,
        movementCleared = movesCleared == true,
    };
end

Log("gameplay script loaded");
""")
w(os.path.join(PROJ, "UI", "Additions", "GentleHouse_QuestBridge.lua"), """-- ===========================================================================
--  Gentle House: UI-side bridge.
--  Events.QuestChanged is a UI-context event; forward it to the gameplay script
--  via the shared ExposedMembers table so Gold can be granted on the game side.
-- ===========================================================================
local function OnQuestChanged(cityStateID, completedQuestPlayerID)
    if ExposedMembers ~= nil and ExposedMembers.GH ~= nil
       and ExposedMembers.GH.OnQuestCompleted ~= nil then
        ExposedMembers.GH.OnQuestCompleted(cityStateID, completedQuestPlayerID);
    end
end
Events.QuestChanged.Add(OnQuestChanged);

-- Domain Expansion: a district was completed in one of our cities.  The city
-- captures its district memberships (including the city center) before and
-- after; the single new non-city-center type is the one just built, and the
-- gameplay script pays out that district's base Production cost as Gold.
local mDistrictSeen = {};

local function CollectDistrictTypes(pCity)
    local set = {};
    local districts = pCity:GetDistricts();
    if districts ~= nil then
        for _, d in districts:Members() do
            local t = d:GetType();
            if t ~= nil then set[t] = true; end
        end
    end
    return set;
end

local function CityKey(playerID, cityID)
    return tostring(playerID) .. ":" .. tostring(cityID);
end

local function OnCityProductionCompleted(playerID, cityID)
    if ExposedMembers == nil or ExposedMembers.GH == nil
       or ExposedMembers.GH.OnCityDistrictCompleted == nil then
        return;
    end
    local pPlayer = Players[playerID];
    if pPlayer == nil then return; end
    local pCity = pPlayer:GetCities():FindID(cityID);
    if pCity == nil then return; end
    local now = CollectDistrictTypes(pCity);
    local key = CityKey(playerID, cityID);
    local before = mDistrictSeen[key];
    mDistrictSeen[key] = now;
    if before == nil then
        -- first completion seen for this city; nothing to diff against yet
        return;
    end
    for districtType in pairs(now) do
        local row = GameInfo.Districts[districtType];
        if row ~= nil and row.CityCenter ~= 1 and not before[districtType] then
            ExposedMembers.GH.OnCityDistrictCompleted(playerID, cityID, districtType);
        end
    end
end

if Events ~= nil and Events.CityProductionCompleted ~= nil then
    Events.CityProductionCompleted.Add(OnCityProductionCompleted);
end

-- ===========================================================================
--  Leader ability "The Industry's Go-To": after establishing a trading post
--  in a City-State, send 1 free Envoy there.
--  UI-context: poll active trading posts on every turn and on trade-route
--  capacity / activity changes.  For each City-State where the local player
--  holds a trading post (city:GetTrade():HasActiveTradingPost(playerID)),
--  notify the gameplay side once per City-State (Game property dedupe there).
-- ===========================================================================
local function CityStateTradingPosts(playerID)
    local list = {};
    local pPlayer = Players[playerID];
    if pPlayer == nil then return list; end
    for cityStateID, other in pairs(Players) do
        if other ~= nil and cityStateID ~= playerID then
            local inf = other:GetInfluence();
            if inf ~= nil and inf:CanReceiveInfluence() then
                local cap = other:GetCities():GetCapitalCity();
                if cap ~= nil and cap.GetTrade ~= nil then
                    local trade = cap:GetTrade();
                    if trade ~= nil and trade.HasActiveTradingPost ~= nil
                       and trade:HasActiveTradingPost(playerID) then
                        table.insert(list, cityStateID);
                    end
                end
            end
        end
    end
    return list;
end

local function OnTradePostsCheck()
    local playerID = Game.GetLocalPlayer();
    if playerID == nil or playerID < 0 then return; end
    if ExposedMembers == nil or ExposedMembers.GH == nil
       or ExposedMembers.GH.OnTradingPostInCityState == nil then return; end
    local list = CityStateTradingPosts(playerID);
    for _, cityStateID in ipairs(list) do
        ExposedMembers.GH.OnTradingPostInCityState(playerID, cityStateID);
    end
end

if Events ~= nil then
    if Events.TradeRouteCapacityChanged ~= nil then
        Events.TradeRouteCapacityChanged.Add(OnTradePostsCheck);
    end
    if Events.TradeRouteActivityChanged ~= nil then
        Events.TradeRouteActivityChanged.Add(OnTradePostsCheck);
    end
    if Events.PlayerTurnActivated ~= nil then
        Events.PlayerTurnActivated.Add(OnTradePostsCheck);
    end
    if Events.PlayerTurnStarted ~= nil then
        Events.PlayerTurnStarted.Add(OnTradePostsCheck);
    end
end

-- Billy Kid "Lost-Tech Construct": hand the local player's owned Oil Wells
-- ("x,y" tokens) to the gameplay script, which grants one Relic per well.
-- Player:GetImprovements() only exists on the UI side, so the scan lives here
-- and is pushed on improvement changes / turn activation.
local function BillyOilWellList()
    local playerID = Game.GetLocalPlayer();
    if playerID == nil or playerID < 0 then return nil; end
    local cfg = PlayerConfigurations[playerID];
    if cfg == nil or cfg:GetLeaderTypeName() ~= "LEADER_BILLY" then return nil; end
    local oilWell = GameInfo.Improvements["IMPROVEMENT_OIL_WELL"];
    if oilWell == nil then return nil; end
    local pPlayer = Players[playerID];
    if pPlayer == nil then return nil; end
    local pImprovements = pPlayer:GetImprovements();
    if pImprovements == nil then return nil; end
    local plots = pImprovements:GetImprovementPlots();
    if plots == nil then return nil; end
    local wells = {};
    for _, plotID in ipairs(plots) do
        local pPlot = Map.GetPlotByIndex(plotID);
        if pPlot ~= nil and pPlot:GetImprovementType() == oilWell.Index then
            wells[#wells + 1] = tostring(pPlot:GetX()) .. "," .. tostring(pPlot:GetY());
        end
    end
    return wells;
end

local function PushBillyOilWells()
    local wells = BillyOilWellList();
    if wells == nil then return; end
    if ExposedMembers ~= nil and ExposedMembers.GH ~= nil
       and ExposedMembers.GH.OnBillyOilWells ~= nil then
        ExposedMembers.GH.OnBillyOilWells(Game.GetLocalPlayer(), wells);
    end
end

if Events ~= nil then
    if Events.ImprovementAddedToMap ~= nil then
        Events.ImprovementAddedToMap.Add(PushBillyOilWells);
    end
    if Events.PlayerTurnActivated ~= nil then
        Events.PlayerTurnActivated.Add(PushBillyOilWells);
    end
    if Events.PlayerTurnStarted ~= nil then
        Events.PlayerTurnStarted.Add(PushBillyOilWells);
    end
end

-- Billy Kid "Starlight - Heroic Moment": a Historic Moment was recorded for
-- the local player this turn.  Gameplay events have no "moment recorded"
-- hook, so listen on the UI side for NOTIFICATION_PRIDE_MOMENT_RECORDED and
-- forward to the gameplay script, which grants +1 Movement for the turn.
local function IsLocalBilly()
    local localPlayer = Game.GetLocalPlayer();
    local cfg = PlayerConfigurations[localPlayer];
    return localPlayer, cfg ~= nil and cfg:GetLeaderTypeName() == "LEADER_BILLY";
end

local function OnPrideMomentNotification(playerID, notificationID)
    if playerID == nil then return; end
    local localPlayer, isBilly = IsLocalBilly();
    if not isBilly or playerID ~= localPlayer then return; end
    local momentInfo = GameInfo.Notifications["NOTIFICATION_PRIDE_MOMENT_RECORDED"];
    if momentInfo == nil then return; end
    local pNotification = NotificationManager.Find(playerID, notificationID);
    if pNotification == nil then return; end
    if pNotification:GetType() ~= momentInfo.Hash then return; end
    if ExposedMembers ~= nil and ExposedMembers.GH ~= nil
       and ExposedMembers.GH.OnBillyHistoricMoment ~= nil then
        ExposedMembers.GH.OnBillyHistoricMoment(localPlayer);
        -- 立刻给所有单位 +1 剩余移动力（本回合立即生效）
        if ExposedMembers.GH.GrantBillyHeroicMomentNow ~= nil then
            ExposedMembers.GH.GrantBillyHeroicMomentNow(localPlayer);
        end
    end
end

if Events ~= nil and Events.NotificationAdded ~= nil then
    Events.NotificationAdded.Add(OnPrideMomentNotification);
end

-- 兜底：在历史时刻之后才出现的单位（例如本回合刚造好/刚买的单位）也获得 +1 剩余移动力。
-- 单位移动完毕时，若历史时刻标记仍在，则补发一次（每个单位每回合最多一次）。
local function OnBillyUnitMoveForMoment(playerID, unitID)
    local localPlayer, isBilly = IsLocalBilly();
    if not isBilly or playerID ~= localPlayer or unitID == nil then return; end
    if ExposedMembers ~= nil and ExposedMembers.GH ~= nil
       and ExposedMembers.GH.OnBillyUnitMoveForMoment ~= nil then
        ExposedMembers.GH.OnBillyUnitMoveForMoment(localPlayer, unitID);
    end
end

if Events ~= nil and Events.UnitMoveComplete ~= nil then
    Events.UnitMoveComplete.Add(OnBillyUnitMoveForMoment);
end

-- 安比《充能电场》：UI 侧回合激活钩子。
-- Gameplay 的回合开始钩子可能早于引擎恢复单位移动力，故在 UI 上下文
-- 回合激活后再推送一次；Gameplay 侧按 (回合, 单位ID) 记录，重复调用幂等。
local function OnAnbyChargedFieldActivated()
    local localPlayer = Game.GetLocalPlayer();
    if localPlayer == nil or localPlayer < 0 then return; end
    local cfg = PlayerConfigurations[localPlayer];
    if cfg == nil or cfg:GetLeaderTypeName() ~= "LEADER_ANBY" then return; end
    if ExposedMembers ~= nil and ExposedMembers.GH ~= nil
       and ExposedMembers.GH.SyncAnbyChargedFieldNow ~= nil then
        ExposedMembers.GH.SyncAnbyChargedFieldNow(localPlayer);
    end
end

if Events ~= nil and Events.PlayerTurnActivated ~= nil then
    Events.PlayerTurnActivated.Add(OnAnbyChargedFieldActivated);
end""")
w(os.path.join(PROJ, "UI", "Additions", "GentleHouse_QuestBridge.xml"), '<?xml version="1.0" encoding="utf-8"?>\n<Context xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:noNamespaceSchemaLocation="../../CivTech/Libs/ForgeUI/ForgeUI_Assets/Controls.xsd">\n\t<Container ID="GH_Root" Size="1,1" Anchor="L,T" Hidden="1"/>\n</Context>\n')

# 14. 《街头万事屋》净收入加成用的玩家级金币/回合 Modifier（二进制位档位表）
# 引擎没有「玩家净收入 +X%」的 Modifier；顶栏数字 = GetGoldYield - GetTotalMaintenance。
# 能改变它、且作用于整个文明（而非单个城市产出）的是玩家级
# MODIFIER_PLAYER_ADJUST_YIELD_CHANGE (EFFECT_ADJUST_PLAYER_YIELD_CHANGE，
# 官方 SETTLEMENT_EMERGENCY_*_GPT_REWARD 就用它给每回合 +N 金币)。
# Lua 每回合把 净收入 x (1.05^n - 1) 取整，用 2^k 位档位挂/抵消到该数值。
GH_BITS   = 14
GH_COPIES = 32
_mod_rows, _arg_rows = [], []
for _k in range(GH_BITS):
    _val = 2 ** _k
    for _sign, _amt in (("", _val), ("_NEG", -_val)):
        for _copy in range(1, GH_COPIES + 1):
            _mid = "GH_GOLD_BIT%s_%02d_%d" % (_sign, _k, _copy)
            _mod_rows.append('\t\t<Row ModifierId="%s" ModifierType="MODIFIER_PLAYER_ADJUST_YIELD_CHANGE"/>' % _mid)
            _arg_rows.append('\t\t<Row ModifierId="%s" Name="Amount" Value="%d"/>' % (_mid, _amt))
            _arg_rows.append('\t\t<Row ModifierId="%s" Name="YieldType" Value="YIELD_GOLD"/>' % _mid)
w(os.path.join(PROJ, "Data", "GentleHouse_Modifiers.xml"), """<?xml version="1.0" encoding="utf-8"?>
<GameInfo>""" + "\n\t<Modifiers>\n" + "\n".join(_mod_rows) +
    "\n\t</Modifiers>\n\t<ModifierArguments>\n" + "\n".join(_arg_rows) +
    "\n\t</ModifierArguments>\n</GameInfo>")

# 15. 妮可领袖能力《增压强化弹》纯数据实装（其余领袖能力不动）
# 官方模板 = 苏莱曼「大土耳其炮兵」TRAIT_SIEGE_ABILITY -> ABILITY_GREAT_TURKISH_BOMBARD:
#   * TypeTags 把 Ability 绑到 CLASS_SIEGE（石弩/投石机/射石炮/大炮/火箭炮/高棉战象），
#     CLASS Tag 本身就是授予过滤器；GRANT_ABILITY Modifier 不写 SubjectRequirementSetId。
#     前两版漏了 TypeTags，导致授予过滤全部落空，这是攻城单位与移动力都没生效的根因。
#   * UnitAbilities.Inactive=1：由 EFFECT_GRANT_ABILITY 手动授予（官方同款）。
#   * 战斗力用 MODIFIER_UNIT_ADJUST_COMBAT_STRENGTH
#     (COLLECTION_UNIT_COMBAT / EFFECT_ADJUST_PLAYER_STRENGTH_MODIFIER)，它是唯一会进入
#     敌我双方攻击力比对（战斗预览）界面的 Effect，同时作用于近战与轰炸攻击力；
#     必须配 ModifierStrings(Context=Preview) 才会在预览面板显示加成来源。
#   * 移动力用 MODIFIER_PLAYER_UNIT_ADJUST_MOVEMENT
#     (COLLECTION_OWNER / EFFECT_ADJUST_UNIT_MOVEMENT)，官方 COMMANDO_BONUS_MOVEMENT 同款。
#   * 科技条件 = REQUIREMENT_PLAYER_HAS_TECHNOLOGY + TECH_MACHINERY（中文「机械」），
#     放第二条 GRANT_ABILITY 的 OwnerRequirementSetId（评估玩家），参考官方
#     COMMEMORATION_ECONOMIC_GA_PLUNDER_IMMUNITY_MODIFIER。
w(os.path.join(PROJ, "Data", "GentleHouse_UnitModifiers.xml"), """<?xml version="1.0" encoding="utf-8"?>
<GameInfo>
	<Types>
		<Row Type="ABILITY_GH_SUPERCHARGED_SHELLS" Kind="KIND_ABILITY"/>
		<Row Type="ABILITY_GH_SUPERCHARGED_SHELLS_MACH" Kind="KIND_ABILITY"/>
	</Types>
	<TypeTags>
		<Row Type="ABILITY_GH_SUPERCHARGED_SHELLS" Tag="CLASS_SIEGE"/>
		<Row Type="ABILITY_GH_SUPERCHARGED_SHELLS_MACH" Tag="CLASS_SIEGE"/>
	</TypeTags>
	<UnitAbilities>
		<Row UnitAbilityType="ABILITY_GH_SUPERCHARGED_SHELLS" Inactive="1" ShowFloatTextWhenEarned="0" Permanent="1"/>
		<Row UnitAbilityType="ABILITY_GH_SUPERCHARGED_SHELLS_MACH" Inactive="1" ShowFloatTextWhenEarned="0" Permanent="1"/>
	</UnitAbilities>
	<Requirements>
		<Row RequirementId="GH_REQ_HAS_MACHINERY" RequirementType="REQUIREMENT_PLAYER_HAS_TECHNOLOGY"/>
	</Requirements>
	<RequirementArguments>
		<Row RequirementId="GH_REQ_HAS_MACHINERY" Name="TechnologyType" Value="TECH_MACHINERY"/>
	</RequirementArguments>
	<RequirementSets>
		<Row RequirementSetId="GH_REQSET_HAS_MACHINERY" RequirementSetType="REQUIREMENTSET_TEST_ALL"/>
	</RequirementSets>
	<RequirementSetRequirements>
		<Row RequirementSetId="GH_REQSET_HAS_MACHINERY" RequirementId="GH_REQ_HAS_MACHINERY"/>
	</RequirementSetRequirements>
	<Modifiers>
		<Row ModifierId="GH_NICOLE_GRANT_SHELLS_BASE" ModifierType="MODIFIER_PLAYER_UNITS_GRANT_ABILITY" Permanent="1"/>
		<Row ModifierId="GH_NICOLE_GRANT_SHELLS_MACH" ModifierType="MODIFIER_PLAYER_UNITS_GRANT_ABILITY" OwnerRequirementSetId="GH_REQSET_HAS_MACHINERY"/>
		<Row ModifierId="GH_NICOLE_SIEGE_STRENGTH_BASE" ModifierType="MODIFIER_UNIT_ADJUST_COMBAT_STRENGTH"/>
		<Row ModifierId="GH_NICOLE_SIEGE_STRENGTH_MACH" ModifierType="MODIFIER_UNIT_ADJUST_COMBAT_STRENGTH"/>
		<Row ModifierId="GH_NICOLE_SIEGE_MOVEMENT_MACH" ModifierType="MODIFIER_PLAYER_UNIT_ADJUST_MOVEMENT"/>
	</Modifiers>
	<ModifierArguments>
		<Row ModifierId="GH_NICOLE_GRANT_SHELLS_BASE" Name="AbilityType" Value="ABILITY_GH_SUPERCHARGED_SHELLS"/>
		<Row ModifierId="GH_NICOLE_GRANT_SHELLS_MACH" Name="AbilityType" Value="ABILITY_GH_SUPERCHARGED_SHELLS_MACH"/>
		<Row ModifierId="GH_NICOLE_SIEGE_STRENGTH_BASE" Name="Amount" Value="5"/>
		<Row ModifierId="GH_NICOLE_SIEGE_STRENGTH_MACH" Name="Amount" Value="5"/>
		<Row ModifierId="GH_NICOLE_SIEGE_MOVEMENT_MACH" Name="Amount" Value="1"/>
	</ModifierArguments>
	<ModifierStrings>
		<Row ModifierId="GH_NICOLE_SIEGE_STRENGTH_BASE" Context="Preview" Text="LOC_MOD_GH_SIEGE_STRENGTH_BASE_PREVIEW"/>
		<Row ModifierId="GH_NICOLE_SIEGE_STRENGTH_MACH" Context="Preview" Text="LOC_MOD_GH_SIEGE_STRENGTH_MACH_PREVIEW"/>
	</ModifierStrings>
	<UnitAbilityModifiers>
		<Row UnitAbilityType="ABILITY_GH_SUPERCHARGED_SHELLS" ModifierId="GH_NICOLE_SIEGE_STRENGTH_BASE"/>
		<Row UnitAbilityType="ABILITY_GH_SUPERCHARGED_SHELLS_MACH" ModifierId="GH_NICOLE_SIEGE_STRENGTH_MACH"/>
		<Row UnitAbilityType="ABILITY_GH_SUPERCHARGED_SHELLS_MACH" ModifierId="GH_NICOLE_SIEGE_MOVEMENT_MACH"/>
	</UnitAbilityModifiers>
	<TraitModifiers>
		<Row TraitType="TRAIT_LEADER_NICOLE" ModifierId="GH_NICOLE_GRANT_SHELLS_BASE"/>
		<Row TraitType="TRAIT_LEADER_NICOLE" ModifierId="GH_NICOLE_GRANT_SHELLS_MACH"/>
	</TraitModifiers>
</GameInfo>""")

# 16. 妮可领袖能力《聚能装置》纯数据实装（其余能力不动）
# 文本口径：工业区中的每个建筑 +1 生产力；每个工业区免费提供 1 点电力。
# 官方口径核实（DebugGameplay.sqlite）：
#   * 工业区建筑 = Buildings.PrereqDistrict='DISTRICT_INDUSTRIAL_ZONE'，共 6 种：
#     WORKSHOP / FACTORY / ELECTRONICS_FACTORY / POWER_PLANT(核电站) /
#     COAL_POWER_PLANT / FOSSIL_FUEL_POWER_PLANT。
#   * 建筑产出 = MODIFIER_PLAYER_CITIES_ADJUST_BUILDING_YIELD_CHANGE
#     (COLLECTION_PLAYER_CITIES / EFFECT_ADJUST_BUILDING_YIELD_CHANGE)，
#     参数 Amount / BuildingType / YieldType；官方祖鲁 TRAIT_IKANDA_BARRACKS_GOLD 同款挂 TraitModifiers。
#   * 免费电力 = MODIFIER_PLAYER_CITIES_ADJUST_FREE_POWER
#     (COLLECTION_PLAYER_CITIES / EFFECT_ADJUST_CITY_FREE_POWER)，
#     参数 Amount / SourceType=FREE_POWER_SOURCE_MISC；
#     官方 MINOR_CIV_CARDIFF_POWER_LIGHTHOUSE 用 SubjectRequirementSetId 按城市条件给电。
#   * DISTRICT_INDUSTRIAL_ZONE 的 OnePerCity=1，故「每个有工业区的城市 +1 免费电力」
#     与「每个工业区 +1 免费电力」等价；需求 REQUIREMENT_CITY_HAS_DISTRICT(DistrictType)。
_GH_IC_BUILDINGS = [
    "BUILDING_WORKSHOP",
    "BUILDING_FACTORY",
    "BUILDING_ELECTRONICS_FACTORY",
    "BUILDING_POWER_PLANT",
    "BUILDING_COAL_POWER_PLANT",
    "BUILDING_FOSSIL_FUEL_POWER_PLANT",
]
_ic_mod_rows, _ic_arg_rows, _ic_trait_rows = [], [], []
for _b in _GH_IC_BUILDINGS:
    _mid = "GH_NICOLE_IC_%s_PROD" % _b.replace("BUILDING_", "")
    _ic_mod_rows.append('\t\t<Row ModifierId="%s" ModifierType="MODIFIER_PLAYER_CITIES_ADJUST_BUILDING_YIELD_CHANGE"/>' % _mid)
    _ic_arg_rows.append('\t\t<Row ModifierId="%s" Name="Amount" Value="1"/>' % _mid)
    _ic_arg_rows.append('\t\t<Row ModifierId="%s" Name="BuildingType" Value="%s"/>' % (_mid, _b))
    _ic_arg_rows.append('\t\t<Row ModifierId="%s" Name="YieldType" Value="YIELD_PRODUCTION"/>' % _mid)
    _ic_trait_rows.append('\t\t<Row TraitType="TRAIT_LEADER_NICOLE" ModifierId="%s"/>' % _mid)
_ic_mod_rows.append('\t\t<Row ModifierId="GH_NICOLE_IC_FREE_POWER" ModifierType="MODIFIER_PLAYER_CITIES_ADJUST_FREE_POWER" SubjectRequirementSetId="GH_REQSET_CITY_HAS_INDUSTRIAL_ZONE"/>')
_ic_arg_rows.append('\t\t<Row ModifierId="GH_NICOLE_IC_FREE_POWER" Name="Amount" Value="1"/>')
_ic_arg_rows.append('\t\t<Row ModifierId="GH_NICOLE_IC_FREE_POWER" Name="SourceType" Value="FREE_POWER_SOURCE_MISC"/>')
_ic_trait_rows.append('\t\t<Row TraitType="TRAIT_LEADER_NICOLE" ModifierId="GH_NICOLE_IC_FREE_POWER"/>')
w(os.path.join(PROJ, "Data", "GentleHouse_EnergyCondenser.xml"), """<?xml version="1.0" encoding="utf-8"?>
<GameInfo>
	<Requirements>
		<Row RequirementId="GH_REQ_CITY_HAS_INDUSTRIAL_ZONE" RequirementType="REQUIREMENT_CITY_HAS_DISTRICT"/>
	</Requirements>
	<RequirementArguments>
		<Row RequirementId="GH_REQ_CITY_HAS_INDUSTRIAL_ZONE" Name="DistrictType" Value="DISTRICT_INDUSTRIAL_ZONE"/>
	</RequirementArguments>
	<RequirementSets>
		<Row RequirementSetId="GH_REQSET_CITY_HAS_INDUSTRIAL_ZONE" RequirementSetType="REQUIREMENTSET_TEST_ALL"/>
	</RequirementSets>
	<RequirementSetRequirements>
		<Row RequirementSetId="GH_REQSET_CITY_HAS_INDUSTRIAL_ZONE" RequirementId="GH_REQ_CITY_HAS_INDUSTRIAL_ZONE"/>
	</RequirementSetRequirements>
	<Modifiers>
""" + "\n".join(_ic_mod_rows) + """
	</Modifiers>
	<ModifierArguments>
""" + "\n".join(_ic_arg_rows) + """
	</ModifierArguments>
	<TraitModifiers>
""" + "\n".join(_ic_trait_rows) + """
	</TraitModifiers>
</GameInfo>""")

# 17. 妮可领袖能力《狡兔智慧》纯数据实装（其余能力不动）
# 文本口径：可使用金币购买区域、建筑和单位（包括军事单位、平民单位与宗教单位）。
# 官方口径核实（DebugGameplay.sqlite）：
#   * 原版 Units.PurchaseYield='YIELD_GOLD' 覆盖 125 个单位（含全部军事/平民单位），
#     Buildings.PurchaseYield='YIELD_GOLD' 覆盖 57 种常规建筑，本来即可金币购买。
#   * 唯一需要新增机制的是「区域」：官方总督莫克夏 CONTRACTOR_ENABLE_DISTRICT_PURCHASE
#     用 MODIFIER_CITY_ADJUST_CAN_PURCHASE_DISTRICTS (COLLECTION_OWNER /
#     EFFECT_ADJUST_CITY_CAN_PURCHASE_DISTRICTS) + CanPurchase=1 开启金币购买区域。
#     该 Modifier 的 COLLECTION_OWNER 面向总督所在城市；改为 COLLECTION_PLAYER_CITIES
#     的自定义 DynamicModifiers 行后即可由 TraitModifiers 挂给整个文明的所有城市。
#   * 注意：Units/Buildings 中 PurchaseYield='YIELD_FAITH' 的 8 个信仰单位与
#     9 个宗教建筑由引擎字段硬编码为「只能用信仰购买」，无对应 Modifier Effect
#     可按玩家改写该字段，本文件不改动全局表以免影响其他文明。
w(os.path.join(PROJ, "Data", "GentleHouse_CunningWisdom.xml"), """<?xml version="1.0" encoding="utf-8"?>
<GameInfo>
	<Types>
		<Row Type="MODIFIER_PLAYER_CITIES_ENABLE_GOLD_PURCHASE_DISTRICTS" Kind="KIND_MODIFIER"/>
	</Types>
	<DynamicModifiers>
		<Row ModifierType="MODIFIER_PLAYER_CITIES_ENABLE_GOLD_PURCHASE_DISTRICTS" CollectionType="COLLECTION_PLAYER_CITIES" EffectType="EFFECT_ADJUST_CITY_CAN_PURCHASE_DISTRICTS"/>
	</DynamicModifiers>
	<Modifiers>
		<Row ModifierId="GH_NICOLE_ENABLE_GOLD_PURCHASE_DISTRICTS" ModifierType="MODIFIER_PLAYER_CITIES_ENABLE_GOLD_PURCHASE_DISTRICTS"/>
	</Modifiers>
	<ModifierArguments>
		<Row ModifierId="GH_NICOLE_ENABLE_GOLD_PURCHASE_DISTRICTS" Name="CanPurchase" Value="1"/>
	</ModifierArguments>
	<TraitModifiers>
		<Row TraitType="TRAIT_LEADER_NICOLE" ModifierId="GH_NICOLE_ENABLE_GOLD_PURCHASE_DISTRICTS"/>
	</TraitModifiers>
</GameInfo>""")

# 18. 《狡兔智慧》金币购买奇观按钮：注入官方城市操作栏
# 父容器 /InGame/CityPanel/ActionStack（购买地块/管理市民/金币购买/信仰购买/改变生产那一排）。
# 按钮样式照抄官方 CheckBox（44x53 + UnitPanel_ActionButton），图标改用狡兔屋文明标志
# ICON_CIVILIZATION_GENTLE_HOUSE32（32x32 白剪影，已登记在 UITexture 包 UILeaders.xlp）。
# 官方 BuildQueue API 上下文分离：GetCurrentProductionTypeHash/GetBuildingCost/
# GetBuildingProgress 仅 UI 可用；CurrentlyBuilding/AddProgress/FinishProgress 仅 Gameplay 可用。
# 故 UI 侧计算精确剩余生产力，gameplay 侧校验、扣款并补进度。
w(os.path.join(PROJ, "UI", "Additions", "GentleHouse_WonderBuy.lua"), r"""-- ===========================================================================
--  Gentle House: "Cunning of the Hares" - Gold wonder purchase button.
--  Attached into the official CityPanel action bar
--  (/InGame/CityPanel/ActionStack), next to Purchase Tile, Manage Citizens,
--  Purchase with Gold, Purchase with Faith and Change Production.
--  Visible ONLY when the local player is led by LEADER_NICOLE (this is her
--  leader ability "Cunning of the Hares", so Anby and Billy never see it) and
--  one of her own cities is selected; enabled only while that city builds a Wonder.
--  Price = 2 x remaining Production (computed in UI context, where
--  GetCurrentProductionTypeHash / GetBuildingCost / GetBuildingProgress live).
--  Payment and progress changes happen in the gameplay script via
--  ExposedMembers.GH.BuyWonder.
-- ===========================================================================

local GH_NICOLE = "LEADER_NICOLE";
local GOLD_PER_PROD = 2;
local m_Attached = false;
local OnBuyWonderClicked;

local function IsLocalNicole()
    local iPlayer = Game.GetLocalPlayer();
    if iPlayer == nil or iPlayer < 0 then return false; end
    local cfg = PlayerConfigurations[iPlayer];
    return cfg ~= nil and cfg:GetLeaderTypeName() == GH_NICOLE;
end

local function GetSelectedCity()
    if UI == nil or UI.GetHeadSelectedCity == nil then return nil; end
    local pCity = UI.GetHeadSelectedCity();
    if pCity == nil then return nil; end
    return pCity:GetOwner(), pCity:GetID(), pCity;
end

-- UI-context authoritative production info (official BuildQueue API).
local function GetWonderInfo(pCity)
    if pCity == nil then return nil; end
    local bq = pCity:GetBuildQueue();
    if bq == nil or bq.GetCurrentProductionTypeHash == nil then return nil; end
    local ok, hash = pcall(function() return bq:GetCurrentProductionTypeHash(); end);
    if not ok or hash == nil or hash == 0 then return nil; end
    local bRow = GameInfo.Buildings[hash];
    if bRow == nil or bRow.IsWonder ~= true then return nil; end
    local ok2, cost, progress = pcall(function()
        return bq:GetBuildingCost(bRow.Index), bq:GetBuildingProgress(bRow.Index);
    end);
    if not ok2 or cost == nil or cost <= 0 then return nil; end
    if progress == nil or progress < 0 then progress = 0; end
    local remaining = cost - progress;
    if remaining <= 0 then return nil; end
    return bRow, remaining, remaining * GOLD_PER_PROD;
end

local function EnsureAttached()
    if m_Attached then return; end
    if ContextPtr == nil or Controls == nil or Controls.GH_WonderBuyCheck == nil then return; end
    local stack = ContextPtr:LookUpControl("/InGame/CityPanel/ActionStack");
    if stack == nil then return; end
    Controls.GH_WonderBuyCheck:ChangeParent(stack);
    Controls.GH_WonderBuyCheck:RegisterCheckHandler(OnBuyWonderClicked);
    Controls.GH_WonderBuyCheck:RegisterCallback(Mouse.eMouseEnter, function()
        if UI ~= nil and UI.PlaySound ~= nil then UI.PlaySound("Main_Menu_Mouse_Over"); end
    end);
    stack:CalculateSize();
    stack:ReprocessAnchoring();
    m_Attached = true;
end

function Refresh()
    EnsureAttached();
    if not m_Attached then return; end
    local cb = Controls.GH_WonderBuyCheck;
    if cb == nil then return; end
    if not IsLocalNicole() then
        cb:SetHide(true);
        return;
    end
    local iPlayer, iCity, pCity = GetSelectedCity();
    if iPlayer == nil or iPlayer ~= Game.GetLocalPlayer() or pCity == nil then
        cb:SetHide(true);
        return;
    end
    cb:SetHide(false);
    cb:SetSelected(false);
    local bRow, remaining, price = GetWonderInfo(pCity);
    if bRow == nil then
        cb:SetDisabled(true);
        cb:SetToolTipString(Locale.Lookup("LOC_GH_WONDER_BUY_TOOLTIP_NONE"));
        return;
    end
    cb:SetDisabled(false);
    cb:SetToolTipString(Locale.Lookup("LOC_GH_WONDER_BUY_TOOLTIP",
        tostring(price), Locale.Lookup(bRow.Name), tostring(remaining)));
end

OnBuyWonderClicked = function()
    if Controls ~= nil and Controls.GH_WonderBuyCheck ~= nil then
        Controls.GH_WonderBuyCheck:SetSelected(false);
    end
    local iPlayer, iCity, pCity = GetSelectedCity();
    if iPlayer == nil or iCity == nil or pCity == nil then Refresh(); return; end
    local bRow, remaining, price = GetWonderInfo(pCity);
    if bRow == nil then Refresh(); return; end
    if ExposedMembers ~= nil and ExposedMembers.GH ~= nil
       and ExposedMembers.GH.BuyWonder ~= nil then
        pcall(ExposedMembers.GH.BuyWonder, iPlayer, iCity, bRow.BuildingType, remaining);
    end
    Refresh();
end

function Initialize()
    EnsureAttached();
    local EVENT_HOOKS = {
        "CitySelectionChanged",
        "CityProductionChanged",
        "CityProductionCompleted",
        "PlayerTurnActivated",
        "TreasuryChanged",
        "LocalPlayerChanged",
        "GameLoaded",
    };
    if Events ~= nil then
        for _, name in ipairs(EVENT_HOOKS) do
            if Events[name] ~= nil and Events[name].Add ~= nil then
                Events[name].Add(Refresh);
            end
        end
    end
    Refresh();
end

Events.LoadGameViewStateDone.Add(Initialize);
""")

w(os.path.join(PROJ, "UI", "Additions", "GentleHouse_WonderBuy.xml"), """<?xml version="1.0" encoding="utf-8"?>
<Context xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:noNamespaceSchemaLocation="../../CivTech/Libs/ForgeUI/ForgeUI_Assets/Controls.xsd">
	<CheckBox ID="GH_WonderBuyCheck" Size="44,53" ButtonTexture="UnitPanel_ActionButton" ButtonSize="44,53" CheckTexture="ICON_CIVILIZATION_GENTLE_HOUSE32" CheckTextureOffset="0,0" CheckSize="32,32" CheckOffset="5,8" UnCheckTexture="ICON_CIVILIZATION_GENTLE_HOUSE32" UnCheckSize="32,32" UnCheckOffset="5,8" UseSelectedTextures="1" ToolTip="" IsChecked="0"/>
</Context>
""")

# 18b. 安比领袖能力《过载引擎》-《快充模式》：注入官方城市操作栏的按钮
# 父容器 /InGame/CityPanel/ActionStack；图标用 XP2 官方电力图标 ICON_STAT_POWER
#（ICON_ATLAS_EXPANSION2_STATS 第 10 格 → XP2_Stats32 偏移 64,32）。
# 效果与 5 回合冷却由 Gameplay 侧 ExposedMembers.GH.FastCharge 执行；
# UI 侧用官方 BuildQueue getter 计算四类生产项（建筑/区域/单位/项目）的精确剩余生产力，
# 并读取 XP2 CityPower 的只读供电量（免费电力 + 临时调配电力）。
w(os.path.join(PROJ, "UI", "Additions", "GentleHouse_FastCharge.lua"), r"""-- ===========================================================================
--  Anby Demara - "Overload Engine" / "Fast Charge" button.
--  Attached into the official CityPanel action bar (/InGame/CityPanel/ActionStack).
--  Visible only when the local player is led by LEADER_ANBY and one of their
--  own cities is selected.  Enabled when:
--    * the 5-turn cooldown has expired,
--    * the city has an active production item,
--    * the city has available Power (>= 1).
--  Clicking calls ExposedMembers.GH.FastCharge (gameplay context) with the
--  UI-computed available Power; it spends up to ceil(remaining / 300) Power,
--  adds 300 Production per Power, finishes the item if fully paid for, and
--  starts the 5-turn cooldown.
-- ===========================================================================

local GH_ANBY = "LEADER_ANBY";
local GH_PROD_PER_POWER = 300;
local GH_COOLDOWN = 5;
local m_Attached = false;
local OnFastChargeClicked;

local function IsLocalAnby()
    local iPlayer = Game.GetLocalPlayer();
    if iPlayer == nil or iPlayer < 0 then return false; end
    local cfg = PlayerConfigurations[iPlayer];
    return cfg ~= nil and cfg:GetLeaderTypeName() == GH_ANBY;
end

local function GetSelectedCity()
    if UI == nil or UI.GetHeadSelectedCity == nil then return nil; end
    local pCity = UI.GetHeadSelectedCity();
    if pCity == nil then return nil; end
    return pCity:GetOwner(), pCity:GetID(), pCity;
end

-- UI-only authoritative BuildQueue getters (see official CitySupport.lua).
-- Returns remaining Production and localized name for any production category.
local function GetCurrentProduction(pCity)
    if pCity == nil then return nil; end
    local bq = pCity:GetBuildQueue();
    if bq == nil or bq.GetCurrentProductionTypeHash == nil then return nil; end
    local ok, hash = pcall(function() return bq:GetCurrentProductionTypeHash(); end);
    if not ok or hash == nil or hash == 0 then return nil; end

    local row = GameInfo.Buildings[hash];
    if row ~= nil then
        local ok2, cost, progress = pcall(function()
            return bq:GetBuildingCost(row.Index), bq:GetBuildingProgress(row.Index);
        end);
        if ok2 and cost ~= nil and cost > 0 then
            return math.max(0, cost - (progress or 0)), Locale.Lookup(row.Name);
        end
        return nil;
    end

    row = GameInfo.Districts[hash];
    if row ~= nil then
        local ok2, cost, progress = pcall(function()
            return bq:GetDistrictCost(row.Index), bq:GetDistrictProgress(row.Index);
        end);
        if ok2 and cost ~= nil and cost > 0 then
            return math.max(0, cost - (progress or 0)), Locale.Lookup(row.Name);
        end
        return nil;
    end

    row = GameInfo.Units[hash];
    if row ~= nil then
        local costFn = "GetUnitCost";
        if MilitaryFormationTypes ~= nil and bq.GetCurrentProductionTypeModifier ~= nil then
            local okF, form = pcall(function() return bq:GetCurrentProductionTypeModifier(); end);
            if okF and form == MilitaryFormationTypes.CORPS_MILITARY_FORMATION then
                costFn = "GetUnitCorpsCost";
            elseif okF and form == MilitaryFormationTypes.ARMY_MILITARY_FORMATION then
                costFn = "GetUnitArmyCost";
            end
        end
        local ok2, cost, progress = pcall(function()
            return bq[costFn](bq, row.Index), bq:GetUnitProgress(row.Index);
        end);
        if ok2 and cost ~= nil and cost > 0 then
            return math.max(0, cost - (progress or 0)), Locale.Lookup(row.Name);
        end
        return nil;
    end

    row = GameInfo.Projects[hash];
    if row ~= nil then
        local ok2, cost, progress = pcall(function()
            return bq:GetProjectCost(row.Index), bq:GetProjectProgress(row.Index);
        end);
        if ok2 and cost ~= nil and cost > 0 then
            return math.max(0, cost - (progress or 0)), Locale.Lookup(row.Name);
        end
        return nil;
    end
    return nil;
end

-- XP2 CityPower is read-only; supply = free (renewable) + temporary (allocated).
-- Subtract any Power already spent this turn by an earlier Fast Charge.
local function GetAvailablePower(iPlayer, pCity)
    if pCity == nil or pCity.GetPower == nil then return nil; end
    local ok, pCityPower = pcall(function() return pCity:GetPower(); end);
    if not ok or pCityPower == nil or pCityPower.GetFreePower == nil then return nil; end
    local ok2, free, temporary = pcall(function()
        return pCityPower:GetFreePower(), pCityPower:GetTemporaryPower();
    end);
    if not ok2 or free == nil then return nil; end
    if temporary == nil then temporary = 0; end
    local spent = 0;
    if ExposedMembers ~= nil and ExposedMembers.GH ~= nil
       and ExposedMembers.GH.GetAnbyFastChargeSpentPower ~= nil then
        local ok3, v = pcall(ExposedMembers.GH.GetAnbyFastChargeSpentPower, iPlayer);
        if ok3 and type(v) == "number" then spent = v; end
    end
    return free + temporary - spent;
end

local function GetCooldownLeft(iPlayer)
    local ready = 0;
    if ExposedMembers ~= nil and ExposedMembers.GH ~= nil
       and ExposedMembers.GH.GetAnbyFastChargeReadyTurn ~= nil then
        local ok, v = pcall(ExposedMembers.GH.GetAnbyFastChargeReadyTurn, iPlayer);
        if ok and type(v) == "number" then ready = v; end
    end
    local turn = 0;
    if Game ~= nil then
        if Game.GetProperty ~= nil then
            local ok, v = pcall(Game.GetProperty, Game, "GH_AnbyFastChargeReady_" .. tostring(iPlayer));
            if ok and type(v) == "number" then ready = v; end
        end
        if Game.GetCurrentGameTurn ~= nil then
            local ok2, t = pcall(Game.GetCurrentGameTurn);
            if ok2 and type(t) == "number" then turn = t; end
        end
    end
    return math.max(0, ready - turn);
end

local function EnsureAttached()
    if m_Attached then return; end
    if ContextPtr == nil or Controls == nil or Controls.GH_FastChargeCheck == nil then return; end
    local stack = ContextPtr:LookUpControl("/InGame/CityPanel/ActionStack");
    if stack == nil then return; end
    Controls.GH_FastChargeCheck:ChangeParent(stack);
    Controls.GH_FastChargeCheck:RegisterCheckHandler(OnFastChargeClicked);
    Controls.GH_FastChargeCheck:RegisterCallback(Mouse.eMouseEnter, function()
        if UI ~= nil and UI.PlaySound ~= nil then UI.PlaySound("Main_Menu_Mouse_Over"); end
    end);
    stack:CalculateSize();
    stack:ReprocessAnchoring();
    m_Attached = true;
end

function Refresh()
    EnsureAttached();
    if not m_Attached then return; end
    local cb = Controls.GH_FastChargeCheck;
    if cb == nil then return; end
    if not IsLocalAnby() then
        cb:SetHide(true);
        return;
    end
    local iPlayer, iCity, pCity = GetSelectedCity();
    if iPlayer == nil or iPlayer ~= Game.GetLocalPlayer() or pCity == nil then
        cb:SetHide(true);
        return;
    end
    cb:SetHide(false);
    cb:SetSelected(false);

    local left = GetCooldownLeft(iPlayer);
    if left > 0 then
        cb:SetDisabled(true);
        cb:SetToolTipString(Locale.Lookup("LOC_GH_ANBY_FAST_CHARGE_COOLDOWN", tostring(left)));
        return;
    end
    local remaining, prodName = GetCurrentProduction(pCity);
    if remaining == nil or remaining <= 0 then
        cb:SetDisabled(true);
        cb:SetToolTipString(Locale.Lookup("LOC_GH_ANBY_FAST_CHARGE_NONE"));
        return;
    end
    local needed = math.ceil(remaining / GH_PROD_PER_POWER);
    local available = GetAvailablePower(iPlayer, pCity) or 0;
    if available <= 0 then
        cb:SetDisabled(true);
        cb:SetToolTipString(Locale.Lookup("LOC_GH_ANBY_FAST_CHARGE_LOW_POWER",
            tostring(needed)));
        return;
    end
    local spend = math.min(math.floor(available), needed);
    local prodGain = math.min(remaining, spend * GH_PROD_PER_POWER);
    cb:SetDisabled(false);
    cb:SetToolTipString(Locale.Lookup("LOC_GH_ANBY_FAST_CHARGE_READY",
        tostring(spend), prodName or "", tostring(prodGain), tostring(available)));
end

OnFastChargeClicked = function()
    if Controls ~= nil and Controls.GH_FastChargeCheck ~= nil then
        Controls.GH_FastChargeCheck:SetSelected(false);
    end
    local iPlayer, iCity, pCity = GetSelectedCity();
    if iPlayer == nil or iCity == nil or pCity == nil then Refresh(); return; end
    local remaining = GetCurrentProduction(pCity);
    if remaining == nil or remaining <= 0 then Refresh(); return; end
    local available = GetAvailablePower(iPlayer, pCity) or 0;
    print("[GentleHouse] fast charge UI click: player=" .. tostring(iPlayer) ..
        " city=" .. tostring(iCity) .. " remaining=" .. tostring(remaining) ..
        " available=" .. tostring(available));
    if ExposedMembers ~= nil and ExposedMembers.GH ~= nil
       and ExposedMembers.GH.FastCharge ~= nil then
        local ok, err = pcall(ExposedMembers.GH.FastCharge, iPlayer, iCity, remaining, available);
        if not ok then
            print("[GentleHouse] fast charge UI bridge failed: " .. tostring(err));
        end
    else
        print("[GentleHouse] fast charge UI bridge missing ExposedMembers.GH.FastCharge");
    end
    Refresh();
end

function Initialize()
    EnsureAttached();
    local EVENT_HOOKS = {
        "CitySelectionChanged",
        "CityProductionChanged",
        "CityProductionCompleted",
        "CityPowerChanged",
        "PlayerTurnActivated",
        "LocalPlayerChanged",
        "GameLoaded",
    };
    if Events ~= nil then
        for _, name in ipairs(EVENT_HOOKS) do
            if Events[name] ~= nil and Events[name].Add ~= nil then
                Events[name].Add(Refresh);
            end
        end
    end
    Refresh();
end

Events.LoadGameViewStateDone.Add(Initialize);
""")

w(os.path.join(PROJ, "UI", "Additions", "GentleHouse_FastCharge.xml"), """<?xml version="1.0" encoding="utf-8"?>
<Context xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:noNamespaceSchemaLocation="../../CivTech/Libs/ForgeUI/ForgeUI_Assets/Controls.xsd">
	<CheckBox ID="GH_FastChargeCheck" Size="44,53" ButtonTexture="UnitPanel_ActionButton" ButtonSize="44,53" CheckTexture="XP2_Stats32" CheckTextureOffset="64,32" CheckSize="32,32" CheckOffset="5,8" UnCheckTexture="XP2_Stats32" UnCheckTextureOffset="64,32" UnCheckSize="32,32" UnCheckOffset="5,8" UseSelectedTextures="1" ToolTip="" IsChecked="0"/>
</Context>
""")

# 19. 妮可领袖能力《领域扩增》（新版：买地 -50% + 区域建成返还基础生产力等额金币）
# 文本口径：每建成一个区域，获得等同于该区域基础生产力成本的金币；购买地块的费用降低50%。
# 背景：原版「边境扩张速度 +50%」（EFFECT_ADJUST_CITY_CULTURE_BORDER_EXPANSION）连试 6 版
# （自定义 PLAYER_CITIES 类型、ATTACH 链路、莫克夏式单城直挂、宗教移民式 ALL_CITIES +
#  RequirementSet、和而不同式自定义类型 + Lua 玩家级附加、文明特性直挂）实测均无效，
#  用户在 2026-12-24 21:11 敲定改为可拆成两部分的等效实现：
#   1) 购买地块费用 -50%：官方政策/庞德梅克领袖特性已在用的现成 Effect
#      MODIFIER_PLAYER_CITIES_ADJUST_PLOT_PURCHASE_COST（CollectionType=COLLECTION_PLAYER_CITIES，
#      Amount 为百分比，-20 对应「降低 20%」），直接挂 TRAIT_LEADER_NICOLE。
#   2) 每建成一个区域返还「基础生产力成本」等额金币：Lua 监听 CityProductionCompleted，
#      比较该城区域数量（含城市中心，故首次建成一个区域时 DistrictCount 从 1 变 2；
#      借助 pCity:GetDistricts():GetDistrictCount()）找出刚建成的区域，按
#      GameInfo.Districts[hash].Cost 得基础成本，再经 GameEvents 通知 Gameplay 侧
#      Treasury:ChangeGoldBalance(amount) 入账；每个「城市+区域类型」只触发一次（城市属性记录）。
w(os.path.join(PROJ, "Data", "GentleHouse_DomainExpansion.xml"), """<?xml version="1.0" encoding="utf-8"?>
<GameInfo>
	<Modifiers>
		<Row ModifierId="GH_NICOLE_PLOT_PURCHASE_DISCOUNT" ModifierType="MODIFIER_PLAYER_CITIES_ADJUST_PLOT_PURCHASE_COST"/>
	</Modifiers>
	<ModifierArguments>
		<Row ModifierId="GH_NICOLE_PLOT_PURCHASE_DISCOUNT" Name="Amount" Value="-50"/>
	</ModifierArguments>
	<TraitModifiers>
		<Row TraitType="TRAIT_LEADER_NICOLE" ModifierId="GH_NICOLE_PLOT_PURCHASE_DISCOUNT"/>
	</TraitModifiers>
</GameInfo>""")

# 20. 妮可领袖能力《业界红人》
# 文本口径：在城邦中建立起自己的贸易站后，向该城邦派遣 1 名免费的使者。
#           在其他文明的城市中建立起自己的贸易站后，对该文明的外交能见度+1级。
# 官方口径核实（DebugGameplay.sqlite + DebugLocalization.sqlite）：
#   * 外交能见度 +1 级：官方 MODIFIER_PLAYER_ADD_DIPLO_VISIBILITY
#     （COLLECTION_OWNER + EFFECT_ADD_DIPLO_VISIBILITY），蒙古「驿站」特性即
#     TRAIT_TRADING_POST_DIPLO_VISIBILITY：Amount=1、Source=SOURCE_TRADING_POST_TRAIT，
#     挂在 TraitModifiers（文明特性）。来源类型需在 DiplomaticVisibilitySources_XP1 里
#     绑定 TradePostTrait（官方行：SOURCE_TRADING_POST_TRAIT / TRAIT_CIVILIZATION_MONGOLIAN_ORTOO）。
#     我们为妮可领袖特性新增一个同语义来源 SOURCE_GH_TRADING_POST_TRAIT，避免改动蒙古行。
#   * 城邦免费使者：官方 Lua Players[playerID]:GetInfluence():GiveFreeTokenToPlayer(cityStateID)
#     （AlexanderScenario.lua / WarMachineScenario.lua 在用）。触发时机来自官方通知
#     NOTIFICATION_TRADING_POST_CREATED（Severity MID、ExpiresEndOfTurn，建立贸易站时弹出）。
w(os.path.join(PROJ, "Data", "GentleHouse_Celebrity.xml"), """<?xml version="1.0" encoding="utf-8"?>
<GameInfo>
	<DiplomaticVisibilitySources>
		<Row VisibilitySourceType="SOURCE_GH_TRADING_POST_TRAIT" Description="LOC_VIZSOURCE_TRADING_POST_TRAIT" ActionDescription="LOC_VIZSOURCE_ACTION_TRADING_POST_TRAIT" GossipString="LOC_GOSSIP_SOURCE_VENDOR" Trader="0" Delegate="0" Ally="0" Spy="0" FromCitizen="0" LevelRequired="0"/>
	</DiplomaticVisibilitySources>
	<DiplomaticVisibilitySources_XP1>
		<Row VisibilitySourceType="SOURCE_GH_TRADING_POST_TRAIT" TradePostTrait="TRAIT_LEADER_NICOLE"/>
	</DiplomaticVisibilitySources_XP1>
	<Modifiers>
		<Row ModifierId="GH_NICOLE_TRADING_POST_VISIBILITY" ModifierType="MODIFIER_PLAYER_ADD_DIPLO_VISIBILITY"/>
	</Modifiers>
	<ModifierArguments>
		<Row ModifierId="GH_NICOLE_TRADING_POST_VISIBILITY" Name="Amount" Value="1"/>
		<Row ModifierId="GH_NICOLE_TRADING_POST_VISIBILITY" Name="Source" Value="SOURCE_GH_TRADING_POST_TRAIT"/>
	</ModifierArguments>
	<TraitModifiers>
		<Row TraitType="TRAIT_LEADER_NICOLE" ModifierId="GH_NICOLE_TRADING_POST_VISIBILITY"/>
	</TraitModifiers>
</GameInfo>""")

# 21. 妮可领袖能力《侵蚀能量场》
# 文本口径：其他文明、城邦与蛮族的单位位于狡兔屋领土内时，-5 战斗力与 -1 移动力。
# 实现方案（官方现成链路，见 PiratesScenario_UnitAbilities.xml / UnitCommands.lua）：
#   * 新增 Inactive=1 的 UnitAbility ABILITY_GH_EROSIVE_FIELD，挂两条 UnitAbilityModifiers：
#     MODIFIER_UNIT_ADJUST_COMBAT_STRENGTH Amount=-5（战斗预览显示来源）
#     MODIFIER_PLAYER_UNIT_ADJUST_MOVEMENT Amount=-1
#   * 引擎对「授予/撤销单位能力」自动对该单位 Attach/Detach modifiers
#     （日志：Unit Ability Earned - Attaching modifiers to ...）。
#   * Gameplay Lua 在每回合开始与单位移动/创建时按
#     Map.GetPlot(x,y):GetOwner() == 妮可玩家ID 且 unit:GetOwner() ~= 妮可玩家ID
#     精确增删该能力，因此能锁定「妮可领土」并排除己方，覆盖文明/城邦/蛮族。
#   * TypeTags 覆盖官方 Units 上出现的全部 CLASS_* 标签，保证任何单位都能被授予。
_GH_EROSIVE_CLASSES = [
    "CLASS_AIRCRAFT", "CLASS_AIR_BOMBER", "CLASS_AIR_FIGHTER", "CLASS_ALL_ERAS",
    "CLASS_ANTI_AIR", "CLASS_ANTI_CAVALRY", "CLASS_ARCHAEOLOGIST", "CLASS_BATTERING_RAM",
    "CLASS_BIREME", "CLASS_BLACK_ARMY", "CLASS_BUILDER", "CLASS_CAPTURE_SHIPS",
    "CLASS_CAPTURE_WORKER", "CLASS_CAROLEAN", "CLASS_COLOMBIAN_LLANERO", "CLASS_CONQUISTADOR",
    "CLASS_CORSAIR", "CLASS_COSSACK", "CLASS_CREE_OKIHTCITAW", "CLASS_DIGGER",
    "CLASS_DROMON", "CLASS_DRONE", "CLASS_DUTCH_ZEVEN_PROVINCIEN",
    "CLASS_ETHIOPIAN_OROMO_CAVALRY", "CLASS_FIELD_SETUP", "CLASS_FORWARD_OBSERVER",
    "CLASS_GAESATAE", "CLASS_GARDE", "CLASS_GEORGIAN_KHEVSURETI", "CLASS_GIANT_DEATH_ROBOT",
    "CLASS_GURU", "CLASS_HEAVY_CAVALRY", "CLASS_HEAVY_CHARIOT", "CLASS_HELICOPTER",
    "CLASS_HETAIROI", "CLASS_HOPLITE", "CLASS_HUSZAR", "CLASS_HYPASPIST",
    "CLASS_INQUISITOR", "CLASS_JANISSARY", "CLASS_JONG", "CLASS_LAHORE_NIHANG",
    "CLASS_LANDCIVILIAN", "CLASS_LEGION", "CLASS_LIGHT_CAVALRY", "CLASS_LIGHT_CHARIOT",
    "CLASS_LOGISTIC_MOVEMENT", "CLASS_LONGSHIP", "CLASS_MAMLUK", "CLASS_MANDEKALU",
    "CLASS_MAPUCHE_MALON_RAIDER", "CLASS_MAYAN_HULCHE", "CLASS_MEDIC", "CLASS_MELEE",
    "CLASS_MELEE_BERSERKER", "CLASS_MISSIONARY", "CLASS_MOBILE_RANGED",
    "CLASS_MONGOLIAN_KESHIG", "CLASS_MOUNTIE", "CLASS_MUSTANG", "CLASS_NAGAO",
    "CLASS_NAU", "CLASS_NAVAL_CARRIER", "CLASS_NAVAL_MELEE", "CLASS_NAVAL_RAIDER",
    "CLASS_NAVAL_RANGED", "CLASS_OBSERVATION", "CLASS_PARADROP", "CLASS_PUSHBACK",
    "CLASS_RANGED", "CLASS_RANGED_CAVALRY", "CLASS_RECON", "CLASS_REDCOAT",
    "CLASS_RELIGIOUS", "CLASS_RELIGIOUS_ALL", "CLASS_RELIGIOUS_SPREAD",
    "CLASS_REVEAL_STEALTH", "CLASS_ROCK_BAND", "CLASS_ROUGH_RIDER",
    "CLASS_SABUM_KIBITTUM_ANTI_CAVALRY", "CLASS_SAMURAI", "CLASS_SCOTTISH_HIGHLANDER",
    "CLASS_SEA", "CLASS_SETTLER", "CLASS_SIEGE", "CLASS_SIEGE_SETUP",
    "CLASS_SIEGE_TOWER", "CLASS_SNIPER", "CLASS_SPY", "CLASS_STEALTH",
    "CLASS_SUPPORT", "CLASS_TAGMA", "CLASS_TARGETTING_ASSIST", "CLASS_TOA",
    "CLASS_TRADER", "CLASS_UBOAT", "CLASS_VARU", "CLASS_VOI_CHIEN",
    "CLASS_WARAKAQ", "CLASS_WARRIOR_MONK", "CLASS_WAR_CART", "CLASS_ZULU_IMPI",
]
_erosive_tag_rows = "\n".join(
    '\t\t<Row Type="ABILITY_GH_EROSIVE_FIELD" Tag="%s"/>' % _t for _t in _GH_EROSIVE_CLASSES
)
w(os.path.join(PROJ, "Data", "GentleHouse_ErosiveField.xml"), """<?xml version="1.0" encoding="utf-8"?>
<GameInfo>
	<Types>
		<Row Type="ABILITY_GH_EROSIVE_FIELD" Kind="KIND_ABILITY"/>
	</Types>
	<TypeTags>
""" + _erosive_tag_rows + """
	</TypeTags>
	<UnitAbilities>
		<Row UnitAbilityType="ABILITY_GH_EROSIVE_FIELD" Inactive="1" ShowFloatTextWhenEarned="0" Permanent="0"/>
	</UnitAbilities>
	<Modifiers>
		<Row ModifierId="GH_NICOLE_EROSIVE_STRENGTH" ModifierType="MODIFIER_UNIT_ADJUST_COMBAT_STRENGTH"/>
		<Row ModifierId="GH_NICOLE_EROSIVE_MOVEMENT" ModifierType="MODIFIER_PLAYER_UNIT_ADJUST_MOVEMENT"/>
	</Modifiers>
	<ModifierArguments>
		<Row ModifierId="GH_NICOLE_EROSIVE_STRENGTH" Name="Amount" Value="-5"/>
		<Row ModifierId="GH_NICOLE_EROSIVE_MOVEMENT" Name="Amount" Value="-1"/>
	</ModifierArguments>
	<ModifierStrings>
		<Row ModifierId="GH_NICOLE_EROSIVE_STRENGTH" Context="Preview" Text="LOC_MOD_GH_EROSIVE_STRENGTH_PREVIEW"/>
	</ModifierStrings>
	<UnitAbilityModifiers>
		<Row UnitAbilityType="ABILITY_GH_EROSIVE_FIELD" ModifierId="GH_NICOLE_EROSIVE_STRENGTH"/>
		<Row UnitAbilityType="ABILITY_GH_EROSIVE_FIELD" ModifierId="GH_NICOLE_EROSIVE_MOVEMENT"/>
	</UnitAbilityModifiers>
</GameInfo>""")

# 22. 狡兔屋文明特色建筑《狡兔万事屋》
# 设定：市政「对外贸易」解锁；市中心建筑，不替代任何已有建筑；
#       每回合影响力点数 +1；建成时获得 1 名使者；基准花费 75 生产力 / 150 金币
#       （PurchaseYield=YIELD_GOLD，默认 GOLD_PURCHASE_MULTIPLIER=2，用户已确认接受 150 金币）。
# 官方链路核实（DebugGameplay.sqlite）：
#   * 市中心建筑 = PrereqDistrict='DISTRICT_CITY_CENTER'（官方 Monument/Granary/Walls 等均如此）；
#     不写 BuildingReplaces，故城市中心可与纪念碑/粮仓等共存。
#   * 每回合影响力点数 +1：MODIFIER_PLAYER_ADJUST_INFLUENCE_POINTS_PER_TURN
#     （COLLECTION_OWNER + EFFECT_ADJUST_INFLUENCE_POINTS_PER_TURN），Amount=1；
#     同结构先例 COLOSSUS_ADDTRADEROUTE（玩家级 Modifier 挂 BuildingModifiers）。
#   * 建成时获得 1 使者：MODIFIER_PLAYER_GRANT_INFLUENCE_TOKEN
#     （COLLECTION_OWNER + EFFECT_GRANT_INFLUENCE_TOKEN），RunOnce=1 Permanent=1 Amount=1；
#     同结构先例 BOLSHOI_THEATRE_FREE_CIVICS / OXFORD_UNIVERSITY_FREE_TECHS
#     （均为 BuildingModifiers 上 RunOnce=1 Permanent=1 的玩家级一次性授予）。
#     注意：无「建筑给使者」的官方先例，属试验性，需一次完整重启实测；
#     若建成时不发使者，退路是走 Events.CityProductionCompleted -> ExposedMembers.GH
#     -> pPlayer:GetInfluence():GiveFreeTokenToPlayer 的 Lua 链路 + 城市属性去重。
w(os.path.join(PROJ, "Data", "GentleHouse_Building.xml"), """<?xml version="1.0" encoding="utf-8"?>
<GameInfo>
	<Types>
		<Row Type="BUILDING_GH_OFFICE" Kind="KIND_BUILDING"/>
		<Row Type="TRAIT_CIVILIZATION_BUILDING_GH_OFFICE" Kind="KIND_TRAIT"/>
	</Types>
	<Traits>
		<Row TraitType="TRAIT_CIVILIZATION_BUILDING_GH_OFFICE" Name="LOC_BUILDING_GH_OFFICE_NAME"/>
	</Traits>
	<CivilizationTraits>
		<Row CivilizationType="CIVILIZATION_GENTLE_HOUSE" TraitType="TRAIT_CIVILIZATION_BUILDING_GH_OFFICE"/>
	</CivilizationTraits>
	<Buildings>
		<Row BuildingType="BUILDING_GH_OFFICE"
			Name="LOC_BUILDING_GH_OFFICE_NAME"
			Description="LOC_BUILDING_GH_OFFICE_DESCRIPTION"
			PrereqCivic="CIVIC_FOREIGN_TRADE"
			Cost="75"
			PrereqDistrict="DISTRICT_CITY_CENTER"
			PurchaseYield="YIELD_GOLD"
			MaxPlayerInstances="-1"
			Capital="0"
			IsWonder="0"
			AdvisorType="ADVISOR_GENERIC"
			TraitType="TRAIT_CIVILIZATION_BUILDING_GH_OFFICE"/>
	</Buildings>
	<Modifiers>
		<Row ModifierId="GH_OFFICE_INFLUENCE_PER_TURN" ModifierType="MODIFIER_PLAYER_ADJUST_INFLUENCE_POINTS_PER_TURN"/>
		<Row ModifierId="GH_OFFICE_FREE_ENVOY" ModifierType="MODIFIER_PLAYER_GRANT_INFLUENCE_TOKEN" RunOnce="1" Permanent="1"/>
	</Modifiers>
	<ModifierArguments>
		<Row ModifierId="GH_OFFICE_INFLUENCE_PER_TURN" Name="Amount" Value="1"/>
		<Row ModifierId="GH_OFFICE_FREE_ENVOY" Name="Amount" Value="1"/>
	</ModifierArguments>
	<BuildingModifiers>
		<Row BuildingType="BUILDING_GH_OFFICE" ModifierId="GH_OFFICE_INFLUENCE_PER_TURN"/>
		<Row BuildingType="BUILDING_GH_OFFICE" ModifierId="GH_OFFICE_FREE_ENVOY"/>
	</BuildingModifiers>
</GameInfo>""")

# 23. 狡兔屋文明特色单位《盗洞客》
# 设定（用户最终拍板）：替代侦察兵；4 移动力、15 近战攻击力、35 生产力；
#       无视控制区；攻击蛮族时 +10 战斗力。
#       （曾试「无视其他文明和城邦边界」：引擎只对民用类单位放行
#        MOD_ENTER_FOREIGN_LANDS，战斗单位授予后会被引擎丢弃，故整条删除。）
# 官方链路核实（DebugGameplay.sqlite）：
#   * 无视控制区：官方 ABILITY_IGNORE_ZOC
#     （UnitAbilityModifiers → IGNOREZOC_IGNORE_ZOC →
#      MODIFIER_PLAYER_UNIT_ADJUST_IGNORE_ZOC, Ignore=1）。官方按 TypeTags
#      自动挂给 CLASS_HEAVY_CAVALRY 等，战斗单位可用，直接复用。
#   * 攻击蛮族 +10：官方 TRAIT_BONUS_AGAINST_BARBS 同款
#     （MODIFIER_UNIT_ADJUST_COMBAT_STRENGTH, Amount=10,
#      SubjectRequirementSetId=REQUIREMENTS_OPPONENT_IS_BARBARIAN）；
#      官方 ABILITY_TOMYRIS_BONUS_VS_WOUNDED_UNITS 是单位能力挂条件战力加成的先例。
#      REQUIREMENT_OPPONENT_IS_BARBARIAN 评估的是战斗对手，所以战斗预览会显示。
#   * Units 表无 InheritFrom，须逐项复制 UNIT_SCOUT 的非默认字段。
w(os.path.join(PROJ, "Data", "GentleHouse_Unit.xml"), """<?xml version="1.0" encoding="utf-8"?>
<GameInfo>
	<Types>
		<Row Type="UNIT_GH_TUNNELER" Kind="KIND_UNIT"/>
		<Row Type="TRAIT_CIVILIZATION_UNIT_GH_TUNNELER" Kind="KIND_TRAIT"/>
		<Row Type="ABILITY_GH_TUNNELER_IGNORE_ZOC" Kind="KIND_ABILITY"/>
		<Row Type="ABILITY_GH_TUNNELER_BARBARIAN_BONUS" Kind="KIND_ABILITY"/>
	</Types>
	<Traits>
		<Row TraitType="TRAIT_CIVILIZATION_UNIT_GH_TUNNELER" Name="LOC_UNIT_GH_TUNNELER_NAME"/>
	</Traits>
	<CivilizationTraits>
		<Row CivilizationType="CIVILIZATION_GENTLE_HOUSE" TraitType="TRAIT_CIVILIZATION_UNIT_GH_TUNNELER"/>
	</CivilizationTraits>
	<Units>
		<Row UnitType="UNIT_GH_TUNNELER"
			Name="LOC_UNIT_GH_TUNNELER_NAME"
			Description="LOC_UNIT_GH_TUNNELER_DESCRIPTION"
			BaseSightRange="2"
			BaseMoves="4"
			Combat="15"
			RangedCombat="0"
			Range="0"
			Bombard="0"
			Domain="DOMAIN_LAND"
			FormationClass="FORMATION_CLASS_LAND_COMBAT"
			Cost="35"
			CanCapture="1"
			CostProgressionModel="NO_COST_PROGRESSION"
			CostProgressionParam1="0"
			PromotionClass="PROMOTION_CLASS_RECON"
			InitialLevel="1"
			NumRandomChoices="0"
			CanTrain="1"
			PurchaseYield="YIELD_GOLD"
			MustPurchase="0"
			Maintenance="0"
			Stackable="0"
			PseudoYieldType="PSEUDOYIELD_UNIT_EXPLORER"
			ZoneOfControl="1"
			AdvisorType="ADVISOR_GENERIC"
			CanEarnExperience="1"
			TraitType="TRAIT_CIVILIZATION_UNIT_GH_TUNNELER"/>
	</Units>
	<UnitReplaces>
		<Row CivUniqueUnitType="UNIT_GH_TUNNELER" ReplacesUnitType="UNIT_SCOUT"/>
	</UnitReplaces>
	<Tags>
		<Row Tag="CLASS_GH_TUNNELER" Vocabulary="ABILITY_CLASS"/>
	</Tags>
	<TypeTags>
		<Row Type="UNIT_GH_TUNNELER" Tag="CLASS_RECON"/>
		<Row Type="UNIT_GH_TUNNELER" Tag="CLASS_REVEAL_STEALTH"/>
		<Row Type="UNIT_GH_TUNNELER" Tag="CLASS_GH_TUNNELER"/>
		<Row Type="ABILITY_GH_TUNNELER_IGNORE_ZOC" Tag="CLASS_GH_TUNNELER"/>
		<Row Type="ABILITY_GH_TUNNELER_BARBARIAN_BONUS" Tag="CLASS_GH_TUNNELER"/>
	</TypeTags>
	<UnitAbilities>
		<Row UnitAbilityType="ABILITY_GH_TUNNELER_IGNORE_ZOC"
			Name="LOC_ABILITY_GH_TUNNELER_IGNORE_ZOC_NAME"
			Description="LOC_ABILITY_GH_TUNNELER_IGNORE_ZOC_DESCRIPTION"
			Inactive="0" ShowFloatTextWhenEarned="0" Permanent="1"/>
		<Row UnitAbilityType="ABILITY_GH_TUNNELER_BARBARIAN_BONUS"
			Name="LOC_ABILITY_GH_TUNNELER_BARBARIAN_BONUS_NAME"
			Description="LOC_ABILITY_GH_TUNNELER_BARBARIAN_BONUS_DESCRIPTION"
			Inactive="0" ShowFloatTextWhenEarned="0" Permanent="1"/>
	</UnitAbilities>
	<Modifiers>
		<Row ModifierId="GH_TUNNELER_IGNORE_ZOC"
			ModifierType="MODIFIER_PLAYER_UNIT_ADJUST_IGNORE_ZOC"/>
		<Row ModifierId="GH_TUNNELER_BARBARIAN_BONUS"
			ModifierType="MODIFIER_UNIT_ADJUST_COMBAT_STRENGTH"
			SubjectRequirementSetId="REQUIREMENTS_OPPONENT_IS_BARBARIAN"/>
	</Modifiers>
	<ModifierArguments>
		<Row ModifierId="GH_TUNNELER_IGNORE_ZOC" Name="Ignore" Value="1"/>
		<Row ModifierId="GH_TUNNELER_BARBARIAN_BONUS" Name="Amount" Value="10"/>
	</ModifierArguments>
	<ModifierStrings>
		<Row ModifierId="GH_TUNNELER_BARBARIAN_BONUS" Context="Preview" Text="LOC_ABILITY_GH_TUNNELER_BARBARIAN_BONUS_DESCRIPTION"/>
	</ModifierStrings>
	<UnitAbilityModifiers>
		<Row UnitAbilityType="ABILITY_GH_TUNNELER_IGNORE_ZOC" ModifierId="GH_TUNNELER_IGNORE_ZOC"/>
		<Row UnitAbilityType="ABILITY_GH_TUNNELER_BARBARIAN_BONUS" ModifierId="GH_TUNNELER_BARBARIAN_BONUS"/>
	</UnitAbilityModifiers>
</GameInfo>""")

# 24. 比利·奇德 领袖能力《星辉在此闪耀》—— 本期只做《闪亮登场》两条数据层效果
#   a) 探明地图上的石油资源：MODIFIER_PLAYER_GRANT_FREE_RESOURCE_VISIBILITY
#      官方同款 GREATPERSON_REVEAL_OIL（GreatPeople_Scientists.xml:239-243 / 620-623）：
#      RunOnce=true, Permanent=true, ResourceType=RESOURCE_OIL 挂 TraitModifiers。
#   b) 解锁建造者改良「油井」：MODIFIER_PLAYER_ADJUST_VALID_IMPROVEMENT
#      官方同款 MINOR_CIV_LA_VENTA_CAN_COLLOSSAL_HEAD（Leaders.xml:2332 + 4940-4945）：
#      ImprovementType=IMPROVEMENT_OIL_WELL。该 Modifier 为玩家级（COLLECTION_OWNER）。
#   注：开局解锁「精炼」科技 + 「比利作为领袖时出生点绑定石油」走 Lua（见 Scripts 段）。
#   本期补强（用户确认方案 A）：
#     * 每个工业区 1 个遗物槽，由专用隐藏承载建筑提供，普通工业区建筑不加槽，
#       与「狡兔万事屋」原有 +1 槽互不替代。
#     * 每解锁一级政体，所有遗物产出翻倍：标准 Tier1–Tier4。
#       四种遗物产出都用原生 ScalingFactor=200 逐级挂接（多个百分比修正原生乘算）：
#       百分比会作用在遗物基础产出与比利原有 +4 科技、+2 生产力之上，所以
#       Science/Production 不能再叠加 flat YieldChange（同类型 flat 不叠加）。
#       TIER*_SCIENCE / TIER*_PRODUCTION 是旧存档兼容用的历史 flat 行，新档不再挂接；
#       新档改挂 TIER*_FAITH/TOURISM 与 SCALE_T*_SCIENCE/PRODUCTION。
#       政体等级由 Lua 统计已解锁政体对应的市政，并逐级一次性挂接下面的修正器；
#       两个属性分别记录旧式 Faith/Tourism 覆盖与新式 Science/Production 覆盖，
#       因此旧 Tier1 存档会补挂缺失的科技/生产力百分比，不会重复挂信仰/旅游。
BILLY_RELIC_TIER_COUNT = 4
_billy_tier_modifier_rows = []
_billy_tier_argument_rows = []
_billy_tier_type_rows = []
for _tier in range(1, BILLY_RELIC_TIER_COUNT + 1):
    _faith_id = f"GH_BILLY_RELIC_TIER{_tier}_FAITH"
    _tourism_id = f"GH_BILLY_RELIC_TIER{_tier}_TOURISM"
    _legacy_science_id = f"GH_BILLY_RELIC_TIER{_tier}_SCIENCE"
    _legacy_production_id = f"GH_BILLY_RELIC_TIER{_tier}_PRODUCTION"
    _science_scale_id = f"GH_BILLY_RELIC_SCALE_T{_tier}_SCIENCE"
    _production_scale_id = f"GH_BILLY_RELIC_SCALE_T{_tier}_PRODUCTION"
    # Legacy flat rows are no longer granted to new tiers.  Keep them at the
    # original leader values (4 Science / 2 Production) for old saves instead
    # of the old 4/8/16/32 and 2/4/8/16 escalation: flat additions for the same
    # Relic yield do not stack, so a stale larger flat could otherwise replace
    # the leader's base flat on an old save.
    _science_increment = 4
    _production_increment = 2
    _billy_tier_modifier_rows.extend([
        f'\t\t<Row ModifierId="{_faith_id}" ModifierType="MODIFIER_PLAYER_CITIES_ADJUST_GREATWORK_YIELD"/>',
        f'\t\t<Row ModifierId="{_tourism_id}" ModifierType="MODIFIER_PLAYER_CITIES_ADJUST_TOURISM"/>',
        f'\t\t<Row ModifierId="{_legacy_science_id}" ModifierType="MODIFIER_PLAYER_CITIES_ADJUST_GREATWORK_YIELD"/>',
        f'\t\t<Row ModifierId="{_legacy_production_id}" ModifierType="MODIFIER_PLAYER_CITIES_ADJUST_GREATWORK_YIELD"/>',
        f'\t\t<Row ModifierId="{_science_scale_id}" ModifierType="MODIFIER_PLAYER_CITIES_ADJUST_GREATWORK_YIELD"/>',
        f'\t\t<Row ModifierId="{_production_scale_id}" ModifierType="MODIFIER_PLAYER_CITIES_ADJUST_GREATWORK_YIELD"/>',
    ])
    _billy_tier_type_rows.extend([
        f'\t\t<Row Type="{_science_scale_id}" Kind="KIND_MODIFIER"/>',
        f'\t\t<Row Type="{_production_scale_id}" Kind="KIND_MODIFIER"/>',
    ])
    _billy_tier_argument_rows.extend([
        f'\t\t<Row ModifierId="{_faith_id}" Name="GreatWorkObjectType" Value="GREATWORKOBJECT_RELIC"/>',
        f'\t\t<Row ModifierId="{_faith_id}" Name="YieldType" Value="YIELD_FAITH"/>',
        f'\t\t<Row ModifierId="{_faith_id}" Name="ScalingFactor" Value="200"/>',
        f'\t\t<Row ModifierId="{_tourism_id}" Name="GreatWorkObjectType" Value="GREATWORKOBJECT_RELIC"/>',
        f'\t\t<Row ModifierId="{_tourism_id}" Name="ScalingFactor" Value="200"/>',
        f'\t\t<Row ModifierId="{_legacy_science_id}" Name="GreatWorkObjectType" Value="GREATWORKOBJECT_RELIC"/>',
        f'\t\t<Row ModifierId="{_legacy_science_id}" Name="YieldType" Value="YIELD_SCIENCE"/>',
        f'\t\t<Row ModifierId="{_legacy_science_id}" Name="YieldChange" Value="{_science_increment}"/>',
        f'\t\t<Row ModifierId="{_legacy_production_id}" Name="GreatWorkObjectType" Value="GREATWORKOBJECT_RELIC"/>',
        f'\t\t<Row ModifierId="{_legacy_production_id}" Name="YieldType" Value="YIELD_PRODUCTION"/>',
        f'\t\t<Row ModifierId="{_legacy_production_id}" Name="YieldChange" Value="{_production_increment}"/>',
        f'\t\t<Row ModifierId="{_science_scale_id}" Name="GreatWorkObjectType" Value="GREATWORKOBJECT_RELIC"/>',
        f'\t\t<Row ModifierId="{_science_scale_id}" Name="YieldType" Value="YIELD_SCIENCE"/>',
        f'\t\t<Row ModifierId="{_science_scale_id}" Name="ScalingFactor" Value="200"/>',
        f'\t\t<Row ModifierId="{_production_scale_id}" Name="GreatWorkObjectType" Value="GREATWORKOBJECT_RELIC"/>',
        f'\t\t<Row ModifierId="{_production_scale_id}" Name="YieldType" Value="YIELD_PRODUCTION"/>',
        f'\t\t<Row ModifierId="{_production_scale_id}" Name="ScalingFactor" Value="200"/>',
    ])
BILLY_RELIC_TIER_MODIFIER_ROWS = "\n".join(_billy_tier_modifier_rows)
BILLY_RELIC_TIER_ARGUMENT_ROWS = "\n".join(_billy_tier_argument_rows)
BILLY_RELIC_TIER_TYPE_ROWS = "\n".join(_billy_tier_type_rows)

w(os.path.join(PROJ, "Data", "GentleHouse_BillyAbility.xml"), f"""<?xml version="1.0" encoding="utf-8"?>
<GameInfo>
	<Types>
		<Row Type="ABILITY_GH_BILLY_RANGED" Kind="KIND_ABILITY"/>
		<Row Type="GH_MODIFIER_PLAYER_IMPROVEMENTS_ATTACH_MODIFIER" Kind="KIND_MODIFIER"/>
		<Row Type="BUILDING_GH_BILLY_IZ_RELIC" Kind="KIND_BUILDING"/>
{BILLY_RELIC_TIER_TYPE_ROWS}
	</Types>
	<Buildings>
		<Row BuildingType="BUILDING_GH_BILLY_IZ_RELIC"
			Name="LOC_BUILDING_GH_BILLY_IZ_RELIC_NAME"
			Description="LOC_BUILDING_GH_BILLY_IZ_RELIC_DESCRIPTION"
			PrereqDistrict="DISTRICT_INDUSTRIAL_ZONE"
			Cost="0"
			Maintenance="0"
			MustPurchase="true"
			InternalOnly="true"
			AdvisorType="ADVISOR_GENERIC"/>
	</Buildings>
	<Building_GreatWorks>
		<Row BuildingType="BUILDING_GH_BILLY_IZ_RELIC" GreatWorkSlotType="GREATWORKSLOT_RELIC" NumSlots="1"/>
	</Building_GreatWorks>
	<DynamicModifiers>
		<Row ModifierType="GH_MODIFIER_PLAYER_IMPROVEMENTS_ATTACH_MODIFIER" CollectionType="COLLECTION_PLAYER_IMPROVEMENTS" EffectType="EFFECT_ATTACH_MODIFIER"/>
	</DynamicModifiers>
	<TypeTags>
		<Row Type="ABILITY_GH_BILLY_RANGED" Tag="CLASS_RANGED"/>
	</TypeTags>
	<UnitAbilities>
		<Row UnitAbilityType="ABILITY_GH_BILLY_RANGED" Inactive="1" ShowFloatTextWhenEarned="0" Permanent="1"/>
	</UnitAbilities>
	<RequirementSets>
		<Row RequirementSetId="GH_REQSET_BILLY_PUNISHER_OPPONENT" RequirementSetType="REQUIREMENTSET_TEST_ANY"/>
	</RequirementSets>
	<RequirementSetRequirements>
		<Row RequirementSetId="GH_REQSET_BILLY_PUNISHER_OPPONENT" RequirementId="REQUIRES_OPPONENT_IS_BARBARIAN"/>
		<Row RequirementSetId="GH_REQSET_BILLY_PUNISHER_OPPONENT" RequirementId="OPPONENT_IS_FREE_CITY_REQUIREMENT"/>
	</RequirementSetRequirements>
	<Modifiers>
		<Row ModifierId="GH_BILLY_REVEAL_OIL" ModifierType="MODIFIER_PLAYER_GRANT_FREE_RESOURCE_VISIBILITY" Permanent="true"/>
		<Row ModifierId="GH_BILLY_VALID_OIL_WELL" ModifierType="MODIFIER_PLAYER_ADJUST_VALID_IMPROVEMENT"/>
		<Row ModifierId="GH_BILLY_GRANT_RANGED" ModifierType="MODIFIER_PLAYER_UNITS_GRANT_ABILITY" Permanent="1"/>
		<Row ModifierId="GH_BILLY_RANGED_STRENGTH" ModifierType="MODIFIER_UNIT_ADJUST_COMBAT_STRENGTH"/>
		<Row ModifierId="GH_BILLY_RANGED_IGNORE_ZOC" ModifierType="MODIFIER_PLAYER_UNIT_ADJUST_IGNORE_ZOC"/>
		<Row ModifierId="GH_BILLY_LESSONS_SCIENCE" ModifierType="MODIFIER_PLAYER_UNITS_ADJUST_POST_COMBAT_YIELD" SubjectRequirementSetId="REQUIREMENTS_OPPONENT_IS_BARBARIAN"/>
		<Row ModifierId="GH_BILLY_LESSONS_CULTURE" ModifierType="MODIFIER_PLAYER_UNITS_ADJUST_POST_COMBAT_YIELD" SubjectRequirementSetId="REQUIREMENTS_OPPONENT_IS_BARBARIAN"/>
		<Row ModifierId="GH_BILLY_PUNISHER_ROUNDS" ModifierType="MODIFIER_PLAYER_UNITS_ADJUST_COMBAT_STRENGTH" SubjectRequirementSetId="GH_REQSET_BILLY_PUNISHER_OPPONENT"/>
		<Row ModifierId="GH_BILLY_RELIC_SLOT" ModifierType="MODIFIER_PLAYER_CITIES_ADJUST_EXTRA_GREAT_WORK_SLOTS"/>
		<Row ModifierId="GH_BILLY_RELIC_SCIENCE" ModifierType="MODIFIER_PLAYER_CITIES_ADJUST_GREATWORK_YIELD"/>
		<Row ModifierId="GH_BILLY_RELIC_PRODUCTION" ModifierType="MODIFIER_PLAYER_CITIES_ADJUST_GREATWORK_YIELD"/>
		<Row ModifierId="GH_BILLY_NO_FRESH_WATER_HOUSING" ModifierType="MODIFIER_PLAYER_CITIES_ADJUST_NO_FRESH_WATER_HOUSING"/>
		<Row ModifierId="GH_BILLY_IMPROVEMENT_HOUSING_ATTACH" ModifierType="GH_MODIFIER_PLAYER_IMPROVEMENTS_ATTACH_MODIFIER"/>
		<Row ModifierId="GH_BILLY_IMPROVEMENT_HOUSING" ModifierType="MODIFIER_SINGLE_CITY_ADJUST_IMPROVEMENT_HOUSING"/>
		<Row ModifierId="GH_BILLY_DISTRICT_HOUSING_ATTACH" ModifierType="MODIFIER_ALL_CITIES_ATTACH_MODIFIER"/>
		<Row ModifierId="GH_BILLY_DISTRICT_HOUSING" ModifierType="MODIFIER_CITY_DISTRICTS_ADJUST_DISTRICT_HOUSING"/>
		<Row ModifierId="GH_BILLY_OIL_WELL_RELIC" ModifierType="MODIFIER_PLAYER_GRANT_RELIC" RunOnce="true" Permanent="true"/>
{BILLY_RELIC_TIER_MODIFIER_ROWS}
	</Modifiers>
	<ModifierArguments>
		<Row ModifierId="GH_BILLY_REVEAL_OIL" Name="ResourceType" Value="RESOURCE_OIL"/>
		<Row ModifierId="GH_BILLY_VALID_OIL_WELL" Name="ImprovementType" Value="IMPROVEMENT_OIL_WELL"/>
		<Row ModifierId="GH_BILLY_GRANT_RANGED" Name="AbilityType" Value="ABILITY_GH_BILLY_RANGED"/>
		<Row ModifierId="GH_BILLY_RANGED_STRENGTH" Name="Amount" Value="10"/>
		<Row ModifierId="GH_BILLY_RANGED_IGNORE_ZOC" Name="Ignore" Value="1"/>
		<Row ModifierId="GH_BILLY_LESSONS_SCIENCE" Name="YieldType" Value="YIELD_SCIENCE"/>
		<Row ModifierId="GH_BILLY_LESSONS_SCIENCE" Name="PercentDefeatedStrength" Value="20"/>
		<Row ModifierId="GH_BILLY_LESSONS_CULTURE" Name="YieldType" Value="YIELD_CULTURE"/>
		<Row ModifierId="GH_BILLY_LESSONS_CULTURE" Name="PercentDefeatedStrength" Value="20"/>
		<Row ModifierId="GH_BILLY_PUNISHER_ROUNDS" Name="Amount" Value="5"/>
		<Row ModifierId="GH_BILLY_RELIC_SLOT" Name="BuildingType" Value="BUILDING_GH_OFFICE"/>
		<Row ModifierId="GH_BILLY_RELIC_SLOT" Name="GreatWorkSlotType" Value="GREATWORKSLOT_RELIC"/>
		<Row ModifierId="GH_BILLY_RELIC_SLOT" Name="Amount" Value="1"/>
		<Row ModifierId="GH_BILLY_RELIC_SCIENCE" Name="GreatWorkObjectType" Value="GREATWORKOBJECT_RELIC"/>
		<Row ModifierId="GH_BILLY_RELIC_SCIENCE" Name="YieldType" Value="YIELD_SCIENCE"/>
		<Row ModifierId="GH_BILLY_RELIC_SCIENCE" Name="YieldChange" Value="4"/>
		<Row ModifierId="GH_BILLY_RELIC_PRODUCTION" Name="GreatWorkObjectType" Value="GREATWORKOBJECT_RELIC"/>
		<Row ModifierId="GH_BILLY_RELIC_PRODUCTION" Name="YieldType" Value="YIELD_PRODUCTION"/>
		<Row ModifierId="GH_BILLY_RELIC_PRODUCTION" Name="YieldChange" Value="2"/>
		<Row ModifierId="GH_BILLY_NO_FRESH_WATER_HOUSING" Name="NoHousing" Value="true"/>
		<Row ModifierId="GH_BILLY_IMPROVEMENT_HOUSING_ATTACH" Name="ModifierId" Value="GH_BILLY_IMPROVEMENT_HOUSING"/>
		<Row ModifierId="GH_BILLY_IMPROVEMENT_HOUSING" Name="Amount" Value="1"/>
		<Row ModifierId="GH_BILLY_DISTRICT_HOUSING_ATTACH" Name="ModifierId" Value="GH_BILLY_DISTRICT_HOUSING"/>
		<Row ModifierId="GH_BILLY_DISTRICT_HOUSING" Name="Amount" Value="1"/>
		<Row ModifierId="GH_BILLY_OIL_WELL_RELIC" Name="Amount" Value="1"/>
		<Row ModifierId="GH_BILLY_OIL_WELL_RELIC" Name="RelicSource" Value="RELIC_SOURCE_TRIBAL_VILLAGE"/>
{BILLY_RELIC_TIER_ARGUMENT_ROWS}
	</ModifierArguments>
	<ModifierStrings>
		<Row ModifierId="GH_BILLY_RANGED_STRENGTH" Context="Preview" Text="LOC_MOD_GH_BILLY_RANGED_PREVIEW"/>
		<Row ModifierId="GH_BILLY_PUNISHER_ROUNDS" Context="Preview" Text="LOC_MOD_GH_BILLY_PUNISHER_PREVIEW"/>
	</ModifierStrings>
	<UnitAbilityModifiers>
		<Row UnitAbilityType="ABILITY_GH_BILLY_RANGED" ModifierId="GH_BILLY_RANGED_STRENGTH"/>
		<Row UnitAbilityType="ABILITY_GH_BILLY_RANGED" ModifierId="GH_BILLY_RANGED_IGNORE_ZOC"/>
		<Row UnitAbilityType="ABILITY_GH_BILLY_RANGED" ModifierId="GH_BILLY_PUNISHER_ROUNDS"/>
	</UnitAbilityModifiers>
	<TraitModifiers>
		<Row TraitType="TRAIT_LEADER_BILLY" ModifierId="GH_BILLY_REVEAL_OIL"/>
		<Row TraitType="TRAIT_LEADER_BILLY" ModifierId="GH_BILLY_VALID_OIL_WELL"/>
		<Row TraitType="TRAIT_LEADER_BILLY" ModifierId="GH_BILLY_GRANT_RANGED"/>
		<Row TraitType="TRAIT_LEADER_BILLY" ModifierId="GH_BILLY_LESSONS_SCIENCE"/>
		<Row TraitType="TRAIT_LEADER_BILLY" ModifierId="GH_BILLY_LESSONS_CULTURE"/>
		<Row TraitType="TRAIT_LEADER_BILLY" ModifierId="GH_BILLY_RELIC_SLOT"/>
		<Row TraitType="TRAIT_LEADER_BILLY" ModifierId="GH_BILLY_RELIC_SCIENCE"/>
		<Row TraitType="TRAIT_LEADER_BILLY" ModifierId="GH_BILLY_RELIC_PRODUCTION"/>
		<Row TraitType="TRAIT_LEADER_BILLY" ModifierId="GH_BILLY_NO_FRESH_WATER_HOUSING"/>
		<Row TraitType="TRAIT_LEADER_BILLY" ModifierId="GH_BILLY_IMPROVEMENT_HOUSING_ATTACH"/>
		<Row TraitType="TRAIT_LEADER_BILLY" ModifierId="GH_BILLY_DISTRICT_HOUSING_ATTACH"/>
	</TraitModifiers>
</GameInfo>""")

# 25. 安比·德玛拉 领袖议程《安静的距离》纯数据实装
# 喜欢较少参与国际事务的文明，厌恶较多参与国际事务的文明。
# 参与度由三组原生信号取「任一」判定：结盟数（多/少）、城邦介入（介入/未介入）、与邻国交战（交战/未交战）。
# 再叠加原生 Guard（主要文明 + 相识 10 回合），通过两条 MODIFIER_PLAYER_DIPLOMACY_SIMPLE_MODIFIER 影响好感。
w(os.path.join(PROJ, "Data", "GentleHouse_AnbyAgenda.xml"), """<?xml version="1.0" encoding="utf-8"?>
<GameInfo>
	<Types>
		<Row Type="TRAIT_AGENDA_ANBY_QUIET_DISTANCE" Kind="KIND_TRAIT"/>
	</Types>
	<Traits>
		<Row TraitType="TRAIT_AGENDA_ANBY_QUIET_DISTANCE"/>
	</Traits>
	<Agendas>
		<Row AgendaType="AGENDA_ANBY_QUIET_DISTANCE" Name="LOC_AGENDA_ANBY_NAME" Description="LOC_AGENDA_ANBY_DESCRIPTION"/>
	</Agendas>
	<HistoricalAgendas>
		<Row LeaderType="LEADER_ANBY" AgendaType="AGENDA_ANBY_QUIET_DISTANCE"/>
	</HistoricalAgendas>
	<AgendaTraits>
		<Row AgendaType="AGENDA_ANBY_QUIET_DISTANCE" TraitType="TRAIT_AGENDA_ANBY_QUIET_DISTANCE"/>
	</AgendaTraits>
	<TraitModifiers>
		<Row TraitType="TRAIT_AGENDA_ANBY_QUIET_DISTANCE" ModifierId="GH_ANBY_AGENDA_LOW_INVOLVEMENT"/>
		<Row TraitType="TRAIT_AGENDA_ANBY_QUIET_DISTANCE" ModifierId="GH_ANBY_AGENDA_HIGH_INVOLVEMENT"/>
	</TraitModifiers>
	<Modifiers>
		<Row ModifierId="GH_ANBY_AGENDA_LOW_INVOLVEMENT" ModifierType="MODIFIER_PLAYER_DIPLOMACY_SIMPLE_MODIFIER" SubjectRequirementSetId="PLAYER_ANBY_LOW_INVOLVEMENT"/>
		<Row ModifierId="GH_ANBY_AGENDA_HIGH_INVOLVEMENT" ModifierType="MODIFIER_PLAYER_DIPLOMACY_SIMPLE_MODIFIER" SubjectRequirementSetId="PLAYER_ANBY_HIGH_INVOLVEMENT"/>
	</Modifiers>
	<ModifierArguments>
		<Row ModifierId="GH_ANBY_AGENDA_LOW_INVOLVEMENT" Name="InitialValue" Value="6"/>
		<Row ModifierId="GH_ANBY_AGENDA_LOW_INVOLVEMENT" Name="SimpleModifierDescription" Value="LOC_AGENDA_ANBY_NAME"/>
		<Row ModifierId="GH_ANBY_AGENDA_LOW_INVOLVEMENT" Name="StatementKey" Value="LOC_DIPLO_KUDO_LEADER_ANBY_REASON_ANY"/>
		<Row ModifierId="GH_ANBY_AGENDA_HIGH_INVOLVEMENT" Name="InitialValue" Value="-6"/>
		<Row ModifierId="GH_ANBY_AGENDA_HIGH_INVOLVEMENT" Name="SimpleModifierDescription" Value="LOC_AGENDA_ANBY_NAME"/>
		<Row ModifierId="GH_ANBY_AGENDA_HIGH_INVOLVEMENT" Name="StatementKey" Value="LOC_DIPLO_WARNING_LEADER_ANBY_REASON_ANY"/>
	</ModifierArguments>
	<RequirementSets>
		<Row RequirementSetId="ANBY_LOW_INVOLVEMENT_SIGNALS" RequirementSetType="REQUIREMENTSET_TEST_ANY"/>
		<Row RequirementSetId="ANBY_HIGH_INVOLVEMENT_SIGNALS" RequirementSetType="REQUIREMENTSET_TEST_ANY"/>
		<Row RequirementSetId="PLAYER_ANBY_LOW_INVOLVEMENT" RequirementSetType="REQUIREMENTSET_TEST_ALL"/>
		<Row RequirementSetId="PLAYER_ANBY_HIGH_INVOLVEMENT" RequirementSetType="REQUIREMENTSET_TEST_ALL"/>
	</RequirementSets>
	<RequirementSetRequirements>
		<Row RequirementSetId="ANBY_LOW_INVOLVEMENT_SIGNALS" RequirementId="REQUIRES_HAS_FEW_ALLIANCES"/>
		<Row RequirementSetId="ANBY_LOW_INVOLVEMENT_SIGNALS" RequirementId="REQUIRES_NOT_INVOLVED_MINORS"/>
		<Row RequirementSetId="ANBY_LOW_INVOLVEMENT_SIGNALS" RequirementId="REQUIRES_NOT_AT_WAR_WITH_NEIGHBORS"/>
		<Row RequirementSetId="ANBY_HIGH_INVOLVEMENT_SIGNALS" RequirementId="REQUIRES_HAS_MANY_ALLIANCES"/>
		<Row RequirementSetId="ANBY_HIGH_INVOLVEMENT_SIGNALS" RequirementId="REQUIRES_CONQUERING_ALLYING_MINORS"/>
		<Row RequirementSetId="ANBY_HIGH_INVOLVEMENT_SIGNALS" RequirementId="REQUIRES_AT_WAR_WITH_NEIGHBORS"/>
		<Row RequirementSetId="PLAYER_ANBY_LOW_INVOLVEMENT" RequirementId="REQUIRES_MAJOR_CIV_OPPONENT"/>
		<Row RequirementSetId="PLAYER_ANBY_LOW_INVOLVEMENT" RequirementId="REQUIRES_MET_10_TURNS_AGO"/>
		<Row RequirementSetId="PLAYER_ANBY_LOW_INVOLVEMENT" RequirementId="REQUIRES_ANBY_LOW_INVOLVEMENT"/>
		<Row RequirementSetId="PLAYER_ANBY_HIGH_INVOLVEMENT" RequirementId="REQUIRES_MAJOR_CIV_OPPONENT"/>
		<Row RequirementSetId="PLAYER_ANBY_HIGH_INVOLVEMENT" RequirementId="REQUIRES_MET_10_TURNS_AGO"/>
		<Row RequirementSetId="PLAYER_ANBY_HIGH_INVOLVEMENT" RequirementId="REQUIRES_ANBY_HIGH_INVOLVEMENT"/>
	</RequirementSetRequirements>
	<Requirements>
		<Row RequirementId="REQUIRES_ANBY_LOW_INVOLVEMENT" RequirementType="REQUIREMENT_REQUIREMENTSET_IS_MET"/>
		<Row RequirementId="REQUIRES_ANBY_HIGH_INVOLVEMENT" RequirementType="REQUIREMENT_REQUIREMENTSET_IS_MET"/>
	</Requirements>
	<RequirementArguments>
		<Row RequirementId="REQUIRES_ANBY_LOW_INVOLVEMENT" Name="RequirementSetId" Value="ANBY_LOW_INVOLVEMENT_SIGNALS"/>
		<Row RequirementId="REQUIRES_ANBY_HIGH_INVOLVEMENT" Name="RequirementSetId" Value="ANBY_HIGH_INVOLVEMENT_SIGNALS"/>
	</RequirementArguments>
</GameInfo>""")

# 26. 安比·德玛拉 领袖能力《过载引擎》-《精准放电》纯数据实装
# 文本口径：《精准放电》：供电充足的城市各项产出 +15%。
# 官方口径核实（DebugGameplay.sqlite + Expansion2_Governments.xml + GreatNegotiators_Leaders.xml）：
#   * 供电充足判定 = REQUIREMENT_CITY_IS_POWERED（XP2 原生需求类型，无参数）；
#     城市电力状态为 Powered 时为真（见 Expansion2_Civilopedia_Text.xml）。
#   * 城市各项产出百分比加成 = MODIFIER_PLAYER_CITIES_ADJUST_CITY_YIELD_MODIFIER
#     (COLLECTION_PLAYER_CITIES / EFFECT_ADJUST_CITY_YIELD_MODIFIER)，
#     参数 Amount / YieldType 支持逗号分隔的六项产出；官方祖鲁
#     TRAIT_SAME_CONTINENT_YIELD 即以此给 6 项产出 ±10%。
#   * 加载顺序：Modding.log 证实本模组 UpdateDatabase 早于 Expansion2_Governments.xml，
#     故不可直接引用 XP2 的 CITY_IS_POWERED 需求集（Modifiers.SubjectRequirementSetId
#     有指向 RequirementSets 的外键，先插入会失败）；这里自建同义需求类型与需求集。
w(os.path.join(PROJ, "Data", "GentleHouse_PrecisionDischarge.xml"), """<?xml version="1.0" encoding="utf-8"?>
<GameInfo>
	<Requirements>
		<Row RequirementId="GH_REQ_ANBY_CITY_IS_POWERED" RequirementType="REQUIREMENT_CITY_IS_POWERED"/>
	</Requirements>
	<RequirementSets>
		<Row RequirementSetId="GH_REQSET_ANBY_CITY_IS_POWERED" RequirementSetType="REQUIREMENTSET_TEST_ALL"/>
	</RequirementSets>
	<RequirementSetRequirements>
		<Row RequirementSetId="GH_REQSET_ANBY_CITY_IS_POWERED" RequirementId="GH_REQ_ANBY_CITY_IS_POWERED"/>
	</RequirementSetRequirements>
	<Modifiers>
		<Row ModifierId="GH_ANBY_PRECISION_DISCHARGE" ModifierType="MODIFIER_PLAYER_CITIES_ADJUST_CITY_YIELD_MODIFIER" SubjectRequirementSetId="GH_REQSET_ANBY_CITY_IS_POWERED"/>
	</Modifiers>
	<ModifierArguments>
		<Row ModifierId="GH_ANBY_PRECISION_DISCHARGE" Name="Amount" Value="15, 15, 15, 15, 15, 15"/>
		<Row ModifierId="GH_ANBY_PRECISION_DISCHARGE" Name="YieldType" Value="YIELD_FOOD, YIELD_PRODUCTION, YIELD_GOLD, YIELD_SCIENCE, YIELD_CULTURE, YIELD_FAITH"/>
	</ModifierArguments>
	<TraitModifiers>
		<Row TraitType="TRAIT_LEADER_ANBY" ModifierId="GH_ANBY_PRECISION_DISCHARGE"/>
	</TraitModifiers>
</GameInfo>""")

# 27. 安比·德玛拉 领袖能力《过载引擎》-《训练有素》数据实装
# 文本口径：《训练有素》：军事单位每过一回合便 +1 战斗力（此项战斗力加成最多 +5）。
# 实现分工：
#   * 数据层：5 个自定义 UnitPromotions（PROMOTION_GH_ANBY_TRAINED_1..5），
#     各自在 UnitPromotionModifiers 挂一个 MODIFIER_UNIT_ADJUST_COMBAT_STRENGTH
#     (Amount=1)，五层叠加即 +5 战斗力；独立 PromotionClass 不占用原版晋升树。
#   * 脚本层：GentleHouse_Gameplay.lua 按单位记录首次观察回合，每回合用
#     UnitExperience:SetPromotion 逐层授予（不消耗晋升点、上限 5 层）。
# 引擎核实：UnitExperience:SetPromotion(ePromotion: integer[UnitPromotionTypes])
# 仅在 Gameplay 上下文注册；Unit 无 AttachModifierByID，故用晋升承载。
_trained = ['<?xml version="1.0" encoding="utf-8"?>', '<GameInfo>', '\t<Types>',
            '\t\t<Row Type="PROMOTION_CLASS_GH_ANBY_TRAINED" Kind="KIND_PROMOTION_CLASS"/>']
for _i in range(1, 6):
    _trained.append(f'\t\t<Row Type="PROMOTION_GH_ANBY_TRAINED_{_i}" Kind="KIND_PROMOTION"/>')
    _trained.append(f'\t\t<Row Type="GH_ANBY_TRAINED_MOD_{_i}" Kind="KIND_MODIFIER"/>')
_trained += ['\t</Types>', '\t<UnitPromotionClasses>',
             '\t\t<Row PromotionClassType="PROMOTION_CLASS_GH_ANBY_TRAINED" Name="LOC_PROMOTION_CLASS_GH_ANBY_TRAINED_NAME"/>',
             '\t</UnitPromotionClasses>', '\t<UnitPromotions>']
for _i in range(1, 6):
    _trained.append(
        f'\t\t<Row UnitPromotionType="PROMOTION_GH_ANBY_TRAINED_{_i}" '
        f'Name="LOC_PROMOTION_GH_ANBY_TRAINED_{_i}_NAME" '
        f'Description="LOC_PROMOTION_GH_ANBY_TRAINED_{_i}_DESCRIPTION" '
        f'Level="{_i}" PromotionClass="PROMOTION_CLASS_GH_ANBY_TRAINED" Column="{_i - 1}"/>')
_trained += ['\t</UnitPromotions>', '\t<Modifiers>']
for _i in range(1, 6):
    _trained.append(f'\t\t<Row ModifierId="GH_ANBY_TRAINED_MOD_{_i}" ModifierType="MODIFIER_UNIT_ADJUST_COMBAT_STRENGTH"/>')
_trained += ['\t</Modifiers>', '\t<ModifierArguments>']
for _i in range(1, 6):
    _trained.append(f'\t\t<Row ModifierId="GH_ANBY_TRAINED_MOD_{_i}" Name="Amount" Value="1"/>')
_trained += ['\t</ModifierArguments>', '\t<ModifierStrings>']
for _i in range(1, 6):
    _trained.append(f'\t\t<Row ModifierId="GH_ANBY_TRAINED_MOD_{_i}" Context="Preview" Text="LOC_MOD_GH_ANBY_TRAINED_PREVIEW_{_i}"/>')
_trained += ['\t</ModifierStrings>', '\t<UnitPromotionModifiers>']
for _i in range(1, 6):
    _trained.append(f'\t\t<Row UnitPromotionType="PROMOTION_GH_ANBY_TRAINED_{_i}" ModifierId="GH_ANBY_TRAINED_MOD_{_i}"/>')
_trained += ['\t</UnitPromotionModifiers>', '</GameInfo>']
w(os.path.join(PROJ, "Data", "GentleHouse_Trained.xml"), "\n".join(_trained))

# 28. 安比·德玛拉 领袖能力《过载引擎》-《电荷传导》纯数据实装
# 文本口径（后修订为"专业区域"）：《电荷传导》：每个专业区域额外提供 1 点电力（其他区域不提供）。
# 引擎核实（DebugGameplay.sqlite + XP2 GameCore DLL + Base/Assets/Gameplay/Data/Policies.xml）：
#   * Districts / Districts_XP2 均无"提供电力"列；电力只能由 Buildings_XP2、
#     Resource_Consumption 或 EFFECT_ADJUST_CITY_FREE_POWER 修改器提供。
#   * 官方 MODIFIER_PLAYER_CITIES_ADJUST_FREE_POWER
#     (COLLECTION_PLAYER_CITIES / EFFECT_ADJUST_CITY_FREE_POWER)
#     参数 Amount + SourceType，本模组妮可 GH_NICOLE_IC_FREE_POWER 已实测通过；
#     FREE_POWER_SOURCE_MISC 为 DLL 内合法枚举。
#   * 没有"城市区域总数"需求类型，只有 REQUIREMENT_CITY_HAS_X_SPECIALTY_DISTRICTS
#     （官方 Policies.xml 的古典共和 / 新政同款，Amount=N 表示"至少 N 个专业区域"，
#     Inverse=1 的 REQUIRES_CITY_HAS_0_SPECIALTY_DISTRICTS 佐证为 >= 语义）。
#     因此用 1..20 档阶梯：每档一个 +1 电力修改器，城市有 K 个专业区域时
#     前 K 档同时生效，累计 +K 电力；20 档远超人口上限允许的区域数。
#   * 加载顺序：本模组 UpdateDatabase 早于 XP2/DLC，故全部需求与需求集自建，
#     不引用任何资料片的区域类型或需求集（避免外键失败）。
_cc = ['<?xml version="1.0" encoding="utf-8"?>', '<GameInfo>', '\t<Requirements>']
for _n in range(1, 21):
    _cc.append(f'\t\t<Row RequirementId="GH_REQ_ANBY_DISTRICTS_{_n}" RequirementType="REQUIREMENT_CITY_HAS_X_SPECIALTY_DISTRICTS"/>')
_cc += ['\t</Requirements>', '\t<RequirementArguments>']
for _n in range(1, 21):
    _cc.append(f'\t\t<Row RequirementId="GH_REQ_ANBY_DISTRICTS_{_n}" Name="Amount" Value="{_n}"/>')
_cc += ['\t</RequirementArguments>', '\t<RequirementSets>']
for _n in range(1, 21):
    _cc.append(f'\t\t<Row RequirementSetId="GH_REQSET_ANBY_DISTRICTS_{_n}" RequirementSetType="REQUIREMENTSET_TEST_ALL"/>')
_cc += ['\t</RequirementSets>', '\t<RequirementSetRequirements>']
for _n in range(1, 21):
    _cc.append(f'\t\t<Row RequirementSetId="GH_REQSET_ANBY_DISTRICTS_{_n}" RequirementId="GH_REQ_ANBY_DISTRICTS_{_n}"/>')
_cc += ['\t</RequirementSetRequirements>', '\t<Modifiers>']
for _n in range(1, 21):
    _cc.append(f'\t\t<Row ModifierId="GH_ANBY_CHARGE_CONDUCTION_{_n}" ModifierType="MODIFIER_PLAYER_CITIES_ADJUST_FREE_POWER" SubjectRequirementSetId="GH_REQSET_ANBY_DISTRICTS_{_n}"/>')
_cc += ['\t</Modifiers>', '\t<ModifierArguments>']
for _n in range(1, 21):
    _cc.append(f'\t\t<Row ModifierId="GH_ANBY_CHARGE_CONDUCTION_{_n}" Name="Amount" Value="1"/>')
    _cc.append(f'\t\t<Row ModifierId="GH_ANBY_CHARGE_CONDUCTION_{_n}" Name="SourceType" Value="FREE_POWER_SOURCE_MISC"/>')
_cc += ['\t</ModifierArguments>', '\t<TraitModifiers>']
for _n in range(1, 21):
    _cc.append(f'\t\t<Row TraitType="TRAIT_LEADER_ANBY" ModifierId="GH_ANBY_CHARGE_CONDUCTION_{_n}"/>')
_cc += ['\t</TraitModifiers>', '</GameInfo>']
w(os.path.join(PROJ, "Data", "GentleHouse_ChargeConduction.xml"), "\n".join(_cc))

# 29. 安比·德玛拉 领袖能力《过载引擎》-《街头经验》纯数据实装
# 文本口径：《街头经验》：取消军事单位击杀蛮族后的经验值限制，军事单位击杀蛮族单位后
#           可正常获得经验值。
# 官方同款实现（JuliusCaesar DLC）：
#   * TRAIT_CAESAR_NO_XP_LIMIT 使用 MODIFIER_PLAYER_UNITS_ADJUST_UNIT_NO_BARB_XP_LIMIT
#     (COLLECTION_PLAYER_UNITS / EFFECT_ADJUST_UNIT_NO_BARB_XP_LIMIT)，
#     参数 NoLimit=true，挂 TraitModifiers(TRAIT_LEADER_CAESAR)；
#     官方文案即 "always earn normal XP"  against Barbarians。
#   * 该效果同时绕过 GlobalParameters 的 EXPERIENCE_MAX_BARB_LEVEL=2 与
#     EXPERIENCE_BARB_SOFT_CAP=1 限制，且只作用于该领袖的单位，不改全局参数。
# 加载顺序避坑：Modding.log 中本模组(251行)早于 JuliusCaesar.dep(566行)，
#   而 DynamicModifiers.ModifierType 对 Types 有外键，故不能直接引用凯撒 DLC
#   注册的 ModifierType；本模组自建同义 Type + DynamicModifiers 行（自定义 ID，
#   不与 DLC 冲突）。EFFECT_ADJUST_UNIT_NO_BARB_XP_LIMIT(KIND_EFFECT) 与
#   COLLECTION_PLAYER_UNITS(KIND_COLLECTION) 已在基础 Types 表中，可直接引用。
w(os.path.join(PROJ, "Data", "GentleHouse_StreetExperience.xml"), """<?xml version="1.0" encoding="utf-8"?>
<GameInfo>
	<Types>
		<Row Type="GH_MODIFIER_ANBY_NO_BARB_XP_LIMIT" Kind="KIND_MODIFIER"/>
	</Types>
	<DynamicModifiers>
		<Row ModifierType="GH_MODIFIER_ANBY_NO_BARB_XP_LIMIT" CollectionType="COLLECTION_PLAYER_UNITS" EffectType="EFFECT_ADJUST_UNIT_NO_BARB_XP_LIMIT"/>
	</DynamicModifiers>
	<Modifiers>
		<Row ModifierId="GH_ANBY_STREET_EXPERIENCE" ModifierType="GH_MODIFIER_ANBY_NO_BARB_XP_LIMIT"/>
	</Modifiers>
	<ModifierArguments>
		<Row ModifierId="GH_ANBY_STREET_EXPERIENCE" Name="NoLimit" Value="1"/>
	</ModifierArguments>
	<TraitModifiers>
		<Row TraitType="TRAIT_LEADER_ANBY" ModifierId="GH_ANBY_STREET_EXPERIENCE"/>
	</TraitModifiers>
</GameInfo>""")

# 30. 安比·德玛拉 领袖能力《过载引擎》-《充能电场》
# 文本口径：回合开始时，若单位位于己方领土内，则 +2 移动力。
# 第一次尝试（作废）：官方后勤学 MODIFIER_PLAYER_UNITS_ADJUST_FRIENDLY_TERRITORY_START_MOVEMENT
#   + 自建 REQUIREMENT_UNIT_IN_OWNER_TERRITORY 需求集挂 TraitModifiers。
#   Modding.log 确认 XML 正常加载、Database.log 无报错，但城内勇士回合开始仍 2/2，
#   说明该 Effect 从 TraitModifiers 不触发。
# 现行方案（复用本模组《侵蚀能量场》已实测生效的链路）：
#   * ABILITY_GH_CHARGED_FIELD（Inactive=1, Permanent=0），TypeTags 覆盖官方全部 CLASS_*；
#   * UnitAbilityModifiers 挂 GH_ANBY_CHARGED_FIELD_MOVEMENT
#     (MODIFIER_PLAYER_UNIT_ADJUST_MOVEMENT, Amount=2)，与《侵蚀能量场》的 -1 同款；
#   * Gameplay Lua 每回合开始按 Map.GetPlot(x,y):GetOwner()==playerID 快照判定，
#     用 pUnit:GetAbility():ChangeAbilityCount 增删该能力；Game 属性按回合去重，
#     UI 桥 Events.PlayerTurnActivated 再推送一次（幂等）。
_charged_tag_rows = "\n".join(
    '\t\t<Row Type="ABILITY_GH_CHARGED_FIELD" Tag="%s"/>' % _t for _t in _GH_EROSIVE_CLASSES
)
w(os.path.join(PROJ, "Data", "GentleHouse_ChargedField.xml"), """<?xml version="1.0" encoding="utf-8"?>
<GameInfo>
	<Types>
		<Row Type="ABILITY_GH_CHARGED_FIELD" Kind="KIND_ABILITY"/>
	</Types>
	<TypeTags>
""" + _charged_tag_rows + """
	</TypeTags>
	<UnitAbilities>
		<Row UnitAbilityType="ABILITY_GH_CHARGED_FIELD" Inactive="1" ShowFloatTextWhenEarned="0" Permanent="0"/>
	</UnitAbilities>
	<Modifiers>
		<Row ModifierId="GH_ANBY_CHARGED_FIELD_MOVEMENT" ModifierType="MODIFIER_PLAYER_UNIT_ADJUST_MOVEMENT"/>
	</Modifiers>
	<ModifierArguments>
		<Row ModifierId="GH_ANBY_CHARGED_FIELD_MOVEMENT" Name="Amount" Value="2"/>
	</ModifierArguments>
	<UnitAbilityModifiers>
		<Row UnitAbilityType="ABILITY_GH_CHARGED_FIELD" ModifierId="GH_ANBY_CHARGED_FIELD_MOVEMENT"/>
	</UnitAbilityModifiers>
</GameInfo>""")


# 28. 猫宫·又奈 领袖议程《大青花鱼》纯数据实装
# 判据（按拍板文案）：喜欢改良最多海洋资源的文明；讨厌只改良陆地资源的文明。
# 与安比《安静的距离》同款：原生需求 + REQUIREMENT_REQUIREMENTSET_IS_MET 组合判定 + 原生 Guard。
# 原生需求只支持「是否改良了某资源」的布尔值（没有按数量比较的原生需求类型），所以用两组信号：
#   NEKO_SEA_SIGNALS (ANY)  = 已改良以下任意一种纯水域资源：鱼/螃蟹/鲸/珍珠/海龟/琥珀/沉船宝藏
#   NEKO_LAND_SIGNALS (ANY) = 已改良任意一种纯陆地资源（Bonus + Luxury + Strategic 陆地全集）
#   NEKO_SEA_NONE_SIGNALS (ALL) = 上述水域资源全部未改良（Requirement 行上 Inverse=1）
#   KUDO (+6)   = 主要文明 + 相识10回合 + 改良过任意海洋资源
#   WARNING (-6)= 主要文明 + 相识10回合 + 改良过任意陆地资源 + 未改良任何海洋资源
w(os.path.join(PROJ, "Data", "GentleHouse_NekoAgenda.xml"), """<?xml version="1.0" encoding="utf-8"?>
<GameInfo>
	<Types>
		<Row Type="TRAIT_AGENDA_NEKO_GREAT_MACKEREL" Kind="KIND_TRAIT"/>
	</Types>
	<Traits>
		<Row TraitType="TRAIT_AGENDA_NEKO_GREAT_MACKEREL"/>
	</Traits>
	<Agendas>
		<Row AgendaType="AGENDA_NEKO_GREAT_MACKEREL" Name="LOC_AGENDA_NEKO_NAME" Description="LOC_AGENDA_NEKO_DESCRIPTION"/>
	</Agendas>
	<HistoricalAgendas>
		<Row LeaderType="LEADER_NEKO" AgendaType="AGENDA_NEKO_GREAT_MACKEREL"/>
	</HistoricalAgendas>
	<AgendaTraits>
		<Row AgendaType="AGENDA_NEKO_GREAT_MACKEREL" TraitType="TRAIT_AGENDA_NEKO_GREAT_MACKEREL"/>
	</AgendaTraits>
	<TraitModifiers>
		<Row TraitType="TRAIT_AGENDA_NEKO_GREAT_MACKEREL" ModifierId="GH_NEKO_AGENDA_LOVES_SEA"/>
		<Row TraitType="TRAIT_AGENDA_NEKO_GREAT_MACKEREL" ModifierId="GH_NEKO_AGENDA_HATES_LAND_ONLY"/>
	</TraitModifiers>
	<Modifiers>
		<Row ModifierId="GH_NEKO_AGENDA_LOVES_SEA" ModifierType="MODIFIER_PLAYER_DIPLOMACY_SIMPLE_MODIFIER" SubjectRequirementSetId="PLAYER_NEKO_LOVES_SEA"/>
		<Row ModifierId="GH_NEKO_AGENDA_HATES_LAND_ONLY" ModifierType="MODIFIER_PLAYER_DIPLOMACY_SIMPLE_MODIFIER" SubjectRequirementSetId="PLAYER_NEKO_HATES_LAND_ONLY"/>
	</Modifiers>
	<ModifierArguments>
		<Row ModifierId="GH_NEKO_AGENDA_LOVES_SEA" Name="InitialValue" Value="6"/>
		<Row ModifierId="GH_NEKO_AGENDA_LOVES_SEA" Name="SimpleModifierDescription" Value="LOC_AGENDA_NEKO_NAME"/>
		<Row ModifierId="GH_NEKO_AGENDA_LOVES_SEA" Name="StatementKey" Value="LOC_DIPLO_KUDO_LEADER_NEKO_REASON_ANY"/>
		<Row ModifierId="GH_NEKO_AGENDA_HATES_LAND_ONLY" Name="InitialValue" Value="-6"/>
		<Row ModifierId="GH_NEKO_AGENDA_HATES_LAND_ONLY" Name="SimpleModifierDescription" Value="LOC_AGENDA_NEKO_NAME"/>
		<Row ModifierId="GH_NEKO_AGENDA_HATES_LAND_ONLY" Name="StatementKey" Value="LOC_DIPLO_WARNING_LEADER_NEKO_REASON_ANY"/>
	</ModifierArguments>
	<RequirementSets>
		<Row RequirementSetId="NEKO_SEA_SIGNALS" RequirementSetType="REQUIREMENTSET_TEST_ANY"/>
		<Row RequirementSetId="NEKO_SEA_NONE_SIGNALS" RequirementSetType="REQUIREMENTSET_TEST_ALL"/>
		<Row RequirementSetId="NEKO_LAND_SIGNALS" RequirementSetType="REQUIREMENTSET_TEST_ANY"/>
		<Row RequirementSetId="PLAYER_NEKO_LOVES_SEA" RequirementSetType="REQUIREMENTSET_TEST_ALL"/>
		<Row RequirementSetId="PLAYER_NEKO_HATES_LAND_ONLY" RequirementSetType="REQUIREMENTSET_TEST_ALL"/>
	</RequirementSets>
	<RequirementSetRequirements>
		<Row RequirementSetId="NEKO_SEA_SIGNALS" RequirementId="GH_NEKO_SEA_FISH"/>
		<Row RequirementSetId="NEKO_SEA_SIGNALS" RequirementId="GH_NEKO_SEA_CRABS"/>
		<Row RequirementSetId="NEKO_SEA_SIGNALS" RequirementId="GH_NEKO_SEA_WHALES"/>
		<Row RequirementSetId="NEKO_SEA_SIGNALS" RequirementId="GH_NEKO_SEA_PEARLS"/>
		<Row RequirementSetId="NEKO_SEA_SIGNALS" RequirementId="GH_NEKO_SEA_TURTLES"/>
		<Row RequirementSetId="NEKO_SEA_SIGNALS" RequirementId="GH_NEKO_SEA_AMBER"/>
		<Row RequirementSetId="NEKO_SEA_SIGNALS" RequirementId="GH_NEKO_SEA_SHIPWRECK"/>
		<Row RequirementSetId="NEKO_SEA_NONE_SIGNALS" RequirementId="GH_NEKO_SEA_FISH_N"/>
		<Row RequirementSetId="NEKO_SEA_NONE_SIGNALS" RequirementId="GH_NEKO_SEA_CRABS_N"/>
		<Row RequirementSetId="NEKO_SEA_NONE_SIGNALS" RequirementId="GH_NEKO_SEA_WHALES_N"/>
		<Row RequirementSetId="NEKO_SEA_NONE_SIGNALS" RequirementId="GH_NEKO_SEA_PEARLS_N"/>
		<Row RequirementSetId="NEKO_SEA_NONE_SIGNALS" RequirementId="GH_NEKO_SEA_TURTLES_N"/>
		<Row RequirementSetId="NEKO_SEA_NONE_SIGNALS" RequirementId="GH_NEKO_SEA_AMBER_N"/>
		<Row RequirementSetId="NEKO_SEA_NONE_SIGNALS" RequirementId="GH_NEKO_SEA_SHIPWRECK_N"/>
		<Row RequirementSetId="NEKO_LAND_SIGNALS" RequirementId="GH_NEKO_LAND_ALUMINUM"/>
		<Row RequirementSetId="NEKO_LAND_SIGNALS" RequirementId="GH_NEKO_LAND_ANTIQUITY_SITE"/>
		<Row RequirementSetId="NEKO_LAND_SIGNALS" RequirementId="GH_NEKO_LAND_BANANAS"/>
		<Row RequirementSetId="NEKO_LAND_SIGNALS" RequirementId="GH_NEKO_LAND_CATTLE"/>
		<Row RequirementSetId="NEKO_LAND_SIGNALS" RequirementId="GH_NEKO_LAND_CINNAMON"/>
		<Row RequirementSetId="NEKO_LAND_SIGNALS" RequirementId="GH_NEKO_LAND_CITRUS"/>
		<Row RequirementSetId="NEKO_LAND_SIGNALS" RequirementId="GH_NEKO_LAND_CLOVES"/>
		<Row RequirementSetId="NEKO_LAND_SIGNALS" RequirementId="GH_NEKO_LAND_COAL"/>
		<Row RequirementSetId="NEKO_LAND_SIGNALS" RequirementId="GH_NEKO_LAND_COCOA"/>
		<Row RequirementSetId="NEKO_LAND_SIGNALS" RequirementId="GH_NEKO_LAND_COFFEE"/>
		<Row RequirementSetId="NEKO_LAND_SIGNALS" RequirementId="GH_NEKO_LAND_COPPER"/>
		<Row RequirementSetId="NEKO_LAND_SIGNALS" RequirementId="GH_NEKO_LAND_COSMETICS"/>
		<Row RequirementSetId="NEKO_LAND_SIGNALS" RequirementId="GH_NEKO_LAND_COTTON"/>
		<Row RequirementSetId="NEKO_LAND_SIGNALS" RequirementId="GH_NEKO_LAND_DEER"/>
		<Row RequirementSetId="NEKO_LAND_SIGNALS" RequirementId="GH_NEKO_LAND_DIAMONDS"/>
		<Row RequirementSetId="NEKO_LAND_SIGNALS" RequirementId="GH_NEKO_LAND_DYES"/>
		<Row RequirementSetId="NEKO_LAND_SIGNALS" RequirementId="GH_NEKO_LAND_FURS"/>
		<Row RequirementSetId="NEKO_LAND_SIGNALS" RequirementId="GH_NEKO_LAND_GYPSUM"/>
		<Row RequirementSetId="NEKO_LAND_SIGNALS" RequirementId="GH_NEKO_LAND_HONEY"/>
		<Row RequirementSetId="NEKO_LAND_SIGNALS" RequirementId="GH_NEKO_LAND_HORSES"/>
		<Row RequirementSetId="NEKO_LAND_SIGNALS" RequirementId="GH_NEKO_LAND_INCENSE"/>
		<Row RequirementSetId="NEKO_LAND_SIGNALS" RequirementId="GH_NEKO_LAND_IRON"/>
		<Row RequirementSetId="NEKO_LAND_SIGNALS" RequirementId="GH_NEKO_LAND_IVORY"/>
		<Row RequirementSetId="NEKO_LAND_SIGNALS" RequirementId="GH_NEKO_LAND_JADE"/>
		<Row RequirementSetId="NEKO_LAND_SIGNALS" RequirementId="GH_NEKO_LAND_JEANS"/>
		<Row RequirementSetId="NEKO_LAND_SIGNALS" RequirementId="GH_NEKO_LAND_MAIZE"/>
		<Row RequirementSetId="NEKO_LAND_SIGNALS" RequirementId="GH_NEKO_LAND_MARBLE"/>
		<Row RequirementSetId="NEKO_LAND_SIGNALS" RequirementId="GH_NEKO_LAND_MERCURY"/>
		<Row RequirementSetId="NEKO_LAND_SIGNALS" RequirementId="GH_NEKO_LAND_NITER"/>
		<Row RequirementSetId="NEKO_LAND_SIGNALS" RequirementId="GH_NEKO_LAND_OLIVES"/>
		<Row RequirementSetId="NEKO_LAND_SIGNALS" RequirementId="GH_NEKO_LAND_PERFUME"/>
		<Row RequirementSetId="NEKO_LAND_SIGNALS" RequirementId="GH_NEKO_LAND_RICE"/>
		<Row RequirementSetId="NEKO_LAND_SIGNALS" RequirementId="GH_NEKO_LAND_SALT"/>
		<Row RequirementSetId="NEKO_LAND_SIGNALS" RequirementId="GH_NEKO_LAND_SHEEP"/>
		<Row RequirementSetId="NEKO_LAND_SIGNALS" RequirementId="GH_NEKO_LAND_SILK"/>
		<Row RequirementSetId="NEKO_LAND_SIGNALS" RequirementId="GH_NEKO_LAND_SILVER"/>
		<Row RequirementSetId="NEKO_LAND_SIGNALS" RequirementId="GH_NEKO_LAND_SPICES"/>
		<Row RequirementSetId="NEKO_LAND_SIGNALS" RequirementId="GH_NEKO_LAND_STONE"/>
		<Row RequirementSetId="NEKO_LAND_SIGNALS" RequirementId="GH_NEKO_LAND_SUGAR"/>
		<Row RequirementSetId="NEKO_LAND_SIGNALS" RequirementId="GH_NEKO_LAND_TEA"/>
		<Row RequirementSetId="NEKO_LAND_SIGNALS" RequirementId="GH_NEKO_LAND_TOBACCO"/>
		<Row RequirementSetId="NEKO_LAND_SIGNALS" RequirementId="GH_NEKO_LAND_TOYS"/>
		<Row RequirementSetId="NEKO_LAND_SIGNALS" RequirementId="GH_NEKO_LAND_TRUFFLES"/>
		<Row RequirementSetId="NEKO_LAND_SIGNALS" RequirementId="GH_NEKO_LAND_URANIUM"/>
		<Row RequirementSetId="NEKO_LAND_SIGNALS" RequirementId="GH_NEKO_LAND_WHEAT"/>
		<Row RequirementSetId="NEKO_LAND_SIGNALS" RequirementId="GH_NEKO_LAND_WINE"/>
		<Row RequirementSetId="PLAYER_NEKO_LOVES_SEA" RequirementId="REQUIRES_MAJOR_CIV_OPPONENT"/>
		<Row RequirementSetId="PLAYER_NEKO_LOVES_SEA" RequirementId="REQUIRES_MET_10_TURNS_AGO"/>
		<Row RequirementSetId="PLAYER_NEKO_LOVES_SEA" RequirementId="GH_NEKO_REQ_HAS_SEA"/>
		<Row RequirementSetId="PLAYER_NEKO_HATES_LAND_ONLY" RequirementId="REQUIRES_MAJOR_CIV_OPPONENT"/>
		<Row RequirementSetId="PLAYER_NEKO_HATES_LAND_ONLY" RequirementId="REQUIRES_MET_10_TURNS_AGO"/>
		<Row RequirementSetId="PLAYER_NEKO_HATES_LAND_ONLY" RequirementId="GH_NEKO_REQ_HAS_LAND"/>
		<Row RequirementSetId="PLAYER_NEKO_HATES_LAND_ONLY" RequirementId="GH_NEKO_REQ_NO_SEA"/>
	</RequirementSetRequirements>
	<Requirements>
		<Row RequirementId="GH_NEKO_SEA_FISH" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_SEA_CRABS" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_SEA_WHALES" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_SEA_PEARLS" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_SEA_TURTLES" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_SEA_AMBER" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_SEA_SHIPWRECK" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_LAND_ALUMINUM" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_LAND_ANTIQUITY_SITE" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_LAND_BANANAS" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_LAND_CATTLE" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_LAND_CINNAMON" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_LAND_CITRUS" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_LAND_CLOVES" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_LAND_COAL" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_LAND_COCOA" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_LAND_COFFEE" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_LAND_COPPER" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_LAND_COSMETICS" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_LAND_COTTON" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_LAND_DEER" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_LAND_DIAMONDS" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_LAND_DYES" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_LAND_FURS" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_LAND_GYPSUM" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_LAND_HONEY" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_LAND_HORSES" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_LAND_INCENSE" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_LAND_IRON" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_LAND_IVORY" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_LAND_JADE" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_LAND_JEANS" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_LAND_MAIZE" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_LAND_MARBLE" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_LAND_MERCURY" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_LAND_NITER" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_LAND_OLIVES" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_LAND_PERFUME" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_LAND_RICE" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_LAND_SALT" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_LAND_SHEEP" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_LAND_SILK" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_LAND_SILVER" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_LAND_SPICES" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_LAND_STONE" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_LAND_SUGAR" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_LAND_TEA" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_LAND_TOBACCO" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_LAND_TOYS" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_LAND_TRUFFLES" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_LAND_URANIUM" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_LAND_WHEAT" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_LAND_WINE" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED"/>
		<Row RequirementId="GH_NEKO_SEA_FISH_N" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED" Inverse="1"/>
		<Row RequirementId="GH_NEKO_SEA_CRABS_N" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED" Inverse="1"/>
		<Row RequirementId="GH_NEKO_SEA_WHALES_N" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED" Inverse="1"/>
		<Row RequirementId="GH_NEKO_SEA_PEARLS_N" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED" Inverse="1"/>
		<Row RequirementId="GH_NEKO_SEA_TURTLES_N" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED" Inverse="1"/>
		<Row RequirementId="GH_NEKO_SEA_AMBER_N" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED" Inverse="1"/>
		<Row RequirementId="GH_NEKO_SEA_SHIPWRECK_N" RequirementType="REQUIREMENT_PLAYER_HAS_RESOURCE_IMPROVED" Inverse="1"/>
		<Row RequirementId="GH_NEKO_REQ_HAS_SEA" RequirementType="REQUIREMENT_REQUIREMENTSET_IS_MET"/>
		<Row RequirementId="GH_NEKO_REQ_HAS_LAND" RequirementType="REQUIREMENT_REQUIREMENTSET_IS_MET"/>
		<Row RequirementId="GH_NEKO_REQ_NO_SEA" RequirementType="REQUIREMENT_REQUIREMENTSET_IS_MET"/>
	</Requirements>
	<RequirementArguments>
		<Row RequirementId="GH_NEKO_SEA_FISH" Name="ResourceType" Value="RESOURCE_FISH"/>
		<Row RequirementId="GH_NEKO_SEA_CRABS" Name="ResourceType" Value="RESOURCE_CRABS"/>
		<Row RequirementId="GH_NEKO_SEA_WHALES" Name="ResourceType" Value="RESOURCE_WHALES"/>
		<Row RequirementId="GH_NEKO_SEA_PEARLS" Name="ResourceType" Value="RESOURCE_PEARLS"/>
		<Row RequirementId="GH_NEKO_SEA_TURTLES" Name="ResourceType" Value="RESOURCE_TURTLES"/>
		<Row RequirementId="GH_NEKO_SEA_AMBER" Name="ResourceType" Value="RESOURCE_AMBER"/>
		<Row RequirementId="GH_NEKO_SEA_SHIPWRECK" Name="ResourceType" Value="RESOURCE_SHIPWRECK"/>
		<Row RequirementId="GH_NEKO_LAND_ALUMINUM" Name="ResourceType" Value="RESOURCE_ALUMINUM"/>
		<Row RequirementId="GH_NEKO_LAND_ANTIQUITY_SITE" Name="ResourceType" Value="RESOURCE_ANTIQUITY_SITE"/>
		<Row RequirementId="GH_NEKO_LAND_BANANAS" Name="ResourceType" Value="RESOURCE_BANANAS"/>
		<Row RequirementId="GH_NEKO_LAND_CATTLE" Name="ResourceType" Value="RESOURCE_CATTLE"/>
		<Row RequirementId="GH_NEKO_LAND_CINNAMON" Name="ResourceType" Value="RESOURCE_CINNAMON"/>
		<Row RequirementId="GH_NEKO_LAND_CITRUS" Name="ResourceType" Value="RESOURCE_CITRUS"/>
		<Row RequirementId="GH_NEKO_LAND_CLOVES" Name="ResourceType" Value="RESOURCE_CLOVES"/>
		<Row RequirementId="GH_NEKO_LAND_COAL" Name="ResourceType" Value="RESOURCE_COAL"/>
		<Row RequirementId="GH_NEKO_LAND_COCOA" Name="ResourceType" Value="RESOURCE_COCOA"/>
		<Row RequirementId="GH_NEKO_LAND_COFFEE" Name="ResourceType" Value="RESOURCE_COFFEE"/>
		<Row RequirementId="GH_NEKO_LAND_COPPER" Name="ResourceType" Value="RESOURCE_COPPER"/>
		<Row RequirementId="GH_NEKO_LAND_COSMETICS" Name="ResourceType" Value="RESOURCE_COSMETICS"/>
		<Row RequirementId="GH_NEKO_LAND_COTTON" Name="ResourceType" Value="RESOURCE_COTTON"/>
		<Row RequirementId="GH_NEKO_LAND_DEER" Name="ResourceType" Value="RESOURCE_DEER"/>
		<Row RequirementId="GH_NEKO_LAND_DIAMONDS" Name="ResourceType" Value="RESOURCE_DIAMONDS"/>
		<Row RequirementId="GH_NEKO_LAND_DYES" Name="ResourceType" Value="RESOURCE_DYES"/>
		<Row RequirementId="GH_NEKO_LAND_FURS" Name="ResourceType" Value="RESOURCE_FURS"/>
		<Row RequirementId="GH_NEKO_LAND_GYPSUM" Name="ResourceType" Value="RESOURCE_GYPSUM"/>
		<Row RequirementId="GH_NEKO_LAND_HONEY" Name="ResourceType" Value="RESOURCE_HONEY"/>
		<Row RequirementId="GH_NEKO_LAND_HORSES" Name="ResourceType" Value="RESOURCE_HORSES"/>
		<Row RequirementId="GH_NEKO_LAND_INCENSE" Name="ResourceType" Value="RESOURCE_INCENSE"/>
		<Row RequirementId="GH_NEKO_LAND_IRON" Name="ResourceType" Value="RESOURCE_IRON"/>
		<Row RequirementId="GH_NEKO_LAND_IVORY" Name="ResourceType" Value="RESOURCE_IVORY"/>
		<Row RequirementId="GH_NEKO_LAND_JADE" Name="ResourceType" Value="RESOURCE_JADE"/>
		<Row RequirementId="GH_NEKO_LAND_JEANS" Name="ResourceType" Value="RESOURCE_JEANS"/>
		<Row RequirementId="GH_NEKO_LAND_MAIZE" Name="ResourceType" Value="RESOURCE_MAIZE"/>
		<Row RequirementId="GH_NEKO_LAND_MARBLE" Name="ResourceType" Value="RESOURCE_MARBLE"/>
		<Row RequirementId="GH_NEKO_LAND_MERCURY" Name="ResourceType" Value="RESOURCE_MERCURY"/>
		<Row RequirementId="GH_NEKO_LAND_NITER" Name="ResourceType" Value="RESOURCE_NITER"/>
		<Row RequirementId="GH_NEKO_LAND_OLIVES" Name="ResourceType" Value="RESOURCE_OLIVES"/>
		<Row RequirementId="GH_NEKO_LAND_PERFUME" Name="ResourceType" Value="RESOURCE_PERFUME"/>
		<Row RequirementId="GH_NEKO_LAND_RICE" Name="ResourceType" Value="RESOURCE_RICE"/>
		<Row RequirementId="GH_NEKO_LAND_SALT" Name="ResourceType" Value="RESOURCE_SALT"/>
		<Row RequirementId="GH_NEKO_LAND_SHEEP" Name="ResourceType" Value="RESOURCE_SHEEP"/>
		<Row RequirementId="GH_NEKO_LAND_SILK" Name="ResourceType" Value="RESOURCE_SILK"/>
		<Row RequirementId="GH_NEKO_LAND_SILVER" Name="ResourceType" Value="RESOURCE_SILVER"/>
		<Row RequirementId="GH_NEKO_LAND_SPICES" Name="ResourceType" Value="RESOURCE_SPICES"/>
		<Row RequirementId="GH_NEKO_LAND_STONE" Name="ResourceType" Value="RESOURCE_STONE"/>
		<Row RequirementId="GH_NEKO_LAND_SUGAR" Name="ResourceType" Value="RESOURCE_SUGAR"/>
		<Row RequirementId="GH_NEKO_LAND_TEA" Name="ResourceType" Value="RESOURCE_TEA"/>
		<Row RequirementId="GH_NEKO_LAND_TOBACCO" Name="ResourceType" Value="RESOURCE_TOBACCO"/>
		<Row RequirementId="GH_NEKO_LAND_TOYS" Name="ResourceType" Value="RESOURCE_TOYS"/>
		<Row RequirementId="GH_NEKO_LAND_TRUFFLES" Name="ResourceType" Value="RESOURCE_TRUFFLES"/>
		<Row RequirementId="GH_NEKO_LAND_URANIUM" Name="ResourceType" Value="RESOURCE_URANIUM"/>
		<Row RequirementId="GH_NEKO_LAND_WHEAT" Name="ResourceType" Value="RESOURCE_WHEAT"/>
		<Row RequirementId="GH_NEKO_LAND_WINE" Name="ResourceType" Value="RESOURCE_WINE"/>
		<Row RequirementId="GH_NEKO_SEA_FISH_N" Name="ResourceType" Value="RESOURCE_FISH"/>
		<Row RequirementId="GH_NEKO_SEA_CRABS_N" Name="ResourceType" Value="RESOURCE_CRABS"/>
		<Row RequirementId="GH_NEKO_SEA_WHALES_N" Name="ResourceType" Value="RESOURCE_WHALES"/>
		<Row RequirementId="GH_NEKO_SEA_PEARLS_N" Name="ResourceType" Value="RESOURCE_PEARLS"/>
		<Row RequirementId="GH_NEKO_SEA_TURTLES_N" Name="ResourceType" Value="RESOURCE_TURTLES"/>
		<Row RequirementId="GH_NEKO_SEA_AMBER_N" Name="ResourceType" Value="RESOURCE_AMBER"/>
		<Row RequirementId="GH_NEKO_SEA_SHIPWRECK_N" Name="ResourceType" Value="RESOURCE_SHIPWRECK"/>
		<Row RequirementId="GH_NEKO_REQ_HAS_SEA" Name="RequirementSetId" Value="NEKO_SEA_SIGNALS"/>
		<Row RequirementId="GH_NEKO_REQ_HAS_LAND" Name="RequirementSetId" Value="NEKO_LAND_SIGNALS"/>
		<Row RequirementId="GH_NEKO_REQ_NO_SEA" Name="RequirementSetId" Value="NEKO_SEA_NONE_SIGNALS"/>
	</RequirementArguments>
</GameInfo>""")    

# 30b. 星徽·比利·奇德 领袖议程《小摩托的工业巡礼》数据实装
# 文本口径（用户定稿）：喜欢拥有最多工业区的文明；讨厌不关注工业区的文明。
# 实现说明：
#   * 游戏原生需求没有「某类区域数量最多」的判定，也没有按区域类型统计的
#     外交议程修正器；因此数据层只负责把议程、历史议程和 AgendaTrait 接入
#     领袖，使文明百科与议程归属正确。
#   * 实际好感由 Scripts/GentleHouse_StarBillyAgenda.lua 每回合同步：仅比较
#     星徽本人与其已相遇的主要文明；把 INDUSTRIAL_ZONE 及其替代区域（汉萨、
#     奥皮杜姆）都计为工业区。至少有一方已有工业区时，并列最多 +6，完全没有
#     工业区 -6；若所有人都还没有工业区则暂不评判。数值通过引擎
#     AiDiplomacy:AdjustBaseDiplomacy 叠加，脚本记录已叠加值并只追加差额。
w(os.path.join(PROJ, "Data", "GentleHouse_StarBillyAgenda.xml"), """<?xml version="1.0" encoding="utf-8"?>
<GameInfo>
	<Types>
		<Row Type="TRAIT_AGENDA_STARBILLY_INDUSTRIAL_TOUR" Kind="KIND_TRAIT"/>
	</Types>
	<Traits>
		<Row TraitType="TRAIT_AGENDA_STARBILLY_INDUSTRIAL_TOUR"/>
	</Traits>
	<Agendas>
		<Row AgendaType="AGENDA_STARBILLY_INDUSTRIAL_TOUR" Name="LOC_AGENDA_STARBILLY_NAME" Description="LOC_AGENDA_STARBILLY_DESCRIPTION"/>
	</Agendas>
	<HistoricalAgendas>
		<Row LeaderType="LEADER_STARBILLY" AgendaType="AGENDA_STARBILLY_INDUSTRIAL_TOUR"/>
	</HistoricalAgendas>
	<AgendaTraits>
		<Row AgendaType="AGENDA_STARBILLY_INDUSTRIAL_TOUR" TraitType="TRAIT_AGENDA_STARBILLY_INDUSTRIAL_TOUR"/>
	</AgendaTraits>
</GameInfo>""")

# 31. 猫宫·又奈 领袖能力《刃爪强袭》-《猎鸟技巧》纯数据实装（其余子能力不动）
# 文本口径：所有单位无视控制区，城市无法被围攻。
# 官方口径核实（DebugGameplay.sqlite）：
#   * 无视控制区：官方 ABILITY_IGNORE_ZOC → IGNOREZOC_IGNORE_ZOC → MODIFIER_PLAYER_UNIT_ADJUST_IGNORE_ZOC
#     (COLLECTION_OWNER / EFFECT_ADJUST_UNIT_IGNORE_ZOC, Ignore=1)。COLLECTION_OWNER 面向玩家级
#     时按「单个单位 owner」处理，用于首领 trait 不够稳；同 effect 的 PLAYER_UNITS 变体参照官方
#     MODIFIER_PLAYER_UNITS_ADJUST_IGNORE_RIVERS（COLLECTION_PLAYER_UNITS / EFFECT_ADJUST_UNIT_*），
#     自建 GH_MODIFIER_PLAYER_UNITS_ADJUST_IGNORE_ZOC（COLLECTION_PLAYER_UNITS / EFFECT_ADJUST_UNIT_IGNORE_ZOC）
#     后由 TraitModifiers 挂给 TRAIT_LEADER_NEKO → 该玩家全部单位。
#   * 城市无法被围攻：官方总督「防御后勤」（GOVERNOR_PROMOTION_DEFENSE_LOGISTICS）用
#     DEFENSE_LOGISTICS_SIEGE_PROTECTION → MODIFIER_CITY_ADJUST_SIEGE_PROTECTION
#     (COLLECTION_OWNER / EFFECT_ADJUST_CITY_SIEGE_PROTECTION, Protected=1)，语义 "City cannot be put under siege"。
#     该 COLLECTION_OWNER 面向总督所在城市；参照《狡兔智慧》先例（同 effect 自建 COLLECTION_PLAYER_CITIES 版）
#     自建 GH_MODIFIER_PLAYER_CITIES_ADJUST_SIEGE_PROTECTION，挂 TraitModifiers → 该玩家全部城市。
w(os.path.join(PROJ, "Data", "GentleHouse_NekoBirdHunting.xml"), """<?xml version="1.0" encoding="utf-8"?>
<GameInfo>
	<Types>
		<Row Type="GH_MODIFIER_PLAYER_UNITS_ADJUST_IGNORE_ZOC" Kind="KIND_MODIFIER"/>
		<Row Type="GH_MODIFIER_PLAYER_CITIES_ADJUST_SIEGE_PROTECTION" Kind="KIND_MODIFIER"/>
	</Types>
	<DynamicModifiers>
		<Row ModifierType="GH_MODIFIER_PLAYER_UNITS_ADJUST_IGNORE_ZOC" CollectionType="COLLECTION_PLAYER_UNITS" EffectType="EFFECT_ADJUST_UNIT_IGNORE_ZOC"/>
		<Row ModifierType="GH_MODIFIER_PLAYER_CITIES_ADJUST_SIEGE_PROTECTION" CollectionType="COLLECTION_PLAYER_CITIES" EffectType="EFFECT_ADJUST_CITY_SIEGE_PROTECTION"/>
	</DynamicModifiers>
	<Modifiers>
		<Row ModifierId="GH_NEKO_BIRD_HUNTING_IGNORE_ZOC" ModifierType="GH_MODIFIER_PLAYER_UNITS_ADJUST_IGNORE_ZOC"/>
		<Row ModifierId="GH_NEKO_BIRD_HUNTING_NO_SIEGE" ModifierType="GH_MODIFIER_PLAYER_CITIES_ADJUST_SIEGE_PROTECTION"/>
	</Modifiers>
	<ModifierArguments>
		<Row ModifierId="GH_NEKO_BIRD_HUNTING_IGNORE_ZOC" Name="Ignore" Value="1"/>
		<Row ModifierId="GH_NEKO_BIRD_HUNTING_NO_SIEGE" Name="Protected" Value="1"/>
	</ModifierArguments>
	<TraitModifiers>
		<Row TraitType="TRAIT_LEADER_NEKO" ModifierId="GH_NEKO_BIRD_HUNTING_IGNORE_ZOC"/>
		<Row TraitType="TRAIT_LEADER_NEKO" ModifierId="GH_NEKO_BIRD_HUNTING_NO_SIEGE"/>
	</TraitModifiers>
</GameInfo>""")

# 32. 猫宫·又奈 领袖能力《刃爪强袭》-《猫鼠游戏》纯数据实装（其余子能力不动）
# 文本口径：单位战斗时，若自身攻击力高于敌人，则额外 +5 战斗力。
# 前两版失败原因：把 MODIFIER_UNIT_ADJUST_COMBAT_STRENGTH（COLLECTION_UNIT_COMBAT）直接挂 TraitModifiers
#   不会在战斗中被评估（官方唯一的 TraitModifiers 先例 TRAIT_BONUS_AGAINST_BARBS 是废弃数据，
#   没有挂在任何文明上；且第一版 Inverse 取反也不生效）。
# 正确链路（官方北条时宗 TRAIT_LEADER_DIVINE_WIND 同款）：
#   TraitModifiers(TRAIT_LEADER_NEKO) -> MODIFIER_PLAYER_UNITS_GRANT_ABILITY(COLLECTION_PLAYER_UNITS)
#   -> UnitAbilities(ABILITY_GH_NEKO_CAT_AND_MOUSE) + TypeTags(全部 CLASS_* 标签，授予所有单位)
#   -> UnitAbilityModifiers -> MODIFIER_UNIT_ADJUST_COMBAT_STRENGTH。
# 判定：原生没有「我方战力高于对手」需求类型，REQUIREMENT_OPPONENT_IS_STRONGER 的 Inverse 实测不生效，
#   故采用「默认 +5、对手更强时 -5 抵消」的双 Modifier（只用官方正用的 REQUIREMENT_OPPONENT_IS_STRONGER）：
#     GH_NEKO_CAT_AND_MOUSE      : +5（无条件）
#     GH_NEKO_CAT_AND_MOUSE_BACK : -5（SubjectRequirementSetId=GH_REQSET_NEKO_OPPONENT_IS_STRONGER）
#   净效果：对手更强 -> +5-5=0；对手不更强（>= 对手，含平局近似）-> +5。
# 需求集自建，不引用高卢 DLC 的 COMBAT_AGAINST_STRONGER_UNIT_REQUIREMENTS，避免加载顺序依赖。
_NEKO_CAT_MOUSE_TAGS = "\n".join(
    '\t\t<Row Type="ABILITY_GH_NEKO_CAT_AND_MOUSE" Tag="%s"/>' % _t for _t in _GH_EROSIVE_CLASSES
)
w(os.path.join(PROJ, "Data", "GentleHouse_NekoCatAndMouse.xml"), """<?xml version="1.0" encoding="utf-8"?>
<GameInfo>
	<Types>
		<Row Type="ABILITY_GH_NEKO_CAT_AND_MOUSE" Kind="KIND_ABILITY"/>
	</Types>
	<TypeTags>
""" + _NEKO_CAT_MOUSE_TAGS + """
	</TypeTags>
	<UnitAbilities>
		<Row UnitAbilityType="ABILITY_GH_NEKO_CAT_AND_MOUSE" Inactive="1" ShowFloatTextWhenEarned="0" Permanent="0"/>
	</UnitAbilities>
	<Requirements>
		<Row RequirementId="GH_REQ_NEKO_OPPONENT_IS_STRONGER" RequirementType="REQUIREMENT_OPPONENT_IS_STRONGER"/>
	</Requirements>
	<RequirementSets>
		<Row RequirementSetId="GH_REQSET_NEKO_OPPONENT_IS_STRONGER" RequirementSetType="REQUIREMENTSET_TEST_ALL"/>
	</RequirementSets>
	<RequirementSetRequirements>
		<Row RequirementSetId="GH_REQSET_NEKO_OPPONENT_IS_STRONGER" RequirementId="GH_REQ_NEKO_OPPONENT_IS_STRONGER"/>
	</RequirementSetRequirements>
	<Modifiers>
		<Row ModifierId="GH_NEKO_CAT_AND_MOUSE_GRANT" ModifierType="MODIFIER_PLAYER_UNITS_GRANT_ABILITY"/>
		<Row ModifierId="GH_NEKO_CAT_AND_MOUSE" ModifierType="MODIFIER_UNIT_ADJUST_COMBAT_STRENGTH"/>
		<Row ModifierId="GH_NEKO_CAT_AND_MOUSE_BACK" ModifierType="MODIFIER_UNIT_ADJUST_COMBAT_STRENGTH" SubjectRequirementSetId="GH_REQSET_NEKO_OPPONENT_IS_STRONGER"/>
	</Modifiers>
	<ModifierArguments>
		<Row ModifierId="GH_NEKO_CAT_AND_MOUSE_GRANT" Name="AbilityType" Value="ABILITY_GH_NEKO_CAT_AND_MOUSE"/>
		<Row ModifierId="GH_NEKO_CAT_AND_MOUSE" Name="Amount" Value="5"/>
		<Row ModifierId="GH_NEKO_CAT_AND_MOUSE_BACK" Name="Amount" Value="-5"/>
	</ModifierArguments>
	<ModifierStrings>
		<Row ModifierId="GH_NEKO_CAT_AND_MOUSE" Context="Preview" Text="LOC_MOD_GH_NEKO_CAT_AND_MOUSE_PREVIEW"/>
		<Row ModifierId="GH_NEKO_CAT_AND_MOUSE_BACK" Context="Preview" Text="LOC_MOD_GH_NEKO_CAT_AND_MOUSE_BACK_PREVIEW"/>
	</ModifierStrings>
	<UnitAbilityModifiers>
		<Row UnitAbilityType="ABILITY_GH_NEKO_CAT_AND_MOUSE" ModifierId="GH_NEKO_CAT_AND_MOUSE"/>
		<Row UnitAbilityType="ABILITY_GH_NEKO_CAT_AND_MOUSE" ModifierId="GH_NEKO_CAT_AND_MOUSE_BACK"/>
	</UnitAbilityModifiers>
	<TraitModifiers>
		<Row TraitType="TRAIT_LEADER_NEKO" ModifierId="GH_NEKO_CAT_AND_MOUSE_GRANT"/>
	</TraitModifiers>
</GameInfo>""")

# 33. 猫宫·又奈 领袖能力《刃爪强袭》-《好奇的左尾》（其余子能力不动）
# 文本口径：鱼资源被改良后，额外 +2 食物、+2 宜居度、+1 文化值。
# 官方口径核实（DebugGameplay.sqlite）：
#   * 地块产量：MODIFIER_PLAYER_ADJUST_PLOT_YIELD（COLLECTION_PLAYER_PLOT_YIELDS / EFFECT_ADJUST_PLOT_YIELD，
#     参数 Amount + YieldType，与俄罗斯「冻土 +1 信仰」TRAIT_INCREASED_TUNDRA_FAITH 同款；挂 TraitModifiers
#     对本国地块生效）。需求集自建 GH_REQSET_NEKO_FISHED = 「地块有渔业小船（REQUIREMENT_PLOT_IMPROVEMENT_TYPE_MATCHES,
#     ImprovementType=IMPROVEMENT_FISHING_BOATS）」+「地块资源为鱼（REQUIREMENT_PLOT_RESOURCE_TYPE_MATCHES,
#     ResourceType=RESOURCE_FISH）」，TEST_ALL。
#   * 宜居度：MODIFIER_PLAYER_CITIES_ADJUST_TRAIT_AMENITY（COLLECTION_PLAYER_CITIES / EFFECT_ADJUST_TRAIT_AMENITY，
#     参数 Amount，与奥斯曼「被征服城市 +1 宜居度」TRAIT_CAPTURED_AMENITY 同款；挂 TraitModifiers 对本玩家所有城市）。
#     需求集 GH_REQSET_NEKO_FISH_CITY = REQUIREMENT_CITY_HAS_RESOURCE_TYPE_IMPROVED（ResourceType=RESOURCE_FISH，
#     与城邦「城市有某资源改良给城市产出」同款需求）→ 「本城有鱼改良」。
#   * 说明：产量加在「被改良的鱼地块」上（食物/文化），宜居度加在「拥有鱼改良的城市」上（每城一次）。
#   * 新增「水域单元格每过一个时代 +2食物 +1生产力 +1科技 +1文化」：
#     - 玩家级 MODIFIER_PLAYER_ADJUST_PLOT_YIELD；需求集 GH_REQSET_NEKO_WATER_ERA_PLOT =
#       REQUIREMENT_PLOT_TERRAIN_CLASS_MATCHES(TerrainClass=TERRAIN_CLASS_WATER)，
#       覆盖浅海/湖泊/海洋，对领土内全部水域格生效（不要求工作，不受人口限制）。
#     - 第 1..12 层全部由 Lua 在进入时代/回合开始/读档时按 pPlayer:GetEra()+1 的层数
#       逐层 Attach；首次同步（开局第一个回合开始或读档）会挂上层 1，因此从开局即生效，
#       旧存档也会自动补齐。属性 GH_NekoCuriousLeftWaterEra_<playerID> 记录已挂层数，避免重复。
#     - 每层固定 +2食物、+1生产力、+1科技、+1文化。
NEKO_WATER_ERA_MAX = 12
_neko_water_era_type_rows = []
_neko_water_era_modifier_rows = []
_neko_water_era_argument_rows = []
for _neko_era in range(1, NEKO_WATER_ERA_MAX + 1):
    for _neko_yield, _neko_amount in (("FOOD", 2), ("PRODUCTION", 1), ("SCIENCE", 1), ("CULTURE", 1)):
        _neko_id = f"GH_NEKO_CURIOUS_LEFT_WATER_T{_neko_era}_{_neko_yield}"
        _neko_water_era_type_rows.append(f'\t\t<Row Type="{_neko_id}" Kind="KIND_MODIFIER"/>')
        _neko_water_era_modifier_rows.append(
            f'\t\t<Row ModifierId="{_neko_id}" ModifierType="MODIFIER_PLAYER_ADJUST_PLOT_YIELD" '
            f'SubjectRequirementSetId="GH_REQSET_NEKO_WATER_ERA_PLOT"/>')
        _neko_water_era_argument_rows.append(
            f'\t\t<Row ModifierId="{_neko_id}" Name="Amount" Value="{_neko_amount}"/>')
        _neko_water_era_argument_rows.append(
            f'\t\t<Row ModifierId="{_neko_id}" Name="YieldType" Value="YIELD_{_neko_yield}"/>')
NEKO_WATER_ERA_TYPE_ROWS = "\n".join(_neko_water_era_type_rows)
NEKO_WATER_ERA_MODIFIER_ROWS = "\n".join(_neko_water_era_modifier_rows)
NEKO_WATER_ERA_ARGUMENT_ROWS = "\n".join(_neko_water_era_argument_rows)
w(os.path.join(PROJ, "Data", "GentleHouse_NekoCuriousLeftTail.xml"), f"""<?xml version="1.0" encoding="utf-8"?>
<GameInfo>
	<Types>
{NEKO_WATER_ERA_TYPE_ROWS}
	</Types>
	<Modifiers>
		<Row ModifierId="GH_NEKO_CURIOUS_LEFT_FOOD" ModifierType="MODIFIER_PLAYER_ADJUST_PLOT_YIELD" SubjectRequirementSetId="GH_REQSET_NEKO_FISHED"/>
		<Row ModifierId="GH_NEKO_CURIOUS_LEFT_CULTURE" ModifierType="MODIFIER_PLAYER_ADJUST_PLOT_YIELD" SubjectRequirementSetId="GH_REQSET_NEKO_FISHED"/>
		<Row ModifierId="GH_NEKO_CURIOUS_LEFT_AMENITY" ModifierType="MODIFIER_PLAYER_CITIES_ADJUST_TRAIT_AMENITY" SubjectRequirementSetId="GH_REQSET_NEKO_FISH_CITY"/>
		<Row ModifierId="GH_NEKO_WATER_ADJ_CAMPUS" ModifierType="MODIFIER_PLAYER_CITIES_TERRAIN_ADJACENCY"/>
		<Row ModifierId="GH_NEKO_WATER_ADJ_HOLY_SITE" ModifierType="MODIFIER_PLAYER_CITIES_TERRAIN_ADJACENCY"/>
		<Row ModifierId="GH_NEKO_WATER_ADJ_INDUSTRIAL_ZONE" ModifierType="MODIFIER_PLAYER_CITIES_TERRAIN_ADJACENCY"/>
		<Row ModifierId="GH_NEKO_WATER_ADJ_THEATER" ModifierType="MODIFIER_PLAYER_CITIES_TERRAIN_ADJACENCY"/>
{NEKO_WATER_ERA_MODIFIER_ROWS}
	</Modifiers>
	<ModifierArguments>
		<Row ModifierId="GH_NEKO_CURIOUS_LEFT_FOOD" Name="Amount" Value="2"/>
		<Row ModifierId="GH_NEKO_CURIOUS_LEFT_FOOD" Name="YieldType" Value="YIELD_FOOD"/>
		<Row ModifierId="GH_NEKO_CURIOUS_LEFT_CULTURE" Name="Amount" Value="1"/>
		<Row ModifierId="GH_NEKO_CURIOUS_LEFT_CULTURE" Name="YieldType" Value="YIELD_CULTURE"/>
		<Row ModifierId="GH_NEKO_CURIOUS_LEFT_AMENITY" Name="Amount" Value="2"/>
		<Row ModifierId="GH_NEKO_WATER_ADJ_CAMPUS" Name="Amount" Value="1"/>
		<Row ModifierId="GH_NEKO_WATER_ADJ_CAMPUS" Name="Description" Value="LOC_MOD_GH_NEKO_WATER_ADJ_SCIENCE"/>
		<Row ModifierId="GH_NEKO_WATER_ADJ_CAMPUS" Name="DistrictType" Value="DISTRICT_CAMPUS"/>
		<Row ModifierId="GH_NEKO_WATER_ADJ_CAMPUS" Name="TerrainType" Value="TERRAIN_COAST"/>
		<Row ModifierId="GH_NEKO_WATER_ADJ_CAMPUS" Name="TilesRequired" Value="2"/>
		<Row ModifierId="GH_NEKO_WATER_ADJ_CAMPUS" Name="YieldType" Value="YIELD_SCIENCE"/>
		<Row ModifierId="GH_NEKO_WATER_ADJ_HOLY_SITE" Name="Amount" Value="1"/>
		<Row ModifierId="GH_NEKO_WATER_ADJ_HOLY_SITE" Name="Description" Value="LOC_MOD_GH_NEKO_WATER_ADJ_FAITH"/>
		<Row ModifierId="GH_NEKO_WATER_ADJ_HOLY_SITE" Name="DistrictType" Value="DISTRICT_HOLY_SITE"/>
		<Row ModifierId="GH_NEKO_WATER_ADJ_HOLY_SITE" Name="TerrainType" Value="TERRAIN_COAST"/>
		<Row ModifierId="GH_NEKO_WATER_ADJ_HOLY_SITE" Name="TilesRequired" Value="2"/>
		<Row ModifierId="GH_NEKO_WATER_ADJ_HOLY_SITE" Name="YieldType" Value="YIELD_FAITH"/>
		<Row ModifierId="GH_NEKO_WATER_ADJ_INDUSTRIAL_ZONE" Name="Amount" Value="1"/>
		<Row ModifierId="GH_NEKO_WATER_ADJ_INDUSTRIAL_ZONE" Name="Description" Value="LOC_MOD_GH_NEKO_WATER_ADJ_PRODUCTION"/>
		<Row ModifierId="GH_NEKO_WATER_ADJ_INDUSTRIAL_ZONE" Name="DistrictType" Value="DISTRICT_INDUSTRIAL_ZONE"/>
		<Row ModifierId="GH_NEKO_WATER_ADJ_INDUSTRIAL_ZONE" Name="TerrainType" Value="TERRAIN_COAST"/>
		<Row ModifierId="GH_NEKO_WATER_ADJ_INDUSTRIAL_ZONE" Name="TilesRequired" Value="2"/>
		<Row ModifierId="GH_NEKO_WATER_ADJ_INDUSTRIAL_ZONE" Name="YieldType" Value="YIELD_PRODUCTION"/>
		<Row ModifierId="GH_NEKO_WATER_ADJ_THEATER" Name="Amount" Value="1"/>
		<Row ModifierId="GH_NEKO_WATER_ADJ_THEATER" Name="Description" Value="LOC_MOD_GH_NEKO_WATER_ADJ_CULTURE"/>
		<Row ModifierId="GH_NEKO_WATER_ADJ_THEATER" Name="DistrictType" Value="DISTRICT_THEATER"/>
		<Row ModifierId="GH_NEKO_WATER_ADJ_THEATER" Name="TerrainType" Value="TERRAIN_COAST"/>
		<Row ModifierId="GH_NEKO_WATER_ADJ_THEATER" Name="TilesRequired" Value="2"/>
		<Row ModifierId="GH_NEKO_WATER_ADJ_THEATER" Name="YieldType" Value="YIELD_CULTURE"/>
{NEKO_WATER_ERA_ARGUMENT_ROWS}
	</ModifierArguments>
	<Requirements>
		<Row RequirementId="GH_REQ_NEKO_PLOT_FISH" RequirementType="REQUIREMENT_PLOT_RESOURCE_TYPE_MATCHES"/>
		<Row RequirementId="GH_REQ_NEKO_PLOT_FISH_BOATS" RequirementType="REQUIREMENT_PLOT_IMPROVEMENT_TYPE_MATCHES"/>
		<Row RequirementId="GH_REQ_NEKO_CITY_FISH_IMPROVED" RequirementType="REQUIREMENT_CITY_HAS_RESOURCE_TYPE_IMPROVED"/>
		<Row RequirementId="GH_REQ_NEKO_WATER_ERA_PLOT" RequirementType="REQUIREMENT_PLOT_TERRAIN_CLASS_MATCHES"/>
	</Requirements>
	<RequirementArguments>
		<Row RequirementId="GH_REQ_NEKO_PLOT_FISH" Name="ResourceType" Value="RESOURCE_FISH"/>
		<Row RequirementId="GH_REQ_NEKO_PLOT_FISH_BOATS" Name="ImprovementType" Value="IMPROVEMENT_FISHING_BOATS"/>
		<Row RequirementId="GH_REQ_NEKO_CITY_FISH_IMPROVED" Name="ResourceType" Value="RESOURCE_FISH"/>
		<Row RequirementId="GH_REQ_NEKO_WATER_ERA_PLOT" Name="TerrainClass" Value="TERRAIN_CLASS_WATER"/>
	</RequirementArguments>
	<RequirementSets>
		<Row RequirementSetId="GH_REQSET_NEKO_FISHED" RequirementSetType="REQUIREMENTSET_TEST_ALL"/>
		<Row RequirementSetId="GH_REQSET_NEKO_FISH_CITY" RequirementSetType="REQUIREMENTSET_TEST_ALL"/>
		<Row RequirementSetId="GH_REQSET_NEKO_WATER_ERA_PLOT" RequirementSetType="REQUIREMENTSET_TEST_ALL"/>
	</RequirementSets>
	<RequirementSetRequirements>
		<Row RequirementSetId="GH_REQSET_NEKO_FISHED" RequirementId="GH_REQ_NEKO_PLOT_FISH"/>
		<Row RequirementSetId="GH_REQSET_NEKO_FISHED" RequirementId="GH_REQ_NEKO_PLOT_FISH_BOATS"/>
		<Row RequirementSetId="GH_REQSET_NEKO_FISH_CITY" RequirementId="GH_REQ_NEKO_CITY_FISH_IMPROVED"/>
		<Row RequirementSetId="GH_REQSET_NEKO_WATER_ERA_PLOT" RequirementId="GH_REQ_NEKO_WATER_ERA_PLOT"/>
	</RequirementSetRequirements>
	<TraitModifiers>
		<Row TraitType="TRAIT_LEADER_NEKO" ModifierId="GH_NEKO_CURIOUS_LEFT_FOOD"/>
		<Row TraitType="TRAIT_LEADER_NEKO" ModifierId="GH_NEKO_CURIOUS_LEFT_CULTURE"/>
		<Row TraitType="TRAIT_LEADER_NEKO" ModifierId="GH_NEKO_CURIOUS_LEFT_AMENITY"/>
		<Row TraitType="TRAIT_LEADER_NEKO" ModifierId="GH_NEKO_WATER_ADJ_CAMPUS"/>
		<Row TraitType="TRAIT_LEADER_NEKO" ModifierId="GH_NEKO_WATER_ADJ_HOLY_SITE"/>
		<Row TraitType="TRAIT_LEADER_NEKO" ModifierId="GH_NEKO_WATER_ADJ_INDUSTRIAL_ZONE"/>
		<Row TraitType="TRAIT_LEADER_NEKO" ModifierId="GH_NEKO_WATER_ADJ_THEATER"/>
	</TraitModifiers>
</GameInfo>""")

# 34. 猫宫·又奈 领袖能力《刃爪强袭》-《磨爪》（其余子能力不动）
# 文本口径：使用金币购买军事单位时获得 25% 折扣，军事单位获得的经验值 +25%。
# 官方口径核实（DebugGameplay.sqlite）：
#   * 购买折扣：MODIFIER_PLAYER_CITIES_ADJUST_UNITS_PURCHASE_COST（COLLECTION_PLAYER_CITIES /
#     EFFECT_ADJUST_ALL_UNITS_PURCHASE_COST，参数 Amount 为折扣百分比、UnitDomain）；
#     官方用法：政策 FLOWER_POWER_PURCHASE_INCREASE（Amount=-100, IncludeCivilian=1, UnitDomain=DOMAIN_ALL）
#     表示「购买价格 +100%（涨价）」，卡萨格城邦 MINOR_CIV_CARTHAGE_*（Amount=20, UnitDomain=DOMAIN_LAND）
#     表示「购买 -20% 折扣」。故 Amount=25、UnitDomain=DOMAIN_ALL 即全部军事单位 25% 折扣；
#     不写 IncludeCivilian（FLOWER_POWER 显式写 1 才含平民）→ 仅军事单位。挂 TraitModifiers(TRAIT_LEADER_NEKO)。
#   * 经验：MODIFIER_PLAYER_UNITS_ADJUST_UNIT_EXPERIENCE_MODIFIER（COLLECTION_PLAYER_UNITS /
#     EFFECT_ADJUST_UNIT_EXPERIENCE_MODIFIER，参数 Amount 为百分比；官方政策 ELITEFORCES_EXPERIENCE_BOOST=
#     Amount 100 即 +100%；官方 TraitModifiers 先例 TRAIT_LEADER_MAJOR_CIV → HIGH_DIFFICULTY_UNIT_XP_SCALING
#     (Amount 0)）。故 Amount=25、挂 TraitModifiers(TRAIT_LEADER_NEKO)。
w(os.path.join(PROJ, "Data", "GentleHouse_NekoClawSharpening.xml"), """<?xml version="1.0" encoding="utf-8"?>
<GameInfo>
	<Modifiers>
		<Row ModifierId="GH_NEKO_CLAW_SHARPENING_DISCOUNT" ModifierType="MODIFIER_PLAYER_CITIES_ADJUST_UNITS_PURCHASE_COST"/>
		<Row ModifierId="GH_NEKO_CLAW_SHARPENING_XP" ModifierType="MODIFIER_PLAYER_UNITS_ADJUST_UNIT_EXPERIENCE_MODIFIER"/>
	</Modifiers>
	<ModifierArguments>
		<Row ModifierId="GH_NEKO_CLAW_SHARPENING_DISCOUNT" Name="Amount" Value="25"/>
		<Row ModifierId="GH_NEKO_CLAW_SHARPENING_DISCOUNT" Name="UnitDomain" Value="DOMAIN_ALL"/>
		<Row ModifierId="GH_NEKO_CLAW_SHARPENING_XP" Name="Amount" Value="25"/>
	</ModifierArguments>
	<TraitModifiers>
		<Row TraitType="TRAIT_LEADER_NEKO" ModifierId="GH_NEKO_CLAW_SHARPENING_DISCOUNT"/>
		<Row TraitType="TRAIT_LEADER_NEKO" ModifierId="GH_NEKO_CLAW_SHARPENING_XP"/>
	</TraitModifiers>
</GameInfo>""")

# 34. 猫宫·又奈 领袖能力《刃爪强袭》-《磨爪》（其余子能力不动）
# 文本口径：使用金币购买军事单位时获得 25% 折扣，军事单位获得的经验值 +25%。
# 官方口径核实（DebugGameplay.sqlite）：
#   * 购买折扣：MODIFIER_PLAYER_CITIES_ADJUST_UNITS_PURCHASE_COST（COLLECTION_PLAYER_CITIES /
#     EFFECT_ADJUST_ALL_UNITS_PURCHASE_COST，参数 Amount 为折扣百分比、UnitDomain）；
#     官方用法：政策 FLOWER_POWER_PURCHASE_INCREASE（Amount=-100, IncludeCivilian=1, UnitDomain=DOMAIN_ALL）
#     表示「购买价格 +100%（涨价）」，卡萨格城邦 MINOR_CIV_CARTHAGE_*（Amount=20, UnitDomain=DOMAIN_LAND）
#     表示「购买 -20% 折扣」。故 Amount=25、UnitDomain=DOMAIN_ALL 即全部军事单位 25% 折扣；
#     不写 IncludeCivilian（FLOWER_POWER 显式写 1 才含平民）→ 仅军事单位。挂 TraitModifiers(TRAIT_LEADER_NEKO)。
#   * 经验：MODIFIER_PLAYER_UNITS_ADJUST_UNIT_EXPERIENCE_MODIFIER（COLLECTION_PLAYER_UNITS /
#     EFFECT_ADJUST_UNIT_EXPERIENCE_MODIFIER，参数 Amount 为百分比；官方政策 ELITEFORCES_EXPERIENCE_BOOST=
#     Amount 100 即 +100%；官方 TraitModifiers 先例 TRAIT_LEADER_MAJOR_CIV → HIGH_DIFFICULTY_UNIT_XP_SCALING
#     (Amount 0)）。故 Amount=25、挂 TraitModifiers(TRAIT_LEADER_NEKO)。
w(os.path.join(PROJ, "Data", "GentleHouse_NekoClawSharpening.xml"), """<?xml version="1.0" encoding="utf-8"?>
<GameInfo>
	<Modifiers>
		<Row ModifierId="GH_NEKO_CLAW_SHARPENING_DISCOUNT" ModifierType="MODIFIER_PLAYER_CITIES_ADJUST_UNITS_PURCHASE_COST"/>
		<Row ModifierId="GH_NEKO_CLAW_SHARPENING_XP" ModifierType="MODIFIER_PLAYER_UNITS_ADJUST_UNIT_EXPERIENCE_MODIFIER"/>
	</Modifiers>
	<ModifierArguments>
		<Row ModifierId="GH_NEKO_CLAW_SHARPENING_DISCOUNT" Name="Amount" Value="25"/>
		<Row ModifierId="GH_NEKO_CLAW_SHARPENING_DISCOUNT" Name="UnitDomain" Value="DOMAIN_ALL"/>
		<Row ModifierId="GH_NEKO_CLAW_SHARPENING_XP" Name="Amount" Value="25"/>
	</ModifierArguments>
	<TraitModifiers>
		<Row TraitType="TRAIT_LEADER_NEKO" ModifierId="GH_NEKO_CLAW_SHARPENING_DISCOUNT"/>
		<Row TraitType="TRAIT_LEADER_NEKO" ModifierId="GH_NEKO_CLAW_SHARPENING_XP"/>
	</TraitModifiers>
</GameInfo>""")

# 35. 猫宫·又奈 领袖能力《刃爪强袭》-《幸运的右尾》（2026-12-27 第三版口径）
# 文本口径：建造港口及其中的建筑时 +50% 生产力加成；拥有港口的城市所有水域单元格 +1 生产力，
#          所有区域 +1 食物 +2 生产力。
# 官方口径核实（DebugGameplay.sqlite）：
#   * 建造港口 +50% 生产力：MODIFIER_PLAYER_CITIES_ADJUST_DISTRICT_PRODUCTION
#     （COLLECTION_PLAYER_CITIES / EFFECT_ADJUST_DISTRICT_PRODUCTION，参数 Amount + DistrictType；
#     官方政策 VETERANCY_HARBOR_PRODUCTION Amount=30 DISTRICT_HARBOR、北条时宗 TRAIT_BOOST_ENCAMPMENT_PRODUCTION）。
#   * 港口内建筑 +50% 生产力：MODIFIER_PLAYER_CITIES_ADJUST_BUILDING_PRODUCTION
#     （COLLECTION_PLAYER_CITIES / EFFECT_ADJUST_BUILDING_PRODUCTION，参数 Amount + DistrictType；
#     官方政策 VETERANCY_HARBOR_BUILDINGS_PRODUCTION Amount=30 DISTRICT_HARBOR、
#     TraitModifiers 先例 TRAIT_ADJUST_INDUSTRIAL_ZONE_BUILDINGS_PRODUCTION）。
#   * 上一版的「购买港口 50% 金币折扣」已删除（因引擎无按 DistrictType 的购买折扣 effect，
#     之前只能打折全部区域）；同时删除其自建 DynamicModifier GH_MODIFIER_PLAYER_CITIES_ADJUST_ALL_DISTRICTS_PURCHASE_COST。
#   * 拥有港口的城市所有水域单元格 +1 生产力（上一版已测通过，保留）：
#     外层 MODIFIER_PLAYER_CITIES_ATTACH_MODIFIER（SubjectRequirementSetId=GH_REQSET_NEKO_CITY_HAS_HARBOR）
#     → 子 MODIFIER_CITY_PLOT_YIELDS_ADJUST_PLOT_YIELD（Amount=1 YIELD_PRODUCTION，需求=TERRAIN_COAST）。
#     文明6 里浅海与湖泊都是 TERRAIN_COAST，故 TERRAIN_COAST = 所有水域。
#   * 拥有港口的城市所有区域 +1 食物 +2 生产力（上一版已测通过，保留）：
#     MODIFIER_PLAYER_DISTRICTS_ADJUST_YIELD_CHANGE（Amount 1 YIELD_FOOD；Amount 2 YIELD_PRODUCTION），
#     SubjectRequirementSetId=GH_REQSET_NEKO_CITY_HAS_HARBOR（REQUIREMENT_CITY_HAS_DISTRICT DISTRICT_HARBOR）。
#   * 需求集自建（不引用 XP1 的 DISTRICT_IS_HARBOR 以免加载顺序依赖）。
#   * 新增「拥有港口的城市金币购买平民单位价格减半」：
#     MODIFIER_PLAYER_CITIES_ADJUST_UNIT_PURCHASE_COST（COLLECTION_PLAYER_CITIES /
#     EFFECT_ADJUST_UNIT_PURCHASE_COST，参数 UnitType + Amount；官方 Holy Order 用
#     UnitType=UNIT_MISSIONARY/APOSTLE、Amount=30；Flower Power 的摇滚乐队减免也用
#     UnitType=UNIT_ROCK_BAND、Amount=100）。Amount=50 即 -50%。
#     只对 UNIT_SETTLER / UNIT_BUILDER / UNIT_TRADER / UNIT_ARCHAEOLOGIST 四种单位类型生效；
#     宗教/文化平民单位与伟人招募不在此列表。SubjectRequirementSetId=GH_REQSET_NEKO_CITY_HAS_HARBOR
#     只要求城市已建成港口区域，与港口内建筑无关。由 Lua 在首次读档/回合开始挂到 Neko 玩家，
#     属性 GH_NekoLuckyRightPurchase_<playerID> 记录已挂，确保旧存档也能补上且不重复。
w(os.path.join(PROJ, "Data", "GentleHouse_NekoLuckyRightTail.xml"), """<?xml version="1.0" encoding="utf-8"?>
<GameInfo>
	<Types>
		<Row Type="GH_NEKO_LUCKY_RIGHT_PURCHASE_SETTLER" Kind="KIND_MODIFIER"/>
		<Row Type="GH_NEKO_LUCKY_RIGHT_PURCHASE_BUILDER" Kind="KIND_MODIFIER"/>
		<Row Type="GH_NEKO_LUCKY_RIGHT_PURCHASE_TRADER" Kind="KIND_MODIFIER"/>
		<Row Type="GH_NEKO_LUCKY_RIGHT_PURCHASE_ARCHAEOLOGIST" Kind="KIND_MODIFIER"/>
	</Types>
	<Modifiers>
		<Row ModifierId="GH_NEKO_LUCKY_RIGHT_HARBOR_BUILD" ModifierType="MODIFIER_PLAYER_CITIES_ADJUST_DISTRICT_PRODUCTION"/>
		<Row ModifierId="GH_NEKO_LUCKY_RIGHT_HARBOR_BUILDINGS" ModifierType="MODIFIER_PLAYER_CITIES_ADJUST_BUILDING_PRODUCTION"/>
		<Row ModifierId="GH_NEKO_LUCKY_RIGHT_HARBOR_ATTACH" ModifierType="MODIFIER_PLAYER_CITIES_ATTACH_MODIFIER" SubjectRequirementSetId="GH_REQSET_NEKO_CITY_HAS_HARBOR"/>
		<Row ModifierId="GH_NEKO_LUCKY_RIGHT_WATER_PROD" ModifierType="MODIFIER_CITY_PLOT_YIELDS_ADJUST_PLOT_YIELD" SubjectRequirementSetId="GH_REQSET_NEKO_PLOT_WATER"/>
		<Row ModifierId="GH_NEKO_LUCKY_RIGHT_DISTRICT_FOOD" ModifierType="MODIFIER_PLAYER_DISTRICTS_ADJUST_YIELD_CHANGE" SubjectRequirementSetId="GH_REQSET_NEKO_CITY_HAS_HARBOR"/>
		<Row ModifierId="GH_NEKO_LUCKY_RIGHT_DISTRICT_PROD" ModifierType="MODIFIER_PLAYER_DISTRICTS_ADJUST_YIELD_CHANGE" SubjectRequirementSetId="GH_REQSET_NEKO_CITY_HAS_HARBOR"/>
		<Row ModifierId="GH_NEKO_LUCKY_RIGHT_PURCHASE_SETTLER" ModifierType="MODIFIER_PLAYER_CITIES_ADJUST_UNIT_PURCHASE_COST" SubjectRequirementSetId="GH_REQSET_NEKO_CITY_HAS_HARBOR" SubjectStackLimit="1"/>
		<Row ModifierId="GH_NEKO_LUCKY_RIGHT_PURCHASE_BUILDER" ModifierType="MODIFIER_PLAYER_CITIES_ADJUST_UNIT_PURCHASE_COST" SubjectRequirementSetId="GH_REQSET_NEKO_CITY_HAS_HARBOR" SubjectStackLimit="1"/>
		<Row ModifierId="GH_NEKO_LUCKY_RIGHT_PURCHASE_TRADER" ModifierType="MODIFIER_PLAYER_CITIES_ADJUST_UNIT_PURCHASE_COST" SubjectRequirementSetId="GH_REQSET_NEKO_CITY_HAS_HARBOR" SubjectStackLimit="1"/>
		<Row ModifierId="GH_NEKO_LUCKY_RIGHT_PURCHASE_ARCHAEOLOGIST" ModifierType="MODIFIER_PLAYER_CITIES_ADJUST_UNIT_PURCHASE_COST" SubjectRequirementSetId="GH_REQSET_NEKO_CITY_HAS_HARBOR" SubjectStackLimit="1"/>
	</Modifiers>
	<ModifierArguments>
		<Row ModifierId="GH_NEKO_LUCKY_RIGHT_HARBOR_BUILD" Name="Amount" Value="50"/>
		<Row ModifierId="GH_NEKO_LUCKY_RIGHT_HARBOR_BUILD" Name="DistrictType" Value="DISTRICT_HARBOR"/>
		<Row ModifierId="GH_NEKO_LUCKY_RIGHT_HARBOR_BUILDINGS" Name="Amount" Value="50"/>
		<Row ModifierId="GH_NEKO_LUCKY_RIGHT_HARBOR_BUILDINGS" Name="DistrictType" Value="DISTRICT_HARBOR"/>
		<Row ModifierId="GH_NEKO_LUCKY_RIGHT_HARBOR_ATTACH" Name="ModifierId" Value="GH_NEKO_LUCKY_RIGHT_WATER_PROD"/>
		<Row ModifierId="GH_NEKO_LUCKY_RIGHT_WATER_PROD" Name="Amount" Value="1"/>
		<Row ModifierId="GH_NEKO_LUCKY_RIGHT_WATER_PROD" Name="YieldType" Value="YIELD_PRODUCTION"/>
		<Row ModifierId="GH_NEKO_LUCKY_RIGHT_DISTRICT_FOOD" Name="Amount" Value="1"/>
		<Row ModifierId="GH_NEKO_LUCKY_RIGHT_DISTRICT_FOOD" Name="YieldType" Value="YIELD_FOOD"/>
		<Row ModifierId="GH_NEKO_LUCKY_RIGHT_DISTRICT_PROD" Name="Amount" Value="2"/>
		<Row ModifierId="GH_NEKO_LUCKY_RIGHT_DISTRICT_PROD" Name="YieldType" Value="YIELD_PRODUCTION"/>
		<Row ModifierId="GH_NEKO_LUCKY_RIGHT_PURCHASE_SETTLER" Name="UnitType" Value="UNIT_SETTLER"/>
		<Row ModifierId="GH_NEKO_LUCKY_RIGHT_PURCHASE_SETTLER" Name="Amount" Value="50"/>
		<Row ModifierId="GH_NEKO_LUCKY_RIGHT_PURCHASE_BUILDER" Name="UnitType" Value="UNIT_BUILDER"/>
		<Row ModifierId="GH_NEKO_LUCKY_RIGHT_PURCHASE_BUILDER" Name="Amount" Value="50"/>
		<Row ModifierId="GH_NEKO_LUCKY_RIGHT_PURCHASE_TRADER" Name="UnitType" Value="UNIT_TRADER"/>
		<Row ModifierId="GH_NEKO_LUCKY_RIGHT_PURCHASE_TRADER" Name="Amount" Value="50"/>
		<Row ModifierId="GH_NEKO_LUCKY_RIGHT_PURCHASE_ARCHAEOLOGIST" Name="UnitType" Value="UNIT_ARCHAEOLOGIST"/>
		<Row ModifierId="GH_NEKO_LUCKY_RIGHT_PURCHASE_ARCHAEOLOGIST" Name="Amount" Value="50"/>
	</ModifierArguments>
	<Requirements>
		<Row RequirementId="GH_REQ_NEKO_CITY_HAS_HARBOR" RequirementType="REQUIREMENT_CITY_HAS_DISTRICT"/>
		<Row RequirementId="GH_REQ_NEKO_PLOT_WATER" RequirementType="REQUIREMENT_PLOT_TERRAIN_TYPE_MATCHES"/>
	</Requirements>
	<RequirementArguments>
		<Row RequirementId="GH_REQ_NEKO_CITY_HAS_HARBOR" Name="DistrictType" Value="DISTRICT_HARBOR"/>
		<Row RequirementId="GH_REQ_NEKO_PLOT_WATER" Name="TerrainType" Value="TERRAIN_COAST"/>
	</RequirementArguments>
	<RequirementSets>
		<Row RequirementSetId="GH_REQSET_NEKO_CITY_HAS_HARBOR" RequirementSetType="REQUIREMENTSET_TEST_ALL"/>
		<Row RequirementSetId="GH_REQSET_NEKO_PLOT_WATER" RequirementSetType="REQUIREMENTSET_TEST_ALL"/>
	</RequirementSets>
	<RequirementSetRequirements>
		<Row RequirementSetId="GH_REQSET_NEKO_CITY_HAS_HARBOR" RequirementId="GH_REQ_NEKO_CITY_HAS_HARBOR"/>
		<Row RequirementSetId="GH_REQSET_NEKO_PLOT_WATER" RequirementId="GH_REQ_NEKO_PLOT_WATER"/>
	</RequirementSetRequirements>
	<TraitModifiers>
		<Row TraitType="TRAIT_LEADER_NEKO" ModifierId="GH_NEKO_LUCKY_RIGHT_HARBOR_BUILD"/>
		<Row TraitType="TRAIT_LEADER_NEKO" ModifierId="GH_NEKO_LUCKY_RIGHT_HARBOR_BUILDINGS"/>
		<Row TraitType="TRAIT_LEADER_NEKO" ModifierId="GH_NEKO_LUCKY_RIGHT_HARBOR_ATTACH"/>
		<Row TraitType="TRAIT_LEADER_NEKO" ModifierId="GH_NEKO_LUCKY_RIGHT_DISTRICT_FOOD"/>
		<Row TraitType="TRAIT_LEADER_NEKO" ModifierId="GH_NEKO_LUCKY_RIGHT_DISTRICT_PROD"/>
	</TraitModifiers>
</GameInfo>""")

# ===========================================================================
# 30b-2. 猫又《捕食者血统》港口劳动力能力：隐藏能力链
#   * 标准 Lua 只能读取 Unit:GetBuildCharges()，没有扣减/设置接口。这里定义 20 个
#     单位隐藏能力，每个挂一条 MODIFIER_UNIT_ADJUST_BUILDER_CHARGES（Amount=-1，
#     COLLECTION_OWNER）。Lua 每次通过 GetAbility():ChangeAbilityCount(..., 1)
#     启用下一个未使用的隐藏能力，并立即回读 GetBuildCharges() 确认恰好 -1。
#   * 已启用的能力随单位存档，等于记录已消耗的劳动力；港口检查、5% 生产推进、
#     溢出截断和清零移动力都在 GentleHouse_Gameplay.lua 的对应桥接函数中。
# ===========================================================================
_gh_np_count = 20
_gh_np_types = "\n".join(
    f'\t\t<Row Type="ABILITY_GH_NEKO_PREDATOR_CHARGE_{i:02d}" Kind="KIND_ABILITY"/>'
    for i in range(1, _gh_np_count + 1)
)
_gh_np_tags = "\n".join(
    f'\t\t<Row Type="ABILITY_GH_NEKO_PREDATOR_CHARGE_{i:02d}" Tag="CLASS_BUILDER"/>'
    for i in range(1, _gh_np_count + 1)
)
_gh_np_abilities = "\n".join(
    f'\t\t<Row UnitAbilityType="ABILITY_GH_NEKO_PREDATOR_CHARGE_{i:02d}" Inactive="1" ShowFloatTextWhenEarned="0" Permanent="0"/>'
    for i in range(1, _gh_np_count + 1)
)
_gh_np_modifiers = "\n".join(
    f'\t\t<Row ModifierId="GH_NEKO_PREDATOR_CHARGE_MOD_{i:02d}" ModifierType="MODIFIER_UNIT_ADJUST_BUILDER_CHARGES"/>'
    for i in range(1, _gh_np_count + 1)
)
_gh_np_modifier_args = "\n".join(
    f'\t\t<Row ModifierId="GH_NEKO_PREDATOR_CHARGE_MOD_{i:02d}" Name="Amount" Value="-1"/>'
    for i in range(1, _gh_np_count + 1)
)
_gh_np_ability_modifiers = "\n".join(
    f'\t\t<Row UnitAbilityType="ABILITY_GH_NEKO_PREDATOR_CHARGE_{i:02d}" ModifierId="GH_NEKO_PREDATOR_CHARGE_MOD_{i:02d}"/>'
    for i in range(1, _gh_np_count + 1)
)
w(os.path.join(PROJ, "Data", "GentleHouse_NekoPredator.xml"), f"""<?xml version="1.0" encoding="utf-8"?>
<GameInfo>
\t<Types>
{_gh_np_types}
\t</Types>
\t<TypeTags>
{_gh_np_tags}
\t</TypeTags>
\t<UnitAbilities>
{_gh_np_abilities}
\t</UnitAbilities>
\t<Modifiers>
{_gh_np_modifiers}
\t</Modifiers>
\t<ModifierArguments>
{_gh_np_modifier_args}
\t</ModifierArguments>
\t<UnitAbilityModifiers>
{_gh_np_ability_modifiers}
\t</UnitAbilityModifiers>
</GameInfo>
""")

# ===========================================================================
# 30c. 星徽·比利·奇德 领袖议程《小摩托的工业巡礼》脚本实装
#   * 只比较星徽本人与其已相遇、非同队的主要文明。
#   * 工业区 = DISTRICT_INDUSTRIAL_ZONE 及其替代区域（汉萨 DISTRICT_HANSA、
#     奥皮杜姆 DISTRICT_OPPIDUM），按实际拥有的每个区域计数。
#   * 至少一方已有工业区时才评判：并列最多 +6，完全没有工业区 -6。
#     所有人都还没有工业区时不评判，避免工业时代之前无差别扣好感。
#   * 引擎的 AiDiplomacy:AdjustBaseDiplomacy(targetPlayerID, delta) 是叠加
#     接口；用 Game 属性记录每个目标已叠加的数值，每次只追加差额。
# ===========================================================================
w(os.path.join(PROJ, "Scripts", "GentleHouse_StarBillyAgenda.lua"), r"""-- ===========================================================================
--  Starlight - Billy Kid agenda: "A Joyride Through Industry" / 
--  "小摩托的工业巡礼"
--  Likes civilizations with the most Industrial Zones; dislikes civilizations
--  that have none, once industrialization has begun.
--
--  The SQL/XML agenda is attached to LEADER_STARBILLY for display and for the
--  leader's historical agenda.  The engine has no native requirement that
--  compares per-civilization counts of one district type, so the attitude is
--  synchronised here at each of Starlight's turn starts.
--
--  Rules:
--    * compare Starlight and met, alive, non-team major civilizations;
--    * count DISTRICT_INDUSTRIAL_ZONE and its replacements (Hansa, Oppidum);
--    * while nobody has an Industrial Zone, do not judge anybody;
--    * once at least one has one: tied highest count -> +6, zero -> -6;
--    * all other cases are neutral (0).
--
--  AiDiplomacy:AdjustBaseDiplomacy(targetPlayerID, delta) adds to the AI's
--  base diplomacy value for that target.  The applied amount for each target
--  is stored in a Game property so that only the difference is added or
--  removed when the counts change (including after loading a saved game).
-- ===========================================================================

local GH_STARBILLY_LEADER = "LEADER_STARBILLY";
local GH_AGENDA_VALUE     = 6;
local GH_INDUSTRIAL_ZONE  = "DISTRICT_INDUSTRIAL_ZONE";
local GH_AGENDA_PREFIX    = "GH_StarBillyIndustrialTour_";
local GH_INDUSTRIAL_TYPES = nil;
local GH_MISSING_API_LOGGED = false;

local function Log(msg)
    print("[GentleHouse] [StarBillyAgenda] " .. tostring(msg));
end

-- DistrictReplaces lists unique replacements of a district.  A civilization's
-- Hansa / Oppidum is its Industrial Zone for this agenda, even though the
-- literal district type is not DISTRICT_INDUSTRIAL_ZONE.
local function IsIndustrialZoneType(districtType)
    if districtType == nil then return false; end;
    if GH_INDUSTRIAL_TYPES == nil then
        GH_INDUSTRIAL_TYPES = {};
        GH_INDUSTRIAL_TYPES[GH_INDUSTRIAL_ZONE] = true;
        local ok = pcall(function()
            if GameInfo ~= nil and GameInfo.DistrictReplaces ~= nil then
                for row in GameInfo.DistrictReplaces() do
                    if row.ReplacesDistrictType == GH_INDUSTRIAL_ZONE
                       and row.CivUniqueDistrictType ~= nil then
                        GH_INDUSTRIAL_TYPES[row.CivUniqueDistrictType] = true;
                    end
                end
            end
        end);
        if not ok then
            Log("DistrictReplaces scan failed; only the base Industrial Zone will count");
        end
    end
    return GH_INDUSTRIAL_TYPES[districtType] == true;
end

local function CountIndustrialZones(pPlayer)
    if pPlayer == nil then return 0; end;
    local count = 0;
    local cities = pPlayer:GetCities();
    if cities == nil then return 0; end;
    for _, pCity in cities:Members() do
        local districts = pCity:GetDistricts();
        if districts ~= nil then
            for _, pDistrict in districts:Members() do
                local districtType = nil;
                local ok = pcall(function()
                    districtType = pDistrict:GetType();
                end);
                if ok and IsIndustrialZoneType(districtType) then
                    count = count + 1;
                end
            end
        end
    end
    return count;
end

local function AppliedPropertyKey(selfID, targetID)
    return GH_AGENDA_PREFIX .. tostring(selfID) .. "_" .. tostring(targetID);
end

local function ApplyAgendaValue(selfID, ai, targetID, desiredValue)
    local key = AppliedPropertyKey(selfID, targetID);
    local previous = tonumber(Game:GetProperty(key));
    if previous == nil then previous = 0; end;
    if previous == desiredValue then return; end;

    local delta = desiredValue - previous;
    local ok, err = pcall(function()
        ai:AdjustBaseDiplomacy(targetID, delta);
    end);
    if not ok then
        Log("adjust failed player=" .. tostring(selfID) .. " target=" .. tostring(targetID) ..
            " from=" .. tostring(previous) .. " to=" .. tostring(desiredValue) ..
            " err=" .. tostring(err));
        return;
    end

    Game:SetProperty(key, desiredValue);
    Log("player=" .. tostring(selfID) .. " target=" .. tostring(targetID) ..
        " value " .. tostring(previous) .. " -> " .. tostring(desiredValue) ..
        " (delta " .. tostring(delta) .. ")");
end

local function OnStarBillyTurnStarted(playerID)
    if playerID == nil or playerID < 0 then return; end;
    local cfg = PlayerConfigurations[playerID];
    if cfg == nil or cfg:GetLeaderTypeName() ~= GH_STARBILLY_LEADER then return; end;

    local pPlayer = Players[playerID];
    if pPlayer == nil or pPlayer:IsHuman() then return; end;
    local pDiplomacy = pPlayer:GetDiplomacy();
    if pDiplomacy == nil then return; end;

    local ai = pPlayer:GetDiplomaticAI();
    if ai == nil or ai.AdjustBaseDiplomacy == nil then
        if not GH_MISSING_API_LOGGED then
            GH_MISSING_API_LOGGED = true;
            Log("AiDiplomacy:AdjustBaseDiplomacy is unavailable; agenda has no effect");
        end
        return;
    end

    local selfCount = CountIndustrialZones(pPlayer);
    local entries = {};
    local teams = Game.GetPlayers();
    if teams ~= nil then
        for _, pOther in pairs(teams) do
            local otherID = pOther:GetID();
            if otherID ~= playerID
               and pOther:IsMajor()
               and pOther:IsAlive()
               and pOther:GetTeam() ~= pPlayer:GetTeam()
               and pDiplomacy:HasMet(otherID) then
                entries[#entries + 1] = {
                    id = otherID,
                    count = CountIndustrialZones(pOther),
                };
            end
        end
    end

    -- The leader's own count participates in "the most".  If only Starlight
    -- has an Industrial Zone, nobody else is tied for the highest count.
    local topCount = selfCount;
    for _, entry in ipairs(entries) do
        if entry.count > topCount then topCount = entry.count; end;
    end

    for _, entry in ipairs(entries) do
        local desired = 0;
        if topCount > 0 then
            if entry.count == topCount then
                desired = GH_AGENDA_VALUE;
            elseif entry.count == 0 then
                desired = -GH_AGENDA_VALUE;
            end
        end
        ApplyAgendaValue(playerID, ai, entry.id, desired);
    end
end

if GameEvents ~= nil and GameEvents.PlayerTurnStarted ~= nil then
    GameEvents.PlayerTurnStarted.Add(OnStarBillyTurnStarted);
end
""")

# 30d. 星徽·比利·奇德 《英雄登场》专属单位数据实装
#   * 单位由现有 TRAIT_LEADER_STARBILLY 的原生首都授予修饰器一次性发放。
#   * 授予只在玩家首次拥有首都时执行一次（RunOnce + 首都要件）；不可训练/购买、
#     不替代骑手、不需要科技或马资源，不写 UnitReplaces/UnitUpgrades。
#   * 每项已完成的不同科技为“星徽·比利”提供 +1 战斗力。使用 7 个二进制的独立
#     单位能力（+1/+2/+4/+8/+16/+32/+64），由脚本只切换这些能力的 0/1 计数；
#     完全不写晋升，故不影响轻骑兵晋升树、经验阈值或正常晋升点。
#   * 骑手 ArtDef 仍引用官方模型/动画；单位图标用已确认的立绘头部 v2 纯勾线透明贴图，单位面板头像保留彩色领袖头像。
STARBILLY_HERO_UNIT = "UNIT_GH_STARBILLY_HERO"
STARBILLY_TECH_BIT_COUNT = 7
STARBILLY_TECH_CEILING = (1 << STARBILLY_TECH_BIT_COUNT) - 1
STARBILLY_TECH_ABILITY_CLASS = "CLASS_GH_STARBILLY_HERO"
STARBILLY_WASTELAND_REQSET = "GH_REQSET_STARBILLY_WASTELAND_DESERT"
STARBILLY_WASTELAND_MODIFIERS = (
    ("GH_STARBILLY_WASTELAND_PRODUCTION", "YIELD_PRODUCTION", 3),
    ("GH_STARBILLY_WASTELAND_FOOD", "YIELD_FOOD", 2),
    ("GH_STARBILLY_WASTELAND_FAITH", "YIELD_FAITH", 1),
)
STARBILLY_CHIVALRY_MODIFIER = "GH_STARBILLY_CHIVALRY"
STARBILLY_JUDGMENT_ATTACH = "GH_STARBILLY_JUDGMENT_PRIMER_ATTACH"
STARBILLY_JUDGMENT_COMBAT = "GH_STARBILLY_JUDGMENT_PRIMER_COMBAT"
STARBILLY_KNIGHT_MOVEMENT = "GH_STARBILLY_KNIGHT_MOVEMENT"
_sb_hero = [
    '<?xml version="1.0" encoding="utf-8"?>',
    '<GameInfo>',
    '\t<Types>',
    f'\t\t<Row Type="{STARBILLY_HERO_UNIT}" Kind="KIND_UNIT"/>',
    '\t\t<Row Type="GH_STARBILLY_HERO_GRANT" Kind="KIND_MODIFIER"/>',
]
for _sb_bit in range(STARBILLY_TECH_BIT_COUNT):
    _sb_weight = 1 << _sb_bit
    _sb_hero.append(f'\t\t<Row Type="ABILITY_GH_STARBILLY_TECH_{_sb_weight}" Kind="KIND_ABILITY"/>')
    _sb_hero.append(f'\t\t<Row Type="GH_STARBILLY_TECH_MOD_{_sb_weight}" Kind="KIND_MODIFIER"/>')
_sb_hero += [
    '\t</Types>',
    '\t<Tags>',
    f'\t\t<Row Tag="{STARBILLY_TECH_ABILITY_CLASS}" Vocabulary="ABILITY_CLASS"/>',
    '\t</Tags>',
    '\t<TraitModifiers>',
    '\t\t<Row TraitType="TRAIT_LEADER_STARBILLY" ModifierId="GH_STARBILLY_HERO_GRANT"/>',
    '\t</TraitModifiers>',
    '\t<TypeTags>',
    f'\t\t<Row Type="{STARBILLY_HERO_UNIT}" Tag="CLASS_LIGHT_CAVALRY"/>',
    f'\t\t<Row Type="{STARBILLY_HERO_UNIT}" Tag="{STARBILLY_TECH_ABILITY_CLASS}"/>',
]
for _sb_bit in range(STARBILLY_TECH_BIT_COUNT):
    _sb_weight = 1 << _sb_bit
    _sb_hero.append(
        f'\t\t<Row Type="ABILITY_GH_STARBILLY_TECH_{_sb_weight}" '
        f'Tag="{STARBILLY_TECH_ABILITY_CLASS}"/>'
    )
_sb_hero += ['\t</TypeTags>', '\t<UnitAbilities>']
for _sb_bit in range(STARBILLY_TECH_BIT_COUNT):
    _sb_weight = 1 << _sb_bit
    _sb_hero.append(
        f'\t\t<Row UnitAbilityType="ABILITY_GH_STARBILLY_TECH_{_sb_weight}" '
        'Name="LOC_ABILITY_GH_STARBILLY_TECH_NAME" '
        'Description="LOC_ABILITY_GH_STARBILLY_TECH_DESCRIPTION" '
        'Inactive="1" ShowFloatTextWhenEarned="0" Permanent="0"/>'
    )
_sb_hero += [
    '\t</UnitAbilities>',
    '\t<Units>',
    f'\t\t<Row UnitType="{STARBILLY_HERO_UNIT}" '
    'Name="LOC_UNIT_GH_STARBILLY_HERO_NAME" '
    'Description="LOC_UNIT_GH_STARBILLY_HERO_DESCRIPTION" '
    'BaseSightRange="2" BaseMoves="4" Combat="20" RangedCombat="25" Range="1" Bombard="0" '
    'Domain="DOMAIN_LAND" FormationClass="FORMATION_CLASS_LAND_COMBAT" '
    'Cost="80" CanCapture="1" AllowBarbarians="0" '
    'CostProgressionModel="NO_COST_PROGRESSION" CostProgressionParam1="0" '
    'PromotionClass="PROMOTION_CLASS_LIGHT_CAVALRY" InitialLevel="1" NumRandomChoices="0" '
    'CanTrain="0" Maintenance="2" Stackable="0" ZoneOfControl="1" '
    'AdvisorType="ADVISOR_CONQUEST" CanEarnExperience="1" '
    f'TraitType="{STARBILLY_UNIT_TRAIT}"/>',
    '\t</Units>',
    '\t<UnitAiInfos>',
    f'\t\t<Row UnitType="{STARBILLY_HERO_UNIT}" AiType="UNITAI_COMBAT"/>',
    f'\t\t<Row UnitType="{STARBILLY_HERO_UNIT}" AiType="UNITAI_EXPLORE"/>',
    f'\t\t<Row UnitType="{STARBILLY_HERO_UNIT}" AiType="UNITTYPE_CAVALRY"/>',
    f'\t\t<Row UnitType="{STARBILLY_HERO_UNIT}" AiType="UNITTYPE_MELEE"/>',
    f'\t\t<Row UnitType="{STARBILLY_HERO_UNIT}" AiType="UNITTYPE_RANGED"/>',
    f'\t\t<Row UnitType="{STARBILLY_HERO_UNIT}" AiType="UNITTYPE_LAND_COMBAT"/>',
    '\t</UnitAiInfos>',
    '\t<RequirementSets>',
    '\t\t<Row RequirementSetId="GH_REQSET_STARBILLY_HAS_CAPITAL" '
    'RequirementSetType="REQUIREMENTSET_TEST_ALL"/>',
    '\t</RequirementSets>',
    '\t<Requirements>',
    '\t\t<Row RequirementId="GH_REQ_STARBILLY_HAS_CAPITAL" '
    'RequirementType="REQUIREMENT_COLLECTION_COUNT_ATLEAST"/>',
    '\t</Requirements>',
    '\t<RequirementSetRequirements>',
    '\t\t<Row RequirementSetId="GH_REQSET_STARBILLY_HAS_CAPITAL" '
    'RequirementId="GH_REQ_STARBILLY_HAS_CAPITAL"/>',
    '\t</RequirementSetRequirements>',
    '\t<RequirementArguments>',
    '\t\t<Row RequirementId="GH_REQ_STARBILLY_HAS_CAPITAL" Name="CollectionType" '
    'Value="COLLECTION_PLAYER_CAPITAL_CITY"/>',
    '\t\t<Row RequirementId="GH_REQ_STARBILLY_HAS_CAPITAL" Name="Count" Value="1"/>',
    '\t</RequirementArguments>',
    '\t<Modifiers>',
    '\t\t<Row ModifierId="GH_STARBILLY_HERO_GRANT" '
    'ModifierType="MODIFIER_PLAYER_GRANT_UNIT_IN_CAPITAL" RunOnce="true" Permanent="true" '
    'OwnerRequirementSetId="GH_REQSET_STARBILLY_HAS_CAPITAL"/>',
]
for _sb_bit in range(STARBILLY_TECH_BIT_COUNT):
    _sb_weight = 1 << _sb_bit
    _sb_hero.append(
        f'\t\t<Row ModifierId="GH_STARBILLY_TECH_MOD_{_sb_weight}" '
        'ModifierType="MODIFIER_UNIT_ADJUST_COMBAT_STRENGTH"/>'
    )
_sb_hero += [
    '\t</Modifiers>',
    '\t<ModifierArguments>',
    '\t\t<Row ModifierId="GH_STARBILLY_HERO_GRANT" Name="UnitType" '
    f'Value="{STARBILLY_HERO_UNIT}"/>',
    '\t\t<Row ModifierId="GH_STARBILLY_HERO_GRANT" Name="Amount" Value="1"/>',
    '\t\t<Row ModifierId="GH_STARBILLY_HERO_GRANT" Name="AllowUniqueOverride" Value="0"/>',
]
for _sb_bit in range(STARBILLY_TECH_BIT_COUNT):
    _sb_weight = 1 << _sb_bit
    _sb_hero.append(
        f'\t\t<Row ModifierId="GH_STARBILLY_TECH_MOD_{_sb_weight}" '
        f'Name="Amount" Value="{_sb_weight}"/>'
    )
_sb_hero += ['\t</ModifierArguments>', '\t<ModifierStrings>']
for _sb_bit in range(STARBILLY_TECH_BIT_COUNT):
    _sb_weight = 1 << _sb_bit
    _sb_hero.append(
        f'\t\t<Row ModifierId="GH_STARBILLY_TECH_MOD_{_sb_weight}" Context="Preview" '
        'Text="LOC_MOD_GH_STARBILLY_TECH_PREVIEW"/>'
    )
_sb_hero += ['\t</ModifierStrings>', '\t<UnitAbilityModifiers>']
for _sb_bit in range(STARBILLY_TECH_BIT_COUNT):
    _sb_weight = 1 << _sb_bit
    _sb_hero.append(
        f'\t\t<Row UnitAbilityType="ABILITY_GH_STARBILLY_TECH_{_sb_weight}" '
        f'ModifierId="GH_STARBILLY_TECH_MOD_{_sb_weight}"/>'
    )
_sb_hero += ['\t</UnitAbilityModifiers>', '</GameInfo>']


def _sb_add_rows(section, rows):
    """Insert rows before the closing tag of an existing section."""
    closing = f"\t</{section}>"
    position = _sb_hero.index(closing)
    _sb_hero[position:position] = rows


# 30d-2. 《荒原机兵》/ Wasteland Automaton:
#   Owned desert and desert-hills plots gain +3 Production, +2 Food and
#   +1 Faith.  This is the same native plot-yield mechanism Russia uses for
#   tundra, with a leader-specific requirement set covering both desert
#   terrain types.  The visible ability text was already finalized; this
#   section only adds the gameplay effect.
_sb_add_rows("TraitModifiers", [
    f'\t\t<Row TraitType="TRAIT_LEADER_STARBILLY" ModifierId="{modifier_id}"/>'
    for modifier_id, _, _ in STARBILLY_WASTELAND_MODIFIERS
])
_sb_add_rows("RequirementSets", [
    f'\t\t<Row RequirementSetId="{STARBILLY_WASTELAND_REQSET}" '
    'RequirementSetType="REQUIREMENTSET_TEST_ANY"/>',
])
_sb_add_rows("Requirements", [
    '\t\t<Row RequirementId="GH_REQ_STARBILLY_PLOT_IS_DESERT" '
    'RequirementType="REQUIREMENT_PLOT_TERRAIN_TYPE_MATCHES"/>',
    '\t\t<Row RequirementId="GH_REQ_STARBILLY_PLOT_IS_DESERT_HILLS" '
    'RequirementType="REQUIREMENT_PLOT_TERRAIN_TYPE_MATCHES"/>',
])
_sb_add_rows("RequirementSetRequirements", [
    f'\t\t<Row RequirementSetId="{STARBILLY_WASTELAND_REQSET}" '
    'RequirementId="GH_REQ_STARBILLY_PLOT_IS_DESERT"/>',
    f'\t\t<Row RequirementSetId="{STARBILLY_WASTELAND_REQSET}" '
    'RequirementId="GH_REQ_STARBILLY_PLOT_IS_DESERT_HILLS"/>',
])
_sb_add_rows("RequirementArguments", [
    '\t\t<Row RequirementId="GH_REQ_STARBILLY_PLOT_IS_DESERT" Name="TerrainType" '
    'Value="TERRAIN_DESERT"/>',
    '\t\t<Row RequirementId="GH_REQ_STARBILLY_PLOT_IS_DESERT_HILLS" '
    'Name="TerrainType" Value="TERRAIN_DESERT_HILLS"/>',
])
_sb_add_rows("Modifiers", [
    f'\t\t<Row ModifierId="{modifier_id}" '
    'ModifierType="MODIFIER_PLAYER_ADJUST_PLOT_YIELD" '
    f'SubjectRequirementSetId="{STARBILLY_WASTELAND_REQSET}"/>'
    for modifier_id, _, _ in STARBILLY_WASTELAND_MODIFIERS
])
_sb_add_rows("ModifierArguments", [
    row
    for modifier_id, yield_type, amount in STARBILLY_WASTELAND_MODIFIERS
    for row in (
        f'\t\t<Row ModifierId="{modifier_id}" Name="YieldType" Value="{yield_type}"/>',
        f'\t\t<Row ModifierId="{modifier_id}" Name="Amount" Value="{amount}"/>',
    )
])


# 30d-3. 《骑士精神》/ Chivalry:
#   Player-wide native modifier: reduce the damaged-unit Combat Strength
#   penalty by 100%, i.e. no penalty at all.  National Identity uses the same
#   modifier with Amount=50.  This form needs no granted ability or unit-class
#   TypeTags, so it covers every military unit (including modded classes).
_sb_add_rows("TraitModifiers", [
    f'\t\t<Row TraitType="TRAIT_LEADER_STARBILLY" ModifierId="{STARBILLY_CHIVALRY_MODIFIER}"/>',
])
_sb_add_rows("Modifiers", [
    f'\t\t<Row ModifierId="{STARBILLY_CHIVALRY_MODIFIER}" '
    'ModifierType="MODIFIER_PLAYER_UNITS_ADJUST_STRENGTH_REDUCTION_FOR_DAMAGE_MODIFIER"/>',
])
_sb_add_rows("ModifierArguments", [
    f'\t\t<Row ModifierId="{STARBILLY_CHIVALRY_MODIFIER}" Name="Amount" Value="100"/>',
])


# 30d-4. 《审判底火》/ Judgment Primer:
#   +10 Combat Strength against opponents who do not share StarBilly's
#   majority religion.  "Not the same religion" covers both a different
#   religion and an opponent with no majority religion.  This follows the
#   native Wars of Religion two-stage pattern: attach a unit modifier to
#   every non-religious unit, then evaluate the opponent condition during
#   combat.  No granted ability or additive TypeTags are needed, so every
#   military unit (including modded classes) is covered.
_sb_add_rows("TraitModifiers", [
    f'\t\t<Row TraitType="TRAIT_LEADER_STARBILLY" ModifierId="{STARBILLY_JUDGMENT_ATTACH}"/>',
])
_sb_add_rows("RequirementSets", [
    '\t\t<Row RequirementSetId="GH_REQSET_STARBILLY_JUDGMENT_UNITS" '
    'RequirementSetType="REQUIREMENTSET_TEST_ALL"/>',
    '\t\t<Row RequirementSetId="GH_REQSET_STARBILLY_JUDGMENT_OPPONENT" '
    'RequirementSetType="REQUIREMENTSET_TEST_ALL"/>',
])
_sb_add_rows("Requirements", [
    '\t\t<Row RequirementId="GH_REQ_STARBILLY_JUDGMENT_NON_RELIGIOUS_UNIT" '
    'RequirementType="REQUIREMENT_UNIT_TAG_MATCHES" Inverse="1"/>',
    '\t\t<Row RequirementId="GH_REQ_STARBILLY_JUDGMENT_OPPONENT_NOT_SAME_RELIGION" '
    'RequirementType="REQUIREMENT_PLAYER_IS_SAME_RELIGION" Inverse="1"/>',
])
_sb_add_rows("RequirementSetRequirements", [
    '\t\t<Row RequirementSetId="GH_REQSET_STARBILLY_JUDGMENT_UNITS" '
    'RequirementId="GH_REQ_STARBILLY_JUDGMENT_NON_RELIGIOUS_UNIT"/>',
    '\t\t<Row RequirementSetId="GH_REQSET_STARBILLY_JUDGMENT_OPPONENT" '
    'RequirementId="GH_REQ_STARBILLY_JUDGMENT_OPPONENT_NOT_SAME_RELIGION"/>',
])
_sb_add_rows("RequirementArguments", [
    '\t\t<Row RequirementId="GH_REQ_STARBILLY_JUDGMENT_NON_RELIGIOUS_UNIT" '
    'Name="Tag" Value="CLASS_RELIGIOUS"/>',
])
_sb_add_rows("Modifiers", [
    f'\t\t<Row ModifierId="{STARBILLY_JUDGMENT_ATTACH}" '
    'ModifierType="MODIFIER_PLAYER_UNITS_ATTACH_MODIFIER" '
    'SubjectRequirementSetId="GH_REQSET_STARBILLY_JUDGMENT_UNITS"/>',
    f'\t\t<Row ModifierId="{STARBILLY_JUDGMENT_COMBAT}" '
    'ModifierType="MODIFIER_UNIT_ADJUST_COMBAT_STRENGTH" '
    'SubjectRequirementSetId="GH_REQSET_STARBILLY_JUDGMENT_OPPONENT"/>',
])
_sb_add_rows("ModifierArguments", [
    f'\t\t<Row ModifierId="{STARBILLY_JUDGMENT_ATTACH}" Name="ModifierId" '
    f'Value="{STARBILLY_JUDGMENT_COMBAT}"/>',
    f'\t\t<Row ModifierId="{STARBILLY_JUDGMENT_COMBAT}" Name="Amount" Value="10"/>',
])
_sb_add_rows("ModifierStrings", [
    f'\t\t<Row ModifierId="{STARBILLY_JUDGMENT_COMBAT}" Context="Preview" '
    'Text="LOC_MOD_GH_STARBILLY_JUDGMENT_PREVIEW"/>',
])

# 30d-5. 《星徽骑士》/ Starlight Knight:
#   * The player-wide units modifier covers military, civilian, support,
#     religious, naval, air, Great People and embarked units.
#   * It is intentionally NOT a TraitModifier: the gameplay script attaches it
#     permanently to a human-controlled LEADER_STARBILLY only when that player
#     actually founds a religion.  That avoids depending on a TraitModifier's
#     owner requirement being re-evaluated mid-game, and keeps AI StarBilly from
#     ever receiving the modifier.  The script also tops up the current-turn
#     Movement of existing units when the modifier is attached.
_sb_add_rows("Modifiers", [
    f'\t\t<Row ModifierId="{STARBILLY_KNIGHT_MOVEMENT}" '
    'ModifierType="MODIFIER_PLAYER_UNITS_ADJUST_MOVEMENT"/>',
])
_sb_add_rows("ModifierArguments", [
    f'\t\t<Row ModifierId="{STARBILLY_KNIGHT_MOVEMENT}" Name="Amount" Value="1"/>',
])


w(os.path.join(PROJ, "Data", "GentleHouse_StarBillyHero.xml"), "\n".join(_sb_hero))

# 30e. 星徽·比利·奇德 《英雄登场》专属单位脚本实装
#   * 单位本体由领袖特质上的原生首都授予修饰器创建；本脚本只负责把“文明当前
#     已完成的全部不同科技数”同步为专属单位的二进制单位能力计数。
#   * GameInfo.Technologies 为当前规则集内的不同科技行（当前 77 项，含可重复的
#     未来科技行）；HasTech 对每个科技行最多计一次，所以未来科技循环完成不叠加。
#   * 7 个能力权重为 1/2/4/8/16/32/64，直接按已完成科技数的二进制位切换 0/1；
#     只增减能力计数来附挂/撤下 +战斗力，不使用晋升，也不写经验或晋升点。
#   * UnitCreated 与每位玩家回合开始均执行幂等同步；能力计数随单位存档，读档后校正。
#   * 被击杀时由 Events.UnitKilledInCombat 在首都重建同型单位、继承经验与晋升、保留 1 HP。
#   * 只处理 LEADER_STARBILLY 的 UNIT_GH_STARBILLY_HERO，不碰其他单位。
w(os.path.join(PROJ, "Scripts", "GentleHouse_StarBillyHero.lua"), r"""-- ===========================================================================
--  Starlight - Billy Kid: "Hero's Entrance" / "英雄登场"
--  The special unit is granted once by the leader-trait modifier
--  GH_STARBILLY_HERO_GRANT.  This script mirrors the owner's number of
--  distinct completed technologies onto that unit using seven binary-weighted
--  unit abilities (+1/+2/+4/+8/+16/+32/+64 Combat Strength).  It never touches
--  promotions, promotion points, or the Light Cavalry promotion tree.
--  If killed in combat, rebuild the same unit at the capital with 1 HP and its
--  saved XP/promotions, then resynchronise the technology ability.
-- ===========================================================================

local GH_SB_LEADER       = "LEADER_STARBILLY";
local GH_SB_UNIT         = "UNIT_GH_STARBILLY_HERO";
local GH_SB_TECH_CEILING = 127;
local GH_SB_UNIT_INDEX   = nil;
local GH_SB_TECH_ABILITIES = {
    "ABILITY_GH_STARBILLY_TECH_1",
    "ABILITY_GH_STARBILLY_TECH_2",
    "ABILITY_GH_STARBILLY_TECH_4",
    "ABILITY_GH_STARBILLY_TECH_8",
    "ABILITY_GH_STARBILLY_TECH_16",
    "ABILITY_GH_STARBILLY_TECH_32",
    "ABILITY_GH_STARBILLY_TECH_64",
};
local GH_SB_TECH_INDICES = nil;
local GH_SB_CAP_LOGGED   = false;
local GH_SB_API_LOGGED   = false;
local GH_SB_SNAPSHOTS    = {};
local GH_SB_COMBAT_SETTLED = {};
local GH_SB_PENDING_DEATHS = {};

local function Log(msg)
    print("[GentleHouse] [StarBillyHero] " .. tostring(msg));
end

local function IsStarBilly(playerID)
    if playerID == nil or playerID < 0 then return false; end;
    local cfg = PlayerConfigurations[playerID];
    return cfg ~= nil and cfg:GetLeaderTypeName() == GH_SB_LEADER;
end

local function IsCombatDead(pUnit)
    if pUnit == nil then return true; end;
    if pUnit.IsDead ~= nil then
        local ok, dead = pcall(function() return pUnit:IsDead(); end);
        if ok and dead then return true; end;
    end;
    if pUnit.IsDelayedDeath ~= nil then
        local ok, delayed = pcall(function() return pUnit:IsDelayedDeath(); end);
        if ok and delayed then return true; end;
    end;
    return false;
end

-- Unit:GetType() returns the numeric GameInfo.Units index on Gameplay, not the
-- UnitType string.  Compare against the cached index or every sync is skipped.
local function GetHeroUnitIndex()
    if GH_SB_UNIT_INDEX == nil and GameInfo ~= nil and GameInfo.Units ~= nil then
        local row = GameInfo.Units[GH_SB_UNIT];
        if row ~= nil then GH_SB_UNIT_INDEX = row.Index; end;
    end
    return GH_SB_UNIT_INDEX;
end

local function SnapshotKey(playerID, unitID)
    return tostring(playerID) .. ":" .. tostring(unitID);
end

-- Keep an in-memory copy of the living unit's experience and promotions.
-- Events.UnitKilledInCombat fires after the engine has removed the unit, so
-- those values must be captured before combat finishes.
local function CacheHeroSnapshot(playerID, pUnit)
    if pUnit == nil or pUnit.GetID == nil or pUnit.GetType == nil then return nil; end;
    local heroIndex = GetHeroUnitIndex();
    if heroIndex == nil or pUnit:GetType() ~= heroIndex then return nil; end;
    local key = SnapshotKey(playerID, pUnit:GetID());
    local previous = GH_SB_SNAPSHOTS[key];
    local snapshot = { promotions = {}; };
    if previous ~= nil then
        snapshot.x = previous.x;
        snapshot.y = previous.y;
    end;
    local okX, x, y = pcall(function() return pUnit:GetX(), pUnit:GetY(); end);
    if okX and x ~= nil and y ~= nil and x >= 0 and y >= 0 then
        snapshot.x = x;
        snapshot.y = y;
    end;
    local exp = nil;
    if pUnit.GetExperience ~= nil then exp = pUnit:GetExperience(); end;
    if exp ~= nil then
        if exp.GetExperiencePoints ~= nil then
            local ok, points = pcall(function() return exp:GetExperiencePoints(); end);
            if ok and points ~= nil then snapshot.experience = tonumber(points) or 0; end;
        end
        if exp.HasPromotion ~= nil and GameInfo ~= nil and GameInfo.UnitPromotions ~= nil then
            for row in GameInfo.UnitPromotions() do
                local ok, hasPromotion = pcall(function() return exp:HasPromotion(row.Index); end);
                if ok and hasPromotion then
                    snapshot.promotions[#snapshot.promotions + 1] = row.Index;
                end
            end
        end
        if exp.GetVeteranName ~= nil then
            local ok, veteranName = pcall(function() return exp:GetVeteranName(); end);
            if ok and veteranName ~= nil then snapshot.veteranName = veteranName; end;
        end
    end
    GH_SB_SNAPSHOTS[key] = snapshot;
    return snapshot;
end

local function GetTechIndices()
    if GH_SB_TECH_INDICES == nil then
        GH_SB_TECH_INDICES = {};
        if GameInfo ~= nil and GameInfo.Technologies ~= nil then
            for row in GameInfo.Technologies() do
                if row.Index ~= nil then
                    GH_SB_TECH_INDICES[#GH_SB_TECH_INDICES + 1] = row.Index;
                end
            end
        end
        table.sort(GH_SB_TECH_INDICES);
    end
    return GH_SB_TECH_INDICES;
end

-- Count distinct technology rows completed by this player.  Future Tech is one
-- row with Repeatable=1: its first completion can count once, but repeating
-- its research cycle can never add another +1.
local function CountCompletedTechs(pPlayer)
    if pPlayer == nil then return 0, false; end;
    local techs = pPlayer:GetTechs();
    if techs == nil or techs.HasTech == nil then return 0, false; end;
    local indices = GetTechIndices();
    local count = 0;
    for _, index in ipairs(indices) do
        if techs:HasTech(index) then count = count + 1; end;
    end
    return count, true;
end

local function SyncUnit(playerID, pUnit)
    if pUnit == nil or pUnit.GetOwner == nil or pUnit:GetOwner() ~= playerID then
        return false;
    end
    local heroIndex = GetHeroUnitIndex();
    if heroIndex == nil or pUnit.GetType == nil or pUnit:GetType() ~= heroIndex then
        return false;
    end

    CacheHeroSnapshot(playerID, pUnit);
    local pPlayer = Players[playerID];
    local completed, ok = CountCompletedTechs(pPlayer);
    if not ok then return false; end;
    if completed > GH_SB_TECH_CEILING and not GH_SB_CAP_LOGGED then
        GH_SB_CAP_LOGGED = true;
        Log("completed technology count " .. tostring(completed) ..
            " exceeds binary ability ceiling " .. tostring(GH_SB_TECH_CEILING));
    end
    local effective = math.min(completed, GH_SB_TECH_CEILING);

    local ability = nil;
    if pUnit.GetAbility ~= nil then ability = pUnit:GetAbility(); end;
    if ability == nil or ability.GetAbilityCount == nil or ability.ChangeAbilityCount == nil then
        if not GH_SB_API_LOGGED then
            GH_SB_API_LOGGED = true;
            Log("unit ability count API unavailable unit=" .. tostring(pUnit:GetID()));
        end
        return false;
    end

    local changed = 0;
    local weight = 1;
    for bit = 1, #GH_SB_TECH_ABILITIES do
        local name = GH_SB_TECH_ABILITIES[bit];
        local want = 0;
        if math.floor(effective / weight) % 2 == 1 then want = 1; end;
        local have = ability:GetAbilityCount(name) or 0;
        local delta = 0;
        if want == 1 and have ~= 1 then
            delta = 1 - have;
        elseif want == 0 and have > 0 then
            delta = -have;
        end
        if delta ~= 0 then
            local changeOk, err = pcall(function()
                ability:ChangeAbilityCount(name, delta);
            end);
            if changeOk then
                changed = changed + 1;
            else
                Log("ChangeAbilityCount failed unit=" .. tostring(pUnit:GetID()) ..
                    " ability=" .. name .. " delta=" .. tostring(delta) ..
                    " err=" .. tostring(err));
            end
        end
        weight = weight * 2;
    end

    if changed > 0 then
        Log("sync player=" .. tostring(playerID) .. " unit=" .. tostring(pUnit:GetID()) ..
            " technologies=" .. tostring(completed) ..
            " effective=" .. tostring(effective) .. " bits=" .. tostring(changed));
    end
    return changed > 0;
end

local function RefreshHeroSnapshots()
    if PlayerManager == nil or PlayerManager.GetAliveIDs == nil then return; end;
    for _, playerID in ipairs(PlayerManager.GetAliveIDs()) do
        if IsStarBilly(playerID) then
            local pPlayer = Players[playerID];
            if pPlayer ~= nil and pPlayer.GetUnits ~= nil then
                local units = pPlayer:GetUnits();
                if units ~= nil and units.Members ~= nil then
                    for _, pUnit in units:Members() do
                        CacheHeroSnapshot(playerID, pUnit);
                    end
                end
            end
        end
    end
end

local function RestoreHeroExperienceAndPromotions(pUnit, snapshot)
    if pUnit == nil or snapshot == nil or pUnit.GetExperience == nil then return; end;
    local exp = pUnit:GetExperience();
    if exp == nil then return; end;
    local current = 0;
    if exp.GetExperiencePoints ~= nil then
        local ok, points = pcall(function() return exp:GetExperiencePoints(); end);
        if ok and points ~= nil then current = tonumber(points) or 0; end;
    end
    if snapshot.experience ~= nil and exp.ChangeExperience ~= nil then
        local target = tonumber(snapshot.experience) or 0;
        if target ~= current then
            local ok, err = pcall(function() exp:ChangeExperience(target - current); end);
            if not ok then
                Log("restore experience failed unit=" .. tostring(pUnit:GetID()) .. " err=" .. tostring(err));
            end
        end
    end
    if exp.HasPromotion ~= nil and exp.SetPromotion ~= nil then
        for _, promotion in ipairs(snapshot.promotions or {}) do
            local ok, hasPromotion = pcall(function() return exp:HasPromotion(promotion); end);
            if ok and not hasPromotion then
                pcall(function() exp:SetPromotion(promotion); end);
            end
        end
    end
    if snapshot.veteranName ~= nil and exp.SetVeteranName ~= nil then
        pcall(function() exp:SetVeteranName(snapshot.veteranName); end);
    end
end

-- Civ6 resolves the kill before Events.UnitKilledInCombat fires.  Rebuild the
-- same special unit at the capital, restore its XP/promotions/veteran name,
-- leave exactly 1 HP, and resynchronise the technology combat ability bits.
local function ReviveStarBillyHeroNow(killedPlayerID, killedUnitID, killerPlayerID, killerUnitID)
    if not IsStarBilly(killedPlayerID) then return; end;
    if killerPlayerID == nil or killerPlayerID < 0 or killerPlayerID == killedPlayerID then
        return;
    end

    local key = SnapshotKey(killedPlayerID, killedUnitID);
    local snapshot = GH_SB_SNAPSHOTS[key];
    local heroIndex = GetHeroUnitIndex();
    if snapshot == nil and heroIndex ~= nil and UnitManager ~= nil and UnitManager.GetUnit ~= nil then
        local deadUnit = UnitManager.GetUnit(killedPlayerID, killedUnitID);
        if deadUnit ~= nil and deadUnit.GetType ~= nil and deadUnit:GetType() == heroIndex then
            snapshot = CacheHeroSnapshot(killedPlayerID, deadUnit);
        end
    end
    GH_SB_SNAPSHOTS[key] = nil;
    if snapshot == nil or heroIndex == nil then
        Log("killed without hero snapshot player=" .. tostring(killedPlayerID) ..
            " unit=" .. tostring(killedUnitID));
        return;
    end

    local pPlayer = Players[killedPlayerID];
    if pPlayer == nil or pPlayer.GetCities == nil or pPlayer.GetUnits == nil then return; end;
    local cities = pPlayer:GetCities();
    local capital = nil;
    if cities ~= nil and cities.GetCapitalCity ~= nil then
        capital = cities:GetCapitalCity();
    end
    if capital == nil then
        Log("killed with no capital; cannot retreat player=" .. tostring(killedPlayerID) ..
            " unit=" .. tostring(killedUnitID));
        return;
    end
    if UnitManager == nil or UnitManager.InitUnitValidAdjacentHex == nil then
        Log("retreat API unavailable; unit=" .. tostring(killedUnitID));
        return;
    end

    local capX, capY = capital:GetX(), capital:GetY();
    local units = pPlayer:GetUnits();
    if units == nil then return; end;
    local before = {};
    for _, pUnit in units:Members() do
        before[tostring(pUnit:GetID())] = true;
    end

    local newUnit = nil;
    local createOk, created = pcall(function()
        return units:Create(heroIndex, capX, capY);
    end);
    if createOk and created ~= nil and created.GetID ~= nil then
        newUnit = created;
    end
    if newUnit == nil then
        local createdDirect = nil;
        local spawnOk, spawnErr = pcall(function()
            createdDirect = UnitManager.InitUnitValidAdjacentHex(
                killedPlayerID, GH_SB_UNIT, capX, capY, 1);
        end);
        if not spawnOk then
            Log("retreat InitUnitValidAdjacentHex failed player=" .. tostring(killedPlayerID) ..
                " err=" .. tostring(spawnErr));
        end
        if createdDirect ~= nil and createdDirect.GetID ~= nil then
            newUnit = createdDirect;
        end
    end
    if newUnit == nil then
        for _, pUnit in units:Members() do
            if pUnit.GetType ~= nil and pUnit:GetType() == heroIndex
               and not before[tostring(pUnit:GetID())] then
                newUnit = pUnit;
                break;
            end
        end
    end
    if newUnit == nil then
        Log("retreat could not place replacement player=" .. tostring(killedPlayerID) ..
            " capital=" .. tostring(capX) .. "," .. tostring(capY));
        return;
    end

    RestoreHeroExperienceAndPromotions(newUnit, snapshot);
    local maxDamage = 100;
    if newUnit.GetMaxDamage ~= nil then
        local okMax, value = pcall(function() return newUnit:GetMaxDamage(); end);
        if okMax and value ~= nil then maxDamage = value; end;
    end
    local hpOk, hpErr = pcall(function()
        newUnit:SetDamage(math.max(1, maxDamage - 1));
    end);
    if not hpOk then
        Log("retreat SetDamage failed unit=" .. tostring(newUnit:GetID()) .. " err=" .. tostring(hpErr));
    end
    CacheHeroSnapshot(killedPlayerID, newUnit);
    SyncUnit(killedPlayerID, newUnit);
    Log("retreat player=" .. tostring(killedPlayerID) ..
        " oldUnit=" .. tostring(killedUnitID) ..
        " newUnit=" .. tostring(newUnit:GetID()) ..
        " capital=" .. tostring(capX) .. "," .. tostring(capY) .. " hp=1");
end

-- Events.Combat and Events.UnitKilledInCombat both fire for a lethal combat,
-- but their relative order is not part of our contract with the game.  Keep a
-- hero death pending until the combat damage event has run, then rebuild; if
-- the combat event already ran, the marker lets the later death notification
-- rebuild immediately.  This keeps Starlight Knight damage ahead of Hero's
-- Entrance regardless of which event the engine raises first.
local function OnStarBillyHeroKilled(killedPlayerID, killedUnitID, killerPlayerID, killerUnitID)
    if not IsStarBilly(killedPlayerID) then return; end;
    if killerPlayerID == nil or killerPlayerID < 0 or killerPlayerID == killedPlayerID then
        return;
    end;

    local key = SnapshotKey(killedPlayerID, killedUnitID);
    if GH_SB_COMBAT_SETTLED[key] then
        GH_SB_COMBAT_SETTLED[key] = nil;
        ReviveStarBillyHeroNow(killedPlayerID, killedUnitID, killerPlayerID, killerUnitID);
        return;
    end;

    local killerUnit = nil;
    local pKiller = Players[killerPlayerID];
    if pKiller ~= nil and pKiller.GetUnits ~= nil then
        local killerUnits = pKiller:GetUnits();
        if killerUnits ~= nil and killerUnits.FindID ~= nil then
            killerUnit = killerUnits:FindID(killerUnitID);
        end;
    end;
    if killerUnit ~= nil and not IsCombatDead(killerUnit) then
        GH_SB_PENDING_DEATHS[key] = {
            killedPlayerID = killedPlayerID,
            killedUnitID = killedUnitID,
            killerPlayerID = killerPlayerID,
            killerUnitID = killerUnitID,
        };
        Log("hero death deferred until combat damage settles player=" .. tostring(killedPlayerID) ..
            " unit=" .. tostring(killedUnitID));
        return;
    end;

    ReviveStarBillyHeroNow(killedPlayerID, killedUnitID, killerPlayerID, killerUnitID);
end

local function ResolveStarBillyHeroPendingDeath(playerID, unitID)
    local key = SnapshotKey(playerID, unitID);
    local pending = GH_SB_PENDING_DEATHS[key];
    if pending == nil then return false; end;
    GH_SB_PENDING_DEATHS[key] = nil;
    GH_SB_COMBAT_SETTLED[key] = nil;
    ReviveStarBillyHeroNow(pending.killedPlayerID, pending.killedUnitID,
        pending.killerPlayerID, pending.killerUnitID);
    return true;
end

local function OnStarBillyHeroTurnStarted(playerID)
    if not IsStarBilly(playerID) then return; end;
    local pPlayer = Players[playerID];
    if pPlayer == nil or pPlayer.GetUnits == nil then return; end;
    local units = pPlayer:GetUnits();
    if units == nil or units.Members == nil then return; end;
    for _, pUnit in units:Members() do
        -- A surviving hero cannot keep a settled marker from a prior combat.
        GH_SB_COMBAT_SETTLED[SnapshotKey(playerID, pUnit:GetID())] = nil;
        SyncUnit(playerID, pUnit);
    end
end

local function OnStarBillyHeroUnitCreated(playerID, unitID)
    if not IsStarBilly(playerID) then return; end;
    local pPlayer = Players[playerID];
    if pPlayer == nil or pPlayer.GetUnits == nil then return; end;
    local units = pPlayer:GetUnits();
    if units == nil or units.FindID == nil then return; end;
    local pUnit = units:FindID(unitID);
    if pUnit ~= nil then SyncUnit(playerID, pUnit); end;
end

-- ===========================================================================
--  "Starlight Knight" / 星徽骑士 — human StarBilly only
--  * Movement is a native data modifier in GentleHouse_StarBillyHero.xml, but
--    it is attached by this gameplay script, permanently, when a
--    human-controlled StarBilly actually founds a religion.  AI StarBilly never
--    reaches the attach path.
--  * Pushback follows the Winged Hussar's retreat geometry: candidates are the
--    adjacent plots strictly farther from the attacker than the defender's
--    tile.  The engine's MoveUnit validates each candidate, so occupied,
--    impassable, water/city/border/map-edge candidates fall through to the
--    next wing tile.  If no wing tile is enterable, extra damage is
--    ceil(actual HP damage x 50%), minimum 1.
--  * A target killed by the ordinary attack is skipped.  If Billy dies but the
--    target survives the ordinary attack, this still runs, so extra damage may
--    produce a mutual kill before UnitKilledInCombat restores Billy.
--  * Events.Combat runs after ordinary combat damage; the Hero's Entrance
--    rebuild is on the later UnitKilledInCombat event, so damage settles first.
-- ===========================================================================

local GH_SB_KNIGHT_EXTRA_PERCENT = 50;
local GH_SB_KNIGHT_MOVE_API_LOGGED = false;
local GH_SB_KNIGHT_MOVEMENT_ID = "GH_STARBILLY_KNIGHT_MOVEMENT";

local function IsHumanStarBillyWithFoundedReligion(playerID)
    if not IsStarBilly(playerID) then return false; end;
    local pPlayer = Players[playerID];
    if pPlayer == nil or pPlayer.IsHuman == nil or not pPlayer:IsHuman() then return false; end;
    if pPlayer.GetReligion == nil then return false; end;
    local pReligion = pPlayer:GetReligion();
    if pReligion == nil or pReligion.GetReligionTypeCreated == nil then return false; end;
    local ok, religionType = pcall(function() return pReligion:GetReligionTypeCreated(); end);
    return ok and religionType ~= nil and religionType >= 0;
end

local function GetUnitMovementSnapshot(pUnit)
    local maxMoves, movesLeft = nil, nil;
    if pUnit == nil then return nil, nil; end;
    if pUnit.GetMaxMoves ~= nil then
        local ok, value = pcall(function() return pUnit:GetMaxMoves(); end);
        if ok and value ~= nil then maxMoves = tonumber(value); end;
    end;
    if pUnit.GetMovesRemaining ~= nil then
        local ok, value = pcall(function() return pUnit:GetMovesRemaining(); end);
        if ok and value ~= nil then movesLeft = tonumber(value); end;
    end;
    return maxMoves, movesLeft;
end

local function EnsureStarKnightMovement(playerID, reason, allowReligionEvent)
    if not IsStarBilly(playerID) then return false; end;
    local pPlayer = Players[playerID];
    if pPlayer == nil or pPlayer.IsHuman == nil or not pPlayer:IsHuman() then return false; end;
    if not allowReligionEvent and not IsHumanStarBillyWithFoundedReligion(playerID) then return false; end;
    local flagKey = "GH_StarKnightMovementAttached_" .. tostring(playerID);
    if Game:GetProperty(flagKey) == "1" then return false; end;

    if pPlayer == nil or pPlayer.AttachModifierByID == nil or pPlayer.GetUnits == nil then return false; end;
    local units = pPlayer:GetUnits();
    if units == nil or units.Members == nil then return false; end;

    local before = {};
    for _, pUnit in units:Members() do
        local maxMoves, movesLeft = GetUnitMovementSnapshot(pUnit);
        before[tostring(pUnit:GetID())] = {
            maxMoves = maxMoves,
            movesLeft = movesLeft,
        };
    end;

    local ok, err = pcall(function() pPlayer:AttachModifierByID(GH_SB_KNIGHT_MOVEMENT_ID); end);
    if not ok then
        Log("StarKnight movement attach failed player=" .. tostring(playerID) ..
            " reason=" .. tostring(reason) .. " err=" .. tostring(err));
        return false;
    end;
    Game:SetProperty(flagKey, "1");

    local unitCount = 0;
    local maxIncreased = 0;
    local toppedUp = 0;
    local samples = {};
    for _, pUnit in units:Members() do
        unitCount = unitCount + 1;
        local id = tostring(pUnit:GetID());
        local old = before[id];
        local afterMax, afterLeft = GetUnitMovementSnapshot(pUnit);
        if old ~= nil and old.maxMoves ~= nil and afterMax ~= nil and afterMax > old.maxMoves then
            maxIncreased = maxIncreased + 1;
        end;
        local topUp = 0;
        if old ~= nil and old.movesLeft ~= nil and afterLeft ~= nil then
            local remainingGain = afterLeft - old.movesLeft;
            if remainingGain < 1 and pUnit.ChangeMovesRemaining ~= nil then
                topUp = 1 - remainingGain;
                local okTop = pcall(function() pUnit:ChangeMovesRemaining(topUp); end);
                if okTop then toppedUp = toppedUp + 1; end;
            end;
        end;
        if #samples < 3 then
            samples[#samples + 1] = string.format(
                "unit=%s max=%s->%s left=%s->%s topUp=%s",
                id, tostring(old and old.maxMoves), tostring(afterMax),
                tostring(old and old.movesLeft), tostring(afterLeft), tostring(topUp));
        end;
    end;
    Log("StarKnight movement attached player=" .. tostring(playerID) ..
        " reason=" .. tostring(reason) ..
        " units=" .. tostring(unitCount) ..
        " maxIncreased=" .. tostring(maxIncreased) ..
        " toppedUp=" .. tostring(toppedUp) ..
        " samples=[" .. table.concat(samples, "; ") .. "]");
    return true;
end

local function OnStarKnightMovementTurnStarted(playerID)
    EnsureStarKnightMovement(playerID, "turn_start", false);
end

local function OnStarKnightReligionFounded(playerID, religionID)
    local foundedNow = religionID ~= nil and tonumber(religionID) ~= nil and tonumber(religionID) >= 0;
    if EnsureStarKnightMovement(playerID, "religion_founded", foundedNow) then
        Log("StarKnight movement activation religion=" .. tostring(religionID));
    end;
end

local function OnStarKnightMovementViewLoaded()
    if PlayerManager == nil or PlayerManager.GetAliveIDs == nil then return; end;
    for _, playerID in ipairs(PlayerManager.GetAliveIDs()) do
        EnsureStarKnightMovement(playerID, "view_loaded", false);
    end;
end

local function GetCachedHeroPosition(playerID, unitID)
    local snapshot = GH_SB_SNAPSHOTS[SnapshotKey(playerID, unitID)];
    if snapshot == nil then return nil, nil; end;
    return snapshot.x, snapshot.y;
end

local function GetHeroPosition(playerID, unitID, pUnit)
    if pUnit ~= nil and pUnit.GetX ~= nil and pUnit.GetY ~= nil then
        local ok, x, y = pcall(function() return pUnit:GetX(), pUnit:GetY(); end);
        if ok and x ~= nil and y ~= nil and x >= 0 and y >= 0 then
            return x, y;
        end;
    end;
    return GetCachedHeroPosition(playerID, unitID);
end

local function OnStarBillyHeroMoved(playerID, unitID)
    if not IsStarBilly(playerID) then return; end;
    local pPlayer = Players[playerID];
    if pPlayer == nil or pPlayer.GetUnits == nil then return; end;
    local units = pPlayer:GetUnits();
    if units == nil or units.FindID == nil then return; end;
    local pUnit = units:FindID(unitID);
    if pUnit ~= nil then CacheHeroSnapshot(playerID, pUnit); end;
end

local function TryMoveDefender(pDefender, pPlot, nx, ny)
    if pDefender == nil or pPlot == nil then return false; end;
    local okPlot = pcall(function() UnitManager.MoveUnit(pDefender, pPlot); end);
    if okPlot and pDefender:GetX() == nx and pDefender:GetY() == ny then
        return true;
    end;
    -- Older builds accept (unit, x, y); try that signature as a fallback.
    pcall(function() UnitManager.MoveUnit(pDefender, nx, ny); end);
    return pDefender:GetX() == nx and pDefender:GetY() == ny;
end

local function OnStarBillyKnightCombat(combatResult)
    if combatResult == nil then return; end;
    local attackerData = combatResult[CombatResultParameters.ATTACKER];
    local defenderData = combatResult[CombatResultParameters.DEFENDER];
    if attackerData == nil or defenderData == nil then return; end;
    local attackerID = attackerData[CombatResultParameters.ID];
    local defenderID = defenderData[CombatResultParameters.ID];
    if attackerID == nil or defenderID == nil then return; end;
    if attackerID.type ~= ComponentType.UNIT or defenderID.type ~= ComponentType.UNIT then return; end;

    local aPlayer = attackerID.player;
    local dPlayer = defenderID.player;
    if aPlayer == nil or dPlayer == nil or aPlayer == dPlayer then return; end;
    if not IsHumanStarBillyWithFoundedReligion(aPlayer) then return; end;

    local pPlayer = Players[aPlayer];
    if pPlayer == nil or pPlayer.GetUnits == nil then return; end;
    local pAttacker = pPlayer:GetUnits():FindID(attackerID.id);
    local heroIndex = GetHeroUnitIndex();
    local attackerIsHero = false;
    if heroIndex ~= nil then
        if pAttacker ~= nil and pAttacker.GetType ~= nil and pAttacker:GetType() == heroIndex then
            attackerIsHero = true;
        elseif pAttacker == nil and GH_SB_SNAPSHOTS[SnapshotKey(aPlayer, attackerID.id)] ~= nil then
            -- A dead unit may already be unavailable from the player's unit list.
            attackerIsHero = true;
        end;
    end;
    if not attackerIsHero then return; end;

    local defenderPlayer = Players[dPlayer];
    if defenderPlayer == nil or defenderPlayer.GetUnits == nil then return; end;
    local pDefender = defenderPlayer:GetUnits():FindID(defenderID.id);
    if pDefender == nil then return; end;

    -- Ordinary combat already killed the defender: no pushback and no extra damage.
    if IsCombatDead(pDefender) then return; end;
    local finalDamage = tonumber(defenderData[CombatResultParameters.FINAL_DAMAGE_TO]);
    local maxHitPoints = tonumber(defenderData[CombatResultParameters.MAX_HIT_POINTS]);
    if finalDamage ~= nil and maxHitPoints ~= nil and finalDamage >= maxHitPoints then return; end;
    local okHp, currentDamage, maxDamage = pcall(function()
        return pDefender:GetDamage(), pDefender:GetMaxDamage();
    end);
    if okHp then
        currentDamage = tonumber(currentDamage) or 0;
        maxDamage = tonumber(maxDamage) or 0;
    else
        currentDamage, maxDamage = 0, 0;
    end;
    if maxDamage > 0 and currentDamage >= maxDamage then
        return;
    end;

    local actualDamage = tonumber(defenderData[CombatResultParameters.DAMAGE_TO]) or 0;
    if actualDamage < 0 then actualDamage = 0; end;
    actualDamage = math.floor(actualDamage + 0.5);

    local dx, dy = pDefender:GetX(), pDefender:GetY();
    local ax, ay = GetHeroPosition(aPlayer, attackerID.id, pAttacker);
    if dx == nil or dy == nil or dx < 0 or dy < 0 or ax == nil or ay == nil then
        Log("StarKnight positions invalid attacker=" .. tostring(aPlayer) .. ":" .. tostring(attackerID.id) ..
            " defender=" .. tostring(dPlayer) .. ":" .. tostring(defenderID.id));
        return;
    end;

    if UnitManager == nil or UnitManager.MoveUnit == nil then
        if not GH_SB_KNIGHT_MOVE_API_LOGGED then
            GH_SB_KNIGHT_MOVE_API_LOGGED = true;
            Log("StarKnight MoveUnit API unavailable; push skipped");
        end;
        return;
    end;

    local defenderDistance = Map.GetPlotDistance(ax, ay, dx, dy);
    if UnitManager.RestoreMovement ~= nil then
        pcall(function() UnitManager.RestoreMovement(pDefender); end);
    end;

    local movedX, movedY = nil, nil;
    local neighbors = Map.GetNeighborPlots(dx, dy, 1);
    if neighbors ~= nil then
        for _, plot in ipairs(neighbors) do
            if plot ~= nil and plot.GetX ~= nil and plot.GetY ~= nil then
                local nx, ny = plot:GetX(), plot:GetY();
                if Map.GetPlotDistance(ax, ay, nx, ny) > defenderDistance then
                    if TryMoveDefender(pDefender, plot, nx, ny) then
                        movedX, movedY = nx, ny;
                        break;
                    end;
                end;
            end;
        end;
    end;

    if movedX ~= nil then
        Log("StarKnight pushed attacker=" .. tostring(aPlayer) .. ":" .. tostring(attackerID.id) ..
            " defender=" .. tostring(dPlayer) .. ":" .. tostring(defenderID.id) ..
            " damage=" .. tostring(actualDamage) ..
            " from=" .. tostring(dx) .. "," .. tostring(dy) ..
            " to=" .. tostring(movedX) .. "," .. tostring(movedY));
        return;
    end;

    local extra = math.max(1, math.ceil(actualDamage * GH_SB_KNIGHT_EXTRA_PERCENT / 100));
    local lethal = maxDamage > 0 and (currentDamage + extra) >= maxDamage;
    local ok, err;
    if lethal then
        ok, err = pcall(function() UnitManager.Kill(pDefender); end);
    else
        ok, err = pcall(function() pDefender:ChangeDamage(extra); end);
    end;
    if not ok then
        Log("StarKnight extra damage failed defender=" .. tostring(dPlayer) .. ":" .. tostring(defenderID.id) ..
            " extra=" .. tostring(extra) .. " lethal=" .. tostring(lethal) ..
            " err=" .. tostring(err));
        return;
    end;
    local defenderDead = lethal;
    if not defenderDead then
        defenderDead = IsCombatDead(pDefender);
    end;
    Log("StarKnight blocked attacker=" .. tostring(aPlayer) .. ":" .. tostring(attackerID.id) ..
        " defender=" .. tostring(dPlayer) .. ":" .. tostring(defenderID.id) ..
        " damage=" .. tostring(actualDamage) ..
        " extra=" .. tostring(extra) ..
        " lethal=" .. tostring(lethal) ..
        " attackerDead=" .. tostring(IsCombatDead(pAttacker)) ..
        " defenderDead=" .. tostring(defenderDead));
end

local function GetCurrentHeroUnit(playerID, unitID)
    local pPlayer = Players[playerID];
    if pPlayer == nil or pPlayer.GetUnits == nil then return nil; end;
    local units = pPlayer:GetUnits();
    if units == nil or units.FindID == nil then return nil; end;
    return units:FindID(unitID);
end

local function AddHeroCombatParticipant(participants, data)
    if data == nil then return; end;
    local id = data[CombatResultParameters.ID];
    if id == nil or id.type ~= ComponentType.UNIT or not IsStarBilly(id.player) then return; end;
    local key = SnapshotKey(id.player, id.id);
    local pUnit = GetCurrentHeroUnit(id.player, id.id);
    local heroIndex = GetHeroUnitIndex();
    local isHero = false;
    local okType, typeMatches = false, false;
    if pUnit ~= nil and pUnit.GetType ~= nil then
        okType, typeMatches = pcall(function() return pUnit:GetType() == heroIndex; end);
    end;
    if okType and typeMatches then
        isHero = true;
    elseif GH_SB_SNAPSHOTS[key] ~= nil or GH_SB_COMBAT_SETTLED[key] ~= nil
           or GH_SB_PENDING_DEATHS[key] ~= nil then
        isHero = true;
    end;
    if not isHero then return; end;
    local finalDamage = tonumber(data[CombatResultParameters.FINAL_DAMAGE_TO]);
    local maxHitPoints = tonumber(data[CombatResultParameters.MAX_HIT_POINTS]);
    participants[#participants + 1] = {
        playerID = id.player,
        unitID = id.id,
        key = key,
        deadByCombat = finalDamage ~= nil and maxHitPoints ~= nil and finalDamage >= maxHitPoints,
    };
end

local function OnStarBillyHeroCombat(combatResult)
    if combatResult == nil then return; end;
    local participants = {};
    AddHeroCombatParticipant(participants, combatResult[CombatResultParameters.ATTACKER]);
    AddHeroCombatParticipant(participants, combatResult[CombatResultParameters.DEFENDER]);

    local ok, err = pcall(OnStarBillyKnightCombat, combatResult);
    if not ok then
        Log("StarKnight combat handler failed: " .. tostring(err));
    end;

    for _, hero in ipairs(participants) do
        local pending = GH_SB_PENDING_DEATHS[hero.key];
        local pUnit = GetCurrentHeroUnit(hero.playerID, hero.unitID);
        local deadNow = hero.deadByCombat or pending ~= nil or pUnit == nil or IsCombatDead(pUnit);
        if deadNow then
            GH_SB_COMBAT_SETTLED[hero.key] = true;
            if pending ~= nil then
                ResolveStarBillyHeroPendingDeath(hero.playerID, hero.unitID);
            end;
        else
            GH_SB_COMBAT_SETTLED[hero.key] = nil;
        end;
    end;
end

if GameEvents ~= nil and GameEvents.PlayerTurnStarted ~= nil then
    GameEvents.PlayerTurnStarted.Add(OnStarBillyHeroTurnStarted);
end
if GameEvents ~= nil and GameEvents.UnitCreated ~= nil then
    GameEvents.UnitCreated.Add(OnStarBillyHeroUnitCreated);
end
if GameEvents ~= nil and GameEvents.OnUnitMoved ~= nil then
    GameEvents.OnUnitMoved.Add(OnStarBillyHeroMoved);
end
if Events ~= nil and Events.Combat ~= nil and Events.Combat.Add ~= nil then
    Events.Combat.Add(OnStarBillyHeroCombat);
    Log("StarKnight combat hook registered");
else
    Log("StarKnight combat hook unavailable");
end
if GameEvents ~= nil and GameEvents.PlayerTurnStarted ~= nil then
    GameEvents.PlayerTurnStarted.Add(OnStarKnightMovementTurnStarted);
end
if Events ~= nil then
    if Events.ReligionFounded ~= nil and Events.ReligionFounded.Add ~= nil then
        Events.ReligionFounded.Add(OnStarKnightReligionFounded);
    end;
    if Events.LoadGameViewStateDone ~= nil and Events.LoadGameViewStateDone.Add ~= nil then
        Events.LoadGameViewStateDone.Add(OnStarKnightMovementViewLoaded);
    end;
end
if Events ~= nil then
    if Events.UnitExperienceChanged ~= nil and Events.UnitExperienceChanged.Add ~= nil then
        Events.UnitExperienceChanged.Add(RefreshHeroSnapshots);
    end
    if Events.UnitPromoted ~= nil and Events.UnitPromoted.Add ~= nil then
        Events.UnitPromoted.Add(RefreshHeroSnapshots);
    end
end
local deathEvent = nil;
if Events ~= nil and Events.UnitKilledInCombat ~= nil then
    deathEvent = Events.UnitKilledInCombat;
elseif GameEvents ~= nil and GameEvents.UnitKilledInCombat ~= nil then
    deathEvent = GameEvents.UnitKilledInCombat;
end
if deathEvent ~= nil and deathEvent.Add ~= nil then
    deathEvent.Add(OnStarBillyHeroKilled);
end
RefreshHeroSnapshots();
Log("script loaded: unit=" .. GH_SB_UNIT .. " deathHook=" .. tostring(deathEvent ~= nil));
""")

# 30f. 《辉光武装》/ Radiant Armament:
#   * A Gold-coin button is injected into StarBilly's own UnitPanel action bar.
#   * Gold cost = 2 x the full XP requirement for the unit's current level,
#     multiplied by 2 for every earlier Gold promotion bought on that unit.
#   * Existing partial XP never reduces the Gold cost.  The unit is advanced
#     just to the threshold; when the promotion is taken, the game resets the
#     XP, so the partial progress cannot carry over.
#   * Payment and XP change happen in gameplay context.  The UI then opens
#     the normal promotion chooser, so the leader ability only replaces how
#     the promotion is earned, not which promotion the player selects.

w(os.path.join(PROJ, "UI", "Additions", "GentleHouse_RadiantArmament.xml"), r"""<?xml version="1.0" encoding="utf-8"?>
<Context xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:noNamespaceSchemaLocation="../../CivTech/Libs/ForgeUI/ForgeUI_Assets/Controls.xsd">
	<Button ID="GH_RadiantArmamentButton" Size="44,53" Texture="UnitPanel_ActionButton" ToolTip="" Hidden="1">
		<Label ID="GH_RadiantArmamentGoldIcon" Anchor="C,C" Offset="0,-2" Style="FontNormal22" FontStyle="Glow" ColorSet="ResGoldLabelCS" String="[ICON_GoldLarge]"/>
	</Button>
</Context>
""")

w(os.path.join(PROJ, "UI", "Additions", "GentleHouse_RadiantArmament.lua"), r"""-- ===========================================================================
--  Gentle House: "Radiant Armament" / "辉光武装"
--  Adds a Gold-coin button to the UnitPanel action bar when the local player
--  is LEADER_STARBILLY.  The gameplay script owns validation, payment, and
--  the XP/level mutation.  On success the normal promotion chooser is opened.
-- ===========================================================================

local GH_RA_LEADER = "LEADER_STARBILLY";
local m_Attached = false;
local m_LastHidden = nil;
local m_Button = nil;
local OnRadiantArmamentClicked;

local function LogRadiantArmamentUI(message)
    print("[GentleHouse] [RadiantArmamentUI] " .. tostring(message));
end

local function IsLocalStarBilly()
    local playerID = Game.GetLocalPlayer();
    if playerID == nil or playerID < 0 then return false; end
    local cfg = PlayerConfigurations[playerID];
    return cfg ~= nil and cfg:GetLeaderTypeName() == GH_RA_LEADER;
end

local function RequestUnitPanelLayout()
    local unitPanel = ContextPtr:LookUpControl("/InGame/UnitPanel");
    if unitPanel ~= nil and unitPanel.RequestRefresh ~= nil then
        if pcall(function() unitPanel:RequestRefresh(); end) then return; end
    end
    local actions = ContextPtr:LookUpControl("/InGame/UnitPanel/ActionsStack");
    if actions ~= nil then
        actions:CalculateSize();
        actions:ReprocessAnchoring();
    end
end

local function EnsureAttached()
    if m_Attached then return; end
    if ContextPtr == nil or Controls == nil or Controls.GH_RadiantArmamentButton == nil then return; end
    local stack = ContextPtr:LookUpControl("/InGame/UnitPanel/ActionsStack/StandardActionsStack");
    if stack == nil then stack = ContextPtr:LookUpControl("/InGame/UnitPanel/StandardActionsStack"); end
    if stack == nil then stack = ContextPtr:LookUpControl("/InGame/UnitPanel/ActionsStack"); end
    if stack == nil then return; end
    m_Button = Controls.GH_RadiantArmamentButton;
    m_Button:ChangeParent(stack);
    m_Button:RegisterCallback(Mouse.eLClick, OnRadiantArmamentClicked);
    m_Button:RegisterCallback(Mouse.eMouseEnter, function()
        if UI ~= nil and UI.PlaySound ~= nil then UI.PlaySound("Main_Menu_Mouse_Over"); end
    end);
    stack:CalculateSize();
    stack:ReprocessAnchoring();
    m_Attached = true;
    RequestUnitPanelLayout();
end

local function SetVisible(visible)
    if m_Button == nil then return; end
    m_Button:SetHide(not visible);
    if m_LastHidden ~= (not visible) then
        m_LastHidden = not visible;
        RequestUnitPanelLayout();
    end
end

local function SetDisabled(disabled, tooltipKey, ...)
    if m_Button == nil then return; end
    m_Button:SetDisabled(disabled == true);
    if tooltipKey ~= nil and tooltipKey ~= "" then
        local text = Locale.Lookup(tooltipKey, ...);
        m_Button:SetToolTipString(text);
    end
end

function Refresh()
    EnsureAttached();
    if not m_Attached or m_Button == nil then return; end
    if not IsLocalStarBilly() then
        SetDisabled(true, "LOC_GH_RADIANT_ARMAMENT_UNAVAILABLE");
        SetVisible(false);
        return;
    end
    SetVisible(true);
    SetDisabled(true, "LOC_GH_RADIANT_ARMAMENT_NO_UNIT");

    local playerID = Game.GetLocalPlayer();
    local pUnit = UI.GetHeadSelectedUnit();
    if pUnit == nil or pUnit:GetOwner() ~= playerID then return; end
    local bridge = ExposedMembers ~= nil and ExposedMembers.GH or nil;
    if bridge == nil or bridge.GetRadiantArmamentInfo == nil then
        LogRadiantArmamentUI("gameplay bridge is missing GetRadiantArmamentInfo");
        return;
    end
    local ok, info = pcall(bridge.GetRadiantArmamentInfo, playerID, pUnit:GetID());
    if not ok or type(info) ~= "table" then
        LogRadiantArmamentUI("GetRadiantArmamentInfo failed err=" .. tostring(info));
        return;
    end
    if not info.eligible then
        if info.reason == "already_ready" then
            SetDisabled(true, "LOC_GH_RADIANT_ARMAMENT_ALREADY_READY");
        elseif info.reason == "maxed" then
            SetDisabled(true, "LOC_GH_RADIANT_ARMAMENT_MAXED");
        else
            SetDisabled(true, "LOC_GH_RADIANT_ARMAMENT_UNAVAILABLE");
        end
        return;
    end
    local cost = tostring(info.cost);
    local xpNeed = tostring(info.xpNeed);
    local multiplier = tostring(info.multiplier);
    if (tonumber(info.gold) or 0) < (tonumber(info.cost) or 0) then
        SetDisabled(true, "LOC_GH_RADIANT_ARMAMENT_NOT_ENOUGH_GOLD", cost, xpNeed, multiplier);
        return;
    end
    SetDisabled(false, "LOC_GH_RADIANT_ARMAMENT_READY", cost, xpNeed, multiplier);
end

OnRadiantArmamentClicked = function()
    local playerID = Game.GetLocalPlayer();
    if not IsLocalStarBilly() then return; end
    local pUnit = UI.GetHeadSelectedUnit();
    if pUnit == nil or pUnit:GetOwner() ~= playerID then Refresh(); return; end
    local unitID = pUnit:GetID();
    local bridge = ExposedMembers ~= nil and ExposedMembers.GH or nil;
    if bridge == nil or bridge.PurchaseRadiantArmament == nil then
        LogRadiantArmamentUI("gameplay bridge is missing PurchaseRadiantArmament");
        return;
    end
    local ok, result = pcall(bridge.PurchaseRadiantArmament, playerID, unitID);
    if not ok or type(result) ~= "table" or not result.success then
        local reason = type(result) == "table" and result.reason or result;
        LogRadiantArmamentUI("purchase failed player=" .. tostring(playerID)
            .. " unit=" .. tostring(unitID) .. " reason=" .. tostring(reason));
        Refresh();
        return;
    end
    Refresh();
    if result.ready == true and LuaEvents ~= nil and LuaEvents.UnitPanel_PromoteUnit ~= nil then
        local pSelected = UI.GetHeadSelectedUnit();
        if pSelected ~= nil and pSelected:GetID() == unitID then
            pcall(function() LuaEvents.UnitPanel_PromoteUnit(); end);
        end
    end
end

function Initialize()
    EnsureAttached();
    local EVENT_HOOKS = {
        "UnitSelectionChanged",
        "UnitExperienceChanged",
        "UnitPromoted",
        "UnitPromotionAvailable",
        "TreasuryChanged",
        "PlayerTurnActivated",
        "LocalPlayerChanged",
        "GameLoaded",
    };
    if Events ~= nil then
        for _, name in ipairs(EVENT_HOOKS) do
            if Events[name] ~= nil and Events[name].Add ~= nil then
                Events[name].Add(Refresh);
            end
        end
    end
    Refresh();
end

if Events ~= nil and Events.LoadGameViewStateDone ~= nil then
    Events.LoadGameViewStateDone.Add(Initialize);
end
""")

w(os.path.join(PROJ, "UI", "Additions", "GentleHouse_NekoPredator.xml"), r"""<?xml version="1.0" encoding="utf-8"?>
<Context xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:noNamespaceSchemaLocation="../../CivTech/Libs/ForgeUI/ForgeUI_Assets/Controls.xsd">
	<Button ID="GH_NekoPredatorButton" Size="44,53" Texture="UnitPanel_ActionButton" ToolTip="" Hidden="1">
		<Label ID="GH_NekoPredatorFishIcon" Anchor="C,C" Offset="0,-2" Style="FontNormal22" FontStyle="Glow" ColorSet="ResFoodLabelCS" String="[ICON_RESOURCE_FISH]"/>
	</Button>
</Context>
""")

w(os.path.join(PROJ, "UI", "Additions", "GentleHouse_NekoPredator.lua"), r"""-- ===========================================================================
--  Gentle House: Neko "Predator Bloodline" / "捕食者血统" Harbor charge button.
--  Adds a fish-icon button to the UnitPanel action bar.  The button is shown
--  only for an owned Builder of the local LEADER_NEKO player and is disabled
--  with a reason tooltip unless the Builder stands on one of that player's
--  Harbor district tiles, still has a build charge, and the owning city has
--  an active production item.  Each click spends exactly ONE charge; the
--  gameplay script owns validation, charge deduction, production progress,
--  overflow clamping and clearing the unit's remaining movement.
-- ===========================================================================

local GH_NP_LEADER = "LEADER_NEKO";
local GH_NP_PERCENT = 5;
local m_Attached = false;
local m_LastHidden = nil;
local m_Button = nil;
local OnNekoPredatorClicked;

local function LogNekoPredatorUI(message)
    print("[GentleHouse] [NekoPredatorUI] " .. tostring(message));
end

local function IsLocalNeko()
    local playerID = Game.GetLocalPlayer();
    if playerID == nil or playerID < 0 then return false; end
    local cfg = PlayerConfigurations[playerID];
    return cfg ~= nil and cfg:GetLeaderTypeName() == GH_NP_LEADER;
end

local function RequestUnitPanelLayout()
    local unitPanel = ContextPtr:LookUpControl("/InGame/UnitPanel");
    if unitPanel ~= nil and unitPanel.RequestRefresh ~= nil then
        if pcall(function() unitPanel:RequestRefresh(); end) then return; end
    end
    local actions = ContextPtr:LookUpControl("/InGame/UnitPanel/ActionsStack");
    if actions ~= nil then
        actions:CalculateSize();
        actions:ReprocessAnchoring();
    end
end

local function EnsureAttached()
    if m_Attached then return; end
    if ContextPtr == nil or Controls == nil or Controls.GH_NekoPredatorButton == nil then return; end
    local stack = ContextPtr:LookUpControl("/InGame/UnitPanel/ActionsStack/StandardActionsStack");
    if stack == nil then stack = ContextPtr:LookUpControl("/InGame/UnitPanel/StandardActionsStack"); end
    if stack == nil then stack = ContextPtr:LookUpControl("/InGame/UnitPanel/ActionsStack"); end
    if stack == nil then return; end
    m_Button = Controls.GH_NekoPredatorButton;
    m_Button:ChangeParent(stack);
    m_Button:RegisterCallback(Mouse.eLClick, OnNekoPredatorClicked);
    m_Button:RegisterCallback(Mouse.eMouseEnter, function()
        if UI ~= nil and UI.PlaySound ~= nil then UI.PlaySound("Main_Menu_Mouse_Over"); end
    end);
    stack:CalculateSize();
    stack:ReprocessAnchoring();
    m_Attached = true;
    RequestUnitPanelLayout();
end

local function SetVisible(visible)
    if m_Button == nil then return; end
    m_Button:SetHide(not visible);
    if m_LastHidden ~= (not visible) then
        m_LastHidden = not visible;
        RequestUnitPanelLayout();
    end
end

local function SetDisabled(disabled, tooltipKey, ...)
    if m_Button == nil then return; end
    m_Button:SetDisabled(disabled == true);
    if tooltipKey ~= nil and tooltipKey ~= "" then
        local text = Locale.Lookup(tooltipKey, ...);
        m_Button:SetToolTipString(text);
    end
end

-- The BuildQueue cost/progress getters are UI-only.  Return both the total
-- cost and the remaining cost for every production category (building or
-- wonder, district, unit including corps/army costs, and project).
local function QueueEntryCoreKey(entry)
    if entry == nil then return nil; end
    local v = entry.BuildingType;
    if v ~= nil and v ~= 0 then return "B:" .. tostring(v); end
    v = entry.DistrictType;
    if v ~= nil and v ~= 0 then return "D:" .. tostring(v); end
    v = entry.UnitType;
    if v ~= nil and v ~= 0 then return "U:" .. tostring(v); end
    v = entry.ProjectType;
    if v ~= nil and v ~= 0 then return "P:" .. tostring(v); end
    return nil;
end

local function GetNextQueueMayMatchCurrent(bq)
    if bq == nil or bq.GetAt == nil then return true; end
    local ok, currentEntry, nextEntry = pcall(function()
        return bq:GetAt(0), bq:GetAt(1);
    end);
    if not ok or currentEntry == nil then return true; end
    if nextEntry == nil then return false; end
    local currentKey = QueueEntryCoreKey(currentEntry);
    local nextKey = QueueEntryCoreKey(nextEntry);
    if currentKey == nil or nextKey == nil then return true; end
    return currentKey == nextKey;
end

local function GetCityProductionInfo(pCity)
    if pCity == nil then return nil; end
    local bq = pCity:GetBuildQueue();
    if bq == nil or bq.GetCurrentProductionTypeHash == nil then return nil; end
    local okHash, hash = pcall(function() return bq:GetCurrentProductionTypeHash(); end);
    if not okHash or hash == nil or hash == 0 then return nil; end
    local nextMayMatch = GetNextQueueMayMatchCurrent(bq);

    local function BuildInfo(total, progress, name)
        local totalValue = math.floor(tonumber(total) or 0);
        if totalValue <= 0 then return nil; end
        local remaining = math.floor(totalValue - (tonumber(progress) or 0));
        if remaining < 0 then remaining = 0; end
        return {
            total = totalValue,
            remaining = remaining,
            name = Locale.Lookup(name or ""),
            nextMayMatch = nextMayMatch,
        };
    end

    local row = GameInfo.Buildings[hash];
    if row ~= nil then
        local ok, cost, progress = pcall(function()
            return bq:GetBuildingCost(row.Index), bq:GetBuildingProgress(row.Index);
        end);
        if not ok then return nil; end
        return BuildInfo(cost, progress, row.Name);
    end

    row = GameInfo.Districts[hash];
    if row ~= nil then
        local ok, cost, progress = pcall(function()
            return bq:GetDistrictCost(row.Index), bq:GetDistrictProgress(row.Index);
        end);
        if not ok then return nil; end
        return BuildInfo(cost, progress, row.Name);
    end

    row = GameInfo.Units[hash];
    if row ~= nil then
        local costFn = "GetUnitCost";
        if MilitaryFormationTypes ~= nil and bq.GetCurrentProductionTypeModifier ~= nil then
            local okForm, form = pcall(function() return bq:GetCurrentProductionTypeModifier(); end);
            if okForm and form == MilitaryFormationTypes.CORPS_MILITARY_FORMATION then
                costFn = "GetUnitCorpsCost";
            elseif okForm and form == MilitaryFormationTypes.ARMY_MILITARY_FORMATION then
                costFn = "GetUnitArmyCost";
            end
        end
        local ok, cost, progress = pcall(function()
            return bq[costFn](bq, row.Index), bq:GetUnitProgress(row.Index);
        end);
        if not ok then return nil; end
        return BuildInfo(cost, progress, row.Name);
    end

    row = GameInfo.Projects[hash];
    if row ~= nil then
        local ok, cost, progress = pcall(function()
            return bq:GetProjectCost(row.Index), bq:GetProjectProgress(row.Index);
        end);
        if not ok then return nil; end
        return BuildInfo(cost, progress, row.Name);
    end
    return nil;
end

local function GetChargeState(playerID, unitID)
    local bridge = ExposedMembers ~= nil and ExposedMembers.GH or nil;
    if bridge == nil or bridge.GetNekoPredatorChargeState == nil then return nil; end
    local ok, info = pcall(bridge.GetNekoPredatorChargeState, playerID, unitID);
    if not ok then
        LogNekoPredatorUI("GetNekoPredatorChargeState failed err=" .. tostring(info));
        return nil;
    end
    if type(info) ~= "table" then return nil; end
    return info;
end

function Refresh()
    EnsureAttached();
    if not m_Attached or m_Button == nil then return; end
    if not IsLocalNeko() then
        SetVisible(false);
        return;
    end
    local playerID = Game.GetLocalPlayer();
    local pUnit = UI.GetHeadSelectedUnit();
    if pUnit == nil or pUnit:GetOwner() ~= playerID then
        SetVisible(false);
        return;
    end
    local state = GetChargeState(playerID, pUnit:GetID());
    if state == nil or not state.isBuilder then
        SetVisible(false);
        return;
    end
    SetVisible(true);
    SetDisabled(true, "LOC_GH_NEKO_PREDATOR_CHARGE_NOT_HARBOR");

    if not state.onHarbor or state.cityID == nil or state.cityID < 0 then return; end
    local charges = math.floor(tonumber(state.charges) or 0);
    if charges <= 0 then
        SetDisabled(true, "LOC_GH_NEKO_PREDATOR_CHARGE_NO_CHARGES");
        return;
    end
    local pPlayer = Players[playerID];
    if pPlayer == nil or pPlayer.GetCities == nil then
        SetDisabled(true, "LOC_GH_NEKO_PREDATOR_CHARGE_UNAVAILABLE");
        return;
    end
    local pCity = pPlayer:GetCities():FindID(state.cityID);
    if pCity == nil then
        SetDisabled(true, "LOC_GH_NEKO_PREDATOR_CHARGE_UNAVAILABLE");
        return;
    end
    local prod = GetCityProductionInfo(pCity);
    if prod == nil or prod.remaining <= 0 then
        SetDisabled(true, "LOC_GH_NEKO_PREDATOR_CHARGE_NO_PRODUCTION");
        return;
    end
    local gain = math.floor((tonumber(prod.total) or 0) * GH_NP_PERCENT / 100);
    if gain < 1 then gain = 1; end
    if gain > prod.remaining then gain = prod.remaining; end
    SetDisabled(false, "LOC_GH_NEKO_PREDATOR_CHARGE_READY",
        tostring(gain), tostring(prod.name or ""), tostring(prod.total), tostring(charges));
end

OnNekoPredatorClicked = function()
    local playerID = Game.GetLocalPlayer();
    if not IsLocalNeko() then return; end
    local pUnit = UI.GetHeadSelectedUnit();
    if pUnit == nil or pUnit:GetOwner() ~= playerID then Refresh(); return; end
    local unitID = pUnit:GetID();
    local state = GetChargeState(playerID, unitID);
    if state == nil or not state.isBuilder or not state.onHarbor
       or state.cityID == nil or state.cityID < 0
       or (tonumber(state.charges) or 0) <= 0 then
        Refresh();
        return;
    end
    local pPlayer = Players[playerID];
    if pPlayer == nil or pPlayer.GetCities == nil then Refresh(); return; end
    local pCity = pPlayer:GetCities():FindID(state.cityID);
    if pCity == nil then Refresh(); return; end
    local prod = GetCityProductionInfo(pCity);
    if prod == nil or prod.remaining <= 0 then Refresh(); return; end
    local bridge = ExposedMembers ~= nil and ExposedMembers.GH or nil;
    if bridge == nil or bridge.SpendNekoPredatorCharge == nil then
        LogNekoPredatorUI("gameplay bridge is missing SpendNekoPredatorCharge");
        return;
    end
    local ok, result = pcall(bridge.SpendNekoPredatorCharge, playerID, unitID,
        prod.total, prod.remaining, prod.nextMayMatch == true);
    if not ok then
        LogNekoPredatorUI("SpendNekoPredatorCharge failed err=" .. tostring(result));
    elseif type(result) == "table" then
        LogNekoPredatorUI("spend result ok=" .. tostring(result.ok) ..
            " reason=" .. tostring(result.reason) ..
            " gain=" .. tostring(result.gain) ..
            " chargesLeft=" .. tostring(result.chargesLeft) ..
            " movementCleared=" .. tostring(result.movementCleared));
    end
    Refresh();
    RequestUnitPanelLayout();
end

function Initialize()
    EnsureAttached();
    local EVENT_HOOKS = {
        "UnitSelectionChanged",
        "UnitChargesChanged",
        "UnitMoved",
        "UnitMoveComplete",
        "UnitMovementPointsChanged",
        "UnitMovementPointsCleared",
        "UnitMovementPointsRestored",
        "UnitAddedToMap",
        "UnitRemovedFromMap",
        "UnitPromoted",
        "CityProductionChanged",
        "CityProductionCompleted",
        "CityProductionQueueChanged",
        "CityProductionUpdated",
        "PlayerTurnActivated",
        "LocalPlayerChanged",
        "GameLoaded",
    };
    if Events ~= nil then
        for _, name in ipairs(EVENT_HOOKS) do
            if Events[name] ~= nil and Events[name].Add ~= nil then
                Events[name].Add(Refresh);
            end
        end
    end
    Refresh();
end

if Events ~= nil and Events.LoadGameViewStateDone ~= nil then
    Events.LoadGameViewStateDone.Add(Initialize);
end
""")

print("project generated:", PROJ)

# Reapply the custom Starlight Billy rider art integration after the base
# project files have been regenerated. This also refreshes the cooked Unit
# BLP and its SHARED_DATA under GentleHouseCiv_Built.
import runpy
runpy.run_path(os.path.join(ROOT, "StarlightBillyRider", "integrate_starbilly_unit.py"),
               run_name="__main__")
