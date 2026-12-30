# -*- coding: utf-8 -*-
"""比利·奇德（Billy Kid）：圆形头像 / 半身立绘 / 竖版全身 / 横版场景，文明6全套贴图。
配色方案：红黑（COLOR_GH_RED）。源图：立绘 769x1227，横版场景 1318x729。
"""
import os
import math
import collections
from PIL import Image, ImageDraw, ImageFilter
from build_emblem import write_dds, font

SRC = r"C:\Users\86150\.workbuddy\clipboard-images\clipboard-2026-12-25T15-05-31-654Z-88856e60.jpg"
SRC_BG = r"C:\Users\86150\.workbuddy\clipboard-images\clipboard-2026-12-25T15-05-31-651Z-7367215e.jpg"
OUT = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(OUT, "Textures")
os.makedirs(TEX, exist_ok=True)
ICON_SIZES = [32, 45, 50, 55, 64, 80, 256]

# 红黑配色（与 PlayerColors 的 COLOR_GH_RED / COLOR_GH_BLACK 一致）
RED = (214, 40, 40)
RED_DK = (150, 22, 28)
BLACK = (26, 22, 26)
CHARCOAL = (52, 44, 50)


def _is_bg(c, tol=10):
    """判断是否属于背景色：纯白/浅灰（立绘右侧）或纯黑/深灰（立绘左上斜纹）。"""
    r, g, b = c[:3]
    mx, mn = max(r, g, b), min(r, g, b)
    avg = (r + g + b) / 3
    if (mx - mn) <= tol and avg >= 200:      # 浅灰/白底
        return True
    if (mx - mn) <= tol and avg <= 62:       # 深色斜纹
        return True
    # 左侧那个红色圆点（纯饱和红）也算背景
    if r >= 150 and g <= 70 and b <= 70 and (r - g) >= 90:
        return True
    return False


def cutout():
    """从立绘 (769x1227) 抠出人物：白色/深色背景 + 红圆点，保留最大连通域并轻微羽化。"""
    im = Image.open(SRC).convert("RGB")
    w, h = im.size
    px = im.load()
    vis = [[False] * w for _ in range(h)]
    q = collections.deque()
    for x in range(w):
        for y in (0, h - 1):
            if not vis[y][x] and _is_bg(px[x, y]):
                vis[y][x] = True
                q.append((x, y))
    for y in range(h):
        for x in (0, w - 1):
            if not vis[y][x] and _is_bg(px[x, y]):
                vis[y][x] = True
                q.append((x, y))
    while q:
        x, y = q.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < w and 0 <= ny < h and not vis[ny][nx] and _is_bg(px[nx, ny]):
                vis[ny][nx] = True
                q.append((nx, ny))

    # 保留最大连通域
    seen = [[False] * w for _ in range(h)]
    best = []
    for y in range(h):
        for x in range(w):
            if vis[y][x] or seen[y][x]:
                continue
            comp = []
            qq = collections.deque([(x, y)])
            seen[y][x] = True
            while qq:
                cx, cy = qq.popleft()
                comp.append((cx, cy))
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = cx + dx, cy + dy
                    if 0 <= nx < w and 0 <= ny < h and not vis[ny][nx] and not seen[ny][nx]:
                        seen[ny][nx] = True
                        qq.append((nx, ny))
            if len(comp) > len(best):
                best = comp
    keep = [[False] * w for _ in range(h)]
    for x, y in best:
        keep[y][x] = True
    alpha = Image.new("L", (w, h), 0)
    alpha.putdata([255 if keep[y][x] else 0 for y in range(h) for x in range(w)])
    alpha = alpha.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.6))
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
    """圆形领袖头像：头部特写 + 红黑渐变底衬 + 圆形蒙版。"""
    # 头部位于画面上方中央，取头部区域
    w, h = cut.size
    cx, cy = w // 2, int(h * 0.20)
    half = int(min(w, h) * 0.20)
    head = cut.crop((max(0, cx - half), max(0, cy - half),
                     min(w, cx + half), min(h, cy + half))).convert("RGBA")
    head = head.resize((232, 232), Image.LANCZOS)

    master = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    # 红黑径向渐变底（左上偏黑、右下偏红）
    disc = Image.new("RGBA", (232, 232), (0, 0, 0, 0))
    dp = disc.load()
    for y in range(232):
        for x in range(232):
            d = math.hypot(x - 116, y - 116) / 116
            t = max(0, 1 - d)
            r = int(BLACK[0] + (RED[0] - BLACK[0]) * t)
            g = int(BLACK[1] + (RED[1] - BLACK[1]) * t)
            b = int(BLACK[2] + (RED[2] - BLACK[2]) * t)
            dp[x, y] = (r, g, b, 255)
    disc.putalpha(circle_mask(232))
    master.alpha_composite(disc, (12, 12))
    head.putalpha(circle_mask(232))
    master.alpha_composite(head, (12, 12))

    for size in ICON_SIZES:
        img = master.resize((size, size), Image.LANCZOS)
        save(f"ICON_LEADER_BILLY{size}", img)
    return master


