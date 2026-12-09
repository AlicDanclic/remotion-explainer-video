#!/usr/bin/env python3
"""selftest_all.py — 离线自检：不依赖 anything2explainer 也能跑。

为什么需要它：这个 skill 有 14 个脚本，改脚本是常态；没有总检就只能靠"上次跑过似乎没事"。
本自检只做**不需要 Remotion 工程**的检查——建工程、渲染、配音都必须有模板，
那是集成测试，放 CI 里跑；这里保证"脚本本身不坏、文档不指空、约定没漂"。

用法
    python3 scripts/selftest_all.py          # 全部
    python3 scripts/selftest_all.py usage    # 只跑某一组

退出码 0 全过；1 有失败（会逐条打印）。
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

# 自检会 import 兄弟脚本，别因此留下 __pycache__（检查项之一就是"没有缓存残留"）
sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
REFERENCES = ROOT / "references"
SKILL_MD = ROOT / "SKILL.md"

CHECKS = 0
FAILURES: list[str] = []


def check(ok: bool, name: str, detail: str = "") -> None:
    global CHECKS
    CHECKS += 1
    if not ok:
        FAILURES.append(f"{name}{('  ' + detail) if detail else ''}")


def suite_compile() -> None:
    """所有脚本必须能编译；文档里提到的 reference 必须存在。"""
    for f in sorted(SCRIPTS.glob("*.py")):
        try:
            compile(f.read_text(encoding="utf-8"), str(f), "exec")
        except SyntaxError as exc:
            check(False, f"compile {f.name}", f"{exc.lineno}: {exc.msg}")
        else:
            check(True, f"compile {f.name}")

    text = SKILL_MD.read_text(encoding="utf-8") + "\n" + \
        "".join(p.read_text(encoding="utf-8") for p in REFERENCES.glob("*.md"))
    for name in sorted(set(re.findall(r"references/[a-z0-9-]+\.md", text))):
        check((ROOT / name).is_file(), f"reference exists {name}")


def suite_usage() -> None:
    """每个脚本在"没有参数"时要给用法，不许抛 traceback。

    agents 会照着 traceback 猜参数，所以"崩了"比"没用法"更糟。
    """
    for f in sorted(SCRIPTS.glob("*.py")):
        if f.name == "selftest_all.py":
            continue          # 否则会自己调自己（无参数 = 跑全部套件）
        proc = subprocess.run([sys.executable, str(f)], capture_output=True,
                              text=True, cwd=tempfile.gettempdir(), timeout=60)
        out = (proc.stdout + proc.stderr).strip()
        crashed = "Traceback (most recent call last)" in out
        check(not crashed, f"no-arg {f.name} crashed", out[-160:])
        check(bool(out), f"no-arg {f.name} printed nothing")


def suite_rechunk() -> None:
    """字幕重排：文本一字不改，且不许出现超宽块。"""
    sample = (
        "第一章 引言\n"
        "检索增强生成把外部知识接进模型，它解决的是模型记不住新东西的问题。\n"
        "但接进来之后，怎么切块、怎么排序、怎么让模型真的用上，才是难点。\n"
    )
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "narration.txt"
        src.write_text(sample, encoding="utf-8")
        proc = subprocess.run([sys.executable, str(SCRIPTS / "rechunk_subs.py"),
                               str(src), "--check"],
                              capture_output=True, text=True)
        check(proc.returncode == 0, "rechunk --check exits 0", proc.stdout[-200:])
        out = proc.stdout + proc.stderr
        check("超出安全区 0" in out or "0 块" in out or "超宽 0" in out,
              "rechunk reports no overflow", out[-200:])
        # 文本不变：去掉分隔符后逐行相同
        after = [l.replace("\uff5c", "") for l in
                 (Path(tmp) / "narration.txt").read_text(encoding="utf-8").split("\n")]
        check(after == sample.split("\n"), "rechunk keeps text identical")


def suite_preview() -> None:
    """预览站：默认页要指向真实的 mp4，而不是写死的文件名。"""
    sys.path.insert(0, str(SCRIPTS))
    import preview_site as P  # noqa: E402

    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "film_final.mp4").write_bytes(b"\x00" * 10)
        (Path(tmp) / "s01.mp4").write_bytes(b"\x00" * 99)      # 分段产物，不该被选中
        (Path(tmp) / "chunk_0.mp4").write_bytes(b"\x00" * 99)
        check(P.pick_mp4(tmp) == "film_final.mp4", "preview picks final mp4",
              P.pick_mp4(tmp))
        check("{mp4}" not in P.DEFAULT_INDEX and "__MP4__" in P.DEFAULT_INDEX,
              "preview template uses a replaceable placeholder")


def suite_docs() -> None:
    """description 长度与触发词覆盖；README 不许承诺模板内置。"""
    text = SKILL_MD.read_text(encoding="utf-8")
    m = re.search(r"^description: (.+)$", text, re.M)
    check(bool(m), "SKILL.md has description")
    if m:
        check(len(m.group(1)) <= 1024, "description <= 1024",
              f"{len(m.group(1))} chars")
        for word in ("Remotion", "科普", "配音", "字幕"):
            check(word in m.group(1), f"description mentions {word}")

    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    check("anything2explainer" in readme, "README states the hard dependency")
    check("assets/template" not in readme, "README does not claim a bundled template")

    # 文档里提到自带脚本时，文件必须存在
    # 这两个由 anything2explainer 模板或工程提供，不在本 skill 的 scripts/ 里
    FROM_TEMPLATE = {"new_project.sh", "tts_build.py"}
    for name in sorted(set(re.findall(r"scripts/[a-z0-9_]+\.(?:py|sh)", text))):
        base = name.split("/")[-1]
        if base in FROM_TEMPLATE:
            continue
        check((ROOT / name).is_file(), f"script referenced exists {name}")


def suite_hygiene() -> None:
    """没有个人信息、没有残留缓存、没有重复文件。"""
    bad = []
    for path in list(SCRIPTS.glob("*.py")) + list(REFERENCES.glob("*.md")) + \
            [SKILL_MD, ROOT / "README.md"]:
        s = path.read_text(encoding="utf-8", errors="ignore")
        if path.name == "selftest_all.py":
            continue          # 自检里写着样例字面量，扫自己必然命中
        if re.search(r"(朱欣宇|9231047|C:/Users/[^<\s]|/root/[a-z])", s):
            bad.append(path.name)
    check(not bad, "no personal paths in docs/scripts", ", ".join(bad))

    caches = list(ROOT.rglob("__pycache__")) + list(ROOT.glob("scripts/*.bak"))
    check(not caches, "no caches or backups left", str(caches[:3]))


SUITES = {
    "compile": suite_compile,
    "usage": suite_usage,
    "rechunk": suite_rechunk,
    "preview": suite_preview,
    "docs": suite_docs,
    "hygiene": suite_hygiene,
}


def main(argv: list[str] | None = None) -> int:
    names = argv or list(SUITES)
    for name in names:
        fn = SUITES.get(name)
        if fn is None:
            FAILURES.append(f"unknown suite: {name}")
            continue
        fn()
    print(f"{CHECKS - len(FAILURES)}/{CHECKS} checks passed")
    for msg in FAILURES:
        print(f"FAIL {msg}")
    return 1 if FAILURES else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
