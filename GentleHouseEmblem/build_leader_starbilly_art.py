# -*- coding: utf-8 -*-
"""星徽·比利·奇德（Starlight - Billy Kid）：文明6领袖全套贴图。

配色：朱红黑（COLOR_GH_SCARLET #E04229 / COLOR_GH_BLACK）。
与旧比利·奇德的红黑（COLOR_GH_RED #D62828）使用不同主色。
输出：GentleHouseEmblem/Textures 下的 13 组 PNG + DDS（ABGR8 无压缩）。
"""
from collections import deque
import math
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont
from build_emblem import write_dds

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(__file__).resolve().parent
SOURCES = ROOT / "LeaderArtReview" / "sources"
TEX = OUT / "Textures"
OUT.mkdir(exist_ok=True)
TEX.mkdir(exist_ok=True)

SRC_PORTRAIT = SOURCES / "portrait.png"
SRC_POSTER = SOURCES / "poster.png"
ICON_SIZES = [32, 45, 50, 55, 64, 80, 256]

# 白毛 / 深灰机械 / 红围巾 / 紫灰阴影的主题色。
CHARCOAL = (24, 22, 30)
CHARCOAL_2 = (37, 33, 49)
SCARLET = (224, 66, 41)       # COLOR_GH_SCARLET，旧比利是 214,40,40
SCARLET_LT = (246, 120, 88)
SCARLET_DK = (154, 38, 32)
VIOLET = (153, 119, 184)
IVORY = (241, 237, 230)
MUTED = (168, 160, 181)
PANEL = (35, 32, 46)
OUTLINE = (75, 66, 92)


def font(size, bold=False):
    if bold:
        paths = [r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\msyh.ttc",
                 r"C:\Windows\Fonts\simhei.ttf", r"C:\Windows\Fonts\arial.ttf"]
    else:
        paths = [r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf",
                 r"C:\Windows\Fonts\arial.ttf"]
    for path in paths:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


