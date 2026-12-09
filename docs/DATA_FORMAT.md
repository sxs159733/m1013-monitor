# 数据格式说明

本文档描述 `logs/run_*/` 下 CSV 的字段含义、单位，以及控制器监控数据的原始结构。
做离线分析（MATLAB / pandas / Excel）时按这里对照列名。

---

## 1. 录制目录结构

点 `● 开始记录` 后，在项目根目录生成：

```
logs/
└── run_20261209_143012/
    ├── R1.csv          # 机械臂 1 全量数据
    ├── R2.csv          # 机械臂 2 全量数据（单机模式下为空/仅表头）
    └── session.json    # 会话元信息
```

`session.json`：

```json
{
  "started_at": "2026-12-09T14:30:12",
  "robots": { "R1": "192.168.137.101", "R2": "192.168.137.102" },
  "note": "Read-only DRFL monitoring stream. Units are embedded in CSV headers."
}
```

---

## 2. CSV 列结构

**编码 UTF-8 with BOM**（`utf-8-sig`），Excel 双击直接打开不会乱码。
**一行 = 一帧**，两台臂分别写进各自文件，行数不必相等（各自由自己的采样线程决定）。

列顺序：先 11 个标量列，再按固定顺序展开各参数组，每组 6 列（按钮组 5 列）。

### 2.1 标量列

| 列名 | 单位 | 说明 |
|---|---|---|
| `robot` | — | `R1` / `R2` |
| `wall_time_iso` | — | 上位机收到该帧的本地时间，ISO 8601（毫秒精度） |
| `unix_time` | s | 同上，Unix 时间戳（浮点） |
| `device_time` | s | **控制器**的同步时间 `_dSyncTime`，用于对齐两台臂 |
| `seq` | — | 该连接内的帧序号，从 1 开始递增 |
| `ctrl_mode` | — | 实际控制模式：`0`=位置控制，`1`=力矩控制 |
| `ctrl_space` | — | 实际控制空间：`1`=关节空间，`2`=任务空间 |
| `robot_state` | — | 机器人状态，见 2.3 |
| `robot_mode` | — | 机器人模式，见 2.3 |
| `robot_speed_mode` | — | 速度模式：`0`=NORMAL，`1`=REDUCED |
| `solution_space` | — | 解空间编号（控制器给出） |

> **时间对齐建议**：跨臂比对用 `device_time`，单臂看趋势用 `unix_time`。
> 两者会有小幅偏差（网络 + 回调调度），`device_time` 更接近真实采样时刻。

### 2.2 参数列

列名格式 `组名_通道[单位]`，例如 `pos_j1[deg]`。
没有物理单位的组（`rotation` / `digital_input` / `digital_output` / `brake` / `buttons`）
不带方括号。

| 组名 | 列 | 单位 | 含义 |
|---|---|---|---|
| `pos` | `j1`…`j6` | deg | 关节位置（增量编码器） |
| `pos_abs` | `j1`…`j6` | deg | 关节位置（绝对编码器） |
| `vel` | `j1`…`j6` | deg/s | 关节速度 |
| `pos_err` | `j1`…`j6` | deg | 关节跟随误差（指令 − 实际） |
| `target_pos` | `j1`…`j6` | deg | 目标关节位置 |
| `target_vel` | `j1`…`j6` | deg/s | 目标关节速度 |
| `dynamic_torque` | `j1`…`j6` | Nm | 动力学模型计算的力矩（**计算值，非测量**） |
| `joint_torque_sensor` | `j1`…`j6` | Nm | JTS 关节力矩传感器实测 |
| `external_joint_torque` | `j1`…`j6` | Nm | EJT 滤波后的外部关节力矩 |
| `external_tcp_force` | `fx fy fz tx ty tz` | N / Nm | ETT 工具坐标系外部六维力/力矩 |
| `tool_pos` | `x y z rx ry rz` | mm / deg | 基坐标系下 TCP 位姿 |
| `flange_pos` | `x y z rx ry rz` | mm / deg | 基坐标系下法兰位姿 |
| `task_vel` | `vx vy vz wx wy wz` | mm/s / deg/s | 基坐标系 TCP 速度 |
| `task_err` | `x y z rx ry rz` | mm / deg | 任务空间跟随误差 |
| `target_task_pos` | `x y z rx ry rz` | mm / deg | 目标 TCP 位姿 |
| `target_task_vel` | `vx vy vz wx wy wz` | mm/s / deg/s | 目标 TCP 速度 |
| `motor_current` | `j1`…`j6` | A | 电机电流 |
| `motor_temperature` | `j1`…`j6` | degC | 逆变器温度 |
| `rotation` | `r00`…`r22` | — | TCP 旋转矩阵，行优先 9 元素 |
| `digital_input` | `di1`…`di6` | — | 数字输入 |
| `digital_output` | `do1`…`do6` | — | 数字输出 |
| `brake` | `bk1`…`bk6` | — | 抱闸状态 |
| `buttons` | `bt1`…`bt5` | — | 示教器按钮 |