def place_bottom(canvas, fg, margin=0):
    canvas.alpha_composite(fg, ((canvas.width - fg.width) // 2, canvas.height - fg.height - margin))


def make_halfbody(cut):
    """外交界面半身立绘 512x1024 带透明，底部对齐。"""
    # 取上半身（头到腰），裁掉腿部
    w, h = cut.size
    body = cut.crop((0, 0, w, int(h * 0.62)))
    scale = 512 / body.width
    body = body.resize((512, int(body.height * scale)), Image.LANCZOS)
    canvas = Image.new("RGBA", (512, 1024), (0, 0, 0, 0))
    place_bottom(canvas, body, 0)
    save("FALLBACK_NEUTRAL_BILLY", canvas)
    return canvas


def make_frontend(cut):
    """开局领袖选择立绘 768x1024，人物偏左，沿用红黑视觉语言。"""
    src = Image.open(SRC).convert("RGBA")
    scale = 1024 / src.height
    nw = int(src.width * scale)
    art = src.resize((nw, 1024), Image.LANCZOS)
    canvas = Image.new("RGBA", (768, 1024), (232, 232, 232, 255))
    canvas.alpha_composite(art, (0, 0))
    # 右侧补浅灰底 + 红色光晕，形成偏左构图
    d = ImageDraw.Draw(canvas)
    for i in range(max(0, 768 - nw)):
        t = i / 140
        d.line((nw + i, 0, nw + i, 1024),
               fill=(int(232 - 8 * t), int(232 - 16 * t), int(232 - 12 * t), 255))
    glow = Image.new("RGBA", (768, 1024), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((480, 60, 900, 480), fill=(RED[0], RED[1], RED[2], 46))
    glow = glow.filter(ImageFilter.GaussianBlur(70))
    canvas.alpha_composite(glow)
    save("LEADER_BILLY_PORTRAIT_FRONTEND", canvas)
    return canvas


def poster_background(w, h, x0=0, dark_left=True, left_ratio=0.5, dark_alpha=150):
    """横版场景：用红黑海报满幅裁切，左侧可选暗化保证外交文本可读。"""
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
    save("LEADER_BILLY_BACKGROUND", dip)
    load = poster_background(1920, 1080, x0=0, dark_left=False)
    save("LEADER_BILLY_BACKGROUND_LOAD", load)

    # 载入画面领袖前景 1024x1024，底部贴边（新横版背景自带人物，另存全透明占位防重影）
    fg = cut.resize((int(cut.width * 1024 / cut.height), 1024), Image.LANCZOS)
    canvas = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    place_bottom(canvas, fg, 0)
    save("LEADER_BILLY_NEUTRAL", canvas)
    empty = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    save("LEADER_BILLY_NEUTRAL_EMPTY", empty)
    return dip, load, canvas


def write_xml():
    lines = ['<IconTextureAtlases>']
    for size in ICON_SIZES:
        lines.append(f'  <Row Name="ICON_ATLAS_LEADER_BILLY" IconSize="{size}" '
                     f'IconsPerRow="1" IconsPerColumn="1" Filename="ICON_LEADER_BILLY{size}.dds"/>')
    lines.append('</IconTextureAtlases>')
    lines.append('<IconDefinitions>')
    lines.append('  <Row Name="ICON_LEADER_BILLY" Atlas="ICON_ATLAS_LEADER_BILLY" Index="0"/>')
    lines.append('</IconDefinitions>')
    with open(os.path.join(OUT, "Icons_LeaderBilly.xml"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def preview(icon, half, front, dip, load, neutral):
    W, H = 1400, 1540
    bg = Image.new("RGB", (W, H), (24, 23, 31))
    d = ImageDraw.Draw(bg)
    ft, fs, fsm = font(28), font(18), font(14)
    d.text((40, 24), "比利·奇德 · 领袖美术资源效果预览（红黑配色）", fill=(245, 240, 250), font=ft)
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

    panel((40, 110, 960, 410), "① 圆形领袖头像（ICON_LEADER_BILLY ×7 档，按真实像素尺寸）")
    x = 62
    for s in ICON_SIZES:
        t = checker(112)
        shown = min(s, 100)
        ic = icon.resize((shown, shown), Image.LANCZOS)
        t.alpha_composite(ic, ((112 - shown) // 2, (112 - shown) // 2))
        bg.paste(t.convert("RGB"), (x, 190))
        d.text((x + 20, 318), str(s) + ("（缩略）" if s > 100 else ""), fill=(150, 145, 165), font=fsm)
        x += 126

    panel((984, 110, 1360, 410), "⑥ 载入前景 1024×1024（底部贴边）")
    nt = neutral.resize((220, 220), Image.LANCZOS)
    t = checker(220)
    t.alpha_composite(nt)
    bg.paste(t.convert("RGB"), (1054, 165))

    panel((40, 432, 380, 962), "② 外交半身立绘 512×1024（透明）")
    hb = half.resize((220, 440), Image.LANCZOS)
    t = checker(220, 440)
    t.alpha_composite(hb)
    bg.paste(t.convert("RGB"), (100, 480))
    d.text((60, 930), "FALLBACK_NEUTRAL_BILLY", fill=(150, 145, 165), font=fsm)

    panel((400, 432, 760, 962), "③ 开局选择立绘 768×1024（人物偏左）")
    fe = front.resize((270, 360), Image.LANCZOS)
    bg.paste(fe.convert("RGB"), (445, 490))
    d.text((420, 930), "LEADER_BILLY_PORTRAIT_FRONTEND", fill=(150, 145, 165), font=fsm)

    panel((780, 432, 1360, 962), "④ 外交背景 1280×1000（人物偏右，左侧留白给文本）")
    db = dip.resize((540, 422), Image.LANCZOS)
    bg.paste(db.convert("RGB"), (800, 485))
    d.text((800, 930), "LEADER_BILLY_BACKGROUND", fill=(150, 145, 165), font=fsm)

    panel((40, 984, 1360, 1470), "⑤ 载入背景 1920×1080")
    lb = load.resize((800, 450), Image.LANCZOS)
    bg.paste(lb.convert("RGB"), (460, 1010))
    d.text((60, 1430), "LEADER_BILLY_BACKGROUND_LOAD", fill=(150, 145, 165), font=fsm)

    d.text((40, 1480), "输出目录：Textures\\  |  格式：无压缩 ABGR8 DDS（2 的幂档位带 mipmap）  |  Icons_LeaderBilly.xml 含 7 档头像定义",
           fill=(140, 135, 155), font=fs)
    d.text((40, 1502), "配色：红黑（COLOR_GH_RED / COLOR_GH_BLACK）  |  背景自带人物，载入画面请用 LEADER_BILLY_NEUTRAL_EMPTY 避免前景重影",
           fill=(140, 135, 155), font=fs)
    bg.save(os.path.join(OUT, "效果预览_比利.png"))


def main():
    cut = cutout()
    cut.save(os.path.join(OUT, "比利_透明抠图.png"))
    icon = make_leader_icons(cut)
    half = make_halfbody(cut)
    front = make_frontend(cut)
    dip, load, neutral = make_backgrounds(cut)
    write_xml()
    preview(icon, half, front, dip, load, neutral)
    print("done, dds files:", len([f for f in os.listdir(TEX) if f.endswith(".dds")]))


if __name__ == "__main__":
    main()
