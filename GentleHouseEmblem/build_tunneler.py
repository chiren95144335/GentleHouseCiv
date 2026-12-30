# -*- coding: utf-8 -*-
"""盗洞客面罩 →《文明6》特色单位图标：精细纯线稿版本。

关键机制：文明6地图上的单位旗帜会用玩家颜色作圆底、把 ICON_UNIT_<Type>
的 Alpha 通道压成深色剪影。因此实心色块一定会糊成一坨黑；只有让图标本身
就是透明底 + 纯线稿，旗帜上才会呈现清晰的黑色线描。

线稿只保留五个元素：头盔轮廓、眼睛、裂纹、贴纸、嘴巴（呼吸器），
其余（躯干、长棍、背包、耳机、侧罐、肩带、WARNING、圆标）全部不要。

精致化手段：4× 超采样 + Catmull-Rom 平滑 + 沿弧长插值的可变宽度笔触
（主轮廓粗、内部细节细、眼梢/裂纹端点收尖），保证 22~32px 下不糊、
256px 下有笔锋层次。
"""
import os
import sys
from PIL import Image, ImageDraw

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
import build_emblem as be

OUT = _HERE
TEX = os.path.join(OUT, "Textures")
PREFIX = "ICON_UNIT_GH_TUNNELER"
UNIT_SIZES = [22, 32, 38, 50, 80, 256]

SS = 4                       # 超采样倍率
CANVAS = 256
INK = (255, 249, 244, 255)   # 暖白线稿（旗帜上取 alpha 变深色，彩色界面下为白线）


def tx(x):
    """原图头部裁切坐标 -> 256 画布坐标（X）。"""
    return 128.0 + (x - 123.0) * 0.92


def ty(y):
    """原图头部裁切坐标 -> 256 画布坐标（Y）。"""
    return 122.0 + (y - 118.0) * 0.92


def P(x, y):
    return (tx(x) * SS, ty(y) * SS)


def catmull_rom(pts, closed=False, steps=24):
    """Catmull-Rom 插值，把少量控制点变成平滑曲线。"""
    n = len(pts)
    if closed:
        seq = [pts[i % n] for i in range(-1, n + 2)]
        count = n
    else:
        seq = [pts[0]] + list(pts) + [pts[-1], pts[-1]]
        count = n - 1
    out = []
    for i in range(count):
        p0, p1, p2, p3 = seq[i], seq[i + 1], seq[i + 2], seq[i + 3]
        for s in range(steps):
            t = s / steps
            t2, t3 = t * t, t * t * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t
                       + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2
                       + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t
                       + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2
                       + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            out.append(P(x, y))
    out.append(P(*pts[-1]) if not closed else out[0])
    return out


def ease(t):
    """两端稍缓的宽度过渡，笔锋更自然。"""
    return t * t * (3 - 2 * t)


def taper(d, pts, w0, w1=None, closed=False, smooth=True):
    """沿弧长插值的可变宽度笔触；w0 起点宽、w1 终点宽（像素，256 画布下）。"""
    if w1 is None:
        w1 = w0
    xy = catmull_rom(pts, closed=closed) if smooth else [P(*p) for p in pts]
    if closed:
        xy = xy + [xy[0]]
    # 累积弧长 -> 归一化 t
    dist = [0.0]
    for i in range(1, len(xy)):
        dist.append(dist[-1] + ((xy[i][0] - xy[i-1][0]) ** 2
                               + (xy[i][1] - xy[i-1][1]) ** 2) ** 0.5)
    total = dist[-1] or 1.0
    prev = None
    for (x, y), dl in zip(xy, dist):
        r = (w0 + (w1 - w0) * ease(dl / total)) * SS / 2.0
        if r <= 0:
            prev = None
            continue
        # 圆点 + 线段连续覆盖，折线拐角处不留断点
        if prev is not None:
            d.line([prev, (x, y)], fill=INK, width=max(1, int(round(r * 2))), joint="curve")
        d.ellipse((x - r, y - r, x + r, y + r), fill=INK)
        prev = (x, y)


def stroke(d, pts, width, closed=False, smooth=True):
    if smooth:
        taper(d, pts, width, width, closed=closed, smooth=True)
    else:
        # 折线：直接画线段 + 圆角，保证拐角实心
        xy = [P(*p) for p in pts]
        if closed:
            xy = xy + [xy[0]]
        w = int(round(width * SS))
        d.line(xy, fill=INK, width=w, joint="curve")
        r = width * SS / 2.0
        for x, y in xy:
            d.ellipse((x - r, y - r, x + r, y + r), fill=INK)


