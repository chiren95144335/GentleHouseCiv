# -*- coding: utf-8 -*-
"""Patch exported AST timeline durations and create the Unit XLP."""
from pathlib import Path
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
PROJECT = HERE / "project"
AST = PROJECT / "Assets" / "GH_StarBillyRider.ast"
XLP = PROJECT / "XLPs" / "GH_StarBillyUnit.xlp"


def main():
    tree = ET.parse(AST)
    root = tree.getroot()
    durations = {}
    for anm in (PROJECT / "Animations").glob("*.anm"):
        r = ET.parse(anm).getroot()
        durations[anm.stem] = float(r.find(".//m_fDuration").text)
    timelines = root.findall(".//m_timelines/m_Timelines/Element")
    for element in timelines:
        name = element.find("m_AnimationName").get("text")
        if name not in durations:
            raise RuntimeError(f"timeline {element.find('m_Name').get('text')} references missing animation {name}")
        element.find("m_fDuration").text = f"{durations[name]:.6f}"
    tree.write(AST, encoding="utf-8", xml_declaration=True)

    XLP.parent.mkdir(parents=True, exist_ok=True)
    XLP.write_text(
        '<?xml version="1.0" encoding="UTF-8" ?>\n'
        '<AssetObjects..XLP>\n'
        '\t<m_Version>\n'
        '\t\t<major>4</major>\n\t\t<minor>0</minor>\n'
        '\t\t<build>253</build>\n\t\t<revision>293</revision>\n'
        '\t</m_Version>\n'
        '\t<m_ClassName text="Unit"/>\n'
        '\t<m_PackageName text="GH_StarBillyUnit"/>\n'
        '\t<m_Entries>\n'
        '\t\t<Element>\n'
        '\t\t\t<m_EntryID text="GH_StarBillyRider"/>\n'
        '\t\t\t<m_ObjectName text="GH_StarBillyRider"/>\n'
        '\t\t</Element>\n'
        '\t</m_Entries>\n'
        '\t<m_AllowedPlatforms>\n'
        '\t\t<Element>WINDOWS</Element>\n\t\t<Element>LINUX</Element>\n'
        '\t\t<Element>MACOS</Element>\n\t\t<Element>IOS</Element>\n'
        '\t</m_AllowedPlatforms>\n'
        '</AssetObjects..XLP>\n',
        encoding="utf-8", newline="\n")
    print("patched AST timelines:", len(timelines), "durations:", durations)
    print("wrote", XLP)


if __name__ == "__main__":
    main()
