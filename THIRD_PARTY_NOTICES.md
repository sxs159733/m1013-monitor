# 第三方组件声明

本仓库（源码）采用 MIT 许可。但它**依赖**、并在运行时需要若干第三方组件。
本文档说明这些组件的来源与许可，以便再分发时合规。

---

## 1. 斗山 DRFL（Doosan Robot Framework Library）

| 项 | 内容 |
|---|---|
| 组件 | `DRFLWin64.dll` 及其配套 Poco 库 |
| 权利人 | Doosan Robotics Inc. |
| 许可 | **BSD 3-Clause License**，Copyright (c) 2019, Doosan Robotics Inc. |
| 获取方式 | [doosanrobotics.com/developer](https://doosanrobotics.com/developer)（需开发者账号），或从 VisualGrip / Doosan SDK 安装目录提取 |

BSD 3-Clause 允许以源码或二进制形式再分发，**前提是保留版权声明、许可条款和免责声明**。
因此：

- **本仓库不分发** `DRFLWin64.dll` 等二进制文件（`.gitignore` 中排除了 `drfl/`）
- 如果你自行放入 `drfl/`，`tools/setup_drfl.py` 会自动把官方许可文件一并复制为
  `drfl/LICENSE-DRFL.txt`
- 若你要把这个项目再打包分发，请确保 `drfl/` 内包含该许可文件

许可见 `drfl/LICENSE-DRFL.txt`（准备好运行库后存在）。

### DRFL 的依赖

| 文件 | 权利人 | 说明 |
|---|---|---|
| `PocoFoundation64.dll` | Applied Informatics Software Engineering GmbH | POCO C++ Libraries，Boost Software License 1.0 |
| `PocoNet64.dll` | 同上 | 同上 |
| `msvcp100.dll` | Microsoft Corporation | Visual C++ 2010 运行库 |
| `msvcr100.dll` | Microsoft Corporation | Visual C++ 2010 运行库 |

Microsoft VC++ 运行库的分发受 Microsoft 可再分发清单约束，
本项目因此不从仓库分发，请随 DRFL 包一并获取。

---

## 2. Python 依赖

均通过 `requirements.txt` 由 pip 从 PyPI 安装，不在本仓库内分发。

| 包 | 许可 | 用途 |
|---|---|---|
| [PySide6](https://pypi.org/project/PySide6/) | LGPL-3.0（Qt for Python 另有商业许可） | GUI 框架 |
| [pyqtgraph](https://pypi.org/project/pyqtgraph/) | MIT | 实时曲线绘制 |
| [numpy](https://pypi.org/project/numpy/) | BSD-3-Clause | 数值数组、绘图数据 |

> PySide6 为 LGPL-3.0：若你**分发**基于本项目的闭源软件，需注意 LGPL 的动态链接义务。

---

## 3. 本项目未使用的组件

原开发机上的 VisualGrip 包中还含有 `MechEyeApi.dll`、`VisualGrip.exe` 等
（梅卡曼德 3D 相机相关），与本监测功能无关，**不在本仓库中**，也不被加载。

---

## 4. 商标

"Doosan"、"M1013" 为斗山机器人（Doosan Robotics Inc.）的商标或产品名称。
本项目为第三方工具，与斗山机器人公司**无隶属或背书关系**，名称仅用于说明兼容设备。
