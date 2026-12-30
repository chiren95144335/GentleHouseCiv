# -*- coding: utf-8 -*-
"""安比·德玛拉（Anby Demara）：圆形头像 / 半身立绘 / 竖版全身 / 横版场景，文明6全套贴图。
配色方案：青柠绿黑（对应 image#1 海报与安比角色色）。源图：立绘 957x1192，横版场景 1318x729。
"""
import os
import math
import collections
from PIL import Image, ImageDraw, ImageFilter
from build_emblem import write_dds, font

SRC = r"C:\Users\86150\.workbuddy\clipboard-images\clipboard-2026-12-26T08-26-01-002Z-23e8362d.jpg"
SRC_BG = r"C:\Users\86150\.workbuddy\clipboard-images\clipboard-2026-12-26T08-26-00-999Z-f62432eb.jpg"
OUT = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(OUT, "Textures")
os.makedirs(TEX, exist_ok=True)
ICON_SIZES = [32, 45, 50, 55, 64, 80, 256]

# 青柠绿黑配色（与 PlayerColors 的 COLOR_GH_GREEN / COLOR_GH_BLACK 一致）
GREEN = (180, 215, 30)
GREEN_LT = (216, 242, 21)
GREEN_DK = (43, 103, 33)
BLACK = (26, 22, 26)
CHARCOAL = (52, 44, 50)


# 白发/头部保护多边形：白色短发与浅灰底颜色接近，不能被泛洪当成背景吃掉
HEAD_POLY = [
    (650, 20), (680, 24), (710, 38), (735, 52), (755, 80), (770, 110),
    (788, 138), (794, 158), (788, 176), (770, 186), (752, 184), (742, 198),
    (725, 208), (710, 202), (692, 218), (670, 230), (642, 232), (616, 218),
    (594, 204), (576, 186), (562, 166), (556, 146), (556, 120), (566, 92),
    (584, 64), (604, 44), (625, 30),
]


def _is_bg(c, x, y):
    """判断是否属于立绘背景：斜纹深灰 / 浅灰底 / 左侧绿色角色介绍标签。"""
    r, g, b = c[:3]
    mx, mn = max(r, g, b), min(r, g, b)
    avg = (r + g + b) / 3
    # 左侧绿色圆角标签及其上的黑字（人物长剑起点在 y>460，互不重叠）
    if x < 230 and 60 <= y <= 460:
        if (r >= 140 and g >= 160 and b <= 150 and (g - b) >= 45):
            return True
        if (mx - mn) <= 14 and avg <= 62:
            return True
    # 浅灰/白底（y≈950 上下分别为 232 与 239）
    if (mx - mn) <= 12 and avg >= 205:
        return True
    # 左上斜纹深灰侧（斜线约 x = 800 - 0.9*y，向右多留 22px 吃掉斜线边缘暗带）
    if x < 800 - 0.9 * y + 22 and (mx - mn) <= 14 and 15 <= avg <= 62:
        return True
    return False


def cutout():
    """从 957x1192 立绘抠出人物：边缘泛洪 + 头部保护 + 保留最大连通域 + 轻微羽化。"""
    im = Image.open(SRC).convert("RGB")
    w, h = im.size
    px = im.load()
    head_mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(head_mask).polygon(HEAD_POLY, fill=255)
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
    # 头部保护区内强制保留（含白发高光、发带与面部）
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
    """圆形领袖头像：白发头部特写 + 青柠绿黑径向渐变底衬 + 圆形蒙版。"""
    head = cut.crop((525, 0, 805, 280)).convert("RGBA")
    head = head.resize((232, 232), Image.LANCZOS)

    master = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    disc = Image.new("RGBA", (232, 232), (0, 0, 0, 0))
    dp = disc.load()
    for y in range(232):
        for x in range(232):
            d = math.hypot(x - 116, y - 116) / 116
            t = max(0, 1 - d)
            r = int(BLACK[0] + (GREEN[0] - BLACK[0]) * t)
            g = int(BLACK[1] + (GREEN[1] - BLACK[1]) * t)
            b = int(BLACK[2] + (GREEN[2] - BLACK[2]) * t)
            dp[x, y] = (r, g, b, 255)
    disc.putalpha(circle_mask(232))
    master.alpha_composite(disc, (12, 12))
    head.putalpha(circle_mask(232))
    master.alpha_composite(head, (12, 12))

    for size in ICON_SIZES:
        img = master.resize((size, size), Image.LANCZOS)
        save(f"ICON_LEADER_ANBY{size}", img)
    return master


