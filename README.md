# 斗山 M1013 · 双机输出参数实时监测台

基于 Doosan DRFL（Windows）的机械臂输出参数实时监控工具，支持**双机同步监测**。
**纯只读**：不发送任何伺服、模式、运动或 I/O 指令，只订阅控制器的监控数据流，
可以在机器人正常干活的同时挂在旁边看。

![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![Platform](https://img.shields.io/badge/Platform-Windows%20x64-lightgrey)
![UI](https://img.shields.io/badge/UI-PySide6%20%2B%20pyqtgraph-green)
![Mode](https://img.shields.io/badge/DRFL-read--only-success)
![License](https://img.shields.io/badge/License-MIT-yellow)

---

## 这个工具适合做什么

- 调轨迹 / 调力控时，**实时看**关节位置、速度、跟随误差、力矩是不是真的按预期在动
- 碰撞、抖动、异响排查时，**录一段 CSV** 回去做频谱、看力矩尖峰
- 一台电脑同时盯两台 M1013，比对两台臂的动作一致性
- 给学生 / 新同事演示"控制器里到底有哪些参数"

**不适合**做：运动控制、下发指令、示教、修改机器人状态。它连控制权都不申请。

---

## 功能特性

| 模块 | 说明 |
|---|---|
| **双机监测** | R1 / R2 独立连接、独立线程；状态卡片显示连接状态、机器人状态/模式/速度模式、实测采样率、周期、样本数 |
| **18 组实时曲线** | pyqtgraph 绘制，时间窗 5s ~ 300s 可调，6 通道可单独勾选，Y 轴自动缩放 |
| **全参数数值面板** | 18 类参数 × 6 通道实时数值表，含 DI/DO、抱闸、按钮、旋转矩阵 |
| **CSV 记录** | 一键录制到 `logs/run_<时间戳>/`，两台臂各一个 CSV（表头自带单位）+ `session.json` |
| **曲线窗口导出** | 把当前显示的时间窗导出为 CSV，方便贴图 |
| **自动重连** | 数据中断 3 秒自动断开重连；连接失败每 2 秒重试 |
| **配置持久化** | IP、时间窗、默认参数组、DLL 目录保存在 `config.json` |

### 采集的参数

**关节侧**：关节位置（增量编码器 / 绝对编码器）、关节速度、跟随误差、目标位置、目标速度、
动态力矩、JTS 关节力矩传感器、EJT 外部关节力矩、电机电流、电机/逆变器温度

**任务侧**：TCP 位置、法兰位置、TCP 速度、任务空间跟随误差、目标 TCP 位置、目标 TCP 速度、
ETT 外部六维力/力矩

**其它**：数字输入 DI1-6、数字输出 DO1-6、抱闸状态、示教器按钮、TCP 旋转矩阵、控制器同步时间

---

## 环境要求

| 项 | 要求 | 说明 |
|---|---|---|
| 操作系统 | **Windows 10 / 11 x64** | DRFL 只有 Windows 版，Linux/macOS 跑不了 |
| Python | **3.10+，必须 64 位** | 32 位 Python 加载不了 x64 的 DLL |
| 网络 | 本机与控制器同网段 | 默认端口 `12345/tcp` |
| DRFL 运行库 | 5 个 DLL，**需自行准备** | 见下方第 3 步，仓库不分发 |

---

## 快速开始

### 第 1 步：确认 Python

```bat
python -c "import sys; print(sys.version, sys.maxsize > 2**32)"
```

输出应以 `True` 结尾（代表 64 位）。没有 Python 就去
[python.org](https://www.python.org/downloads/windows/) 装 3.10+，
**安装时务必勾选 `Add python.exe to PATH`**。

### 第 2 步：装依赖

```bat
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

或者直接双击 `启动监测台.bat`，它会自动建 venv、装依赖、再启动。

### 第 3 步：准备 DRFL 运行库（唯一有门槛的一步）

DRFL 是斗山官方的运行库，**本仓库出于许可考虑不分发**。你需要把下面 5 个文件放进
项目根目录的 `drfl/` 文件夹：

| 文件 | 作用 |
|---|---|
| `DRFLWin64.dll` | DRFL 主库（必需） |
| `PocoFoundation64.dll` | Poco 基础库，DRFL 依赖 |
| `PocoNet64.dll` | Poco 网络库，DRFL 依赖 |
| `msvcp100.dll` | VC++ 2010 运行库 |
| `msvcr100.dll` | VC++ 2010 运行库 |

**三选一：**

**方式 A（推荐）— 从本机已有的 VisualGrip / Doosan SDK 里自动提取**

如果你电脑上装过 VisualGrip 或 Doosan SDK，DLL 其实已经在了。一条命令搞定：

```bat
python tools\setup_drfl.py
```

它会自动搜索常见位置，把 5 个文件（连同斗山的许可证声明）一起复制到 `drfl/`。
知道具体路径也可以直接指定：

```bat
python tools\setup_drfl.py --from "D:\某处\VisualGrip_Win64_20261024_heightfix"
```

**方式 B — 从 Doosan 官网下载**

到 [doosanrobotics.com/developer](https://doosanrobotics.com/developer) 下载
**DRFL for Windows**，解压后把 `bin`（或 `x64`）目录里的上述 5 个 DLL 复制进 `drfl/`。

**方式 C — 手工复制**

从任何一份能跑的 Doosan 程序目录里，把这 5 个文件复制到 `drfl/`。

> **为什么不自动下载？** DRFL 需要开发者账号登录才能获取，脚本无法代劳。
> 但复制这一步已经用 `setup_drfl.py` 自动化了，避免漏文件。

不想放进 `drfl/` 也可以：把 `config.json` 的 `dll_dir` 指到任意包含
`DRFLWin64.dll` 的目录；两者都找不到时，程序启动会弹出文件夹选择框让你手点。

### 第 4 步：自检 + 启动

```bat
:: 先自检，缺什么它会直接告诉你
python tools\check_env.py

:: 再测一下能不能连上（不开界面）
python tools\test_connection.py --ip 192.168.137.101

:: 都 OK 就启动界面
启动监测台.bat
```

---

## 配置说明

配置存在项目根目录的 `config.json`（首次启动自动生成，也可以从
`config.example.json` 复制一份改名）。

```jsonc
{
  "robot1_ip": "192.168.137.101",  // R1 控制器 IP
  "robot2_ip": "192.168.137.102",  // R2 控制器 IP；留空 = 单机模式
  "auto_connect": true,            // 启动后是否自动连接
  "window_sec": 10,                // 曲线默认时间窗（秒）
  "group": "关节位置",              // 默认参数组
  "dll_dir": ""                    // DRFL 目录；留空则用 ./drfl
}
```

| 字段 | 类型 | 默认 | 说明 |
|---|---|---|---|
| `robot1_ip` | string | `192.168.137.101` | 第一台臂的控制器 IP，必填 |
| `robot2_ip` | string | `192.168.137.102` | 第二台臂 IP。**留空即单机模式**，程序只连 R1 |
| `auto_connect` | bool | `true` | 启动 500ms 后自动连接所有已填 IP |
| `window_sec` | int | `10` | 曲线时间窗，可选 5/10/20/30/60/120/300 |
| `group` | string | `关节位置` | 启动时默认显示的参数组名称 |
| `dll_dir` | string | `""` | DRFL 所在目录，留空则依次找 `./drfl`、`./` |

界面里改 IP、时间窗、参数组后会自动写回 `config.json`，下次启动即生效。

### 单机 / 双机

- **双机**：两个 IP 都填
- **单机**：`robot2_ip` 设为 `""`（或在界面上把 R2 的 IP 清空后不点连接）。
  R2 卡片会保持"未连接"，不影响 R1 一切功能

### 网络前提（连不上时先看这里）

1. **同网段**：本机网卡 IP 与控制器 IP 要在同一网段。
   例如控制器 `192.168.137.101`，本机就设 `192.168.137.10 / 255.255.255.0`
2. **能 ping 通**：`ping 192.168.137.101`
3. **端口通**：DRFL 用 `12345/tcp`。这个端口是写死在 DRFL 里的，不要改
4. **防火墙**：Windows 防火墙常拦私有网络，测试时可以先关掉该网卡的防火墙，
   或者放行 `12345/tcp`

端口定义在 `drfl_client.py` 的 `DEFAULT_PORT`。

---

## 使用说明

界面分三个页签：

**① 实时曲线**
顶部选信号组（18 组）、勾选 6 个通道、选时间窗、开关 Y 轴自动缩放。
上下两个图分别是 R1 和 R2，X 轴联动，横轴 `0 = 现在`，向左是历史。
`暂停曲线` 只停绘图，数据采集和 CSV 记录不受影响。

**② 全部参数**
两台臂各一张 18×6 数值表，右边标单位。悬停参数名看注释
（例如"动态力矩"是控制器动力学模型算出来的，不是测的）。

**③ 记录 / 导出**

- `● 开始记录` → 创建 `logs/run_YYYYmmdd_HHMMSS/`，写入 `R1.csv`、`R2.csv`、`session.json`
- 记录线程独立后台写入，**不阻塞界面**；每秒 flush 一次，异常断电最多丢 1 秒
- `导出…` → 把当前曲线时间窗（两台臂）导出成一个 CSV

数据格式详见 [docs/DATA_FORMAT.md](docs/DATA_FORMAT.md)。

---

## 自检与排障

仓库自带三个脚本，全部无需 GUI：

```bat
:: 1) 环境自检：Python 版本、依赖、DLL 是否齐全、配置、网络端口
python tools\check_env.py
python tools\check_env.py --offline        :: 不测网络
python tools\check_env.py --ip 192.168.1.10

:: 2) 无界面连接测试：打印机型/序列号/状态 + 实测采样率 + 首帧数值
python tools\test_connection.py --ip 192.168.137.101 --seconds 5
python tools\test_connection.py --json     :: 机器可读，便于脚本集成

:: 3) 从本机已装 SDK 提取 DRFL 运行库
python tools\setup_drfl.py --list          :: 只找不复制
```

`check_env.py` 的退出码：`0` = 无阻塞问题，`1` = 有 FAIL 项，适合接到批处理里。

常见问题见 [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md)。几个高频的：

| 现象 | 原因 | 处理 |
|---|---|---|
| 弹窗"DRFL 加载失败" | `drfl/` 缺依赖 DLL | `python tools\setup_drfl.py`，或看弹窗里列的 5 个文件 |
| 一直"连接失败" | IP 错 / 不同网段 / 防火墙 | `ping` 一下，再 `check_env.py` |
| 连上了但没数据 | 端口被占或控制器未就绪 | `test_connection.py`，看是否有控制器报错 |
| 曲线很卡 | 时间窗过长 + 通道过多 | 缩短时间窗，或关掉不看的通道 |
| 界面字体乱/模糊 | 高分屏缩放 | 已启用 PassThrough 缩放；可调系统缩放比例 |
| `pip install` 卡住 | 默认源慢 | 加 `-i https://pypi.tuna.tsinghua.edu.cn/simple` |

---

## 项目结构

```
├── app.py                  # 主程序：界面、曲线、参数面板、CSV 录制
├── drfl_client.py          # DRFL ctypes 绑定 + 只读监控客户端（517 字节包解析）
├── requirements.txt
├── config.json             # 本地配置（首次运行生成，已被 .gitignore 忽略）
├── config.example.json     # 配置模板
├── 启动监测台.bat           # Windows 一键启动（自动建 venv + 装依赖）
├── tools/
│   ├── check_env.py        # 环境自检
│   ├── test_connection.py  # 无界面连接测试
│   └── setup_drfl.py       # 从本地 SDK 提取 DRFL 运行库
├── docs/
│   ├── DATA_FORMAT.md      # CSV 字段字典 + 监控包结构
│   └── TROUBLESHOOTING.md  # 故障排查手册
└── drfl/                   # DRFL 运行库（自行准备，不随仓库分发）
```

---

## 技术说明

### 为什么是"只读"

`drfl_client.py` 只调用了 DRFL 的这几个函数：

```
_CreateRobotControl / _open_connection / _close_connection / _DestroyRobotControl
_get_system_version / _get_robot_state / _get_robot_mode
_get_robot_speed_mode / _get_program_state
_set_on_monitoring_data          ← 注册回调，纯接收
```

没有任何 `servo`、`move`、`set_mode`、`set_digital_output` 之类的调用，也不申请控制权，
因此可以和机器人的正常运行任务并存。

### 监控包结构

控制器周期性推送一条 **517 字节**的紧凑记录（DRFL 手册 2.3.2），代码里用
`_pack_ = 1` 的 ctypes 结构体逐字段映射解析：

| 结构体 | 字节 | 内容 |
|---|---|---|
| `_MonitorState` | 2 | 实际控制模式、控制空间 |
| `_MonitorJoint` | 144 | 关节 位置/绝对位置/速度/跟随误差/目标位置/目标速度（6 组 × 6 float） |
| `_MonitorTask` | 181 | TCP 与法兰位姿、TCP 速度/误差/目标、解空间、旋转矩阵 |
| `_MonitorTorque` | 96 | 动态力矩、JTS、EJT、ETT（4 组 × 6 float） |
| `_MonitorMisc` | 94 | 同步时间、DI/DO/抱闸/按钮、电流、温度 |

**采样率由控制器决定**，界面右上角显示实测 Hz，典型 100 Hz 左右。
回调在 DRFL 的线程里执行，只做数据拷贝后丢进队列，解析异常一律吞掉，
不会让 Python 异常穿透到 native 栈导致崩溃。

### 性能取舍

- 历史数据用 `deque(maxlen=6000)`，两台臂各 6000 帧，够 300s 窗口
- 曲线 80ms 重绘一次（约 12fps），参数面板 300ms 刷一次，避免高频 UI 卡顿
- CSV 写入走独立线程 + 队列，界面线程只做入队

---

## 安全声明

- 本工具**不会**让机器人动起来，也不会改变机器人状态
- 但它显示的是真实设备的实时数据，**不要**在机器人高速运动时把注意力全放在屏幕上
- `logs/` 里的数据会持续增长（100Hz × 2 台约 200MB/小时），注意磁盘空间
- 生产环境使用前，请自行在安全围栏外验证

---

## 许可

- 本项目源码：MIT，见 [LICENSE](LICENSE)
- 斗山 DRFL 及 Poco / VC++ 运行库：版权归各自权利人所有，
  本仓库**不再分发**这些二进制文件，请从官方渠道获取
- 若你自行把它们放进 `drfl/`，请遵守 DRFL 的 BSD 3-Clause 许可，
  并保留 `drfl/LICENSE-DRFL.txt`

第三方组件许可见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。
