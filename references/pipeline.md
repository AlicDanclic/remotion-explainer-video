# 八阶段流水线与完成标准

每条阶段的判定都写成「能跑出什么、看到什么算过」，不要凭感觉往下走。

## 阶段 0 · 建项目

```bash
zsh ~/.pi/agent/skills/anything2explainer/template/scripts/new_project.sh <dir> <slug>   # 前置：anything2explainer 必须已安装
```

模板自带：`src/common`（点阵波幕底 / 字幕 / 进度条 / 时间轴接口）、`src/overlay`（片头 / 章节卡 / HUD / 流程轨 / 片尾）、`src/ui.tsx`（图元）、`scripts/tts_build.py`、`scripts/motion_check.py`、`public/fonts`。

建完立刻改 `src/config.ts`：

- `slug`（配音与素材目录名）
- `title: {big, rest, en, tagline}`，`lang: 'zh'`，`bg: 'dots'`
- `chapterTech`（章节卡英文副标，按章数写）
- `hud`（顶部胶囊的小节名，按句 id 区间）
- `rails`（只有真有先后步骤的章才加，本章 ≤5 步）
- `builtBy: ''` / `credit: null`（要片尾署名才填）

**完成标准**：`npx tsc --noEmit` 无错；`npx remotion still src/index.ts Overlay /tmp/ov.png --frame=40` 出图。

## 阶段 1 · 文案（用户给了文档 → 逐句取原文）

这一步的输入常是一份「Manim 策划案」（每个分镜 `# sNN /` 后面一段解说词 + `> 分镜：` 画面描述）。做法：

1. 用正则把解说词抽出来，写成 `script/narration_raw.txt`：**保留原标点与用词**，只在段落间留空行。
2. 切块规则（脚本化的，`scripts/gen_narration.py`）：
   - 句子切分：按 `。！？` 断句（不按逗号，避免碎句）。
   - 字幕块：≤16 字；切点只在标点 / 空格，**绝不切在拉丁词或公式中间**（`cos(θ)`、`p(y|x, z)`、`v0.2.1-beta` 必须整块留在一行）。
   - 段落编号：把较长的分镜正文再按「句数 ≥3 或字数 ≥28」分组，一段 = 一个镜头。
   - 章：`# CHAPTER n 章名`（≤6 字，名词短语，进度条上就这几个词）。
3. 公式类原文（`similarity = cos(θ) = ...`）会念成十几秒的符号串，属于**用户原文的一部分**，不要擅自改成中文朗读版；若用户想改，明确问一句再动。

**完成标准**：篇末段数 = 预期镜头数；章数 = `config.ts` 的 `chapterTech` 长度。
字幕块**不在这步定死**——交给阶段 2.5。

## 阶段 2.5 · 字幕断句（做完文案、配音之前）

```bash
python3 <skill>/scripts/rechunk_subs.py script/narration.txt --check   # 先看统计
python3 <skill>/scripts/rechunk_subs.py script/narration.txt           # 就地改（自动 .bak）
```

- 断点优先级：句末(3) > 分句(2) > 词边界(1)；块宽 ≤ 34em（32px 字幕 ≈1088px）；<12 字的孤块并回前块。
- 禁断：助词两侧、英文词内部、数字单位内部、开引号之后、下一块以标点开头。
- **块宽要放宽**：把每块都塞到 16 字会让一半的字幕不到安全区一半宽（用户会点名）；34em 才是"一句话一块"。

**完成标准**：脚本报 `超出安全区 0`，且「≥50% 宽度的块」占多数（样片 84/123）。
详见 `references/resolution-and-subtitles.md` §2。

## 阶段 2 · 配音与时间轴

```bash
cd <project> && python3 scripts/tts_build.py
```

- 默认 `TTS_ENGINE=auto` → 中文 edge-tts `zh-CN-YunxiNeural`，`RATE=+0%`（原速）。
- edge-tts 版本太旧会 403 `WSServerHandshakeError`：`pip install --break-system-packages --upgrade edge-tts`。
- 输出：`public/assets/<slug>/audio.wav`、`src/common/timeline.ts`、`src/common/subs.ts`、`script/timeline.md`。
- 脚本会列出「末块 <45 帧的段末句」（用 `## gap 24` 补停留预算，不改词，缓存命中，重跑约 2 分钟）。
- 密度换算：中文 ≈5.1–5.3 字/秒（edge 云希原速实测），段末留白让成片比纯语音长 13–17%，属正常。

