# 图元与持续动作件（`src/kit.tsx`）

镜头组件只负责「什么时候、摆在哪、怎么动」，图元负责「长什么样」。这份清单是样片用到的全集，可以直接拷进新项目（`references/kit-src.tsx` 是一份完整实现，含类型）。

## 一、调色板（与模板 `src/ui.tsx` 一致）

| 名 | 值 | 用于 |
|---|---|---|
| `PURPLE` | `#6630F8` | 当前重点的填充（胶囊 / 盒 / 分支） |
| `PURPLE_LIGHT` | `#A175F1` | 重点的描边与光点 |
| `PURPLE_TECH` | `#6530F4` | 英文技术词文字 |
| `WHITE` | `#FFFFFF` | 主文字、图形描边 |
| `GREY_LIGHT` | `#D4D4D4` | 配角描边（**不要全描白**） |
| `GREY` | `#A0A0A1` | 非重点文字 |
| `GREY_MID` | `#747474` | 失效 / 已过 |
| `GREY_LINE` | `#4A4A4A` | 网格线 |
| `CYAN` | `#58FFEE` | 证据 / 检索侧 / 数据流 |
| `ORANGE` | `#F05F41` | 数字、指标、警示 |
| `GREEN` | `#8FF740` | 正确、通过、最优路径 |
| `CORAL` | `#F16043` | 错误、幻觉、剪枝 |

白色描边 2–3px、黑填充；发光只有三种：`heroGlow(k)`（紫柔光，只给主角）、`GLOW_ORANGE`、`GLOW_RED`。

## 二、文字

```tsx
<CText cx cy size weight color letterSpacing>文字</CText>   // 以墨迹中心定位；默认预扣 CJK 基线 −2
<TechText cx cy text="Retrieval-Augmented Generation" fontSize={34} />  // Exo2 紫斜体 + 压窄
<TechSub cx cy text="cosine similarity" />                             // 灰色小字副标，不与主体同色同大
<MonoText x y size color>chunk_03  0.92</MonoText>                     // 等宽（代码 / 分数 / 卡号）
```

字号阶梯（1280×720 画布）：镜头标题 30–40 / 模块名 20–26 / 正文与标签 18–22 / 注释 14–18 / 主角大字 ≥96 / 主角图形 ≥170。

## 三、盒与标

```tsx
<Box x y w h r fill stroke sw dashed glow />
<Pill x y w h text fontSize color />            // 胶囊，h 常 34–56
<Panel x y w h title active tag>…</Panel>        // 圆角面板 + 角标（tag 用来标 "JSON" / "v2"）
<Lines x y w n gap hi />                        // 文档占位文字行，hi = 高亮第几行
```

## 四、关系图元

```tsx
<Svg>{…}</Svg>                                  // 全幅 1280×720 SVG 容器
<LineArrow x0 y0 x1 y1 p color rodW headL headW dashed />   // p=0→1 生长
<ArrowH x y w p />                              // div 版水平箭头（走位更好控）
<PolyArrow pts={[[x,y],…]} p />                 // 折线路径（绕行 / 阶梯）
<ArcArrow cx cy r a0 a1 p />                    // 弧线箭头（闭环、修正回路）
<Check cx cy size p /> <Cross cx cy size p />   // 勾 / 叉（draw-on）
<Node cx cy r glow label />                     // 带柔光的节点
```

## 五、语义图元（按题材替换）

样片这套是 RAG 题材的，换题材时替换成自己的 2–5 个，其余通用图元照用：

| 图元 | 参数要点 |
|---|---|
| `NeuralNet` | `layers=[7,9,7]`、`lit=0..1`（前向波）、`reds=[[层,行]…]`（幻觉节点）；`NNPOS(cx,cy,w,h,layers)` 单独取坐标做粒子喷发 |
| `BookIcon` | `open=0..1` 合上→翻开 |
| `VecStrip` | 16 格渐变向量条，`reveal` 逐格点亮 |
| `Plane` | 网格平面（点集空间的底），`p` 做左→右 wipe |
| `CLOUD` | 固定 seed 的散点云（跨镜头复用同一分布才可比） |
| `TREE` | 树搜索的三层节点坐标 |
| `StepChain` / `Steps` | 五步流程条；本章每镜同一份，只有 active 索引变 |
| `Terminal` | 终端窗口（三颗圆点标题栏） |

## 六、**持续动作件**（过 `motion_check` 的关键）

这是本项目最容易做错的部分。判据是「320×180 灰度平均变化 ≥0.35」才算"在动"，小图元的动作量往往不够。因此要有**大面积**动作：

| 件 | 用途 | 参数建议 |
|---|---|---|
| `FlowDot` | 一根箭头上循环跑的光点（数据在流） | `period=50`，尾迹 22px，同一条路上错开 20 帧放 2–3 个 |
| `Packet` | 沿折线（多条边）循环跑的光点，带朝向尾迹 | `period=90–140`，`trail=14` |
| `ScanBand` | 面板内竖向往复的高亮带（正在扫描 / 逐行读） | 放在卡片或面板内部，opacity 0.07–0.15 |
| `Glide` | **横向大面积淡光带往复**（每镜头一条，兜底持续动作） | band≈300px、opacity≈0.2、period≈90 |
| `Cursor` | 闪烁光标（终端 / 输入框打字） | 16 帧一闪 |
| `cyc / pulseK / tickLight` | 循环进度、正弦脉冲、逐格点亮 | 配合上面几件用 |

**大面积动作的放置规则**：`Glide` 放在内容区（y178–590）、opacity ≤0.25，不要压在字幕带；跨镜头相位错开（`f0 = from + (i%3)*20`），首尾各 10–12 帧淡入淡出，避免硬切。

**反面教材**：给静止的卡片加 `scale 1→1.02` 呼吸、给静态点加正弦漂浮——这不会让 `motion_check` 通过（面积太小），而且规范明令禁止"为动而动"。


## 七、跨镜头承接（画面连续性）

同一元素在两个相邻镜头里出现时，**坐标与参数必须完全相同**，只让「状态」变化（active 索引、数值、展开程度）。样片的四组承接：

| 元素 | 定义处 | 承接镜头 |
|---|---|---|
| 参数记忆三层网络（cx 370, cy 340, 400×290） | `G1.Shot02` | Shot02 → Shot03（缩小到 190×150 移到左侧）——注意这里是**缩放承接**，字号与线宽随之调整 |
| 书架（3 层，x770 y252 起） | `G1.Shot03` | 只在本镜头内，不外带（避免每章重画同一书架） |
| 五步导航条 `Steps`（y116，四胶囊 x240/440/640/840） | `G6` 文件顶部 | Shot26–Shot30 全部复用同一份，只改 `active` |
| 反思标记四色（CYAN / #4C8DFF / GREEN / PURPLE_LIGHT） | `G5.Shot22` | Shot22 → Shot23（同一套颜色语义贯穿，观众靠颜色记住「哪个标记问什么」） |

反例：每组各画一套「相似的」图元（半径差 2px、颜色差一档），剪辑点上会看到明显跳动。跨组协作时把共享元素提到 `src/kit.tsx` 或独立参数文件（如 `vspace.ts`），别各写一份。
