#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""字幕三条硬判据的**实测校验**（不需要人眼看）：

  1) 居中：整行墨迹的左空白与右空白的差 ≤ 2px
  2) 不压进度条：字幕墨迹底 < 进度条方块顶 − 2px
  3) 不超安全区：字幕墨迹宽 ≤ 安全区宽

用法（项目根，先 bundle 再 still 出几帧）：
  python3 <skill>/scripts/check_subtitles.py --stills /tmp/st05 --frames 1000 3200 5000
  python3 <skill>/scripts/check_subtitles.py --png /tmp/a.png /tmp/b.png   # 直接给图

判据里的坐标都从**图里量**，不依赖 tokens：进度条是画面底部那条 >50% 宽度的 1px 横线；
字幕是它上方的那一坨墨迹。两处都给容差并在失败时打印实测数字。
"""
import sys
import numpy as np
from PIL import Image

TOL_CENTER = 2.0      # 左右空白差（px）
TOL_BAR = 2.0         # 字幕底与进度条顶的最小间距（px）
INK = 215             # 灰度阈值


def bands(img):
    """返回 (字幕墨迹 bbox, 进度条线 y)。"""
    a = np.array(img.convert('L'))
    h, w = a.shape
    ink = a < INK
    # 进度条：画面下半部分里，单行墨迹宽度 > 50% 画宽的横线（取最靠下的一条）
    bar_y = None
    for y in range(h - 1, h // 2, -1):
        if ink[y].sum() > 0.5 * w:
            bar_y = y
            break
    # 字幕：进度条上方（bar_y - 画高 8% 之内）的所有墨迹。
    # 注意排除进度条的"当前位置方块"：它跨在 bar_y 上下 6px，所以要留 2.5% 画高的净空。
    lim = bar_y if bar_y else h
    top = max(0, lim - int(h * 0.08))
    zone = ink[top: max(0, lim - int(h * 0.025)), :]
    rows = np.nonzero(zone.any(axis=1))[0]
    if len(rows) == 0:
        return None, bar_y
    cols = np.nonzero(zone.any(axis=0))[0]
    return (int(cols.min()), int(top + rows.min()), int(cols.max()), int(top + rows.max())), bar_y


def check(path):
    img = Image.open(path)
    w, h = img.size
    bbox, bar_y = bands(img)
    if bbox is None:
        print(f'  {path}: 没有字幕（跳过）')
        return 0
    x0, y0, x1, y1 = bbox
    left, right = x0, w - 1 - x1
    ok = 0
    center = abs(left - right)
    print(f'  {path}  {w}×{h}')
    print(f'    字幕 bbox x{x0}..{x1} y{y0}..{y1}  (宽 {x1 - x0 + 1})')
    print(f'    左空白 {left} / 右空白 {right}  → 居中偏差 {center}px '
          f'{"OK" if center <= TOL_CENTER else "✗ 超过 %.0fpx" % TOL_CENTER}')
    if bar_y is not None:
        gap = bar_y - y1
        print(f'    进度条线 y={bar_y}  字幕底 y={y1}  → 间距 {gap}px '
              f'{"OK" if gap >= TOL_BAR else "✗ 压进度条"}')
        if gap < TOL_BAR:
            ok += 1
    if center > TOL_CENTER:
        ok += 1
    safe = w - 2 * 96  # 与 tokens 的 M=64/SP=8 对齐：100% 下左右各 96
    if (x1 - x0 + 1) > safe:
        print(f'    ✗ 超出安全区（宽 {x1 - x0 + 1} > {safe}）')
        ok += 1
    return ok


def main():
    args = sys.argv[1:]
    if '--stills' in args:
        import glob
        import os
        d = args[args.index('--stills') + 1]
        frames = args[args.index('--frames') + 1:] if '--frames' in args else []
        paths = [os.path.join(d, f'f{f}.png') for f in frames] if frames else sorted(glob.glob(os.path.join(d, '*.png')))
        paths = [p for p in paths if os.path.exists(p)]
    elif '--png' in args:
        paths = args[args.index('--png') + 1:]
        paths = [p for p in paths if not p.startswith('--')]
    else:
        print(__doc__)
        return 1
    if not paths:
        print('没有可检查的图')
        return 1
    bad = 0
    for p in paths:
        bad += check(p)
    print(f'\n共 {len(paths)} 帧，问题 {bad} 处')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
