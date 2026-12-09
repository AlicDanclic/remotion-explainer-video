# 本 skill 的构成与样片产物位置

给本仓库（`/EternoPax/Graduation`）用的「文档 → 代码动画科普视频」操作规程。来自本项目已交付的样片《RAG 全栈科普》。

## 结构

```
SKILL.md                      入口：23 条硬性原则 + 九阶段表 + 常用命令（≈150 行）
references/
├── pipeline.md               八阶段逐步完成标准（建项目 / 文案 / 配音 / 区间 / 镜头 / 体检 / 渲染 / 预览站 / 交付）
├── plan-to-video.md          Manim 策划案 → Remotion 实现的映射表 + 三个常见误译
├── kit.md                    图元清单与调色板 + 持续动作件 + 跨镜头承接规则
├── lessons.md               踩过的坑（按症状查：文案 / 分镜 / 渲染 / 质检脚本 / 预览站 / 环境）
├── minimal-review.md        **逐镜评审清单**（19 条）：文字重叠 / 结构线太浅 / 浅色文字 / 多余说明 / 图标 / 背景与状态 / 一镜一确认 / 单端口发布 / 公式框 / 面板高反推 / 竖向倒推 / 换页两树 / 字幕断句·居中·不压进度条 / 比例化分辨率 / 尺寸由墨迹反推
├── resolution-and-subtitles.md  **分辨率与字幕专章**：KS 比例化（含 svg 画布与二次缩放两个坑）/ 断句优先级 / 居中补偿 / 字幕不压进度条 / 标签与框尺寸反推 / 工具三处误报
├── template.md              强制依赖 anything2explainer 模板的说明
└── trigger-tests.md         描述路由测试清单（应触发 13 / 不应触发 7）
scripts/
├── render_chunks.sh         按章分段渲染 + concat + 重封装配音（幂等、失败重试、内存保护）
├── gen_ranges.py            段落 → ranges.ts 与分镜表（保留已有画面描述，只刷新帧号）
├── gen_narration.py         原文 → narration.txt（逐句；字幕块交给 rechunk_subs 定断点）
├── preview_site.py          带 Range 的预览站（大 mp4 拖动秒开）
├── text_audit.py            文字审计（颜色白名单 / 多余说明提示 / 是否登记进 Layout Tree）
├── rechunk_subs.py          **字幕断句重排**（优先标点 / 块宽上限 34em / 孤块并回 / 断言文本未变 + 宽度统计）
├── tightness_check.py       布局实测校验（两两间隙 / 压字外环墨迹；已修祖先误报与边框误报）
├── verify_narration.py      逐字核对时间轴正文与原文档，并列出已声明的替换
└── preview-site.service      systemd unit 模板
assets/reference-frames/      10 张样片关键帧 + 逐张说明（视觉标尺）
```

## 本样片的产物位置（参考资料，不在 skill 内）

```
/EternoPax/Graduation/video-plan/            现役项目（19 镜极简纸墨；src/design/{tokens,grid,layout,scenes,ui}.ts[x] 是当前形态）
/EternoPax/Graduation/RAG_Explainer_1080p.mp4  成片（8′42″ · 1920×1080）
/EternoPax/Graduation/video/                  早期 noir 版本（kit.tsx / motion.tsx / shots/G1..G6 仍可作深色风格样例）
http://<服务器 IP>:8080/                    预览站（systemd: preview-site.service）
```

## 校验

```bash
python3 ~/.pi/agent/skills/writing-great-skills/scripts/validate_skill.py /EternoPax/Graduation/.agents/skills/remotion-explainer-video
# → OK: remotion-explainer-video passed all structural checks
```
