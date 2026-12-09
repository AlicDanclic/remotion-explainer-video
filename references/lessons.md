# 踩过的坑（按症状查）

每条都是这条样片真实发生过、修过的问题。改片子前扫一遍，能省一轮返工。

## 文案 / 配音

**edge-tts 403 `WSServerHandshakeError`**
`pip install --break-system-packages --upgrade edge-tts`（7.2.8 → 7.3.1 修掉）。旧版对 bing 端点握手被拒，重试 4 次仍失败。

**用户给了策划文档，我却改写了文案**
教训：用户说「用我给的材料」时，解说词必须逐句取原文。改写要被明确授权。样片为此重跑了两次配音 + 重排了全部帧号（≈15 分钟纯浪费）。
**改一句的代价**：所有句子的 `from/to` 全部变化 → 所有镜头里硬编码的帧号、`ranges.ts`、`分镜表.md` 全部作废。所以文案阶段就要定稿。

**字幕块切在拉丁词中间**
`cos(θ)=(A·B)/(‖A‖*‖B‖)` 被切成 `cos(θ)=(A·B)/(` / `‖A‖*‖B‖)` 还勉强，但 `Cosine` / `Similarity` 被劈成 `（Cosine` `Similarity）` 后读起来是断的。切块器必须把连续拉丁串当一个不可分 token。

**公式句子超长**
原文 `公式为：similarity = cos(θ) = ...` 念了 7.2 秒且断成 6 个碎块。这是原文自带的，**不改**，但要在画面上给一个完整公式 + 实时读数（θ 扫描 + cos θ 数字），让观众看得懂而不是听得懂。

**段末句末块太短**
`tts_build.py` 会列出 `末块 <45 帧` 的段末句。补 `## gap 24`（不改词、缓存命中、2 分钟重跑），给末拍元素留够 30 帧稳定期。

## 分镜 / 画面

**元素都写在 y>620**
说明文字（`答案正好跨在接缝上…`、`每个分支独立质检…`）写到 y646–654，正好压在字幕带 y637–690。修法：统一上移到 y≤604，并给主角让出空间（样片在 SC14/17/25/30 各踩一次）。

**「入场即停」**
第一版 30 个镜头里 27 个 `motion_check` 失败，最长静止 5–18 s。根因：小图元（点、光点、扫描线）的面积太小，320×180 采样后平均变化 <0.35，被判为静止。
修法：加 `src/motion.tsx` —— 每镜头一条 300px 宽的淡光带横向往复（`Glide`），opacity ≈0.2、周期 90 帧。加完静止占比 8–30%、最长静止 ≤1.2 s，一次全过。
**不要**给静止物体加漂浮/呼吸来骗指标。

**末拍稳定期不足**
末镜头 27.3 s 里最后一句话的答案卡落位后只剩 0 帧。修法两处：`motion.tsx` 让末镜头光带在 `to−45` 就停（留落位期），而不是亮到最后。

**片尾压黑压太早**
`ENDING_RANGE` 原本 `LAST_TO + 3`，末镜头的元素还没落稳就被黑场盖住。改成 `LAST_TO + 33`（30 帧稳定期），`ENDING_TOP_RANGE` 同步。

**文字重叠而断言全绿**
两行说明用 `body.y + body.h - N` 手算，而且没进 Layout Tree → 断言只校验了 10 个大块。
修法：`textLeaf()` 登记 + 高度取 `LINE.*` + 竖向改 `below()` 链式 + 断言加"文字与任何非父元素相交即抛错"。详见 `minimal-review.md` §1。

**网络连线"看不见"**
`INK2 × 0.55` 在白底合成出 `#A1A1A1`，和发丝线同档 → 消失。语义结构线必须 `INK × 0.65–0.75`。见 §2。

**浅色文字**
用户点名"去掉所有浅色文字"。`INK2/INK3` 统一 `#4B5563`，浅灰只给线。见 §3。

**多余说明文字**
`Wiki Index · 每排 9 本`、`抽出一本 · 翻到对应的一页`、`page 03 · wiki/index`、`parametric memory vs. external index` —— 全删。
四类必删：数数 / 描述动作 / 重复副标 / 背景常识。删字后腾出的高度要还给结构（书页区 16SP→12SP，书架变高）。见 §4。

**自己画的几何图标太简陋**
用户要求上网找 SVG。用 Lucide（ISC）内联 path：`book / book-open / books / file-text / search`，`strokeWidth` 1.4–1.5。见 §5。

**自作主张做了 6 个场景**
用户要的是"按原策划 s01、s02 逐镜来，一个一个确认"。一镜一渲一发布，等"过"再前进。见 §7。

## 渲染

**`ProtocolError (Page.bringToFront): Target closed`**
2 核 3.9G 内存下人脸识别级的整片渲染会被 Chrome 回收；`--concurrency=2` 全片 16385 帧必崩。
稳定路径：按章切 6 段（每段 2098–3379 帧），每段 `--concurrency=2`，段成后 concat + 重封装配音。每段 8–25 分钟。

