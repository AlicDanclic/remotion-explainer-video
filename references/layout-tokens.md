# 布局纪律：坐标只有一处出处

> 用户裁定：**不许在镜头里直接写 `top={88}`、`x={470}` 这种魔数**。所有位置必须由基准（tokens + 计算函数）推出来，
> 并且每个数值都能被复算校验。做法对齐 `layout-engineer` skill 的 Layout Tree：**布局算一次，渲染只是序列化**。

## 三层

```
tokens            基准常量（8px 栅格、字号、颜色、线宽）
   ↓
grid.ts           纯函数：把 tokens 算成矩形（box / stack / split / grid / center）
   ↓
layout.ts         Layout Tree：每个元素的 x/y/w/h + expr（"SP*3 + HEAD_H" 这类出处字符串）
   ↓
scenes           只读 tree，不再做任何加减法；渲染器里没有几何计算
```

`expr` 是硬要求：每个数值都要能写成 `<符号算式> = <数值>`，例如

```ts
{ id: 'card.title', x: 120, y: 152, w: 320, h: 44,
  expr: { x: 'M + COL_GAP*0', y: 'CONTENT_Y + CAP_H + SP*2', w: 'COL_W', h: 'TITLE_H' } }
```

## 基准 tokens（`src/design/tokens.ts`）

```ts
export const SP = 8;                       // 唯一栅格单位；其它尺寸都是 SP 的整数倍
export const W = 1280, H = 720;
export const M = SP * 8;                   // 外边距 64
export const GUTTER = SP * 4;              // 列间距 32
export const RULE = 1;                     // 发丝线宽
export const INK = '#111111'; INK2 = '#6B7280'; INK3 = '#9CA3AF';
export const RULE_C = '#E5E7EB'; PAPER = '#FFFFFF'; TINT = '#F3F4F6';
export const BLUE = '#1F6FEB'; RED = '#D14343'; GREEN = '#2F855A';
export const TYPE = {display: 120, h1: 56, h2: 34, body: 23, caption: 17, micro: 13};
```

**禁止**出现以下写法：`top={88}`、`x={470}`、`width={250}`（除非是 `SP * 11` 这类可读倍数）。

## 定位方式：**只准 `position: absolute` + Layout Tree 的矩形**，不准自动流式排版

这一条容易被误读成"禁止绝对定位"。实际规定正相反，分清两个东西：

| 写法 | 判定 | 原因 |
|---|---|---|
| `left: L.card.x, top: L.card.y`（值来自 Layout Tree） | ✅ **唯一正确写法** | 矩形已在树里，`assertTree` / `tightness_check` 能校验；改文案只需改树 |
| `left: 470, top: 88`（手写数字） | ❌ 禁止 | 断言看不见 → 压字/越界全靠肉眼 |
| `top: body.y + body.h - 40`（在镜头里做算术） | ❌ 禁止 | 算术结果没进树，等于手写数字；应改成 `below(prev, SP*N)` 并登记 |
| `display: flex` / `grid` / `margin` / `gap` 自动排版 | ❌ 禁止（布局用） | 浏览器算出来的位置**拿不到数值**，进不了 Layout Tree，断言完全失效 |
| `position: absolute; inset: 0`（满画布包裹层） | ✅ 允许 | 只用于「全画布容器」：`Paper` 底色、`Push` 慢推、换页淡入淡出壳、缩放外壳 |

**为什么必须绝对定位**：Remotion 是逐帧渲染，每个元素的坐标必须在**渲染前**就能算出并登记。
`flex` 把坐标交给浏览器运行时，`assertTree` 就永远看不到它们——样本里踩过的每一次"文字压框"都是这个形态：
画面可以写 `flex` 摆得挺好，一旦换个字号就压，而且**没有任何脚本能提前报警**。

