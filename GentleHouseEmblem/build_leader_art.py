# -*- coding: utf-8 -*-
"""妮可·德玛拉：圆形头像 / 半身立绘 / 竖版全身 / 横版场景，文明6全套贴图。"""
import os
import math
import collections
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from build_emblem import write_dds, font

SRC = r"C:\Users\86150\.workbuddy\clipboard-images\clipboard-2026-12-22T13-05-59-062Z-eaa3d38b.jpg"
SRC_BG = r"C:\Users\86150\.workbuddy\clipboard-images\clipboard-2026-12-22T13-29-29-254Z-912be8ad.jpg"
OUT = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(OUT, "Textures")
os.makedirs(TEX, exist_ok=True)
ICON_SIZES = [32, 45, 50, 55, 64, 80, 256]


def cutout():
    """按原图斜线分区抠出人物，保留最大连通域并羽化 1px。"""
    im = Image.open(SRC).convert("RGB")
    w, h = im.size
    px = im.load()

    def is_bg(x, y):
        c = px[x, y]
        r, g, b = c
        mx, mn = max(c), min(c)
        avg = (r + g + b) / 3
        if x < 630 - 0.9 * y:  # 深灰斜纹侧
            return ((mx - mn) <= 14 and 18 <= avg <= 50) or (
                r >= 220 and 140 <= g <= 220 and 140 <= b <= 220 and (r - g) >= 25
            )
        return (mx - mn) <= 14 and 205 <= avg <= 248  # 浅灰侧

    vis = [[False] * w for _ in range(h)]
    q = collections.deque()
    for x in range(w):
        for y in (0, h - 1):
            if is_bg(x, y) and not vis[y][x]:
                vis[y][x] = True; q.append((x, y))
    for y in range(h):
        for x in (0, w - 1):
            if is_bg(x, y) and not vis[y][x]:
                vis[y][x] = True; q.append((x, y))
    while q:
        x, y = q.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < w and 0 <= ny < h and not vis[ny][nx] and is_bg(nx, ny):
                vis[ny][nx] = True; q.append((nx, ny))

    # 保留最大连通域
    seen = [[False] * w for _ in range(h)]
    best = []
    for y in range(h):
        for x in range(w):
            if vis[y][x] or seen[y][x]:
                continue
            comp = []
            qq = collections.deque([(x, y)]); seen[y][x] = True
            while qq:
                cx, cy = qq.popleft(); comp.append((cx, cy))
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = cx + dx, cy + dy
                    if 0 <= nx < w and 0 <= ny < h and not vis[ny][nx] and not seen[ny][nx]:
                        seen[ny][nx] = True; qq.append((nx, ny))
            if len(comp) > len(best):
                best = comp
    keep = [[False] * w for _ in range(h)]
    for x, y in best:
        keep[y][x] = True
    alpha = Image.new("L", (w, h), 0)
    alpha.putdata([255 if keep[y][x] else 0 for y in range(h) for x in range(w)])
    # 轻微收缩 1px 去掉浅灰背景残留的白边，再柔化
    alpha = alpha.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.5))
    out = im.convert("RGBA")
    out.putalpha(alpha)
    return out


def save(name, img, also_png=True):
    write_dds(img.convert("RGBA"), os.path.join(TEX, name + ".dds"))
    if also_png:
        img.convert("RGBA").save(os.path.join(TEX, name + ".png"))


def circle_mask(size):
    m = Image.new("L", (size, size), 0)
    ImageDraw.Draw(m).ellipse((1, 1, size - 2, size - 2), fill=255)
    return m


def make_leader_icons(cut):
    """圆形领袖头像：脸部特写裁切 + 清理发间背景 + 圆形蒙版 + 紫粉渐变底衬。"""
    head = cut.crop((355, 35, 645, 325)).convert("RGBA")
    hp = head.load()
    for y in range(290):
        for x in range(290):
            r, g, b, a = hp[x, y]
            if a == 0:
                continue
            # 保护黑色蝴蝶结
            in_bow = (65 <= x <= 190 and 0 <= y <= 80) or (200 <= x <= 270 and 25 <= y <= 120)
            if in_bow:
                continue
            mx, mn, avg = max(r, g, b), min(r, g, b), (r + g + b) / 3
            if (mx - mn) <= 14 and (avg <= 50 or avg >= 205):
                hp[x, y] = (r, g, b, 0)
    head = head.resize((232, 232), Image.LANCZOS)
    master = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    disc = Image.new("RGBA", (232, 232), (0, 0, 0, 0))
    dp = disc.load()
    for y in range(232):
        for x in range(232):
            d = math.hypot(x - 116, y - 116) / 116
            t = max(0, 1 - d)
            dp[x, y] = (int(62 + 78 * t), int(42 + 46 * t), int(88 + 72 * t), 255)
    disc.putalpha(circle_mask(232))
    master.alpha_composite(disc, (12, 12))
    head.putalpha(circle_mask(232))
    master.alpha_composite(head, (12, 12))

    for size in ICON_SIZES:
        img = master.resize((size, size), Image.LANCZOS)
        save(f"ICON_LEADER_NICOLE{size}", img)
    return master


