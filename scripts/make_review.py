#!/usr/bin/env python3
"""生成"逐句审阅页"：把一条镜头的字幕块逐条列出来，每条配它起始帧的画面。

用户要的是**能核对"这句话说的时候画面在干什么"**，所以审阅页的主体必须是这张表，
不是"和原策划的对照"（那只是附注）。

用法（项目根，且已渲好该镜的 clip.mp4 与若干 still）：
  make_review.py --scene s06 --clip path/clip.mp4 --outdir preview/review/s06 \
      --subs script/timeline.md（脚本会优先读 src/common/subs.ts 的逐字幕块） --stills stills_dir --title "分块策略" --shot 06 --shotof 19 \
      --extra extra.html

约定：
  * stills_dir 里放 f<frame>.png（帧号 1 起），缺的帧脚本会提示，不会崩
  * --subs 读 script/timeline.md 的表格行，按 from/to 过滤出该镜区间
  * --extra 可选，一段 HTML 片段（"与原策划的对照 / 待定项"）直接插在表格后面
"""
import argparse
import glob
import html
import os
import re


def parse_subs(path, f0, f1):
    """优先读字幕表（src/common/subs.ts，逐字幕块，最细）；没有就读 timeline.md（逐句）。"""
    sub_ts = os.path.join(os.path.dirname(path), '..', 'src', 'common', 'subs.ts')
    sub_ts = os.path.normpath(sub_ts)
    out = []
    if os.path.exists(sub_ts):
        for line in open(sub_ts, encoding='utf-8'):
            m = re.match(r'\s*\{from: (\d+), to: (\d+), text: "(.*)"\},', line)
            if not m:
                continue
            a, b = int(m.group(1)), int(m.group(2))
            if b < f0 or a > f1:
                continue
            out.append({'id': '', 'from': a, 'to': b, 'text': m.group(3)})
        return out
    for line in open(path, encoding='utf-8'):
        m = re.match(r'\| (S\d\d) \| \d+ \| (\d+)–(\d+) \| [^|]* \| [^|]* \| [^|]* \| (.*?) \|$', line)
        if not m:
            continue
        a, b = int(m.group(2)), int(m.group(3))
        if b < f0 or a > f1:
            continue
        out.append({'id': m.group(1), 'from': a, 'to': b, 'text': m.group(4)})
    return out


