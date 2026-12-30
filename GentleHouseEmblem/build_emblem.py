# -*- coding: utf-8 -*-
"""把狡兔屋(Gentle House)阵营标志处理成《文明6》文明徽章全套资源。"""
import os
import struct
import collections
from PIL import Image, ImageDraw, ImageFont

SRC = r"C:\Users\86150\.workbuddy\clipboard-images\clipboard-2026-12-22T12-53-41-922Z-0dbbd025.png"
OUT = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(OUT, "Textures")
os.makedirs(TEX, exist_ok=True)

WHITE_SIZES = [22, 30, 32, 36, 44, 48, 50, 64, 80, 128, 200, 256]
ALL_SIZES = sorted(WHITE_SIZES + [45])
PREFIX = "ICON_CIVILIZATION_GENTLE_HOUSE"


def cutout(im):
    """从深灰背景中泛洪抠出标志，保留抗锯齿边缘。"""
    im = im.convert("RGBA")
    w, h = im.size
    px = im.load()

    def is_bg(c):
        r, g, b, a = c
        return (max(r, g, b) - min(r, g, b)) <= 12 and 25 <= (r + g + b) / 3 <= 62

    vis = [[False] * w for _ in range(h)]
    q = collections.deque()
    for x in range(w):
        for y in (0, h - 1):
            if is_bg(px[x, y]) and not vis[y][x]:
                vis[y][x] = True
                q.append((x, y))
    for y in range(h):
        for x in (0, w - 1):
            if is_bg(px[x, y]) and not vis[y][x]:
                vis[y][x] = True
                q.append((x, y))
    while q:
        x, y = q.popleft()
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h and not vis[ny][nx] and is_bg(px[nx, ny]):
                    vis[ny][nx] = True
                    q.append((nx, ny))

    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    op = out.load()
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if vis[y][x]:
                continue
            # 紧贴背景的暗灰描边像素做柔化，避免深色毛边
            near_bg = any(
                0 <= x + dx < w and 0 <= y + dy < h and vis[y + dy][x + dx]
                for dx in (-1, 0, 1) for dy in (-1, 0, 1)
            )
            if near_bg:
                dist = max(abs(r - 43), abs(g - 43), abs(b - 43))
                alpha = min(a, int(max(0, min(1, (dist - 8) / 34)) * 255))
            else:
                alpha = a
            op[x, y] = (r, g, b, alpha)
    return out