**两个 render 并行 = 两个都崩**
在 `pkill` 之后残留的 render 进程会继续吃内存（ps 里能看到 `remotion render` 还活着）。切段前先 `pkill -9 -f 'remotion render'`、`pkill -9 -f chrome-headless-shell`，确认 `free -m` 可用 >1.5G 再起。

**concat 丢音轨**
`concat -c copy` 在段与段之间会保留音轨，但段是无声渲染时拼出来的视频无音轨；正确做法是先 `-an -c copy` 拼视频，再 `-i audio.wav -c:v copy -c:a aac -shortest` 一次重封装（否则会出现「音画漂移」或 30 秒静音）。

**分段渲染的帧区间是 0 起的**
`remotion render --frames=A-B` 用 0 起索引。第 `a` 帧（1 起）对应 `--frames=(a-1)`。样片的段边界是 `1-2098 → 0-2097`、`2099-4499 → 2098-4498`。

## 质检脚本

**`motion_check.py` 读不到镜头区间**
它先找 `分镜表.md`，正则要求 `| SC01 名称 | 101–238 |`（`–` 是 en dash）。从 `ranges.ts` 直接生成的分镜表若写成 `| 1 | 名称 | 78–444 |` 会读不到 → `没有镜头区间`。
修法：生成分镜表时把 id 渲染成 `SC01…SC30`。

**`frame_metrics.py` 找不到 `frame_0078.jpg`**
它按 `frame_%04d.jpg` 找帧，而 `ffmpeg -q:v` 输出的是 `f_%05d.jpg`。建一层软链（`scripts/gen_ranges.py --linkframes` 可代劳），或者别跑这个脚本（`motion_check` 已覆盖主要判据）。

## 预览站

**Python `http.server` 不支持 Range**
Chrome 拖动进度条会重发 Range 请求，`SimpleHTTPRequestHandler` 返回 200 全量 → 每次拖动都重下 64MB。
必须自己写 handler 返回 **206 + Content-Range**（`scripts/preview_site.py`），并设 `protocol_version='HTTP/1.1'` + 分块读文件，否则大文件 keep-alive 会卡。

**`ThreadingHTTPServer` 队列太短**
默认 `request_queue_size=5`，浏览器一次并发 6 个 Range 请求就会 `Connection refused`。设 128。

**首帧全黑**
`<video>` 在 metadata 加载前是一块黑。给 `poster="hero.jpg"`（片头主标题帧），观感差别很大。

## 环境

- 磁盘：一条 9 分钟片 ≈ 2 GB（`fin_frames/` 逐帧 jpg 就占 1 GB）。`df -h` 检查 ≥5 G。
- 帧图：只保留 `fin_frames/` 用于 QC，交付后可以删（成片里已经有全部信息）。
- `build_dev/` 是 bundle 产物（≈40 MB），改代码后**不用重新 bundle**，`still`/`render` 直接读 bundle 里的是旧代码 → 必须重 bundle 才生效。这个坑很隐蔽：改了画面却看到旧结果，99% 是忘了 rebundle。


## 文字重叠：断言看不见"没登记的文字"

**症状**：一镜里某行说明文字压在面板边框上、或压在书页图形上，肉眼一眼可见，但 `assertTree` 全绿。

**根因两条，缺一不可**：
1. 那些文字是用 `body.y + body.h - 40` 这类**手算偏移**摆的，不是 `below()` 交接出来的；
2. 它们**根本没写进 Layout Tree**（只写了 10 个"大块"矩形），于是断言只校验了那 10 个。

**修法（都做了才算修完）**：
- 文字一律用 `textLeaf()` 登记，高度用 `LINE.caption / LINE.h1 / …`（= 字号 × 行高），不手填；
- 竖向排布改成链式 `below(prev, SP*N)`，并让**最后一块**去满足总高预算（`panelH = body.h - 前面的和`），
  而不是每块各自算 `- N`；
- 断言里加一条：**文字与任何非父元素相交 >2px 即抛错**；再加一条：父子关系必须"子完全在父内"。

改完必须重出静帧并复算：把每块文字的"允许矩形"和实测墨迹 bbox 对比，溢出（底超 >2px）就是还没修好。

## 行扫线 / 逐条高亮是"往复变化"，极简风格里算缺陷

`ReadLine`（1px 线在内容区上下扫）、`focusIndex`（列表逐条轮换加深）在深色片里是"在动"的手段，
在极简风格里它们是**A→B→A 的往复**，与"说明文本落位即静止"直接冲突。用户反馈"背景有彩色线条移动"、
"状态不要来回变"就是这两样。删掉它们之后，`motion_check` 会全判静止——**那是对的**，
换用 `state_check.py`（背景零运动 / 方向翻转 ≤4 / 每镜非空场）。

