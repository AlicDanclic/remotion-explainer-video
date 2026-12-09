<h1 align="center">remotion-explainer-video</h1>

<p align="center">
  <img src="https://img.shields.io/badge/type-Agent_Skill-blue?style=flat-square" alt="type">
  <img src="https://img.shields.io/badge/format-SKILL.md-green?style=flat-square" alt="format">
  <img src="https://img.shields.io/badge/Remotion-4.0-0B84F3?style=flat-square" alt="remotion">
  <img src="https://img.shields.io/badge/Python-3.x-3776AB?logo=python&logoColor=white&style=flat-square" alt="python">
  <img src="https://img.shields.io/badge/requires-anything2explainer-orange?style=flat-square" alt="requires">
  <img src="https://img.shields.io/badge/license-MIT-green?style=flat-square" alt="license">
  <img src="https://img.shields.io/badge/repo-AlicDanclic-black?logo=github&style=flat-square" alt="repo">
</p>

<p align="center">
  把一份策划文档做成极简纸墨风中文科普视频：Remotion 代码动画 + edge-tts 配音 + 可选字幕与进度条 + 可访问预览站。
</p>

<p align="center">
  <a href="https://github.com/AlicDanclic/remotion-explainer-video">https://github.com/AlicDanclic/remotion-explainer-video</a>
</p>

## 目录

