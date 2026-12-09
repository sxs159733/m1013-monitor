#!/usr/bin/env python3
"""无界面连接测试 / Headless connection test.

不启动 PySide6 界面，直接用 DRFL 连一台控制器，打印版本信息、机器人状态，
并实时采样若干秒，最后给出实际采样率。用来在没有显示器 / 远程排查时确认
"IP 对不对、DLL 能不能加载、监控数据有没有在流"。

用法:
    python tools/test_connection.py                      # 用 config.json 里的 R1
    python tools/test_connection.py --ip 192.168.137.101
    python tools/test_connection.py --ip 192.168.137.102 --seconds 5 --rate
    python tools/test_connection.py --ip 192.168.137.101 --json

只读：只调用 open_connection / get_* / set_on_monitoring_data，不发任何控制指令。
退出码: 0 成功收到数据；1 失败。
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from drfl_client import (  # noqa: E402
    DEFAULT_PORT,
    PROGRAM_STATE_NAMES,
    ROBOT_MODE_NAMES,
    ROBOT_STATE_NAMES,
    SPEED_MODE_NAMES,
    DrflLibrary,
    RobotClient,
)


def pick_dll_dir(explicit: str | None) -> str:
    cands: list[Path] = []
    if explicit:
        cands.append(Path(explicit))
    cfg_path = BASE_DIR / "config.json"
    if cfg_path.is_file():
        try:
            cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
            if cfg.get("dll_dir"):
                cands.append(Path(cfg["dll_dir"]))
        except Exception:
            pass
    cands.append(BASE_DIR / "drfl")
    cands.append(BASE_DIR)
    shared = BASE_DIR / "_shared_extract"
    if shared.is_dir():
        cands.extend(sorted(p for p in shared.iterdir() if p.is_dir()))
    for folder in cands:
        try:
            if (folder / "DRFLWin64.dll").is_file():
                return str(folder)
        except OSError:
            continue
    print("[FAIL] 找不到 DRFLWin64.dll。", file=sys.stderr)
    print("       先运行: python tools/setup_drfl.py", file=sys.stderr)
    raise SystemExit(1)


def name_of(mapping: dict, value: int) -> str:
    return mapping.get(value, f"未知({value})") if value >= 0 else "—"


def fmt(values, digits: int = 3, width: int = 9) -> str:
    return " ".join(f"{v:{width}.{digits}f}" for v in values)


def main() -> int:
    parser = argparse.ArgumentParser(description="DRFL 只读连接测试")
    parser.add_argument("--ip", default=None, help="控制器 IP（默认取 config.json 的 robot1_ip）")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help=f"DRFL 端口，默认 {DEFAULT_PORT}")
    parser.add_argument("--seconds", type=float, default=3.0, help="采样时长，默认 3 秒")
    parser.add_argument("--dll-dir", default=None, help="DRFLWin64.dll 所在目录")
    parser.add_argument("--json", action="store_true", help="以 JSON 输出（便于脚本调用）")
    args = parser.parse_args()

    ip = args.ip
    if not ip:
        cfg_path = BASE_DIR / "config.json"
        if cfg_path.is_file():
            try:
                ip = json.loads(cfg_path.read_text(encoding="utf-8")).get("robot1_ip")
            except Exception:
                pass
    if not ip:
        print("[FAIL] 未指定 IP，也没在 config.json 找到 robot1_ip。用 --ip 指定。", file=sys.stderr)
        return 1

    dll_dir = pick_dll_dir(args.dll_dir)
    if not args.json:
        print(f"DRFL 目录 : {dll_dir}")
        print(f"目标      : {ip}:{args.port}")

    try:
        lib = DrflLibrary(dll_dir)
    except OSError as exc:
        print(f"[FAIL] DRFLWin64.dll 加载失败: {exc}", file=sys.stderr)
        print("       通常是缺 PocoFoundation64.dll / PocoNet64.dll / msvcp100.dll / msvcr100.dll。", file=sys.stderr)
        print("       执行 python tools/setup_drfl.py 一次性补齐。", file=sys.stderr)
        return 1

    stamps: list[float] = []
    first: dict = {}
    last: dict = {}
    statuses: list[dict] = []

    def on_sample(_robot: str, sample: dict) -> None:
        stamps.append(time.time())
        if not first:
            first.update(sample)
        last.clear()
        last.update(sample)

    def on_status(_robot: str, st) -> None:
        if not statuses or statuses[-1].get("state") != st.state:
            statuses.append({"state": st.state, "mode": st.mode, "error": st.error})

    client = RobotClient(lib, "R1", ip, on_sample, on_status)
    client.start()

    deadline = time.time() + max(1.0, args.seconds)
    try:
        while time.time() < deadline:
            time.sleep(0.1)
            if client.status.error and not client.status.connected:
                # 连接失败不必等满时长
                if "连接失败" in client.status.error:
                    break
    except KeyboardInterrupt:
        pass
    finally:
        client.stop()

    ok = bool(stamps)
    rate = 0.0
    if len(stamps) >= 2:
        span = stamps[-1] - stamps[0]
        rate = (len(stamps) - 1) / span if span > 0 else 0.0

    st = client.status
    if args.json:
        print(json.dumps({
            "ok": ok,
            "ip": ip,
            "port": args.port,
            "dll_dir": dll_dir,
            "connected": st.connected,
            "error": st.error,
            "model": st.model,
            "serial": st.serial,
            "controller": st.controller,
            "interpreter": st.interpreter,
            "samples": len(stamps),
            "rate_hz": round(rate, 2),
            "robot_state": st.state,
            "robot_mode": st.mode,
        }, ensure_ascii=False, indent=2))
        return 0 if ok else 1

    print()
    if st.model or st.serial:
        print(f"机型 / 序列号 : {st.model or '—'} / {st.serial or '—'}")
        print(f"控制器 / 解释器: {st.controller or '—'} / {st.interpreter or '—'}")
    print(f"机器人状态    : {name_of(ROBOT_STATE_NAMES, st.state)} · "
          f"模式 {name_of(ROBOT_MODE_NAMES, st.mode)} · "
          f"速度 {name_of(SPEED_MODE_NAMES, st.speed_mode)} · "
          f"程序 {name_of(PROGRAM_STATE_NAMES, st.program_state)}")

    if not ok:
        print()
        print(f"[FAIL] {args.seconds:.0f}s 内没收到任何监控数据。")
        if st.error:
            print(f"       控制器报错: {st.error}")
        print("       检查顺序：IP 是否可达 → 端口 12345 → 防火墙 → DLL 是否齐全")
        print("       可先跑: python tools/check_env.py")
        return 1

    device_dt = last.get("device_time", 0.0) - first.get("device_time", 0.0)
    print(f"采样          : {len(stamps):,} 帧 / {args.seconds:.1f} s → 实测 {rate:.1f} Hz")
    print(f"设备时间推进  : {device_dt:.3f} s（控制器时钟）")
    print(f"控制模式      : {'力矩控制' if last.get('ctrl_mode') == 1 else '位置控制'}"
          f" / {'任务空间' if last.get('ctrl_space') == 2 else '关节空间'}")

    print("\n首帧关键值:")
    print(f"  关节位置 [deg]      {fmt(first.get('pos', ()))}")
    print(f"  关节速度 [deg/s]    {fmt(first.get('vel', ()))}")
    print(f"  电机电流 [A]        {fmt(first.get('motor_current', ()), 2)}")
    print(f"  温度 [°C]           {fmt(first.get('motor_temperature', ()), 1)}")
    print(f"  TCP 位置 [mm/deg]   {fmt(first.get('tool_pos', ()))}")
    print(f"  外部六维力 [N/Nm]   {fmt(first.get('external_tcp_force', ()))}")

    print("\n[ OK ] 连接与数据流正常，可以启动界面: 启动监测台.bat")
    return 0


if __name__ == "__main__":
    sys.exit(main())
