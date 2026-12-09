---
name: remotion-explainer-video
description: 把一份策划文档 / 文章做成极简纸墨风（纯白底、黑墨线、语义色少量辅助）的中文科普视频，Remotion 代码动画 + edge-tts 配音 + 可选字幕/进度条，并产出可长时间访问的预览站点；所有元素坐标由 tokens+计算函数推出（禁写魔数，对齐 layout-engineer 的 expr 纪律）。Use when the user gives a 分镜策划案 / 讲解稿 / 技术文档 and asks 做视频、做成片子、Remotion 动画、科普视频、极简风格、加配音字幕、渲染成 mp4、跑预览页；also when fixing 风格太花/高对比刺眼、字幕或导航栏要可选、元素位置对齐、节奏与停留、渲染中断 问题。Do NOT use for 实拍剪辑、口播数字人、复刻已有视频。
---

# remotion-explainer-video

本 skill 是「文档 → 解说词 → **字幕断句** → 配音时间轴 → 代码分镜 → 分段渲染（**分辨率由 `KS` 比例化**）→ 预览站」这条链路的**项目级操作规程**，来自一条已交付的样片：《RAG 全栈科普》（1 章 / 19 镜头 / 8′42″ / 1920×1080@30fps；设计坐标系 1280×720 经 `KS=1.5` 等比放大）。

**先看标尺**：`assets/reference-frames/` 是样片 10 张关键帧（片头 / 参数记忆 / 点集 / 公式扫描 / 三栏 / 端到端 / 终端 / 反思标记 / 树搜索 / 五步导航）+ `README.md` 逐张说明"这张看什么"，动手前先建立视觉预期。
**再读规程**：`references/pipeline.md`（八阶段与每阶段完成标准）。踩过的坑在 `references/lessons.md`，**动手前必读**。
**逐镜评审清单**：`references/minimal-review.md`（19 条硬判据：文字重叠 / 线太浅 / 浅色文字 / 多余说明 / 图标要用真的 / 背景与状态 / 一镜一确认 / 发布单端口 / 公式框 / 面板高反推 / 竖向倒推 / 换页两树 / 字幕断句·居中·不压进度条 / 比例化分辨率 / 尺寸由墨迹反推 / **定位只准 absolute + Layout Tree、禁 flex 参与布局**）。
**分辨率与字幕**：`references/resolution-and-subtitles.md` —— 升 1080p 只改 `KS`、字幕断句优先级、整行居中补偿、字幕不压进度条、标签与框尺寸反推。这两块返工最多，改画面之前先读。
**策划案映射**：用户给的是 Manim 风格的策划案时，先看 `references/plan-to-video.md` 的映射表（Manim 动效 → Remotion 纯函数实现）。

## 硬性原则