def make_master(cut, canvas=256, fill=224):
    """裁掉透明边并居中放进正方形画布。"""
    bbox = cut.getbbox()
    cropped = cut.crop(bbox)
    scale = fill / max(cropped.size)
    nw, nh = int(round(cropped.width * scale)), int(round(cropped.height * scale))
    resized = cropped.resize((nw, nh), Image.LANCZOS)
    master = Image.new("RGBA", (canvas, canvas), (0, 0, 0, 0))
    master.alpha_composite(resized, ((canvas - nw) // 2, (canvas - nh) // 2))
    return master


def white_silhouette(im):
    """符号化白剪影：暗紫描边与飘带底色镂空，保留耳朵/星星/文字的负空间。"""
    px = im.load()
    w, h = im.size
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    op = out.load()
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            lum = 0.299 * r + 0.587 * g + 0.114 * b
            if lum < 95 and b >= r - 6 and max(r, g, b) < 125:
                continue
            op[x, y] = (255, 255, 255, a)
    return out


def solid_silhouette(im):
    """纯 alpha 实心剪影（备选）。"""
    a = im.split()[3]
    return Image.merge("RGBA", (
        Image.new("L", im.size, 255),
        Image.new("L", im.size, 255),
        Image.new("L", im.size, 255),
        a,
    ))


def resize(im, size):
    return im.resize((size, size), Image.LANCZOS)


def write_dds(im, path):
    """无压缩 A8B8G8R8 / ABGR8 DDS，2 的幂尺寸附带 mipmap。"""
    w, h = im.size
    pow2 = (w & (w - 1) == 0) and (h & (h - 1) == 0)
    levels = []
    cur = im
    while True:
        levels.append(cur.tobytes())
        if not pow2 or min(cur.size) == 1:
            break
        cur = cur.resize((max(1, cur.width // 2), max(1, cur.height // 2)), Image.LANCZOS)
    mips = len(levels)
    header = struct.pack(
        "<4s31I",
        b"DDS ", 124,
        0x100F | (0x20000 if mips > 1 else 0) | (0x80000 if mips == 1 else 0),
        h, w, w * 4, 0, mips,
        *([0] * 11),
        32, 0x41, 0, 32,
        0x000000FF, 0x0000FF00, 0x00FF0000, 0xFF000000,
        0x401008 if mips > 1 else 0x1000,
        0, 0, 0, 0,
    )
    with open(path, "wb") as f:
        f.write(header)
        for lv in levels:
            f.write(lv)


def main():
    src = Image.open(SRC)
    cut = cutout(src)
    master = make_master(cut, 256, 224)
    white256 = white_silhouette(master)
    solid256 = solid_silhouette(master)

    # 输出全部 13 档 DDS + 便于查看的 PNG
    for size in ALL_SIZES:
        img = resize(master if size == 45 else white256, size)
        name = f"{PREFIX}{size}"
        write_dds(img, os.path.join(TEX, name + ".dds"))
        img.save(os.path.join(TEX, name + ".png"))
    master.save(os.path.join(OUT, "原图抠图_彩色母版.png"))
    white256.save(os.path.join(OUT, "原图抠图_白色剪影.png"))
    solid256.save(os.path.join(OUT, "备选_实心剪影.png"))

    # 生成 Icons.xml 片段
    lines = ['<IconTextureAtlases>']
    for size in ALL_SIZES:
        lines.append(f'  <Row Name="ICON_ATLAS_CIV_GENTLE_HOUSE" IconSize="{size}" '
                     f'IconsPerRow="1" IconsPerColumn="1" Filename="{PREFIX}{size}.dds"/>')
    lines.append('</IconTextureAtlases>')
    lines.append('<IconDefinitions>')
    lines.append('  <Row Name="ICON_CIVILIZATION_GENTLE_HOUSE" Atlas="ICON_ATLAS_CIV_GENTLE_HOUSE" Index="0"/>')
    lines.append('</IconDefinitions>')
    with open(os.path.join(OUT, "Icons_GentleHouse.xml"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    make_preview(master, white256)


def font(size):
    for path in [r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf", r"C:\Windows\Fonts\arial.ttf"]:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def make_preview(master, white256):
    W, H = 1280, 950
    bg = Image.new("RGB", (W, H), (24, 23, 31))
    d = ImageDraw.Draw(bg)
    f_title = font(28)
    f_sub = font(18)
    f_small = font(14)

    # 顶部标题
    d.text((44, 26), "狡兔屋 Gentle House · 文明徽章效果预览", fill=(245, 240, 250), font=f_title)
    d.text((44, 66), "45×45 彩色 / 其余 12 档白色剪影（游戏内按文明配色自动染色）", fill=(150, 145, 165), font=f_sub)

    def panel(box, fill=(36, 34, 46)):
        d.rounded_rectangle(box, radius=14, fill=fill, outline=(62, 58, 78), width=2)

    # 左侧：256 彩色母版 + 45 彩色
    panel((44, 110, 404, 470))
    d.text((66, 128), "彩色母版 256×256", fill=(210, 205, 225), font=f_sub)
    bg256 = Image.new("RGBA", (256, 256), (36, 34, 46, 255))
    bg256.alpha_composite(master)
    bg.paste(bg256.convert("RGB"), (96, 170))
    d.text((66, 436), "45×45 彩色版（选人界面用）", fill=(150, 145, 165), font=f_small)
    c45 = resize(master, 45)
    tile = Image.new("RGBA", (60, 60), (28, 27, 36, 255))
    tile.alpha_composite(c45, (8, 8))
    bg.paste(tile.convert("RGB"), (350, 395))

    # 中间：白色剪影 + 染色效果
    panel((428, 110, 828, 470))
    d.text((450, 128), "白色剪影 256×256（游戏内实际使用的形态）", fill=(210, 205, 225), font=f_sub)
    w256 = resize(white256, 200)
    tile = Image.new("RGBA", (220, 220), (28, 27, 36, 255))
    tile.alpha_composite(w256, (10, 10))
    bg.paste(tile.convert("RGB"), (450, 170))
    d.text((688, 182), "文明配色染色示例", fill=(150, 145, 165), font=f_small)
    for idx, color in enumerate([(255, 128, 161, 255), (136, 48, 255, 255), (255, 190, 90, 255)]):
        r, g, b, a = white256.split()
        tinted = Image.merge("RGBA", (
            Image.new("L", white256.size, color[0]),
            Image.new("L", white256.size, color[1]),
            Image.new("L", white256.size, color[2]),
            a,
        ))
        t = resize(tinted, 84)
        tile = Image.new("RGBA", (96, 96), (28, 27, 36, 255))
        tile.alpha_composite(t, (6, 6))
        bg.paste(tile.convert("RGB"), (680, 205 + idx * 84))

    # 右侧：计分板 / 小尺寸实战模拟
    panel((852, 110, 1236, 470))
    d.text((874, 128), "游戏内小尺寸实战模拟", fill=(210, 205, 225), font=f_sub)
    for idx, (size, col) in enumerate([(64, (255, 128, 161, 255)), (45, (255, 128, 161, 255)), (32, (255, 128, 161, 255))]):
        r, g, b, a = white256.split()
        tinted = Image.merge("RGBA", (
            Image.new("L", white256.size, col[0]),
            Image.new("L", white256.size, col[1]),
            Image.new("L", white256.size, col[2]),
            a,
        ))
        t = resize(tinted, size)
        cx, cy = 960, 230 + idx * 100
        d.ellipse((cx - 44, cy - 44, cx + 44, cy + 44), fill=(20, 19, 26), outline=(90, 84, 110), width=2)
        tile = Image.new("RGBA", (size + 8, size + 8), (0, 0, 0, 0))
        tile.alpha_composite(t, (4, 4))
        bg.paste(tile, (cx - (size + 8) // 2, cy - (size + 8) // 2), tile)
        d.text((1030, cy - 12), f"{size}px 计分板/列表", fill=(175, 170, 190), font=f_small)

    # 底部：12 档白色剪影按真实像素尺寸一字排开
    panel((44, 494, 1236, 910))
    d.text((66, 512), "12 档白色剪影 · 全部按真实像素尺寸展示", fill=(210, 205, 225), font=f_sub)
    x = 66
    baseline = 876
    for size in WHITE_SIZES:
        s = resize(white256, size)
        tile = Image.new("RGBA", (size + 6, size + 6), (28, 27, 36, 255))
        tile.alpha_composite(s, (3, 3))
        bg.paste(tile.convert("RGB"), (x, baseline - size))
        d.text((x, baseline + 8), str(size), fill=(150, 145, 165), font=f_small)
        x += size + 14
    d.text((44, 922), "注：正式 DDS 为无压缩 ABGR8 / 带 mipmap（2 的幂档位），已输出至 Textures/ 目录",
           fill=(120, 116, 135), font=f_small)

    bg.save(os.path.join(OUT, "效果预览.png"))
    print("done")


if __name__ == "__main__":
    main()