**正确的做法**（三层各司其职）：
```ts
// 1) 几何在 layout tree 里算（纯函数，可复算）
const card = rect(body.x, below(title, SP*4), COL_W, CARD_H);
// 2) 登记，断言才看得见
leaf('s07.card0', card, 'card', {x: 'split(body)[0].x', y: 'below(title, 4SP)', w: 'COL_W', h: 'CARD_H'});
// 3) 镜头里只"读"矩形，不做任何加减法
<div style={{position: 'absolute', left: card.x, top: card.y, width: card.w, height: card.h}} />
```

**允许的例外（只有这三类，且都要能说清理由）**：
1. **满画布包裹层**：`inset: 0`，无几何含义（底色、淡出壳、整体缩放）。
2. **文本自身的对齐**：`textAlign: 'center'`、`whiteSpace: 'pre'`——它决定字在**已登记的矩形内**怎么排，
   不改变矩形本身；但**不要**用 `flex` 居中字幕（末字字距会把视觉中心拉偏，见 `resolution-and-subtitles.md` §3）。
3. **纯装饰的局部微移**：`transform: translateX(10px)` 这类**视觉补偿**（如中文标点重心偏左），
   必须同时在该元素的外层留出 `SUB_SHIFT` 的余量，否则补偿会把字推出矩形。

**自查命令**（提交前扫一遍，命中就要改）：
```bash
# ① 镜头里不该出现：手写数字定位 + flex/grid 排版
#    （`left: 0, top: 0` 是满画布 <svg> 覆盖层的合法写法，用 -v 排掉）
grep -nE "left: *[0-9]+[,}]|top: *[0-9]+[,}]" src/scenes/*.tsx | grep -v "left: 0, top: 0"
grep -nE "display: *'?(flex|grid)" src/scenes/*.tsx src/design/*.tsx

# ② inset:0 只应出现在包装组件里（Page shell / Paper / Push）
grep -rn "inset: 0" src/ | grep -vE "chrome.tsx|ui.tsx|Main.tsx"

# ③ 镜头里不该自己做几何算术（.y + .h - 这类）
grep -nE "\.y + .*\.h - [0-9]" src/scenes/*.tsx
```
判定：① 与 ③ **无输出**即通过；② 只在 `Paper`（底色）/ `Push`（慢推）/ 换页淡出壳（`s06` 的 `pageAOut / pageBIn`）出现。

④ 的补充：`<svg width={W} height={H} style={{left: 0, top: 0}}>` 是**连线层**的约定写法
（SVG 坐标系必须与画布同源，所以从 (0,0) 起、尺寸 = 画布），它的"坐标"由 `line x1 y1 x2 y2` 给出，
这些端点必须来自 Layout Tree 的矩形（`L.arrow.x` 这类），不能手写。

## 计算函数（`src/design/grid.ts`）

```ts
export const row = (y: number, h: number, ...w: number[]) => ...   // 一行内按宽度排
export const stack = (y: number, heights: number[], gap = SP * 3) => ... // 垂直堆叠，返回每个的 y
export const split = (box: Rect, ratios: number[], gap = GUTTER) => ...  // 按比例切列
export const center = (box: Rect, w: number, h: number) => ...            // 在 box 内居中
export const below = (r: Rect, gap = SP * 2) => r.y + r.h + gap;          // 相对定位：A.y + A.h + SP*2
export const rightOf = (r: Rect, gap = GUTTER) => r.x + r.w + gap;
```

**跨元素定位一律用相对函数**：卡片 Y = `below(titleRect, SP * 2)`，第二列 X = `rightOf(col1, GUTTER)`。
只有「画布级」的几条（左右外边距 `M`、内容带上沿）允许从 tokens 直接算。

## 画布分区（由 tokens 推出，不写死）

```
contentBox = { x: M, y: CONTENT_Y, w: W - 2*M, h: CONTENT_H }
CONTENT_Y  = M + MICRO_H + SP*2        // 顶部微标（章序号）占用一行后
CONTENT_H  = SUB_TOP - SP*4 - CONTENT_Y  // 字幕带上方留 4SP 呼吸
SUB_TOP    = H - BAR_H - SUB_H - SP*2  // 由底部 chrome 反推，chrome 关掉时 SUB_TOP = H - M
```