TEMPLATE = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{title} 审阅</title>
<style>
 :root{{--ink:#111;--ink2:#4B5563;--rule:#9CA3AF;--blue:#1F6FEB;--tint:#F4F4F5}}
 *{{box-sizing:border-box}} body{{margin:0;background:#fff;color:var(--ink);font-family:'Noto Sans SC',system-ui,sans-serif}}
 .wrap{{max-width:1180px;margin:0 auto;padding:40px 28px 96px}}
 .kicker{{font-size:12px;letter-spacing:.14em;color:var(--ink2)}}
 h1{{font-size:30px;margin:8px 0 6px}} .sub{{color:var(--ink2);font-size:14px}}
 video{{display:block;width:100%;border:1px solid var(--rule);margin-top:20px}}
 h2{{font-size:19px;margin:36px 0 10px}}
 table{{width:100%;border-collapse:collapse;font-size:13px}}
 th,td{{border:1px solid var(--rule);padding:8px 10px;vertical-align:top;text-align:left}}
 th{{background:var(--tint);font-weight:700}}
 td.f{{white-space:nowrap;color:var(--ink2);font-variant-numeric:tabular-nums;width:96px}}
 td.t{{width:46%}}
 td.img{{width:220px}} td.img img{{width:100%;display:block;border:1px solid var(--rule)}}
 td.say b{{color:var(--blue)}}
 .miss{{color:#B91C1C;font-size:12px}}
 .quote{{border-left:3px solid var(--rule);padding:2px 0 2px 14px;font-size:13px;color:var(--ink2);line-height:2;margin-top:10px}}
 .foot{{margin-top:28px;font-size:12px;color:var(--ink2);line-height:1.9}}
 a{{color:var(--blue)}}
</style></head><body><div class="wrap">
<div class="kicker">SHOT {shot} / {shotof} · 逐句审阅</div>
<h1>{title}</h1>
<div class="sub">帧 {f0}–{f1}（{dur} s）｜{n} 个字幕块｜每行左边是<b>那一刻的字幕</b>，右边是<b>同一帧的画面</b></div>
<video src="clip.mp4" poster="{poster}" controls preload="metadata" playsinline></video>

<h2>逐句对照：这句话说的是什么，画面在做什么</h2>
<table>
<tr><th>帧</th><th>字幕（此刻正在念的）</th><th>画面（同一帧）</th><th>画面里此刻出现的元素</th></tr>
{rows}
</table>
{extra}
<div class="foot">画面上的元素描述由镜头源码里的节拍注释整理（`src/scenes/{scene}.tsx`）；
每一行的帧号与该行字幕的起始帧一致，可以直接点视频拖动核对。<br>
上一镜 <a href="/review/{prev}">{prev}</a></div>
</div></body></html>"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--scene', required=True)
    ap.add_argument('--clip', required=True)
    ap.add_argument('--outdir', required=True)
    ap.add_argument('--subs', default='script/timeline.md')
    ap.add_argument('--stills', default='stills')
    ap.add_argument('--title', default='')
    ap.add_argument('--shot', default='01')
    ap.add_argument('--shotof', default='19')
    ap.add_argument('--say', default='{}', help='JSON：字幕块起始帧 → 画面描述')
    ap.add_argument('--f0', type=int, default=0)
    ap.add_argument('--f1', type=int, default=10 ** 9)
    ap.add_argument('--prev', default='')
    ap.add_argument('--extra', default='')
    a = ap.parse_args()

    import json
    says = json.loads(a.say) if a.say.strip().startswith('{') else {}
    subs = parse_subs(a.subs, a.f0, a.f1)
    if not subs:
        raise SystemExit('该区间没有字幕块：检查 --f0/--f1')

    f0, f1 = min(s['from'] for s in subs), max(s['to'] for s in subs)
    stills = {int(re.search(r'f(\d+)\.png', p).group(1)): p for p in glob.glob(os.path.join(a.stills, 'f*.png'))}

    rows = []
    for s in subs:
        f = s['from']
        # 找最接近该字幕起始帧的静帧（±12 帧内）
        cand = [k for k in stills if abs(k - f) <= 12]
        img = ''
        if cand:
            k = min(cand, key=lambda x: abs(x - f))
            img = f'<img src="{os.path.basename(stills[k])}"><div class="sub" style="margin-top:4px">f{k}</div>'
        else:
            img = '<span class="miss">（这一帧没有静帧，`still.sh` 补一张）</span>'
        say = says.get(str(f)) or says.get(s['id']) or ''
        rows.append(
            f'<tr><td class="f">f{f}–{s["to"]}</td>'
            f'<td class="t">{html.escape(s["text"])}</td>'
            f'<td class="img">{img}</td>'
            f'<td class="say">{say}</td></tr>'
        )

    extra = open(a.extra, encoding='utf-8').read() if a.extra and os.path.exists(a.extra) else ''
    os.makedirs(a.outdir, exist_ok=True)
    poster = os.path.basename(sorted(stills.values())[-1]) if stills else ''
    out = TEMPLATE.format(title=a.title or a.scene, shot=a.shot, shotof=a.shotof,
                          f0=f0, f1=f1, dur=round((f1 - f0 + 1) / 30, 1), n=len(subs),
                          rows='\n'.join(rows), extra=extra, poster=poster, scene=a.scene, prev=a.prev)
    p = os.path.join(a.outdir, 'index.html')
    open(p, 'w', encoding='utf-8').write(out)
    print(f'wrote {p}（{len(subs)} 行，含静帧 {sum(1 for r in rows if "<img" in r)} 张）')


if __name__ == '__main__':
    main()