def place_bottom(canvas, fg, margin=0):
    canvas.alpha_composite(fg, ((canvas.width - fg.width) // 2, canvas.height - fg.height - margin))


def make_halfbody(cut):
    """外交界面半身立绘 512x1024 带透明，人物居中、底部对齐。"""
    body = cut.crop((350, 0, 930, 700))
    scale = 512 / body.width
    body = body.resize((512, int(body.height * scale)), Image.LANCZOS)
    canvas = Image.new("RGBA", (512, 1024), (0, 0, 0, 0))
    place_bottom(canvas, body, 0)
    save("FALLBACK_NEUTRAL_ANBY", canvas)
    return canvas


def clean_pill(src):
    """抹除立绘左侧「角色介绍 / CHARACTER 02」绿色 UI 标签，补回斜纹深灰底。"""
    out = src.convert("RGB")
    px = out.load()
    for y in range(80, 450):
        for x in range(0, 215):
            # 整块抹除圆角标签与黑字，补回斜纹暗部纹理
            v = 30 + int(4 * math.sin((x + y) * 0.25))
            px[x, y] = (v, v, v)
    return out.convert("RGBA")


def make_frontend(cut):
    """开局领袖选择立绘 768x1024。

    游戏前端实际只显示纹理左侧约 x∈[16,530]（纵向全高）的窄幅窗口，
    因此把人物整体左移并适度放大，让头到靴完整落在该窗口内；
    长剑允许伸出画面左侧，优先保证人体完整。
    """
    src = clean_pill(Image.open(SRC))
    scale = 0.79
    ox, oy = -226, 27
    nw, nh = int(src.width * scale), int(src.height * scale)
    art = src.resize((nw, nh), Image.LANCZOS)

    # 与原图同构的斜纹深灰 + 浅灰底，补齐画布右侧/边缘
    canvas = Image.new("RGBA", (768, 1024), (232, 232, 232, 255))
    cp = canvas.load()
    for y in range(1024):
        diag = 430.3 - 0.9 * y
        g = 232 if y < 738 else 239
        for x in range(768):
            if x < diag:
                v = 30 + int(4 * math.sin((x + y) * 0.25))
                cp[x, y] = (v, v, v, 255)
            else:
                cp[x, y] = (g, g, g, 255)
    canvas.paste(art, (ox, oy))

    glow = Image.new("RGBA", (768, 1024), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((80, 60, 500, 480), fill=(GREEN_LT[0], GREEN_LT[1], GREEN_LT[2], 34))
    glow = glow.filter(ImageFilter.GaussianBlur(70))
    canvas.alpha_composite(glow)
    save("LEADER_ANBY_PORTRAIT_FRONTEND", canvas)
    return canvas


def poster_background(w, h, x0=0, dark_left=True, left_ratio=0.5, dark_alpha=150):
    """横版场景：用青柠绿黑「ANBY」海报满幅裁切，左侧可选暗化保证外交文本可读。"""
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
            gd.line((x, 0, x, h), fill=(14, 28, 8, a))
        out = Image.alpha_composite(out, grad)
    return out


def make_backgrounds(cut):
    dip = poster_background(1280, 1000, x0=0, dark_left=True, left_ratio=0.50, dark_alpha=150)
    save("LEADER_ANBY_BACKGROUND", dip)
    load = poster_background(1920, 1080, x0=0, dark_left=False)
    save("LEADER_ANBY_BACKGROUND_LOAD", load)

    # 载入画面领袖前景 1024x1024，底部贴边（新横版背景自带人物，另存全透明占位防重影）
    fg = cut.resize((int(cut.width * 1024 / cut.height), 1024), Image.LANCZOS)
    canvas = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    place_bottom(canvas, fg, 0)
    save("LEADER_ANBY_NEUTRAL", canvas)
    empty = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    save("LEADER_ANBY_NEUTRAL_EMPTY", empty)
    return dip, load, canvas


def write_xml():
    lines = ['<IconTextureAtlases>']
    for size in ICON_SIZES:
        lines.append(f'  <Row Name="ICON_ATLAS_LEADER_ANBY" IconSize="{size}" '
                     f'IconsPerRow="1" IconsPerColumn="1" Filename="ICON_LEADER_ANBY{size}.dds"/>')
    lines.append('</IconTextureAtlases>')
    lines.append('<IconDefinitions>')
    lines.append('  <Row Name="ICON_LEADER_ANBY" Atlas="ICON_ATLAS_LEADER_ANBY" Index="0"/>')
    lines.append('</IconDefinitions>')
    with open(os.path.join(OUT, "Icons_LeaderAnby.xml"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def preview(icon, half, front, dip, load, neutral):
    W, H = 1400, 1540
    bg = Image.new("RGB", (W, H), (24, 23, 31))
    d = ImageDraw.Draw(bg)
    ft, fs, fsm = font(28), font(18), font(14)
    d.text((40, 24), "安比·德玛拉 · 领袖美术资源效果预览（青柠绿黑配色）", fill=(245, 240, 250), font=ft)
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

    panel((40, 110, 960, 410), "① 圆形领袖头像（ICON_LEADER_ANBY ×7 档，按真实像素尺寸）")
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
    d.text((60, 930), "FALLBACK_NEUTRAL_ANBY", fill=(150, 145, 165), font=fsm)

    panel((400, 432, 760, 962), "③ 开局选择立绘 768×1024（去 UI 标签）")
    fe = front.resize((270, 360), Image.LANCZOS)
    bg.paste(fe.convert("RGB"), (445, 490))
    d.text((420, 930), "LEADER_ANBY_PORTRAIT_FRONTEND", fill=(150, 145, 165), font=fsm)

    panel((780, 432, 1360, 962), "④ 外交背景 1280×1000（左侧暗化留白给文本）")
    db = dip.resize((540, 422), Image.LANCZOS)
    bg.paste(db.convert("RGB"), (800, 485))
    d.text((800, 930), "LEADER_ANBY_BACKGROUND", fill=(150, 145, 165), font=fsm)

    panel((40, 984, 1360, 1470), "⑤ 载入背景 1920×1080")
    lb = load.resize((800, 450), Image.LANCZOS)
    bg.paste(lb.convert("RGB"), (460, 1010))
    d.text((60, 1430), "LEADER_ANBY_BACKGROUND_LOAD", fill=(150, 145, 165), font=fsm)

    d.text((40, 1480), "输出目录：Textures\\  |  格式：无压缩 ABGR8 DDS（2 的幂档位带 mipmap）  |  Icons_LeaderAnby.xml 含 7 档头像定义",
           fill=(140, 135, 155), font=fs)
    d.text((40, 1502), "配色：青柠绿黑（COLOR_GH_GREEN / COLOR_GH_BLACK）  |  背景自带人物，载入画面请用 LEADER_ANBY_NEUTRAL_EMPTY 避免前景重影",
           fill=(140, 135, 155), font=fs)
    bg.save(os.path.join(OUT, "效果预览_安比.png"))


def main():
    cut = cutout()
    cut.save(os.path.join(OUT, "安比_透明抠图.png"))
    icon = make_leader_icons(cut)
    half = make_halfbody(cut)
    front = make_frontend(cut)
    dip, load, neutral = make_backgrounds(cut)
    write_xml()
    preview(icon, half, front, dip, load, neutral)
    print("done, dds files:", len([f for f in os.listdir(TEX) if f.endswith(".dds")]))


if __name__ == "__main__":
    main()