1. **默认极简纸墨风**（`references/style-minimal.md`）：纯白底 `#FFFFFF`、黑墨 `#111111`、语义色每镜头 ≤1 个。**不用**发光、扫光、循环光点、粒子、点阵幕底、渐变、文字描边。深色霓虹风格只在用户点名时使用（`style: 'noir'`）。
2. **底部 chrome 全部可选**：章节进度条 / 字幕 / HUD 各有 `off | minimal | plain | full` 三档（`references/chrome.md`）。`off` 时组件返回 `null`，配音与时间轴不受影响；内容带高度由 chrome 反推，关掉就自动变大，**永远不压字幕带**。
3. **坐标只有一处出处**（`references/layout-tokens.md`）：所有位置由 `SP=8` 栅格 + `grid.ts` 的相对函数（`below` / `rightOf` / `split` / `stack` / `center`）推出，镜头里**禁止魔数**（`top={88}` 这种写法一律改写）。每个节点带 `expr`（如 `"below(title, SP*2)"`），`assertTree()` 在导入时自检越界与重叠。
4. **文案权属用户**：用户给了策划文档，解说词就**逐句取原文**，只做「分句 + ≤16 字字幕切块」，不改一个词。要改写必须先拿到明确同意；改一句就要重跑配音、重排全部帧号（最贵的返工点）。
5. **画面全部代码绘制**：不引入外部素材帧；图标用图元组合。
6. **一个镜头一个主角**：白底上靠**字号与留白**建立层级（display 96–120 / h1 52–60 / h2 32–36 / body 22–24），主角占内容区 ≥40% 面积；不靠发光与彩色。
7. **持续动作 + 落位停留**（`motion_check.py` 量化）：每个镜头都要有**有意义的**动作（描线 / 打字机 / 逐格点亮 / 数字滚动 / 指针扫描），入场后不许静止 >3 s；末拍元素落位后停 ≥30 帧再离场。极简风格下**不能用光带与光点凑动作**——必须让内容本身在动（改变量行、逐条划重点、公式逐项推导）。
8. **事实有出处**：画面上的数字、英文术语、公式必须能在用户给的原文档里找到；示意数据在画面语境里标注为示例。
9. **文字必须登记、且不许与任何非父元素重叠**（见 `references/minimal-review.md` §1）：所有文字用 `textLeaf()` 进 Layout Tree，高度只取 `LINE.*`；断言对"文字重叠"直接抛错。手算 `body.y + body.h - N` + 没登记 = 重叠加断言全绿，这是最常见的事故形态。
10. **语义结构线用深墨**（§2）：网络连线 / 流程边 / 数据流一律 `INK × 0.65–0.75` 1px；浅灰只给发丝线与边框。`INK2/INK3` 统一 `#4B5563`——**浅灰不用于文字**（§3）。
11. **多余说明一律删**（§4）：数数（`每排 9 本`）、描述动作（`抽出一本`）、重复副标、背景常识，四类必删；留下的只有镜头标题 / 结构标签 / 结论句 / 语义色强调句。删字后腾出的高度要还给结构，不是变成留白。
12. **图标用开源 SVG**（§5）：Lucide（ISC）的 `book / book-open / books / file-text / search`，把 path 内联进 `src/design/icons.tsx`（`strokeWidth` 1.4–1.5），文件头写明 License。重复小单元（一排书）用轻量正面图组件，别每本都完整图标。
13. **公式不朗读、用边框强调**（`minimal-review.md` §9–§10）：① 解说词把原文公式句换成「如视频中公式所示」（**不要**留符号串——它会进字幕；**不要**用 `## silent`——没人读的字幕更糟）；② 画面在该句起始帧用 1px 边框盒把公式框住（框高 `SP*11`、衬线 32px、框下 1SP 放两态对照）；③ **不要**用 KaTeX 排复杂分式（隐形 strut 撑高 12–16px → 公式重叠）；④ 改完立刻重跑 `tts_build.py` + `gen_ranges.py`，这一镜会变短、后续帧号整体前移。
14. **面板/列表高度由内容反推**（`minimal-review.md` §11）：`panelH = 表头 + N*行高 + (N-1)*行距 + 内边距`。
先算行、再定面板；行距 ≥ `2SP`（8px 会糊）。反过来写一定溢出。
15. **画面不写"数不出来"的数字**（§12）：具体次数 / 维度 / 条数，要么有出处、要么画面能数出来；
否则删数字改用量级（"差一个数量级"）或相对长度（对比条）。口播可以给量级，画面不要给假数。
16. **竖向预算从底部倒推**（`minimal-review.md` §13）：底部有 2 段以上时，先算底部总高，主体取剩余，最后一件的底边 ≤ `CONTENT.y + CONTENT.h`。
17. **"三种做法"这类对比讲解：换页 + 真实文本演示**（`minimal-review.md` §15）：抽象格子只能表达粒度，表达不了"断在词中间 / 保留完整句 / 意思转弯处"；换页后单栏放一段真实中文文本，三种切法用不同的线型语言依次演示。**换页要把两页拆成两棵 Layout Tree**（`s06a` / `s06b`），否则两页元素互相判重叠。
18. **字幕断句优先标点，字数只是上限**（`resolution-and-subtitles.md` §2）：断点优先级 句末 > 分句 > 词边界；
    块宽上限放宽到 34em（≈1088px，安全区 1152）；<12 字的孤块并回前块；助词两侧 / 英文词内部 / 数字单位内部禁断。
    工具 `scripts/rechunk_subs.py` 自带断言「去掉 ｜ 后逐行 == 原文」，改完必须重跑 `tts_build.py` + `gen_ranges.py` + `verify_narration.py`。