- [它解决什么问题](#它解决什么问题)
- [效果标尺](#效果标尺)
- [前置条件](#前置条件必须装-anything2explainer)
- [安装](#安装)
- [八阶段流程](#八阶段流程)
- [脚本](#脚本)
- [硬性原则摘选](#硬性原则摘选)
- [目录结构](#目录结构)
- [自检](#自检)
- [贡献](#贡献)
- [许可证](#许可证)
- [致谢](#致谢)

---

## 它解决什么问题

做科普视频的难点从来不是"写动画代码"，而是**反复返工**：字幕断在半句话中间、元素压住文字、
升了分辨率布局全乱、改一句话要重排全片帧号、渲染到一半断了得从头来。

这个技能把一条已经跑通的链路固化成规程：**文档 → 解说词 → 字幕断句 → 配音时间轴 →
代码分镜 → 分段渲染 → 预览站**，每一段都有可机械判定的完成标准，而不是"看起来差不多"。

它不是教程，是一套带强制校验的操作手册：坐标只有一处出处、文字必须登记进 Layout Tree、
渲染分段可续、改脚本有自检。

## 效果标尺

`assets/reference-frames/` 是样片《RAG 全栈科普》的 10 张关键帧（片头 / 参数记忆 / 点集 /
公式扫描 / 三栏对比 / 端到端 / 终端 / 反思标记 / 树搜索 / 五步导航），`README.md` 逐张说明
「这张看什么」。**动手前先看图**，比讲十遍"极简纸墨风"有用。

视觉语言：纯白底 `#FFFFFF`、黑墨 `#111111`、每镜头最多一个语义色；不用发光、扫光、粒子、
渐变、描边。深色霓虹风格只在用户点名时启用（`style: 'noir'`）。

## 前置条件：必须装 anything2explainer

**本技能不自带 Remotion 模板，缺了它一步都走不了。**

可编译的工程、字体、幕底、字幕组件、进度条、配音时间轴、质检脚本都在
`anything2explainer` 的 `template/` 里。

```bash
npx skills add anything2explainer
# 或在 pi 会话里：/skills add anything2explainer --global

# 确认存在再开工
test -f ~/.pi/agent/skills/anything2explainer/template/scripts/new_project.sh && echo OK
```

为什么内联不划算：那份模板 18MB，其中 17.7MB 是 NotoSansSC 字体。本技能只保留方法论与独创部分
（`kit.tsx` / `motion.tsx` / 分段渲染 / 预览站 / 质检脚本），体积不到 1MB。代价就是这条硬依赖。

## 安装

```bash
pip install numpy Pillow edge-tts
```

Remotion 依赖由模板脚本自己装，不需要在这里 `npm install`。

## 八阶段流程

| 阶段 | 干什么 | 完成标准 |
|---|---|---|
| 0 建项目 | `~/.pi/agent/skills/anything2explainer/template/scripts/new_project.sh <dir> <slug>` | `npx tsc --noEmit` 通过 |
| 1 文案 | 原文 → `narration_raw.txt` → `narration.txt`（逐句 + `｜` 切块） | 无 >16 字块；章数对得上 |
| 2 配音 | `tts_build.py`（edge-tts `zh-CN-YunxiNeural`） | 有 `audio.wav` 与 `timeline.ts`，时长落在要求区间 |
| 2.5 断句 | `rechunk_subs.py`（优先标点，块宽 ≤34em，孤块并回） | 「超出安全区 0」 |
| 3 镜头区间 | `gen_ranges.py` 按段落生成 `ranges.ts` | 覆盖全片、无空洞 |
| 4 图元与镜头 | `kit.tsx` + `shots/G1..G6.tsx` + `motion.tsx` | 每镜 `remotion still` 出图，无空帧 |
| 5 状态体检 | `state_check.py --frames fin_frames` | 0 失败：背景零运动、方向翻转 ≤4、每镜非空场 |
| 6 渲染 | `render_chunks.sh` → concat + 重封装配音 | mp4 时长 ≈ 音轨（差 <1s），尺寸正确 |
| 7 预览站 | `preview_site.py` + systemd unit | 外网能开；Range 请求返 206 |
| 8 交付 | 交付说明 + 分镜表 + 成片 | 用户能直接点开看 |

## 脚本

| 脚本 | 作用 |
|---|---|
`rechunk_subs.py` | 字幕断句重排，**只动 `｜` 位置、文本一字不改**，带断言与宽度统计 |
`gen_narration.py` | 从原文生成逐句稿件 |
`gen_ranges.py` | 生成镜头区间，可补关键帧软链 |
`render_chunks.sh` | 分段渲染 + concat + 重封装配音，幂等可续 |
`check_subtitles.py` | 字幕三条硬判据：居中偏差 ≤2px、底边 < 进度条 −2px、宽 ≤ 安全区 |
`verify_narration.py` | 逐句核对：去掉 `｜` 后与原文逐行相同 |
`state_check.py` | 极简风体检：背景零运动、无往复、每镜非空场 |
`motion_check_light.py` | 轻量动作检查（不需要完整渲染） |
`tightness_check.py` | Layout Tree 松紧检查：元素贴合、文字外环有墨迹（压字） |
`text_audit.py` | 逐镜文字审计：颜色字面值、文字是否都进了 Layout Tree |
`make_review.py` | 生成单镜审阅页（片段 + 关键帧 + 解说词原文 + 对照行） |
`preview_site.py` | 带 Range 支持的预览站；默认页自动挑交付片，不写死文件名 |
`dump_leaves.ts` | 从场景导出 Layout Tree 叶子（供 tightness/审计用） |
`selftest_all.py` | 离线自检：脚本能编译、无参数不崩、文档不指空、没有残留 |

## 硬性原则摘选

完整 23 条在 `SKILL.md`，全部来自实际返工。最有价值的四条：

**坐标只有一处出处** —— `SP=8` 栅格 + `grid.ts` 的相对函数（`below`/`rightOf`/`split`/`center`），
每个节点带 `expr`，`assertTree()` 在 bundle 时自检越界与重叠。镜头里禁止 `top={88}` 这类魔数。

**禁止 flex/grid 参与定位** —— 只能 `position:absolute` + Layout Tree 矩形。浏览器算出的坐标
拿不到数值、进不了 Layout Tree，断言就失效，压字只能在成片里发现。

**文字必须登记** —— 所有文字走 `textLeaf()`，高度只取 `LINE.*`。手算 `body.y + body.h - N`
又没登记，会得到「重叠加断言全绿」这种最坏结果。

**分辨率只改 `KS`** —— `KS=1.5` 出 1920×1080，整棵树外层 `transform: scale(KS)`，
布局仍按 1280×720 算，断言与 `expr` 全部继续有效，字体矢量放大不糊。

## 目录结构

```text
remotion-explainer-video/
├── SKILL.md                 硬性原则（23 条）+ 流程 + 常见命令
├── scripts/                 见上表
├── references/
│   ├── pipeline.md          八阶段与每阶段完成标准
│   ├── lessons.md           踩过的坑（动手前必读）
│   ├── minimal-review.md    逐镜评审 19 条硬判据
│   ├── layout-tokens.md     栅格 / Layout Tree / 定位方式
│   ├── style-minimal.md     极简纸墨风规范
│   ├── chrome.md            字幕 / 进度条 / HUD 三档可选
│   ├── kit.md               图元与持续动作件清单
│   ├── resolution-and-subtitles.md  分辨率与字幕返工最多的两块
│   ├── plan-to-video.md     Manim 风格策划案的映射表
│   ├── template.md          模板依赖的构成与安装
│   └── trigger-tests.md     触发路由的验证清单
└── assets/
    ├── reference-frames/    样片 10 张关键帧（视觉标尺）
    └── templates-*.txt      建工程时要落盘的图元/栅格/场景模板快照
```

## 自检

不需要 Remotion 工程就能跑：

```bash
python3 scripts/selftest_all.py          # 全部，70 项
python3 scripts/selftest_all.py usage    # 只跑某一组（compile/usage/rechunk/preview/docs/hygiene）
```

覆盖：脚本编译、无参数不抛 traceback、字幕重排文本不变、预览页不写死片名、
文档引用的 reference 都存在、description ≤1024 且含关键触发词、无个人信息与残留缓存。

## 贡献

欢迎提 Issue 与 PR。改动后请先跑 `python3 scripts/selftest_all.py`，
并保持 `SKILL.md` 的 description 在 1024 字符以内。

## 许可证

本项目采用 **MIT** 许可证，详见 [LICENSE](LICENSE)。

## 致谢

- [Remotion](https://www.remotion.dev/) — 代码化视频渲染
- [edge-tts](https://github.com/rany2/edge-tts) — 中文配音
- [anything2explainer](https://github.com/Vincentwei1021/anything2explainer) — 提供可编译模板与字体
- [Agent Skills 规范](https://agentskills.io/specification)
- [shields.io](https://shields.io/) — 本页徽章来源
