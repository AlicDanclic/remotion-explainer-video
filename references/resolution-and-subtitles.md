# 分辨率比例化 + 字幕（这两块返工最多，单独成文）

## 1. 分辨率：一个开关 `KS`，布局永远在 720p 坐标系里算

**别这么改**（改数字升 1080p）：
```ts
export const W = 1920;   // ❌
export const H = 1080;
export const SP = 12;    // ❌ 全片留白/行高比例立刻失衡
export const TYPE = {h1: 78, ...};  // ❌ 十几处字号、几十处 SP 都要手改
```

**这么改**（外层等比放大，布局不动）：
```ts
// src/design/tokens.ts
export const KS = 1.5;                 // 1 → 1280×720；1.5 → 1920×1080
export const W = 1280, H = 720;        // 设计坐标系（所有 expr / 断言都用它）
export const OUT_W = Math.round(W * KS);   // 1920
export const OUT_H = Math.round(H * KS);   // 1080
```
```tsx
// src/Root.tsx —— Composition 用输出尺寸
<Composition width={OW} height={OH} ... />

// src/Main.tsx —— 整棵树套一层 scale
<AbsoluteFill style={{width: W, height: H, transform: `scale(${KS})`, transformOrigin: '0 0'}}>
  ...全部内容...
</AbsoluteFill>
```

**为什么**：`assertTree` / `tightness_check` / 每个叶子的 `expr` / `CONTENT` 内容带全部还在 1280×720 里，
**判据继续成立**；字体与线是矢量，放大是真锐利。实测同一帧：

```
1080 矢量渲染    强边（>150 阶跃）占比 0.31 %
720 放大到 1080  强边占比           0.023 %    ← 差 13 倍，说明不是插值拉伸
```

**必做的两件事**：
1. 把镜头里所有 `<svg width={1280} height={720}>` 换成 `<svg width={W} height={H}>`（14 个场景都踩过）；
2. **chrome 里的尺寸不要再乘 `KS`**——外层已缩放，内部再乘会二次放大（字幕字号、居中补偿都会错）。

**验收**：`npx remotion still` 出来的 png 尺寸 = `OUT_W × OUT_H`；抽帧看细线与小字号是否仍是单像素锐边。

---

## 2. 字幕断句：**优先在标点断**，字数只是上限

用户的两次原话：「断句不符合人的断句方式」「一行显示很多都不到一半」。
两次返工的根因是同一个：**按字数把块塞满**（贪心填到上限），于是末尾只剩「知识。」「是共同进化的。」这种孤块，
并且把词组、英文短语从中间劈开。

**正确优先级**（`scripts/rechunk_subs.py` 实现了这套）：
| 优先级 | 断点 | 说明 |
|---|---|---|
| 3 | 句末 `。；！？` | 必断，零惩罚 |
| 2 | 分句 `，、：—`、收尾引号括号之后、英文逗号后的空格 | 优先断 |
| 1 | 词边界（jieba） | 仅当整句没有合适标点时兜底 |

**硬禁**（在这些地方断会读出歧义）：
- 助词两侧：`的 地 得 了 着 过 吗 呢 吧 啊`
- 英文单词 / 数字单位内部：`Gen|erator`、`15%-|20%`
- 开引号开括号之后；收尾引号收尾括号之前
- 下一块以标点或空格开头

**块宽**：字幕 32px、安全区 1152px → 绝对上限 36em；取 **34em（≈1088px）** 留余量。
**孤块**：`< 12.5em`（不到 12 字）的块并回前块（合并上限 35em），避免独立成行的「。」「知识。」

**用法**：
```bash
python3 <skill>/scripts/rechunk_subs.py script/narration.txt            # 就地重排（自动备份 .bak）
python3 <skill>/scripts/rechunk_subs.py script/narration.txt --check    # 只看统计
# 改完必须重跑：
python3 scripts/tts_build.py && python3 <skill>/scripts/gen_ranges.py
python3 <skill>/scripts/verify_narration.py <原文.md> script/timeline.md
```
脚本**自带断言**：去掉 `｜` 后逐行必须与原文完全相同，否则直接失败 —— 这是「文案权属用户」的机器保证。

**验收数字**（样片实测，供对标）：
```
字幕块 123｜平均 695 px｜最长 1120 px｜≥50% 宽度的 84/123｜超出安全区 0
```
返工前的坏版本是：201 块、平均 551px、最长 768px（一半的块不到安全区一半宽，用户就是嫌这个）。

---

## 3. 字幕整行居中（`textAlign: center` + 视觉补偿）

