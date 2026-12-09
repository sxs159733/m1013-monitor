# 故障排查手册

按"现象 → 原因 → 处理"组织。遇到问题时先跑一遍：

```bat
python tools\check_env.py
```

它会一次性检查 Python 版本、依赖、DLL 完整性、配置和网络端口，多数问题能直接定位。

---

## 1. 启动阶段

### 1.1 双击 `启动监测台.bat` 闪一下就没了

**原因**：Python 没装、没加 PATH，或依赖安装失败。

**处理**：在 cmd 里手动跑一遍，看报错：

```bat
cd /d 项目目录
python --version
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

`python` 不是内部命令 → 重装 Python 并勾选 `Add python.exe to PATH`。

### 1.2 弹窗"DRFL 加载失败"

**原因**：`drfl/` 里 5 个 DLL 没凑齐，或版本不匹配。

**处理**：

```bat
python tools\setup_drfl.py
python tools\check_env.py --offline
```

仍失败时看弹窗里 `WindowsError` 的具体编号：

| 错误 | 含义 | 处理 |
|---|---|---|
| `[WinError 126] 找不到指定的模块` | 缺**依赖** DLL（不是主库本身） | 通常是少 `Poco*.dll` 或 `msvcp100/msvcr100.dll`，用 `setup_drfl.py` 整体复制 |
| `[WinError 193] 不是有效的 Win32 应用程序` | 32/64 位不匹配 | 用 64 位 Python；确认 DLL 是 x64 版本 |
| `[WinError 127] 找不到指定的程序` | DLL 版本与 DRFL 接口不匹配 | 换一份完整、同版本的 DRFL 包 |

### 1.3 界面起来但字体发虚 / 控件挤在一起

**原因**：Windows 高 DPI 缩放（125% / 150%）。

**处理**：程序已用 `PassThrough` 策略适配。若仍异常，右键 `启动监测台.bat` →
属性 → 兼容性 → 更改高 DPI 设置 → 勾选"替代高 DPI 缩放行为 / 应用程序"。

---

## 2. 连接阶段

### 2.1 一直显示"连接失败 192.168.x.x:12345"

按顺序排查，每步都能证伪一个问题：

```bat
:: ① IP 通不通（不同网段/网线没插/机器人没开机都会不通）
ping 192.168.137.101

:: ② 本机在哪个网段
ipconfig

:: ③ 端口通不通（能 ping 通但不通端口 = 服务没起来或防火墙）
python tools\check_env.py --ip 192.168.137.101
```

| 检查结果 | 结论 |
|---|---|
| ping 不通 | 网络层问题：网段不同 / 网线 / 机器人未开机 / 网卡选错 |
| ping 通但 12345 拒连 | 控制器没就绪，或 DRFL 服务未启用；重启控制器 |
| ping 通但超时 | 防火墙丢包，关掉该网卡防火墙或放行 12345/tcp |
| 都通但程序仍失败 | 用 `test_connection.py` 看控制器原始报错 |

**同网段怎么配**：控制器 `192.168.137.101`，本机网卡设
`192.168.137.10`，掩码 `255.255.255.0`，网关留空即可。

### 2.2 两台臂只有一台能连

**原因**：IP 填错 / 两台臂不在同一网段 / 用了同一 IP。

**处理**：`config.json` 里 `robot1_ip`、`robot2_ip` 分别确认；分别用
`test_connection.py --ip` 单独测试，定位是哪台的问题。

### 2.3 连上了，但"已连接，等待数据…"一直不变

**原因**：TCP 握手成功但监控回调没上来。

**处理**：

```bat
python tools\test_connection.py --ip 192.168.137.101 --seconds 10
```

- 输出 `实测 0.0 Hz` → 控制器没推数据。确认机器人控制器固件版本支持
  monitoring data（DRFL 手册 2.3.2），必要时升级控制器软件
- 输出正常 Hz → 是界面问题，检查是否误点了"暂停曲线"

### 2.4 频繁断开重连

**原因**：网络抖动，或采样中断超过 3 秒触发自动重连（这是设计行为）。

**处理**：看是否 Wi-Fi 连接（换成有线）、是否有人同时在跑大流量程序。
日志面板会显示"数据中断，正在重连"。

---

## 3. 运行阶段

### 3.1 曲线卡顿 / 界面无响应

| 原因 | 处理 |
|---|---|
| 时间窗太长（300s）+ 6 通道全开 | 缩到 10~30s，或关掉不关心的通道 |
| 参数面板 + 曲线同时高频刷新 | 切到"全部参数"页签时曲线仍会画，可先"暂停曲线" |
| 机器性能弱（老笔记本核显） | 缩小窗口，关闭 Y 轴自动缩放 |
| CSV 正在高速写入 | 正常，写入是独立线程；磁盘满会导致卡死，注意 `logs/` 体积 |

### 3.2 数值全是 `—` 或 0

- 全是 `—`：还没收到数据，见 2.3
- 全是 `0.000`：收到了数据但字段解析偏移错位。**不要改** `_pack_ = 1`，
  检查 DRFL 版本是否与结构体定义匹配（不同固件版本的监控包可能有差异）

### 3.3 外部六维力数值很怪

M1013 若没有腕部六维力传感器，`external_tcp_force` 由关节力矩**估计**得到。
奇异位形附近（腕部关节接近对齐）估计会发散，这个值不能当测量值用，只看趋势。

### 3.4 记录的文件在哪 / 找不到

- 位置：项目根目录 `logs/run_<时间戳>/`
- 界面"记录 / 导出"页签有"打开日志文件夹"按钮
- 若 `logs/` 为空：确认点的是 `● 开始记录` 且按钮变成 `■ 停止记录`

### 3.5 Excel 打开 CSV 乱码

文件是 UTF-8 with BOM，正常不该乱码。若乱码：用"数据 → 从文本/CSV"导入并指定 UTF-8；
或用 pandas 读取。

---

## 4. 环境 / 依赖

### 4.1 `pip install` 很慢或超时

```bat
.venv\Scripts\python.exe -m pip install -r requirements.txt ^
  -i https://pypi.tuna.tsinghua.edu.cn/simple
```

### 4.2 `pip install PySide6` 失败

- 确认 Python 是 64 位（`python -c "import sys;print(sys.maxsize>2**32)"` → `True`）
- PySide6 需要 Windows 10+；Win7 不支持 PySide6 6.x
- 加 `--only-binary :all:` 避免尝试本地编译

### 4.3 装了多个 Python，装到了别的地方

用绝对路径确认：

```bat
where python
.venv\Scripts\python.exe -c "import sys; print(sys.executable)"
```

`.venv` 里的解释器应与 `where python` 的第一个一致；不一致就删掉 `.venv` 重建。

---

## 5. 还是不行？

收集这三样信息再提问，基本能一次定位：

1. `python tools\check_env.py` 的完整输出
2. `python tools\test_connection.py --ip <你的IP> --json` 的输出
3. 程序目录下的 `app_error.log`（若有，程序崩溃时会生成）

到 [Issues](../../issues) 提交，附上以上内容。