19. **字幕整行居中，且绝不压进度条**（§3–§4）：满宽 + `textAlign: center`（不用 flex）+ `translateX(10px)` 视觉补偿
    （中文标点字形重心偏左）；`SUB_TOP = H - BAR_H - SUB_BAR_GAP - SUB_H`，不能写 `H - SUB_H - SP*2`（会压进度条 8px）。
    验收用 `scripts/check_subtitles.py --png 帧图…`：居中偏差 ≤2px、字幕底与进度条间距 ≥2px、宽度 ≤ 安全区。
20. **分辨率比例化：只改 `KS`，布局别动**（§1）：`KS = 1.5` 输出 1920×1080，整棵树外层 `transform: scale(KS)`，
    布局仍按 1280×720 计算 → `assertTree` / `tightness` / 所有 `expr` 继续有效，字体矢量放大不糊。
    必做两件事：所有 `<svg>` 画布改 `width={W} height={H}`；chrome 内字号与补偿量**不能再乘 KS**。
21. **尺寸由实测墨迹反推**（§5）：标签列宽 ≥ 字数 × 字号 × 1.05；框高 = 内容行盒 + 上下内边距（行盒只取 `LINE.*`）；
    文字矩形单独 `textLeaf` 登记并 `parent` 指向框。按 `SP` 取整就交差 = 迟早压字。
22. **定位：只准 `position: absolute` + Layout Tree 的矩形，不准自动流式排版**（`layout-tokens.md`「定位方式」）：
    `left/top` 必须取 `L.xxx.x` / `L.xxx.y`；**禁止** `display: flex/grid`、`margin/gap` 参与定位
    （浏览器算出的坐标拿不到数值 → 进不了 Layout Tree → 断言完全失效，压字只能在成片里发现）。
    允许的例外三类：满画布包裹层 `inset: 0`（Paper / Push / 换页壳，无几何含义）、文本自身对齐 `textAlign`、
    纯视觉补偿 `transform: translateX(10px)`（须在外层留余量）。镜头里也不许出现 `body.y + body.h - 40` 这类算术。
    自查：`grep -nE "display: *'?(flex|grid)" src/scenes/*.tsx` 无输出；`grep -nE "\.y + .*\.h - [0-9]" src/scenes/*.tsx` 无输出。
23. **一镜一渲一发布（等用户确认再前进）**（§7）：每镜单独 mp4 + 审阅页（片段 / 关键帧 / 该镜解说词原文 / 保留·改掉·坐标·语义色四行对照 / 待定项）；单端口常驻（§8）。

## 流程（详见 `references/pipeline.md`）

