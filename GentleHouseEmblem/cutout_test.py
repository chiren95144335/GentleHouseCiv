# -*- coding: utf-8 -*-
import os
import cv2
import numpy as np
from PIL import Image

SRC = r"C:\Users\86150\.workbuddy\clipboard-images\clipboard-2026-12-22T13-05-59-062Z-eaa3d38b.jpg"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "测试_妮可GrabCut.png")

img = cv2.imread(SRC)
h, w = img.shape[:2]
mask = np.full((h, w), cv2.GC_BGD, np.uint8)
# 人物大致包围盒内设为可能前景
mask[10:1160, 35:690] = cv2.GC_PR_FGD

def rect(x0, y0, x1, y1, val):
    mask[y0:y1, x0:x1] = val

# 确定前景种子（避开背景色）
for r in [
    (470, 140, 560, 260),   # 脸
    (430, 80, 580, 140),    # 粉发/发饰
    (250, 210, 360, 300),   # 左侧飘发
    (430, 300, 560, 390),   # 白衣
    (300, 390, 420, 520),   # 绿色兔子包
    (100, 470, 220, 700),   # 箱子
    (350, 680, 450, 960),   # 左腿
    (470, 620, 560, 880),   # 右腿
    (430, 980, 540, 1130),  # 靴子
    (380, 320, 560, 420),   # 黑色上衣
]:
    rect(*r, cv2.GC_FGD)

# 确定背景种子（背景纯色区域，远离人物）
for r in [
    (0, 0, 180, 100),
    (0, 250, 130, 420),
    (600, 0, 717, 400),
    (600, 600, 717, 1170),
    (0, 1000, 220, 1170),
    (0, 750, 60, 990),
    (600, 400, 717, 600),
]:
    rect(*r, cv2.GC_BGD)

bgd = np.zeros((1, 65), np.float64)
fgd = np.zeros((1, 65), np.float64)
cv2.grabCut(img, mask, None, bgd, fgd, 8, cv2.GC_INIT_WITH_MASK)
fg = np.where((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 1, 0).astype(np.uint8)

# 轻微羽化边缘
alpha = cv2.GaussianBlur(fg * 255, (3, 3), 0)
bgra = cv2.cvtColor(img, cv2.COLOR_BGR2BGRA)
bgra[:, :, 3] = alpha
cv2.imwrite(OUT, bgra)
print('fg pixels', int(fg.sum()), 'of', w * h)
