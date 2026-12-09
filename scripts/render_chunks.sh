#!/bin/bash
# 分段渲染 + 拼接 + 重封装配音（2 核 / 4G 机器的稳定路径）
# 用法：render_chunks.sh <project_dir> [段数=6] [crf=18]
#   - 段边界由 src/common/timeline.ts 的 CHAPTER_STARTS 推出（每章一段；章数 > 段数时合并相邻章）
#   - 已存在的段会跳过（幂等，可反复重跑）
#   - 每段失败重试一次；两次都失败则退出非零
#   - 结束时输出 renders/<slug>_vN.mp4 的 ffprobe 摘要
set -uo pipefail
PRJ=${1:?usage: render_chunks.sh <project_dir> [segments=6] [crf=18]}
NSEG=${2:-6}
CRF=${3:-18}
cd "$PRJ" || exit 1

SLUG=$(python3 -c "import re;print(re.search(r\"slug:\s*'([^']+)'\", open('src/config.ts').read()).group(1))")
mkdir -p renders/chunks

# 段边界：按章起始帧切；章数不足 NSEG 时按章合并，章数多于 NSEG 时按字数均分
python3 - "$NSEG" > /tmp/_chunks.txt <<'PY'
import re, sys, json
nseg = int(sys.argv[1])
src = open('src/common/timeline.ts').read()
total = int(re.search(r'TOTAL_FRAMES\s*=\s*(\d+)', src).group(1))
starts = [int(m.group(1)) for m in re.finditer(r'\{n: \d+, title:.*?from: (\d+)\}', src)]
starts = starts or [1]
# 章起始帧列表 → 段边界（首段从 1 开始）
bounds = [1] + starts[1:] + [total + 1]
while len(bounds) - 1 > nseg:
    # 合并最短的相邻段
    lens = [(bounds[i + 1] - bounds[i], i) for i in range(len(bounds) - 1)]
    lens.sort()
    i = lens[0][1]
    del bounds[i + 1]
while len(bounds) - 1 < nseg:
    # 拆最长段
    lens = [(bounds[i + 1] - bounds[i], i) for i in range(len(bounds) - 1)]
    lens.sort(reverse=True)
    i = lens[0][1]
    mid = (bounds[i] + bounds[i + 1]) // 2
    bounds.insert(i + 1, mid)
for k in range(len(bounds) - 1):
    a, b = bounds[k], bounds[k + 1] - 1
    print(f'{k + 1} {a} {b}')
PY

echo "== $SLUG · 段计划"; cat /tmp/_chunks.txt

# 内存保护：确保没有别的 render 在跑
if pgrep -f 'remotion render' > /dev/null; then
  echo "⚠ 已有 remotion render 在跑，先杀掉再继续（并行会互相 OOM）"
  pgrep -af 'remotion render'
  exit 2
fi

# bundle（改了 src 必须重新 bundle）
if [ "${SKIP_BUNDLE:-0}" != 1 ]; then
  rm -rf build_full_chunks
  npx remotion bundle src/index.ts --out-dir build_full_chunks --log=error || exit 1
fi

FAIL=0
while read -r IDX A B; do
  OUT="renders/chunks/c${IDX}.mp4"
  if [ -s "$OUT" ]; then echo "-- skip chunk $IDX ($OUT 已存在)"; continue; fi
  echo "== chunk $IDX frames $((A - 1))-$((B - 1))"
  for try in 1 2; do
    if npx remotion render build_full_chunks Video "$OUT" --codec=h264 --crf="$CRF" \
        --frames=$((A - 1))-$((B - 1)) --concurrency=2 --timeout=600000 --log=error; then
      break
    fi
    echo "   retry $try failed (chunk $IDX)"; pkill -9 -f chrome-headless-shell 2>/dev/null; sleep 3
  done
  [ -s "$OUT" ] || { echo "✗ chunk $IDX FAILED"; FAIL=1; }
done < /tmp/_chunks.txt
[ $FAIL -eq 0 ] || exit 1

# 拼接：先拼无声视频，再一次性重封装配音（避免音画漂移）
LIST=renders/chunks/list.txt
: > "$LIST"
while read -r IDX _A _B; do echo "file 'c${IDX}.mp4'" >> "$LIST"; done < /tmp/_chunks.txt
ffmpeg -v error -y -f concat -safe 0 -i "$LIST" -an -c copy renders/_video_only.mp4 || exit 1

AUDIO="public/assets/$SLUG/audio.wav"
if [ -s "$AUDIO" ]; then
  OUTV="renders/${SLUG}_v1.mp4"
  ffmpeg -v error -y -i renders/_video_only.mp4 -i "$AUDIO" -c:v copy -c:a aac -b:a 192k -shortest "$OUTV" || exit 1
  rm -f renders/_video_only.mp4
  echo "-- 成片：$OUTV"
else
  echo "⚠ 没有 $AUDIO，只输出无声视频 renders/_video_only.mp4"
  OUTV=renders/_video_only.mp4
fi

ffprobe -v error -show_entries format=duration,size -show_entries stream=codec_name,width,height,r_frame_rate -of default=nw=1 "$OUTV"
echo "== 音量抽检（前 8 秒）"
ffmpeg -i "$OUTV" -t 8 -af volumedetect -f null /dev/null 2>&1 | grep -E 'mean_volume|max_volume' || true
echo ALLDONE
