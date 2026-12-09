#!/usr/bin/env python3
"""逐镜文字审计：把镜头里的所有 <T> 文本与颜色抓出来，对照 minimal-review.md §3/§4 判据。

用法（在项目根目录跑）：
  text_audit.py src/scenes/s02.tsx
  text_audit.py src/scenes/*.tsx

检查三件事：
 1. 颜色只用符号白名单（INK/INK2/INK3/BLUE/GREEN/RED），不许字面颜色值；
 2. 文本逐条列出，并按"数数 / 描述动作 / 重复副标 / 背景常识"四类自动提示疑似多余；
 3. 每个文本元素必须登记进 Layout Tree（用 textLeaf），否则断言看不见 → 会重叠。
     做法：抓 `textLeaf('id'` 的 id 列表，和 `<T ...>` 的数量对比（T 多于 textLeaf 就是漏登记）。
"""
import glob
import re
import sys

COLOR_OK = {'INK', 'INK2', 'INK3', 'BLUE', 'GREEN', 'RED', 'WHITE'}
# 疑似多余：数数、描述动作、英文副标重复
SUSPECT = [
    (r'[0-9０-９]+\s*(本|个|张|条|层|排|行|次|步|维)', '数数 —— 画面自己数得出'),
    (r'(每排|每层|共|共[计]?)\s*[0-9０-９]*\s*(本|个|张|条|层|排)', '数数'),
    (r'(抽出|飞入|落位|依次|逐个|一键|点开)', '描述动作 —— 动画正在做这件事'),
    (r'^(parametric|retrieval|embedding|hybrid|rerank)', '英文副标可能与被中文标题重复'),
    (r'(亿级|数以亿计|众所周知|一般来说)', '背景常识 —— 不属于这一镜的新信息'),
]


def audit(path):
    src = open(path, encoding='utf-8').read()
    print(f'\n=== {path}')
    # 1. 颜色
    bad_color = []
    for m in re.finditer(r'<T [^>]*>', src):
        c = re.search(r'color=\{([^}]+)\}', m.group(0))
        if not c:
            continue
        v = c.group(1).strip()
        if v.startswith("'") or v.startswith('"') or v.startswith('#'):
            bad_color.append(v)
        elif v in COLOR_OK:
            pass
        else:
            # 允许三元/表达式；但字面颜色值（带 # 或 'red' 这类英文色名）不行
            if '#' in v or re.search(r'\b(red|blue|green|gray|grey|black|white|purple|cyan|orange)\b', v, re.I):
                bad_color.append(v)
            elif '#' in v:
                bad_color.append(v)
    print(f'  颜色：{"OK（只用符号白名单）" if not bad_color else "✗ " + ", ".join(bad_color)}')
    # 2. 文本
    texts = [' '.join(m.group(1).split()) for m in re.finditer(r'<T [^>]*>(.*?)</T>', src, re.S)]
    print(f'  文字块 {len(texts)} 条：')
    for t in texts:
        hits = [why for pat, why in SUSPECT if re.search(pat, t, re.I)]
        print(f'    · {t}' + (f'   ⚠ {hits[0]}' if hits else ''))
    # 3. 登记：textLeaf 一般在 src/design/scenes.ts（Layout Tree），不在镜头文件里
    import os
    design = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(path))), 'design', 'scenes.ts')
    if not os.path.exists(design):
        design = 'src/design/scenes.ts'
    reg_src = open(design, encoding='utf-8').read() if os.path.exists(design) else ''
    # 只统计本镜头 id 前缀（s01. / s02. …）的登记
    tag = os.path.basename(path).replace('.tsx', '')
    registered = re.findall(r"textLeaf\('([^']+)'", reg_src)
    mine = [r for r in registered if r.endswith(tag + '.title') or r.startswith(tag + '.')]
    # 注意：T 组件可能写在数组里（一条 T 渲染 N 次），登记数 >= T 数即为正常
    print(f'  textLeaf 登记（{tag}）{len(mine)} 条 / T 组件 {len(texts)} 条' +
          ('' if len(mine) >= len(texts) else f'   ✗ 有文字没进 Layout Tree（断言看不见、会重叠）：登记 {mine}'))
    return bad_color, texts, registered


if __name__ == '__main__':
    argv = sys.argv[1:]
    if argv and argv[0] in ('-h', '--help'):
        print(__doc__.strip() if __doc__ else 'text_audit.py <scenes.tsx …>')
        sys.exit(0)
    files = argv or sorted(glob.glob('src/scenes/*.tsx'))
    if not files:
        sys.exit('没有文件：给出路径或先 cd 到项目根')
    rc = 0
    for f in files:
        bad, texts, reg = audit(f)
        if bad or len(reg) < len(texts):
            rc = 1
            print(f'  → {f} 有硬问题（颜色字面值或文字漏登记）')
    print('\n（⚠ 是提示，不是错误；逐条问"删掉这句观众会不会看不懂"，不会就删 —— minimal-review.md §4）')
    sys.exit(rc)
