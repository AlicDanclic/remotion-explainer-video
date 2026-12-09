# 强制依赖：anything2explainer 的模板

**没有它本 skill 无法工作——不是「可选参考」，是硬前置。**

本 skill 不自带 Remotion 模板。可编译工程、字体、幕底、字幕组件、进度条、配音时间轴、
质检脚本都在 `anything2explainer` 里：

```
~/.pi/agent/skills/anything2explainer/template/
├── src/common/     字幕 / 进度条 / 时间轴接口 / 字体加载 / 缓动 / 文本适配
├── src/overlay/    片头 / 章节卡 / HUD / 流程轨 / 片尾
├── src/ui.tsx      基础图元与调色板（本 skill 的 kit.tsx 建立在它上面）
├── src/config.ts   片子配置（slug / 片名 / 章 / HUD / 流程轨）
├── scripts/        tts_build.py / motion_check.py / still.sh / preview.sh / render.sh / new_project.sh
├── public/fonts/   Noto Sans SC / Exo 2 / Audiowide / Orbitron（OFL）
└── package.json    remotion 4.0.507 + react 19
```

## 安装与自检

```bash
npx skills add anything2explainer        # 或在 pi 会话里 /skills add anything2explainer --global

# 自检：这一步不过，后面全部免谈
test -f ~/.pi/agent/skills/anything2explainer/template/scripts/new_project.sh || echo "缺模板：先装 anything2explainer"
```

## 建项目

```bash
zsh ~/.pi/agent/skills/anything2explainer/template/scripts/new_project.sh <目标目录> <slug>
cd <目标目录> && npm install
npx tsc --noEmit
```

`new_project.sh` 会 rsync 模板、`npm install`、跑类型检查。

## 为什么引用而不内联

模板 18MB 几乎全是字体（NotoSansSC 一个就 17.7MB）。复制进本 skill 会让每次 git 同步、
每次安装都背 18MB，而它已经作为独立 skill 存在于同一台机器上。本 skill 只保留
**方法论 + 本项目独创部分**（kit.tsx / motion.tsx / 分段渲染 / 预览站 / 质检脚本），
体积不到 1MB。

代价就是这条硬依赖。删掉它省 18MB，但每次开工前都要先确认模板在不在。
