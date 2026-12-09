#!/usr/bin/env python3
"""motion_check 的浅色版：按墨水覆盖率归一化后再判静止。

问题：`motion_check.py` 的阈值（静止 <0.35、落位 <1.5，320×180 灰度平均差）是按**深色底**校准的——
深色片一帧里约 20% 像素是亮的图形，浅色片（白纸）墨水覆盖率只有 2–3%，同样的真实动作产生的
平均差会小一个数量级，于是浅色片会被全判成"静止"（实测 97% still，真动作却明显）。

做法：先估墨水覆盖率 ink（灰度 < INK_THR 的像素占比），把阈值按 ink/INK_REF 放大，
再按原判据（最长静止 ≤3 s、末拍稳定期 ≥30 帧）给出同一口径的结论。

用法：
  motion_check_light.py --frames fin_frames          # 成片逐帧（f_00001.jpg 或 frame_0001.jpg）
  motion_check_light.py --frames dir --step 3
  motion_check_light.py --storyboard 分镜表.md --frames fin_frames   # 按镜头分类
"""
import glob
import os
import re
import sys

import numpy as np
from PIL import Image

INK_REF = 0.20          # 深色底片实测墨水覆盖率（阈值校准基准）
INK_THR = 200           # 灰度低于此值算"墨水"
STILL_MAX_S = 3.0
HOLD_MIN = 30
EXIT_K = 0.9
GLOW_OFF = 6
STEP = 3


def load(path):
    im = Image.open(path).convert('L').resize((320, 180))
    return np.asarray(im).astype(int)[28:158, :]


def main():
    args = sys.argv[1:]
    if '--frames' not in args:
        sys.exit(__doc__)
    d = args[args.index('--frames') + 1]
    step = int(args[args.index('--step') + 1]) if '--step' in args else STEP
    sb = args[args.index('--storyboard') + 1] if '--storyboard' in args else None

    files = sorted(glob.glob(f'{d}/f_*.jpg')) + sorted(glob.glob(f'{d}/frame_*.jpg'))
    if not files:
        sys.exit(f'{d} 里没有 f_*.jpg / frame_*.jpg')
    shots = []
    if sb and os.path.exists(sb):
        shots = [(m.group(1), int(m.group(2)), int(m.group(3))) for m in re.finditer(r'^\| (SC\d\d)[^|]*\| (\d+)–(\d+) \|', open(sb, encoding='utf-8').read(), re.M)]

    small, fnums = {}, []
    for f in files[::step]:
        m = re.search(r'(?:f|frame)_(\d+)', f)
        if not m:
            continue
        n = int(m.group(1))
        small[n] = load(f)
        fnums.append(n)
    fnums.sort()

    # 墨水覆盖率（用中间一张估计，避开黑场/白场）
    mid = small[fnums[len(fnums) // 2]]
    ink = float((mid < INK_THR).mean())
    # 墨水少的片子，同样的动作产生的平均差更小 → 阈值按 ink/INK_REF 缩小（浅底 k < 1）
    k = min(1.0, ink / INK_REF)
    STILL = 0.35 * k
    HOLD = 1.5 * k
    diffs = {fnums[i + 1]: float(np.abs(small[fnums[i + 1]] - small[fnums[i]]).mean()) for i in range(len(fnums) - 1)}

    print(f'ink={ink * 100:.1f}% → 阈值 ×{k:.2f}（静止 <{STILL:.2f}，落位 <{HOLD:.2f}）')
    print(f'{"shot":6s} {"len":>6s} {"still%":>7s} {"longest":>8s} {"hold":>6s}  verdict')
    bad = 0
    groups = shots or [('ALL', fnums[0], fnums[-1])]
    for sid, a, b in groups:
        fs = [f for f in fnums if a <= f <= b]
        if len(fs) < 3:
            continue
        dd = [diffs[f] for f in fs[1:]]
        still = sum(v < STILL for v in dd) / len(dd) * 100
        run = best = 0
        for v in dd:
            run = run + 1 if v < STILL else 0
            best = max(best, run)
        longest = best * step / 30
        bright = [small[f].mean() for f in fs]
        ref = float(np.median(bright[-20:]))
        e = len(fs) - 1
        while e > 0 and bright[e] < EXIT_K * ref:
            e -= 1
        exited = e < len(fs) - 1
        hold = 0
        kk = e
        while kk > 0 and diffs[fs[kk]] < HOLD:
            hold += step
            kk -= 1
        if exited:
            hold = max(0, hold - GLOW_OFF)
        flags = []
        if longest > STILL_MAX_S:
            flags.append('still>3s')
        if exited and hold < HOLD_MIN:
            flags.append('hold<30f')
        if flags:
            bad += 1
        print(f'{sid:6s} {(b - a + 1) / 30:5.1f}s {still:6.0f}% {longest:7.1f}s {hold:4d}f{"~" if not exited else " "}  {" ".join(flags) or "OK"}')
    print(f'shots failing: {bad}')

    print('\n提示：浅色片靠"描线 / 打字机 / 逐格点亮 / 数字滚动 / 指针扫描 / 1.0→1.016 慢推"维持动作；'
          '\n不要为了过这条判据去加光带或光点（极简风格禁止）。若某镜确实偏静，让内容本身在动（改数值、逐行高亮），而不是加装饰。')


if __name__ == '__main__':
    main()
