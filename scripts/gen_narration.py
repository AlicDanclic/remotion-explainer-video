#!/usr/bin/env python3
"""把解说词原文切成 narration.txt 的格式（逐句 + ≤16 字字幕块 + 空行分段）。

用法：
  gen_narration.py <raw.md 或 txt> [--chapter-keys 1,2,3] > script/narration.txt

输入约定（两种都支持）：
  A. 已经带 `# CHAPTER n 名` 与空行的原文（最省事，直接用）
  B. 策划案式的 `# s01 /` 分节：脚本会把每节正文取出来，按标点断句，按字数分组分段

切块规则（硬约束）：
  - 连续拉丁/数字/公式串是不可分 token（cos(θ) / p(y|x,z) / v0.2.1-beta 不会被劈开）
  - 每块 ≤16 字；只在标点或空格处切
  - 句子切分只按 。！？ 断（不按逗号，避免碎句）
"""
import re
import sys

TOK = re.compile(r'[A-Za-z0-9_\-\.\+/%·θ℃‖]+|[\(\)\[\]\{\}]|.', re.S)


def blocks(sent, limit=16):
    at = [t for t in TOK.findall(sent.strip()) if t.strip()]
    out, cur = [], ''
    for t in at:
        if len(cur) + len(t) > limit and cur:
            out.append(cur)
            cur = ''
        cur += t
    if cur:
        out.append(cur)
    # 末块只剩标点（"。"）→ 并回前一块，且不越过 limit+2（宁可多 1 字也别出现孤立标点）
    if len(out) > 1 and all(c in '，。；：、' for c in out[-1]):
        joined = out[-2] + out[-1]
        if len(joined) <= limit + 2:
            out[-2] = joined
            out.pop()
    return out


def sentences(text):
    return [s.strip() for s in re.split(r'(?<=[。！？])', text) if s.strip()]


def from_raw(text):
    """A 型：已分章、已空行分段 → 原样保留结构，只把每行切成字幕块"""
    out = []
    for line in text.split('\n'):
        if not line.strip():
            out.append('')
        elif line.lstrip().startswith('#'):
            out.append(line.rstrip())
        else:
            out.append('|'.join(blocks(line.strip())))
    return '\n'.join(out).rstrip() + '\n'


def from_plan(text, chapter_of):
    """B 型：策划案 `# sNN /` → 每节编号映射到章，段内按字数分组"""
    parts = re.split(r'^# (s\d\d) /.*?$', text, flags=re.M)
    shots = {}
    for i in range(1, len(parts), 2):
        body = parts[i + 1].split('> 分镜')[0]
        shots[parts[i]] = ''.join(l.strip() for l in body.split('\n')).strip()
    out, cur_ch = [], None
    for key, body in shots.items():
        ch = chapter_of[key]
        if ch != cur_ch:
            if out:
                out.append('')
            out.append(f'# CHAPTER {ch} 第{ch}章')  # 章名请事后改
            cur_ch = ch
        sents = sentences(body)
        group = []
        for s in sents:
            group.append(s)
            if sum(len(x) for x in group) >= 28 or len(group) >= 3:
                if out and out[-1] != '':
                    out.append('')
                out.extend('|'.join(blocks(s)) for s in group)
                group = []
        if group:
            if out and out[-1] != '':
                out.append('')
            out.extend('|'.join(blocks(s)) for s in group)
        out.append('')
    return '\n'.join(out).rstrip() + '\n'


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    src = open(sys.argv[1], encoding='utf-8').read()
    if re.search(r'^# s\d\d /', src, flags=re.M):
        if '--chapter-map' not in sys.argv:
            sys.exit('策划案输入需要 --chapter-map s01:1,s02:1,s03:1,…（也可改脚本里的默认映射）')
        spec = sys.argv[sys.argv.index('--chapter-map') + 1]
        cmap = dict(kv.split(':') for kv in spec.split(','))
        sys.stdout.write(from_plan(src, cmap))
    else:
        sys.stdout.write(from_raw(src))
