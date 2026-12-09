# 从 noir 迁到 minimal：改动清单

把一条已完成的深色片换成极简纸墨风（或新片直接按 minimal 起），按这份清单逐条过，**不要"两边都留一点"**——混搭会同时失去深色片的光聚焦与白纸的克制。

## 1. 配置层（1 个文件）

`src/config.ts`：

```ts
style: 'light',            // 'noir' 保留但不再默认
bg: 'none',                // 不要 dots / stars
chrome: {subtitles: 'plain', progressBar: 'minimal', hud: 'minimal'},
```

`style` 与 `bg` 变了之后，`tokens.ts` 里所有派生量（`CONTENT_*`、`BAR_H`、`SUB_H`）自动跟着变。

## 2. 底色与墨色（1 个文件）

`tokens.ts` 换成纸墨：`PAPER #FFFFFF`、`INK #111111`、`INK2 #6B7280`、`INK3 #9CA3AF`、`RULE_C #E5E7EB`、`TINT #F3F4F6`，语义色 `BLUE #1F6FEB` / `RED #D14343` / `GREEN #2F855A`。

删掉：`PURPLE*`、`CYAN`、`ORANGE`、`GLOW_*`、`BLOOM*`、`TEXT_GLOW`、`PILL_SHADOW`。**不要留"以防万一"**——留着就一定会被用上。

## 3. 图元层

| 旧（noir） | 新（minimal） |
|---|---|
| `Pill`（紫底胶囊 + 白字） | `Frame` + `T`（1px 线框，无填充；重点用 `TINT` 底或左侧 `Mark` 竖条） |
| `Box`（黑填充 + 2px 白边 + glow） | `Frame`（白底 + 1px 墨线，`active` 才给 `TINT`） |
| `LineArrow`（3px 杆 + 大三角 + 发光） | `Arrow`（1px 杆 + 8px 三角，无发光） |
| `CText`（居中 + `-webkit-text-stroke`） | `T`（左上锚定，无描边；`TC` 只在图上节点标签用） |
| `heroGlow(k)` 紫柔光 | 无。主角靠**字号**与**留白**：display 104 / h1 52 / body 23 |
| `Check` / `Cross`（斜切发光） | `Tick` / `Xmark`（1.6px 细线） |
| `GlitchIn` | 删掉（白底闪烁非常刺眼），入场一律 `fadeIn` + 位移 ≤ 8px |

## 4. 动作层

删掉：`Glide`（光带）、`FlowDot`、`ScanBand`、`Packet`、`motion.tsx` 整个文件、`LightSweep` / `StageLine` / `GhostText` / `GlowBlob`。

换成（都在 `ui.tsx`）：

| 手段 | 何时用 |
|---|---|
| `Arrow p=0→1` 描线 | 结构 / 流程 / 关系入场 |
| `typed` + `Caret` | 终端、Prompt、公式推导 |
| `focusIndex`（逐条加深） | 列表 / 分支 / 三条缺陷这类枚举内容 |
| `ReadLine`（1px 线在行间移动） | 长内容区需要"在扫描"的持续动作 |
| 数字插值 | 分数、角度、维度、跳转次数 |
| `Push` 1.0→1.016 慢推 | 没有其它动作的长镜头（兜底，整镜位移可被判定为"在动"） |

## 5. 质检

`motion_check.py` 的阈值（0.35 / 1.5，320×180 平均差）是**按深色底校准**的。白底墨水覆盖率只有 2–4%，同样的动作算出来的差小一个量级 → 全片会被判"静止 97%"。

用 `scripts/motion_check_light.py`（同一判据，阈值按 `ink/0.20` 归一化）。实测：样片 ink≈2.0% → 阈值 0.034 → 最长静止 0.2 s、still 2%。

**不要**为了过 `motion_check.py` 旧阈值去加光带/光点——那是把风格改回去。让内容自己动（改数字、逐行高亮、慢推）。

## 6. 迁移顺序（每步都能出图验证）

1. `tokens.ts` + `config.ts` → 出一张 pure-white 空镜，确认底色与内容带高度。
2. `ui.tsx` 的 `T/Frame/Arrow/Tick` → 挑一个镜头逐元素替换，出图对比（此时应只有黑白两色）。
3. 三个场景重排坐标（用 `grid.ts`；顺手把 `assertTree()` 打开，越界立刻报）。
4. 动作层换成描线 / 打字 / 逐条聚焦 / 慢推。
5. `motion_check_light` 0 失败 → 分段渲染 → 预览站。

## 7. 常见偏差

- 保留紫色当"重点色"——白底上紫会显得脏（对比度过高），重点改用**字重 + 竖条 + 浅底**。
- 把 `Frame` 加成 2px——白底上 2px 线看起来像表格边框，1px 才是"纸上的线"。
- 用大面积灰色底表示"当前"——灰底一多，整页像被弄脏；只在单个卡片上用 `TINT`。
- 字幕加半透明白底框——比不加更糟（边缘发灰），直接压在白纸上即可。
