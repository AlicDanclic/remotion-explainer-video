#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""重排字幕分隔符（`｜` U+FF5C）的位置：**文本一字不改**，只换断点。

为什么单独做一个脚本：`tts_build.py` 只负责"按已有的 `｜` 切块"，断点好坏它不管；
而断点质量是字幕返工的头号原因（用户原话：「断句不符合人的断句方式」「一行显示很多都不到一半」）。

人的阅读习惯 → 断点优先级：
  3 = 句末 `。；！？`
  2 = 分句 `，、：—` / 收尾引号括号之后 / 英文逗号后的空格
  1 = 词边界（jieba 分词），只在整句没有合适标点时兜底

硬禁（这些地方断会读出歧义）：
  * 助词两侧：的 / 地 / 得 / 了 / 着 / 过 / 吗 / 呢 / 吧 / 啊
  * 英文单词 / 数字单位内部（`Gen|erator`、`15%-|20%`）
  * 开引号 / 开括号之后；收尾引号 / 收尾括号之前
  * 下一块以标点或空格开头

用量（在项目根）：
  python3 <skill>/scripts/rechunk_subs.py script/narration.txt              # 就地重排（先备份）
  python3 <skill>/scripts/rechunk_subs.py in.txt out.txt --max-em 34        # 写到新文件
  python3 <skill>/scripts/rechunk_subs.py script/narration.txt --check      # 只报统计，不改文件

改完必须重跑：
  python3 scripts/tts_build.py && python3 <skill>/scripts/gen_ranges.py
  python3 <skill>/scripts/verify_narration.py <原文.md> script/timeline.md