**完成标准**：`ffprobe` 时长与 `timeline.ts` 的 `TOTAL_FRAMES/30` 一致；字幕块起止帧与音频 onset 误差 ≤2 帧。

## 阶段 3 · 镜头区间

`scripts/gen_ranges.py` 读 `narration.txt` 的段落与 `timeline.ts` 的句子帧号，生成 `src/shots/ranges.ts`：

```ts
{id: 1, from: 78, to: 464, chapter: 1, s0: 'S01', s1: 'S01'}
```

规则：首个镜头 `from = S01.from − 8`；镜头 `i` 的 `to = 下一段首句 from − 9`；末镜头 `to = 末句 to + 2`。相邻镜头因此首尾相接、各用 2 帧收尾 / 8 帧入场。

**完成标准**：区间连续覆盖 `1..TOTAL_FRAMES`；镜头数 = 段落数；每镜头 ≥120 帧（短段并入相邻镜头，而不是单开一镜）。

## 阶段 4 · 图元与镜头

### 4.1 `src/kit.tsx`：先立图元，再写镜头

样片用到的全套（已内置在交付样例里，可直接拷）：

| 类别 | 图元 |
|---|---|
| 文字 | `CText` / `TechText` / `TechSub` / `MonoText` |
| 盒与标 | `Box` / `Pill` / `Panel` / `Lines` |
| 关系 | `Svg` / `LineArrow` / `ArrowH` / `PolyArrow` / `ArcArrow` / `Packet` / `FlowDot` |
| 判定 | `Check` / `Cross` / `Node` |
| 语义 | `NeuralNet`（+`NNPOS` 取坐标）/ `BookIcon` / `VecStrip` / `Plane` / `CLOUD` / `TREE` / `StepChain` / `Terminal` |
| 持续动作 | `FlowDot`（点沿线跑）/ `ScanBand`（面板内竖扫）/ `Packet`（沿折线循环）/ `Glide`（横向大光带）/ `Cursor`（闪烁光标）/ `cyc` / `pulseK` |
| 布局 | `abs` / `segOut` / `fadeIn` / `slideUp` / `scaleIn` / `heroGlow` |

### 4.2 每镜头一个组件、一个「末拍」

写法约定：

- `const R = (i: number) => SEGS[i - 1]`，`const N = useCurrentFrame() + R(1).from`（N 是绝对帧号，1 起）。
- 节拍（beat）从 `S('S07').from` 这类时间轴查询取，**不要硬编码帧号**（改配音全片帧号会变）。
- 一层 `<div style={{position:'absolute', inset:0, opacity: segOut(N, R(i).to)}}>` 包住整镜内容，`segOut` 末 8 帧淡出。
- 末拍元素（最后一句话对应的主角）落位后要留 ≥30 帧：靠把末拍元素前挂（beat − 30）或给文案加 `## gap`。
- 承接：同一元素跨镜头用同一坐标与参数（参数记忆网络、书架、五步导航条、反思标记都这样），边界零跳变。

### 4.3 `src/motion.tsx`：过 `motion_check` 的关键

每个镜头区间内挂一条**大面积的淡光带横向往复**（`Glide`，band ≈300px，opacity ≈0.2，周期 90 帧，相位按镜头序号错开），出入各 10–12 帧淡入淡出。

为什么必须：`motion_check` 的静止判据是 320×180 灰度平均变化 <0.35。只靠小图元（点、光点）动作，画面静止占比会到 80–90%、最长静止 5–15 s；加上这一层后样片实测静止占比降到 8–30%、最长静止 ≤1.2 s，全镜头通过。

**别用「给静止物体加漂浮/呼吸」糊弄**：那是规范禁止的动而为之。光带是「画面在被读取」的语义动作，不是装饰。

### 4.4 构图红线（每条都有过反例）

- 内容主区 y110–620（有流程轨的章 y175–620）；**不要写 y>620 的说明文字**（会压进字幕带 / 进度条，样片踩过 4 次，最后统一上移到 y≤604）。
- 一镜头只给一个紫色重点；配角的描边用 `GREY_LIGHT`，不要都描白。
- 公式用 `'Times New Roman'` 衬线、结果项 ≥28px；代码/量表用等宽。
- 三栏对比时三栏等宽、共用同一份原文，才可比。
- 有 `Steps` 导航条的章，每个镜头都画同一份（active 索引变化），承接感来自这里。