def place_bottom(canvas, fg, margin=0):
    canvas.alpha_composite(fg, ((canvas.width - fg.width) // 2, canvas.height - fg.height - margin))


def make_halfbody(cut):
    """外交界面半身立绘 512×1024 带透明，底部对齐。"""
    body = cut.crop((190, 0, 700, 700))
    scale = 512 / body.width
    body = body.resize((512, int(body.height * scale)), Image.LANCZOS)
    canvas = Image.new("RGBA", (512, 1024), (0, 0, 0, 0))
    place_bottom(canvas, body, 0)
    save("FALLBACK_NEUTRAL_NICOLE", canvas)
    return canvas


def make_frontend(cut):
    """开局领袖选择立绘 768×1024，人物偏左，保留原图斜纹+浅灰视觉语言。"""
    src = Image.open(SRC).convert("RGBA")
    scale = 1024 / src.height
    nw = int(src.width * scale)
    art = src.resize((nw, 1024), Image.LANCZOS)
    canvas = Image.new("RGBA", (768, 1024), (232, 232, 232, 255))
    canvas.alpha_composite(art, (0, 0))
    # 右侧补浅灰底 + 淡粉光晕，形成偏左构图
    d = ImageDraw.Draw(canvas)
    for i in range(141):
        t = i / 140
        d.line((nw + i, 0, nw + i, 1024), fill=(int(232 - 8 * t), int(232 - 12 * t), int(232 - 4 * t), 255))
    glow = Image.new("RGBA", (768, 1024), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((480, 60, 900, 480), fill=(255, 128, 161, 42))
    glow = glow.filter(ImageFilter.GaussianBlur(70))
    canvas.alpha_composite(glow)
    save("LEADER_NICOLE_PORTRAIT_FRONTEND", canvas)
    return canvas


def poster_background(w, h, x0=0, dark_left=True, left_ratio=0.5, dark_alpha=140):
    """横版场景：用黑白灰+粉色大字海报满幅裁切，左侧可选暗化保证外交文本可读。"""
    art = Image.open(SRC_BG).convert("RGB")
    scale = max(w / art.width, h / art.height)
    nw, nh = int(art.width * scale), int(art.height * scale)
    art = art.resize((nw, nh), Image.LANCZOS)
    x0 = max(0, min(nw - w, x0))
    y0 = (nh - h) // 2
    out = art.crop((x0, y0, x0 + w, y0 + h)).convert("RGBA")
    if dark_left:
        grad = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        gd = ImageDraw.Draw(grad)
        span = int(w * left_ratio)
        for x in range(span):
            a = int(dark_alpha * (1 - x / span) ** 1.4)
            gd.line((x, 0, x, h), fill=(18, 12, 16, a))
        out = Image.alpha_composite(out, grad)
    return out


def make_backgrounds(cut):
    dip = poster_background(1280, 1000, x0=0, dark_left=True, left_ratio=0.50, dark_alpha=150)
    save("LEADER_NICOLE_BACKGROUND", dip)
    load = poster_background(1920, 1080, x0=0, dark_left=False)
    save("LEADER_NICOLE_BACKGROUND_LOAD", load)

    # 载入画面领袖前景 1024×1024，底部贴边（新横版背景自带人物，另存全透明占位防重影）
    fg = cut.resize((int(cut.width * 1024 / cut.height), 1024), Image.LANCZOS)
    canvas = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    place_bottom(canvas, fg, 0)
    save("LEADER_NICOLE_NEUTRAL", canvas)
    empty = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    save("LEADER_NICOLE_NEUTRAL_EMPTY", empty)
    return dip, load, canvas


def write_xml():
    lines = ['<IconTextureAtlases>']
    for size in ICON_SIZES:
        lines.append(f'  <Row Name="ICON_ATLAS_LEADER_NICOLE" IconSize="{size}" '
                     f'IconsPerRow="1" IconsPerColumn="1" Filename="ICON_LEADER_NICOLE{size}.dds"/>')
    lines.append('</IconTextureAtlases>')
    lines.append('<IconDefinitions>')
    lines.append('  <Row Name="ICON_LEADER_NICOLE" Atlas="ICON_ATLAS_LEADER_NICOLE" Index="0"/>')
    lines.append('</IconDefinitions>')
    with open(os.path.join(OUT, "Icons_LeaderNicole.xml"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def preview(icon, half, front, dip, load, neutral):
    W, H = 1400, 1540
    bg = Image.new("RGB", (W, H), (24, 23, 31))
    d = ImageDraw.Draw(bg)
    ft, fs, fsm = font(28), font(18), font(14)
    d.text((40, 24), "妮可·德玛拉 · 领袖美术资源效果预览", fill=(245, 240, 250), font=ft)
    d.text((40, 64), "圆形头像 / 半身立绘 / 竖版全身 / 横版场景（全部为平面贴图，不含 3D 模型）", fill=(150, 145, 165), font=fs)

    def panel(box, title):
        d.rounded_rectangle(box, radius=12, fill=(36, 34, 46), outline=(62, 58, 78), width=2)
        d.text((box[0] + 18, box[1] + 12), title, fill=(215, 210, 230), font=fs)

    def checker(w, h=None, cell=12):
        h = h or w
        t = Image.new("RGBA", (w, h), (28, 27, 36, 255))
        td = ImageDraw.Draw(t)
        for y in range(0, h, cell):
            for x in range(0, w, cell):
                if (x // cell + y // cell) % 2:
                    td.rectangle((x, y, x + cell, y + cell), fill=(35, 33, 44, 255))
        return t

    # ① 圆形头像 7 档
    panel((40, 110, 960, 410), "① 圆形领袖头像（ICON_LEADER_NICOLE ×7 档，按真实像素尺寸）")
    x = 62
    for s in ICON_SIZES:
        t = checker(112)
        shown = min(s, 100)
        ic = icon.resize((shown, shown), Image.LANCZOS)
        t.alpha_composite(ic, ((112 - shown) // 2, (112 - shown) // 2))
        bg.paste(t.convert("RGB"), (x, 190))
        d.text((x + 20, 318), str(s) + ("（缩略）" if s > 100 else ""), fill=(150, 145, 165), font=fsm)
        x += 126

    # ⑥ 载入前景
    panel((984, 110, 1360, 410), "⑥ 载入前景 1024×1024（底部贴边）")
    nt = neutral.resize((220, 220), Image.LANCZOS)
    t = checker(220)
    t.alpha_composite(nt)
    bg.paste(t.convert("RGB"), (1054, 165))

    # ② 半身立绘
    panel((40, 432, 380, 962), "② 外交半身立绘 512×1024（透明）")
    hb = half.resize((220, 440), Image.LANCZOS)
    t = checker(220, 440)
    t.alpha_composite(hb)
    bg.paste(t.convert("RGB"), (100, 480))
    d.text((60, 930), "FALLBACK_NEUTRAL_NICOLE", fill=(150, 145, 165), font=fsm)

    # ③ 竖版全身
    panel((400, 432, 760, 962), "③ 开局选择立绘 768×1024（人物偏左）")
    fe = front.resize((270, 360), Image.LANCZOS)
    bg.paste(fe.convert("RGB"), (445, 490))
    d.text((420, 930), "LEADER_NICOLE_PORTRAIT_FRONTEND", fill=(150, 145, 165), font=fsm)

    # ④ 外交背景
    panel((780, 432, 1360, 962), "④ 外交背景 1280×1000（人物偏右，左侧留白给文本）")
    db = dip.resize((540, 422), Image.LANCZOS)
    bg.paste(db.convert("RGB"), (800, 485))
    d.text((800, 930), "LEADER_NICOLE_BACKGROUND", fill=(150, 145, 165), font=fsm)

    # ⑤ 载入背景
    panel((40, 984, 1360, 1470), "⑤ 载入背景 1920×1080")
    lb = load.resize((800, 450), Image.LANCZOS)
    bg.paste(lb.convert("RGB"), (460, 1010))
    d.text((60, 1430), "LEADER_NICOLE_BACKGROUND_LOAD", fill=(150, 145, 165), font=fsm)

    d.text((40, 1480), "输出目录：Textures\\  |  格式：无压缩 ABGR8 DDS（2 的幂档位带 mipmap）  |  Icons_LeaderNicole.xml 含 7 档头像定义",
           fill=(140, 135, 155), font=fs)
    d.text((40, 1502), "横版背景已换为黑白灰+粉色字海报；背景自带人物，载入画面请用 LEADER_NICOLE_NEUTRAL_EMPTY 避免前景重影",
           fill=(140, 135, 155), font=fs)
    bg.save(os.path.join(OUT, "效果预览_妮可.png"))


def main():
    cut = cutout()
    cut.save(os.path.join(OUT, "妮可_透明抠图.png"))
    icon = make_leader_icons(cut)
    half = make_halfbody(cut)
    front = make_frontend(cut)
    dip, load, neutral = make_backgrounds(cut)
    write_xml()
    preview(icon, half, front, dip, load, neutral)
    print("done, dds files:", len([f for f in os.listdir(TEX) if f.endswith(".dds")]))


if __name__ == "__main__":
    main()
