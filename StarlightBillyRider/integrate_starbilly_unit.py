# -*- coding: utf-8 -*-
"""Integrate the cooked Starlight Billy rider into the GentleHouseCiv mod.

Run after build_mod.py and the unit Cooker pass:
  python integrate_starbilly_unit.py
It updates the generated Unit ArtDefs and Art.xml, then copies the cooked BLP
and its SHARED_DATA into the Built tree before package_mod.py runs.
"""
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HERE = Path(__file__).resolve().parent
PROJECT = HERE / "project"
TEMPLATES = HERE / "templates"
COOKED = HERE / "cooked"
MOD = ROOT / "GentleHouseCiv"
BUILT = ROOT / "GentleHouseCiv_Built"
ARTDEFS = MOD / "ArtDefs"
UNITS_ARTDEF = ARTDEFS / "Units.artdef"
BINS_ARTDEF = ARTDEFS / "Unit_Bins.artdef"
ART_XML = MOD / "GentleHouseCiv.Art.xml"

MEMBER_NAME = "GH_StarBillyRider"
BIN_NAME = "GH_StarBillyRider"
BIN_GROUP = "Body"
ASSET_NAME = "GH_StarBillyRider"
PACKAGE_NAME = "GH_StarBillyUnit"
XLP_FILE = "GH_StarBillyUnit.xlp"
UNIT_ENTRY_NAME = "UNIT_GH_STARBILLY_HERO"

ROOT_COLLECTIONS = [
    "Units", "UnitMovementTypes", "UnitFormationTypes", "MemberCombat",
    "UnitCombat", "CombatAttack", "UnitFormationLayoutTypes", "CombatFormation",
    "UnitDomainTypes", "UnitAttachmentBins", "UnitMemberTypes",
    "UnitTintTypes", "UnitGlobals",
]


def child_named(collection, name):
    for element in collection.findall("Element"):
        n = element.find("m_Name")
        if n is not None and n.get("text") == name:
            return element
    return None


def param_value(parent, param):
    for values in parent.findall(".//m_Values"):
        for child in values:
            p = child.find("m_ParamName")
            if p is not None and p.get("text") == param:
                return child
    raise RuntimeError(f"parameter {param!r} not found")


def collection_named(parent, name):
    for coll in parent.findall("Element"):
        n = coll.find("m_CollectionName")
        if n is not None and n.get("text") == name:
            return coll
    return None


def load_member_template():
    root = ET.parse(TEMPLATES / "unit_member.xml").getroot()
    refs = root.findall('.//Element[@class="AssetObjects..ArtDefReferenceValue"]')
    for ref in refs:
        param = ref.find("m_ParamName")
        if param is None:
            continue
        pname = param.get("text")
        names = {"Movement": "Cavalry", "Combat": "KnightCombat",
                 "VFXMaterialType": "MEAT", "VFXWeaponImpact": "MEAT"}
        if pname in names:
            ref.find("m_ElementName").set("text", names[pname])
    return root


def patch_units_artdef():
    tree = ET.parse(UNITS_ARTDEF)
    root = tree.getroot()
    rcols = root.find("m_RootCollections")
    units_entry = child_named(collection_named(rcols, "Units"), UNIT_ENTRY_NAME)
    if units_entry is None:
        raise RuntimeError("unit entry not found")

    # Use the single-member Scout formation instead of a 2-member cavalry wedge.
    formation = param_value(units_entry.find("m_Fields"), "Formation")
    formation.find("m_ElementName").set("text", "Scout")

    members_coll = collection_named(units_entry.find("m_ChildCollections"), "Members")
    member = members_coll.find("Element")
    count = param_value(member.find("m_Fields"), "Count")
    count.find("m_nValue").text = "1"
    type_ref = param_value(member.find("m_Fields"), "Type")
    type_ref.find("m_ElementName").set("text", MEMBER_NAME)
    type_ref.find("m_CollectionIsLocked").text = "true"
    type_ref.find("m_TemplateName").set("text", "Units")

    # Remove the Horseman audio Xref; no custom horse sound should play.
    audio_coll = collection_named(units_entry.find("m_ChildCollections"), "Audio")
    if audio_coll is not None:
        for audio_entry in list(audio_coll.findall("Element")):
            audio_name = audio_entry.find("m_Name")
            if audio_name is not None and audio_name.get("text") == "HORSEMAN":
                audio_coll.remove(audio_entry)

    # Add the dedicated member type collection (idempotent).
    member_type_coll = collection_named(rcols, "UnitMemberTypes")
    if member_type_coll is None:
        member_type_coll = ET.SubElement(rcols, "Element")
        ET.SubElement(member_type_coll, "m_CollectionName").set("text", "UnitMemberTypes")
        ET.SubElement(member_type_coll, "m_ReplaceMergedCollectionElements").text = "false"
    existing = child_named(member_type_coll, MEMBER_NAME)
    if existing is not None:
        member_type_coll.remove(existing)
    member_type_coll.append(load_member_template())

    ET.indent(root, space="\t")
    tree.write(UNITS_ARTDEF, encoding="utf-8", xml_declaration=True)
    print("patched", UNITS_ARTDEF)