列总数 **151**：`11` 个标量 + `18×6 = 108`（18 个六通道参数组）+ `9`（旋转矩阵）
+ `6+6+6`（DI/DO/抱闸）+ `5`（按钮）。表头由程序里的 `ARRAY_CSV_FIELDS` 生成，
改代码后表头会自动跟着变。

### 2.3 状态枚举

`robot_state`（`ROBOT_STATE_NAMES`）：

| 值 | 含义 | 界面颜色 |
|---|---|---|
| 0 | INITIALIZING | 灰 |
| 1 | STANDBY | 绿 |
| 2 | MOVING | 蓝 |
| 3 | SAFE_OFF | 红 |
| 4 | TEACHING | 黄 |
| 5 | SAFE_STOP | 红 |
| 6 | EMERGENCY_STOP | 红 |
| 7 | HOMMING | 灰 |
| 8 | RECOVERY | 黄 |
| 9 | SAFE_STOP2 | 红 |
| 10 | SAFE_OFF2 | 红 |
| 15 | NOT_READY | 黄 |

`robot_mode`（`ROBOT_MODE_NAMES`）：`0` MANUAL、`1` AUTONOMOUS、`2` RECOVERY、
`3` BACKDRIVE、`4` MEASURE、`5` INITIALIZE

程序状态（`PROGRAM_STATE_NAMES`，仅界面显示）：`0` PLAY、`1` STOP、`2` HOLD

---

## 3. 原始监控包结构

控制器的监控回调每次给一个 **517 字节**、1 字节对齐的紧凑结构
（DRFL 手册 "2.3.2 Monitoring Data"）。`drfl_client.py` 用 `_pack_ = 1` 的
ctypes 结构体映射：

```
_MonitoringData (517 B)
├── _tCtrl: _MonitorControl (423 B)
│   ├── _tState: _MonitorState (2 B)
│   │   ├── _iActualMode   u8
│   │   └── _iActualSpace  u8
│   ├── _tJoint: _MonitorJoint (144 B)   ← 6 组 × float[6]
│   │   _fActualPos / _fActualAbs / _fActualVel / _fActualErr / _fTargetPos / _fTargetVel
│   ├── _tTask: _MonitorTask (181 B)
│   │   ├── _fActualPos    float[6][2]   ← [0]=TCP, [1]=法兰
│   │   ├── _fActualVel / _fActualErr / _fTargetPos / _fTargetVel   float[6] × 4
│   │   ├── _iSolutionSpace  u8
│   │   └── _fRotationMatrix float[3][3]
│   └── _tTorque: _MonitorTorque (96 B)
│       _fDynamicTor / _fActualJTS / _fActualEJT / _fActualETT   float[6] × 4
└── _tMisc: _MonitorMisc (94 B)
    ├── _dSyncTime     f64          ← 控制器同步时间
    ├── _iActualDI     u8[6]
    ├── _iActualDO     u8[6]
    ├── _iActualBK     u8[6]
    ├── _iActualBT     u32[5]
    ├── _fActualMC     float[6]     ← 电机电流
    └── _fActualMT     float[6]     ← 温度
```

字段名保留 DRFL 原始下划线命名（`_fActualPos` 等），方便直接对照官方手册。

---

## 4. 分析示例

### pandas 读取

```python
import pandas as pd

df = pd.read_csv("logs/run_20261209_143012/R1.csv")
print(df.filter(like="pos_j").head())          # 关节位置
print(df["external_tcp_force_fz[N]"].abs().max())  # 外部力 Fz 峰值
print(df["dynamic_torque_j2[Nm]"].describe())
```

### 看力矩尖峰时刻

```python
peak = df.loc[df["external_tcp_force_fz[N]"].abs().idxmax()]
print(peak["wall_time_iso"], peak["external_tcp_force_fz[N]"])
```

### 两台臂按控制器时间对齐

```python
r1 = pd.read_csv(".../R1.csv")
r2 = pd.read_csv(".../R2.csv")
# 以 device_time 为索引，再取交集区间
merged = pd.merge_asof(
    r1.sort_values("device_time"),
    r2.sort_values("device_time"),
    on="device_time", suffixes=("_r1", "_r2"), tolerance=0.01, direction="nearest",
)
```

### 估算跟随误差频域

```python
import numpy as np
x = df["pos_err_j1[deg]"].to_numpy()
rate = 1.0 / np.median(np.diff(df["unix_time"].to_numpy()))   # 实测采样率
f = np.fft.rfftfreq(len(x), 1 / rate)
amp = np.abs(np.fft.rfft(x - x.mean()))
```

---

## 5. 注意事项

- **动态力矩 vs JTS**：`dynamic_torque` 是控制器动力学模型算出来的，`joint_torque_sensor`
  才是传感器实测。排查碰撞看后者。
- **外部六维力（ETT）**：M1013 没有腕部六维力传感器时，该值由关节力矩估计。
  **奇异位形附近不可作为测量值使用**，只能看趋势。
- **温度单位**是 `degC` 而不是 `°C`，为了 CSV 表头不出现非 ASCII 符号（老版 Excel 兼容性）。
- 每次连上/重连，`seq` 会从 1 重新计数；`device_time` 是连续的，可用于识别断点。
- 记录中若某帧解析异常会被静默丢弃，所以 `seq` 可能不连续 —— 这属正常现象。
