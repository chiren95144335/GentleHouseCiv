# -*- coding: utf-8 -*-
"""猫宫·又奈（Nekomiya Mana）：圆形头像 / 半身立绘 / 竖版全身 / 横版场景，文明6全套贴图。
配色方案：红灰（对应 image#1 红色「NEKOM...」海报与角色红黑灰配色）。
源图：立绘 796x1195（image#2），横版场景 1588x877（image#1）。
输出命名统一前缀 LEADER_NEKO / ICON_LEADER_NEKO / FALLBACK_NEUTRAL_NEKO。
"""
import os
import math
import collections
from PIL import Image, ImageDraw, ImageFilter
from build_emblem import write_dds, font

SRC = r"C:\Users\86150\.workbuddy\clipboard-images\clipboard-2026-12-27T06-43-17-466Z-7c812776.jpg"
SRC_BG = r"C:\Users\86150\.workbuddy\clipboard-images\clipboard-2026-12-27T06-43-17-462Z-af0aad99.jpg"
OUT = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(OUT, "Textures")
os.makedirs(TEX, exist_ok=True)
ICON_SIZES = [32, 45, 50, 55, 64, 80, 256]

# 红灰配色（与 PlayerColors 的 COLOR_GH_RED / COLOR_GH_GRAY 一致）
RED = (214, 40, 40)
RED_LT = (236, 92, 84)
RED_DK = (150, 22, 28)
GRAY = (128, 132, 140)
GRAY_LT = (188, 192, 198)
GRAY_DK = (64, 68, 76)
CARBON = (32, 32, 32)

# 立绘背景斜线：x = 650 - 0.855*y（左侧深色斜纹碳纤，右侧浅灰底）
DIAG_A, DIAG_B = 650.0, 0.855

# 保护区多边形：黑发与深色斜纹碳纤、白色耳尖与浅灰底颜色接近，泛洪不得进入。
# 拆成「头部核心 + 两只猫耳」三块紧贴轮廓的多边形，避免把大块背景圈进来。
PROTECT_POLYS = [
    # 头发 + 面部
    [(350, 170), (390, 118), (430, 112), (465, 148), (500, 172), (560, 188),
     (590, 248), (575, 320), (500, 365), (420, 376), (355, 340), (338, 250)],
    # 左耳（含白色耳毛）
    [(282, 156), (360, 148), (394, 180), (366, 228), (300, 216)],
    # 右耳（含红色耳尖与白色耳毛）
    [(468, 36), (540, 88), (550, 172), (505, 178), (452, 108)],
]


def _is_bg(c, x, y):
    """判断是否属于立绘背景：深色斜纹碳纤 / 浅灰白底 / 左侧红色半圆 UI 标签。"""
    r, g, b = c[:3]
    mx, mn = max(r, g, b), min(r, g, b)
    avg = (r + g + b) / 3
    # 左侧红色半圆（约 x<45, y 130..270）与深色斜纹底上的红色像素
    if x < 50 and 100 <= y <= 300 and r >= 150 and r - g >= 60 and r - b >= 60:
        return True
    # 浅灰 / 白底（上半 232、下半 239）
    if (mx - mn) <= 12 and avg >= 205:
        return True
    # 左上斜纹深灰侧（斜线向右多留 18px 吃掉斜线边缘暗带）
    if x < DIAG_A - DIAG_B * y + 18 and (mx - mn) <= 14 and 15 <= avg <= 62:
        return True
    return False


