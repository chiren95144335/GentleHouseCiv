# -*- coding: utf-8 -*-
"""星徽·比利专属单位图标：使用已确认的 v2 头部纯勾线作为图标。

源文件是 `TextDraft/星徽比利_立绘头部_纯勾线_v2_透明.png`，只取其中的
透明线稿形状；单位为旗帜/深色 UI 显示时，线条使用与现有盗洞客图标一致的
暖白色。旗帜会按玩家副色给图标 Alpha 着色，单位面板头像仍由 build_mod.py
映射到彩色领袖头像。

生成 22/32/38/50/80/256 六档透明线稿与 DDS，供 XLP/图集打包。
"""
import os
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(__file__).resolve().parent
TEX = OUT / "Textures"
SRC_LINE = ROOT / "TextDraft" / "星徽比利_立绘头部_纯勾线_v2_透明.png"
LEADER_ICON = TEX / "ICON_LEADER_STARBILLY256.png"
PREFIX = "ICON_UNIT_GH_STARBILLY_HERO"
SIZES = [22, 32, 38, 50, 80, 256]
CANVAS = 256
MARGIN = 12
INK = (255, 249, 244)


def load_approved_lineart() -> Image.Image:
    """读取 v2 透明线稿，去空白边后居中放进 256 图标母版。"""
    source = Image.open(SRC_LINE).convert("RGBA")
    bbox = source.getbbox()
    if bbox is None:
        raise RuntimeError("v2 lineart has no visible pixels")
    alpha = source.getchannel("A").crop(bbox)
    target = CANVAS - MARGIN * 2
    scale = target / max(alpha.size)
    resized = alpha.resize((max(1, round(alpha.width * scale)),
                            max(1, round(alpha.height * scale))),
                           Image.LANCZOS)
    # 图标母版统一使用暖白色；地图旗帜最终会按玩家副色重新着色。
    master = Image.new("RGBA", (CANVAS, CANVAS), (*INK, 0))
    master.putalpha(Image.new("L", (CANVAS, CANVAS), 0))
    layer = Image.new("RGBA", resized.size, (*INK, 0))
    layer.putalpha(resized)
    master.alpha_composite(layer, ((CANVAS - resized.width) // 2,
                                   (CANVAS - resized.height) // 2))
    return master


def normalize_size(master: Image.Image, size: int) -> Image.Image:
    """缩到指定尺寸并恢复线条不透明度，保证 22/32 等小图标仍清楚。"""
    resized = master.resize((size, size), Image.LANCZOS)
    alpha = np.asarray(resized.getchannel("A")).astype(np.float32)
    maximum = float(alpha.max())
    if maximum > 0:
        alpha = np.clip(alpha * (255.0 / maximum), 0, 255)
    img = Image.new("RGBA", (size, size), (*INK, 0))
    img.putalpha(Image.fromarray(alpha.astype("uint8"), "L"))
    return img


def tile(image: Image.Image, size: int, bg=(24, 22, 30, 255)) -> Image.Image:
    canvas = Image.new("RGBA", (size, size), bg)
    canvas.alpha_composite(image.resize((size, size), Image.LANCZOS))
    return canvas.convert("RGB")


def flag_simulation(icon: Image.Image, size: int = 256,
                    primary=(224, 66, 41, 255),
                    secondary=(26, 22, 26, 255)) -> Image.Image:
    """模拟 UnitFlagManager：圆底用主色，图标 Alpha 用副色着色。"""
    out = Image.new("RGBA", (size, size), (26, 25, 33, 255))
    d = ImageDraw.Draw(out)
    d.ellipse((10, 10, size - 10, size - 10), fill=primary)
    alpha = icon.getchannel("A").resize((size - 56, size - 56), Image.LANCZOS)
    ink = Image.new("RGBA", alpha.size, secondary)
    ink.putalpha(alpha)
    out.alpha_composite(ink, (28, 28))
    return out.convert("RGB")


def load_font(size: int):
    for path in (r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"):
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def make_preview(source_line: Image.Image, master: Image.Image,
                 leader_icon: Image.Image, icons: dict[int, Image.Image]) -> None:
    w, h = 1320, 880
    bg = Image.new("RGB", (w, h), (26, 25, 33))
    d = ImageDraw.Draw(bg)
    d.text((42, 22), "星徽·比利｜专属单位图标（v2 头部纯勾线）",
           font=load_font(30), fill=(246, 240, 232))
    d.text((43, 66), "图标集采用已确认的 v2 线稿；透明暖白线稿用于旗帜/深色界面，旗帜按玩家副色着色",
           font=load_font(16), fill=(183, 176, 199))

    # 已确认线稿、透明图标母版、单位面板头像。
    paper = Image.new("RGBA", (300, 300), (255, 255, 255, 255))
    paper.alpha_composite(source_line.resize((300, 300), Image.LANCZOS))
    panels = [
        (paper.convert("RGB"), "已确认的头部线稿 v2（透明底转白底）"),
        (tile(master, 300), "单位图标母版（256px，暖白透明线稿）"),
        (tile(leader_icon, 300), "单位面板头像：保持彩色领袖头像"),
    ]
    for i, (img, label) in enumerate(panels):
        x = 42 + i * 420
        bg.paste(img, (x, 120))
        d.rectangle((x, 120, x + 299, 419), outline=(82, 71, 99), width=2)
        d.text((x, 430), label, font=load_font(15), fill=(184, 178, 200))

    # 旗帜着色模拟：主色朱红 + 副色黑；换色后也保持轮廓。
    d.text((42, 486), "单位旗帜着色模拟（图标 Alpha 使用玩家副色）",
           font=load_font(17), fill=(232, 226, 215))
    bg.paste(flag_simulation(master, 256), (42, 520))
    bg.paste(flag_simulation(icons[80], 256, primary=(26, 22, 26, 255),
                             secondary=(255, 249, 244, 255)), (330, 520))
    d.text((42, 786), "默认：朱红圆底 + 黑色图标", font=load_font(14), fill=(171, 164, 189))
    d.text((330, 786), "备选：黑色圆底 + 暖白图标", font=load_font(14), fill=(171, 164, 189))

    # 实际尺寸线条。
    d.text((650, 486), "小尺寸效果（深色界面）", font=load_font(17),
           fill=(232, 226, 215))
    x, y = 650, 530
    for s in SIZES[:-1]:
        bg.paste(tile(icons[s], max(s, 60)), (x, y))
        d.text((x + 2, y + max(s, 60) + 7), f"{s}px", font=load_font(13),
               fill=(176, 169, 194))
        x += max(s, 60) + 32
    d.text((650, 665), "256px 母版见上方；小尺寸已做不透明度归一化。",
           font=load_font(14), fill=(171, 164, 189))

    d.line((42, 838, 1278, 838), fill=(75, 67, 91), width=1)
    d.text((42, 850),
           "XLP/图集：ICON_UNIT_GH_STARBILLY_HERO{22,32,38,50,80,256}　"
           "_PORTRAIT 仍指向彩色领袖头像；不使用旧彩色头部图标。",
           font=load_font(13), fill=(156, 149, 175))
    bg.save(OUT / "星徽比利_单位图标_预览.png")


def main() -> None:
    source_line = Image.open(SRC_LINE).convert("RGBA")
    master = load_approved_lineart()
    master.save(OUT / "星徽比利_单位图标_线稿母版.png")

    icons = {}
    for size in SIZES:
        icon = normalize_size(master, size)
        icons[size] = icon
        icon.save(TEX / f"{PREFIX}{size}.png")
        from build_emblem import write_dds
        write_dds(icon, str(TEX / f"{PREFIX}{size}.dds"))

    leader_icon = Image.open(LEADER_ICON).convert("RGBA")
    make_preview(source_line, master, leader_icon, icons)
    print("starbilly v2 lineart unit icon generated:", SIZES,
          "master bbox:", master.getbbox())


if __name__ == "__main__":
    main()