def make_lineart():
    im = Image.new("RGBA", (CANVAS * SS, CANVAS * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    # ---- 1. 头盔轮廓 ----------------------------------------------------
    # 主圆顶：两端收细，中段最粗，形成笔锋
    taper(d, [
        (48, 189), (32, 162), (25, 126), (29, 88), (48, 54),
        (78, 31), (120, 20), (160, 24), (196, 43), (218, 75),
        (226, 115), (219, 157), (201, 188),
    ], 6.5, 11, smooth=True)
    # 下缘短弧：被呼吸器遮住而中段留空，做出层次
    taper(d, [(48, 189), (65, 199), (84, 203)], 6.5, 4, smooth=True)
    taper(d, [(201, 188), (181, 202), (156, 206)], 6.5, 4, smooth=True)
    # 内沿细弧：与外轮廓保持间隙，小尺寸不糊
    taper(d, [(150, 32), (180, 45), (200, 65), (211, 95), (215, 124)],
          2.2, 4.2, smooth=True)

    # ---- 2. 贴纸：左上「7」形折角胶带 -----------------------------------
    stroke(d, [(39, 70), (57, 47), (64, 53), (48, 76)], 5.2, closed=True, smooth=False)
    stroke(d, [(39, 96), (56, 67), (65, 73), (48, 102)], 5.2, closed=True, smooth=False)

    # ---- 3. 眼睛：斜眼由粗根收成尖梢 + 眼角小裂纹 -----------------------
    taper(d, [(57, 102), (76, 121), (98, 143)], 9.5, 1.6, smooth=True)
    taper(d, [(112, 140), (140, 118), (188, 88)], 9.5, 1.6, smooth=True)
    taper(d, [(76, 96), (84, 117)], 5.2, 1.2, smooth=True)
    taper(d, [(120, 101), (113, 130)], 5.2, 1.2, smooth=True)

    # ---- 4. 裂纹：下半部獠牙状锯齿带上沿 + 平缓下沿 ---------------------
    taper(d, [
        (48, 147), (68, 177), (78, 143), (104, 177),
        (116, 152), (144, 179), (164, 153), (188, 174),
    ], 3.6, 7.2, smooth=False)
    taper(d, [(74, 190), (104, 196), (134, 196), (160, 192), (182, 189)],
          2.2, 4.4, smooth=True)

    # ---- 5. 嘴巴：中央呼吸器外框 + 格栅 + 两侧短连接 --------------------
    stroke(d, [(87, 192), (111, 186), (135, 192), (134, 221), (117, 236), (94, 227)],
           6.6, closed=True, smooth=False)
    stroke(d, [(99, 206), (123, 206)], 4.2, smooth=False)
    stroke(d, [(100, 216), (123, 216)], 4.2, smooth=False)
    stroke(d, [(103, 226), (119, 226)], 3.8, smooth=False)
    taper(d, [(111, 193), (111, 201)], 3.2, 2.0)
    taper(d, [(87, 192), (66, 186)], 5.2, 2.0)
    taper(d, [(135, 192), (158, 183)], 5.2, 2.0)

    return im.resize((CANVAS, CANVAS), Image.LANCZOS)


def preview(master):
    """诊断图：白底线稿、文明6旗帜模拟、各档实际尺寸。"""
    W, H = 980, 420
    out = Image.new("RGB", (W, H), (30, 28, 36))
    d = ImageDraw.Draw(out)
    # 深色背景下的 256 白线稿
    big = Image.new("RGBA", (280, 280), (26, 25, 33, 255))
    big.alpha_composite(master, (12, 12))
    out.paste(big.convert("RGB"), (20, 60))
    d.text((20, 24), "256px line art (white on dark UI)", fill=(205, 200, 220))
    # 旗帜模拟：玩家色圆底 + alpha 深色剪影
    a = master.split()[3]
    ink = Image.new("RGBA", master.size, (28, 22, 28, 255))
    ink.putalpha(a)
    flag = Image.new("RGBA", (280, 280), (0, 0, 0, 0))
    ImageDraw.Draw(flag).ellipse((12, 12, 268, 268), fill=(255, 124, 164, 255))
    flag.alpha_composite(ink, (12, 12))
    out.paste(flag.convert("RGB"), (330, 60))
    d.text((330, 24), "In-game unit flag (alpha -> dark ink)", fill=(205, 200, 220))
    # 各档真实尺寸
    d.text((650, 24), "Actual sizes on flag", fill=(205, 200, 220))
    x = 650
    for s in UNIT_SIZES[:5]:
        sm = master.resize((s, s), Image.LANCZOS)
        sa = sm.split()[3]
        tile = Image.new("RGBA", (s, s), (255, 124, 164, 255))
        tile.paste(Image.new("RGBA", (s, s), (28, 22, 28, 255)), (0, 0), sa)
        out.paste(tile.convert("RGB"), (x, 170))
        d.text((x, 170 + s + 8), str(s), fill=(170, 165, 185))
        x += s + 14
    out.save(os.path.join(OUT, "盗洞客线稿_预览.png"))


def main():
    master = make_lineart()
    master.save(os.path.join(OUT, "盗洞客线稿_母版.png"))
    preview(master)
    for s in UNIT_SIZES:
        img = be.resize(master, s)
        be.write_dds(img, os.path.join(TEX, f"{PREFIX}{s}.dds"))
        img.save(os.path.join(TEX, f"{PREFIX}{s}.png"))
    print("tunneler refined line-art generated:", UNIT_SIZES, "bbox:", master.getbbox())


if __name__ == "__main__":
    main()
