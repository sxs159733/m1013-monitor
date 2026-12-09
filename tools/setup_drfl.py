#!/usr/bin/env python3
"""准备 DRFL 运行库 / Stage the DRFL runtime.

DRFL 是斗山官方的 Windows 运行库，本仓库不分发。这个脚本帮你从**本机已有的**
VisualGrip / Doosan SDK / 官方 DRFL 包中，把需要的 5 个 DLL 一次性复制到
项目的 drfl/ 目录，避免手工复制时漏文件。

用法:
    python tools/setup_drfl.py --from "D:\\某处\\VisualGrip_Win64_20261024_heightfix"
    python tools/setup_drfl.py                 # 自动在常见位置搜索
    python tools/setup_drfl.py --list          # 只列出找到了什么，不复制
    python tools/setup_drfl.py --from ... --force   # 覆盖已有文件

复制完成后可验证: python tools/check_env.py --offline
"""

from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
TARGET_DIR = BASE_DIR / "drfl"

REQUIRED = [
    "DRFLWin64.dll",
    "PocoFoundation64.dll",
    "PocoNet64.dll",
    "msvcp100.dll",
    "msvcr100.dll",
]

# 常见的 VisualGrip / Doosan 安装位置（只用于提示，不存在也没关系）
HINT_DIRS = [
    os.environ.get("ProgramFiles", r"C:\Program Files"),
    os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
    r"C:\DoosanRobot",
    r"C:\Doosan",
    os.path.join(os.path.expanduser("~"), "Documents"),
    os.path.join(os.path.expanduser("~"), "Desktop"),
    os.path.join(os.path.expanduser("~"), "Downloads"),
]


def sha16(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def find_drfl_dirs(root: Path, max_depth: int = 4) -> list[Path]:
    """在 root 下有限深度搜索含 DRFLWin64.dll 的目录。"""
    hits: list[Path] = []
    root = root.resolve()
    for dirpath, dirnames, filenames in os.walk(root):
        depth = len(Path(dirpath).relative_to(root).parts)
        if depth >= max_depth:
            dirnames[:] = []
        dirnames[:] = [d for d in dirnames if d not in (".git", ".venv", "__pycache__", "node_modules")]
        if "DRFLWin64.dll" in filenames:
            hits.append(Path(dirpath))
    return hits


def score(folder: Path) -> int:
    """候选目录打分：包含的必需 DLL 越多越优先。"""
    return sum(1 for name in REQUIRED if (folder / name).is_file())


def scan_hints() -> list[Path]:
    found: list[Path] = []
    seen: set[str] = set()
    # 先看项目内（例如用户把 VisualGrip 解压到了项目下）
    for folder in [BASE_DIR / "_shared_extract", BASE_DIR]:
        if folder.is_dir():
            for hit in find_drfl_dirs(folder):
                key = str(hit).lower()
                if key not in seen:
                    seen.add(key)
                    found.append(hit)
    for base in HINT_DIRS:
        if not base or not os.path.isdir(base):
            continue
        try:
            for entry in os.scandir(base):
                if not entry.is_dir():
                    continue
                if not any(k in entry.name.lower() for k in ("visualgrip", "doosan", "drfl", "robot")):
                    continue
                for hit in find_drfl_dirs(Path(entry.path), max_depth=3):
                    key = str(hit).lower()
                    if key not in seen:
                        seen.add(key)
                        found.append(hit)
        except OSError:
            continue
    return found


def describe(folder: Path) -> str:
    have = [n for n in REQUIRED if (folder / n).is_file()]
    return f"{len(have)}/5 必需文件" + ("" if len(have) == len(REQUIRED) else f"  （缺: {', '.join(n for n in REQUIRED if n not in have)}）")


def copy_from(src: Path, force: bool) -> int:
    if not (src / "DRFLWin64.dll").is_file():
        print(f"[FAIL] {src} 里没有 DRFLWin64.dll")
        return 1

    missing = [n for n in REQUIRED if not (src / n).is_file()]
    if missing:
        print(f"[FAIL] 源目录缺文件: {', '.join(missing)}")
        print("       DRFL 需要这 5 个 DLL 齐全才能加载。请换一个完整的目录，")
        print("       或从 https://doosanrobotics.com/developer 下载完整 DRFL 包。")
        return 1

    TARGET_DIR.mkdir(parents=True, exist_ok=True)
    copied = 0
    for name in REQUIRED:
        s = src / name
        d = TARGET_DIR / name
        if d.is_file() and not force:
            if d.stat().st_size == s.stat().st_size and sha16(d) == sha16(s):
                print(f"[skip] {name}  已存在且一致")
                continue
            print(f"[warn] {name}  已存在但内容不同，用 --force 覆盖")
            continue
        shutil.copy2(s, d)
        print(f"[copy] {name}  {s.stat().st_size / 1024:,.0f} KB  → drfl/{name}")
        copied += 1

    # 一并带上斗山 DRFL 的许可证声明，符合 BSD-3 再分发要求
    lic = src / "Licenses" / "Doosan_API_DRFL_LICENSE.txt"
    if lic.is_file():
        shutil.copy2(lic, TARGET_DIR / "LICENSE-DRFL.txt")
        print("[copy] Licenses/Doosan_API_DRFL_LICENSE.txt → drfl/LICENSE-DRFL.txt")

    print(f"\n完成：复制 {copied} 个文件到 {TARGET_DIR}")
    print("验证: python tools/check_env.py --offline")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="把 DRFL 运行库复制到本项目 drfl/ 目录")
    parser.add_argument("--from", dest="src", default=None, help="包含 DRFLWin64.dll 的源目录")
    parser.add_argument("--list", action="store_true", help="只列出候选项，不复制")
    parser.add_argument("--force", action="store_true", help="覆盖已存在的文件")
    args = parser.parse_args()

    if args.src:
        src = Path(args.src).expanduser()
        if not src.is_dir():
            print(f"[FAIL] 目录不存在: {src}")
            return 1
        # 用户可能指向了上一级目录，这里顺手往下找一层
        if not (src / "DRFLWin64.dll").is_file():
            hits = sorted(find_drfl_dirs(src, max_depth=3), key=score, reverse=True)
            if not hits:
                print(f"[FAIL] 在 {src} 及其子目录里没找到 DRFLWin64.dll")
                return 1
            src = hits[0]
            print(f"[info] 在子目录里找到: {src}")
        return copy_from(src, args.force)

    print("在常见位置搜索 DRFLWin64.dll …\n")
    hits = sorted(scan_hints(), key=score, reverse=True)
    if not hits:
        print("[FAIL] 没找到。请手工指定路径：")
        print('       python tools/setup_drfl.py --from "D:\\路径\\VisualGrip_Win64_2026xxxx"')
        print("\n也可以从官方下载 DRFL for Windows：")
        print("       https://doosanrobotics.com/developer")
        return 1

    for i, folder in enumerate(hits, 1):
        print(f"  [{i}] {folder}")
        print(f"      {describe(folder)}")

    best = hits[0]
    if args.list:
        print("\n（--list 模式，未复制）")
        return 0

    print(f"\n使用得分最高的目录:\n  {best}\n")
    return copy_from(best, args.force)


if __name__ == "__main__":
    sys.exit(main())
