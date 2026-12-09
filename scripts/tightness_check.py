#!/usr/bin/env python3
"""排版松紧检查：把 Layout Tree 的叶子导出来（dump_leaves.ts 或手工 JSON），
检查"上下左右紧贴"与"文字周围有墨迹"两类问题。

用法：
  tightness_check.py <leaves.json> [--still f0129.png]
leaves.json 形如 [{"id":"s03.title","x":64,"y":104,"w":1152,"h":62,"kind":"text"}, ...]
--still 给了帧图时，额外检查每个文字矩形的"外环 6px 是否也有墨迹"（压字）。
"""
import json
import os
import sys

import numpy as np
from PIL import Image

MIN_GAP = 6


def main():
    args = sys.argv[1:]
    if not args or args[0] in ('-h', '--help'):
        # 没有输入时给出用法，而不是抛 IndexError（agents 会照着 traceback 猜参数）
        print(__doc__.strip())
        sys.exit(0 if args else 2)
    if not os.path.exists(args[0]):
        print(f'文件不存在：{args[0]}')
        sys.exit(2)
    leaves = json.load(open(args[0], encoding='utf-8'))
    problems = []

    # 1. 上下左右紧贴（父子关系跳过）
    for i in range(len(leaves)):
        for j in range(i + 1, len(leaves)):
            a, b = leaves[i], leaves[j]
            # 跳过祖先/后代（多层 parent 链）——容器与它内部的内容不算"重叠"
            def is_ancestor(x, y):
                cur = y
                for _ in range(10):
                    p = cur.get('parent')
                    if not p:
                        return False
                    if p == x['id']:
                        return True
                    cur = next((k for k in leaves if k['id'] == p), None)
                    if cur is None:
                        return False
                return False
            if is_ancestor(a, b) or is_ancestor(b, a):
                continue
            if a.get('allowTouch') or b.get('allowTouch'):
                # allowTouch = 语义上"必须贴上"的元素（端口骑边界、桥接端口），只查真重叠不查间隙
                ox2 = min(a['x'] + a['w'], b['x'] + b['w']) - max(a['x'], b['x'])
                oy2 = min(a['y'] + a['h'], b['y'] + b['h']) - max(a['y'], b['y'])
                if ox2 > 2 and oy2 > 2 and a.get('kind') == 'text' or b.get('kind') == 'text':
                    if ox2 > 2 and oy2 > 2:
                        problems.append(f'文字重叠 {a["id"]} ∩ {b["id"]}')
                continue
            ox = min(a['x'] + a['w'], b['x'] + b['w']) - max(a['x'], b['x'])
            oy = min(a['y'] + a['h'], b['y'] + b['h']) - max(a['y'], b['y'])
            if ox > 2 and oy > 2:
                problems.append(f'重叠 {a["id"]} ∩ {b["id"]} = {ox}×{oy}')
                continue
            gap = max(0, max(a['x'] - (b['x'] + b['w']), b['x'] - (a['x'] + a['w'])),
                      max(a['y'] - (b['y'] + b['h']), b['y'] - (a['y'] + a['h'])))
            if gap < MIN_GAP:
                problems.append(f'太紧 {gap}px  {a["id"]} ↔ {b["id"]}')

    # 2. 文字矩形的外环有墨迹（帧图可选）
    if '--still' in args:
        img = np.array(Image.open(args[args.index('--still') + 1]).convert('L'))
        ink = img < 200
        for l in leaves:
            if l.get('kind') != 'text':
                continue
            x, y, w, h = int(l['x']), int(l['y']), int(l['w']), int(l['h'])
            # 自身矩形（含边框像素：边界 +1）
            inside = int(ink[y:y + h + 1, x:x + w + 1].sum())
            ring = int(ink[max(0, y - MIN_GAP):y + h + MIN_GAP, max(0, x - MIN_GAP):x + w + MIN_GAP].sum()) - inside
            # 文字块的墨迹本身是"内部"，外环若有 >200 像素说明周围有别的东西挨着
            if ring > 200:
                problems.append(f'压字? {l["id"]} 外环墨迹 {ring}px')

    for p in problems:
        print(' ✗ ' + p)
    print(f'checked {len(leaves)} leaves → {len(problems)} problem(s)')
    sys.exit(1 if problems else 0)


if __name__ == '__main__':
    main()
