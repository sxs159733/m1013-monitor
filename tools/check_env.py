#!/usr/bin/env python3
"""环境自检 / Environment self-check.

逐项检查运行本监测台所需的条件，并给出可直接照做的修复建议。
不连接机器人也能跑（会跳过网络检查）。

用法:
    python tools/check_env.py                  # 全部检查（含网络连通性）
    python tools/check_env.py --offline        # 跳过网络检查
    python tools/check_env.py --ip 192.168.1.10   # 只检查指定 IP

退出码: 0 全部通过 / 存在 WARN；1 存在 FAIL。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import socket
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = BASE_DIR / "config.json"
DEFAULT_PORT = 12345

# DRFL 运行需要这 5 个 DLL 同时存在于同一目录
REQUIRED_DLLS = [
    ("DRFLWin64.dll", "DRFL 主库"),
    ("PocoFoundation64.dll", "DRFL 依赖（Poco 基础库）"),
    ("PocoNet64.dll", "DRFL 依赖（Poco 网络库）"),
    ("msvcp100.dll", "VC++ 2010 运行库"),
    ("msvcr100.dll", "VC++ 2010 运行库"),
]

RESULTS: list[tuple[str, str, str]] = []  # (level, title, detail)


def record(level: str, title: str, detail: str = "") -> None:
    RESULTS.append((level, title, detail))
    tag = {"OK": "[ OK ]", "WARN": "[WARN]", "FAIL": "[FAIL]", "INFO": "[INFO]"}[level]
    print(f"{tag} {title}")
    for line in detail.splitlines():
        if line.strip():
            print(f"       {line}")


def section(name: str) -> None:
    print(f"\n--- {name} " + "-" * max(0, 58 - len(name)))


# --------------------------------------------------------------- checks
def check_python() -> None:
    section("Python 运行时")
    major, minor = sys.version_info[:2]
    ver = f"{major}.{minor}.{sys.version_info[2]}"
    if major == 3 and minor >= 10:
        record("OK", f"Python {ver}", f"解释器: {sys.executable}")
    else:
        record(
            "FAIL",
            f"Python {ver} 版本过低",
            "需要 3.10 或更高版本。\n"
            "下载: https://www.python.org/downloads/windows/\n"
            "安装时务必勾选 \"Add python.exe to PATH\"。",
        )

    if sys.platform != "win32":
        record(
            "FAIL",
            f"当前平台 {sys.platform}，不是 Windows",
            "DRFL 只有 Windows x64 版本，本程序只能在 Windows 上运行。",
        )
    elif platform.machine().lower() not in ("amd64", "x86_64"):
        record("FAIL", f"CPU 架构 {platform.machine()}，不是 x64", "需要 64 位 Windows。")
    else:
        record("OK", f"平台 Windows {platform.release()} · {platform.machine()}")

    # 32 位 Python 无法加载 x64 DLL
    if sys.maxsize <= 2**32:
        record("FAIL", "当前是 32 位 Python", "必须使用 64 位 Python 才能加载 x64 的 DRFLWin64.dll。")


def check_deps() -> None:
    section("Python 依赖")
    try:
        import PySide6  # noqa: F401
        from PySide6 import __version__ as pyside_ver
    except Exception as exc:
        record(
            "FAIL",
            "PySide6 未安装或无法导入",
            f"{exc}\n修复: pip install -r requirements.txt",
        )
        pyside_ver = None
    else:
        record("OK", f"PySide6 {pyside_ver}")

    try:
        import pyqtgraph

        record("OK", f"pyqtgraph {pyqtgraph.__version__}")
    except Exception as exc:
        record("FAIL", "pyqtgraph 未安装或无法导入", f"{exc}\n修复: pip install -r requirements.txt")

    try:
        import numpy

        record("OK", f"numpy {numpy.__version__}")
    except Exception as exc:
        record("FAIL", "numpy 未安装或无法导入", f"{exc}\n修复: pip install -r requirements.txt")


def load_config() -> dict:
    if not CONFIG_PATH.is_file():
        return {}
    try:
        data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def dll_candidates(cfg: dict) -> list[Path]:
    cands: list[Path] = []
    if cfg.get("dll_dir"):
        cands.append(Path(cfg["dll_dir"]))
    cands.append(BASE_DIR / "drfl")
    cands.append(BASE_DIR)
    # 从 VisualGrip 包解压出来的备用目录
    shared = BASE_DIR / "_shared_extract"
    if shared.is_dir():
        cands.extend(sorted(p for p in shared.iterdir() if p.is_dir()))
    return cands


def check_drfl() -> Path | None:
    section("DRFL 运行库")
    cfg = load_config()
    found_dir = None
    for folder in dll_candidates(cfg):
        try:
            if (folder / "DRFLWin64.dll").is_file():
                found_dir = folder
                break
        except OSError:
            continue

    if found_dir is None:
        record(
            "FAIL",
            "未找到 DRFLWin64.dll",
            "按以下任一方式准备运行库：\n"
            "  1) 从已有的 Doosan VisualGrip / Doosan SDK 安装目录复制：\n"
            "     python tools/setup_drfl.py --from \"D:\\路径\\VisualGrip_Win64\"\n"
            "  2) 从 https://doosanrobotics.com/developer 下载 DRFL for Windows，\n"
            "     把 bin 目录下的 5 个 DLL 手工放入 .\\drfl\\\n"
            "需要放入 drfl/ 的文件:\n"
            + "\n".join(f"     {name:<24} {desc}" for name, desc in REQUIRED_DLLS),
        )
        return None

    record("OK", f"运行库目录: {found_dir}")

    missing = []
    for name, desc in REQUIRED_DLLS:
        path = found_dir / name
        if not path.is_file():
            missing.append((name, desc))
            record("FAIL", f"缺少 {name}（{desc}）")
            continue
        size = path.stat().st_size
        if size == 0:
            record("FAIL", f"{name} 是空文件（0 字节）", "文件损坏，请重新复制。")
            continue
        digest = hashlib.sha256(path.read_bytes()).hexdigest()[:16]
        record("OK", f"{name}  {size / 1024:,.0f} KB  sha256:{digest}…")

    if missing:
        record(
            "WARN",
            f"共缺少 {len(missing)} 个依存库",
            "DRFLWin64.dll 会因找不到依赖而加载失败，程序启动时会弹出 \"DRFL 加载失败\"。\n"
            "最省事的办法是用 tools/setup_drfl.py 整体复制，避免漏文件。",
        )
        return None
    return found_dir


def check_config(cfg: dict) -> None:
    section("配置文件 config.json")
    if not CONFIG_PATH.is_file():
        record(
            "WARN",
            "config.json 不存在",
            "首次启动程序会自动生成。也可以复制模板：\n"
            "  copy config.example.json config.json",
        )
        return

    record("OK", "config.json 存在且为合法 JSON")
    r1 = str(cfg.get("robot1_ip", "") or "").strip()
    r2 = str(cfg.get("robot2_ip", "") or "").strip()
    if r1:
        record("INFO", f"R1 目标 IP: {r1}")
    else:
        record("FAIL", "robot1_ip 为空", "至少配置一台机器人的 IP，否则无法连接。")
    if r2:
        record("INFO", f"R2 目标 IP: {r2}")
    else:
        record("INFO", "robot2_ip 为空 → 单机模式（只连 R1），这是允许的")

    auto = cfg.get("auto_connect", True)
    record("INFO", f"auto_connect = {auto}" + ("（启动后自动连接）" if auto else "（需手动点连接）"))
    if cfg.get("dll_dir"):
        record("INFO", f"dll_dir = {cfg['dll_dir']}")


def tcp_probe(ip: str, port: int, timeout: float = 2.0) -> tuple[bool, str]:
    try:
        with socket.create_connection((ip, port), timeout=timeout):
            return True, "端口可连接"
    except socket.timeout:
        return False, f"{timeout:.0f}s 内无响应（IP 不通或被防火墙丢弃）"
    except ConnectionRefusedError:
        return False, "端口拒绝连接（IP 可达，但 12345 没有服务在监听）"
    except OSError as exc:
        return False, str(exc)


def check_network(cfg: dict) -> None:
    section(f"网络连通性（TCP {DEFAULT_PORT}）")
    targets = [
        (name, ip)
        for name, ip in (
            ("R1", str(cfg.get("robot1_ip", "") or "").strip()),
            ("R2", str(cfg.get("robot2_ip", "") or "").strip()),
        )
        if ip
    ]

    if not targets:
        record("WARN", "没有可检查的目标 IP", "先在 config.json 里填写机器人控制器 IP。")
        return

    for name, ip in targets:
        ok, msg = tcp_probe(ip, DEFAULT_PORT)
        if ok:
            record("OK", f"{name} {ip}:{DEFAULT_PORT} 可连接", "说明 IP 与端口都没问题。")
        else:
            record(
                "FAIL",
                f"{name} {ip}:{DEFAULT_PORT} 连不上",
                f"{msg}\n排查顺序：\n"
                f"  1) ping {ip}   ← 不通则是 IP/网段/网线问题\n"
                "  2) 确认本机 IP 与控制器同网段（例如 192.168.137.x / 255.255.255.0）\n"
                "  3) 关掉 Windows 防火墙对该网卡的拦截，或放行 12345/tcp\n"
                "  4) 在示教器上确认机器人已开机、网络已启用",
            )


def check_local_ips() -> None:
    section("本机网卡地址")
    ips: list[str] = []
    try:
        host = socket.gethostname()
        for info in socket.getaddrinfo(host, None, socket.AF_INET):
            addr = info[4][0]
            if addr not in ips and not addr.startswith("127."):
                ips.append(addr)
    except Exception:
        pass
    if ips:
        record("INFO", "本机 IPv4: " + ", ".join(ips), "确认机器人网段与之匹配。")
    else:
        record("WARN", "未能枚举本机 IPv4 地址", "用 ipconfig 手工确认。")


# ------------------------------------------------------------------ main
def main() -> int:
    parser = argparse.ArgumentParser(description="机械臂监测台环境自检")
    parser.add_argument("--offline", action="store_true", help="跳过网络连通性检查")
    parser.add_argument("--ip", default=None, help="只检查这一个 IP（覆盖 config.json）")
    args = parser.parse_args()

    print("=" * 64)
    print(" 斗山 M1013 双机监测台 · 环境自检")
    print(f" 项目目录: {BASE_DIR}")
    print("=" * 64)

    check_python()
    check_deps()
    check_drfl()
    cfg = load_config()
    if args.ip:
        cfg = dict(cfg)
        cfg["robot1_ip"] = args.ip
        cfg["robot2_ip"] = ""
    check_config(cfg)

    if args.offline:
        section("网络连通性")
        record("INFO", "已跳过（--offline）")
    else:
        check_local_ips()
        check_network(cfg)

    fails = sum(1 for lvl, _t, _d in RESULTS if lvl == "FAIL")
    warns = sum(1 for lvl, _t, _d in RESULTS if lvl == "WARN")
    oks = sum(1 for lvl, _t, _d in RESULTS if lvl == "OK")

    print("\n" + "=" * 64)
    print(f" 结果: {oks} 通过 / {warns} 警告 / {fails} 失败")
    if fails:
        print(" 有 FAIL 项，按上面提示处理后重新运行本脚本。")
    elif warns:
        print(" 没有阻塞性问题，可以先启动程序试试：启动监测台.bat")
    else:
        print(" 全部通过，可以启动: 启动监测台.bat")
    print("=" * 64)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