def cutout():
    """从 796x1195 立绘抠出人物：边缘泛洪 + 头部保护 + 保留最大连通域 + 轻微羽化。"""
    im = Image.open(SRC).convert("RGB")
    w, h = im.size
    px = im.load()
    head_mask = Image.new("L", (w, h), 0)
    hd = ImageDraw.Draw(head_mask)
    for poly in PROTECT_POLYS:
        hd.polygon(poly, fill=255)
    hm = head_mask.load()
    vis = [[False] * w for _ in range(h)]
    q = collections.deque()
    for x in range(w):
        for y in (0, h - 1):
            if not hm[x, y] and not vis[y][x] and _is_bg(px[x, y], x, y):
                vis[y][x] = True
                q.append((x, y))
    for y in range(h):
        for x in (0, w - 1):
            if not hm[x, y] and not vis[y][x] and _is_bg(px[x, y], x, y):
                vis[y][x] = True
                q.append((x, y))
    while q:
        x, y = q.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < w and 0 <= ny < h and not hm[nx, ny] and not vis[ny][nx] and _is_bg(px[nx, ny], nx, ny):
                vis[ny][nx] = True
                q.append((nx, ny))

    # 保留最大连通域（人物主体）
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
    # 头部保护区内强制保留（含黑发、白色耳尖与面部）
    for y in range(h):
        for x in range(w):
            if hm[x, y]:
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
    """圆形领袖头像：猫耳面部特写 + 红灰径向渐变底衬 + 圆形蒙版。"""
    head = cut.crop((285, 60, 595, 370)).convert("RGBA")
    head = head.resize((232, 232), Image.LANCZOS)

    master = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    disc = Image.new("RGBA", (232, 232), (0, 0, 0, 0))
    dp = disc.load()
    for y in range(232):
        for x in range(232):
            d = math.hypot(x - 116, y - 116) / 116
            t = max(0, 1 - d)
            r = int(GRAY_DK[0] + (RED[0] - GRAY_DK[0]) * t)
            g = int(GRAY_DK[1] + (RED[1] - GRAY_DK[1]) * t)
            b = int(GRAY_DK[2] + (RED[2] - GRAY_DK[2]) * t)
            dp[x, y] = (r, g, b, 255)
    disc.putalpha(circle_mask(232))
    master.alpha_composite(disc, (12, 12))
    head.putalpha(circle_mask(232))
    master.alpha_composite(head, (12, 12))

    for size in ICON_SIZES:
        img = master.resize((size, size), Image.LANCZOS)
        save(f"ICON_LEADER_NEKO{size}", img)
    return master