```tsx
<div style={{position:'absolute', left:0, top:SUB_TOP, width:W, opacity:fade, textAlign:'center'}}>
  <span style={{fontSize:32, lineHeight:1.2, display:'inline-block',
                transform:`translateX(${SUB_SHIFT}px)`}}>{cur.text}</span>
</div>
```

**为什么需要 `SUB_SHIFT`**：中文标点（`，。：`）在字盒里贴左，字形墨迹重心比字盒中心偏左；
不加补偿时整行看起来偏左 10–18px（实测三帧全部 −16.5 / −16.5 / −18.5）。取 `SUB_SHIFT = 10`（设计坐标），
1080p 下缩放后视觉偏差 **≤1px**。

**别用 flex 居中**：inline 盒末字后的字距会把视觉中心拉偏；`textAlign: center` 更稳。

**验收**：抽 4 帧量「墨迹左空白 / 右空白」，差值 ≤2px 才算居中：
```
frame 900   左 713  右 713   偏差 0.0
frame 6000  左 377  右 377   偏差 0.0
frame 12000 左 352  右 352   偏差 0.0
```

---

## 4. 字幕带**不能压进度条**（一个长期潜伏的布局 bug）

进度条 `minimal` 档：线在 `y = H - SP*3 = 696`，方块占 `692..700`。
而字幕的 `top` 如果写成 `H - SUB_H - SP*2 = 666`，字幕占 `666..704` → **和进度条重叠 8px**。
720p 下只是有点挤，1080p 放大后一眼看出字幕压在进度条上。

**修法**：字幕顶由 chrome 反推，别用 `H - SUB_H - SP*2` 硬算：
```ts
const SUB_BAR_GAP = SP;                                  // 字幕与进度条的空隙
const SUB_TOP = H - BAR_H - SUB_BAR_GAP - SUB_H;         // 650..688
```
判定：`字幕底 < 进度条方块顶 - 2`，且 `字幕顶 > CONTENT 底`（内容不压字幕）。

---

## 5. 标签 / 框的尺寸必须**由实测墨迹反推**（两个真实事故）

### 5.1 标签列宽不足 → 文字压到隔壁框上
`s08` 的「分步检索」是 4 个 `TYPE.h2 = 32px` 汉字，实测墨迹 **135px**；
标签列只给了 `13SP = 104px`，文字溢到 `x = 199`，而隔壁 z 卡左边框在 `x = 184` → **压框**。

```ts
const TAG_W = SP * 13;   // ❌ 104px，装不下 4×32px 汉字
const TAG_W = SP * 18;   // ✅ 144px
```
**规则**：`标签列宽 ≥ 字数 × 字号 × 1.05`，再用静帧量一次墨迹宽度确认。

### 5.2 框高按 SP 取整 → 文字越过下边线
`s09` 的问题框 `h = SP*5 = 40px`，而 `TYPE.body = 23px` 的行盒是 `LINE.body = 37px`，
文字起点又写了 `+ SP*1.5` → 文字底到 `y+49`，框底只有 `y+40` → **越出 9px**。

```ts
const Q_H = LINE.body + SP * 2;          // ✅ 53px：行盒 + 上下各 8px 内边距
const qText = rect(q.x + 3*SP, q.y + Math.round((Q_H - LINE.body)/2), q.w - 6*SP, LINE.body);
```
**规则**：**框高 = 内容行盒 + 上下内边距**，且文字矩形单独登记（`textLeaf` + `parent`），
绝不让文字用「框.y + 手算偏移」。

---

## 6. 两个工具误报（不修工具，下一镜就会跳过检查）

### 6.1 `tightness_check.py` 把「祖孙关系」当重叠
只跳过了**直接 parent**，而 `s09.term`（外框）与 `s09.termHeadText`（隔两层）仍被判重叠。
修：沿 `parent` 链上溯（最多 10 层），是祖先/后代就跳过。

### 6.2 `tightness_check.py` 的「压字」把 1px 边框算作外环墨迹
文字矩形紧贴容器 1px 边框时，边框像素落在 `y-6 .. y+h+6` 的外环里 → 误报 `压字? 外环墨迹 252px`。
修：统计 `inside` 时含边界像素（`img[y : y+h+1, x : x+w+1]`），边框就不会被算成"外面有东西"。

### 6.3 审阅页的静帧必须**真的拷进目录**
`make_review.py` 只写 `<img src="f1234.png">`，不拷贝文件。若 `--stills` 指向 `/tmp`，
页面在服务器上就是一片「这一帧没有静帧」。发布前必须：
```bash
cp /tmp/st<NN>/*.png preview/review/s<NN>/
```
判定：`for f in $(grep -o 'f[0-9]*\.png' index.html | sort -u); do [ -f "$f" ] || echo missing; done` 无输出。
