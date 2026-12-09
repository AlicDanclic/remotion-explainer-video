#!/usr/bin/env python3
"""带 Range 支持的极简预览站（大 mp4 拖动进度条秒响应）。

用法：
  preview_site.py <dir> [port=8080]          # 直接跑，前台阻塞
  preview_site.py <port>                     # 根目录 = 当前目录（systemd 里 WorkingDirectory 设好即可）
  preview_site.py <dir> --index  # 只在 <dir>/index.html 缺失时生成一个默认页

长跑请配 systemd（见 preview-site.service 模板）：
  cp preview-site.service.example /etc/systemd/system/<名字>.service  # 改成项目名，改 WorkingDirectory 与端口
  systemctl daemon-reload && systemctl enable --now <你的 unit 名>

页面需要：index.html（自带首帧 poster + 章节卡 + 播放控制）、<slug>.mp4、hero.jpg、thumb_*.jpg。
默认页会自动挑交付片当播放源（跳过 chunk、final/full 优先、同优先级取最大），不写死文件名。
"""
import os
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = ''
CTYPE = {'.mp4': 'video/mp4', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.png': 'image/png',
         '.html': 'text/html; charset=utf-8', '.css': 'text/css; charset=utf-8',
         '.js': 'application/javascript; charset=utf-8', '.json': 'application/json', '.svg': 'image/svg+xml'}


class Handler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def log_message(self, fmt, *args):
        sys.stderr.write('%s %s\n' % (self.address_string(), fmt % args))

    def _resolve(self):
        path = self.path.split('?')[0].split('#')[0]
        if path == '/':
            path = '/index.html'
        fs = os.path.normpath(os.path.join(ROOT, path.lstrip('/')))
        # 目录请求 → 自动补 index.html（`/review/s1` 与 `/review/s1/` 都能开）
        if os.path.isdir(fs):
            fs = os.path.join(fs, 'index.html')
        if not fs.startswith(ROOT) or not os.path.isfile(fs):
            return None
        return fs

    def do_HEAD(self):
        fs = self._resolve()
        if not fs:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header('Content-Type', CTYPE.get(os.path.splitext(fs)[1], 'application/octet-stream'))
        self.send_header('Content-Length', str(os.path.getsize(fs)))
        self.send_header('Accept-Ranges', 'bytes')
        self.end_headers()

    def do_GET(self):
        fs = self._resolve()
        if not fs:
            self.send_error(404)
            return
        size = os.path.getsize(fs)
        ctype = CTYPE.get(os.path.splitext(fs)[1], 'application/octet-stream')
        rng = self.headers.get('Range')
        if rng:
            m = re.match(r'bytes=(\d*)-(\d*)', rng)
            if not m:
                self.send_error(400)
                return
            start = int(m.group(1)) if m.group(1) else 0
            end = int(m.group(2)) if m.group(2) else size - 1
            end = min(end, size - 1)
            if start > end:
                self.send_response(416)
                self.send_header('Content-Range', f'bytes */{size}')
                self.end_headers()
                return
            length = end - start + 1
            self.send_response(206)
            self.send_header('Content-Type', ctype)
            self.send_header('Content-Range', f'bytes {start}-{end}/{size}')
            self.send_header('Content-Length', str(length))
            self.send_header('Accept-Ranges', 'bytes')
            self.end_headers()
            with open(fs, 'rb') as f:
                f.seek(start)
                left = length
                while left > 0:
                    chunk = f.read(min(65536, left))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    left -= len(chunk)
            return
        self.send_response(200)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(size))
        self.send_header('Accept-Ranges', 'bytes')
        self.send_header('Cache-Control', 'no-cache')
        self.end_headers()
        with open(fs, 'rb') as f:
            while True:
                chunk = f.read(65536)
                if not chunk:
                    break
                self.wfile.write(chunk)


DEFAULT_INDEX = """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>视频预览</title>
<style>body{margin:0;background:#0B0E14;color:#EAF2FF;font-family:system-ui,sans-serif;display:flex;flex-direction:column;min-height:100vh}
main{margin:auto;width:min(1200px,96vw);padding:24px}h1{font-size:22px;margin:0 0 14px}
video{width:100%;background:#000;border-radius:12px;box-shadow:0 0 0 1px #22262f}</style></head>
<body><main><h1>视频预览</h1><video src="__MP4__" controls preload="metadata" playsinline></video></main></body></html>
"""


def pick_mp4(directory: str) -> str:
    """默认页的播放源：取目录里最像交付片的 mp4。

    写死文件名（原来是 rag.mp4）换个 slug 就 404 —— 预览站是交付的最后一环，
    这种错只有用户点开才发现。规则：跳过 chunk；final/full 优先；同优先级取最大。
    """
    candidates = []
    try:
        for name in os.listdir(directory or '.'):
            low = name.lower()
            if not low.endswith('.mp4'):
                continue
            if 'chunk' in low or low.startswith('s0'):
                continue
            size = os.path.getsize(os.path.join(directory or '.', name))
            rank = 1 if ('final' in low or 'full' in low) else 0
            candidates.append((rank, size, name))
    except OSError:
        pass
    return max(candidates)[2] if candidates else "video.mp4"

if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    # 支持两种写法：`preview_site.py <dir> [port]` 与 `preview_site.py <port>`（此时根目录 = 当前工作目录）
    a1 = sys.argv[1]
    if a1.isdigit():
        ROOT = os.getcwd()
        port = int(a1)
    else:
        ROOT = os.path.abspath(a1)
        port = next((int(a) for a in sys.argv[2:] if a.isdigit()), 8080)
    idx = os.path.join(ROOT, 'index.html')
    # 文档里写了 --index，但之前没实现：只生成默认页就退出，方便 CI 里预检
    only_index = '--index' in sys.argv
    if only_index and os.path.exists(idx):
        print(f'已存在，未覆盖：{idx}')
        sys.exit(0)
    if not os.path.exists(idx):
        open(idx, 'w', encoding='utf-8').write(
            DEFAULT_INDEX.replace('__MP4__', pick_mp4(ROOT or '.')))
        print(f'生成默认 {idx}')
    if only_index:
        sys.exit(0)
    ThreadingHTTPServer.request_queue_size = 128
    srv = ThreadingHTTPServer(('0.0.0.0', port), Handler)
    srv.daemon_threads = True
    print(f'serving {ROOT} on 0.0.0.0:{port}', flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
