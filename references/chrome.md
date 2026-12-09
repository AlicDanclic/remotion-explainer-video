# 底部 chrome 与画面元素的可选性

用户裁定：**导航栏（章节进度条）与字幕都要可选**，而且关掉之后排版不能塌。

## 一、配置开关（`src/config.ts`）

```ts
chrome: {
  subtitles: 'plain',   // 'off' | 'plain' | 'full'
  progressBar: 'minimal', // 'off' | 'minimal' | 'full'
  hud: 'minimal',       // 'off' | 'minimal'
}
```

| 值 | 字幕 | 进度条 | HUD |
|---|---|---|---|
| `off` | 不渲染 | 不渲染 | 不渲染 |
| `minimal` / `plain` | 32px 纯文字白底黑字、无描边，基线距底边 `2*SP` | 1px 底线 + 当前章 8×8 黑方块，**不写章名** | 左上角一行 13px「03 / 向量与检索」 |
| `full` | 旧样式 44px + 4px 黑描边（仅深色底） | 半透明条体 + 章名 + 当前章高亮 | 胶囊紫底 + 英文副标 |

## 二、内容带由 chrome 反推（关键）

不要写 `contentBottom = 620`。改成：

```ts
// src/design/tokens.ts
export const BAR_H = chrome.progressBar === 'off' ? 0 : SP * 4;   // full 时 SP*4，minimal 时 SP
export const SUB_H = chrome.subtitles === 'off' ? 0 : chrome.subtitles === 'full' ? 53 : 40;
export const SUB_GAP = chrome.subtitles === 'off' ? SP * 4 : SP * 2;
export const CONTENT_BOTTOM = H - BAR_H - SUB_H - SUB_GAP;        // 全部关掉 → 直接到 H - M
export const CONTENT_TOP = M + MICRO_H + SP * 2;
export const CONTENT_H = CONTENT_BOTTOM - CONTENT_TOP;
```

于是：

- 三档全关 → 内容区 `y=96…608`（上下各 64/112），画面更空、更"纸"。
- 开 minimal 字幕 → 内容区自动缩到 `…568`，字幕不会压到内容。
- 切档只改 `config.ts` 一行，**不用重排任何镜头**（镜头全都读 `CONTENT_*`）。

## 三、字幕组件

```tsx
// 极简字幕：无描边、无底框，左侧对齐内容左边（比居中更像"讲稿"；居中也可，二者择一写进 config）
export const SubtitlesPlain: React.FC = () => {
  if (chrome.subtitles === 'off') return null;
  const cur = SUBS.find((s) => N >= s.from && N <= s.to);
  if (!cur) return null;
  return (
    <div style={{position: 'absolute', left: M, top: H - SUB_H - SP * 2, width: W - 2 * M,
                 fontSize: 32, fontWeight: 500, color: INK, letterSpacing: .2}}>
      {cur.text}
    </div>
  );
};
```

- 极简档**不做描边阴影**（`strokeShadow` 在白色底上是灾难）。
- 字幕块 ≤16 字（`gen_narration.py` 保证），32px 一行放得下 `W - 2*M = 1152`。
- 字幕是"读的"，不是"看的"：不要给字幕加半透明底框，那一块灰会让画面看起来脏。

## 四、进度条两档

**minimal**（默认）：

```tsx
<div style={{position:'absolute', left:M, top:H-SP*3, width:W-2*M, height:RULE, background:RULE_C}} />
<div style={{position:'absolute', left:M + (W-2*M) * N/TOTAL, top:H-SP*3 - 3, width:SP, height:SP, background:INK}} />
```

一条 1px 灰线 + 一个 8px 黑方块随播放滑过。**没有任何文字**——章名信息已经由 HUD 的 13px 小字承担了，重复两次是噪音。

**full**：旧样式（半透明条体 + 章名 + 分隔线）。只有用户明确说"我要那种带章节名的进度条"才用。

## 五、HUD

```tsx
// minimal：左上角一行，13px，灰
<><span style={{color: INK}}>03</span><span style={{color: INK3}}> / 向量与检索</span></>
```

- 位置 `x = M, y = M`，与内容左对齐（**不要居中**，居中会压到标题）。
- 章切换时整行 6 帧淡入淡出，不弹跳。
- `off` 时内容带上沿自动上移 `MICRO_H + SP*2`。

## 六、验收

| 情形 | 期望 |
|---|---|
| `subtitles:'off'` | 字幕带无任何像素；内容区高度 +40px；`motion_check` 不因此判空场 |
| `progressBar:'off'` | 底部无条；`frame_metrics` 的"底部占用"报 0 |
| 三档全 `off` | 画面只剩内容 + 白纸；导出静帧看四周留白是否均匀 |
| 全部 `full` | 与旧样片一致（回归基线） |

改完用 `scripts/preview_still.sh` 出一张三种组合的对比图，肉眼确认内容没有被压。