def place_bottom(canvas, fg, margin=0):
    canvas.alpha_composite(fg, ((canvas.width - fg.width) // 2, canvas.height - fg.height - margin))


def make_halfbody(cut):
    """外交界面半身立绘 512x1024 带透明，人物居中、底部对齐。"""
    body = cut.crop((170, 30, 730, 730))
    scale = 512 / body.width
    body = body.resize((512, int(body.height * scale)), Image.LANCZOS)
    canvas = Image.new("RGBA", (512, 1024), (0, 0, 0, 0))
    place_bottom(canvas, body, 0)
    save("FALLBACK_NEUTRAL_NEKO", canvas)
    return canvas


def analytic_background(w, h, scale=1.0, ox=0.0, oy=0.0):
    """与原图同构的解析背景：左上斜纹碳纤 + 浅灰底（源坐标经 scale/ox/oy 变换）。"""
    canvas = Image.new("RGBA", (w, h), (232, 232, 232, 255))
    cp = canvas.load()
    for y in range(h):
        sy = (y - oy) / scale
        diag = DIAG_A - DIAG_B * sy          # 源坐标斜线位置
        dx = diag * scale + ox               # 画布坐标斜线位置
        g = 232 if sy < 950 else 239
        for x in range(w):
            if x < dx:
                sx = (x - ox) / scale
                v = 30 + int(4 * math.sin((sx + sy) * 0.25))
                cp[x, y] = (v, v, v, 255)
            else:
                cp[x, y] = (g, g, g, 255)
    return canvas


def make_frontend(cut):
    """开局领袖选择立绘 768x1024。

    游戏前端实际只显示纹理左侧约 x∈[16,530]（纵向全高）的窄幅窗口，
    因此把人物整体左移并适度缩放，让猫耳到靴子完整落在该窗口内；
    尾巴允许探出画面左侧，优先保证人体完整。背景用解析斜纹/浅灰重建，
    避免原图左侧红色半圆 UI 标签进入游戏。
    """
    scale, ox, oy = 0.72, -30, 20
    canvas = analytic_background(768, 1024, scale, ox, oy)
    art = cut.resize((int(cut.width * scale), int(cut.height * scale)), Image.LANCZOS)
    canvas.alpha_composite(art, (ox, oy))

    glow = Image.new("RGBA", (768, 1024), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((60, 40, 520, 500), fill=(RED_LT[0], RED_LT[1], RED_LT[2], 30))
    glow = glow.filter(ImageFilter.GaussianBlur(70))
    canvas.alpha_composite(glow)
    save("LEADER_NEKO_PORTRAIT_FRONTEND", canvas)
    return canvas


def poster_background(w, h, x0=0, dark_left=True, left_ratio=0.45, dark_alpha=110):
    """横版场景：用红色「NEKOM...」海报满幅裁切，左侧可选暗化保证外交文本可读。"""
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
            gd.line((x, 0, x, h), fill=(22, 20, 22, a))
        out = Image.alpha_composite(out, grad)
    return out


def make_backgrounds(cut):
    dip = poster_background(1280, 1000, x0=0, dark_left=True, left_ratio=0.45, dark_alpha=110)
    save("LEADER_NEKO_BACKGROUND", dip)
    load = poster_background(1920, 1080, x0=18, dark_left=False)
    save("LEADER_NEKO_BACKGROUND_LOAD", load)

    # 载入画面领袖前景 1024x1024，底部贴边（新横版背景自带人物，另存全透明占位防重影）
    fg = cut.resize((int(cut.width * 1024 / cut.height), 1024), Image.LANCZOS)
    canvas = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    place_bottom(canvas, fg, 0)
    save("LEADER_NEKO_NEUTRAL", canvas)
    empty = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    save("LEADER_NEKO_NEUTRAL_EMPTY", empty)
    return dip, load, canvas


def write_xml():
    lines = ['<IconTextureAtlases>']
    for size in ICON_SIZES:
        lines.append(f'  <Row Name="ICON_ATLAS_LEADER_NEKO" IconSize="{size}" '
                     f'IconsPerRow="1" IconsPerColumn="1" Filename="ICON_LEADER_NEKO{size}.dds"/>')
    lines.append('</IconTextureAtlases>')
    lines.append('<IconDefinitions>')
    lines.append('  <Row Name="ICON_LEADER_NEKO" Atlas="ICON_ATLAS_LEADER_NEKO" Index="0"/>')
    lines.append('</IconDefinitions>')
    with open(os.path.join(OUT, "Icons_LeaderNeko.xml"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def preview(icon, half, front, dip, load, neutral):
    W, H = 1400, 1540
    bg = Image.new("RGB", (W, H), (24, 23, 31))
    d = ImageDraw.Draw(bg)
    ft, fs, fsm = font(28), font(18), font(14)
    d.text((40, 24), "猫宫·又奈 · 领袖美术资源效果预览（红灰配色）", fill=(245, 240, 250), font=ft)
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

    panel((40, 110, 960, 410), "① 圆形领袖头像（ICON_LEADER_NEKO ×7 档，按真实像素尺寸）")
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
    d.text((60, 930), "FALLBACK_NEUTRAL_NEKO", fill=(150, 145, 165), font=fsm)

    panel((400, 432, 760, 962), "③ 开局选择立绘 768×1024（去 UI 标签）")
    fe = front.resize((270, 360), Image.LANCZOS)
    bg.paste(fe.convert("RGB"), (445, 490))
    d.text((420, 930), "LEADER_NEKO_PORTRAIT_FRONTEND", fill=(150, 145, 165), font=fsm)

    panel((780, 432, 1360, 962), "④ 外交背景 1280×1000（左侧暗化留白给文本）")
    db = dip.resize((540, 422), Image.LANCZOS)
    bg.paste(db.convert("RGB"), (800, 485))
    d.text((800, 930), "LEADER_NEKO_BACKGROUND", fill=(150, 145, 165), font=fsm)

    panel((40, 984, 1360, 1470), "⑤ 载入背景 1920×1080")
    lb = load.resize((800, 450), Image.LANCZOS)
    bg.paste(lb.convert("RGB"), (460, 1010))
    d.text((60, 1430), "LEADER_NEKO_BACKGROUND_LOAD", fill=(150, 145, 165), font=fsm)

    d.text((40, 1480), "输出目录：Textures\\  |  格式：无压缩 ABGR8 DDS（2 的幂档位带 mipmap）  |  Icons_LeaderNeko.xml 含 7 档头像定义",
           fill=(140, 135, 155), font=fs)
    d.text((40, 1502), "配色：红灰（COLOR_GH_RED / COLOR_GH_GRAY）  |  背景自带人物，载入画面请用 LEADER_NEKO_NEUTRAL_EMPTY 避免前景重影",
           fill=(140, 135, 155), font=fs)
    bg.save(os.path.join(OUT, "效果预览_猫宫又奈.png"))


def main():
    cut = cutout()
    cut.save(os.path.join(OUT, "猫宫又奈_透明抠图.png"))
    icon = make_leader_icons(cut)
    half = make_halfbody(cut)
    front = make_frontend(cut)
    dip, load, neutral = make_backgrounds(cut)
    write_xml()
    preview(icon, half, front, dip, load, neutral)
    names = ["ICON_LEADER_NEKO%d" % s for s in ICON_SIZES] + [
        "FALLBACK_NEUTRAL_NEKO", "LEADER_NEKO_PORTRAIT_FRONTEND", "LEADER_NEKO_BACKGROUND",
        "LEADER_NEKO_BACKGROUND_LOAD", "LEADER_NEKO_NEUTRAL", "LEADER_NEKO_NEUTRAL_EMPTY"]
    print("done, new textures:", len(names), "total dds:", len([f for f in os.listdir(TEX) if f.endswith(".dds")]))


if __name__ == "__main__":
    main()
