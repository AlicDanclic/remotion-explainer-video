#!/usr/bin/env python3
"""由 narration.txt 的段落 + timeline.ts 的句子帧号生成镜头区间与分镜表。

用法：
  gen_ranges.py                     # 写 src/shots/ranges.ts + 分镜表.md
  gen_ranges.py --storyboard        # 只重写分镜表.md（motion_check.py 需要 SC 前缀格式）
  gen_ranges.py --linkframes        # 给 fin_frames/f_*.jpg 补 frame_XXXX.jpg 软链（frame_metrics.py 需要）

规则：
  段落 = narration.txt 里被空行分开的一块（块内每行是一句，竖线只切字幕）
  段 1 的 from = 首句 from − 8；段 i 的 to = 下一段首句 from − 9；末段 to = 末句 to + 2
  → 相邻镜头首尾相接（前一镜用句间空白的 2 帧收尾，后一镜用 8 帧入场）
"""
import glob
import os
import re
import sys

# 项目根：优先 --root，其次当前工作目录（脚本常被拷到 <project>/scripts/ 下运行）
_arg = [a for a in sys.argv if a.startswith('--root=')]
ROOT = os.path.abspath(_arg[0].split('=', 1)[1]) if _arg else os.getcwd()
if not os.path.exists(f'{ROOT}/src/common/timeline.ts'):
    sys.exit(f'{ROOT} 不像项目根（缺 src/common/timeline.ts）。用 --root=<project> 或 cd <project> 后运行')


def sentences():
    """从 timeline.ts 读 {id: (chapter, from, to)}"""
    out = {}
    for line in open(f'{ROOT}/src/common/timeline.ts', encoding='utf-8'):
        m = re.match(r'\s*\{id: "(S\d\d)", chapter: (\d+), from: (\d+), to: (\d+)', line)
        if m:
            out[m.group(1)] = (int(m.group(2)), int(m.group(3)), int(m.group(4)))
    return out


def segments():
    """从 narration.txt 读段落，返回 [(章, [句 id...])]"""
    segs, cur, sid = [], [], 0
    for line in open(f'{ROOT}/script/narration.txt', encoding='utf-8'):
        if not line.strip():
            if cur:
                segs.append(cur)
                cur = []
            continue
        if line.lstrip().startswith('#'):  # # CHAPTER n 名 / ## gap
            continue
        sid += 1
        cur.append(f'S{sid:02d}')
    if cur:
        segs.append(cur)
    return segs


def build():
    S = sentences()
    if not S:
        sys.exit('timeline.ts 里没有 SENTENCES：先跑 scripts/tts_build.py')
    segs = segments()
    n = len(segs)
    rows = []
    for i, seg in enumerate(segs):
        f = (S[seg[0]][1] - 8) if i == 0 else S[seg[0]][1] - 8
        t = (S[seg[-1]][2] + 2) if i == n - 1 else S[segs[i + 1][0]][1] - 9
        rows.append({'id': i + 1, 'from': f, 'to': t, 'chapter': S[seg[0]][0], 's0': seg[0], 's1': seg[-1]})
    return rows, len(segs)


def write_ranges(rows):
    with open(f'{ROOT}/src/shots/ranges.ts', 'w', encoding='utf-8') as fp:
        fp.write('// 自动生成：scripts/gen_ranges.py（narration.txt 的段落 = 一个镜头，相邻镜头首尾相接）。\n')
        fp.write('export type SegRange = {id: number; from: number; to: number; chapter: number; s0: string; s1: string};\n')
        fp.write('export const SEGS: SegRange[] = [\n')
        for r in rows:
            fp.write(f'  {{id: {r["id"]}, from: {r["from"]}, to: {r["to"]}, chapter: {r["chapter"]}, s0: "{r["s0"]}", s1: "{r["s1"]}"}},\n')
        fp.write('];\n')


def write_storyboard(rows):
    """motion_check.py 的正则要求：| SC01 名称 | from–to | …
    已有分镜表的名称 / 画面 / 持续动作三列按镜头序号沿用，只更新帧号与句区间。"""
    title = f'{ROOT}/分镜表.md'
    old = open(title, encoding='utf-8').read() if os.path.exists(title) else ''
    head = [l for l in old.split('\n') if l.startswith('# ')][:1]
    keep = {}
    for line in old.split('\n'):
        m = re.match(r'\| SC(\d\d) ([^|]+)\|[^|]*\|[^|]*\|[^|]*\| (.*?) \| (.*?) \|', line)
        if m:
            keep[int(m.group(1))] = (m.group(2).strip(), m.group(3).strip(), m.group(4).strip())
    intro = [l for l in old.split('\n') if l and not l.startswith('#') and not l.startswith('|')][:1]
    out = [head[0] if head else f'# {os.path.basename(ROOT)} 分镜表', '']
    if intro:
        out += intro + ['']
    out += ['| 镜头 | 帧 | 章 | 句 | 画面 | 持续动作 |', '|---|---|---|---|---|---|']
    for r in rows:
        name, vis, mot = keep.get(r['id'], ('镜头', '（待补）', '（待补）'))
        out.append(f'| SC{r["id"]:02d} {name} | {r["from"]}–{r["to"]} | {r["chapter"]} | {r["s0"]}–{r["s1"]} | {vis} | {mot} |')
    open(title, 'w', encoding='utf-8').write('\n'.join(out) + '\n')
    print(f'wrote 分镜表.md（{len(rows)} 行；沿用已有名称/画面/动作，只刷新帧号）')


def link_frames():
    n = 0
    for f in glob.glob(f'{ROOT}/fin_frames/f_*.jpg'):
        k = int(re.search(r'f_(\d+)', f).group(1))
        link = f'{ROOT}/fin_frames/frame_{k:04d}.jpg'
        if not os.path.exists(link):
            os.symlink(os.path.basename(f), link)
            n += 1
    print(f'linked {n} frames')


if __name__ == '__main__':
    if '--linkframes' in sys.argv:
        link_frames()
        sys.exit()
    rows, nseg = build()
    if '--storyboard' not in sys.argv:
        write_ranges(rows)
        print(f'src/shots/ranges.ts: {len(rows)} 镜头')
    if '--storyboard' in sys.argv or True:
        write_storyboard(rows)
    print(f'段落数 {nseg}，区间 {rows[0]["from"]}–{rows[-1]["to"]}')