def write_bins_artdef():
    # Build an ArtDefSet from the official root collection list, then append
    # CivModelTool's standard bin entry with our package references.
    artdef = ET.Element("AssetObjects..ArtDefSet")
    version = ET.SubElement(artdef, "m_Version")
    ET.SubElement(version, "major").text = "4"
    ET.SubElement(version, "minor").text = "0"
    ET.SubElement(version, "build").text = "762"
    ET.SubElement(version, "revision").text = "531"
    ET.SubElement(artdef, "m_TemplateName").set("text", "Units")
    rcols = ET.SubElement(artdef, "m_RootCollections")
    for name in ROOT_COLLECTIONS:
        coll = ET.SubElement(rcols, "Element")
        ET.SubElement(coll, "m_CollectionName").set("text", name)
        ET.SubElement(coll, "m_ReplaceMergedCollectionElements").text = "false"
        if name == "UnitAttachmentBins":
            bin_root = ET.parse(TEMPLATES / "unit_bin.xml").getroot()
            blp = bin_root.find('.//Element[@class="AssetObjects..BLPEntryValue"]')
            if blp is None:
                raise RuntimeError("BLPEntryValue missing from unit_bin template")
            blp.find("m_EntryName").set("text", ASSET_NAME)
            blp.find("m_XLPClass").set("text", "Unit")
            blp.find("m_XLPPath").set("text", XLP_FILE)
            blp.find("m_BLPPackage").set("text", PACKAGE_NAME)
            blp.find("m_LibraryName").set("text", "Unit")
            coll.append(bin_root)
    ET.indent(artdef, space="\t")
    ET.ElementTree(artdef).write(BINS_ARTDEF, encoding="utf-8", xml_declaration=True)
    print("wrote", BINS_ARTDEF)


def patch_art_xml():
    tree = ET.parse(ART_XML)
    root = tree.getroot()
    for consumer in root.findall("./artConsumers/Element"):
        name = consumer.find("consumerName")
        if name is not None and name.get("text") == "Units":
            paths = consumer.find("relativeArtDefPaths")
            for w in ("Units.artdef", "Unit_Bins.artdef"):
                if not any(e.get("text") == w for e in paths.findall("Element")):
                    ET.SubElement(paths, "Element").set("text", w)
            break
    for lib in root.findall("./gameLibraries/Element"):
        name = lib.find("libraryName")
        if name is not None and name.get("text") == "Unit":
            paths = lib.find("relativePackagePaths")
            if not any(e.get("text") == PACKAGE_NAME for e in paths.findall("Element")):
                ET.SubElement(paths, "Element").set("text", PACKAGE_NAME)
            break
    ET.indent(root, space="  ")
    tree.write(ART_XML, encoding="utf-8", xml_declaration=True)
    print("patched", ART_XML)


def copy_cooked_into_built():
    if not COOKED.exists():
        raise RuntimeError(f"missing cooked directory {COOKED}")
    blp = COOKED / "GH_StarBillyUnit.blp"
    if not blp.exists():
        raise RuntimeError(f"missing cooked BLP {blp}")
    target_dirs = [BUILT, BUILT / "Platforms" / "Windows" / "BLPs"]
    for d in target_dirs:
        d.mkdir(parents=True, exist_ok=True)
        shutil.copy2(blp, d / blp.name)
    shared_src = COOKED / "SHARED_DATA"
    if shared_src.exists():
        shared_dst = BUILT / "Platforms" / "Windows" / "BLPs" / "SHARED_DATA"
        shared_dst.mkdir(parents=True, exist_ok=True)
        for f in shared_src.iterdir():
            if f.is_file():
                shutil.copy2(f, shared_dst / f.name)
        print("copied SHARED_DATA ->", shared_dst)
    print("copied BLP into", [str(d) for d in target_dirs])


def main():
    patch_units_artdef()
    write_bins_artdef()
    patch_art_xml()
    copy_cooked_into_built()


if __name__ == "__main__":
    main()
