#!/usr/bin/env python3
"""核对配音时间轴的正文与原策划文档是否一致（逐字），并列出所有差异。

为什么需要：客户文档常带公式/符号串，我们会把它替换成「如视频中公式所示」，
替换后**必须能证明"除了这一处替换，没有别的地方被改过"**。

用法（在项目根）：
  verify_narration.py 原文档.md script/timeline.md
  verify_narration.py 原文档.md script/timeline.md --expect 如视频中公式所示
"""
import re
import sys

# 允许的"替换对"：原文片段 → 我们实际用的句子（用户裁定的公式句替换就写在这里）
DEFAULT_SUBS = [
    ('公式为：similarity = cos(θ) = (A · B) / (||A|| * ||B||)。', '如视频中公式所示。'),
    ('最大化下面这个公式(p(y|x) = sum(p(y|x, z) * p(z|x)))，其中 z 是检索到的文档。',
     '最大化下面这个公式。如视频中公式所示。'),
]


def plan_shots(path):
    txt = open(path, encoding='utf-8').read()
    parts = re.split(r'^# (s\d\d) /.*?$', txt, flags=re.M)
    out = []
    for i in range(1, len(parts), 2):
        body = parts[i + 1].split('> 分镜')[0]
        out.append((parts[i], ''.join(l.strip() for l in body.split('\n'))))
    return out


def timeline_text(path):
    rows = {}
    for l in open(path, encoding='utf-8'):
        m = re.match(r'\| (S\d\d) \| \d+ \| \d+–\d+ \| [^|]* \| [^|]* \| [^|]* \| (.*?) \|$', l)
        if m:
            rows[m.group(1)] = m.group(2).replace('\uff5c', '')
    return ''.join(rows[k] for k in sorted(rows))


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    plan = ''.join(t for _, t in plan_shots(sys.argv[1]))
    ours = timeline_text(sys.argv[2])
    subs = list(DEFAULT_SUBS)
    if '--expect' in sys.argv:
        exp = sys.argv[sys.argv.index('--expect') + 1]
        subs = [(subs[0][0], exp)]
    normalized = plan
    for a, b in subs:
        normalized = normalized.replace(a, b)
    if normalized == ours:
        print(f'OK：正文与原文档一致（{len(ours)} 字符）')
        for a, b in subs:
            print(f'  已声明的替换：{a[:28]}… → {b}')
        return 0
    import difflib
    print('✗ 存在未声明的差异：')
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, normalized, ours).get_opcodes():
        if tag != 'equal':
            print(f'  {tag}: 原文 {normalized[i1:i2]!r} → 我们 {ours[j1:j2]!r}')
    return 1


if __name__ == '__main__':
    sys.exit(main())