# ---------------------------------------------------------------------------
# 1. 透明抠图
# ---------------------------------------------------------------------------
def make_cutout():
    """从 757x1302 立绘中抠出人物；只去除已知的平面背景，不做生成式重绘。"""
    im = Image.open(SRC_PORTRAIT).convert("RGB")
    w, h = im.size
    px = im.load()

    def is_bg(rgb, x, y):
        r, g, b = rgb
        mx, mn = max(r, g, b), min(r, g, b)
        avg = (r + g + b) / 3
        chroma = mx - mn
        # 顶部黑色截图栏（连枪尖一起裁掉约 35px，不影响构图）。
        if y < 35:
            return True
        # 左侧红色半圆 UI 标签。
        if x < 58 and 165 <= y <= 345 and r >= 130 and r - g >= 45 and r - b >= 40:
            return True
        # 浅灰底只有两种纯色平涂：232 与 239。
        # 收窄容差，避免把白毛/白甲的阴影高光一起吃掉。
        if chroma <= 5 and (abs(avg - 232) <= 3 or abs(avg - 239) <= 3):
            return True
        # 左上深色斜纹区：只接受 21~37 的窄亮度带，枪身中灰不会被误删。
        # 斜线边界由干净行拟合：x ≈ 714 - 0.885*y。
        if x < 714 - 0.885 * y + 22 and chroma <= 3 and 21 <= avg <= 37:
            return True
        return False

    vis = [[False] * w for _ in range(h)]
    q = deque()

    def seed(x, y):
        if not vis[y][x] and is_bg(px[x, y], x, y):
            vis[y][x] = True
            q.append((x, y))

    for x in range(w):
        seed(x, 0)
        seed(x, h - 1)
    for y in range(h):
        seed(0, y)
        seed(w - 1, y)
    # 红色 UI 标签边缘有抗锯齿，额外从范围内部播种。
    for y in range(168, 343):
        for x in range(min(60, w)):
            seed(x, y)
    # 被服装轮廓完全包围的背景口袋，限定矩形内只按精确底色播种。
    hole_rois = [
        (610, 300, 678, 500),   # 右前臂与背包/盾牌之间的浅色空隙
        (55, 440, 260, 670),    # 左侧飘带环中露出的深色斜纹底
        (170, 620, 265, 760),   # 细飘带之间的浅灰空隙
        (255, 450, 322, 570),   # 左侧飘带与腰之间的浅灰空隙
    ]
    for x0, y0, x1, y1 in hole_rois:
        for y in range(y0, min(y1, h)):
            for x in range(x0, min(x1, w)):
                seed(x, y)

    while q:
        x, y = q.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if (0 <= nx < w and 0 <= ny < h and not vis[ny][nx]
                    and is_bg(px[nx, ny], nx, ny)):
                vis[ny][nx] = True
                q.append((nx, ny))

    # 保留最大连通域，清掉斜纹上被误认作前景的孤立小点。
    seen = [[False] * w for _ in range(h)]
    best = []
    for y in range(h):
        for x in range(w):
            if vis[y][x] or seen[y][x]:
                continue
            comp = []
            dq = deque([(x, y)])
            seen[y][x] = True
            while dq:
                cx, cy = dq.popleft()
                comp.append((cx, cy))
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = cx + dx, cy + dy
                    if 0 <= nx < w and 0 <= ny < h and not vis[ny][nx] and not seen[ny][nx]:
                        seen[ny][nx] = True
                        dq.append((nx, ny))
            if len(comp) > len(best):
                best = comp

    keep = Image.new("L", (w, h), 0)
    kp = keep.load()
    for x, y in best:
        kp[x, y] = 255
    alpha = keep.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.6))
    ad = ImageDraw.Draw(alpha)
    ad.rectangle((0, 0, w - 1, 35), fill=0)
    # 腐蚀后再做一次最大轮廓筛选。这样连接已经变细、实际悬浮在背景上的
    # 小毛尖/亮点不会作为孤立碎片留在深色背景上；正常主体与飘带不受影响。
    binary = alpha.point(lambda v: 255 if v > 96 else 0)
    seen2 = [[False] * w for _ in range(h)]
    bp = binary.load()
    best2 = []
    for y in range(h):
        for x in range(w):
            if seen2[y][x] or bp[x, y] == 0:
                continue
            comp = []
            dq = deque([(x, y)])
            seen2[y][x] = True
            while dq:
                cx, cy = dq.popleft()
                comp.append((cx, cy))
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = cx + dx, cy + dy
                    if 0 <= nx < w and 0 <= ny < h and not seen2[ny][nx] and bp[nx, ny]:
                        seen2[ny][nx] = True
                        dq.append((nx, ny))
            if len(comp) > len(best2):
                best2 = comp
    clean = Image.new("L", (w, h), 0)
    cp = clean.load()
    for x, y in best2:
        cp[x, y] = 255
    alpha = ImageChops.multiply(alpha, clean)
    out = im.convert("RGBA")
    out.putalpha(alpha)
    return out


def save(name, img, also_png=True):
    write_dds(img.convert("RGBA"), str(TEX / (name + ".dds")))
    if also_png:
        img.convert("RGBA").save(TEX / (name + ".png"))


# ---------------------------------------------------------------------------
# 2. 圆形头像（7 档）
# ---------------------------------------------------------------------------
def circle_mask(size):
    m = Image.new("L", (size, size), 0)
    ImageDraw.Draw(m).ellipse((1, 1, size - 2, size - 2), fill=255)
    return m


def make_icons(cut):
    # 350px 头部特写：面罩、白毛、红围巾都能在圆形里读到。
    # 370px 头部特写：避开左侧枪口，保留完整白毛、面罩与右肩标。
    head = cut.crop((225, 50, 595, 420)).convert("RGBA").resize((232, 232), Image.LANCZOS)
    inner, outer = SCARLET, (31, 25, 40)
    master = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    disc = Image.new("RGBA", (232, 232), (0, 0, 0, 0))
    dp = disc.load()
    for y in range(232):
        for x in range(232):
            d = min(1.0, math.hypot(x - 116, y - 116) / 116)
            t = max(0.0, 1.0 - d) ** 0.8
            r = int(outer[0] + (inner[0] - outer[0]) * t)
            g = int(outer[1] + (inner[1] - outer[1]) * t)
            b = int(outer[2] + (inner[2] - outer[2]) * t)
            dp[x, y] = (r, g, b, 255)
    disc.putalpha(circle_mask(232))
    master.alpha_composite(disc, (12, 12))
    head.putalpha(circle_mask(232))
    master.alpha_composite(head, (12, 12))

    sizes = {}
    for size in ICON_SIZES:
        img = master.resize((size, size), Image.LANCZOS)
        save(f"ICON_LEADER_STARBILLY{size}", img)
        sizes[size] = img
    return master, sizes