## 字幕 / 分辨率（第三轮返工，最贵的一段）

**「断句不符合人的断句方式」**
根因：断块器按字数**贪心塞满**（填到上限就切），于是把词组劈开、末尾剩孤块。
修：`scripts/rechunk_subs.py` —— 断点优先级 句末(3) > 分句(2) > 词边界(1)，
块宽上限放宽到 34em(≈1088px)，<12 字的块并回前块。块数 201 → 123，平均宽度 551px → 695px。
细节见 `references/resolution-and-subtitles.md` §2。

**「一行显示很多都不到一半」**
同一根因的另一面：贪心切得碎 → 每块只占安全区一半。放宽块宽后 ≥50% 宽度的块从 42% 升到 68%。

**「字幕居中显示」**
`left: M` + `width: W-2M` 是左对齐；改成满宽 + `textAlign: center`。
中文标点在字盒里贴左，字形墨迹重心偏左 16px → 加 `translateX(10px)`（设计坐标）补偿，实测偏差 ≤1px。
**不要**用 flex 居中（末字字距会把视觉中心拉偏）。

**字幕压在进度条上（潜伏 bug）**
字幕 top 用了 `H - SUB_H - SP*2 = 666`，占 666..704；进度条方块在 692..700 → 重叠 8px。
720p 下只是"有点挤"，1080p 放大后一眼看出。修：`SUB_TOP = H - BAR_H - SUB_BAR_GAP - SUB_H`。

**升 1080p 时改了绝对值**
第一反应是改 `W/H/SP/TYPE` 的绝对值 → 等于全片重排，所有 `expr` 与断言全部失效。
正解：`KS = 1.5` + 外层 `transform: scale(KS)`，布局永远在 1280×720 坐标系。
坑：外层缩放后 chrome 里**不能再乘 KS**（字幕字号、居中补偿量都会二次放大，实测字幕宽 1728px 顶到安全区）。

**svg 画布写死 1280×720**
14 个场景的箭头 / 连线层都是 `<svg width={1280} height={720}>`，缩放后这些层被裁掉一半。
改成 `<svg width={W} height={H}>`（W/H 来自 tokens）。

## 标签 / 框的尺寸（两处压字事故）

**先记住一条元规则：压字问题先问"这个尺寸是从哪来的"**
两次事故的共同点都是**尺寸按 SP 取整拍脑袋给的**，而内容是可变长度（4 个汉字、一行 23px 正文）。
只要尺寸不由内容反推，换个文案就再压一次。

**「分步检索」压到隔壁 z 卡上**
标签列 `13SP = 104px`，而 4 个 `TYPE.h2 = 32px` 汉字实测墨迹 135px → 溢到 x=199，隔壁卡左边框在 184。
修：`TAG_W = SP*18 = 144px`。规则：**标签列宽 ≥ 字数 × 字号 × 1.05**。

**「谁是 A 的父亲」压到框的下边线**
框高 `SP*5 = 40px`，行盒 `LINE.body = 37px`，文字起点 `+SP*1.5` → 文字底到 y+49，越出 9px。
修：框高 = `LINE.body + SP*2 = 53px`，文字矩形单独登记并垂直居中。
规则：**框高由内容行盒反推**，别按 SP 取整就交差。

## 工具自身的三处误报（不修工具就会开始跳过检查）

**tightness 把祖孙关系当重叠**
只跳过直接 parent，隔两层的 `term`（外框）与 `termHeadText` 仍被判重叠。
修：沿 parent 链上溯 10 层，祖先/后代跳过。

**tightness 的「压字」把 1px 边框算成外环墨迹**
文字紧贴容器边框时，边框像素落进 `y-6..y+h+6` 的外环 → 误报 252px。
修：`inside` 统计含边界（`img[y:y+h+1, x:x+w+1]`）。

**审阅页静帧没真的拷进去**
`make_review.py` 只写 `<img src="f1234.png">`，不拷文件；`--stills /tmp/st05` 的结果是服务器上一片"没有静帧"。
发布前必须 `cp /tmp/st<NN>/*.png preview/review/s<NN>/`，
并用 `for f in $(grep -o 'f[0-9]*\.png' index.html | sort -u); do [ -f "$f" ] || echo missing; done` 自查。

## 渲染流程（这次踩的两个）

**后台渲染进程被工具超时打断，但子进程还活着**
用 `nohup ... &` 起渲染后，父 shell 退出，`render_chunks.sh` 与 chrome-headless-shell 继续跑；
再起第二个就 OOM。规则：起之前先 `pkill -9 -f render_chunks; pkill -9 -f chrome-headless-shell`，
并确认 `pgrep -af render` 为空再起。

**分段渲染要真的分段**
`render_chunks.sh` 会跳过已存在的段（幂等）。**改过代码后必须删 `renders/chunks/` 再跑**，
否则它会把旧代码渲出的段拼进新片里（这次差点把 720p 的段拼进 1080p 成片）。