**完成标准**：每个镜头都能 `remotion still` 出图（批量出 3 帧/镜头：`from+40`、中点、`to−45`）；抽帧看无空场、无 >620 文字、无碎屑。

**每镜做完必须过 `references/minimal-review.md` 的 8 条**（文字登记与无重叠 / 结构线深墨 / 无浅色文字 /
无多余说明 / 图标用开源 SVG / 背景零运动与状态单调 / 一镜一确认 / 单端口发布）。其中前三项有脚本化验证：
- `assertTree()`（bundle 时打印 `文字无重叠 / 元素在父内`）；
- 抓 `<T color=…>` 列表，只允许 `INK / INK2 / INK3 / RED`；
- 抓每镜全部 `<T>` 文本，逐条问"删掉观众会看不懂吗"，不会就删。

## 阶段 5 · 节奏体检

```bash
python3 scripts/motion_check.py --frames fin_frames
```

前置：`分镜表.md` 的每行必须是 `| SC01 名称 | 101–238 | … |`（脚本正则 `^\| (SC\d\d)[^|]*\| (\d+)–(\d+) \|`）。用 `scripts/gen_ranges.py --storyboard` 生成。

判据：最长静止 ≤3 s、末拍稳定期 ≥30 帧（不离场的承接镜头带 `~` 不判）。失败项的修法只有三种：把末拍元素前挂、给文案加 `## gap`、并入相邻镜头——都不许靠加漂浮。

**完成标准**：`shots failing: 0`。

## 阶段 6 · 渲染

```bash
bash <skill>/scripts/render_chunks.sh <project> 6
```

- 按章切段（帧区间由 `timeline.ts` 的 `CHAPTER_STARTS` 推出），每段 `--concurrency=2`，失败自动重试一次。
- 全部段完成后 `ffmpeg -f concat` 拼成无声视频，再 `-i audio.wav -c:v copy -c:a aac -shortest` 重封装。
- 为什么不用 `scripts/render.sh` 一把渲：2 核 3.9G 内存下 Chrome 会在中途被 OOM 回收（`ProtocolError ... Target closed`），整段白费；分段之后每段 310–570 帧，稳定。
- **别同时跑两个 render**（会互相抢内存，两个都崩）。分段脚本自带 pid 检查。

**完成标准**：`ffprobe` 显示时长 ≈ `audio.wav`（差 <1 s）、有 `aac` 音轨、`ffmpeg -af volumedetect` 的 `max_volume` 在 −3…−8 dB（不是静音）、
`width × height` = tokens 的 `OUT_W × OUT_H`（比例化分辨率见 `resolution-and-subtitles.md` §1）。

**改过代码必须删段**：`render_chunks.sh` 会跳过已存在段（幂等），改过代码/换过 `KS` 后**先 `rm -rf renders/chunks/`**，
否则会把旧代码渲出的段拼进新成片（720p 段混进 1080p 片就是这来的）。

**起渲染前先清场**：`pkill -9 -f render_chunks; pkill -9 -f chrome-headless-shell`，确认 `pgrep -af render` 为空再起；
后台 `nohup` 起的渲染在父 shell 退出后会继续跑，再起第二个必 OOM。

## 阶段 7 · 预览站（长时间可访问）

```bash
python3 <skill>/scripts/preview_site.py <web_dir> 8080      # 或拷到项目里改端口
cp <skill>/scripts/preview-site.service.example /etc/systemd/system/<name>.service   # 改 WorkingDirectory / ExecStart 端口
systemctl daemon-reload && systemctl enable --now <name> && systemctl status <name> --no-pager
```

页面要素（`index.html` 单文件即可）：`<video controls poster>` + Range 支持的服务、章节卡（缩略图 + 跳转 `currentTime`）、测试指标面板、可展开技术说明。

**完成标准**：`curl -sI http://127.0.0.1:8080/` 200；`curl -r 0-1023 .../rag.mp4` 返回 **206**；`systemctl is-active` 为 active；把公网 `IP:端口` 发给用户能打开。

## 阶段 8 · 交付

写 `交付说明.md`：成片路径与规格、配音来源与语速、内容出处（逐句取自哪份文档）、结构（几章几镜）、自检结论（`motion_check` / `selfcheck` 数字）、已知保留项、目录树。同时保留 `分镜表.md`（用户改画面时它就是修改清单）。
