# 从「Manim 策划案」到 Remotion 分镜：映射表

用户给的文档常是写给 Manim 的（`Circle` / `Transform` / `Create` / `ValueTracker` / `ThreeDScene`）。这套映射表把 Manim 的语义翻成 Remotion 的实现，逐条都有样片里的真实对应镜头。

## 画幅与坐标系

| 文档写法 | Remotion 做法 |
|---|---|
| 16:9 / 1920×1080 | 画布 **1280×720**（`src/common/lib.tsx` 的 `W/H`）；文档里的 `buff=0.5` 换成像素留白（内容 x60–1220） |
| `to_edge(UP, buff=1.0)` | 绝对坐标 `y ≈ 100–140`（HUD 胶囊在 y28–79，别撞） |
| 分镜「安全区」 | 内容 y110–620；字幕 y637–690、进度条 y687–720 永不侵占 |
| `np.array([x, y, 0])` 三维 | 用二维伪透视（`Plane` 网格 + 斜投影线），不做真 3D —— 观众看不出差别，渲染成本差 10 倍 |

## 动效词汇

| Manim | Remotion（本 skill） | 帧数 |
|---|---|---|
| `Create(line)` | `LineArrow p={k}` / `<div style={{transform:scaleX(k)}}>` | 12–24 |
| `Write(text)` | 打字机：`n/2` 字符 + `Cursor` 闪烁 | 每字 2 帧 |
| `FadeIn(SHIFT=UP)` | `slideUp(n, 60)` + `fadeIn(n, 10)` | 10–22 |
| `GrowFromCenter` | `scaleIn(n, 21)`（用 `BEZ_SCALE_IN` 贝塞尔） | 21 |
| `Transform` | 两个状态对同一元素插值（`kf` 关键帧或 `lerp`），**不要**用两个元素淡入淡出冒充 | 20–40 |
| `TransformMatchingTex` | 公式逐项 `Transform`：先画旧式，再让旧项缩小淡出、新项原位长出 | 30 |
| `Indicate` / `circumscribe` | `heroGlow(k)` 脉冲 + 描边色 一档变化 | 12–16 |
| `Flash` | 一次 `GlowBlob` 峰值（`pulseK` 一个周期） | 8–12 |
| `LaggedStart(..., lag_ratio=0.2)` | `stagger(i, step)` 错峰 + 每项独立入场 | 每项 2–6 帧错峰 |
| `Rotate(... , there_and_back)` | 纯函数角度（`Math.sin(N/60)`），不要状态 | 周期 60–120 |
| `MoveAlongPath` | `Packet pts={[...]}`（折线）或 `FlowDot`（直线），循环 | 周期 60–140 |
| `always_redraw` | 组件内直接由 `N` 算（所有图元已是纯函数，天然成立） | — |
| `ValueTracker` + 扫描 | `N` 直接驱动参数：`theta = 0.5 - 0.5*cos(2π(N-f0)/300)`（往复） | 300 |
| `VGroup` | 一个 `.tsx` 组件内的多个 `<div>`/`<g>`，或 `<FadeIn>` 包住 | — |

**关键差异**：Manim 有对象生命周期与动画队列，Remotion 没有——每一帧都要能从 `N` **纯函数式**算出全部状态。因此「先 A 再 B 再 C」不是事件序列，而是 `N` 的分段函数（`clamp01((N - bA)/len)`）。所有图元与镜头都必须是 `N` 的纯函数，跨镜头承接才能零跳变。

## 文档结构 → 代码结构

| 文档 | 代码 |
|---|---|
`# s01 /` 一段解说 + `> 分镜：` 画面描述 | `script/narration.txt` 里一个段落（= 一个镜头）→ `src/shots/G?/SC01.tsx` 或 `G?.tsx` 里的 `Shot01` |
`【IN｜0–3s】` | `n = N - R(i).from`，`0–90` 帧段 |
`【BODY｜3–12s】` | `90–360` 帧段（按句子的 beat 对齐，不按秒） |
`【OUT｜12–15s】` | 末 8 帧 `segOut` 淡出 + 前 30 帧稳定期 |
`【画面构图】` 里的坐标 | 换算到 1280×720（文档若写 1920×1080，全部 ×2/3） |
`【配色】#0B0E14 / #EAF2FF / #4C8DFF …` | 文档配色与模板不同时：**保留模板调色板**（紫=重点），把文档的强调色映射成 `CYAN / ORANGE / GREEN / CORAL` 语义色 |

## 三个常见误译

1. **文档里的「粒子群 120 个点」** → 不要真撒 120 个点在画面里（会被 `frame_metrics` 判成碎屑）。改成 `12–24 个循环汇聚的光点 + 一个知识球光环`，粒子只是"汇聚"这个动作的载体。
2. **文档里的「每步都 Flash」** → 全片 Flash 总数控制在 ≤10，否则画面像迪厅。改成 `heroGlow` 脉冲或描边变色。
3. **文档里的 `ThreeDScene` 三维向量** → 二维伪透视（见上）。真要三维就用两条带阴影的箭头 + 角度弧，观众一样懂"夹角"。