底部 chrome（进度条 / 字幕）高度进去以后，内容带自动变高或变矮——**换 chrome 不会让内容穿进字幕带**，因为它是算出来的，不是对齐出来的。

## 校验：`assertTree()`（四条硬判据，没有豁免口子）

**文字必须登记（`textLeaf`），并且文字高度只能由 `LINE.*` 推**：`LINE.caption = 17×1.5 = 26`，
`LINE.h1 = 52×1.2 = 62`……手填 `h: 22` 而 `T` 的 `lineHeight` 撑到 26，墨迹就溢出矩形、压到邻居——
**这是"文字重叠"最常见的真实成因**（样片 s02 就是这么撞的：两行文字用 `body.y + body.h - N` 手算，
而且根本没进 Layout Tree，断言看不到）。

```ts
leaf(id, rect, expr, {group: 'col-left'})   // group = 同一坐标空间（同组内不许重叠）
```

1. **画布内 + 尺寸合法**。
2. **文字不许与任何非父元素相交超过 2px**（最强的一条，直接对应"文字重叠"这个缺陷）。
3. **形状只在同一 group 内比较**：跨组允许叠放（书页线压在底框、网格压在平面上），
   同组不允许。**取消 `overlapOk` 这类豁免**——一开就是"先白名单再画"，正是重叠的来源。
4. **声明 parent 的元素必须完整落在 parent 内**（书页文字在书页框内、卡片内容在卡片内）。
3. **expr 齐全**：每个数值都有出处字符串；`assertTree()` 同时做数值复算（expr 里写的 tokens 名必须能在
   tokens 表里找到），所以"改了 tokens 忘了改镜头"会立刻抛错。

`assertTree()` 在 `src/design/layout.ts` 末尾导入即执行：`npx remotion bundle` 时就会打印
`3 场景通过：无越界 / 同组无重叠 / expr 齐全 · 内容带 104–642`，越界当场抛错——比肉眼查快，也比事后渲染便宜。

**溢出检查（文字的隐性重叠）**：矩形不重叠不代表字没溢出。`T` 组件不要给固定宽；需要断行时用
`maxW` 并在 `assertTree` 之外加一条肉眼判据（出图后量墨迹 bbox，见 `pipeline.md` 阶段 4）。

## 与 layout-engineer 的关系

本 skill 只借用它的**三层结构与 expr 约定**，不引入它的 Node 脚本与 preview 序列化器：视频是 30 个镜头、每个镜头一次性布局，不需要双端 JSON 与确认闸门。若某个镜头要做成定位图/交付海报，再调 layout-engineer 出图。


## 可直接拷的实现（`assets/`）

| 文件 | 内容 |
|---|---|
| `assets/templates-tokens.ts.txt` | 完整 tokens（栅格 / 纸墨 / 字阶 / chrome 反推的内容带） |
| `assets/templates-grid.ts.txt` | `rect / below / rightOf / inset / center / stack / split / grid / rowOf` |
| `assets/templates-layout.ts.txt` | `leaf()` + `assertTree()`（越界 / 同镜重叠 / expr 缺失，导入即执行） |
| `assets/templates-ui.tsx.txt` | 极简图元（`T / TC / Frame / Mark / HLine / VLine / Arrow / Rows / Tick / Xmark / Caret / typed / focusIndex / Push`） |
| `assets/templates-chrome.tsx.txt` | 三档 chrome（`Subtitles / ProgressBar / Hud / Paper`） |
| `assets/templates-scenes.ts.txt` | 六个场景的 Layout Tree 装配示例（容器 `frame` 组 / 内容 `main` 组） |

拷进新项目后改两处：`tokens.ts` 里 `chrome` 的默认档位、`ui.tsx` 顶部的字体 import 路径。所有镜头只 `import` 这些，不再自己写坐标。