| 阶段 | 动作 | 完成标准 |
|---|---|---|
| 0 建项目 | **先确认 `anything2explainer` 已安装**，再用 `~/.pi/agent/skills/anything2explainer/template/scripts/new_project.sh <dir> <slug>`；改 `src/config.ts` 的 `slug` / `title` | `npx tsc --noEmit` 通过，`remotion still Overlay` 出图 |
| 1 文案 | 原文档 → `script/narration_raw.txt`（段落级原文）→ `script/narration.txt`（逐句 + `\|` 切块，段间空行 = 一个镜头） | 无 >16 字块；`grep -c '^# CHAPTER'` 等于章数 |
| 2 配音时间轴 | `python3 scripts/tts_build.py`（edge-tts `zh-CN-YunxiNeural` +0%） | 有 `public/assets/<slug>/audio.wav` 与 `src/common/timeline.ts`；成片时长落在用户要的区间 |
| 2.5 字幕断句 | `scripts/rechunk_subs.py`（优先标点、块宽 ≤34em、孤块并回） | 报 `超出安全区 0`，≥50% 宽度的块占多数 |
| 3 镜头区间 | 由段落自动生成 `src/shots/ranges.ts`（首尾相接：[段首 from−8, 下段首 from−9]） | 区间覆盖全片、无空洞 |
| 4 图元与镜头 | `src/kit.tsx`（图元 + 持续动作件）+ `src/shots/G1..G6.tsx`（每文件 4–6 镜头）+ `src/motion.tsx`（全片持续动作层） | 每镜头能在 `remotion still` 出图，无空帧；承接元素的坐标与参数与上一镜一致 |
| 5 状态体检 | `scripts/state_check.py --frames fin_frames --storyboard 分镜表.md`（极简风格不追"一直在动"；查的是背景零运动 / 方向翻转 ≤4 / 每镜非空场） | **0 失败**：`bgMove ≈ 0`、`osc ≤ 4`、`peakInk ≥ 0.4%` |
| 6 渲染 | `scripts/render_chunks.sh` → `ffmpeg concat` + 重封装配音（**改过代码先删 `renders/chunks/`**，否则会把旧段拼进新片） | mp4 时长 ≈ `audio.wav`（差 <1 s），有音轨；`ffprobe` 尺寸 = `OUT_W × OUT_H` |
| 7 预览站 | `scripts/preview_site.py` + systemd unit（`scripts/preview-site.service.example`） | 外网 IP:端口 打开可见页面；mp4 的 Range 请求返回 206 |
| 8 交付 | `交付说明.md` + `分镜表.md` + 成片 | 用户能直接点开预览站看片 |

触发路由的验证清单在 `references/trigger-tests.md`（应触发 13 条 / 不应触发 7 条）。

## 前置条件：必须装 anything2explainer

**本 skill 不自带 Remotion 模板，缺了它一步都走不了。** 所有可编译的工程、字体、字幕与进度条组件、时间轴和质检脚本都在 `anything2explainer` 的 `template/` 里。

```bash
# 安装（任选其一）
npx skills add anything2explainer
# 或在 pi 会话里：/skills add anything2explainer --global

# 确认存在再开工
test -f ~/.pi/agent/skills/anything2explainer/template/scripts/new_project.sh && echo OK
```

建项目：

```bash
zsh ~/.pi/agent/skills/anything2explainer/template/scripts/new_project.sh <目标目录> <slug>
cd <目标目录> && npm install
```

为什么内联 18MB 字体、幕底、字幕组件、进度条和时间轴并不划算：那 18MB 几乎全是字体（NotoSansSC 一个就 17.7MB）。本 skill 只保留方法论与独创部分。**代价是这一条硬依赖，不接受「模板稍后再说」**——没有它就出不了图。

## 常用命令

```bash
# 字幕断句重排（只动 ｜ 的位置，文本一字不改；自带断言 + 宽度统计）
python3 <skill>/scripts/rechunk_subs.py script/narration.txt --check    # 先看统计
python3 <skill>/scripts/rechunk_subs.py script/narration.txt            # 就地改（自动 .bak）

# 配音 / 时间轴（改一句会自动只重合成那一句）
cd <project> && python3 scripts/tts_build.py

# 单帧验图（先 bundle 一次，之后反复 still 很快）
npx remotion bundle src/index.ts --out-dir build_dev --log=error
npx remotion still build_dev Video stills/s01_118.png --frame=117 --log=error

# 分段渲染 + 拼接（2 核机器必用；幂等，已渲过的段会跳过）
bash <skill>/scripts/render_chunks.sh <project> 6

# 文字审计（每条都要问："删掉这句观众会看不懂吗"）
python3 <skill>/scripts/text_audit.py src/scenes/*.tsx

# 状态体检（极简风格；缺 frame_XXXX.jpg 软链时 gen_ranges.py --linkframes 会补）
python3 <skill>/scripts/state_check.py --frames fin_frames --storyboard 分镜表.md

# 布局自检：bundle 时自动跑 assertTree（越界 / 同组重叠 / expr 缺失 直接抛错）
npx remotion bundle src/index.ts --out-dir build_dev --log=error | grep layout

# 离线自检（不需要 Remotion 工程；改脚本后先跑这个）
python3 <skill>/scripts/selftest_all.py

# 预览站
systemctl restart <你的 unit 名> && curl -sI http://127.0.0.1:8080/

# 分辨率：只改 tokens 的 KS（1 → 720p，1.5 → 1080p），再全片重渲
grep -n 'export const KS' src/design/tokens.ts
```