# ---------------------------------------------------------------------------
# 3. 透明半身立绘 / 前端立绘
# ---------------------------------------------------------------------------
def make_halfbody(cut):
    """512x1024 透明外交/半身立绘：截取枪尖、头肩、腰部与上腿，底部贴齐。"""
    body = cut.crop((108, 35, 712, 760)).convert("RGBA")
    scale = 512 / body.width
    body = body.resize((512, int(round(body.height * scale))), Image.LANCZOS)
    canvas = Image.new("RGBA", (512, 1024), (0, 0, 0, 0))
    canvas.alpha_composite(body, ((canvas.width - body.width) // 2, canvas.height - body.height))
    return canvas


def source_background(w, h, scale, ox, oy):
    """按源图坐标重建无 UI 的斜纹深灰 + 浅灰底，供前端立绘使用。"""
    canvas = Image.new("RGBA", (w, h), (232, 232, 232, 255))
    cp = canvas.load()
    for y in range(h):
        sy = (y - oy) / scale
        boundary = ox + scale * (714 - 0.885 * sy)
        # 把原图浅灰底在 y≈1000 的硬切换改为平滑过渡，避免成品中出现横线。
        if sy <= 910:
            g = 232
        elif sy >= 1040:
            g = 239
        else:
            g = int(round(232 + 7 * (sy - 910) / 130))
        for x in range(w):
            sx = (x - ox) / scale
            if x < boundary:
                v = 30 + int(4 * math.sin((sx + sy) * 0.25))
                cp[x, y] = (v, v, v, 255)
            else:
                cp[x, y] = (g, g, g, 255)
    return canvas


def make_frontend(cut):
    """768x1024 开局选择立绘，人物完整落进游戏实际可见的左侧窄窗。"""
    scale, ox, oy = 0.735, 18, 70
    canvas = source_background(768, 1024, scale, ox, oy)
    art = cut.resize((int(cut.width * scale), int(cut.height * scale)), Image.LANCZOS)
    # 头部坐标约 (398, 215)，在暗底上加一点很轻的猩红光晕。
    hx, hy = ox + 398 * scale, oy + 215 * scale
    glow = Image.new("RGBA", (768, 1024), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((hx - 225, hy - 170, hx + 210, hy + 215),
               fill=(SCARLET_LT[0], SCARLET_LT[1], SCARLET_LT[2], 24))
    glow = glow.filter(ImageFilter.GaussianBlur(68))
    canvas.alpha_composite(glow)
    canvas.alpha_composite(art, (ox, oy))
    return canvas


# ---------------------------------------------------------------------------
# 4. 横版海报：外交背景 / 载入背景
# ---------------------------------------------------------------------------
def vignette(out, strength):
    w, h = out.size
    mask = Image.new("L", (w, h), 255)
    md = ImageDraw.Draw(mask)
    md.ellipse((-int(w * .20), -int(h * .28), int(w * 1.20), int(h * 1.26)), fill=0)
    mask = mask.filter(ImageFilter.GaussianBlur(max(w, h) * 0.11))
    mask = mask.point(lambda v: int(v * strength / 255))
    dark = Image.new("RGBA", (w, h), (9, 7, 13, 255))
    dark.putalpha(mask)
    return Image.alpha_composite(out, dark)


def stamp_credit(out, font_size):
    """在背景左下角压入历代计划约定的版权文字。"""
    text = "STARLIGHT - BILLY KID"
    layer = Image.new("RGBA", out.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    f = font(font_size)
    x, y = 34, out.height - font_size - 34
    d.text((x + 2, y + 2), text, font=f, fill=(0, 0, 0, 190))
    d.text((x, y), text, font=f, fill=(246, 229, 221, 210))
    return Image.alpha_composite(out, layer)


def poster_background(w, h, x0=None, dark_left=False, left_ratio=.49, dark_alpha=160):
    art = Image.open(SRC_POSTER).convert("RGB")
    art = ImageEnhance.Contrast(art).enhance(1.035)
    art = ImageEnhance.Color(art).enhance(1.035)
    scale = max(w / art.width, h / art.height)
    nw, nh = int(art.width * scale), int(art.height * scale)
    art = art.resize((nw, nh), Image.LANCZOS)
    if x0 is None:
        x0 = (nw - w) // 2
    x0 = max(0, min(nw - w, x0))
    y0 = (nh - h) // 2
    out = art.crop((x0, y0, x0 + w, y0 + h)).convert("RGBA")
    out = vignette(out, 62 if dark_left else 38)
    if dark_left:
        grad = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        gd = ImageDraw.Draw(grad)
        span = int(w * left_ratio)
        for x in range(span):
            a = int(dark_alpha * (1 - x / span) ** 1.35)
            gd.line((x, 0, x, h), fill=(17, 9, 16, a))
        out = Image.alpha_composite(out, grad)
    out = stamp_credit(out, 22 if w <= 1280 else 30)
    return out


# ---------------------------------------------------------------------------
# 5. 预览板与校验图
# ---------------------------------------------------------------------------
def checker(width, height=None, cell=14):
    height = height or width
    board = Image.new("RGBA", (width, height), (32, 30, 42, 255))
    d = ImageDraw.Draw(board)
    for y in range(0, height, cell):
        for x in range(0, width, cell):
            if (x // cell + y // cell) % 2:
                d.rectangle((x, y, x + cell - 1, y + cell - 1), fill=(58, 53, 75, 255))
    return board


def make_sheet(icon_master, icon_sizes, cutout, half, front, dip, load):
    W, H = 1500, 1720
    bg = Image.new("RGB", (W, H), (19, 18, 26))
    d = ImageDraw.Draw(bg)
    # 顶部极淡的主题色光。
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((820, -360, 1680, 260), fill=(130, 36, 62, 80))
    gd.ellipse((-300, -420, 720, 250), fill=(79, 58, 118, 68))
    bg = Image.alpha_composite(bg.convert("RGBA"), glow.filter(ImageFilter.GaussianBlur(110))).convert("RGB")
    d = ImageDraw.Draw(bg)

    ft, fs, fsm, fmini = font(32, True), font(18), font(14), font(12)
    d.text((38, 24), "星徽·比利·奇德 · 文明6领袖美术资源效果预览", fill=IVORY, font=ft)
    d.text((39, 70), "朱红 / 深黑 / 紫灰阴影  ·  透明抠图 + 头像 + 立绘 + 背景  ·  13 组 DDS / PNG",
           fill=MUTED, font=fs)
    d.rounded_rectangle((1200, 28, 1464, 64), radius=18, fill=(59, 30, 42), outline=(137, 62, 78), width=2)
    d.text((1222, 36), "STARLIGHT  ·  BILLY KID", fill=(239, 191, 193), font=fmini)
    d.line((38, 102, 1464, 102), fill=(84, 56, 82), width=1)

    def panel(box, title, sub=""):
        x0, y0, x1, y1 = box
        d.rounded_rectangle(box, radius=14, fill=PANEL, outline=OUTLINE, width=2)
        d.text((x0 + 18, y0 + 12), title, fill=(238, 230, 242), font=fs)
        if sub:
            tw = d.textlength(title, font=fs)
            d.text((x0 + 28 + tw, y0 + 16), sub, fill=(152, 144, 168), font=fsm)

    # ① 头像七档
    panel((36, 116, 1036, 472), "① 圆形领袖头像 · 7 档", "32 / 45 / 50 / 55 / 64 / 80 / 256 px")
    x = 66
    for s in [32, 45, 50, 55, 64, 80, 256]:
        shown = min(s, 100)
        tile = checker(112, 112, 12)
        ic = icon_sizes[s].resize((shown, shown), Image.LANCZOS)
        tile.alpha_composite(ic, ((112 - shown) // 2, (112 - shown) // 2))
        bg.paste(tile.convert("RGB"), (x, 174))
        lab = str(s) + ("（缩略）" if s > 100 else "")
        d.text((x + (112 - d.textlength(lab, font=fsm)) / 2, 300), lab, fill=(175, 167, 190), font=fsm)
        x += 126
    d.rounded_rectangle((58, 348, 1014, 448), radius=10, fill=(28, 26, 37), outline=(59, 52, 74), width=1)
    d.text((76, 360), "头像风格", fill=(228, 192, 196), font=fsm)
    d.text((76, 386), "红色径向底衬把白色羽领和面罩的黄色眼睛托出来；灰紫阴影与右臂金属保持一致。", fill=(207, 200, 217), font=fsm)
    d.text((76, 414), "256 主版可直接生成 32–256 的七档图标，不需要逐档重画。", fill=(158, 149, 178), font=fsm)

    # ② 透明抠图
    panel((1054, 116, 1464, 472), "② 透明抠图", "原图 757×1302 → RGBA")
    cw, ch = 164, 282
    tile = checker(cw, ch, 12)
    csmall = cutout.resize((cw, int(cutout.height * cw / cutout.width)), Image.LANCZOS)
    tile.alpha_composite(csmall, (0, max(0, (ch - csmall.height) // 2)))
    bg.paste(tile.convert("RGB"), (1074, 168))
    bullet_x = 1260
    d.text((bullet_x, 170), "已移除", fill=SCARLET_LT, font=fsm)
    for i, line in enumerate(["顶部黑色截图栏", "左侧红色 UI 标签", "深色斜纹与浅灰底", "飘带环内的封闭底色"]):
        d.text((bullet_x, 196 + i * 24), "· " + line, fill=(204, 197, 215), font=fsm)
    d.text((bullet_x, 306), "完整保留", fill=VIOLET, font=fsm)
    for i, line in enumerate(["白色羽领与枪械", "红色围巾和飘带", "机械右臂与腿甲"]):
        d.text((bullet_x, 332 + i * 22), "· " + line, fill=(204, 197, 215), font=fsm)

    # ③④⑤ 第二排
    panel((36, 490, 372, 1012), "③ 半身立绘", "512×1024 · 透明 · 底部贴齐")
    tile = checker(216, 432, 14)
    hsmall = half.resize((216, 432), Image.LANCZOS)
    tile.alpha_composite(hsmall)
    bg.paste(tile.convert("RGB"), (96, 548))

    panel((390, 490, 824, 1012), "④ 开局选择立绘", "768×1024 · 紫线=可见窗边界")
    fw, fh = 346, 461
    fsml = front.resize((fw, fh), Image.LANCZOS)
    bg.paste(fsml.convert("RGB"), (434, 540))
    # 标出实际显示窗口，不改动贴图本身。
    vx = 434 + int(fw * 530 / 768)
    dash = ImageDraw.Draw(bg)
    yy = 540
    while yy < 540 + fh:
        dash.line((vx, yy, vx, min(yy + 10, 540 + fh)), fill=(153, 119, 184), width=1)
        yy += 18

    panel((842, 490, 1464, 1012), "⑤ 外交背景", "1280×1000 · 左侧暗化留给文本")
    dw, dh = 566, 442
    dip_small = dip.resize((dw, dh), Image.LANCZOS)
    bg.paste(dip_small.convert("RGB"), (868, 540))
    d.text((860, 986), "原海报构图不改，左侧加渐变暗层，红黑大字自然融入暗部。", fill=(158, 149, 178), font=fsm)

    # ⑥ 载入背景
    panel((36, 1030, 1464, 1654), "⑥ 载入背景", "1920×1080 · 满幅")
    lw, lh = 960, 540
    load_small = load.resize((lw, lh), Image.LANCZOS)
    bg.paste(load_small.convert("RGB"), (270, 1078))
    d.text((54, 1628), "1920×1080 铺满，保留海报中心人物与红色版式；预览中的 960×540 为展示缩略。", fill=(158, 149, 178), font=fsm)

    # 页脚
    d.line((38, 1668, 1464, 1668), fill=(60, 52, 78), width=1)
    d.text((38, 1680), "输出：GentleHouseEmblem\\Textures  ·  13 组 DDS（ABGR8）+ PNG  ·  配色 COLOR_GH_SCARLET / COLOR_GH_BLACK",
           fill=(143, 135, 161), font=fsm)
    d.text((38, 1700), "背景左下含 “STARLIGHT - BILLY KID” 版权文字  ·  载入画面使用 LEADER_STARBILLY_NEUTRAL_EMPTY，避免前景重影。",
           fill=(143, 135, 161), font=fsm)
    bg.save(OUT / "效果预览_星徽比利.png")
    return bg


def make_edge_check(cutout, half):
    W, H = 1500, 1190
    canvas = Image.new("RGB", (W, H), (19, 18, 26))
    d = ImageDraw.Draw(canvas)
    ft, fs, fsm = font(30, True), font(17), font(13)
    d.text((38, 24), "透明抠图校验 · 浅底 / 深底双环境", fill=IVORY, font=ft)
    d.text((38, 68), "同一张 RGBA 立绘叠加在接近原图的浅灰底与深紫底上，用来检查白毛、枪械、飘带边缘与封闭背景。", fill=MUTED, font=fs)
    img_h = 960
    img_w = int(cutout.width * img_h / cutout.height)
    csmall = cutout.resize((img_w, img_h), Image.LANCZOS)
    for i, (bgcol, title, name) in enumerate([
        ((232, 232, 232), "浅灰底 · 检查白毛与白甲边缘", (34, 30, 30)),
        ((27, 24, 36), "深紫底 · 检查枪身、发梢与飘带轮廓", (225, 217, 235)),
    ]):
        x0 = 36 + i * 724
        d.rounded_rectangle((x0, 110, x0 + 704, H - 34), radius=14, fill=bgcol, outline=(77, 66, 94), width=2)
        d.text((x0 + 24, 132), title, fill=name, font=fs)
        csmall_bg = csmall.copy()
        canvas.paste(csmall_bg, (x0 + (704 - img_w) // 2, 170), csmall_bg)
    canvas.save(OUT / "星徽比利_抠图双底校验.png")
    return canvas


def main():
    cutout = make_cutout()
    cutout.save(OUT / "星徽比利_透明抠图.png")
    icon_master, icon_sizes = make_icons(cutout)
    half = make_halfbody(cutout)
    save("FALLBACK_NEUTRAL_STARBILLY", half)
    front = make_frontend(cutout)
    save("LEADER_STARBILLY_PORTRAIT_FRONTEND", front)
    dip = poster_background(1280, 1000, x0=0, dark_left=True)
    save("LEADER_STARBILLY_BACKGROUND", dip)
    load = poster_background(1920, 1080, x0=None, dark_left=False)
    save("LEADER_STARBILLY_BACKGROUND_LOAD", load)
    # 载入画面的 1024 前景与空占位：与现有脚本保持同一套入口。
    fg = cutout.resize((int(cutout.width * 1024 / cutout.height), 1024), Image.LANCZOS)
    neutral = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    neutral.alpha_composite(fg, ((1024 - fg.width) // 2, 1024 - fg.height))
    save("LEADER_STARBILLY_NEUTRAL", neutral)
    save("LEADER_STARBILLY_NEUTRAL_EMPTY", Image.new("RGBA", (1024, 1024), (0, 0, 0, 0)))

    lines = ["<IconTextureAtlases>"]
    for s in ICON_SIZES:
        lines.append(f'  <Row Name="ICON_ATLAS_LEADER_STARBILLY" IconSize="{s}" '
                     f'IconsPerRow="1" IconsPerColumn="1" Filename="ICON_LEADER_STARBILLY{s}.dds"/>')
    lines.append("</IconTextureAtlases>")
    lines.append("<IconDefinitions>")
    lines.append('  <Row Name="ICON_LEADER_STARBILLY" Atlas="ICON_ATLAS_LEADER_STARBILLY" Index="0"/>')
    lines.append("</IconDefinitions>")
    (OUT / "Icons_LeaderStarBilly.xml").write_text("\n".join(lines) + "\n", encoding="utf-8")

    make_sheet(icon_master, icon_sizes, cutout, half, front, dip, load)
    make_edge_check(cutout, half)
    print("cutout bbox:", cutout.getbbox())
    print("dds total:", len([f for f in TEX.iterdir() if f.suffix == ".dds"]))


if __name__ == "__main__":
    main()
