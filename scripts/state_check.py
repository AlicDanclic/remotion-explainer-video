#!/usr/bin/env python3
"""极简风格的"状态检查"（替代 motion_check）。

motion_check / motion_check_light 的判据是「最长静止 ≤3 s」，它假设片子靠持续动作填满画面。
极简纸墨风的规则正相反：**说明性内容落位后必须静止**，只有讲解真的在推进时才变化。
因此本脚本检查三件不同的事：

1. 背景运动 = 0：内容框（CONTENT 区）之外的像素，在相邻采样帧之间不许变化（>BG_THR 即报）。
   白纸背景上出现移动线条 / 光带 / 扫描线，是最容易被用户一眼看出的缺陷。
2. 无往复：每个镜头内统计"变化帧"的变化量序列，若同一元素的亮度/面积先增后减再增（方向翻转 ≥2 次）→ 报"oscillation"。
   判据用内容区亮的像素数（ink 计数的增减方向）。
3. 非空场：每个镜头至少 1 帧 ink 覆盖率 > MIN_INK（防止整段空白）。

用法：
  state_check.py --frames fin_frames --storyboard 分镜表.md
  state_check.py --frames fin_frames --step 3
"""
import glob
import os
import re
import sys

import numpy as np
from PIL import Image

BG_THR = 0.6      # 内容框外相邻帧平均差上限（白底应 ≈0）
MIN_INK = 0.004   # 镜头内至少一帧的墨水覆盖率下限（0.4%）
OSC_MIN = 4       # 方向翻转次数上限（多于 4 次视为"来回变化"）
CONTENT = (64, 104, 1216, 642)  # x0,y0,x1,y1 —— 与 tokens.ts 的 CONTENT 一致（x=M,y=CONTENT_TOP,w=W-2M,h=CONTENT_H）
HUD_BOX = (56, 44, 420, 92)     # HUD 一行小字的位置（检查背景运动时豁免；它换章时会变）
SUB_TOP = 642                   # 字幕带从这里开始（不属于"背景"）


def load_small(p):
    im = Image.open(p).convert('L').resize((320, 180))
    return np.asarray(im).astype(int)


def to_small_box(box):
    k = 320 / 1280
    return tuple(int(v * k) for v in box)


def main():
    args = sys.argv[1:]
    if '--frames' not in args:
        sys.exit(__doc__)
    d = args[args.index('--frames') + 1]
    step = int(args[args.index('--step') + 1]) if '--step' in args else 3
    sb = args[args.index('--storyboard') + 1] if '--storyboard' in args else None

    files = sorted(glob.glob(f'{d}/f_*.jpg')) + sorted(glob.glob(f'{d}/frame_*.jpg'))
    if not files:
        sys.exit(f'{d} 里没有 f_*.jpg / frame_*.jpg')
    shots = []
    if sb and os.path.exists(sb):
        shots = [(m.group(1), int(m.group(2)), int(m.group(3))) for m in re.finditer(r'^\| (SC\d\d)[^|]*\| (\d+)–(\d+) \|', open(sb, encoding='utf-8').read(), re.M)]

    imgs, nums = {}, []
    for f in files[::step]:
        m = re.search(r'(?:f|frame)_(\d+)', f)
        if not m:
            continue
        n = int(m.group(1))
        imgs[n] = load_small(f)
        nums.append(n)
    nums.sort()

    x0, y0, x1, y1 = to_small_box(CONTENT)
    groups = shots or [('ALL', nums[0], nums[-1])]
    print(f'{"shot":6s} {"len":>6s} {"bgMove":>7s} {"osc":>4s} {"peakInk%":>9s}  verdict')
    bad = 0
    for sid, a, b in groups:
        fs = [n for n in nums if a <= n <= b]
        if len(fs) < 2:
            continue
        bg, ink = [], []
        hx0, hy0, hx1, hy1 = to_small_box(HUD_BOX)
        for i in range(len(fs) - 1):
            A, B = imgs[fs[i]], imgs[fs[i + 1]]
            # 背景 = 内容框之外、字幕带以上、HUD 框之外的那几条「死区」（左右边距 + 顶部空白）
            mask = np.ones_like(A, dtype=bool)
            mask[hy0:hy1, hx0:hx1] = False          # HUD
            mask[int(SUB_TOP * 320 / 1280) - 6:, :] = False  # 字幕带 / 进度条
            mask[y0:y1, x0:x1] = False              # 内容区自己
            bg.append(float(np.abs(B - A)[mask].mean()))
            ink.append(int((A[y0:y1, x0:x1] < 200).sum()))
        bg_max = max(bg)
        ink_s = np.array(ink, dtype=float)
        diff = np.diff(ink_s)
        sign = np.sign(diff[np.abs(diff) > max(2, ink_s.mean() * 0.02)])
        osc = int((np.diff(sign) != 0).sum()) if len(sign) > 1 else 0
        peak_ink = float((ink_s.max() / ((x1 - x0) * (y1 - y0))) * 100)
        flags = []
        if bg_max > BG_THR:
            flags.append(f'bg-move {bg_max:.2f}')
        if osc > OSC_MIN:
            flags.append(f'osc {osc}')
        if peak_ink < MIN_INK * 100:
            flags.append('empty')
        if flags:
            bad += 1
        print(f'{sid:6s} {(b - a + 1) / 30:5.1f}s {bg_max:7.2f} {osc:4d} {peak_ink:7.2f}%  {" ".join(flags) or "OK"}')
    print(f'shots failing: {bad}')
    print('\n判据：背景零运动；方向翻转 ≤4（说明文本落位后不许来回变）；每镜至少有内容（≥0.4% 墨水）。'
          '\n极简风格不求"一直在动"——静止是正确状态，动只发生在讲解推进的那一拍，且单调。')


if __name__ == '__main__':
    main()