## 图元与持续动作

`references/kit.md` 是图元清单（调色板 / 文字阶梯 / 盒标 / 关系 / 语义图元 / **持续动作件** `FlowDot`·`Packet`·`ScanBand`·`Glide`）。写镜头前先读它，尤其是「持续动作件」一节——过 `motion_check` 靠的就是这部分。

## 目录约定

```
<project>/
├── script/narration_raw.txt   原文（未切块）
├── script/narration.txt       逐句 + 字幕切块（TTS 输入）
├── script/timeline.md|json    逐句帧号（tts_build 生成）
├── src/design/tokens.ts       KS（分辨率开关）/ SP / TYPE / CONTENT —— 唯一数字出处
├── src/config.ts              片名 / 章 / HUD / 流程轨 / 片尾
├── src/kit.tsx                图元库 + 持续动作件（FlowDot/ScanBand/Packet/Glide）
├── src/motion.tsx             全片持续动作层（过 motion_check 的关键）
├── src/shots/ranges.ts        镜头区间（由 narration 段落自动生成）
├── src/shots/G1..G6.tsx       30 个镜头
├── 分镜表.md                  镜头表（motion_check / 交付用）
├── fin_frames/                成片逐帧（QC 用）
└── renders/                   分段 + 成片
```

## 复用件（本 skill 自带，`references/skill-overview.md` 有构成说明）

- `scripts/render_chunks.sh` — 按章分段渲染 + concat + 重封装配音（含失败重试与幂等跳过）
- `scripts/state_check.py` — 极简风格的体检：背景零运动 / 无往复（方向翻转 ≤4）/ 每镜非空场
- `scripts/text_audit.py` — 文字审计（颜色白名单 / 逐条列出文本并提示疑似多余 / 文字是否登记进 Layout Tree）
- `scripts/verify_narration.py` — 核对时间轴正文与原文档逐字一致，并列出所有已声明的替换（公式句替换必须声明在这里）
- `scripts/motion_check_light.py` — 仅深色片（noir）兼容用
- `scripts/rechunk_subs.py` — **字幕断句重排**（优先标点 / 块宽上限 / 孤块并回 / 自带「文本未变」断言 + 宽度统计）
- `scripts/check_subtitles.py` — **字幕实测校验**（居中偏差 / 是否压进度条 / 是否超安全区，全部从帧图里量，不看图也能判）
- `scripts/gen_ranges.py` — 由 `narration.txt` 段落 + `timeline.ts` 生成 `ranges.ts` 与 `分镜表.md` 骨架
- `scripts/preview_site.py` — 支持 Range 的预览站（64MB mp4 拖动秒开）
- `scripts/preview-site.service.example` — systemd unit 模板（改项目路径与端口即可）
- `assets/reference-frames/` — 样片关键帧（视觉标尺）
- `references/plan-to-video.md` — Manim 策划案 → Remotion 实现的映射表（动效词汇 / 结构 / 三个常见误译）
- `references/style-minimal.md` — **默认风格**：白纸黑墨 + 每镜 ≤1 语义色；禁光效/光点/粒子/幕底
- `references/chrome.md` — 字幕 / 进度条 / HUD 三档可选，内容带高度由 chrome 反推
- `references/layout-tokens.md` — 8px 栅格 + below/rightOf/split/stack 相对定位 + expr 校验（禁魔数）
- `references/minimal-migration.md` — 从 noir 迁到 minimal 的逐项清单（配置 / 色 / 图元 / 动作 / 质检 / 顺序 / 常见偏差）
- `references/minimal-review.md` — **逐镜评审清单**（18 条硬判据 + 验证方式），每次收镜头前对照
- `references/resolution-and-subtitles.md` — **分辨率比例化（KS）+ 字幕断句/居中/不压进度条 + 尺寸由墨迹反推**
- `assets/templates-icons.tsx.txt` — 图标库（Lucide ISC 内联 path + `BookFront` 封面正面图）