（脚本末尾自带断言：去掉 `｜` 后逐行与原文完全相同，做不到就直接失败）
"""
import os
import re
import shutil
import sys

SENT = '。；！？'
CLAUSE = '，、：—,.;:!?'
CLOSERS = '”』）)】》'
OPENERS = '“『（(【《'
PUNCT = SENT + CLAUSE + CLOSERS + chr(34) + chr(39)
TAIL = '的地得了着过吗呢吧啊'
WORDCH = set('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789%-_/')

# 单块目标上限（em）：中文字 1em，A-Z .668，数字 .59，空格 .227，半角标点 .325
# 字幕 32px、安全区 1152px → 绝对上限 36em；36 会贴边，34 更安全（≈1088px）
MAXW = 34.0
HARD = 35.0        # 整句没有合适标点时放宽到它（仍 ≤ 安全区）
MINW = 5.0         # 允许切出的最短块
MERGE_MIN = 12.5   # 小于此值（<12 字）的块并回前块，避免「知识。」这种孤块
MERGE_MAX = 35.0   # 合并后允许的绝对上限


def em(s: str) -> float:
    """与 src/common/textfit.ts 的 textEm() 同一张表；改一处要同步另一处。"""
    t = 0.0
    for ch in s:
        c = ord(ch)
        if c >= 0x2000:
            t += 1.0
        elif ch == ' ':
            t += 0.227
        elif 'A' <= ch <= 'Z':
            t += 0.668
        elif '0' <= ch <= '9':
            t += 0.59
        elif 'a' <= ch <= 'z':
            t += 0.566
        elif 0xc0 <= c < 0x250:
            t += 0.58
        else:
            t += 0.325
    return t


def breakpoints(text: str):
    """{cut_index: priority}；cut_index 左侧为块尾。"""
    out = {}
    n = len(text)
    for i, ch in enumerate(text):
        if i + 1 >= n or ch in OPENERS:
            continue
        nxt = text[i + 1]
        if nxt in PUNCT:
            continue
        cut = i + 2 if (nxt == ' ' and ch in PUNCT) else i + 1
        if ch in SENT:
            out[cut] = 3
        elif ch in CLOSERS:
            out[cut] = 3 if nxt in SENT else 2
        elif ch in CLAUSE:
            out[cut] = 2
        elif ch == ' ':
            out[cut] = 2 if text[i - 1] in CLAUSE else max(out.get(cut, 1), 1)
    try:
        import jieba  # 可选依赖：没有就退化成"每字皆可断"
        pos = 0
        for w in jieba.cut(text):
            pos += len(w)
            if pos >= n:
                continue
            if text[pos - 1] in PUNCT or text[pos] in PUNCT or text[pos - 1] in OPENERS:
                continue
            if text[pos] in OPENERS or text[pos - 1] in TAIL or text[pos] in TAIL:
                continue
            if text[pos - 1].isascii() and text[pos].isascii() and text[pos - 1].isalnum() and text[pos].isalnum():
                continue
            out.setdefault(pos, 1)
    except ImportError:
        for pos in range(1, n):
            if text[pos] in PUNCT or text[pos - 1] in PUNCT:
                continue
            out.setdefault(pos, 1)
    return out


def bad_tail(text: str, b: int) -> bool:
    """b 处断句是否别扭（供词边界兜底时排除）。"""
    if b >= len(text):
        return False
    prev, nxt = text[b - 1], text[b]
    if prev in TAIL or nxt in TAIL:
        return True
    if prev in '-－/' or nxt in '－':
        return True
    if prev.isdigit() and (nxt.isdigit() or nxt in '个条张页%'):
        return True
    if prev.isascii() and nxt.isascii() and (prev.isalnum() or prev in '-/') and (nxt.isalnum() or nxt in '-/'):
        return True
    nxt2 = text[b + 1] if b + 1 < len(text) else ''
    if nxt2 in PUNCT or nxt2 in OPENERS:
        return True
    return False


def chunk(text: str, maxw: float) -> list:
    text = text.strip()
    bps = breakpoints(text)
    n = len(text)
    chunks, start = [], 0
    while start < n:
        rest = text[start:]
        if em(rest) <= maxw:
            chunks.append(rest)
            break
        cand = [(c, p) for c, p in bps.items() if c > start and c < n]
        pick = None
        # 先标点（放宽到 HARD 也愿意），实在没有才在词间断
        for limit in (maxw, HARD):
            for pri in (3, 2):
                fits = [c for c, p in cand if p >= pri and MINW <= em(text[start:c]) <= limit]
                if fits:
                    pick = max(fits, key=lambda c: em(text[start:c]))
                    break
            if pick is not None:
                break
        if pick is None:
            good = [c for c, p in cand if MINW <= em(text[start:c]) <= maxw and not bad_tail(text, c)]
            pick = max(good, key=lambda c: em(text[start:c])) if good else None
        if pick is None:
            ok = [c for c, p in cand if MINW <= em(text[start:c]) <= maxw]
            pick = max(ok, key=lambda c: em(text[start:c])) if ok else None
        if pick is None:
            k = 1
            while k < len(rest) and em(rest[:k + 1]) <= maxw:
                k += 1
            pick = start + k
        chunks.append(text[start:pick])
        start = pick
    # 孤块并回前块
    merged = True
    while merged and len(chunks) >= 2:
        merged = False
        for i in range(len(chunks) - 1, 0, -1):
            if em(chunks[i]) < MERGE_MIN and em(chunks[i - 1] + chunks[i]) <= MERGE_MAX:
                chunks[i - 1] += chunks[i]
                del chunks[i]
                merged = True
                break
    # 块首不许是标点 / 空格
    fixed = []
    for c in chunks:
        if fixed and (c[:1] in PUNCT or c[:1] == ' '):
            fixed[-1] += c
        else:
            fixed.append(c)
    fixed[-1] = fixed[-1].rstrip()
    return [c for c in fixed if c.strip()]


def report(lines, chunks_by_line, sub_size=32, safe_w=1152):
    px = []
    n = 0
    for ch in chunks_by_line:
        n += len(ch)
        px += [em(c) * sub_size for c in ch]
    over = [p for p in px if p > safe_w]
    mid = sum(1 for p in px if p >= safe_w * 0.5)
    print(f'字幕块 {n}｜平均 {int(sum(px) / max(1, len(px)))} px｜最长 {int(max(px)) if px else 0} px'
          f'｜≥50% 宽度的 {mid}/{len(px)}｜超出安全区 {len(over)}')
    return len(over)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    check = '--check' in sys.argv
    maxw = MAXW
    if '--max-em' in sys.argv:
        maxw = float(sys.argv[sys.argv.index('--max-em') + 1])
        args = [a for a in args if a != str(maxw)]
    if not args:
        print(__doc__)
        return 1
    src = args[0]
    dst = args[1] if len(args) > 1 else src
    lines = [l.rstrip('\r') for l in open(src, encoding='utf-8').read().split('\n')]
    out, chunks_by_line = [], []
    for l in lines:
        if not l.strip() or l.startswith('#'):
            out.append(l)
            continue
        ch = chunk(l.replace('\uff5c', ''), maxw)
        chunks_by_line.append(ch)
        out.append('\uff5c'.join(ch))
    # 自证：文本未变
    assert [x.replace('\uff5c', '') for x in out] == [x.replace('\uff5c', '') for x in lines], '文本被改动'
    bad = report(lines, chunks_by_line)
    if check:
        print('（--check：不写文件）')
        return 1 if bad else 0
    if dst == src:
        shutil.copyfile(src, src + '.bak')
        print(f'已备份 {src}.bak')
    open(dst, 'w', encoding='utf-8').write('\n'.join(out))
    print(f'OK：文本未变，仅重排分隔符 → {dst}')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
